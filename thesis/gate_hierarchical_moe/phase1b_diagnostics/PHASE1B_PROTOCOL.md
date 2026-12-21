# Resume and run Gate BTC/USDT Phase 1B

Execute this task on my Linux machine now. This file contains the full continuation instructions. I authorise the pilot, interruption test, production launch of the matched experiments below, evaluation and local packaging. No separate message or further launch approval from me is required after the checks pass.

**Work in the existing directory** `~/TradingUni/experiments/gate_hierarchical_moe_phase1b_20261219`. Start with `STATUS.md`, the results directory, the existing four-gate code and any active workers or checkpoints. If the directory has moved, locate the matching directory under `~/TradingUni` by its exact name and recorded provenance. Preserve all prior work. Do not start a new experiment directory or repeat a completed reconciliation merely to regenerate its report.

**The first unfinished milestone is a real pilot of the integrated pipeline.** Build the shortest working path from the existing gate module through selection, calibration, replay and reporting. Execute it in this session. Continue immediately through recovery testing and automatic launch. A plan, unit tests, code modules, an updated status file or a pilot alone are insufficient. If production is already running, verify and monitor that job without duplicating it.

## 1. Check MacroHFT once, read-only, before starting compute

Inspect `~/TradingUni/experiments/macrohft_benchmark`, including the active process, resolved schedule, progress log, completed validations and checkpoint metadata. Report the fold, seed, stage, epoch, chunk, completed and remaining work, best available validation metrics and latest complete checkpoint. Compare two samples while working on Phase 1B. Distinguish the current epoch ETA from a whole-run estimate. If the total schedule or rate is unknown, explain what is missing.

The last user-supplied sample was 2026-12-19 07:57:47 UTC, fold 1, seed 43, hyper stage, epoch 6, chunk 142/827, 30,060 hyper updates. Treat that as historical context. Identify workers by their command and working directory because experiments may share a Python environment.

Leave MacroHFT and other experiments untouched. Do not signal, pause, restart or renice them, change shared packages, move their files or run a second copy. Use spare capacity for Phase 1B. Start with one low-priority CPU worker and bounded PyTorch, BLAS and OpenMP threads. Check available RAM, disk space and I/O before large replays. A missing MacroHFT ETA does not block Phase 1B. If resources are temporarily insufficient, continue independent work and use a durable resource check to defer heavy computation safely. Report queued work as queued.

## 2. Reuse verified evidence and close only outstanding checks

The previous session reported the following Phase 1 evidence. Match it to local outputs and hashes. Reopen an item only if missing, inconsistent, stale or needed to verify a changed dependency.

- All 19 frozen-manifest files matched. The file marked “proposed” was the exact split file frozen and consumed by the runner. Retain its identity and dates.
- All 126 ledgers reconciled. Eight missing UTC midnight quotes affected 336 flat account boundaries. Cash valuation recovered 588 daily returns without price interpolation.
- Calibrated neural minus affine annualised Sharpe was −0.020923. The local seven-day interval was approximately [−0.412, +0.337]. The external audit used a different draw sequence and reported [−0.408, +0.333]. Retain both provenance records. Freeze one reproducible draw procedure for Phase 1B.
- The frozen breakout, trend and reversion forecasts reproduced for all nine fold/seed sets. Of 63 fits, 36 selected epoch 50.
- For the 15 November 2023 long, the reported moves were about +0.37% before the outage and +1.75% across the gap. Retain the trade. Do not screen entries using later outages.

Check whether the source-level outcome and censor export, barrier and fill checks, year-end scoring and scalar convergence diagnostics exist. Complete any missing checks using the existing code. For diagnostics only, solve the two expert gains on the nonnegative domain including zero and the constant gate on [0,1] using the original fitting losses. Compare with the saved fits on the appropriate A or B validation blocks. Never replace the frozen experts in this experiment.

Preserve the original Phase 1 workspace, advisor material, thesis files and reserved final test. Use only the original BTC development periods. No HMM, new assets, L1 expansion, new policy, external upload or live trading.

## 3. Freeze and run the four-way comparison

Does the fitted mean-reversion forecast add value beyond shrinking the trend probability toward 0.5? The earlier entry-only replacement did not simulate the changed position path. Run each arm independently from flat.

| Gate | Real reversion | Neutral control |
|---|---|---|
| Affine-logit | a d_T + (1 − a) d_M | 0.5 + a(d_T − 0.5) |
| Neural, 3 inputs, 8 tanh units, sigmoid output | a d_T + (1 − a) d_M | 0.5 + a(d_T − 0.5) |

Freeze the protocol, source, resolved configuration, data, checkpoint and split fingerprints before comparing new performance. Preserve the Phase 1 scaler, context, chronology, validation cuts and strict 600.2-second purge. Use the original A checkpoints and raw forecasts. Reconstruct missing B/C caches from those checkpoints and verify alignment. Do not retrain or select A on later dates.

Fit each gate on observed hits in B using conditional binary log loss. Match initial parameters, minibatch order and data between real and neutral within each architecture, fold, seed and budget. Use Phase 1 Adam settings, learning rate 0.001, batch size 512 and validation improvement threshold 1e-7. Select solely on B validation. Save the best state and complete training history.

- **Primary comparison** uses at most 50 epochs with patience 6.
- **Convergence sensitivity** uses at most 300 epochs with patience 20 for all four arms from the matched initial states. Keep this analysis separate even if its performance is higher.

Run the primary comparison first. For each budget, four arms × three original folds (2023, 2024, 2025) × seeds 42, 43, 44 gives 36 gate fits and 72 annual raw/calibrated replays. Across both budgets expect 72 gate fits and 144 annual replays, excluding pilot work. Early stopping is allowed. Never choose a budget on E.

Calibrate solely on C with the original shared breakout transform and a separately fitted conditional direction transform per arm. Replay raw and calibrated predictions in E. Use the coherent probabilities (b d, b(1 − d), 1 − b). Preserve the one-minute decisions, midpoint anchor at t + 100 ms, ±0.5% first hit over ten minutes, 100 ms exit delay, original missing-quote rules, training-prevalence breakout cutoff, 0.55/0.45 direction cutoffs, flat/long/short state, no direct reversal, original ±1× starting exposure and zero costs. Future label availability must never determine entry eligibility. Retain both original and strictly year-bounded predictive scores.

## 4. Integrate, test and launch in one execution sequence

1. Reuse the verified Phase 1 components for data, calibration and simulation. Connect the existing Phase 1B module to one actual entry point covering preflight, pilot, resume verification, both budgets, replays, evaluation and archive creation. Use a single-instance lock and atomic, fingerprinted outputs. Keep pilot and production artifacts separate.
2. Run a small integrated real-data pilot using fold 1 and seed 42, all four arms, the real B/C chronology and a fixed contiguous E interval. Use a short pilot budget with at least one resumable checkpoint. Test raw and calibrated replay, finite probabilities, row sums, hit masking, frozen experts, timestamp alignment, position constraints, fills, cash accounting and terminal ledger reconciliation. Exercise the reporting path. Do not tune from pilot E outcomes.
3. Deliberately interrupt only an isolated pilot worker at a known committed checkpoint. Restore optimiser, model, random state, sampler, early stopping and best checkpoint. Compare resumed selections, predictions, trades and final equity with an uninterrupted reference. Validate stage recovery without skipped or duplicated outputs. Fix any discrepancies and rerun affected tests.
4. **Once checks pass, start production automatically in the same session.** Use a durable local supervisor that survives terminal disconnection, with a unique run ID, log, progress counters and safe resume. Verify that a real production worker advances across two observations and that it writes a production artifact. A shell PID alone is insufficient. Chain the sensitivity run, evaluation, reporting and archive verification so they proceed without another user prompt.
5. Continue through completion where the session allows. If the worker outlasts this session, leave the verified job running and give a progress report. If a stage fails, diagnose, repair and resume from compatible outputs. Never bypass an integrity failure. If genuinely blocked after recovery attempts, give the failing command, exact error, last good checkpoint and specific missing dependency. Distinguish pending implementation from an external blocker.

## 5. Evaluate, package and report

The primary result is calibrated neural real minus neural neutral annualised gross Sharpe under the primary budget. Secondary comparisons are affine real minus neutral, neural minus affine under each second forecast, their interaction, and raw and extended-budget sensitivities. Report imprecision honestly.

Link years within each seed. Use all 1,096 UTC days including idle days, zero cash rate, sample standard deviation and sqrt(365). Zero-variance Sharpe is undefined. Average paired differences across seeds. Resample identical contiguous blocks across arms and seeds within each year, 5,000 draws, RNG seed 20261218, seven days primary and 3/14/28 days as checks. Save the sampling procedure or index hashes. Preserve gap flags and distinguish flat cash from unavailable open-position marks. Report gross compounded return, annualised Sharpe, maximum drawdown with valuation frequency labelled, turnover, exposure, seed dispersion and annual paths.

Include conditional and joint log loss, calibration reliability, signal overlap and abstention when flat, actual entries relative to trend, hit/expiry/gap contributions, checkpoint selection and convergence. Reconcile all ledgers. Persist configurations, provenance, source, checkpoints, histories, forecasts or reproducible references, outcome masks, daily equity and returns, trades, comparison tables, plots, methods and limitations. Verify the local review archive and hashes. Keep it separate from the existing thesis and advisor files.

**In the next response lead with the actual production state.** Give the exact workspace, pilot and resume results, worker PID and session if running, last two progress readings, completed/expected fits and replays, measured throughput, ETA with assumptions, copyable monitoring and safe resume commands, and a separate MacroHFT status. On completion give the verified archive path and primary result. Never present the Phase 1 audit as new Phase 1B performance.
