# Forward paper-trading protection

Before editing, moving, replacing or deleting any file in this workspace or an inherited source tree, run the read-only standby edit guard for each intended path:

```bash
<HOME>/TradingUni/experiments/macrohft_benchmark/.venv311/bin/python -I -B <RUN>/src/standby_edit_guard.py /absolute/path/to/target
```

When the guard reports a live dependency or cannot authenticate the supervisor, do not modify that target. Stage and test changes separately, preserve the running services and follow the user's authorized transition instructions. A non-conflict result is only a limited check of known declarations; it is not permission to change protected data, prior experiments, services or unrelated files. Never stop or restart a service to bypass the guard.
