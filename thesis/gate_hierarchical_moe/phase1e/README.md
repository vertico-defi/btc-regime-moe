# Phase 1E reproduction

The frozen configuration and `PROTOCOL.md` define the scientific design. Existing Phase 1, 1B and 1D artifacts and verified Gate midpoint files are read-only input dependencies and are not included in the compact archive. Run `./run_phase1e.sh` from this directory; it uses an exclusive lock, verifies source fingerprints and tests, reuses a completed pilot and resumes at the first uncommitted account. Watch `tail -n 40 -F run.log`. It automatically runs `report.py` and `finalize.py` after 90 accounts. The pilot and account artifacts remain local. The resumed worker restarts any interrupted annual path at its beginning, not at an intermediate event.

The raw and calibrated P0/P1/P2/Q/QD accounts are independent and gross. Predictions and the dated development paths were previously examined; no fresh confirmation or executable fill claim follows. Full 100-ms marks can be regenerated from the compact decision traces and entry/exit ledger against the hashed grid.

The launcher is reproduced below; save it as `run_phase1e.sh` and make it executable.

```bash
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
```
