# Phase 3B runbook

The Phase 3B experiment is under implementation. A complete launcher, source-bound end-to-end fixture, design freeze, real-data pilot, production and final verification are required before execution can be claimed. Do not invoke the copied Phase 3A launcher or its driver from this workspace.

Historical verification can be reviewed in `review/preflight.json`, `review/phase3a_authentication.json`, `review/label_audit.json` and `review/start_predictions.json`. Phase 3B synthetic component tests can be run with the read-only Phase 2 interpreter:

```bash
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ../macrohft_benchmark/.venv311/bin/python -B -m unittest discover -s code -p 'test_phase3b*.py'
```
