#!/usr/bin/env bash
# Operational successor for an already-completed Phase 5A run.
set -euo pipefail
umask 077
runner_dir="$(dirname -- "$(readlink -f "$0")")"
root="$(dirname -- "$runner_dir")"
python="$HOME/TradingUni/experiments/macrohft_benchmark/.venv311/bin/python"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 ARROW_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" PYTHONNOUSERSITE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
"$python" -I -B "$root/inspection/successor/bootstrap5a.py" "$root"
command="${1:-}"
if [[ $# -gt 0 ]]; then shift; fi
case "$command" in
 inspect) exec bash "$root/inspection/inspect.sh" "$@" ;;
 verify|resume|publish-only)
  if [[ $# -ne 0 ]]; then printf '%s\n' 'unexpected arguments' >&2; exit 2; fi
  exec "$python" -I -B "$root/inspection/successor/verify_guard5a.py" "$command" ;;
 status)
  if [[ $# -ne 0 ]]; then printf '%s\n' 'unexpected arguments' >&2; exit 2; fi
  exec "$python" -I -B "$root/phase5a_runner/src/supervisor5a.py" status ;;
 *) printf '%s\n' 'supported: status, inspect, verify, resume, publish-only' >&2; exit 2 ;;
esac
