# Implement and run the first controlled Gate BTC/USDT hierarchical MoE experiment

You are working on my Linux machine in `~/TradingUni`. Use the stronger coding model and High reasoning selected for this session. Report the actual model and effort only if the runtime exposes them. Never claim to have switched models. Do not edit global model settings.

## 1. Assignment and stopping point

Implement, verify and run the first controlled BTC development experiment for my registered M.Sc. AI thesis, “Regime-Aware Mixture-of-Experts for Cryptocurrency Trading.” This is an execution task. I authorize local implementation, tests, a real-data pilot, automatic launch of Phase 1 after verification, checkpointing, evaluation and private local reporting. No live trades, exchange orders, credentials, external uploads or messages.

The research question is whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over individual learnable strategies and simpler combinations. Gross performance is primary. A positive trading return alone cannot establish that the gate helped.

Deliver one working path from raw data to review archive. Create the executable entry point early. Connect the smallest complete version first, using the same actual data adapter, feature builder, labeler, training, selection, prediction, calibration, simulator and reporting paths in pilot and full execution. Scale by configuration. Keep working through failures you can repair. Do not stop after writing a plan, modules, readiness files or test fixtures. Do not ask me to repeat a launch instruction after checks pass.

**Run the Phase 0 data audit and Phase 1 only.** Phase 1 uses three heads, one strategy gate when applicable, seven comparison arms, no HMM, no regime gate, no ETH, no extra L1 size features and no joint fine-tuning. Implement and unit-test the generic joint aggregator for K=1 and K=6 now. Keep later training stages disabled. After the Phase 1 review, recommend the next step and wait for my decision before expanding the experiment.

## 2. Protect existing work and establish provenance

- Resolve the real project root, read applicable repository instructions and inspect the relevant working tree, environment, verified data manifests, experiment scripts, tests and reports. Never reset, clean, overwrite, move or relaunch old experiments. Do not edit the advisor material, thesis draft, raw datasets, shared caches or prior result directories. Work inside a new `~/TradingUni/experiments/gate_hierarchical_moe/`. If occupied, inspect ownership and use a fresh versioned sibling unless resuming this exact experiment. Give every run a unique ID. If this environment cannot access the project, check available local mounts and the user’s actual home directory. Do not initialize a replacement project or pass synthetic data off as real Gate data.
- Inspect the existing `gate_state_trading_moe` work, corrected causal-origin logic, first-hit opportunity analysis, Gate midpoint reconstruction, fold definitions and independent replay checks where available. Locate by content if filenames differ. Reuse verified readers, partitions and accounting utilities only after checking their semantics. Record source paths, versions, hashes, reused functions and changes in `PROVENANCE.md`. Do not inherit an incompatible target, future-dependent masks, old policies, fees or previously selected weights.
- The earlier “Gate midpoint census” report explicitly says representative starts were chosen with hindsight. Inspect its METHODS, coverage report and ledger if present. Reuse verified detection logic and price paths. Never use retrospective representative starts, deduplicated opportunity episodes, hit-day assignments or historical model predictions as the supervised sample or live eligibility set. Reconstruct minute-origin labels and reconcile differences in reference, threshold, horizon, observation grid and counting unit. The old summary alone cannot verify the new target.
- Inspect current processes, sessions, CPU, memory, disk, I/O and GPU occupancy, especially MacroHFT, data collection and other active experiments. Never stop, signal, deprioritize, attach to, rename or reconfigure unrelated jobs. Prefer one low-priority CPU worker, bounded thread pools, streaming column selection and modest memory. No GPU reservation for Phase 1. Use a project-local environment if dependencies are missing. Do not change shared packages. Estimate working storage, choose bounded chunks, avoid duplicating the full book and recheck resource headroom. If temporarily unsafe, use a persistent low-impact wait with backoff and automatic recheck. Report waiting honestly.

## 3. Fix the protocol before scoring

Create `PROTOCOL.md`, a machine-readable resolved configuration, a split manifest and a data manifest. Freeze them with code and input fingerprints before the real experiment. Save all assumptions, time zones, timing conventions, masks, dates, support checks, hypotheses, thresholds, optimizer, seeds, checkpoint selection, metrics and bootstrap settings. Hash selected input partitions or use trustworthy verified content hashes. Keep development, pilot and any reserved final test strictly distinguished. Never inspect a locked period to decide how to configure this study.

Use these defaults if compatible with verified coverage. Document justified implementation adjustments before seeing comparative results. Changes to the target, aggregation, data rights, economic interpretation, causal design or primary comparison require an explicit explanation and my decision if no compliant path exists. Never silently optimize a protocol to make a run look better.

### 3.1 Market clock and labels

- Gate BTC/USDT first. Use UTC integer timestamps and a verified 100 ms best-bid/ask midpoint grid. Verify venue, instrument, units, clock meaning, tick precision, availability at timestamps, sequence integrity, duplicate order, valid-book flags, stale data and gap handling. Distinguish a valid unchanged book from an outage. Confirm the grid is constructed as of each timestamp without future snapshots. Check first/last rows, month and day joins and known early reconstruction gaps. Do not silently substitute VWAP, candles, a different exchange, a coarser clock or a different threshold. If the grid is missing, try the verified reconstruction route on the required data inside the new workspace.
- At each exact UTC minute t, compute using information available by t. Midpoint m=(best_bid+best_ask)/2. Submit an entry decision at t. A hypothetical fill occurs at e=t+δ with δ=100 ms. Use m_e only for the future label anchor and actual simulated entry, never for features, gate inputs, policy thresholds or decision-time eligibility.
- Set h=0.005, exactly 0.5% or 50 basis points per side, and H=600 seconds. Across the 6,000 scheduled grid slots in (e,e+H], use the earliest observed m_s ≥ 1.005 m_e or m_s ≤ 0.995 m_e. Equality counts. Use exact tick-based comparisons where possible. If both sides are reached at different times, the earlier one wins. If neither is hit on a complete path, label NEITHER. A hit exactly at expiry takes precedence over timeout. Do not infer the order inside an ambiguous bar.
- Generate labels for all causal candidate origins independently of simulated position. Store distinct fields for eligible_at_t, scheduled_entry_allowed, anchor_observed, label_observed, hit, upper_given_hit, outcome, trigger_time, censor_reason and, per arm, order and fill status. Keep unavailable labels null. A missing anchor or gap before first resolution censors the label. An already observed first hit remains a known label despite a later gap. Never turn censored rows into negatives or exclude them from live decision eligibility.
- Build the eligible timeline before joining any labels. No future-derived inclusion conditions such as `label >= 0`, future window validity, known future gap boundaries or exit availability. Neither a return nor a lookback may bridge an invalid 100 ms observation. A real-time history reset requires a complete new warm-up. Never concatenate disconnected runs.
- Phase 0 must report per-month and per-training-block coverage, exclusions by reason, anchor failures, censoring, upper/lower/neither counts and rates, conditional balance, time-to-hit quantiles and distinct event clusters under a documented descriptive grouping rule. Keep distinct minute origins even when their outcome windows overlap. Reject accidental duplicate timestamps. Inspect training-side support before fitting. Defer E outcome summaries until evaluation. Check the training-side labels against an independent brute-force scan over a deterministic stratified sample including exact boundaries, missing quotes and cross-partition cases. Explain discrepancies before proceeding.
- If a fitting block genuinely lacks needed classes, first seek a longer verified training prefix within the authorized development period, without choosing by performance. Record sparse evidence, overlapping origins and any limitation on inference. Never lower barriers, change the horizon or select favorable dates to force trades. Sparse but valid results, poor performance and all-flat policies are scientific findings.

### 3.2 Chronology

Use chronological expanding walk-forward folds with disjoint evaluation intervals E. Prefer the three documented prior development windows if compatible with coverage, chronology and reservations. Rebuild origins for this target. Legacy sample counts are diagnostic references only. Otherwise use three contiguous six-month E blocks ending at the last complete authorized development month through December 2025, provided history permits. Preserve all designated holdouts, including any earlier boundary. If history is shorter, use the longest feasible predeclared contiguous development design with at least two forward folds. Never label previously inspected dates as untouched confirmation.

Within each fold, use the following order.

| Block | Allowed use |
|---|---|
| P | Early prefix for training-only scalers and later HMM parameters. Default first six eligible calendar months. |
| A | Expanding expert training, ideally at least twelve months. Include the standalone classifier here. |
| B | Next three months for learned gates on genuinely forward predictions from frozen A models. |
| C | Next two months for calibration only with all upstream models frozen. |
| E | Next held-out development interval for prediction and causal portfolio replay with every setting fixed. |

Resolve exact half-open UTC intervals and publish them. In A and B reserve the final 15% by elapsed time for chronological validation and best-checkpoint selection. Purge earlier supervised origins at every boundary, including internal validation boundaries, unless t+δ+H+δ is strictly before the next block. This is 600.2 seconds with the chosen grid. Apply the full purge even to early hits. Save the latest feature time, decision, anchor, label horizon end, possible scheduled exit and block boundaries as integer UTC times. Assert every inequality and report row counts before and after each mask. Legitimate past feature history may cross a contiguous split. Never carry optimizer or trade state across independent folds. At known E boundaries, stop new entries prospectively early enough to allow scheduled completion. Keep the final time buffer in equity accounting.

Fit stages only on their authorized data. Do not refit A on A+B and keep the old B gates or C calibrators. Invalidate all dependent artifacts when upstream models, features, labels or splits change. A later fold may train on earlier development outcomes only after those outcomes have matured. Never use random train/test splits, full-sample scaling, any future target in eligibility, smoothed HMM posteriors or globally decoded states.

## 4. Phase 1 models and data contract

Use batch dimension N. X is [N,30,1] with 30 one-minute returns from 31 consecutive minute endpoints, plus verified underlying fine-grid continuity. Retain the needed midpoint history or an exactly equivalent reconstruction. In this phase “return-only” means no additional order-book size, imbalance or depth signals. Both arms of the later L1 comparison use the same midpoint basis.

Use natural logarithms, population rolling standard deviations, positive scale floor ε=1e-8 and float64 for reference calculations. Derive these economic signals before standardizing context. Time offsets below are minutes.

```text
l_t = log(m_t)
r_t = l_t - l_(t-1)
s_t = std(r_(t-29), ..., r_t)
T_t = (l_t - l_(t-5)) / (sqrt(5) * max(s_t, ε))
Z_t = (l_t - mean(l_(t-30), ..., l_(t-1))) /
      max(std(l_(t-30), ..., l_(t-1)), ε)
c_raw = [log(max(s_t, ε)), abs(T_t), abs(Z_t)]
c = (c_raw - mean_P) / max(std_P, ε)          # [N,3], columnwise
```

Preserve the economic zero of signed T and Z. Check constant inputs, extreme displacements and saturation. No hidden target-informed clipping. Let σ denote sigmoid and ρ denote numerically stable softplus. Implement these exact structured heads, each [N,1].

```text
b   = σ(β0 + βᵀc)
d_T = σ( ρ(θ_T) * T )
d_M = σ(-ρ(θ_M) * Z )
```

b estimates either hit. d_T and d_M estimate upper-first conditional on a hit. They evaluate every eligible input without seeing whether a hit will occur. Use no free directional intercept or unrestricted directional bypass in the two economic experts. Fit b by binary log loss on all observed labels. Fit d_T and d_M separately by binary log loss only on observed hits. Use y=1 for either hit and u=1 for upper first, u=0 for lower first. Mask undefined targets before evaluating loss. Never multiply a NaN loss by zero. No class resampling or weighting that changes natural prevalence.

Start with CPU PyTorch or an equivalent verified numerical implementation. Proposed reproducible defaults are seeds 42, 43 and 44, Adam at 0.001, batches of 512, up to 50 epochs, patience 6 and minimum validation loss improvement 1e-7. Select the earliest best validation checkpoint by the appropriate unpenalized predictive log loss, no selection on E or trading returns. Record initialization, convergence, gradient and saturation diagnostics. Use deterministic batches for repeatability. If closed-form or convergent deterministic solvers better suit tiny scalar or logistic fits, document the solver, stopping rule and numerical cross-check, reuse the deterministic solution and do not count duplicates as independent fits. Keep the learned gate comparison budget matched. Never select a winning seed.


## 5. Exactly seven primary comparison arms

Train one shared set of A heads per fold and seed. Freeze, hash and reload the selected checkpoints. Generate one immutable table of time-aligned b, d_T, d_M, c, T, Z for the required forward blocks as they become eligible for use. Store the same raw forecasts once and verify their timestamps and exact values across arms 1–6. Never refit a head per allocator. Gate inputs are market context only in Phase 1. Expert outputs enter the mixture and loss, not an extra sequential gate input.

| ID | Arm | Conditional up forecast |
|---|---|---|
| 1 | Trend alone | d_T |
| 2 | Mean reversion alone | d_M |
| 3 | Fixed 50/50 | 0.5 d_T + 0.5 d_M |
| 4 | Learned constant | a=σ(v) |
| 5 | Affine-logit gate | a=σ(Wc+v) |
| 6 | Nonlinear gate | a=σ(W2 tanh(W1 c+v1)+v2) with widths 3→8→1 |
| 7 | Single unrestricted logistic direction classifier | d_free=σ(γ0+γᵀ[T,Z,c]) |

For rows 4–6, a has shape [N,1] and d=a d_T+(1−a)d_M. Learn their parameters on B only. The seventh classifier is a separate model fitted on the same A hit rows as the two experts. It shares b, timestamps, calibration protocol and policy. It is not a weight-only comparison. State that the gates fit on B while the standalone classifier fits on A. This comparison alone cannot isolate nonlinear allocation. A prevalence forecast and flat account may be supplementary sanity references.

Use a single implementation of the following aggregation. For Phase 1, K=1, w=1 and b_1=b. Fixed and individual arms use equivalent constant weights. The classifier supplies its own d in the K=1 path.

### 5.1 Required general joint aggregator

For arbitrary K, b, d_T, d_M and w have shape [N,K]. Equivalently stack directional outputs as [N,K,2]. Broadcast the one a of shape [N,1] across K. Calculate in parallel.

```text
d_k     = a*d_(k,T) + (1-a)*d_(k,M)
joint_k = [b_k*d_k, b_k*(1-d_k), 1-b_k]          # [N,K,3]
p_raw   = sum_k w_k * joint_k                     # [N,3], weights [N,K,1]
b_raw   = p_up + p_down                           # [N,1]
d_raw   = p_up / b_raw                            # [N,1] when b_raw > 0
```

Preserve class order UP, DOWN, NEITHER. For positive hit mass the implied conditional state weights are w_k b_k / b_raw. Never compute the general joint forecast by multiplying separate weighted averages of b_k and d_k. At exactly zero hit mass report direction as unavailable, preserve (0,0,1) through calibration and abstain. Use stable log-sigmoid, log-sum-exp or equivalent operations for training and bounded numerical safeguards only where needed for logs. Never conceal invalid probabilities with unconditional renormalization.

Gate loss is mean negative log likelihood of the observed class. Equivalently sum BCE(y,b_raw) on observed rows and BCE(u,d_raw) on hits only, divided by the number of observed origins. Validate equality numerically. With fixed shared b, only hits carry strategy-gate gradients. It is acceptable to optimize the equivalent mean conditional BCE over hits with a fixed unregularized b and no gate penalty. Record the scaling and full three-class loss. Apply the same convention to all trained strategy gates. Freeze experts in evaluation mode with detached outputs and verify unchanged hashes and absent gradients.

### 5.2 Calibration and attribution

After B, fit a single shared breakout calibrator on C for all seven arms. Fit one conditional direction calibrator per arm on C hits only. Use positive-slope sigmoid scaling of logits, with intercept for b and zero direction intercept to preserve neutrality. Default to a small fixed penalty of 1e-4 on squared deviation from unit slope and zero intercept, added to mean calibration log loss. Use unweighted log loss at natural prevalence. Fix the calibration method and deterministic fallback before evaluation. For missing classes or a degenerate constant predictor use the identity map and flag it. Handle numerical fitting failures explicitly. Apply calibration after joint aggregation.

```text
B = σ(α_b * logit(b_raw) + β_b)
D = σ(α_d * logit(d_raw))
p_cal = [B*D, B*(1-D), 1-B]
```

Run two complete replays per arm. The calibrated system is the primary comparison. The raw identity-map replay isolates the contribution of changing the weights among arms 1–6. Evaluate both with identical thresholds and risk rules. Do not select the better replay after observing E. Report if conclusions change. Check classwise reliability separately because calibration of each binary head alone cannot establish calibration of the joint distribution.

## 6. One causal portfolio simulator

Use the same fine-grid replay for every arm. Predictions and opportunity timestamps align even when different open positions cause different realized entries. Keep a separate ledger per arm, seed, fold and replay. No fees, funding, borrow charges, spread deductions or slippage in primary gross results. State explicitly that midpoint execution and synthetic shorts are research assumptions.

- Begin each E fold flat with equity 1. Position state z is −1, 0 or +1. One open position or pending instruction at a time. No pyramiding, continuous resizing or direct reversal. An action means buy, sell or hold relative to the present position. A close must complete before a later decision can open another position.
- B_min is the observed hit prevalence on A fitting rows, calculated once per fold and shared across all arms. Lock the conditional confidence cutoff at 0.55 before scoring. These are experimental defaults, not previously proven thresholds. If flat, eligible and permitted to enter, buy when B≥B_min and D≥0.55, sell short when B≥B_min and D≤0.45, otherwise hold flat. For the raw replay substitute b_raw and d_raw. Log the score B(2D−1) as a probability difference, never as expected return.
- Fill at the next scheduled valid grid slot e. If that precise slot is invalid, cancel the entry and log it. Do not move the anchor to a later quote. Size signed quantity n=±equity_at_entry/m_e, fixed until exit. Lock both barriers and the expiry at the fill. Ignore subsequent entry forecasts while open. Monitor every grid observation on (e,e+H]. Submit an exit at first hit or expiry, executed one grid step later. Sell to close long or buy to cover short. Include overshoot and the actual timeout gain or loss. The horizon caps intended holding time up to execution delay and outages.
- For unexpected gaps while holding or awaiting exit, carry the position through the outage and close at the first valid recovery quote. Report unmarked duration and gap P&L. Never liquidate at the last pre-gap quote using hindsight. Suspend entries until the causal lookback is valid again. If recovery is unavailable before the fold boundary, flag an unresolved valuation and withhold affected complete-performance claims. Never borrow prices from a sealed period or silently erase the trade.
- First mark existing inventory at each observed price, then process due fills, risk triggers and scheduled decisions in deterministic order. Do not evaluate a barrier at its own entry tick or re-enter on a tick that closed a position. Retain the last valid mark only as an explicitly flagged stale valuation during outages. Never fabricate executable quotes. Update equity as E_i=E_prev+n_prev*(m_i−m_prev) between successive valid marks, then adjust quantity at the fill. Count changes in z at execution. If equity becomes nonpositive, halt that account and report the event. Reconcile mark-to-market, closed trades plus any residual inventory, turnover, daily changes and end equity against an independent calculation.

## 7. Evaluation and evidence

Score all eligible, observed E outcomes, including times when the strategy was already holding a position. Report censored counts separately. Evaluate conditional direction on observed hits only. Never feed an outcome mask to portfolio replay.

- Predictive evidence includes prevalence, support, precision, recall, F1, confusion matrices, balanced accuracy, log loss, Brier scores, average precision and precision–recall curves. Use B_min for hit classification and 0.5 for binary direction with a fixed tie convention. Separately report coverage and selective precision at the trading cutoffs. Include three-class negative log likelihood, multiclass Brier, classwise reliability plots and counts in fixed bins before and after calibration. Report undefined metrics as such. Include denominators and a reason for each unavailable result.
- Report all four primary trading metrics for every arm, fold, seed and replay. Gross compounded return = E_end/E_start−1. Annualized Sharpe = sqrt(365) times arithmetic mean of daily simple gross returns divided by sample standard deviation, with zero cash rate. Include all UTC calendar days, including idle days, using consistent UTC boundary marks. Flag missing marks. Zero variance gives undefined Sharpe, including all-flat accounts. Maximum drawdown is the positive loss magnitude max_i(1−E_i/max_{j≤i} E_j) on the fine-grid equity path. One-way turnover = sum_i |z_i−z_prev|, including forced closes. One completed round trip counts two.
- Include turnover per day, exposure, long/flat/short occupancy, entry and exit counts, hold times, skipped orders, duration and P&L by hit, timeout and gap exit, gross basis points per trade and distributions of strategy weights. Show expert disagreement, signal signs, gain saturation, when the gate changes an action relative to 50/50 and performance on disagreement cases. Never tune the policy to conceal a weak or inactive arm.
- Primary contrast is calibrated nonlinear minus affine-logit gross annualized Sharpe. Key secondary contrasts are against 50/50, learned constant, both individual styles and the unrestricted classifier. Compare raw arm 6 minus arm 5 separately. Report mean paired difference across prespecified seeds using each seed's chronologically linked, nonduplicated E returns, with each fold also shown separately. Chain fold growth factors after rebasing equity. Recompute pooled Sharpe from daily observations. Never average daily returns across seeds to manufacture an ensemble or treat seeds as independent dates.
- Use paired moving-block bootstrap on aligned UTC days, for example 5,000 replicates, RNG seed 20261218, seven-day blocks with 3/14/28-day sensitivity where feasible. Sample within folds and uninterrupted stretches, preserve lengths and pairing across all arms and seeds, and recompute both ratios and their difference in every draw. Report 95% percentile intervals, valid replicate counts, seed variation, daily autocorrelation and limitations. Do not silently drop undefined seed pairs or unstable bootstrap draws. If the planned statistic is undefined or unreliable, report why. A confidence interval spanning zero is inconclusive. This is development evidence.


## 8. Build, verify, launch and recover

Organize modules for market data and time masks, features, labels, splits, heads, gates, aggregation, calibration, fitting, portfolio replay, metrics, reporting and orchestration. Use the existing project style where practical. Define the expected matrix before launching. With three folds and three seeds there are 63 arm evaluations per replay and 126 in total, before any supplementary controls. These are not 126 separate fits. Assert complete unique fold, seed, arm and replay keys and account explicitly for unavailable metrics. Keep one documented executable entry point with full-run, pilot, status, resume, evaluate and package operations. Let the full-run operation drive the following sequence without another user message.

1. Inventory, protocol and input verification.
2. Automated unit and integration checks plus the real-data audit.
3. Small end-to-end BTC pilot and interruption test on training-side data.
4. Automatic Phase 1 launch as soon as scientific checks pass and resources permit.
5. Automatic evaluation, reconciliation, plots, write-up, archive verification and final status.

Use the same substantive code for every step at pilot and production scale. Do not spend the session building a separate framework. If a data scan is costly, start the verified, resumable preparation on development data while completing independent tests. Use chunk boundaries with sufficient historical lookback and forward label overlap. Do not read past authorized cutoffs. Prefer a single shared scan with bounded memory over repeated multi-year full-book reads. Keep label computation separate from the event stream exposed to the simulator. Precomputed future exit information must never be visible to the policy.

### 8.1 Mandatory checks

Write a machine-readable check report with expected values, actual values, tolerances, timestamps, input fingerprints and paths to evidence. Prove these properties with synthetic fixtures and the relevant real-data paths.

- Verify K=1, K=6, singleton and larger batches, expected tensor dimensions, class order, finite values, simplex constraints for w and joint probabilities, a in [0,1], shared broadcasting and no batch-axis softmax. Verify results against an independent scalar implementation, including equal forecasts, one-hot routing, endpoints, near-zero or zero hit mass and extreme logits. Verify sign constraints and 0.5 at zero anchors.
- Mandatory arithmetic example with w=(0.5,0.5), b=(0.1,0.5) and mixed d=(0.8,0.4) must yield (0.14,0.16,0.70), b_raw=0.30 and d_raw=0.14/0.30. The erroneous naive direction average is 0.60. Also embed the example in a six-state fixture with four zero weights.
- Validate observed-label and hit masks, equality and horizon edges, simultaneous timestamp ambiguity, censored versus no-hit events, first-hit ordering, month joins, invalid anchors and gaps after a known hit. Check the equivalence of three-class and conditional losses, zero directional influence from no-hit rows and finite gradients. Require no expert updates during gate fitting.
- Perturb, delete or inject gaps into future market data strictly after selected t with fitted artifacts frozen. Recompute the actual pipeline and prove identical historical features, eligibility, forecasts and decisions through t. Only later fills and labels may change. Alter future label masks without changing the historical decision stream. Verify every fitted object's dependency times, purges and split intersections. For later HMM work include filtered-state prefix invariance.
- Verify identical cached expert values and decision clocks across the six aggregation arms, the same b in all seven, matching day indexes and common execution assumptions. Confirm both replays. Recompute positions and equity from fills independently for long/short, timeout, overshoot, pending execution, gap recovery, no trading and forced closure. Check turnover and drawdown, including a drawdown between decision points. Enforce invariants on all completed runs.
- Run a short real BTC pilot using an earlier development slice with all required fitting classes and disjoint mini-blocks. Exercise all seven arms with one seed, shortened training, prediction export, calibration, both replays, evaluation and a miniature archive. Keep pilot artifacts independent of production. Exercise nontrading and trading paths synthetically if the pilot trades rarely. Never inspect reserved E outcomes or alter policy thresholds to make the pilot trade.
- Run an uninterrupted pilot reference and intentionally interrupt only an isolated duplicate of this pilot after a saved checkpoint. Resume in a fresh process. Compare selected checkpoints, predictions, positions, equity and metrics under declared numeric tolerances. Require exact timestamp, mask and action equality on the deterministic CPU path. Check replay recovery and prevent duplicate or skipped records. Reproduce sample predictions from disk without using the original in-memory model.

Do not bypass a failing integrity check. Repair recoverable failures, preserve logs and rerun affected checks. Do not create launch dependencies on unrequested future modules, GPU access, a particular session manager, advisor files, a hand-created marker, a profitability threshold or an arbitrary minimum Sharpe. If a genuine blocker remains, state the precise failing check, attempted repairs, affected scope and smallest missing input. Finish independent work.

### 8.2 Persistent execution

- Use a unique detached tmux session or equivalent durable local supervisor, a per-run lock and one writer per artifact. Refuse duplicate active launches. Create an atomic status file, append-only progress log and structured event history. Distinguish auditing, testing, pilot, waiting for resources, training, evaluating, packaging, completed and failed. Keep heartbeat, phase, fold, seed, arm or shared stage, epoch, completed/total units, selected metric, last checkpoint, worker PID, session, elapsed time and error text. Flush progress. Persist child failures and exit codes.
- Save atomic latest and best checkpoints with model, optimizer, scheduler if used, epoch/batch cursor, sampler state, RNG states, validation history, selection/patience state, fitted scalers, data/split/protocol/code fingerprints and all needed stage dependencies. Checkpoint costly preprocessing by partition. For replay persist the last processed event, exposure, quantity, open entry, barriers, expiry, pending orders, last mark, equity, running peak, daily bookkeeping and committed output offsets, or restart an inexpensive deterministic replay from a clean atomic boundary. Test the chosen mechanism. Resume exactly once from a compatible checkpoint and reject stale or mismatched inputs. Never load arbitrary untrusted serialized objects.
- Invoke the actual full-run entry point in this task. If the integrated pilot already ran separately, reuse it only when fingerprints match. The supervisor must continue into the real run on success. It must own the complete schedule, validation selection, resume and automatic reporting logic. Ensure this works from a fresh shell with no interactive state. Verify actual advancing work from two observations and a checkpoint, committed output or completed artifact. A shell returning success, a readiness file or a tmux session alone is insufficient. Verify child command, PID and stage. Distinguish the pilot from full training and the supervisor from its worker. If the job finishes quickly, verify completion directly.
- Give exact copy-paste terminal commands with actual paths and IDs for status, following the log, inspecting the worker, viewing the session, safe resume after interruption and opening the completed review. Include them in `RUNBOOK.md`. Report measured throughput and time estimates separately for data scanning, shared training, learned gates, replay and reporting. Count shared work once. Use measured processed units, remaining units, observed epoch range and resource variability. Give a range in Europe/Berlin time. If an estimate has no measured basis, say which measurement is pending.
- Monitor through completion where the session allows. A long job must finish and package automatically if this chat ends. If a session ends while running, leave the durable worker active and report only verified current status, actual completed steps, remaining work and monitoring commands. Never imply that unobserved training or review has finished.

## 9. Review package and completion criteria

Before launch, publish the resolved run directory, command, experiment matrix, date ranges, number of shared and independent fits, check summary and measured pilot throughput. This is informational and requires no acknowledgement. Automatically evaluate each completed fold and produce the consolidated review after the final run.

Create `review/` and a verified local `gate_hierarchical_moe_phase1_<run_id>.zip` with these contents.

- `README.md`, `PROTOCOL.md`, `PROVENANCE.md`, `RUNBOOK.md`, resolved configs, seeds, split and data manifests, environment and dependency versions, relevant source and tests, changes to reused code, exact commands and revision hashes. Include any project-local dependencies needed to reproduce this run, or identify immutable external paths and verified versions.
- Selected and resumable model checkpoints, fitted transforms and calibrators, training histories, early-stopping decisions, logs, verification and interruption reports, pilot summary, resource use and measured timings.
- Label audit, support and censoring tables, timestamps, raw and calibrated predictions, gate weights, eligible-origin and order/fill masks, trade and position ledgers sufficient for independent audit, daily returns, equity and drawdown series, all metrics, paired comparisons, bootstrap summary and diagnostics. Use documented CSV for tables and compressed Parquet or equivalent for large arrays. Store common forecasts once with clear join keys.
- Labeled readable plots for coverage and class balance, learning curves, probability reliability with counts, expert disagreement and gate behavior, equity, drawdown, turnover and paired Sharpe differences with uncertainty. Distinguish raw and calibrated results.
- `EXPERIMENT_REVIEW.md` with a compact result table, conclusions and limitations, and a standalone thesis-ready `methodology_and_results.tex` with equations, precise protocol, tables and figures. Verify that every value comes from persisted outputs and compile when a local TeX toolchain is available. Keep all work separate from advisor and thesis documents. Exclude credentials, entire raw datasets and unrelated projects.
- A manifest with relative paths, file sizes and SHA-256 hashes. Reload saved outputs, reproduce key predictions and recompute primary tables and paired differences independently. Test archive integrity and inspect its contents before declaring completion. Report the verified absolute archive path, size and external SHA-256 digest.

The review must answer whether neural allocation improves on affine allocation, whether the change persists without calibration, how it compares with each simpler arm, whether disagreement and trading frequency give enough evidence, and which single follow-up experiment is justified. Report negative or inconclusive evidence honestly.

## 10. Locked extension design for later review

Preserve these interfaces now. Do not train these extensions in this task.

1. **HMM information.** Fit a six-state Gaussian HMM on standardized one-minute return observations in P only. Use training-only initialization and variance safeguards. Freeze parameters. Chronologically filter q_t(k) proportional to f_k(o_t) times the sum over j of q_(t−1)(j) A_jk, normalizing each step. Reset and warm up after outages. Pass q of shape [N,6] alongside c to the strategy gate. Compare with c alone while keeping pooled experts fixed. Inspect occupancy, dwell times, distinct visits, emissions, support and recurrence. Do not silently substitute fewer states.
2. **Specialization.** Preserve global economic parents. First compare six pairs of directional heads with shared b. Then add state-specific breakout heads as a separate change, producing six groups of three heads, 18 heads total. Each head sees its relevant inputs from the same intact chronological window. Training weights at the origin are 1/6 for all conditions, one-hot argmax(q) for hard membership, or q_k for soft membership. Minimize summed weighted BCE plus common shrinkage toward the frozen pooled parent of that family. Use all observed rows for breakout and hits only for direction. Keep the same total weight per origin. For the specialization comparison hold inference routing fixed at w=q and keep gate inputs, fitting protocol and trading rules matched. Repeat with fixed 50/50 and the two market-dependent strategy gates. Audit weighted counts by class, effective sample size, independent episodes, month recurrence and fallback to pooled parents under support rules fixed before evaluation. Disclose identical pooled copies. Do not manufacture diversity.
3. **Routing.** Keep state training weights separate from inference weights. All heads can evaluate in parallel. Compare equal, hard HMM, HMM-posterior, fitted constant simplex, affine-softmax and nonlinear-softmax regime weights on identical frozen predictions. First hold strategy allocation fixed, then vary it with regime allocation held fixed. The full model has one shared sigmoid strategy gate with output [N,1] and one separate softmax regime gate with output [N,6], both receiving [c,q] of width 9 for returns or 11 with L1. For the initial nonlinear versions use width 8 with tanh and output widths 1 and 6 respectively. Apply softmax over the six regimes within each row. They need no sequential specialist outputs. Always use the joint aggregation in section 5.
4. **L1 and ETH.** Add best-size imbalance I=(Q_bid−Q_ask)/(Q_bid+Q_ask) and V=log(m*(Q_bid+Q_ask)) for positive valid quantities. Initial L1 context appends |I| and V. Retrain return-only and L1 arms on identical valid overlap, warm-up, timestamps, folds, labels and execution conventions. Keep the HMM return-only for this contrast. Extend to ETH only after verifying comparable data and preserving a separate evaluation.
5. **Depth, then joint training.** Replace scalar gains by positive softplus outputs of context networks with two small hidden layers while preserving the multipliers T and −Z. Test depth separately. Then introduce a fresh chronological J block between B and C for joint learning. Use mixture three-class loss plus the prespecified weighted auxiliary expert losses and regularization. Preserve frozen memberships, economic signs and matched all-condition controls. Use fresh forward chunks, predictions before updates and matured labels. Compare with separate-gradient controls on the same J data. Train fixed, affine and nonlinear systems independently with equal budgets, selection rules and paired initializations. Recalibrate on later C. Keep the discrete trading algorithm fixed. A post-hoc 50/50 replacement alone cannot establish the value of jointly trained gating.

Begin now with local discovery and the runnable Phase 1 path. Carry it through verification, launch, evaluation and packaging under the rules above.


## Resolved Phase 1 configuration (before development scoring)

The P/A/B/C/E half-open UTC blocks are recorded in `split_manifest.json`; fold 1 has seven months in A because the earliest available history and fixed 2023 evaluation prevent twelve. A and B reserve the final 15% of elapsed time for validation. The A/B/C fit and validation boundaries use the strict 600.2-second purge. The first six eligible calendar months beginning 2021-07-01 are P. Seeds are 42, 43 and 44. The initial optimizer settings are the protocol defaults. Both replay variants are fixed in advance.

The initial approximate float64 scanner was independently rerun with a conservative ambiguity detector. Exactly three potentially ambiguous labels were resolved from the original decimal order books; the resolved labels and timestamps matched the original scan, and the full 2,368,800-row outcome comparison passed. The simulator resolves any future ambiguous barrier from the source decimal book, failing explicitly on lookup error. The cached midpoint reconstruction uses an exchange-timestamp freshness assumption, not measured local feed receipt. This is retrospective development, not confirmation.
