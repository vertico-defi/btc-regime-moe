#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>phase2_remaining.lock
flock -n 9 || { echo 'A Phase 2 remaining-stage supervisor already owns this workspace'; exit 75; }
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
exec >> run_remaining.log 2>&1
printf '%s PHASE2_REMAINING_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
exec nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -B -u code/phase2_driver.py
