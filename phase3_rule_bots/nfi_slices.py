"""Print NostalgiaForInfinityX8 slice jobs for bt_multi.py: each period cut into 4 equal slices. Skips finished ones.
python nfi_slices.py [tag]"""
import sys, os, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from periods import PERIODS
tag = sys.argv[1] if len(sys.argv) > 1 else 'run1'
B = os.environ.get('BENCH', os.getcwd())
for p, tr in PERIODS.items():
    a, b = (dt.datetime.strptime(x, '%Y%m%d') for x in tr.split('-'))
    cuts = [a + (b - a) * i / 4 for i in range(5)]
    for i in range(4):
        r = f'{cuts[i]:%Y%m%d}-{cuts[i+1]:%Y%m%d}'
        if not os.path.exists(f'{B}/results/phase3/NostalgiaForInfinityX8_{p}_{r}_{tag}.json'):
            print('/bench/dl/NostalgiaForInfinity', 'NostalgiaForInfinityX8', p, 6, 0.003, tag, r)
