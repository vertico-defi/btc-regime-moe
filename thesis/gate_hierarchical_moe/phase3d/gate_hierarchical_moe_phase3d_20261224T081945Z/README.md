# Phase 3D · Entry payoff and gating

This is an implementation package for the existing Phase 3D run. It is not a result or evidence of live service status. The frozen protocol is included. Respect the separate installation instructions before launch. The final research narrative, after publication, is in [the report](review/REPORT.md) and [the thesis section](review/results_section.tex). The code generates figures. The public exports intentionally omit the review ZIP and all private paths, market data, individual records, fitted artifacts and credentials.

## Scope

Read the included protocol before using the package. Run only on the intended Kali research host with its authenticated historical prerequisites. Do not copy any results into another clock or trade on live models. The published package cannot reconstruct raw inputs. Model selection, threshold profit searches, new upstream training, post-2025 market data and changes to other services are excluded.

The experiment compares F, A and N under four decision rules. Signal quality is measured from hypothetical unit submissions. Trading performance is measured from independent sequential account paths. Numerical outputs are retrospective, gross-of-costs development evidence. Dates are UTC. Each seed has 366 daily records in 2024 and 365 in 2025 for each policy.

## Local use

After approval of the installation and scope, from the existing 3D run root run the following command. The supervisor detaches and guards only its own historical process group. The launch command authorizes the scoped implementation, pilot and results publications in the protocol. Set PHASE3D_PYTHON to an absolute path for the same verified environment used by 3C when needed. The default uses that environment read-only. Never install packages into another experiment's environment.

    bash phase3d_runner/launch.sh resume

The status command and the historical inspector are read-only. The guard checks the expected live process and panel modification time, never account or quote contents. A stale service leaves the heavy work waiting. Investigate externally without signaling the live service. A status of supervisor_spawned is not evidence that the first worker task has executed. Confirm an active supervisor and its worker by identity and read their heartbeat and the task log.

    bash phase3d_runner/launch.sh status
    tail -n 40 logs/progress.log
    tail -F logs/progress.log
    tail -F logs/health.jsonl
    cat phase3d_status.json

Closing a log viewer leaves the worker running. Rerun resume after an interruption. If a valid guard lock exists, inspect its current status rather than trying to start another supervisor. The main routine verifies the design on resume, reuses committed artifacts, restarts uncommitted chunks, and refuses inconsistent receipts. Preserve bad artifacts for investigation. Never reset a valid production directory. If the code must be repaired after the design freeze, preserve its original hashes and document the correction, invalidate only dependent artifacts under the original protocol and revalidate the affected stages. Do not overwrite or waive a check.

Once a year and seed have finished, inspect a local decision from the run root.

    bash phase3d_runner/launch.sh inspect --year 2024 --seed 42 --arm N --screen value --event entry --last 10
    bash phase3d_runner/launch.sh inspect --year 2024 --seed 42 --arm N --screen value --event veto --last 10
    bash phase3d_runner/launch.sh inspect --year 2025 --seed 43 --arm A --screen matched --at 2025-03-03T10:00:00Z

The timestamp is a query example. It may have no eligible decision. The inspector prints nearby valid times. It does not open a forward database.

If only a downstream stage needs attention, the following commands remain isolated from training and production replay. They run under the same historical lock and resource guard.

    bash phase3d_runner/launch.sh report
    bash phase3d_runner/launch.sh archive
    bash phase3d_runner/launch.sh publish
    bash phase3d_runner/launch.sh verify

Publish retries only after science and archive verification. An interrupted or failed publication does not invalidate scientific work. For a workflow drift or Git conflict inspect the sanitized allowlist, current repository guide, remote history and pending commit before retrying. Do not force a push or amend prior phase directories.

## Reproduction on a clean machine

For a compact review archive check the external ZIP digest against its receipt, verify safe unique members and extract to an empty folder. From that folder run the following with a compatible Python 3.11 environment, NumPy, Matplotlib, and pdflatex with standard LaTeX packages. Named versions are in DESIGN_FROZEN.json. The offline check uses the extracted data only. It needs no model checkpoints, online access or running service. It recompiles a private temporary copy of the thesis PDF.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B src/review3d.py

Source package tests use synthetic data in temporary directories, require Git, Python and pdflatex, and send nothing to a remote. Run these on the research host via the resource-guarded supervisor. On a separate test machine the direct command, from the implementation package, is

    PHASE3D_TEX_TEST=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest discover -s src -p 'test_*.py' -v

## Data dictionary and evidence boundary

- models/foldF_seedS.json contains standardized ridge parameters, counts, training moments, control cutoff and matching-quarter fill-count vector. Index j corresponds to j divided by 200. Null cutoff means OFF. Matching targets N in the earlier quarter. It does not equalize later exposure.
- cells/foldF_seedS/economics.npz uses policy by date simple returns, a validity matrix and extrema columns for low, high, terminal, positive fine-grid drawdown and total turnover from unit initial equity. Control paths are checked against the prior review. Fine-grid extrema cannot be reconstructed from daily closes alone.
- Diagnostic CSVs include policy_exposure, exit_classes, outcome_classes, pair_calls, entry_matching, entry_contributions, episode_summary, episode_direction, value_bins, value_groups and support. Payoff scores use basis points. Earnings attribution uses natural log wealth. Censored labels retain actual recovery P&L. Empty groups can be undefined.
- review/tables contains annual, linked, seed_summary, sensitivity and contrasts. Coefficients and primary definitions are in DESIGN_FROZEN.json. Intervals use common within-year block starts and linear quantiles over defined draws. Identical dates across seeds are dependent.
- src/report3d.py generates the four figure panels from the aggregate diagnostics and daily matrices. Public aggregate tables are JSON arrays headed by column names. Some graphics require the private compact review. The compact evidence cannot prove actual price paths, upstream inference, live-worker health, or GitHub delivery. Those checks require the separate full research workspace and external receipts.
