# Operating the sealed comparison

Only a separate operator approval of the exact proposal digest, schedule and 640 MiB public allocation permits the following dispatch. The preparation task creates neither a production change nor the live approval file. All times below are UTC. The public attempt has no restart or promotion action.

Use the authenticated installation and the exact digest from the separate approval. Persist that decision only after it has been granted. This step exclusively creates a private receipt and fails if one already exists.

```sh
cd ~/TradingUni
a=$PWD/integration/five_handover_5a6108d1/eligibility24_20261231
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
umask 077
python3 -IB - "$a" "$APPROVED_SHA" <<'PYTHON'
from pathlib import Path
import hashlib, json, os, sys
root, expected = Path(sys.argv[1]), sys.argv[2]
assert hashlib.sha256((root / "proposal.json").read_bytes()).hexdigest() == expected
scope = {"plan_sha256": expected, "action": "one 24-hour public-input forecast comparison",
         "utc_start_ms": 1798761600000, "attempts": 1}
with (root / "private/live-approval.json").open("x") as f:
    json.dump(scope, f)
    f.flush()
    os.fsync(f.fileno())
PYTHON
```

With those same variables, dispatch at 23:58:35 on 31 December 2026. The separate preflight and source authentication gate both run again. There is one attempt and one immutable stream generation.

```sh
nice -n19 ionice -c3 experiments/macrohft_benchmark/.venv311/bin/python -IB "$a/guard.py" public --plan-sha256 "$APPROVED_SHA" --approval "$a/private/live-approval.json"
```

The supervisor records the consumed grant before start, watches its own process group and performs the complete closed-journal audit after capture. The default public venue is the reviewed Gate spot websocket endpoint. Read host health during an approved run with `tail -1 "$a"/private/public-health-*.jsonl`. Read the measured dispositions after successful closure with `python3 -m json.tool "$a/private/public/analysis.json"`. The per-origin, per-policy result ledger, models' outputs and account records are private.

If the run stops early, retain all evidence. Once the production guard is healthy, a separate read-only prefix review can be run with the following command. This acquires the same exclusive driver lock, reads the closed or interrupted generation, and never opens a public connection or resumes capture.

```sh
nice -n19 ionice -c3 experiments/macrohft_benchmark/.venv311/bin/python -IB "$a/guard.py" audit-prefix
```

The standalone offline qualification command is `nice -n19 ionice -c3 experiments/macrohft_benchmark/.venv311/bin/python -IB "$a/guard.py" qualify` with the same single-thread environment. A new qualification directory is created each time. The completed evidence and guard receipts remain available without repeating the tests.
