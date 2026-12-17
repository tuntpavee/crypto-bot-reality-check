# Crypto bot reality check

**I tested 50+ open-source trading bots and three AI forecasting models on five years of crypto data, after realistic costs. None of them beat a simple 200-day moving-average rule on Bitcoin.**

![Compounded return by method, 2022-2026](charts/returns_by_method.png)

This repo holds the test harness, the scoring code, the results and a write-up for each phase. The project asked one question: *after fees and slippage, does any freely available bot or pre-trained model beat simple baselines?* The answer was "no", and the repo shows how that was established. Every test, including the failures, is kept.

## Results at a glance

All figures are after **0.30% per order** (0.25% exchange fee + 0.05% slippage), with spot trading only and no leverage.

| Method | What was tested | Result |
|---|---|---|
| **Freqtrade sample strategies** | 45 community strategies, 100 coins, 4 periods 2022-2026 | 43 ran; the best lost 31% and the median lost about 100%. Fees ate every high-turnover strategy. |
| **NostalgiaForInfinity X8** | Popular open-source bot, 5-minute candles, run as the authors recommend | +24% compounded, but −45% in one period with a 55% drawdown. Most of the profit came from fills at flash-crash wick lows. |
| **FreqAI LightGBM** | Gradient-boosted model retrained weekly on the previous 90 days (walk-forward) | −97% to −99% per period; still −70% to −90% **with zero fees**, so it had no edge before costs either. |
| **Kronos** (mini / small / base) | Pre-trained foundation model for price candles, run on a GPU, scored only on data after its training cut-off | Forecast error 1.09–3.69× *worse* than "price stays the same"; direction accuracy 47–54%; every trading variant lost money. |
| **200-day rule on 100 coins** | Hold a coin while it trades above its 200-day average | −95%: small coins keep crossing the line and then crash. |
| **200-day rule on BTC only** | Same rule, Bitcoin only | **+176%** against −3% for holding, worst drawdown 33% against 67%. It is the baseline the rest had to beat. |

![200-day rule vs holding BTC](charts/btc_200day_vs_hold.png)

The chart runs one continuous test from 2022 to 2026 (+181%). The table compounds the four test periods, each starting in cash (+176%).

**The honest caveat:** the 200-day rule won here because 2022 and 2025-26 were bear markets. Over 2018-2021 the same rule made +42% while holding BTC made +233%. It is a crash brake, not a proven edge.

## How the testing was kept honest

- **Fixed rules before seeing results.** Four test periods (A 2022-01→2023-04, B →2024-07, C →2025-10, D →2026-12) and four pass/fail gates were written down first:
  - profitable overall
  - beats buy-and-hold *and* the 200-day rule on return ÷ drawdown in 3 of 4 periods
  - 100+ trades
  - drawdown under 40%
- **No survivorship bias.** Each period trades the 100 coins with the highest volume in the 30 days *before* it starts, including coins later delisted (124 delisted pairs were downloaded).
- **Data checks.** The data was checked for gaps and duplicates: 5-minute candles rebuilt into days match the daily files on 100% of days. The only gaps found were Binance-wide outages and four confirmed trading halts.
- **Untrusted code in a sandbox.** Third-party strategies ran in Docker with no network, a read-only code mount and a memory cap (`harness/sandbox.sh`). The exchange was stubbed with an offline market snapshot (`harness/offline_exchange.py`).
- **Bias checks.** Freqtrade's `lookahead-analysis` and `recursive-analysis` were run on the strategies that made money in at least one period.
- **Reproducibility.** The whole Phase 3 suite was run a second time; 86 of 86 results were identical (trade-list hashes, `phase3_rule_bots/compare_runs.py`).
- **No data leakage for the AI model.** Kronos was scored only on candles after 2025-08-17, its training cut-off. Its errors were compared with a naive forecast using Newey-West t-statistics, not just eyeballed.
- **Failures are part of the record.** These are kept and explained rather than hidden:
  - an invalid strategy (a pandas API removal turned its stop-loss into an error on every candle)
  - out-of-memory crashes (a full NostalgiaForInfinity period needs over 26 GB, so it was split into 4 slices and rejoined)
  - FreqAI crashes on coins whose data stops mid-period
- **Gate scoring in code.** `phase5_selection/phase5_gates.py` scores all 66 candidates against the gates. Result: **0 of 66 pass**.

## Phase 6: from backtest to a running bot

The 200-day rule is now in a 90-day **dry run** (simulated money, no exchange keys) as a restart-safe Docker service. It has risk limits enforced in code (`strategies/Sma200TrendLive.py`):

- 10% of the account per trade, 10% stop-loss, and a forced exit when one trade loses 1% of the account
- at most 2 open trades, no leverage
- no new entries for the rest of the day after a 2% daily loss
- a 15% total loss closes everything and keeps the bot shut down across restarts until a person intervenes
- no buying if the last price is more than 10 minutes old

The limits are covered by unit tests with a fake exchange (`tests/test_sma200_live.py`, 6 of 6 pass), and by full-stake stress backtests that force the shutdown to fire. `phase6_dryrun/dryrun_check.py` will compare the dry-run trades against a backtest of the same days (pass = 90%+ match).

## Tech

Python 3.12 · Freqtrade 2026.11 · pandas · LightGBM / FreqAI · PyTorch 2.14 + CUDA (RTX 4070 laptop GPU) · Docker (sandboxed and GPU containers) · ccxt · matplotlib

Kronos speed on a laptop RTX 4070: 0.10 s (mini, daily) to 1.14 s (base, hourly) per forecast, at 1.8-3.5 GB of VRAM.

## Repo layout

| Folder | Contents |
|---|---|
| `harness/` | Docker runners, the offline exchange stub, period and pair selection, data download and gap checks, the multi-coin backtest runner (`bt_multi.py`), and the cross-asset 200-day test |
| `phase3_rule_bots/` | Running 45 samples plus NostalgiaForInfinity in parallel, slicing and rejoining, bias checks, the repeat-run comparison |
| `phase4_ai/` | Kronos evaluation on the GPU, plus skill and trading scoring |
| `phase5_selection/` | Gate scoring of every candidate against the baselines |
| `phase6_dryrun/` | Dry-run launcher, config (keyless) and the dry-run vs backtest checker |
| `strategies/` | The 200-day rule, its live version with risk limits, the FreqAI LightGBM strategy, and a full-stake test variant |
| `tests/` | Unit tests for the risk limits |
| `results/` | Result tables: every Phase 3 run, NostalgiaForInfinity joined slices, Kronos skill and trading scores, gates, baselines, cross-asset results |
| `docs/` | The write-up for each phase (data, rule-based bots, AI models, selection, dry run) |
| `charts/` | README charts and the script that draws them |

The scripts were run from one flat working folder, mounted at `/bench` inside Docker. Run `./workdir.sh work` to rebuild that layout. Then `harness/setup.sh` creates the venv and downloads Freqtrade, the sample strategies and the candle data. Third-party code (the Freqtrade sample strategies, NostalgiaForInfinity, Kronos) and the downloaded data are not included; get them from their own repositories.

## What I took away

1. **Turnover is the killer.** At 0.6% per round trip, a strategy trading several times a day needs a large, real edge just to break even. None of the samples had one.
2. **A model that loses at zero fees has no signal.** Testing without costs separates "the edge is too small" from "there is no edge".
3. **Big pre-trained models are not automatically useful.** Kronos was fast and easy to run, but it was less accurate than assuming tomorrow's price equals today's.
4. **The simple baseline is the real competitor.** Without the 200-day comparison, NostalgiaForInfinity's +24% would have looked like success.
5. **"Nothing passes" is a result.** Keeping the failures in the record is what makes the one survivor believable.

---

*Research project, not financial advice. All trading in this repo is simulated. Built with Claude Code as an AI pair-programmer.*
