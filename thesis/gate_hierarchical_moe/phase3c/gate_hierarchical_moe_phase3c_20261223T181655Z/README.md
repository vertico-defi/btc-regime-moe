# Gate BTC/USDT • Phase 3C historical runner

Run ID `gate_hierarchical_moe_phase3c_20261223T181655Z`. This code implements investigations A and B on the frozen 2023–2025 development folds. It contains no market observations or fitted parameters. The implementation and pilot milestones are incomplete. Check the final publication receipt and local evidence separately.

## Initial checks

The initial code release is incomplete. `ARCHIVE_PRECHECK.json` contains replication from the two historical review archives and a separate artificial test. Historical account validation, pilot, system health and new results require the research host. The archived 3A comparison of N with A has 3,761 different directional calls among 614,241 breakout-passing seed-minutes. Only six are opposite directions. The original N ledger summaries have 61,446 timeout exits in 79,873 entries. Neither figure estimates the benefit of a stricter cutoff. The legacy breakout mask precedes the annual guard.

## Launch on the research host

Install the `phase3c_runner` directory directly under the existing Phase 3C run directory. Keep the original protocol and prior experiment roots intact. Read `Gate_MoE_Phase3C_Codex.md` and verify its SHA-256 `f127eea50d6f25547ba405f8b2ee362bf44ee7d1be7ef91b877677a6489e6f0a`. Use the same Linux account and read-only Python 3.11 environment used in Phase 3B. The shell wrapper selects that interpreter. `PHASE3C_PYTHON` can name an equivalent absolute interpreter if it moved. Required dependencies include NumPy, pandas, SciPy, CPU PyTorch, Matplotlib, pdflatex, Git and the existing GitHub authentication. The runner installs nothing. Use only one study supervisor. Check that no separate implementation has already launched in this workspace.

```bash
cd "$HOME/TradingUni/experiments/gate_hierarchical_moe_phase3c_20261223T181655Z"
bash phase3c_runner/launch.sh start
bash phase3c_runner/launch.sh status
tail -n 40 -F logs/progress.log
```

Use Ctrl+C to leave tail. The detached job owns a file lock. A second launch is refused. A spawned PID means only a supervisor exists. Check `operational.json` for child identity, time, resource use and current alerts. The supervisor uses OS metadata for the exact paper monitor and file metadata for the standard atomic panel. It never requests quotes or portfolio records. A missing or stale heartbeat or resource pressure pauses new work. It automatically resumes after consecutive healthy checks. Inspect the reason in `logs/health.jsonl`. Do not disable the guard or change a live service to get a pass. If your deployment uses a different path, first establish the identity and document any necessary adaptation.

`phase3c_status.json` records the latest scientific step. Check `logs/test.log` for test failures. `logs/progress.log` includes estimated replay seconds after the pilot and a rolling estimate based on measured new path times. ETA excludes waiting for resources, replication, evaluation, reports and Git. The observer limits historical work to one CPU thread and idle I/O if available. It cannot certify the economic health of the forward accounts. No transfer or upload of private historical data is needed.

## Recovery

Run commands in the same run directory. After an interruption or a reboot first establish which process owns the lock. Investigate an unexpected live-worker status without touching that worker. Inspect the last exception. Resolve a missing dependency without changing a shared environment. A status of `waiting` or `paused` needs no second job.

```bash
bash phase3c_runner/launch.sh status
tail -n 15 logs/health.jsonl
tail -n 60 logs/progress.log
bash phase3c_runner/launch.sh resume
```

Resume validates the frozen configuration, committed account keys, streams and downstream evidence. It may repeat the current unfinished annual path or verification. A damaged prior account, missing native pilot trace, mismatched frozen source or incorrect environment requires local diagnosis. Never substitute unverified data. Record repairs and invalidate only affected work. Preserve valid evidence before a version change.

The optional commands below are separate jobs. Only run one at a time. `report` rebuilds a missing report from nine verified cells before the science marker. `archive` packages completed science. `verify` rechecks an existing ZIP and local evidence. `publish` retries delivery only after successful science and archive checks. After report-only or archive-only recovery use `resume` to finish downstream work.

```bash
bash phase3c_runner/launch.sh report
bash phase3c_runner/launch.sh archive
bash phase3c_runner/launch.sh verify
bash phase3c_runner/launch.sh publish
```

## Inspect historical decisions

After the worker exits, use a named registered policy and a UTC minute, `first-fill` or `first-skip`. The guard keeps these read-only inspections separate from heavy work. Output distinguishes current input, call and state from observations after the decision. An unavailable minute yields an error. The transformed vector has T, Z, J, R, then the five gate features, standardized using the historical scaler. The joint vector is upper, lower, neither. The original trace's pending code can depend on recovery and only appears in the subsequent audit. Do not export these lines.

```bash
bash phase3c_runner/launch.sh trace 1 42 N@native first-fill --previous 4
bash phase3c_runner/launch.sh trace 1 42 N@p20 first-skip --previous 2
bash phase3c_runner/launch.sh trace 3 44 Nj@native first-fill
cat review/REPORT.md
less -S review/tables/contrasts.csv
sha256sum phase3c_diagnostics_review_small.zip
cat ARCHIVE_VERIFIED.json github_status.json
```

## Evidence and file formats

Each `cells/fold{1..3}_seed{42..44}` has a private subdirectory for replay accounts, compact aggregated tables in `diagnostics`, an authenticated `CELL.json` and `economics.npz`. The latter holds one UTC daily-return matrix in registered policy order plus annual extrema, terminal values, fine drawdowns, turnover and dates. The source readers distinguish raw direction from calibrated breakout. Every fixed threshold triggers a new chronological account. Reuse applies only to validated native records. The engine is the hash-checked Phase 3B adapter. Its internal mode labels identify the adapter. The Phase 3C receipt specifies the actual key, cutoff, parentage and method. All traces are historical only.

In `review/tables` the annual and linked files have one row per account. The seed summary and sensitivity files describe dispersion and calendar dependence. The contrast table gives pointwise 95% limits with defined and undefined draw counts. Daily simple returns, gross returns, drawdowns and shares are fractions. Turnover is absolute state change. Empty or NaN ratios are undefined. Trade times and durations are UTC milliseconds unless marked otherwise. Matched comparisons use slot and side. See the protocol for masks and statistical definitions.

The portable research ZIP contains compressed daily returns, extrema, aggregate diagnostics, code, frozen registry, thesis source and PDF. Check its exterior SHA first. In a separate, clean extraction run `python3 -B src/review3c.py`. It checks aggregate accounting and all paired intervals using the independent arithmetic path, regenerates the report text, and rebuilds the PDF. It cannot re-create market observations or raw ledgers. The public GitHub export deliberately excludes daily records and all archives. From the public run directory `python3 -B src/report3c.py . ../phase3c_rendered` rebuilds the paper from aggregate JSON tables in a fresh directory.

The scoped publisher uses the existing reviewed repository rules. If the repository rules change, inspect those changes before retry. A Git error leaves a local publication receipt. No Git operation launches a replay. Only `PHASE3C_COMPLETE.json` together with scientific, archive and remote receipts indicates completion. No study outcome changes a live threshold.
