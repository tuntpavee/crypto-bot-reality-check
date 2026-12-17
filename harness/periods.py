"""The four separate test periods (fixed before any Phase 3 result was seen) and their pair lists.

Each period trades the 100 USDT pairs with the highest quote volume in the 30 days
before it starts, delisted coins included. This follows NostalgiaForInfinity's advice
(80-100 pairs, volume-based) without using any knowledge from inside the period.
Run `python periods.py` (trusted, ./dock.sh) to write user_data/pairs_period_<P>.json
and to build 12h candles from 1h ones (Binance 12h candles start 00:00 and 12:00 UTC).
"""
import os, glob, json

B = os.environ.get('BENCH', os.getcwd())
PERIODS = {'A': '20220101-20230401', 'B': '20230401-20240701', 'C': '20240701-20251001', 'D': '20251001-20261215'}
N_PAIRS = 100


def pairs(p):
    return json.load(open(f'{B}/user_data/pairs_period_{p}.json'))


if __name__ == '__main__':
    import pandas as pd
    D = B + '/user_data/data/binance'
    daily = {os.path.basename(f)[:-len('-1d.feather')].replace('_', '/'): pd.read_feather(f).set_index('date')
             for f in glob.glob(D + '/*-1d.feather')}
    for p, tr in PERIODS.items():
        start = pd.Timestamp(tr[:8], tz='UTC'); w0 = start - pd.Timedelta(days=30)
        vol = {}
        for pair, d in daily.items():
            w = d[(d.index >= w0) & (d.index < start)]
            if len(w) >= 28:
                vol[pair] = float((w.close * w.volume).sum())
        top = sorted(vol, key=vol.get, reverse=True)[:N_PAIRS]
        json.dump(top, open(f'{B}/user_data/pairs_period_{p}.json', 'w'))
        ends = [daily[x].index[-1] for x in top]
        print(p, tr, len(vol), 'eligible,', len(top), 'chosen, delisted later:',
              sum(e < pd.Timestamp(tr[9:], tz='UTC') for e in ends), ', top 5:', top[:5])
    n = 0
    for f in glob.glob(D + '/*-1h.feather'):
        d = pd.read_feather(f).set_index('date')
        x = d.resample('12h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
        x = x[x.index + pd.Timedelta('12h') <= d.index[-1] + pd.Timedelta('1h')]  # drop an unfinished last candle
        x.reset_index().to_feather(f.replace('-1h.feather', '-12h.feather')); n += 1
    print('12h files built:', n)
