# Phase 2 result: PASS (2026-12-16)
- 242 Binance spot USDT pairs, 5m/15m/1h/4h/1d, 2021-06-01 to 2026-12-16; 2.9 GB.
  160 from NostalgiaForInfinity backtest list (42 since delisted) + 82 more delisted pairs (>=180 days, median >=1M USDT/day). BETH dropped (tracks ETH).
- No duplicates, NaNs or bad prices. 5m candles rebuilt into days match the 1d files on 100% of days.
- Missing candles shared by most pairs = Binance-wide outages (kept as is).
- Only 4 pair-specific gaps, all confirmed as Binance trading halts (Binance returns no candles there):
  KEY 2023-02-10..03-10 (28 d), VIDT 2022-10-31..11-09 (9 d), STRAX 2024-03-20..03-28 (8 d), BNX 2023-02-16..02-22 (6 d).
- 27 thin pairs have 5-12% zero-volume 5m candles: expect worse fills than backtests on those.
- Download note: 3 parallel downloads triggered a short Binance IP ban (418). Resumed with 1 process at rateLimit 200 ms, no further bans.
