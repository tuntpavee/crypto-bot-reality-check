#!/usr/bin/env bash
# Runs a command inside a Python 3.12 container with this folder mounted at /bench.
# Ubuntu 22.04 ships Python 3.10, which is too old for current Freqtrade.
# Examples:  ./dock.sh bash setup.sh
#            ./dock.sh bash -c '. .venv/bin/activate && python check_sma200.py'
# Set DOCKER_EXTRA="--gpus all" for GPU work, or "--memory 6g" to cap a run.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .home
exec docker run --rm --init ${DOCKER_TTY:-} \
  --user "$(id -u):$(id -g)" -e HOME=/bench/.home -e BENCH=/bench \
  -v "$PWD":/bench -w /bench \
  ${DOCKER_EXTRA:-} python:3.12-bookworm "$@"
