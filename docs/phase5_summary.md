# Phase 5: Choose — summary

Date: 2026-12-17. Script: phase5_gates.py. Output: results/phase5/gates.csv and baselines.csv, plus logs/phase5/.

**Result: nothing passes.** No strategy or model passes all four gates (0 of 66 scored). CLAUDE.md accepts this as a valid result, so no bot goes on to the Phase 6 dry run as a candidate.

## Gates (from CLAUDE.md)

Costs are 0.25% fee + 0.05% slippage = 0.30% per order, and every result already includes them.

1. Profitable: the four periods, compounded, end above the starting amount.
2. Beats both buy-and-hold (BTC) and Sma200Trend (BTC) on return ÷ max drawdown in at least 3 of 4 periods.
3. 100+ trades across all coins and periods.
4. Max drawdown under 40% in every period.

- **Periods:** A 2022-01→2023-04, B 2023-04→2024-07, C 2024-07→2025-10, D 2025-10→2026-12.
- **Kronos periods:** Kronos uses four consecutive shorter periods, K1–K4 (2025-08-17→2026-12-15), because only 16 months of data are unseen by the model.
- **Drawdown measure:** Freqtrade measures a strategy's drawdown on closed trades only, while the baselines are marked to market daily. This favours the candidates, so a fail is not caused by the measurement.

## Baselines (BTC, 0.30% per order, daily marked-to-market)

| Period | BTC hold | Hold drawdown | 200-day rule on BTC | Rule drawdown | Rule trades | Equal-weight hold of the 100 coins (reference) |
|---|---|---|---|---|---|---|
| A | −38.8% | 66.9% | **+42.0%** | 18.9% | 1 | −72.7% |
| B | +119.2% | 20.1% | +99.3% | 20.1% | 3 | +24.3% |
| C | +80.6% | 28.1% | +10.5% | 32.9% | 11 | −26.6% |
| D | −60.1% | 65.4% | **−11.6%** | 20.8% | 5 | −74.4% |
| A–D compounded | −3.4% | 66.9% worst | **+176%** | 32.9% worst | 20 | |
| K1 | −25.3% | 32.0% | −16.1% | 20.8% | 4 | |
| K2 | −16.4% | 35.1% | 0.0% (in cash) | 0% | 0 | |
| K3 | −15.5% | 28.7% | 0.0% (in cash) | 0% | 0 | |
| K4 | −27.9% | 50.3% | +2.5% | 17.8% | 1 | |

Freqtrade cross-check of the 200-day rule on BTC: +41.7%, +98.7%, +10.2%, −14.9% (K1 −16.0%, K4 +2.4%), with the same trade counts. The small difference in D comes from entry pricing.

## Closest candidates

| Candidate | Compounded | Beats both (of 4) | Trades | Worst drawdown | Fails |
|---|---|---|---|---|---|
| NostalgiaForInfinityX8 | +23.9% | 1 (D) | 1,229 | 54.9% (C) | gates 2 and 4 |
| PatternRecognition | −31.1% | 1 | 780 | 73.2% | gates 1, 2 and 4 |
| CustomStoplossWithPSAR | −85.2% | 1 | 115 | 85.5% | gates 1, 2 and 4 |
| FixedRiskRewardLoss | −38.1% | 2 | 21 | 70.5% | all; result also invalid (pandas error) |
| Kronos small 1d, threshold 0.6% | −55.1% | 1 | 772 | 26.3% | gates 1 and 2 |
| Every other sample, and FreqAI | −83% to −100% | 0 | — | 64–100% | gates 1, 2 and 4 |
| Other Kronos variants | −58% to −84% | 0 | — | 31–47% | gates 1 and 2 (the daily ones and hourly at 0.6% pass gate 4) |

BreakEven makes no trades; its 0% return beats both baselines in falling period D only as a scoring artefact. It still fails three gates.

Full table: results/phase5/gates.csv (66 rows, including the baselines scored by the same gates).

The 200-day rule on BTC is the best result of the whole project. It turned −3% (holding BTC) into +176% over 2022–2026, with a worst drawdown of 33% against 67%. Under the gates, though, it is the baseline rather than a candidate: it has only 20 trades, and it cannot beat itself.

## What this means

- No open-source bot (45 samples plus NostalgiaForInfinity) and no AI model (Kronos ×3, FreqAI LightGBM) beats the simple 200-day rule on BTC after costs.
- The 200-day rule on BTC is the only approach that held up across 2022–2026. Even so, in 2018–2021 it made +42% while holding made +233%, with a 65% fall. It reduces losses in bear markets and gives up gains in bull markets. It is not a proven edge.
- Under the plan's risk limits (10% of the account per trade, 2 open trades), a single-coin BTC rule could use only 10% of the account. Returns would shrink to about a tenth: roughly +17.6% over the five years instead of +176%. The limits were written for an active bot; whether a slow, once-a-month trend rule should use a larger share is an open sizing question.
- Phase 6 (a 90-day dry run) needs a candidate. Strictly, there is none. The only sensible thing to dry-run is the 200-day rule on BTC, to test the Phase 7 connector and running costs rather than to prove an edge.
