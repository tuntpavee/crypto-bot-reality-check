"""Draw the README charts.
  python charts/make_charts.py <path to BTC_USDT-1d.feather> <results dir> <output dir>
Uses the same cost (0.30% per order) and next-open execution as phase5_selection/phase5_gates.py.
"""
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import pandas as pd

feather, res, out = sys.argv[1:4]
FEE = 0.003
SERIES_1, SERIES_2, MUTED = '#257de0', '#f47230', '#b4b4b4'
TEXT, TEXT_2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.size': 11, 'text.color': TEXT, 'axes.labelcolor': TEXT_2, 'xtick.color': TEXT_2,
                     'ytick.color': TEXT_2, 'axes.edgecolor': GRID, 'font.family': 'DejaVu Sans'})

# ---- 1. growth of 10,000 USDT: 200-day rule vs holding BTC, 2022-01-01 to 2026-12-15 -------------------
d = pd.read_feather(feather).set_index('date')
sig = (d.close > d.close.rolling(200).mean()).shift(1, fill_value=False)
w = d[(d.index >= '2022-01-01') & (d.index < '2026-12-15')]
cash, units, rule = 10000.0, 0.0, []
for t, r in w.iterrows():
    if sig[t] and units == 0:
        units, cash = cash * (1 - FEE) / r.open, 0.0
    elif not sig[t] and units > 0:
        cash, units = units * r.open * (1 - FEE), 0.0
    rule.append(cash + units * r.close)
rule = pd.Series(rule, index=w.index)
hold = 10000 * (1 - FEE) * w.close / w.open.iloc[0]

fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
ax.plot(hold.index, hold, color=SERIES_2, lw=2)
ax.plot(rule.index, rule, color=SERIES_1, lw=2)
for s, c, name in [(rule, SERIES_1, '200-day rule'), (hold, SERIES_2, 'Hold BTC')]:
    ax.annotate(f'{name}\n{s.iloc[-1]:,.0f} ({100 * (s.iloc[-1] / 10000 - 1):+.0f}%)', (s.index[-1], s.iloc[-1]),
                xytext=(8, 0), textcoords='offset points', va='center', color=TEXT, fontsize=10)
ax.axhline(10000, color=TEXT_2, lw=0.8, ls=(0, (3, 3)))
ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f'{v:,.0f}'))
ax.grid(axis='y', color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ('top', 'right', 'left'):
    ax.spines[sp].set_visible(False)
ax.set_ylabel('Value of 10,000 USDT')
ax.set_title('BTC 2022-2026, after 0.30% per order: the 200-day rule sat out both crashes',
             loc='left', fontsize=13, color=TEXT, pad=12)
ax.set_xlim(rule.index[0], rule.index[-1] + pd.Timedelta(days=330))
fig.tight_layout(); fig.savefig(f'{out}/btc_200day_vs_hold.png'); plt.close(fig)
print('rule', round(rule.iloc[-1]), 'hold', round(hold.iloc[-1]), 'rule maxdd', round(float((1 - rule / rule.cummax()).max()), 3))

# ---- 2. every method family, compounded over its test window ------------------------------------------
g = pd.read_csv(f'{res}/gates.csv').set_index('name')
p3 = g[g.periods == 'ABCD']
samples = p3.drop(index=[i for i in p3.index if i.startswith(('Nostalgia', 'Sma200', 'BTC hold', 'FreqaiLgbm', 'FixedRisk', 'BreakEven'))])
kr = g[g.index.str.startswith('Kronos')]
rows = [
    ('200-day rule, BTC only', g.loc['Sma200Trend BTC only (A-D)', 'compounded'], SERIES_1),
    ('NostalgiaForInfinity X8', g.loc['NostalgiaForInfinityX8 (joined slices)', 'compounded'], MUTED),
    ('Hold BTC', g.loc['BTC hold (A-D)', 'compounded'], SERIES_2),
    (f'Best of {len(samples)} sample bots', samples.compounded.max(), MUTED),
    ('Best Kronos AI model*', kr.compounded.max(), MUTED),
    (f'Median of {len(samples)} sample bots', samples.compounded.median(), MUTED),
    ('200-day rule, 100 coins', g.loc['Sma200Trend (100 coins)', 'compounded'], MUTED),
    ('FreqAI LightGBM', g.loc['FreqaiLgbmSpot', 'compounded'], MUTED),
]
fig, ax = plt.subplots(figsize=(10, 4.8), dpi=160)
y = range(len(rows))[::-1]
for yi, (name, v, c) in zip(y, rows):
    ax.barh(yi, 100 * v, color=c, height=0.62)
    ax.text(100 * v + (3 if v >= 0 else -3), yi, f'{100 * v:+.0f}%', va='center', ha='left' if v >= 0 else 'right',
            color=TEXT, fontsize=10)
ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows], color=TEXT)
ax.axvline(0, color=TEXT_2, lw=1)
ax.set_xlim(-135, 215)
ax.xaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f'{v:+.0f}%'))
ax.grid(axis='x', color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ('top', 'right', 'left'):
    ax.spines[sp].set_visible(False)
ax.tick_params(axis='y', length=0)
ax.set_title('Compounded return 2022-2026 after 0.30% per order', loc='left', fontsize=13, color=TEXT, pad=12)
fig.text(0.01, 0.01, '*Kronos was scored on unseen data only: Aug 2025 - Dec 2026. Holding its 10 coins lost 68% there.',
         color=TEXT_2, fontsize=9)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f'{out}/returns_by_method.png'); plt.close(fig)
for r in rows:
    print(r[0], round(100 * r[1], 1))
