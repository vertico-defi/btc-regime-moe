#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/btc_bookwalk
exec 9>runs/btc_bookwalk/worker.lock
flock -n 9 || { echo 'BTC book-walk study already running' >&2; exit 1; }
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/btc_bookwalk_train.py --resume "$@"
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/btc_bookwalk_report.py
