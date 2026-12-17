"""Side test: does the 200-day rule hold up outside Bitcoin?

Same rule as check_sma200.py: hold while yesterday's daily close is above its
200-day average, otherwise cash (earning nothing). Enter and exit at the next
day's open. Long only, no leverage, no tuning. The asset list and periods were
fixed before looking at any result.

Data: Yahoo Finance daily candles via its public chart endpoint (no key).
Prices are split- and dividend-adjusted where Yahoo provides adjclose
(ETFs), so buy-and-hold includes dividends. Yahoo has no usable history for the ^SET.BK index, so the SET50 ETF TDEX stands in.
Costs are per order: 0.30% (the plan's crypto cost, 0.25% fee + 0.05% slippage)
and 0.05% (roughly a low-cost broker for ETFs or FX).
Writes logs/cross_asset_sma200.csv and data to user_data/cross_asset/.
"""
import os, sys, json, time, urllib.request
import pandas as pd, numpy as np

B = os.environ.get('BENCH', os.getcwd())
OUT = B + '/user_data/cross_asset'; os.makedirs(OUT, exist_ok=True)
ASSETS = {  # name: (yahoo symbol, group)
    'Gold (GLD ETF)': ('GLD', 'gold'),
    'S&P 500 (SPY ETF)': ('SPY', 'stocks'),
    'Nasdaq 100 (QQQ ETF)': ('QQQ', 'stocks'),
    'Thai SET50 (TDEX ETF)': ('TDEX.BK', 'stocks'),  # ^SET.BK: Yahoo returned only 1 day of history
    'USD/THB': ('THB=X', 'forex'),
    'EUR/USD': ('EURUSD=X', 'forex'),
    'USD/JPY': ('JPY=X', 'forex'),
    'GBP/USD': ('GBPUSD=X', 'forex'),
    'Bitcoin (BTC-USD)': ('BTC-USD', 'crypto, for comparison'),
}
PERIODS = [('2013-01-01', '2017-12-31'), ('2018-01-01', '2021-12-31'), ('2022-01-01', '2026-12-15')]
FEES = [0.003, 0.0005]


def fetch(sym):
    f = f"{OUT}/{sym.replace('^', '').replace('=', '_')}.csv"
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < 86400:
        return pd.read_csv(f, index_col=0, parse_dates=True)
    url = (f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}'
           f'?period1=946684800&period2={int(time.time())}&interval=1d&events=div,split')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    for i in range(5):
        try:
            j = json.load(urllib.request.urlopen(req, timeout=60)); break
        except Exception as e:  # noqa: BLE001
            print('retry', sym, e, file=sys.stderr); time.sleep(3 + 5 * i)
    r = j['chart']['result'][0]; q = r['indicators']['quote'][0]
    d = pd.DataFrame({'open': q['open'], 'close': q['close']},
                     index=pd.to_datetime(r['timestamp'], unit='s').normalize())
    adj = r['indicators'].get('adjclose', [{}])[0].get('adjclose')
    if adj is not None:  # scale open by the same adjustment factor as close
        k = pd.Series(adj, index=d.index) / d.close
        d['open'] *= k; d['close'] *= k
    d = d[~d.index.duplicated(keep='last')].dropna()
    d = d[(d.open > 0) & (d.close > 0)]
    d.to_csv(f); return d


def sim(o, c, n, fee, a, b):
    """Identical logic to check_sma200.sim (signal from yesterday's close, trade at today's open)."""
    s = (c > c.rolling(n).mean()).astype(int).shift(1).fillna(0)[a:b]
    r = (o.shift(-1) / o - 1).fillna(0)[a:b]
    tr = s.diff().abs().fillna(s.iloc[0]); e = ((1 + s * r) * (1 - fee * tr)).cumprod()
    trades = int((s.diff() == 1).sum() + (s.iloc[0] == 1))
    hold = c[a:b] / o[a:b].iloc[0]
    return dict(ret=e.iloc[-1] - 1, dd=(e / e.cummax() - 1).min(), trades=trades, time_in=s.mean(),
                hold=hold.iloc[-1] - 1, holddd=(hold / hold.cummax() - 1).min())


rows = []
for name, (sym, grp) in ASSETS.items():
    d = fetch(sym)
    flat = (d.open == d.close).mean()  # sanity check: Yahoo FX opens are sometimes copies of the close
    for a, b in PERIODS:
        if d.index[0] > pd.Timestamp(a) - pd.Timedelta(days=300):
            rows.append(dict(asset=name, group=grp, period=f'{a[:4]}-{b[:4]}', note='not enough history')); continue
        for fee in FEES:
            m = sim(d.open, d.close, 200, fee, a, b)
            calmar = lambda ret, dd, yrs: ((1 + ret) ** (1 / yrs) - 1) / abs(dd) if dd < 0 else np.nan
            yrs = (min(pd.Timestamp(b), d.index[-1]) - pd.Timestamp(a)).days / 365.25
            rows.append(dict(asset=name, group=grp, period=f'{a[:4]}-{b[:4]}', cost=fee, **m,
                             rule_ret_per_dd=calmar(m['ret'], m['dd'], yrs),
                             hold_ret_per_dd=calmar(m['hold'], m['holddd'], yrs),
                             flat_open_share=round(flat, 3), first=d.index[0].date(), last=d.index[-1].date()))

df = pd.DataFrame(rows); df.to_csv(B + '/logs/cross_asset_sma200.csv', index=False)
pd.set_option('display.width', 220); pd.set_option('display.max_rows', 200)
v = df[df.cost == 0.003].copy()
for k in ['ret', 'dd', 'hold', 'holddd', 'time_in']:
    v[k] = (100 * v[k]).round(0)
v['beats_hold_ret_per_dd'] = v.rule_ret_per_dd > v.hold_ret_per_dd
print(v[['asset', 'period', 'ret', 'hold', 'dd', 'holddd', 'trades', 'time_in', 'beats_hold_ret_per_dd', 'flat_open_share']]
      .to_string(index=False))
if 'note' in df.columns:
    print('\nSkipped (not enough history):', df[df.note.notna()][['asset', 'period']].values.tolist())
