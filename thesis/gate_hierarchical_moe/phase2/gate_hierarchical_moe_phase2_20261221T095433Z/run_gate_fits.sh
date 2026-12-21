#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>phase2_gate_fit.lock
flock -n 9 || { echo 'A Phase 2 gate-fitting worker already holds the lock'; exit 75; }
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
exec nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u code/fit_gates.py
