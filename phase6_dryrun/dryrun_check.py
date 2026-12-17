"""Phase 6 check: do the dry-run trades match a backtest of the same days? Pass = 90%+ match.

Run on Ubuntu (needs the network for fresh BTC candles):
  ./dock.sh bash -c ". .venv/bin/activate && python dryrun_check.py"
Steps: download BTC/USDT 1d candles into dryrun/data, backtest Sma200TrendLive from the dry run's start to
the last closed candle with the same config (fee 0.3%, same wallet), then pair trades up. A dry-run trade
matches a backtest trade when both open within one day of each other and both close within one day of
each other (or both are still open). Score = matched / max(dry-run trades, backtest trades).
Writes dryrun/check_<date>.json. Uses only public market data and the local dry-run database.
"""
import json, os, sqlite3, subprocess, sys
from datetime import datetime, timedelta, timezone

B = os.path.dirname(os.path.abspath(__file__))
DR = f'{B}/dryrun'
start = datetime.fromisoformat(open(f'{DR}/STARTED_UTC').read().strip().replace('Z', '+00:00'))
if os.environ.get('CHECK_START'):  # test only: pretend the dry run started on this date (YYYYMMDD)
    start = datetime.strptime(os.environ['CHECK_START'], '%Y%m%d').replace(tzinfo=timezone.utc)
now = datetime.now(timezone.utc)
cfg = json.load(open(f'{DR}/config.json'))
assert cfg['dry_run'] is True and not cfg['exchange']['key'], 'not a keyless dry run'

# 1. dry-run trades
db = sqlite3.connect(f'file:{DR}/tradesv3.dryrun.sqlite?mode=ro', uri=True)
dry = [dict(zip(['pair', 'open', 'close', 'open_rate', 'close_rate', 'exit_reason', 'profit_ratio'], r)) for r in
       db.execute('select pair, open_date, close_date, open_rate, close_rate, exit_reason, close_profit from trades order by open_date')]

# 2. backtest of the same days (startup candles are loaded before the start automatically)
tr = f'{start:%Y%m%d}-{now:%Y%m%d}'
dl_start = (start - timedelta(days=260)).strftime('%Y%m%d')
subprocess.run(['freqtrade', 'download-data', '--exchange', 'binance', '--pairs', 'BTC/USDT', '-t', '1d',
                '--timerange', f'{dl_start}-', '--userdir', DR, '--datadir', f'{DR}/data', '--data-format-ohlcv', 'feather',
                '--config', f'{DR}/config.json'], check=True, capture_output=True)
bt_cfg = dict(cfg, dry_run_wallet=cfg['dry_run_wallet'])
cp = '/tmp/dryrun_check_cfg.json'; json.dump(bt_cfg, open(cp, 'w'))
out = f'/tmp/dryrun_check_bt'
os.makedirs(out, exist_ok=True)
r = subprocess.run(['freqtrade', 'backtesting', '--config', cp, '--strategy', 'Sma200TrendLive', '--strategy-path', f'{B}/strat',
                    '--userdir', DR, '--datadir', f'{DR}/data', '--timerange', tr, '--fee', str(cfg['fee']),
                    '--export', 'trades', '--backtest-directory', out, '--cache', 'none'], capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-2000:])
last = json.load(open(f'{out}/.last_result.json'))['latest_backtest']
import zipfile
z = zipfile.ZipFile(f'{out}/{last}')
res = json.loads(z.read(next(n for n in z.namelist() if n.endswith('.json') and '_config' not in n and 'market_change' not in n)))
bt = [{'pair': t['pair'], 'open': t['open_date'], 'close': None if t.get('exit_reason') == 'force_exit' else t['close_date'],
       'exit_reason': t['exit_reason'], 'profit_ratio': t['profit_ratio']} for t in res['strategy']['Sma200TrendLive']['trades']]


# 3. pair them up
def ts(x):
    if x is None:
        return None
    d = datetime.fromisoformat(str(x).replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def near(a, b):
    a, b = ts(a), ts(b)
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= timedelta(days=1))


used, matched = set(), []
for d in dry:
    for i, b in enumerate(bt):
        if i not in used and d['pair'] == b['pair'] and near(d['open'], b['open']) and near(d['close'], b['close']):
            used.add(i); matched.append((d, b)); break
n = max(len(dry), len(bt))
score = len(matched) / n if n else None
report = {'checked_utc': now.isoformat(), 'window': tr, 'dry_trades': len(dry), 'backtest_trades': len(bt),
          'matched': len(matched), 'match_share': score,
          'verdict': 'no trades yet: nothing to compare' if n == 0 else ('PASS' if score >= 0.9 else 'FAIL'),
          'dry': dry, 'backtest': bt}
json.dump(report, open(f'{DR}/check_{now:%Y%m%d}.json', 'w'), indent=1, default=str)
print({k: report[k] for k in ('window', 'dry_trades', 'backtest_trades', 'matched', 'match_share', 'verdict')})
