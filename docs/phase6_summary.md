# Phase 6: dry run (simulated money) — setup log

Started: 2026-12-17 13:20 UTC (20:20 Thai time) on a home Linux server. Runs for 90 days, until about 2027-03-17.

**Why this strategy:** Phase 5 passed nothing, so this is the 200-day rule on BTC, the best baseline. The dry run tests the connector, fills, restarts and risk controls, not an edge.

## What runs

| Item | Setting |
|---|---|
| Strategy | strat/Sma200TrendLive.py: the Sma200Trend signal unchanged, plus the risk limits |
| Pair | BTC/USDT, Binance public price data, daily candles |
| Wallet | 150 USDT simulated (about 5,000 THB), fee 0.30% per order |
| Mode | `dry_run: true`, no keys anywhere (empty key and secret; the launcher refuses anything else) |
| Container | `bb_dryrun`, Docker restart policy `unless-stopped`, 2 GB memory cap, project folder read-only |
| Machine | lid close and idle suspend are both off; Docker starts on boot; clock is synced |

## Risk limits in code (CLAUDE.md)

Each limit and where it is enforced:

- **10% of account per trade:** `custom_stake_amount` sizes each trade at 10% of equity.
- **10% stop-loss:** `stoploss = -0.10`.
- **1% loss per trade:** follows from the two above; in addition, `custom_exit` closes any trade once its loss reaches 1% of equity.
- **2 open trades:** `max_open_trades: 2`.
- **2% daily loss:** no entries for the rest of the UTC day once equity is 2% below the day's opening equity.
- **15% total loss, then shut down:** closes every trade, blocks all entries and writes dryrun/RISK_SHUTDOWN. The block survives restarts until a person deletes that file.
- **No leverage:** spot mode, `can_short = False`.
- **Stop buying after 10 minutes without price data:** the ticker is checked every loop, and entries are refused when the last fresh price is more than 10 minutes old.

## Tests before start

- tests/test_sma200_live.py: 6 of 6 risk tests pass with a fake exchange. They cover:
  - stake sizing and the exchange minimum
  - the stale-price block
  - the 1% exit
  - the 2% daily block and its lift the next day
  - the 15% shutdown, and that it survives a restart
  - that a 14.9% loss does not trigger it
- Backtests of Sma200TrendLive on BTC (logs/phase5/live_*.log), 10% stake:

  | Period | Return | Trades |
  |---|---|---|
  | A | +4.2% | 1 |
  | B | +10.7% | 4 |
  | C | +1.4% | 11 |
  | D | −2.1% | 6 |

  This is roughly a tenth of the full-stake rule, as expected.
- Full-stake stress backtests (strat_test/, logs/phase5/full_*.log):
  - The 1% exit fired in B, C and D.
  - The 15% shutdown fired in B (−16.3%) and D (−15.1%) and then refused entries.
  - In a daily-candle backtest, exits happen at the next daily check, so losses ran past 1% (−2.5% on average). The live bot checks every minute.

## First state

- At start, BTC's last daily close was below its 200-day average, so the bot is in cash and waiting.
- In the last 16 months the rule has traded 0–4 times per 4-month period, so the 90 days may see 0–2 trades.

## Commands (from the working folder)

```
./dryrun.sh status        # container state and start time
./dryrun.sh logs 80       # last log lines
./dock.sh bash -c ". .venv/bin/activate && python dryrun_check.py"   # Phase 6 pass check: 90%+ trades match a backtest
./dryrun.sh stop          # end the run
```

dryrun_check.py was tested on a past window (CHECK_START=20250101). The output went to dryrun/check_TEST_from20250101.json; it reported "FAIL" as expected, because the dry run had no trades in that window.
