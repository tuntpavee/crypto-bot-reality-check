"""Compare Phase 3 run1 and run2 result files: same trades (hash), same profit, same trade count."""
import glob, json, os
B = os.environ.get('BENCH', os.getcwd())
same = diff = 0
for f2 in sorted(glob.glob(f'{B}/results/phase3/*_run2.json')):
    f1 = f2.replace('_run2.json', '_run1.json')
    if not os.path.exists(f1):
        print('no run1 for', os.path.basename(f2)); continue
    a, b = json.load(open(f1)), json.load(open(f2))
    keys = ('trades_hash', 'total_trades', 'profit_total', 'err')
    if all(a.get(k) == b.get(k) for k in keys):
        same += 1
    else:
        diff += 1; print('DIFF', os.path.basename(f2), {k: (a.get(k), b.get(k)) for k in keys if a.get(k) != b.get(k)})
print(f'{same} identical, {diff} different')
