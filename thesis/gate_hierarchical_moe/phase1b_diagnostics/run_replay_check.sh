#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
exec nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u replay_check.py >> logs/replay_check.log 2>&1
