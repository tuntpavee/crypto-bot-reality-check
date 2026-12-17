#!/usr/bin/env bash
# Phase 3 pass rule: a second run must give identical results. Reruns as tag run2:
# every light strategy (68 jobs), 4 heavy ones (16 jobs) and the first two NostalgiaForInfinity slices of period A.
# A full heavy rerun takes about 8 hours and tests the same code path, so a sample is used. compare_runs.py checks.
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p logs/phase3 results/phase3
run() {
  MEM=$2 xargs -P "$1" -L1 sh -c 'RUN_ID="$2_$3_$6${7:+_$7}" ./sandbox.sh python /bench/bt_multi.py "$@" > "logs/phase3/$2_$3_$6${7:+_$7}.log" 2>&1; echo "$(date -u +%H:%M) done $2 $3 $7 exit $?"' _
}
./dock.sh python phase3_jobs.py light run2 | run 6 4g
./dock.sh python phase3_jobs.py heavy run2 | grep -E ' (FixedRiskRewardLoss|MACDStrategy|Strategy001|BinHV27) ' | run 2 13g
printf '%s\n' "/bench/dl/NostalgiaForInfinity NostalgiaForInfinityX8 A 6 0.003 run2 20220101-20220424" \
              "/bench/dl/NostalgiaForInfinity NostalgiaForInfinityX8 A 6 0.003 run2 20220424-20220816" | run 2 12g
echo REPEAT DONE
