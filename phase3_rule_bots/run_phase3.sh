#!/usr/bin/env bash
# Phase 3: every job runs in ./sandbox.sh (no network, read-only code, capped memory).
# Usage: ./run_phase3.sh [tag]   (tag run1 for the first pass, run2 for the repeat check)
# Light strategies run 6 at a time (4 GB each), heavy ones 2 at a time (13 GB each),
# then NostalgiaForInfinity alone (26 GB). Logs go to logs/phase3/.
set -uo pipefail
cd "$(dirname "$0")"
TAG=${1:-run1}; mkdir -p logs/phase3 results/phase3
q() { ./dock.sh python phase3_jobs.py "$1" "$TAG"; }
run() {  # $1 parallelism, $2 memory cap, then reads job lines on stdin
  MEM=$2 xargs -P "$1" -L1 sh -c 'RUN_ID="$2_$3_$6" ./sandbox.sh python /bench/bt_multi.py "$@" > "logs/phase3/$2_$3_$6.log" 2>&1; echo "$(date -u +%H:%M) done $2 $3 exit $?"' _
}
echo "light: $(q light | wc -l) jobs"; q light | run 6 4g
echo "heavy: $(q heavy | wc -l) jobs"; q heavy | run 2 13g
echo "nfi: $(q nfi | wc -l) jobs";     q nfi   | run 1 26g
echo ALL DONE
