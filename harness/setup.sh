#!/usr/bin/env bash
# Run from this folder. Downloads third-party code and data, builds candles, then runs one check.
set -euo pipefail
export BENCH="$PWD"
python3 -m venv .venv && . .venv/bin/activate
pip install freqtrade ta h5py pyarrow
mkdir -p dl
for r in ff137/bitstamp-btcusd-minute-data freqtrade/freqtrade-strategies iterativv/NostalgiaForInfinity shiyu-coder/Kronos pskrunner14/trading-bot; do
  [ -d "dl/${r##*/}" ] || git clone --depth 1 "https://github.com/$r" "dl/${r##*/}"
done
python prepare_data.py
python backtest_one.py "$PWD/strat" Sma200Trend 0.0025 20220101-20261215
