# Phase 4: AI models — summary

Date: 2026-12-17. Machine: Ubuntu (Ryzen 9 7940HS, 30 GB RAM, RTX 4070 Laptop 8 GB).
Costs in every trading test: 0.30% per order (0.25% fee + 0.05% slippage), unless marked "zero fee".

**Result: no AI model has any skill. None goes forward to Phase 5, and no fine-tuning is done**
(the plan says fine-tune only if the untrained model beats the simple guess; none does).

## 1. Kronos (NeoQuasar, Hugging Face, no fine-tuning)

Setup:
- Models: mini, small and base, with weights pinned to fixed Hugging Face commits (logs/phase4_models.log).
- Code: the Kronos code was read before running (no network or exec calls; weights load from safetensors). It runs in a host venv (.venv-kronos, torch 2.14.1+cu130) on the GPU.
- Coins: the 10 largest in period D (ETH, BTC, SOL, DOGE, XRP, AVAX, TRX, ADA, LINK, LTC).
- Unseen data only: every forecast starts after 2025-08-17 and ends by 2026-12-15.
- Context: 512 candles. Each forecast averages 5 samples (T=1.0, top_p=0.9), with a fixed seed.
- Hourly: a forecast every 12 hours for the next 12 candles, 9,700 forecasts per model.
- Daily: a forecast every day for the next 7 candles, 4,790 forecasts per model.

### Speed and memory

| Model | Candles | Batch | Seconds per forecast | Peak VRAM |
|---|---|---|---|---|
| mini | 1d | 40 | 0.100 | 2.15 GB |
| mini | 1h | 40 | 0.159 | 2.15 GB |
| small | 1d | 40 | 0.308 | 3.50 GB |
| small | 1h | 20 | 0.326 | 1.81 GB |
| base | 1d | 20 | 0.670 | 3.15 GB |
| base | 1h | 20 | 1.142 | 3.15 GB |

Times are wall-clock. All runs except base on hourly candles shared the GPU with another run, so alone they would be faster. Even the slowest, about 1.1 s per forecast, is fast enough for live use: 10 coins every hour take about 11 seconds.

### Forecast skill against "price stays the same"

MAE ratio means the model's average error divided by the error of "price stays the same", over every forecast step (>1 means the model is worse). The t column is a Newey-West t-statistic on the error difference; a positive value means the model is worse.

| Model | Candles | MAE ratio | t | Direction right | Share of "up" moves |
|---|---|---|---|---|---|
| mini | 1d | 1.41–1.97 | +7.8 to +18.7 | 47–51% | 41–47% |
| small | 1d | 1.58–2.04 | +9.3 to +18.3 | 50–54% | 41–47% |
| base | 1d | 2.46–3.69 | +9.4 to +14.7 | 47–51% | 41–47% |
| mini | 1h | 1.10–1.31 | +8.7 to +17.7 | 50–51% | 48–50% |
| small | 1h | 1.11–1.22 | +11.2 to +15.9 | 49–51% | 48–50% |
| base | 1h | 1.09–1.24 | +7.3 to +14.3 | 50–52% | 48–50% |

- Every model, at every step, is clearly worse than "price stays the same".
- On daily candles, always guessing "down" (53–59%) beats every model's direction accuracy. On hourly candles, the direction accuracy is a coin flip.
- Bigger models are not better; base is the worst on daily candles.

### Forecasts turned into trades (long or cash, equal weight across the 10 coins)

| Model | Candles | Threshold | K1 | K2 | K3 | K4 | Total | Trades |
|---|---|---|---|---|---|---|---|---|
| mini | 1d | 0 | −31.1 | −18.8 | −17.5 | −24.8 | −65.3 | 886 |
| mini | 1d | 0.6% | −28.9 | −15.7 | −15.6 | −16.9 | −57.9 | 839 |
| small | 1d | 0 | −25.3 | −20.4 | −26.0 | −18.4 | −64.1 | 805 |
| small | 1d | 0.6% | −13.2 | −18.8 | −22.7 | −17.5 | −55.0 | 772 |
| base | 1d | 0 | −31.1 | −23.6 | −24.8 | −23.6 | −69.7 | 573 |
| base | 1d | 0.6% | −28.3 | −23.2 | −23.0 | −20.5 | −66.3 | 574 |
| mini | 1h | 0 | −33.1 | −28.8 | −28.9 | −41.2 | −80.1 | 1,869 |
| mini | 1h | 0.6% | −26.8 | −21.4 | −21.3 | −31.0 | −68.8 | 1,422 |
| small | 1h | 0 | −45.5 | −32.3 | −30.5 | −37.9 | −84.1 | 1,645 |
| small | 1h | 0.6% | −37.6 | −22.1 | −21.8 | −24.6 | −71.3 | 1,059 |
| base | 1h | 0 | −37.9 | −30.8 | −24.6 | −38.5 | −80.1 | 1,389 |
| base | 1h | 0.6% | −33.1 | −19.5 | −18.8 | −32.8 | −70.6 | 1,080 |
| hold all 10 | 1d | — | −36.2 | −25.3 | −16.5 | −20.6 | −68.4 | 10 |
| momentum | 1d | — | −32.9 | −22.2 | −13.0 | −20.3 | −63.8 | 1,207 |
| momentum | 1h | — | −51.2 | −22.5 | −36.9 | −12.2 | −79.0 | 2,454 |
| hold all 10 | 1h | — | −36.1 | −25.3 | −16.5 | −22.6 | −69.2 | 10 |

All figures are percentages.

Periods: K1 2025-08-17→2025-12-15, K2 →2026-04-15, K3 →2026-08-15, K4 →2026-12-15. As CLAUDE.md allows, these are four consecutive shorter periods, because Kronos has only 16 months of unseen data.

- No Kronos variant makes money in any of the four periods.
- Some daily variants lose a little less than holding, only because they sit in cash part of the time during a falling market. Their direction calls are no better than chance.
- Full tables: results/phase4/kronos_scores.csv and kronos_trading.csv.

Caveat: 512 daily candles is about 1.4 years of history, a short context for daily data. The hourly test is the fairer one, and it fails as well.

## 2. FreqAI LightGBM with walk-forward retraining

Strategy strat/FreqaiLgbmSpot.py:
- Spot, long only, 1h candles.
- Features: RSI, MFI, ADX, distance to SMA, EMA and Bollinger bands, ROC, relative volume, hour and weekday. Also uses 4h candles and BTC and ETH as extra inputs.
- Target: the average close over the next 24 hours.
- Enters when the predicted rise is above 1%; exits when the prediction turns negative; 10% stop-loss.
- Retraining: on the last 90 days, every 7 days, in every period (walk-forward).
- Coins: the 20 largest coins with full data. Coins delisted or renamed during a period are left out, which slightly favours FreqAI.
- Setup: 5 open trades; about 1.2 GB RAM and 1–2 hours per period on the CPU.

| Period | With costs | Trades | Win rate | Zero fee | Zero-fee drawdown |
|---|---|---|---|---|---|
| A 2022-01→2023-04 | −99.3% | 2,275 | 45% | −89.5% | 92% |
| B 2023-04→2024-07 | −97.7% | 2,069 | 44% | −69.7% | 78% |
| C 2024-07→2025-10 | −98.4% | 2,340 | 47% | −73.5% | 78% |
| D 2025-10→2026-12 | −97.4% | 1,739 | 41% | −79.7% | 81% |

- It loses heavily even with zero fees. The model has no edge before costs, so costs are not the only problem.
- Zero-fee win rates of 52–57% are not enough, because losing trades (up to the 10% stop) are much larger than winning ones.
- Failed first attempts are kept in results/phase4/failed/:
  - C and D crashed on RNDR and TON, coins whose data stops mid-period.
  - The fix was the full-data coin filter; those runs were then repeated.

## 3. Extra finding: the 200-day rule across 100 coins

The same rule that works on BTC fails across the top 100 coins (5 open trades, 0.30%):

| Period | Return | Trades | Max drawdown |
|---|---|---|---|
| A | −84.2% | 108 | 90% |
| B | +107.0% | 27 | 23% |
| C | −11.4% | 46 | 43% |
| D | −84.3% | 81 | 84% |

Smaller coins keep crossing the 200-day line, and many fall 40–50% straight after entry. The rule is only a sensible baseline on BTC (and possibly ETH). Phase 5 should compare against Sma200Trend on BTC alone.

## 4. Failures and problems (all logged)

- Kronos small and base on hourly candles ran out of GPU memory while sharing the GPU (results/phase4/failed/kronos_*_1h_oom.log). Rerun one at a time with batch 20.
- FreqAI needed xgboost installed into the venv before LightGBMRegressor would import, even though XGBoost is not used.
- Restarting Docker after the NVIDIA container toolkit install killed the first four FreqAI runs; they were restarted.

## 5. Where this leaves the plan

- Phase 3 left no rule-based candidate:
  - The sample strategies all lose.
  - NostalgiaForInfinity wins in only 2 of 4 periods and has a 55% drawdown in C.
  - FixedRiskRewardLoss's result is invalid.
- Phase 4 leaves no AI candidate.
- Phase 5 will most likely end with **"nothing passes"**, which CLAUDE.md accepts as a valid result.
- The only defensible strategy left is the BTC 200-day rule. It is a baseline, not a proven edge (+42% against +233% for holding in 2018–2021, with a 65% fall).
- Phase 5 should still be run formally against the gates, so the result is on record.
