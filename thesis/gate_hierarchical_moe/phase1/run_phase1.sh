#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>runs/phase1.lock
if ! flock -n 9; then echo 'Phase 1 worker already active' >&2; exit 75; fi
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$PWD/cache/mpl"
mkdir -p logs cache/mpl
exec >>logs/phase1.log 2>&1
printf '%s PHASE1_PREFLIGHT_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
# This lock belongs to the actual pilot worker; acquire it after the pilot ends.
flock runs_pilot.lock true
../macrohft_benchmark/.venv311/bin/python - <<'PY'
import json
from pathlib import Path
p=Path('runs/pilot_final_20261218/pilot_results.json');x=json.loads(p.read_text());assert len(x['metrics'])==14 and all(i['complete'] for i in x['metrics'])
assert 'PASS REAL interrupted/resumed selected checkpoints predictions scalers actions equity metrics match' in Path('logs/real_resume_main_v2.log').read_text()
assert 'RESOLVED 3 unresolved 0' in Path('logs/precision_resolution.log').read_text()
print('REAL_PILOT_AND_RESUME_VERIFIED',flush=True)
PY
../macrohft_benchmark/.venv311/bin/python -m unittest -q test_aggregation test_chronology test_label_reference test_features test_evaluation test_simulator test_decimal_midpoint
../macrohft_benchmark/.venv311/bin/python test_predictive_loss.py
../macrohft_benchmark/.venv311/bin/python test_simulator_real.py
../macrohft_benchmark/.venv311/bin/python -u compare_precision.py
../macrohft_benchmark/.venv311/bin/python -u freeze_run.py
../macrohft_benchmark/.venv311/bin/python -u verify_manifest.py
printf '%s PRODUCTION_TRAINING_START\n' "$(date -u +%FT%TZ)"
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u run_full.py
printf '%s PHASE1_COMPLETE\n' "$(date -u +%FT%TZ)"
