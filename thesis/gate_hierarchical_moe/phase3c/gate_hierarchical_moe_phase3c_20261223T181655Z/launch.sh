#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$(readlink -f "$0")")"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" GIT_TERMINAL_PROMPT=0 PYTHONNOUSERSITE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
python_bin="$HOME/TradingUni/experiments/macrohft_benchmark/.venv311/bin/python"
if [[ -n "${PHASE3C_PYTHON:-}" ]]; then python_bin="${PHASE3C_PYTHON:-}"; fi
if [[ ! -x "$python_bin" ]]; then
    echo "Missing verified Python. Set PHASE3C_PYTHON to the existing compatible interpreter." >&2
    exit 1
fi
"$python_bin" -B - <<'PY'
import hashlib, json, pathlib
p=pathlib.Path('.')
m=json.loads((p/'CODE_MANIFEST.json').read_bytes())
for name,h in m.items():
    f=p/name
    if f.is_symlink() or not f.resolve().is_relative_to(p.resolve()) or hashlib.sha256(f.read_bytes()).hexdigest()!=h:
        raise SystemExit("Package identity mismatch in "+name)
if {f.as_posix() for f in (p/'src').glob('*.py')}!={r for r in m if r.startswith('src/')}:
    raise SystemExit('Unexpected source tree')
PY
exec "$python_bin" -Bu src/guard3c.py "$@"
