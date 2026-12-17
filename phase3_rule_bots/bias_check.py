"""Phase 3: Freqtrade lookahead-analysis and recursive-analysis, offline. Run through ./sandbox.sh.

python /bench/bias_check.py <lookahead|recursive> <strategy_dir> <Class> <period A-D> [n_pairs=100]
Uses the period's pair list (the first n_pairs by volume) and the same settings as bt_multi.py.
lookahead writes results/phase3_bias/<Class>_<period>_lookahead.csv; both print a table to the log.
"""
import os, sys, json
sys.path.insert(0, '/bench')
import offline_exchange  # noqa: F401
from periods import PERIODS, pairs
from freqtrade.main import main

mode, path, name, period = sys.argv[1:5]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 100
cfg = {'exchange': {'name': 'binance', 'key': '', 'secret': '', 'pair_whitelist': pairs(period)[:n], 'pair_blacklist': []},
       'pairlists': [{'method': 'StaticPairList', 'allow_inactive': True}],
       'stake_currency': 'USDT', 'stake_amount': 'unlimited', 'tradable_balance_ratio': 0.99,
       'max_open_trades': 5, 'dry_run': True, 'dry_run_wallet': 10000, 'trading_mode': 'spot', 'margin_mode': '',
       'entry_pricing': {'price_side': 'same', 'use_order_book': False},
       'exit_pricing': {'price_side': 'same', 'use_order_book': False},
       'dataformat_ohlcv': 'feather'}
if name == 'FixedRiskRewardLoss':
    cfg['timeframe'] = '5m'
cp = f'/tmp/cfg_{name}_{period}_{mode}.json'; json.dump(cfg, open(cp, 'w'))
os.makedirs('/bench/results/phase3_bias', exist_ok=True)
args = [f'{mode}-analysis', '-c', cp, '--strategy', name, '--strategy-path', path, '--timerange', PERIODS[period],
        '--userdir', '/tmp/ud', '--datadir', '/tmp/ud/data/binance']
if mode == 'lookahead':  # recursive-analysis takes no fee
    args += ['--fee', '0.003', '--lookahead-analysis-exportfilename', f'/bench/results/phase3_bias/{name}_{period}_lookahead.csv']
sys.exit(main(args))
