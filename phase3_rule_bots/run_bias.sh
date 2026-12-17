#!/usr/bin/env bash
# Phase 3 bias checks on every strategy that made money in at least one period, plus ADXMomentum
# (profitable before fees). Each check runs in ./sandbox.sh; logs go to logs/phase3_bias/.
# Usage: ./run_bias.sh <mem> <strategy_dir> <Class> <period> [n_pairs]
set -uo pipefail
cd "$(dirname "$0")"; mkdir -p logs/phase3_bias results/phase3_bias
mem=$1; shift
for mode in lookahead recursive; do
  MEM=$mem RUN_ID="bias_$2_$3_$mode" ./sandbox.sh python /bench/bias_check.py $mode "$@" > "logs/phase3_bias/$2_$3_$mode.log" 2>&1
  echo "$(date -u +%H:%M) $mode $2 $3 exit $?"
done
