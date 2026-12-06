#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/liquidity_eth
exec 9>runs/liquidity_eth/download.lock
flock -n 9 || { echo 'ETH download already running' >&2; exit 1; }
exec nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/liquidity_eth_download.py
