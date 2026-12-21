#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>production.lock
flock -n 9 || exit 75
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLCONFIGDIR="$PWD/cache/mpl"
mkdir -p logs cache/mpl
exec >>logs/production.log 2>&1
printf '%s PREFLIGHT_START pid=%s\n' "$(date -u +%FT%TZ)" "$$"
flock pilot.lock true
../macrohft_benchmark/.venv311/bin/python - <<'PY'
import json,csv,torch,numpy as np
from pathlib import Path
p=Path('pilot/pilot_check.json');x=json.loads(p.read_text());assert x['status']=='pass' and x['arms']==4 and x['replays_per_run']==8
assert p.stat().st_mtime>max(Path(s).stat().st_mtime for s in ('gate_training.py','pilot_pipeline.py','pilot_driver.py','report_phase1b.py')),'pilot is older than code'
a=Path('pilot/reference_final2');b=Path('pilot/resumed_final2')
for arm in ('affine_real','affine_neutral','nonlinear_real','nonlinear_neutral'):
 x=torch.load(a/(arm+'_best.pt'),map_location='cpu',weights_only=False);y=torch.load(b/(arm+'_best.pt'),map_location='cpu',weights_only=False)
 assert x['epoch']==y['epoch'] and all(torch.equal(x['model'][k],y['model'][k]) for k in x['model'])
 x=np.load(a/(arm+'_forecast.npz'));y=np.load(b/(arm+'_forecast.npz'));assert all(np.array_equal(x[k],y[k]) for k in x.files)
 for mode in ('raw','calibrated'):
  x=json.loads((a/f'{arm}_{mode}_replay.json').read_text());y=json.loads((b/f'{arm}_{mode}_replay.json').read_text());x.pop('elapsed_seconds');y.pop('elapsed_seconds');assert x==y and x['complete']
h=list(csv.DictReader(open('results/head_reproduction.csv')));assert len(h)==27 and max(float(x['maximum_absolute_difference']) for x in h)<=1e-7
x=json.loads(Path('results/cash_audit.json').read_text());assert x['replays']==126 and not x['unresolved']
print('PREVIOUS_AUDIT_AND_FINAL_PILOT_PASS',flush=True)
PY
../macrohft_benchmark/.venv311/bin/python -u phase1b.py verify
../macrohft_benchmark/.venv311/bin/python -u freeze_run.py
printf '%s PRODUCTION_START\n' "$(date -u +%FT%TZ)"
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u production.py
printf '%s COMPLETE\n' "$(date -u +%FT%TZ)"
