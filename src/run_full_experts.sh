#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/full_experts
exec 9>runs/full_experts/worker.lock
flock -n 9 || { echo 'full-expert study already running' >&2; exit 1; }
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/full_experts_verify.py --resume
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/full_experts_train.py --resume "$@"
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/full_experts_report.py
