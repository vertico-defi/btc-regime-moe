#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/liquidity_eth
exec 9>runs/liquidity_eth/worker.lock
if ! flock -n 9; then echo 'liquidity/ETH preparation already running' >&2; exit 1; fi
printf '%s phase=book_cache_start\n' "$(date -u +%FT%TZ)"
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/liquidity_eth_books.py "$@"
printf '%s phase=book_cache_complete_waiting_for_eth_and_training_pipeline\n' "$(date -u +%FT%TZ)"
