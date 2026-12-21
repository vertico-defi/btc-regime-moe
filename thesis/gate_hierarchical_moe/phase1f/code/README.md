# Phase 1F local runner

Use the original Linux checkout under `~/TradingUni`. The ZIP is a standard Python executable archive. It can also be inspected with `unzip -l`. No setup, training or installation of shared packages is performed.

```bash
python3 ~/Downloads/Gate_MoE_Phase1F_Run.zip
python3 ~/Downloads/Gate_MoE_Phase1F_Run.zip --status
```

Run the first command once to start the detached local supervisor. Run it again to recover an interrupted run. It reuses the same installed directory for this exact bundle. A lock blocks duplicate workers. The launcher prints the exact log path. The default interpreter is the existing Phase 1E Python under `experiments/macrohft_benchmark/.venv311/bin/python`, used read-only. Set `PHASE1F_PYTHON` to the absolute path of a compatible Python if needed. The workflow uses NumPy, pandas, SciPy, Git and the local dependencies of the verified DecimalMidpoint resolver. It runs one low-priority process with CPU library threads restricted to one. The worker does not signal, stop, update or manage any other process.

Use `--foreground` to run the same supervisor synchronously. Inside its timestamped directory, `bash run_phase1f.sh` resumes and `bash run_phase1f.sh --status` prints the status. `tail -n 40 -F run.log` follows progress. If a check fails, inspect the traceback in run.log and the blocked step in status.json. Do not waive a failed comparison or edit a frozen manifest to permit a restart. Correct a missing input in its trusted source location or record an amended implementation in a separate run. Restarting a verified finished run only rechecks the archive and retries GitHub publication.

## GitHub

Read GITHUB.md. Git publication uses the existing checked-out TradingUni repository and its configured GitHub tracking branch. When compatible, a written standing rule is added to the project AGENTS.md. Checks run at implementation, pilot and results milestones. Review github_status.json, especially ignored files, exclusions and the policy field. Use `python3 ~/Downloads/Gate_MoE_Phase1F_Run.zip --retry-github` for a separate retry. A push failure must not invalidate the science. An earlier unpushed backlog requires local review of scope and the existing destination.

## Inputs and outputs

The original Phase 1E folder is `experiments/gate_hierarchical_moe_phase1e_20261219T191902Z`. Keep its saved source files, exact compact ZIP, 3 direction arrays, 9 breakout arrays, calibration JSON and 54 original trace and account pairs. The check also uses the original Phase 1 manifest, split, verified 100 ms bytes, DecimalMidpoint source, corrected feature and label CSVs, transforms, saved E breakout predictions and the original Phase 1D review ZIP. The locked protocol lists the details. A previous preliminary 1F workspace remains untouched. This runner uses its own timestamped workspace.

Before replay the workflow checks ZIP payloads, annual aggregates, provenance, all 43 source-grid slices and every old account. It then tests all 12 strategy and calibration combinations on a common real-data prefix, verifies a restart and launches 54 hybrid accounts. Times vary with the hardware and competing jobs. New replay progress and an ETA based on measured completed paths go to the log. Traces and ledgers remain local. The verified compact output is `phase1f_calibration_review_small.zip`. Look for `ARCHIVE_VERIFIED.json` and phase complete in status.json, then check GitHub separately.

## Offline checks

```bash
python3 Gate_MoE_Phase1F_Run.zip --test
python3 Gate_MoE_Phase1F_Run.zip --offline /path/to/phase1e_trading_review_small.zip
```

Both commands use a temporary workspace. The first uses synthetic data and disposable local Git repositories. The second verifies 54 archived account summaries, 19,728 daily rows and original-cell paired intervals. Neither can replace original ledger verification. To regenerate the paired tables from a completed compact 1F review, extract that review and run the following from the extracted directory.

```bash
python3 -B code/paired.py review/daily_returns.csv.gz check
```

The compact archive includes a checksum manifest of all other members. The report uses the linked calendar-day results and the matched trade analysis. The native LaTeX section requires no external plot images. All interpretations are retrospective. The three seeds share the same historical dates.

For a rough local planning estimate, the 54 corresponding full P2, Q and QD accounts in the original 1E log took about 2 hours 32 minutes in total, excluding the pilot. Additional grid checks, independent verification, new trading paths and machine load can change this substantially. The current-run ETA is computed separately.

The bootstrap installer is copied into code/install_phase1f.py for source control. The local project stores the actual shell entry point at the top of the timestamped experiment folder. The historical 1E simulator is adapted only for the explicit annual pilot guard. The original controller and all earlier experiments are left untouched.
