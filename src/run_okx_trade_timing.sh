#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/okx_trade_timing
exec 9>runs/okx_trade_timing/worker.lock
flock -n 9 || { echo 'OKX timing study already running' >&2; exit 1; }
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/okx_trade_timing_extract.py --resume
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/okx_trade_timing_calibrate.py
nice -n 19 ionice -c 3 /home/vertico/.venvs/btc-spot-experts/bin/python -u src/okx_trade_timing_score.py
