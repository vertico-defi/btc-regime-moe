#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/shared_encoder
exec 9>runs/shared_encoder/worker.lock
flock -n 9 || { echo 'shared-encoder experiment already running' >&2; exit 1; }
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/shared_encoder_train.py --resume "$@"
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/shared_encoder_report.py
