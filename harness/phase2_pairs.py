"""Phase 2: build the pair list.

Start from NostalgiaForInfinity's static Binance spot backtest list, then add USDT
pairs that Binance has since delisted, so the test is not limited to survivors.
A delisted pair is added when its daily candles show it traded for at least
180 days inside the test window with a median daily volume of 1M USDT or more.
Writes user_data/pairs_phase2.json and logs/phase2_pairs.csv. Public endpoints only.
Run with the system python3 (standard library only).
"""
import json, re, csv, sys, time, urllib.request, datetime as dt

NFI = 'dl/NostalgiaForInfinity/configs/pairlist-backtest-static-binance-spot-usdt.json'
START = dt.datetime(2021, 12, 1, tzinfo=dt.timezone.utc)
STABLE = {'USDC', 'BUSD', 'TUSD', 'USDP', 'FDUSD', 'DAI', 'UST', 'PAX', 'SUSD', 'EUR', 'GBP', 'AUD',
          'USDS', 'USDSB', 'AEUR', 'EURI', 'USDE', 'XUSD', 'BFUSD', 'RLUSD', 'USD1', 'TRY', 'BRL'}
LEVERAGED = re.compile(r'(UP|DOWN|BULL|BEAR)$')


def get(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print('retry', url, e, file=sys.stderr); time.sleep(2 + 3 * i)
    raise RuntimeError(url)


def daily(sym):
    out, start = [], int(START.timestamp() * 1000)
    while True:
        k = get(f'https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d&startTime={start}&limit=1000')
        out += k
        if len(k) < 1000:
            return out
        start = k[-1][0] + 86400000


nfi = json.loads(re.sub(r'//.*', '', open(NFI).read()))['exchange']['pair_whitelist']
info = get('https://api.binance.com/api/v3/exchangeInfo')['symbols']
spot = {s['symbol']: s for s in info if s['quoteAsset'] == 'USDT'}  # api.binance.com is the spot API
rows = []
for p in nfi:
    s = spot.get(p.replace('/', ''))
    rows.append(dict(pair=p, source='nfi', status=s['status'] if s else 'missing'))

cand = [s for s in spot.values() if s['status'] != 'TRADING' and s['baseAsset'] not in STABLE
        and not LEVERAGED.search(s['baseAsset']) and f"{s['baseAsset']}/USDT" not in nfi]
print(len(spot), 'USDT symbols,', len(cand), 'non-trading candidates', file=sys.stderr)
for s in cand:
    k = daily(s['symbol']); time.sleep(0.1)
    if not k:
        continue
    vols = sorted(float(x[7]) for x in k)
    med = vols[len(vols) // 2]
    first = dt.datetime.fromtimestamp(k[0][0] / 1000, dt.timezone.utc).date()
    last = dt.datetime.fromtimestamp(k[-1][0] / 1000, dt.timezone.utc).date()
    keep = len(k) >= 180 and med >= 1e6
    rows.append(dict(pair=f"{s['baseAsset']}/USDT", source='delisted', status=s['status'], first=first, last=last,
                     days=len(k), median_usdt_vol=round(med), kept=keep))

pairs = [r['pair'] for r in rows if r['source'] == 'nfi' and r['status'] != 'missing'] + \
        [r['pair'] for r in rows if r['source'] == 'delisted' and r['kept']]
with open('logs/phase2_pairs.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['pair', 'source', 'status', 'first', 'last', 'days', 'median_usdt_vol', 'kept'])
    w.writeheader(); w.writerows(rows)
json.dump({'exchange': {'pair_whitelist': pairs}}, open('user_data/pairs_phase2.json', 'w'), indent=1)
nf = [r for r in rows if r['source'] == 'nfi']
print('NFI pairs:', len(nf), 'trading', sum(r['status'] == 'TRADING' for r in nf),
      'inactive', sum(r['status'] not in ('TRADING', 'missing') for r in nf), 'missing',
      [r['pair'] for r in nf if r['status'] == 'missing'])
print('NFI inactive:', [r['pair'] for r in nf if r['status'] not in ('TRADING', 'missing')])
print('Delisted added:', [r['pair'] for r in rows if r.get('kept')])
print('Total pairs:', len(pairs))
