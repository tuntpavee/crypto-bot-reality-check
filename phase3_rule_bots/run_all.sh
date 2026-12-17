#!/usr/bin/env bash
# Backtests every eligible sample strategy at two fee levels. Results go to res.jsonl.
# WORKERS: allow about 5 GB of RAM each, because 1-minute strategies are heavy.
export BENCH="$PWD"; . .venv/bin/activate
for fee in 0.0025 0.001; do python list_strategies.py 2>/dev/null | sed "s/\$/ $fee 20220101-20261215/"; done \
 | xargs -P "${WORKERS:-1}" -L1 sh -c 'timeout 1200 python backtest_one.py "$@" || true' _
