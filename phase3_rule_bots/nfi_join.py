"""Join NostalgiaForInfinityX8 slice results into one result per period.

python nfi_join.py [tag]
Each slice starts with 10,000 USDT, so the period return is the product of slice returns. Drawdown is taken on
the closed-trade equity curve across all slices (like Freqtrade's account drawdown, so it understates the
drawdown of open positions). Trades closed at a slice end are counted separately (exit_reason force_exit).
"""
import glob, json, os, sys
B = os.environ.get('BENCH', os.getcwd())
tag = sys.argv[1] if len(sys.argv) > 1 else 'run1'
rows = []
for p in 'ABCD':
    fs = sorted(glob.glob(f'{B}/results/phase3/NostalgiaForInfinityX8_{p}_2*_{tag}.json'))
    if len(fs) != 4:
        print(p, f'{len(fs)}/4 slices done'); continue
    eq, peak, mdd, n, forced, wins, rss = 1.0, 1.0, 0.0, 0, 0, 0, 0
    for f in fs:
        r = json.load(open(f)); rss = max(rss, r.get('rss_gb', 0))
        if r.get('err'):
            print(p, os.path.basename(f), 'ERR', r['err']); break
        start = eq
        for t in sorted(r['trades'], key=lambda t: t['close_date']):
            eq += start * t['profit_abs'] / 10000
            peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
            n += 1; forced += t['exit_reason'] == 'force_exit'; wins += t['profit_abs'] > 0
    rows.append({'period': p, 'profit_total': round(eq - 1, 4), 'max_drawdown_closed': round(mdd, 4), 'trades': n,
                 'win_rate': round(wins / max(n, 1), 3), 'force_exits': forced, 'max_rss_gb': rss})
    print(rows[-1])
json.dump(rows, open(f'{B}/results/phase3/NostalgiaForInfinityX8_joined_{tag}.json', 'w'))
