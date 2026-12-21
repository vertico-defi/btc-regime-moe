# Reproduction

Use the existing project environment and local data at the paths and hashes recorded in `CONFIG_FROZEN.json`. The scripts are read-only with respect to prior experiments. Hash verification necessarily reads the bytes of whole input files, but calculations select only the original 2022-01-01 through 2024-07-31 A-window rows. No reserved test file was used.

```bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
../macrohft_benchmark/.venv311/bin/python -m unittest -v test_models
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u study.py
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u boundary_checks.py
nice -n 19 ionice -c 3 ../macrohft_benchmark/.venv311/bin/python -u daily_sign_counts.py
../macrohft_benchmark/.venv311/bin/python -u independent_verify.py
MPLCONFIGDIR="$PWD/mpl" ../macrohft_benchmark/.venv311/bin/python -u write_report.py
```

`study.py` freezes its config before new scoring; `independent_verify.py` recomputes all 15 reported block intervals from the saved daily sums, including zero-hit dates. `boundary_checks.py` exercises the original feature implementation and exact raw-Decimal first-hit fallback near 18 block edges. The research archive excludes raw market data, per-origin arrays and checkpoints.
