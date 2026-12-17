"""Phase 5: score every Phase 3/4 result against the selection gates (CLAUDE.md).

Gates (costs 0.25% fee + 0.05% slippage = 0.30% per order, already in every result):
  1. profitable: the four periods compounded end above the start
  2. return / max drawdown beats BOTH buy-and-hold and Sma200Trend in at least 3 of 4 periods
  3. 100+ trades across all coins and periods
  4. max drawdown under 40% in every period

Baselines are computed here from daily candles, marked to market every day:
  - BTC hold: buy at the period's first open, sell at its last close, 0.30% each way
  - Sma200Trend on BTC alone: long while the daily close is above its 200-day average, cash otherwise;
    the signal at a close is traded at the next open, 0.30% per order. Cross-checked against Freqtrade
    (results/phase3/Sma200Trend_*_btc.json).
  - Equal-weight hold of the period's coins: shown for reference only.
Freqtrade's max_drawdown_account is measured on closed trades, which understates a candidate's drawdown
compared with the daily marked-to-market baselines. That favours the candidates, so a fail is not an artefact.
Kronos uses four consecutive shorter periods K1-K4 (too little unseen data for four long ones).

Run: ./dock.sh bash -c ". .venv/bin/activate && python phase5_gates.py"
"""
import glob, json, os
import pandas as pd
from periods import PERIODS, pairs

B = os.environ.get('BENCH', os.getcwd())
D = f'{B}/user_data/data/binance'
FEE = 0.003
KP = {'K1': '20250817-20251215', 'K2': '20251215-20260415', 'K3': '20260415-20260815', 'K4': '20260815-20261215'}


def daily(pair):
    return pd.read_feather(f'{D}/{pair.replace("/", "_")}-1d.feather').set_index('date')


def span(tr):
    return pd.Timestamp(tr[:8], tz='UTC'), pd.Timestamp(tr[9:], tz='UTC')


def stats(eq):
    eq = pd.Series(eq)
    return float(eq.iloc[-1] / eq.iloc[0] - 1), float((1 - eq / eq.cummax()).max())


def hold(d, tr):
    a, b = span(tr)
    w = d[(d.index >= a) & (d.index < b)]
    if len(w) < 2:
        return None
    eq = [1.0] + list((1 - FEE) * w.close / w.open.iloc[0])
    eq[-1] *= (1 - FEE)
    return stats(eq)


def sma200(d, tr):
    a, b = span(tr)
    sig = (d.close > d.close.rolling(200).mean()).shift(1).fillna(False)  # yesterday's close decides today's open
    w = d[(d.index >= a) & (d.index < b)]
    cash, units, eq, n = 1.0, 0.0, [1.0], 0
    for t, r in w.iterrows():
        if sig[t] and units == 0:
            units, cash, n = cash * (1 - FEE) / r.open, 0.0, n + 1
        elif not sig[t] and units > 0:
            cash, units = units * r.open * (1 - FEE), 0.0
        eq.append(cash + units * r.close)
    if units > 0:
        eq[-1] = units * w.close.iloc[-1] * (1 - FEE)
    return (*stats(eq), n)


def ew_hold(plist, tr):
    a, b = span(tr)
    cols = {}
    for p in plist:
        try:
            w = daily(p)
        except FileNotFoundError:
            continue
        w = w[(w.index >= a) & (w.index < b)]
        if len(w):
            cols[p] = w.close / w.open.iloc[0]
    df = pd.DataFrame(cols).ffill()  # a delisted coin keeps its last price
    eq = [1.0] + list(df.mean(axis=1) * (1 - FEE))
    eq[-1] *= (1 - FEE)
    return stats(eq)


btc = daily('BTC/USDT')
base = {}
for p, tr in {**PERIODS, **KP}.items():
    h, s = hold(btc, tr), sma200(btc, tr)
    base[p] = {'btc_hold_ret': h[0], 'btc_hold_dd': h[1], 'sma_btc_ret': s[0], 'sma_btc_dd': s[1], 'sma_btc_trades': s[2]}
    if p in PERIODS:
        e = ew_hold(pairs(p), tr)
        base[p].update({'ew_hold_ret': e[0], 'ew_hold_dd': e[1]})
    ft = glob.glob(f'{B}/results/phase3/Sma200Trend_{p}_btc.json') or \
        glob.glob(f'{B}/results/phase3/Sma200Trend_D_{tr}_btc.json')
    if ft:
        f = json.load(open(ft[0]))
        base[p].update({'ft_sma_btc_ret': f['profit_total'], 'ft_sma_btc_trades': f['total_trades']})


def ratio(r, dd):
    return r / max(dd, 0.01)


def gate(name, per):  # per: {period: (ret, dd, trades)}
    beats = 0
    for p, (r, dd, _) in per.items():
        b = base[p]
        if ratio(r, dd) > ratio(b['btc_hold_ret'], b['btc_hold_dd']) and ratio(r, dd) > ratio(b['sma_btc_ret'], b['sma_btc_dd']):
            beats += 1
    comp = 1.0
    for r, _, _ in per.values():
        comp *= 1 + r
    trades = sum(x[2] for x in per.values())
    maxdd = max(x[1] for x in per.values())
    g = {'name': name, 'periods': ''.join(per), 'compounded': round(comp - 1, 4), 'beats_both': beats,
         'trades': trades, 'worst_dd': round(maxdd, 4)}
    g.update({f'ret_{p}': round(r, 4) for p, (r, _, _) in per.items()})
    g.update({'g1_profit': comp > 1, 'g2_beats3of4': beats >= 3, 'g3_trades100': trades >= 100, 'g4_dd40': maxdd < 0.40})
    g['passes'] = g['g1_profit'] and g['g2_beats3of4'] and g['g3_trades100'] and g['g4_dd40']
    return g


rows = []
by = {}
for f in glob.glob(f'{B}/results/phase3/*_run1.json'):
    r = json.load(open(f))
    if not isinstance(r, dict) or r.get('err') or 'timerange' in r and r['timerange'] != PERIODS.get(r['period']):
        continue
    by.setdefault(r['name'], {})[r['period']] = (r['profit_total'], r['max_drawdown_account'], r['total_trades'])
for n, per in by.items():
    if len(per) == 4:
        rows.append(gate(n + (' (100 coins)' if n == 'Sma200Trend' else ''), dict(sorted(per.items()))))
nfi = json.load(open(f'{B}/results/phase3/NostalgiaForInfinityX8_joined_run1.json'))
rows.append(gate('NostalgiaForInfinityX8 (joined slices)',
                 {x['period']: (x['profit_total'], x['max_drawdown_closed'], x['trades']) for x in nfi}))
kt = pd.read_csv(f'{B}/results/phase4/kronos_trading.csv')
for (m, tf, rule, thr), g in kt[kt.period != 'all'].groupby(['model', 'tf', 'rule', 'thr'], dropna=False):
    n_all = kt[(kt.model == m) & (kt.tf == tf) & (kt.rule == rule) & (kt.period == 'all') &
               ((kt.thr == thr) | (kt.thr.isna() & pd.isna(thr)))].entries.iloc[0]
    per = {x.period: (x.return_pct / 100, x.max_dd_pct / 100, 0) for x in g.itertuples()}
    k = list(per)[0]; per[k] = (per[k][0], per[k][1], int(n_all))  # entries are only reported in total
    label = f'Kronos {m} {tf} thr {thr}' if rule == 'kronos' else f'{rule} {tf} (10 coins)'
    rows.append(gate(label, per))
# the baselines themselves, for the record
for lab, kr, kd, ks in [('BTC hold', 'btc_hold_ret', 'btc_hold_dd', None), ('Sma200Trend BTC only', 'sma_btc_ret', 'sma_btc_dd', 'sma_btc_trades')]:
    for ps in (list(PERIODS), list(KP)):
        rows.append(gate(f'{lab} ({ps[0]}-{ps[-1]})', {p: (base[p][kr], base[p][kd], base[p][ks] if ks else 1) for p in ps}))

os.makedirs(f'{B}/results/phase5', exist_ok=True)
out = pd.DataFrame(rows).sort_values(['passes', 'beats_both', 'compounded'], ascending=False)
out.to_csv(f'{B}/results/phase5/gates.csv', index=False)
pd.DataFrame(base).T.round(4).to_csv(f'{B}/results/phase5/baselines.csv')
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
print(pd.DataFrame(base).T.round(3))
print(out[['name', 'periods', 'compounded', 'beats_both', 'trades', 'worst_dd', 'g1_profit', 'g2_beats3of4', 'g3_trades100', 'g4_dd40', 'passes']].to_string(index=False))
print('PASSING:', int(out.passes.sum()), 'of', len(out))
