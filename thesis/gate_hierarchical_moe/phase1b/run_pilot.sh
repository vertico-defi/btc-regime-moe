#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
mkdir -p logs pilot
exec 9>pilot.lock
flock -n 9 || exit 75
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
exec nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u pilot_driver.py >> logs/pilot.log 2>&1
