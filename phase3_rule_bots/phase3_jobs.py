"""Print Phase 3 backtest jobs, one per line: <strategy_dir> <Class> <period> <max_open_trades> <fee> <tag>

python phase3_jobs.py light|heavy|nfi [tag]
light = sample strategies on 1h/4h/12h/1d; heavy = 5m/15m; nfi = NostalgiaForInfinityX8.
1m strategies are left out: there is no 1m data for the alt coins (their BTC-only results are in
reference_results.csv). Skips jobs whose result file already exists, so a rerun resumes.
"""
import os, re, sys, glob

B = os.environ.get('BENCH', os.getcwd())
S = B + '/dl/freqtrade-strategies/user_data/strategies'
SKIP = {'DoesNothingStrategy', 'InformativeSample', 'multi_tf', 'Freqtrade_backtest_validation_freqtrade1',
        'AlmgrenChrissStrategy', 'TWAPStrategy'}  # same skip list as list_strategies.py
which, tag = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'run1')
jobs = []
if which == 'nfi':
    jobs = [('/bench/dl/NostalgiaForInfinity', 'NostalgiaForInfinityX8', 6)]
else:
    for d in (S, S + '/berlinguyinca'):
        for f in sorted(glob.glob(d + '/*.py')):
            t = open(f).read(); m = re.findall(r'^class (\w+)\(IStrategy', t, re.M)
            if not m or os.path.basename(f)[:-3] in SKIP or re.search(r'can_short\s*(:\s*bool\s*)?=\s*True', t):
                continue
            tf = re.search(r'^\s+timeframe\s*(?::\s*str\s*)?=\s*[\'"](\w+)[\'"]', t, re.M)
            tf = tf.group(1) if tf else '5m'
            if tf == '1m':
                continue
            heavy = tf in ('5m', '15m')
            if (which == 'heavy') == heavy:
                jobs.append((d.replace(B, '/bench'), m[0], 5))
for path, name, mot in jobs:
    for p in 'ABCD':
        if not os.path.exists(f'{B}/results/phase3/{name}_{p}_{tag}.json'):
            print(path, name, p, mot, 0.003, tag)
