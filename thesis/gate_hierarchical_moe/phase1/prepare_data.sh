#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>data/preparation.lock
flock -n 9 || exit 75
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec >>logs/preparation.log 2>&1
printf '%s PREPARATION_START\n' "$(date -u +%FT%TZ)"
test "$(tail -n1 data/phase0.csv | cut -d, -f1)" = 1767225540000
nice -n 19 ../macrohft_benchmark/.venv311/bin/python -u correct_phase0_eligibility.py
nice -n 19 ../macrohft_benchmark/.venv311/bin/python -u verify_phase0.py
nice -n 19 ../macrohft_benchmark/.venv311/bin/python -u build_features.py
printf '%s PREPARATION_COMPLETE\n' "$(date -u +%FT%TZ)"
