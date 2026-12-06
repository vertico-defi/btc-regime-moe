#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec 9>runs/liquidity_eth/calibration.lock
flock -n 9 || { echo 'calibration already running' >&2; exit 1; }
while [ "$(find runs/liquidity_eth -maxdepth 1 -name '20??-??.npz' | wc -l)" -lt 21 ]; do sleep 15; done
exec nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/liquidity_eth_calibrate.py
