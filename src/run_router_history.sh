#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/router_history
exec 9>runs/router_history/worker.lock
flock -n 9 || { echo 'router study already running' >&2; exit 1; }
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/router_history_cache.py --resume
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/router_history_train.py --resume
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/router_history_report.py
