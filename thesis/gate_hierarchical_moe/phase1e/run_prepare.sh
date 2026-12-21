#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>prepare.lock
flock -n 9 || exit 75
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
exec >> run.log 2>&1
printf '%s PREPARATION_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u freeze.py
if [[ -f data/grid_verification.json ]]; then ../macrohft_benchmark/.venv311/bin/python -c "import json; d=json.load(open('data/grid_verification.json')); assert d['status']=='pass' and len(d['monthly_slices'])==43; print('REUSE_VERIFIED_GRID',flush=True)"; else nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u grid_verify.py; fi
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u prepare.py
printf '%s PREPARATION_DONE\n' "$(date -u +%FT%TZ)"
