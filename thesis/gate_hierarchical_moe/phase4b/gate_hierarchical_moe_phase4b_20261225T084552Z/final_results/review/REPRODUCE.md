# Independent compact-review reproduction

Extract this private ZIP into an empty directory on a machine with Python, NumPy, a LaTeX installation and bubblewrap. The verifier reconstructs linked economics and all paired intervals from the archived daily cube and sufficient annual extrema; it checks the archived matching totals and rebuilds the LaTeX. It does not reconstruct private prices, labels, model fits, orders or executions.

The following Linux pattern mirrors the run's network-isolated verifier. Set `PROJECT` to the project root and `VENV` to its verified Python environment; `REVIEW` is this extracted directory. The project is hidden inside the sandbox. Never mount the live experiment as input.

```bash
REVIEW="$(pwd)"
PROJECT="$HOME/TradingUni"
VENV="$PROJECT/experiments/macrohft_benchmark/.venv311"
PARENT_NS="$(readlink /proc/self/ns/net)"
mkdir -p "$REVIEW/_venv" "$REVIEW/_home" "$REVIEW/_tmp"
bwrap --ro-bind / / --bind "$REVIEW" /tmp --ro-bind "$VENV" /tmp/_venv \
  --tmpfs "$PROJECT" --unshare-net --chdir /tmp --setenv HOME /tmp/_home \
  --setenv TMPDIR /tmp/_tmp --setenv OPENBLAS_NUM_THREADS 1 \
  --setenv OMP_NUM_THREADS 1 --setenv PHASE4B_PARENT_NETNS "$PARENT_NS" \
  -- /tmp/_venv/bin/python -I -B /tmp/offline_verify4b.py
```

The verifier prints a JSON result and exits nonzero on any failed check. The compact archive contains no individual trade ledger or checkpoint weights.
