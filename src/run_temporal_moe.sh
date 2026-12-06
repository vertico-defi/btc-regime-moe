#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/temporal_moe
exec 9>runs/temporal_moe/worker.lock
flock -n 9 || { echo 'temporal study already running' >&2; exit 1; }
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/temporal_moe_train.py --resume "$@"
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/temporal_moe_report.py
