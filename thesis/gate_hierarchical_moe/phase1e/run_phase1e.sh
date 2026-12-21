#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>phase1e.lock
flock -n 9 || { echo 'Another Phase 1E worker holds the lock'; exit 75; }
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
exec >> run.log 2>&1
PY=../macrohft_benchmark/.venv311/bin/python
printf '%s SUPERVISOR_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
nice -n 19 ionice -c 3 "$PY" -u freeze.py
nice -n 19 ionice -c 3 "$PY" -m unittest -v test_phase1e test_simulator test_simulator_real test_simulator_reference
if [[ -f pilot/pilot_check.json ]]; then
  "$PY" -c "import json; d=json.load(open("pilot/pilot_check.json")); assert d["status"] == "pass"; print("REUSE_VERIFIED_PILOT", flush=True)"
else
  nice -n 19 ionice -c 3 "$PY" -u pilot.py
fi
nice -n 19 ionice -c 3 "$PY" -u production.py
printf '%s SUPERVISOR_COMPLETE\n' "$(date -u +%FT%TZ)"
