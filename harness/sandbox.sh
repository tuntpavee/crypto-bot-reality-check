#!/usr/bin/env bash
# Runs untrusted strategy code in a locked-down container:
#   no network, this folder read-only, only results/ writable, memory capped.
# Freqtrade's user_data_dir is a throwaway /tmp/ud whose data/ links to the read-only candles.
# Example: ./sandbox.sh python /bench/bt_multi.py <strategy_dir> <Class> <period> [max_open_trades]
# MEM (default 7g) caps memory per run; RUN_ID names the container; PAIRS (comma list) overrides the pair list.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results
exec docker run --rm --init --network none --memory "${MEM:-7g}" --memory-swap "${MEM:-7g}" \
  ${RUN_ID:+--name "bb_$RUN_ID"} \
  ${PAIRS:+-e PAIRS="$PAIRS"} \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e BENCH=/bench -e PYTHONDONTWRITEBYTECODE=1 \
  --tmpfs /tmp:rw,exec,size=2g \
  -v "$PWD":/bench:ro -v "$PWD/results":/bench/results:rw -w /tmp \
  python:3.12-bookworm bash -c 'mkdir -p /tmp/ud && ln -s /bench/user_data/data /tmp/ud/data && . /bench/.venv/bin/activate && "$@"' _ "$@"
