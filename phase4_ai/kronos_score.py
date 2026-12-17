"""Phase 4: score Kronos forecasts (from kronos_eval.py) against "price stays the same".

python kronos_score.py            (reads results/phase4/kronos_*.parquet, writes results/phase4/kronos_scores.csv
                                   and kronos_trading.csv, prints both)
Forecast skill, per model / timeframe / step h:
  mae_ratio  = mean |forecast - actual| / mean |last close - actual|   (below 1 beats "stays the same")
  nw_t       = Newey-West t-stat of the loss difference (negative = Kronos better; |t| > 2 is meaningful)
  dir_acc    = share of forecasts that get the sign of the move right (flat moves left out)
  up_share   = share of moves that were up (the accuracy of always guessing "up")
Trading, long-or-cash, each coin gets 1/N of the money; cost 0.30% per order (0.25% fee + 0.05% slippage):
  1d: at each day's open, hold the coin for the day if the 1-day forecast return > threshold.
  1h: every 12 hours, hold for 12 hours if the 12-hour forecast return > threshold.
  Baselines on the same coins and cadence: hold all, and momentum (hold if the last step's move was up).
Scored in four consecutive periods after the model's training cut-off (too little unseen data for long periods).
"""
import os, glob
import numpy as np
import pandas as pd

B = os.environ.get('BENCH', os.path.dirname(os.path.abspath(__file__)))
COST = 0.003
K = [('K1', '2025-08-17', '2025-12-15'), ('K2', '2025-12-15', '2026-04-15'),
     ('K3', '2026-04-15', '2026-08-15'), ('K4', '2026-08-15', '2026-12-15')]
HOLD = {'1d': 1, '1h': 12}


def newey_west_t(d, lag):
    d = np.asarray(d, float); n = len(d); m = d.mean(); e = d - m
    v = e @ e / n + 2 * sum((1 - l / (lag + 1)) * (e[l:] @ e[:-l]) / n for l in range(1, lag + 1))
    return m / np.sqrt(v / n) if v > 0 else np.nan


def skill(df, tf):
    out = []
    for h in sorted(df.h.unique()):
        x = df[df.h == h].sort_values(['origin', 'pair'])
        e_m = (x.pred_close - x.actual_close).abs() / x.last_close
        e_n = (x.last_close - x.actual_close).abs() / x.last_close
        diff = (e_m - e_n).groupby(x.origin).mean()       # one value per origin, then HAC over time
        mv = np.sign(x.actual_close - x.last_close); pv = np.sign(x.pred_close - x.last_close)
        k = mv != 0
        out.append({'h': h, 'n': len(x), 'mae_pct': round(e_m.mean() * 100, 3), 'naive_mae_pct': round(e_n.mean() * 100, 3),
                    'mae_ratio': round(e_m.mean() / e_n.mean(), 4), 'nw_t': round(newey_west_t(diff, h + 2), 2),
                    'dir_acc': round((mv[k] == pv[k]).mean(), 4), 'up_share': round((mv[k] > 0).mean(), 4)})
    return out


def equity(r):
    eq = np.cumprod(1 + np.asarray(r)); peak = np.maximum.accumulate(np.r_[1, eq])[1:]
    return eq[-1] - 1 if len(eq) else 0.0, (1 - eq / peak).max() if len(eq) else 0.0


def trade(df, tf, thr):
    H = HOLD[tf]
    x = df[df.h == H].copy()
    x['ret'] = x.actual_close / x.last_close - 1
    x['f'] = x.pred_close / x.last_close - 1
    x = x.sort_values(['pair', 'origin'])
    x['mom'] = x.groupby('pair')['ret'].shift(1)          # previous step's realised move, known at origin
    rows = []
    for rule in ('kronos', 'momentum', 'hold'):
        sig = {'kronos': x.f > thr, 'momentum': x.mom > 0, 'hold': pd.Series(True, index=x.index)}[rule].astype(float)
        x['pos'] = sig
        x['chg'] = x.groupby('pair')['pos'].diff().abs().fillna(x['pos'])
        x['net'] = x.pos * x.ret - COST * x.chg
        port = x.groupby('origin')['net'].mean()           # 1/N of the money per coin
        ntr = int((x.groupby('pair')['pos'].diff() == 1).sum() + (x.groupby('pair')['pos'].head(1) == 1).sum())
        for kn, a, b in K + [('all', K[0][1], K[-1][2])]:
            p = port[(port.index >= pd.Timestamp(a, tz='UTC')) & (port.index < pd.Timestamp(b, tz='UTC'))]
            ret, dd = equity(p.values)
            rows.append({'rule': rule, 'thr': thr if rule == 'kronos' else None, 'period': kn, 'return_pct': round(ret * 100, 1),
                         'max_dd_pct': round(dd * 100, 1), 'ret_over_dd': round(ret / dd, 2) if dd > 0 else None,
                         'time_in_market': round(x.loc[x.origin.isin(p.index), 'pos'].mean(), 3),
                         'entries': ntr if kn == 'all' else None})
    return rows


if __name__ == '__main__':
    S, T = [], []
    for f in sorted(glob.glob(f'{B}/results/phase4/kronos_*_*.parquet')):
        m, tf = os.path.basename(f)[7:-8].split('_')
        df = pd.read_parquet(f)
        df['origin'] = pd.to_datetime(df.origin, utc=True)
        for r in skill(df, tf):
            S.append({'model': m, 'tf': tf, **r})
        for thr in (0.0, 2 * COST):
            for r in trade(df, tf, thr):
                if r['rule'] != 'kronos' and thr > 0:
                    continue
                T.append({'model': m if r['rule'] == 'kronos' else '-', 'tf': tf, **r})
    S, T = pd.DataFrame(S), pd.DataFrame(T).drop_duplicates()
    S.to_csv(f'{B}/results/phase4/kronos_scores.csv', index=False)
    T.to_csv(f'{B}/results/phase4/kronos_trading.csv', index=False)
    pd.set_option('display.width', 200); pd.set_option('display.max_rows', 500)
    print(S.to_string(index=False)); print(); print(T.to_string(index=False))
