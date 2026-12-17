# Phase 3: rule-based bots (finished 2026-12-17)

Verdict: the repeat-run pass rule is met (identical trades on rerun). No rule-based bot is a candidate: none made money in 3 of 4 periods.

## Setup
- 4 periods: A 2022-01-01→2023-04-01, B 2023-04-01→2024-07-01, C 2024-07-01→2025-10-01, D 2025-10-01→2026-12-15.
- Each period trades the top 100 Binance USDT pairs by 30-day volume before it starts, delisted coins included (`periods.py`).
- Cost 0.30% per order: 0.25% fee plus 0.05% slippage. Wallet 10,000 USDT.
- Samples: 5 open trades, all-in stake. NostalgiaForInfinityX8: 6 open trades, with the authors' example settings.
- The plan's limit of 2 trades at 10% each is not applied yet.
- Every job runs in `sandbox.sh`: no network, read-only code, memory cap.
- Scripts and outputs:
  - Scripts: `bt_multi.py`, `phase3_jobs.py`, `run_phase3.sh`.
  - Results: `results/phase3/*.json`. Logs: `logs/phase3/`.
- 1m strategies are left out because there is no 1m data for the other coins. Their BTC-only results are in reference_results.csv.

## Sample strategies (45 run, 180 jobs)
- 43 ran. All lost money overall, and 38 lost more than 50% in every period.
- GodStra failed to load (numpy import error). Heracles failed with "mismatching length". Both match the starter results.
- Strategies that made money in some periods:

| Strategy | A | B | C | D |
|---|---|---|---|---|
| PatternRecognition (1d) | −40% | +37% | +144% | −65% |
| CustomStoplossWithPSAR (1h) | −78% | +13% | +138% | −75% |
| FixedRiskRewardLoss (5m) | −59% | +143% | +110% | −71% |

- **FixedRiskRewardLoss is invalid.** Its custom stop calls `DatetimeIndex.get_loc(method=...)`, which current pandas removed. The call fails on every candle (about 1.3M errors per period), so the strategy just bought 5 coins and held them through each period.
- ADXMomentum is profitable before fees in every period and loses after them (−24 / −88 / −45 / −94%).
- BreakEven made 0 trades.
- Benchmarks:

| Period | A | B | C | D |
|---|---|---|---|---|
| Equal-weight hold of the 100 coins | −72.5% | +25.0% | −26.1% | −74.2% |
| BTC hold | −38% | +121% | +82% | −60% |

## NostalgiaForInfinityX8
- A whole period ran out of memory at the 26 GB cap and was killed (exit 137).
- Each period was therefore run as 4 slices of about 3.5 months (`run_nfi_slices.sh`, joined by `nfi_join.py`). Each slice uses about 9.5 GB and runs 9–25 minutes.

| Period | Profit | Closed-trade drawdown | Trades | Win rate | Closed at slice end |
|---|---|---|---|---|---|
| A | +0.9% | 14.7% | 251 | 91% | 23 |
| B | −16.6% | 30.1% | 268 | 93% | 21 |
| C | −45.4% | 54.9% | 316 | 93% | 22 |
| D | +169.5% | 8.2% | 394 | 98% | 12 |

- In D, 35 trades opened on 2025-10-10/11 made 4,418 of the first slice's 8,985 USDT.
  - That night AVAX fell 68%, ADA 65% and HOOK 90% inside one 5m candle (21:20 UTC) and bounced back.
  - The backtest fills limit buys at those wick lows, which a live bot would probably not get.
  - Without those trades, D is about +107%.
- Every losing trade was a force exit at a slice end. The strategy itself never sold at a loss, so the high win rate hides held losers.
- Slice boundaries change results: a 2022-01-01→04-15 test gave −7.3%, while the 2022-01-01→04-24 slice gave −4.1%.
- Phase 5 rule check:
  - Beats holding on return/drawdown only in A and D (needs 3 of 4).
  - C drawdown of 55% is over the 40% limit.
  - Fails.

## Bias checks (`bias_check.py`, `run_bias.sh`, period C)

| Strategy | Look-ahead (20 signals) | Recursive |
|---|---|---|
| PatternRecognition | no bias | not run: the strategy sets startup_candle_count = 0, which Freqtrade refuses |
| CustomStoplossWithPSAR | no bias | no differences |
| ADXMomentum | no bias | tiny differences (≤0.016%); its 20-candle startup leaves ADX as NaN at the first candles |
| FixedRiskRewardLoss | check failed: 1 trade, needs 10 (broken stop code, see above) | — |

## Repeat run (pass rule)
- `run_phase3_repeat.sh` (tag run2) reran:
  - all 68 light jobs
  - 16 heavy jobs (FixedRiskRewardLoss, MACDStrategy, Strategy001, BinHV27)
  - 2 NFI slices
- `compare_runs.py` checked them against run1: **86 of 86 identical** (trade hash, trade count, profit, errors).
- One NFI slice first failed to start: both slices used the same container name. It was fixed in the script and the slice rerun.

## Not done yet
- Sma200Trend on many coins and under the plan's 2 × 10% limits, to give Phase 5 a multi-coin baseline.
