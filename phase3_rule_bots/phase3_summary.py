import json, glob, sys
tag = sys.argv[1] if len(sys.argv) > 1 else 'run1'
rows = [json.load(open(f)) for f in sorted(glob.glob(f'results/phase3/*_{tag}.json'))]
err = [r for r in rows if r.get('err')]
print(len(rows), 'results,', len(err), 'errors')
for r in err: print('  ERR', r['name'], r['period'], r['err'][:150])
by = {}
for r in rows:
    if not r.get('err'): by.setdefault(r['name'], {})[r['period']] = r
print(f"{'strategy':28s} {'tf':4s} " + ' '.join(f'{p:>16s}' for p in 'ABCD') + '  (profit% / trades)')
for n, d in sorted(by.items(), key=lambda kv: -sum(v.get('profit_total', -9) for v in kv[1].values())):
    tf = next(iter(d.values())).get('timeframe', '')
    print(f'{n:28s} {tf:4s} ' + ' '.join(f"{100*d[p]['profit_total']:+8.1f}%/{d[p]['total_trades']:<6d}" if p in d else f"{'-':>16s}" for p in 'ABCD'))
print('max rss GB', max((r.get('rss_gb') or 0) for r in rows), ' max sec', max((r.get('sec') or 0) for r in rows))
