#!/usr/bin/env bash
# Phase 6: 90-day Freqtrade dry run of Sma200TrendLive on BTC/USDT. SIMULATED MONEY ONLY.
#   ./dryrun.sh start | stop | status | logs
# No exchange keys exist anywhere in this setup: the config has empty key/secret and dry_run true,
# and the container sees only this folder (read-only) plus dryrun/ (read-write). It needs the network
# for Binance's public price data. It restarts by itself after a reboot or crash (Docker restart policy).
set -euo pipefail
cd "$(dirname "$0")"
N=bb_dryrun
case "${1:-status}" in
  start)
    python3 -c "import json,sys; c=json.load(open('dryrun/config.json')); sys.exit(0 if c['dry_run'] is True and not c['exchange']['key'] and not c['exchange']['secret'] else 'refusing: config is not a keyless dry run')"
    mkdir -p dryrun/logs
    docker run -d --name $N --restart unless-stopped --init --memory 2g --memory-swap 2g \
      --user "$(id -u):$(id -g)" -e HOME=/tmp --tmpfs /tmp:rw,exec,size=256m \
      -v "$PWD":/bench:ro -v "$PWD/dryrun":/bench/dryrun:rw -w /bench \
      --log-opt max-size=20m --log-opt max-file=3 \
      python:3.12-bookworm bash -c '. /bench/.venv/bin/activate && exec freqtrade trade --dry-run \
        --config /bench/dryrun/config.json --strategy Sma200TrendLive --strategy-path /bench/strat \
        --userdir /bench/dryrun --datadir /bench/dryrun/data \
        --db-url sqlite:////bench/dryrun/tradesv3.dryrun.sqlite --logfile /bench/dryrun/logs/freqtrade.log'
    date -u +%Y-%m-%dT%H:%M:%SZ > dryrun/STARTED_UTC ;;
  stop) docker stop $N && docker rm $N ;;
  status) docker ps -a --filter name=$N --format '{{.Names}} {{.Status}}'; cat dryrun/STARTED_UTC 2>/dev/null || true ;;
  logs) tail -n "${2:-40}" dryrun/logs/freqtrade.log ;;
esac
