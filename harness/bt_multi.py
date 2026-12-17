"""Phase 3: backtest one strategy on one period's 100 pairs, offline. Run through ./sandbox.sh.

python /bench/bt_multi.py <strategy_dir> <Class> <period A-D> [max_open_trades=5] [fee=0.003] [tag=run1] [timerange]
An optional timerange runs one slice of the period with the period's pair list (used for NostalgiaForInfinity,
which needs more than 26 GB for a whole period). The result file then carries the slice in its name and the
full trade list, so the slices can be joined into one equity curve.
fee 0.003 = 0.25% exchange fee + 0.05% slippage per order (the Phase 5 cost).
Writes results/phase3/<Class>_<period>_<tag>.json with every scalar metric Freqtrade reports,
plus a hash of the trade list so a second run can be checked for identical results.
"""
import os, sys, json, time, hashlib, resource, traceback, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/bench')
import offline_exchange  # noqa: F401  (patches Exchange before Freqtrade uses it)
from periods import PERIODS, pairs
from freqtrade.configuration import Configuration
from freqtrade.enums import RunMode
from freqtrade.optimize.backtesting import Backtesting

path, name, period = sys.argv[1:4]
mot = int(sys.argv[4]) if len(sys.argv) > 4 else 5
fee = float(sys.argv[5]) if len(sys.argv) > 5 else 0.003
tag = sys.argv[6] if len(sys.argv) > 6 else 'run1'
tr = sys.argv[7] if len(sys.argv) > 7 else PERIODS[period]
sl = f'_{tr}' if len(sys.argv) > 7 else ''
ud = '/tmp/ud'
cfg = {'exchange': {'name': 'binance', 'key': '', 'secret': '', 'pair_whitelist': pairs(period), 'pair_blacklist': []},
       'pairlists': [{'method': 'StaticPairList', 'allow_inactive': True}],
       'stake_currency': 'USDT', 'stake_amount': 'unlimited', 'tradable_balance_ratio': 0.99,
       'max_open_trades': mot, 'dry_run': True, 'dry_run_wallet': 10000, 'trading_mode': 'spot', 'margin_mode': '',
       'entry_pricing': {'price_side': 'same', 'use_order_book': False},
       'exit_pricing': {'price_side': 'same', 'use_order_book': False},
       'dataformat_ohlcv': 'feather'}
if os.environ.get('PAIRS'):  # Phase 5: e.g. PAIRS=BTC/USDT for the BTC-only 200-day baseline
    cfg['exchange']['pair_whitelist'] = os.environ['PAIRS'].split(',')
if name.startswith('NostalgiaForInfinity'):  # the authors' example settings (configs/exampleconfig.json)
    cfg.update({'grinding_enable': True, 'unfilledtimeout': {'entry': 3, 'exit': 2, 'exit_timeout_count': 0, 'unit': 'minutes'},
                'order_types': {'entry': 'limit', 'exit': 'limit', 'emergency_exit': 'limit', 'force_entry': 'limit',
                                'force_exit': 'limit', 'stoploss': 'limit', 'stoploss_on_exchange': False},
                'entry_pricing': {'price_side': 'other', 'use_order_book': False},
                'exit_pricing': {'price_side': 'other', 'use_order_book': False}})
if name == 'FixedRiskRewardLoss':
    cfg['timeframe'] = '5m'
if name.startswith('Freqai'):  # Phase 4: LightGBM, retrained every 7 days on the 90 days before (walk-forward)
    # FreqAI cannot train a coin whose data stops (delisted or renamed, e.g. RNDR in C, TON in D), so only the
    # top-20 coins with 1h data from 100 days before the period to its end are used. This favours FreqAI slightly.
    import pandas as pd
    a, b = (pd.Timestamp(x, tz='UTC') for x in tr.split('-'))
    keep = []
    for x in pairs(period):
        d = pd.read_feather(f'/bench/user_data/data/binance/{x.replace("/", "_")}-1h.feather', columns=['date'])
        if d.date.min() <= a - pd.Timedelta(days=100) and d.date.max() >= b - pd.Timedelta(hours=2):
            keep.append(x)
        if len(keep) == 20:
            break
    cfg['exchange']['pair_whitelist'] = keep
    cfg['freqai'] = {
        'enabled': True, 'purge_old_models': 2, 'train_period_days': 90, 'backtest_period_days': 7,
        'identifier': f'lgbm_{period}_{tag}',
        'feature_parameters': {'include_timeframes': ['1h', '4h'], 'include_corr_pairlist': ['BTC/USDT', 'ETH/USDT'],
                               'label_period_candles': 24, 'include_shifted_candles': 2, 'DI_threshold': 0.9,
                               'weight_factor': 0.9, 'principal_component_analysis': False,
                               'use_SVM_to_remove_outliers': False, 'indicator_periods_candles': [10, 20]},
        'data_split_parameters': {'test_size': 0.25, 'random_state': 1, 'shuffle': False},
        'model_training_parameters': {'n_estimators': 200, 'learning_rate': 0.05, 'num_leaves': 31,
                                      'verbose': -1, 'n_jobs': 4, 'random_state': 1, 'deterministic': True}}
cp = f'/tmp/cfg_{name}_{period}.json'; json.dump(cfg, open(cp, 'w'))
out = {'name': name, 'period': period, 'timerange': tr, 'fee': fee, 'max_open_trades': mot, 'tag': tag,
       'n_pairs': len(cfg['exchange']['pair_whitelist'])}
t = time.time()
try:
    args = {'config': [cp], 'strategy': name, 'strategy_path': path, 'fee': fee, 'timerange': tr,
            'user_data_dir': ud, 'datadir': ud + '/data/binance', 'export': 'none', 'backtest_cache': 'none'}
    if name.startswith('Freqai'):
        args['freqaimodel'] = 'LightGBMRegressor'
    b = Backtesting(Configuration(args, RunMode.BACKTEST).get_config()); b.start()
    r = b.results['strategy'][name]
    out.update({k: v for k, v in r.items() if isinstance(v, (int, float, str, bool)) or v is None})
    trades = [(x['pair'], str(x['open_date']), str(x['close_date']), round(x['profit_ratio'], 10)) for x in r['trades']]
    out['trades_hash'] = hashlib.sha256(json.dumps(sorted(trades)).encode()).hexdigest()[:16]
    out['pairs_traded'] = len({x[0] for x in trades})
    if sl:
        out['trades'] = [{k: x.get(k) for k in ('pair', 'open_date', 'close_date', 'profit_ratio', 'profit_abs',
                                                 'stake_amount', 'exit_reason')} for x in r['trades']]
except BaseException as e:  # noqa: BLE001
    out['err'] = repr(e)[:400]; traceback.print_exc()
out['rss_gb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
out['sec'] = round(time.time() - t)
os.makedirs('/bench/results/phase3', exist_ok=True)
json.dump(out, open(f'/bench/results/phase3/{name}_{period}{sl}_{tag}.json', 'w'), default=str)
print({k: out.get(k) for k in ['name', 'period', 'total_trades', 'profit_total', 'max_drawdown_account', 'rss_gb', 'sec', 'err']})
