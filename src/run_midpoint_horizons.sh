#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/midpoint_horizons
exec 9>runs/midpoint_horizons/worker.lock
flock -n 9 || { echo 'horizon study already running' >&2; exit 1; }
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/midpoint_horizons.py --resume "$@"
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/midpoint_horizons_report.py
