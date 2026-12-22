#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
case "${1:-}" in
 --status) if [[ -f status.json ]]; then cat status.json; else echo 'No status receipt'; fi; exit 0;;
 --start)
  nohup "$0" --resume </dev/null >/dev/null 2>&1 &
  echo "Supervisor launched as PID $!; check ./run_phase3a.sh --status and tail -n 40 -F run.log for verified progress."
  exit 0;;
 --publish-only) mode=--publish-only;;
 --fixture) mode=--fixture;;
 ''|--resume) mode=;;
 *) echo 'Usage: ./run_phase3a.sh [--status|--resume|--start|--fixture|--publish-only]' >&2; exit 2;;
esac
exec 9>phase3a.lock
flock -n 9 || { echo 'A Phase 3A supervisor already owns this workspace' >&2; exit 75; }
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
exec >> run.log 2>&1
printf '%s PHASE3A_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
python=../macrohft_benchmark/.venv311/bin/python
[[ -x "$python" ]] || { echo 'Audited Phase 2 interpreter missing' >&2; exit 1; }
if [[ -n "$mode" ]]; then exec nice -n 19 "$python" -B -u code/phase3a_driver.py "$mode"; fi
attempt=0
while :; do
  set +e
  if command -v ionice >/dev/null; then nice -n 19 ionice -c 3 "$python" -B -u code/phase3a_driver.py; rc=$?; else nice -n 19 "$python" -B -u code/phase3a_driver.py; rc=$?; fi
  set -e
  ((rc == 0)) && exit 0
  attempt=$((attempt+1))
  ((attempt < 4)) || exit "$rc"
  if ! "$python" -B -c 'import json; d=json.load(open("status.json")); assert d.get("phase")=="blocked" and d.get("retryable") is True'; then exit "$rc"; fi
  printf '%s transient failure; retry %s of 3\n' "$(date -u +%FT%TZ)" "$attempt"
  sleep "$((attempt*10))"
done
