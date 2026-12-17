"""Phase 2 gap report for the Binance spot candles in user_data/data/binance.

For every pair and timeframe: first/last candle, expected vs actual count,
missing candles, the longest gap, duplicates, NaNs, bad prices (<=0, high<low,
open/close outside high-low) and the share of zero-volume candles.

Gaps are classified:
  exchange_outage  the same timestamps are missing for at least half the pairs
                   that were trading then (Binance maintenance; nothing to fix)
  pair_specific    missing for this pair only (a download or listing problem)
A pair that ends more than 3 days before the newest candle is marked delisted.
Also checks that daily candles rebuilt from 5m candles agree with the
downloaded daily candles (close within 0.5%).

Pass rule: no pair-specific gaps longer than one hour, no duplicates, NaNs or
bad prices, and the 5m vs 1d check agrees on 99%+ of days.
Writes logs/phase2_gap_report.csv and prints a summary.
"""
import os, glob, sys
import pandas as pd, numpy as np

B = os.environ.get('BENCH', os.getcwd())
D = B + '/user_data/data/binance'
TF = {'5m': '5min', '15m': '15min', '1h': '1h', '4h': '4h', '1d': '1D'}
START = pd.Timestamp('2021-06-01', tz='UTC')

data = {}
for f in sorted(glob.glob(D + '/*.feather')):
    name = os.path.basename(f)[:-8]
    pair, tf = name.rsplit('-', 1)
    if tf in TF:
        data[(pair, tf)] = pd.read_feather(f)
pairs = sorted({p for p, _ in data})
print(len(pairs), 'pairs,', len(data), 'files', file=sys.stderr)

rows = []
for tf, freq in TF.items():
    have = {p: data[(p, tf)] for p in pairs if (p, tf) in data}
    newest = max(d.date.max() for d in have.values())
    step = pd.Timedelta(freq)
    ns = lambda x: pd.DatetimeIndex(x).as_unit('ns').asi8  # timestamps as int64 nanoseconds
    missing = {}  # pair -> int64 ns of missing candles inside the pair's own life
    for p, d in have.items():
        idx = pd.DatetimeIndex(d.date)
        missing[p] = ns(pd.date_range(idx.min(), idx.max(), freq=freq).difference(idx))
    firsts = np.array([ns(d.date)[0] for d in have.values()]); lasts = np.array([ns(d.date)[-1] for d in have.values()])
    allm = np.concatenate(list(missing.values())) if missing else np.array([], dtype='int64')
    t, n = np.unique(allm, return_counts=True)
    alive = ((firsts[None, :] <= t[:, None]) & (lasts[None, :] >= t[:, None])).sum(1) if len(t) else np.array([])
    outage = t[(n >= 3) & (n >= 0.5 * alive)]
    for p, d in have.items():
        m = missing[p]
        ps = m[~np.isin(m, outage)]
        longest = pd.Timedelta(0)
        if len(ps):
            run = np.cumsum(np.r_[True, np.diff(ps) != step.value])
            longest = np.bincount(run).max() * step
        bad = ((d[['open', 'high', 'low', 'close']] <= 0).any(axis=1) | (d.high < d.low) |
               (d.open > d.high * 1.0001) | (d.open < d.low * 0.9999) |
               (d.close > d.high * 1.0001) | (d.close < d.low * 0.9999)).sum()
        rows.append(dict(pair=p, tf=tf, first=d.date.iloc[0], last=d.date.iloc[-1],
                         delisted=d.date.iloc[-1] < newest - pd.Timedelta(days=3),
                         starts_late=d.date.iloc[0] > START + pd.Timedelta(days=1),
                         candles=len(d), missing=len(m), outage_missing=len(m) - len(ps),
                         pair_missing=len(ps), longest_pair_gap_h=round(longest / pd.Timedelta(hours=1), 2),
                         duplicates=int(d.date.duplicated().sum()), nans=int(d.isna().sum().sum()), bad_prices=int(bad),
                         zero_volume_share=round((d.volume == 0).mean(), 4)))

# 5m -> 1d consistency
agree = []
for p in pairs:
    if (p, '5m') in data and (p, '1d') in data:
        a = data[(p, '5m')].set_index('date').close.resample('1D').last()
        b = data[(p, '1d')].set_index('date').close
        j = pd.concat([a, b], axis=1, keys=['r', 'd']).dropna().iloc[1:-1]
        if len(j):
            agree.append(dict(pair=p, days=len(j), agree=((j.r / j.d - 1).abs() < 0.005).mean()))
ag = pd.DataFrame(agree)

r = pd.DataFrame(rows); r.to_csv(B + '/logs/phase2_gap_report.csv', index=False)
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 100)
print('\nBy timeframe:')
print(r.groupby('tf').agg(pairs=('pair', 'size'), delisted=('delisted', 'sum'), starts_late=('starts_late', 'sum'),
                          candles=('candles', 'sum'), outage_missing=('outage_missing', 'sum'),
                          pair_missing=('pair_missing', 'sum'), dup=('duplicates', 'sum'), nans=('nans', 'sum'),
                          bad=('bad_prices', 'sum')).to_string())
worst = r[r.longest_pair_gap_h > 1].sort_values('longest_pair_gap_h', ascending=False)
print(f'\nPair-specific gaps longer than 1 hour: {len(worst)} pair/timeframe files')
print(worst[['pair', 'tf', 'pair_missing', 'longest_pair_gap_h', 'first', 'last', 'delisted']].head(25).to_string(index=False))
print('\nHigh zero-volume share (>5%, 5m):')
print(r[(r.tf == '5m') & (r.zero_volume_share > 0.05)][['pair', 'zero_volume_share', 'delisted']].to_string(index=False))
if len(ag):
    print(f'\n5m vs 1d close agreement: median {ag.agree.median():.4f}, worst {ag.agree.min():.4f} ({ag.loc[ag.agree.idxmin(), "pair"]})')
ok = (len(worst) == 0 and r[['duplicates', 'nans', 'bad_prices']].sum().sum() == 0
      and (ag.agree.min() >= 0.99 if len(ag) else False))
print('\nPASS' if ok else '\nNOT CLEAN: see above')
