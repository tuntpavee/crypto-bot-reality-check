#!/usr/bin/env bash
# Phase 3, NostalgiaForInfinityX8 in slices. A whole period (about 15 months of 5m candles on 100 pairs)
# was killed at the 26 GB memory cap, so each period is cut into 4 slices of about 3.5 months that use the
# period's own pair list. Trades still open at the end of a slice are closed there (exit_reason force_exit);
# nfi_join.py joins the slices into one result per period.
# Usage: ./run_nfi_slices.sh [tag] [parallel=2] [mem=13g]
set -uo pipefail
cd "$(dirname "$0")"
TAG=${1:-run1}; P=${2:-2}; M=${3:-13g}; mkdir -p logs/phase3 results/phase3
./dock.sh python nfi_slices.py "$TAG" | MEM=$M xargs -P "$P" -L1 sh -c 'RUN_ID="nfi_$3_$7_$6" ./sandbox.sh python /bench/bt_multi.py "$@" > "logs/phase3/$2_$3_$7_$6.log" 2>&1; echo "$(date -u +%H:%M) done $2 $3 $7 exit $?"' _
echo NFI DONE
