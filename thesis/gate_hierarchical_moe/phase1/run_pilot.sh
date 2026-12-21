#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>runs_pilot.lock
flock -n 9 || exit 75
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec nice -n 19 ../macrohft_benchmark/.venv311/bin/python -u run_pilot.py >> logs/pilot.log 2>&1
