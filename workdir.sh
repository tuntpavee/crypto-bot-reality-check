#!/usr/bin/env bash
# The scripts were run from one flat working folder (mounted at /bench inside Docker), with strategies in strat/.
# This repo groups them by phase for reading. To run them, build the flat folder:
#   ./workdir.sh work && cd work
# then follow harness/setup.sh (creates the venv and downloads Freqtrade, sample strategies and candle data).
set -euo pipefail
cd "$(dirname "$0")"
W="${1:-work}"; mkdir -p "$W/strat" "$W/strat_test" "$W/tests" "$W/dryrun"
for d in harness phase3_rule_bots phase4_ai phase5_selection; do for f in "$d"/*; do ln -sf "$PWD/$f" "$W/"; done; done
ln -sf "$PWD/phase6_dryrun/dryrun.sh" "$PWD/phase6_dryrun/dryrun_check.py" "$W/"
cp phase6_dryrun/config.json "$W/dryrun/config.json"
for f in strategies/Sma200Trend.py strategies/Sma200TrendLive.py strategies/FreqaiLgbmSpot.py; do ln -sf "$PWD/$f" "$W/strat/"; done
ln -sf "$PWD/strategies/Sma200TrendLiveFull.py" "$W/strat_test/"
ln -sf "$PWD/tests/test_sma200_live.py" "$W/tests/"
echo "flat working folder ready in $W"
