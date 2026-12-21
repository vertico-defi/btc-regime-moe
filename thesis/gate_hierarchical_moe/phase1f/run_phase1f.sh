#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [[ ! -f code/main_f.py && -f main_f.py ]]; then cd ..; fi
test -f code/main_f.py
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 BLIS_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
unset PYTHONOPTIMIZE
PY="${PHASE1F_PYTHON:-../macrohft_benchmark/.venv311/bin/python}"
if [[ ! -x "$PY" ]]; then PY="$(command -v python3)"; fi
if [[ "${1:-}" = "--status" ]]; then
    for p in status.json github_status.json ARCHIVE_VERIFIED.json; do
        if [[ -f "$p" ]]; then cat "$p"; fi
    done
    exit 0
fi
if [[ "${1:-}" = "--retry-github" ]]; then
    phase=implementation
    if [[ -f review/pilot_check.json ]]; then phase=progress; fi
    if [[ -f ARCHIVE_VERIFIED.json ]]; then phase=results; fi
    exec "$PY" -B code/github_sync.py "$phase"
fi
if [[ "${1:-}" = "--test" ]]; then
    cd code
    if [[ -n "${PHASE1F_PYTHON:-}" ]]; then exec "$PHASE1F_PYTHON" -B -m unittest discover -v; fi
    if [[ -x ../../macrohft_benchmark/.venv311/bin/python ]]; then exec ../../macrohft_benchmark/.venv311/bin/python -B -m unittest discover -v; fi
    exec python3 -B -m unittest discover -v
fi
if [[ $# != 0 ]]; then echo "Use no arguments, --status, --retry-github or --test" >&2; exit 64; fi
exec >>run.log 2>&1
printf '%s PHASE1F_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
exec nice -n 19 "$PY" -B -u code/main_f.py
