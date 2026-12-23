# Gate BTC/USDT • Phase 3C • Expert specialization and entry selectivity

**Execution instructions for local Codex | 23 December 2026 | Retrospective development analysis**

Read this entire file, then implement and run both investigations through verified reporting, compact archive creation and scoped GitHub publication. This file plus the user's launch instruction authorizes the full historical job. Keep working after each milestone, including the pilot. No additional launch instruction is needed. The work ends when the evidence below is complete or a concrete blocker remains after reasonable recovery.

## 1. Research decisions

The thesis asks whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over individual strategies and simpler combinations. The historical evaluation years have already been inspected. This is a retrospective mechanism and sensitivity study of their saved chronological predictions. The monitored forward run motivated the questions. Its observations never enter these calculations.

**A. Expert specialization.** How often do the experts differ in ways that let the gate change a trade? When that is possible, how often does the gate change the decision, and what happens to the subsequent account path? Distinguish shared expert predictions, nearly uniform weighting, thresholds, and constraints on an already occupied portfolio.

**B. Entry selectivity.** Holding every forecast fixed, how do exposure, barrier hits, timeout losses, gross performance and the nonlinear gate's incremental value change with the breakout cutoff? The lowest fixed cutoff on the proposed grid above all three historical baselines is 20%. Use it as a prespecified descriptive comparison. Display the entire fixed grid regardless of results.

**Scope is closed.** No fitting, optimization, checkpoint reselection, new calibration, new features, HMM, top-k routing, asset expansion, cost model, timeout prediction head or Investigation C. No optimizing the displayed threshold curve or changing the live policy. Historical gross midpoint results support no claim of executable net profit. Retain every seed, year, flat account and adverse outcome.

## 2. Protect the running experiments first

1. Set `umask 077`. Read applicable project instructions. Create a private, timestamped directory under `~/TradingUni/experiments/gate_hierarchical_moe_phase3c_<UTC>/`. Copy this protocol there and record its SHA-256. Use a unique lock and a stable resume command. If a matching run exists, authenticate it and resume rather than duplicating it. All scientific writes, bytecode, temporary files, figures and logs stay under the new directory. A separate clean checkout is permitted for Git publication. Preserve all prior experiment and advisor files.
2. **The live worker takes priority.** Never invoke `moe`, run a live command, open the live SQLite database, WAL, panel contents, quote tape or account logs, acquire live locks, copy the forward workspace, or touch exchange APIs or credentials. Never signal, pause, restart, renice, reconfigure or take over the live worker, its supervisor, user service or tmux session, or MacroHFT. No system-wide changes, reboot, dependency upgrades in shared environments or broad process-control commands. Do not copy the whole TradingUni tree.
3. Before load, record only operational metadata for the live worker using noninvasive OS queries, such as service state, PID, process start time and system headroom. If available, use only filesystem `stat` on the atomic panel file for heartbeat freshness. Never parse that file. Check for other active experiments. Log the same metadata during and after this job. Do not claim service health from a PID alone. If a live worker expected to be running appears unhealthy, leave it untouched, record the alert and suspend heavy historical work until health returns.
4. Start with **one serial CPU worker**, one thread per numerical library, no GPU, low priority and idle I/O scheduling when supported. Use an isolated or read-only compatible environment, `PYTHONDONTWRITEBYTECODE=1` and run Python without `-O`. Suggested launch environment:

```bash
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES=""
```

   Apply `nice -n 15` and, if supported, `ionice -c 3` to **the new historical workload only**. Never compete for disk space needed by live logging. Measure RSS, disk writes, free space and runtime in the pilot. Use streaming reads and a bounded cache. Reserve at least 5 GiB and additional measured headroom for existing work. Estimate required space before production. If tight, deduplicate immutable inputs, compress private outputs or checkpoint and wait. Delete no previous work.
5. Poll operational health from the supervisor during expensive stages, including hashing, verification, compression and publication. Use short resumable work units. On new missed heartbeats, process changes, swapping, I/O pressure or inadequate headroom, stop dispatching historical work, yield promptly, record the cause and automatically resume when stable. Prefer small chunks to uninterruptible scans. Do not manufacture a live acceptance check or restart any external experiment. If operational telemetry is unavailable, state the limitation and use conservative resource limits.
6. **Hard data boundary** is `2026-01-01T00:00:00Z` exclusive, UTC milliseconds `1767225600000`. Do not read, hash, scan, download or score any 2026 market observation or outcome, including November, forward records or reserved evaluation data. File names and run timestamps may contain 2026. Reuse physically bounded readers for mixed-period sources. No full-file hashing, unbounded decompression, schema inference over tails or loading then filtering. Constrain every exact-price fallback, lookback, fill, exit, audit and spot check before I/O. If a source cannot be bounded safely, use a verified bounded alternative or stop that dependency.

## 3. Authenticate the existing experiment

Start under `~/TradingUni/experiments`. Match by contents and frozen identities if paths moved. Keep a private ledger of paths, source versions, hashes, checks and permitted byte ranges.

| Anchor | Expected local identity |
|---|---|
| Phase 1 | `gate_hierarchical_moe`, the frozen split, transforms and bounded source metadata |
| Phase 2 | `gate_hierarchical_moe_phase2_20261221T095433Z`, config SHA-256 `dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5` |
| Phase 3A | `gate_hierarchical_moe_phase3a_20261221T222741Z/phase3a_four_expert_review_small.zip` |
| Phase 3A ZIP SHA-256 | `054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c` |
| Phase 3B | `gate_hierarchical_moe_phase3b_20261222T220651Z/phase3b_joint_moe_review_small.zip` |
| Phase 3B ZIP SHA-256 | `218e9e58518059617515bc91aa51a60b258087d2df83944f3bcc4866399c703b` |
| Published source references | `vertico-defi/btc-regime-moe` commits `e10eb467e805a21e061a3e5e5722e0d7a1bf76d3` and `00e103fa2438308c10ae54e14a0b2fc6afb994f8` |

Read the two original protocols, amendments, frozen configs, source manifests, runbooks, preflight, pilot and evaluation receipts. Verify ZIP SHA, CRC, safe unique members, internal hashes, design/config dependencies, saved streams, checkpoints and relevant evaluation payloads. Respect the hash-bound Phase 3B grid-reader import repair and the Phase 3A publication supplement. Prior phase launch instructions are historical references only. Do not run their trainers, launchers, mutating verifiers or publishers.

Prefer authenticated, full-precision local arrays over rounded reports. Inspect and adapt vetted helpers into Phase 3C with recorded source and derived hashes. Look at `compile_streams.py`, `phase3b_streams.py`, both account readers, the replay adapters, `engine.py`, `verify.py`, `phase3b_grid.py`, `evaluation_labels.py`, `phase3b_match.py`, `phase3b_paired.py` and the independent daily verifier. Audit hard-coded roots, global imports, stateful caches, fixed registries and path side effects. Keep prior inputs read-only. Verify every grid month actually used by streaming only its permitted bytes against authenticated monthly hashes. Reuse the prior 49-month preflight for provenance. Do not rehash unused months. Record which bytes were checked now. Pin the exact source identities again before replay and on recovery.

If the original Phase 1 CSVs are required, use the historical physically bounded prefix reader for the header plus exactly 2,368,800 minute rows each. Enforce the authenticated byte limits before buffering. The expected prefix SHA-256 values are `9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d` for `data/features.csv` and `8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4` for `data/phase0_corrected.csv`. These are prefix hashes only.

### Calendar and forecast contract

Use the original E evaluation windows and each year's own selected fold models. No applying fold 3 to earlier years. Dates are half-open in UTC.

| Fold | E calendar | Eligible origins before guard per seed | Approximate native cutoff |
|---|---|---:|---:|
| 1 | 2023 | 516,535 | 0.1504323632 |
| 2 | 2024 | 506,530 | 0.1025155634 |
| 3 | 2025 | 522,725 | 0.0764887109 |

Seeds are `42, 43, 44`, paired across all arms. Use exact `training_hit_prevalence` from the authenticated Phase 1 `runs/phase1/fold{fold}_seed{seed}/transforms.json`. Cross-check against Phase 2 and Phase 3 receipts. Never round a decision variable. **7.65% applies only approximately to fold 3.** A fixed 10% loosens two folds and 15% slightly loosens fold 1. Display the signed change from the native cutoff for every fold and setting.

For each of the nine fold/seed cells, read the paired `data/fold{fold}_seed{seed}_E.npz` plus their commit markers from 3A and 3B. Check one-to-one timestamps, common eligibility, equal calibrated breakout `B`, contexts `h`, common starting bank `P` versus `P0` and inherited F/Ff and S/Sf identities. Use safe numeric loading and reject nonfinite, duplicated, misaligned or malformed inputs. No silent inner joins.

| Arm | Directional forecast, given a breakout | Bank and weights |
|---|---|---|
| F | 3A `p_F` | Original `P`, four equal weights |
| A | 3A `p_A` | Same `P`, `weight_A` |
| N | 3A `p_N` | Same `P`, `weight_N` |
| S | 3A `p_S` | Single-network comparator, no gate |
| Aj | 3B `p_Aj` | `P_Aj` and `weight_Aj` |
| Nj | 3B `p_Nj` | `P_Nj` and `weight_Nj` |
| Aj_eq | Row mean of `P_Aj` | Baseline-only diagnostic using Aj's own unchanged experts |
| Nj_eq | Row mean of `P_Nj` | Baseline-only diagnostic using Nj's own unchanged experts |

The last two are deterministic inference controls, **zero new fits**. They isolate the effect of replacing the learned weights at inference, conditional on the trained bank. Phase 3B `Fj` has a separately updated bank and cannot stand in for either control. `Af/Nf` are distinct from the original 3A `A/N`. Never swap co-adapted gates across banks. For same-bank trainable aggregation, the principal comparison is 3A N minus A. Nj minus Aj is a whole-system comparison.

For n origins check `B[n]`, `h[n,5]`, each bank `Q[n,4]`, weight matrix `W[n,4]` and conditional direction `p[n]`. Confirm weights are nonnegative, row-normalized and applied to probabilities. Verify `p = sum_j W_j Q_j` and the convex bounds for every mixture. Use original saved raw directional scores for decisions. Only the breakout uses its inherited calibration. Check joint probabilities `(b p, b(1−p), 1−b)`, including zero-hit mass. No arithmetic pooling of independent decisions across seeds.

Reproduce a deterministic sample of checkpoint-to-forecast calculations per cell from authenticated historical inputs, including boundaries near every cutoff, disagreements and ordinary rows. Use original dtype and inference order. Require exact clocks and discrete decisions, absolute tolerance `1e-12` on independent float64 directional arithmetic and `2e-10` on economic reconstruction. Preserve exact stored breakout streams, reference precision and all screen decisions. Investigate any discrepancy that flips an action. If an array is missing, permit only exact, verified forward reconstruction from the identical frozen artifacts in the new workspace. Document reconstructed versus directly compared material. Never fit a substitute or invent missing outputs.

## 4. Freeze the task registry and pipeline

Implement one resumable historical command with subcommands for status, resume, verification, report-only, archive-only and publication-only retries. Connect the full pipeline before launching expensive production work. Reuse trusted code instead of starting another framework. Do not stop at scaffolding, a plan, tests, pilot completion, a PID or an intermediate commit.

Freeze this machine-readable registry into the run configuration. `native` always resolves to the exact per-cell stored value.

```json
{
  "study": "gate_phase3c",
  "years": [2023, 2024, 2025],
  "seeds": [42, 43, 44],
  "core": ["F", "A", "N", "S", "Aj", "Nj"],
  "native_only": ["Aj_eq", "Nj_eq"],
  "threshold_ids": ["native", "p10", "p15", "p20", "p30", "p40", "p50"],
  "fixed_thresholds": {"p10":0.10,"p15":0.15,"p20":0.20,"p30":0.30,"p40":0.40,"p50":0.50},
  "primary_gate_pair": ["N","A"],
  "focal_selectivity_pair": ["N@p20","N@native"],
  "block_days": [7,3,14],
  "draws_per_width": 5000,
  "rng_seed": 20261219,
  "num_training_tasks": 0
}
```

| Annual account family | Unique keys | Policy |
|---|---:|---|
| Six native arms × nine cells | 54 | Authenticate and reuse, otherwise independently reconstruct |
| Six core arms × six fixed cutoffs × nine cells | 324 | Fresh stateful replays |
| Two own-bank equal-weight controls × nine cells | 18 | Fresh native-cutoff replays |
| **Total** | **396** | **342 new policy paths plus 54 baseline keys** |

The six-model grid alone is 378 annual keys. Adding the own-bank diagnostics gives 44 policies per cell, 132 linked seed/policy accounts and 144,672 UTC daily rows, including 366 days for 2024. The 54 historical keys are shared across investigations. Count distinct registered policies even when their traces are identical. Never double count pilot paths, retries or duplicate copies of a key. Record verified reuse, baseline reconstruction and new policy counts separately.

Before reading new comparative results, seal the scientific configuration, upstream dependencies, threshold and contrast registries, outcome masks, reporting templates, tests, code hashes and environment in `DESIGN_FROZEN.json`. Record that the prior development results were known. Keep repair history separate, hash any necessary implementation corrections, recheck scope, and rerun only invalidated tasks. Do not silently change definitions to fit an observed result.

## 5. Historical replay and controls

Use the verified historical event clock, separate from the forward receive-time implementation. Account state is independent for every key. An action means the call the policy would make if available, whereas a fill is a distinct later event.

1. Begin each E year flat at wealth 1. Evaluate on the frozen one-minute eligible clock. Entry guard is strictly `t + 600200 < E_end` in milliseconds. Use no label, future fill validity or later quote to decide eligibility. Only the breakout threshold varies within each arm in Investigation B.
2. Define `c(p) = −1` for `p ≤ 0.45`, `+1` for `p ≥ 0.55` and `0` otherwise. The assumed-flat signal equals `c(p)` when the guard passes and `b ≥ τ`, otherwise zero. Preserve exact equality behavior. Only an available flat account may submit an entry. No resizing, reversals, pyramiding or same-tick re-entry.
3. Execute at the exact next 100 ms midpoint or cancel the unavailable entry. Use signed quantity `side × entry equity / entry price`. Lock inclusive ±0.5% barriers at the fill. Monitor the next 6,000 100 ms slots through ten minutes. A first hit on the final tick takes precedence over expiry. Fill a hit or timeout exit one grid tick after its trigger at the actual price. Preserve overshoot, exact-price fallback near a boundary, and original gap handling. Hold through an unmarked gap and exit on first valid recovery, retaining the entire P&L. No retrospective liquidation.
4. Preserve cash, exposure and fine-grid peaks. Use original verified UTC day boundaries, including idle days. Recover missing boundary equity from demonstrably flat cash only. Never invent quotes, drop difficult days, look into 2026 or replace a missing held mark with zero return. Report irreconcilable exposure, insolvency or unverified days and withhold affected complete estimates.
5. Gross midpoint prices, synthetic shorts, no transaction costs, spread deductions, funding or slippage. Change no other rule. Track long, short and flat wall-clock occupancy, entry and exit timestamps, execution delays, censored opportunities, gap duration and exposure. Separate first-hit category from exit mechanism and actual realized profit.
6. **Replay the entire eligible sequence at each cutoff.** Filtering the old trade ledger is invalid. Removing an earlier entry can free a later opportunity. Breakout passes on a fixed clock must be nonincreasing with increasing numeric cutoffs. Actual fills, exposure and returns need not be monotone. Cache shared exogenous price-path facts by timestamp only if proven equivalent, never future-dependent eligibility, account state or wealth. Ensure full fine-grid drawdown and event parity under any acceleration.

For each native key check `runs/fold{fold}_seed{seed}/{arm}/`, its commit and input fingerprint, trace, account, guard, B, direction, events, ledger, extrema, daily rows and terminal wealth with the original 3A or 3B reader plus independent reconciliation. Do not write to the source directory. Use a new fingerprint including threshold ID and exact value in Phase 3C. Where a detailed baseline is genuinely absent, replay it from verified inputs in Phase 3C, validate independently against saved economics and flag reconstruction. A contradictory source cannot be treated as missing.

Reproduce the following linked mean Sharpe anchors to display precision, and compare all four metrics to the full-precision tables by year and seed. Never use these rounded numbers as computational inputs.

| F | A | N | S | Aj | Nj |
|---:|---:|---:|---:|---:|---:|
| 0.467221 | 0.435196 | 0.491838 | 0.489557 | 0.039476 | 0.154780 |

For N, verify the historical pooled nine-account exit breakdown of 18,008 hits, 61,446 timeouts and 419 recovery exits. Reconcile native N−A and Nj−Aj to the earlier paired analyses. Document any rounding or differing mask conventions. Unexplained material or discrete discrepancies block affected conclusions.

## 6. Investigation A • Can changing the weights change a trade?

Reproduce the relevant prior diversity, context, routing and matching summaries using their original definitions. Label these as replication checks. The extensions below must separate the possibility of a gate effect from how often it is realized.

### A1. Check what differs between experts

For the starting bank and each of the two joint banks, by fold and seed, calculate all six pairwise probability correlations, mean absolute differences, row ranges, strict disagreement about 0.5, exact ties, vote splits and disagreement of the three-way calls at 0.45 and 0.55. Distinguish opposite calls from trade versus abstention. Report undefined correlations for constant inputs.

Separate all eligible minutes, calendar-permitted minutes, permitted breakout passes, truly available flat opportunities and actual entries. For pairwise decisions use common clocks and both-flat/no-pending eligibility before comparing path-specific fills. For cross-model accounting retain the common original-bank vote group `g0 = count(P_j > 0.5)` plus ties. Report each joint bank's own votes separately.

On observed resolved breakout labels compare per-expert log loss, Brier score, directional error overlap, selective accuracy and support. Compute paired improvements relative to each bank's uniform mixture. Across market contexts show which experts, if any, have complementary errors. Use the existing causal `I` and `D` flags, the original A-fit-only volatility strata and A-fit tertiles for continuous gate inputs. For any new descriptive tertiles fix linear quantiles at 1/3 and 2/3 using the original A-fit clock. Report coincident edges without splitting tied values. Reuse any authenticated edges or reproduce them exactly from the original A-fit membership, never E. Report small samples and class counts. Do not assign a persistent economic identity to a neuron index across unrelated seeds or label these groups as HMM regimes.

Provide a local read-only historical trace command for any registered fold, seed, arm, cutoff and UTC decision minute, including abstentions. Join a short preceding context window to show raw and transformed features, input changes, b, all available expert probabilities and weights, mixed p, joint outcomes, each screen, pre-decision state, action or reason for abstaining, pending orders, fill, exit and wealth. Distinguish what was known at decision time from later outcomes. Use the existing feature definitions and mark inapplicable fields. Document one exact example command. Keep individual traces private. This utility must have no live mode.

### A2. Measure routing leverage

For each bank row let `q_min=min_j Q_j` and `q_max=max_j Q_j`. Calculate

```text
feasible = 1{ c(q_min) != c(q_max) }
opposite_possible = 1{ q_min <= 0.45 and q_max >= 0.55 }
actual_change = 1{ c(p_gate) != c(mean_j Q_j) }
used_fraction = sum(actual_change) / sum(feasible)
```

The feasible flag describes whether any nonnegative, unit-sum weighting, including an extreme choice of one expert, could yield different directional calls on this row. It is an upper bound on routing discretion, not a realizable oracle profit. Use matching masks for numerator and denominator. An empty denominator is undefined. Audit every apparent gate change outside the feasible set, including floating-point boundaries. A policy may be constrained even where forecasts straddle 0.5, or movable when all experts are on one side of 0.5.

For A, N, Aj and Nj, report weight means, quantiles and time variation, average maximum weight, mean total variation from equal weights `0.5 Σ|w_j−0.25|`, entropy `−Σ w_j ln w_j` with `0 ln 0=0`, effective expert count `exp(entropy)` calculated per row, fractional tied maxima and fraction of rows with maximum weight above 0.90. Quantify probability movement and verify

```text
|p_gate − mean(Q)| <= (q_max − q_min) × 0.5 Σ|w_j − 0.25|.
```

For the joint systems verify the per-origin identity

```text
p_Nj − p_Aj = (p_Nj − mean(P_Nj))
            + (mean(P_Nj) − mean(P_Aj))
            − (p_Aj − mean(P_Aj)).
```

It is a probability decomposition. Never attribute Sharpe by summing these probability terms. Do not infer gate failure from nearly uniform weights alone.

### A3. Connect decisions to realized economics

At the native cutoff compare N−A, N−F, A−F, N−S, Nj−Aj, Nj−Nj_eq and Aj−Aj_eq. For each pair provide 3×3 short/skip/long call tables on the common breakout screen and both-available clock, the share of distinct entry instructions, matched, opposite-side and one-sided fills, and the share attributable to earlier state differences. Match entries by exact UTC fill slot and side. Report intersection divided by union with empty unions flagged. Distinguish identical summarized results from identical forecasts and paths.

For N−A, N−F, Nj−Aj and both own-bank pairs, start a divergence episode when both accounts are synchronized flat with no pending order and an actionable decision differs. Include subsequent blocked and replacement trades until both are flat and clear again, irrespective of differing wealth. Include cancellations and zero-P&L episodes. Partition all differential log growth and reconcile to the complete paired log-wealth difference. Flag unclosed segments. Show counts, duration, direction, favorable/adverse hit, timeout and gap contributions and concentration by year. This is path attribution, not an additive decomposition of Sharpe. Do not select only mutually executed trades.

## 7. Investigation B • Is the entry rule selective enough?

Run each of the six core arms at all seven settings. `native` is a fold-dependent historical policy rather than one point on a numerical x-axis. Keep the 0.45/0.55 directional thresholds and every other input and execution rule fixed.

### B1. Assess the probability estimates on the correct populations

Use the authenticated prior purged E scoring reader only downstream of account generation and freeze for both A and B. Preserve the authoritative quote, duplicate, two-second source-age, exact decimal comparison and first-gap censoring rules. Join one-to-one on UTC minute with fixed ex-ante masks. Keep labels out of the replay process. First hit is relative to the valid t+100 ms anchor, over the subsequent ten minutes including the endpoint. Code 0 is observed neither, 1 upper first, 2 lower first. Keep missing or censored outcomes separate.

1. For the common calibrated breakout score b, report its distribution, mean prediction, observation coverage, event frequency, log loss, Brier score and reliability. At every threshold give counts, precision, recall and F1 on common, calendar-permitted, purged observed origins. Use all observations of a seed once, never count six copies of the same breakout forecast as additional samples. Distinguish shared timestamps across seeds.
2. On observed hits only score conditional p with log loss, Brier, directional accuracy, selective coverage and class-specific precision/recall/F1. Keep neutral ties explicit. On all observed outcomes score the three joint probabilities. Show denominators, raw class counts and censoring. Any numerical clipping applies only to reporting logs, never to decisions.
3. Produce a **probability-bin table** using fixed edges 0, .10, .20, .30, .40, .50, .60, .70, .80, 1.00. Use left-closed, right-open intervals with 1 included in the last bin. Separately report results for all eligible observed origins, after the directional screen, and actual native fills. Include predicted b, observed hit rate, direction accuracy conditional on hit, filled trade count, timeout share, mean realized gross return in basis points, total log growth and support as applicable. Never attribute a hypothetical return to an unexecuted trade. Mark empty or unsupported cells. A bin is different from the cumulative `b ≥ τ` screen.
4. The old opportunity census grouped hindsight-selected episodes. Keep those counts distinct from overlapping minute-origin events and executed trades. Do not infer recall by dividing portfolio fills by an old count of episodes.

### B2. Explain where returns come from

For every policy show eligible minutes → calendar-permitted minutes → breakout passes → directional passes → flat and available → orders → fills and cancellations. Show opportunity counts suppressed by occupied state, long/short/flat time, trades per day including idle days, mean and median holding time, and time in recovery. Report long and short outcomes separately.

For filled trades, show mean b versus realized hit fraction for known outcomes, favorable and adverse first hits, neither, censored, and separately actual exit causes. A missing quote after a known hit can change execution without changing the known first hit. A timeout can earn or lose money. Keep recovery trades and account for all fills exactly once in each partition.

For each exit class report count, share, duration, win rate, mean simple return, mean log basis points and summed log growth. Reconcile `Σ log(1+r_trade) = log(terminal equity)` per annual account. Track the percentage of total exposure spent in timeout trades and the observed signed payoff of neither cases. For the focal N comparison explain how much of the change in log wealth accompanies changed timeout, hit and gap exposure. Report both the lost favorable hits and the avoided adverse or timeout trades.

Match every fixed-cutoff ledger to its own native ledger by entry slot and side. Report common, native-only and alternative-only entries, trigger changes versus downstream changes in availability, and their net log contributions. For the focal N comparison at .20 give a complete paired divergence-episode reconciliation as in A3. Record b and both cutoff values at the original divergence. A rule removing low-b entries may still produce replacement trades.

Do not propose a new online rule, promise greater returns or change the running portfolios. The conclusion may recommend an independently evaluated follow-up, including the possibility of no further model change.

## 8. Financial metrics and paired uncertainty

Report full precision in machine-readable outputs. Show each annual cell, each 2023–2025 linked seed path, the unweighted mean of seed metrics and seed dispersion. Link the same seed across calendar years in order, compounding wealth and carrying peaks. No cross-year open positions. Annual account starts at 1 are a bookkeeping normalization.

- Gross compounded return = product of one plus daily simple returns minus one.
- Annualized Sharpe = `sqrt(365) × mean(r_daily) / sample_sd(r_daily, ddof=1)`, zero risk-free rate. Only Sharpe is annualized.
- Maximum drawdown = maximum positive loss fraction from the running peak on the valid fine-grid marked path, including starting equity and inter-year peaks. Separately show daily drawdown. Retain each annual minimum, maximum, terminal wealth and within-year fine drawdown to reconstruct linked drawdown.
- Turnover = sum of absolute changes in position states −1, 0, +1. One completed round trip contributes two units. Never divide by the number of active days for the primary total.

For each contrast compute the linked Sharpe difference **within paired seed first**, then average the three differences. For N−A this measures the nonlinear gate's incremental value on the common bank. For selectivity focus on N at .20 minus N at native, with the corresponding N−A interaction. Also tabulate the four metrics by year, leave-one-year-out and paired seed sensitivity for the focal contrasts. Never average annual Sharpes to estimate the linked Sharpe.

### Locked contrast registry

| Contrast family | Count |
|---|---:|
| Each core arm's six fixed cutoffs minus its own native policy | 36 |
| N−A, N−F, N−S, Nj−Aj at all seven settings | 28 |
| For N−A and Nj−Aj, each fixed-cutoff difference minus that pair's native difference | 12 |
| Nj−Nj_eq and Aj−Aj_eq at native | 2 |
| **Total** | **78** |

Use the prior paired block method. For widths 7 (principal), 3 and 14 days reset `numpy.random.default_rng(20261219)` per width. Use 5,000 draws in 50 batches of 100. In each batch and year in chronological order, draw non-wrapping moving-block starts with `rng.integers(0,n-L+1,size=(100,ceil(n/L)))`, expand into consecutive L-day blocks, truncate to n dates and concatenate the three years. Reuse identical day indices across every policy and seed. Recompute linked Sharpes, then contrast vectors including interactions, then seed means within each draw. Use memory-bounded sub-batches. Check coefficient identities independently and reproduce the native paired values.

Report 2.5% and 97.5% empirical quantiles with linear interpolation, valid and undefined draw counts, and the block width for each contrast. Expect **234 interval records** including any undefined cases. Flat or constant-return accounts have undefined Sharpe, even if return and drawdown are zero. Do not impute zero, silently drop a seed or redraw. A missing required term makes that paired mean undefined. Ignore arms with zero coefficients in that contrast. If some draws are undefined, label finite-only quantiles conditional, display the fraction and withhold strong claims. If the point estimate is undefined, report it as such. Show pointwise intervals as exploratory. No best-threshold inference, significance shopping or use of seeds as independent market histories. A future confirmatory test would require a separately locked rule and genuinely unseen data.

## 9. Execute without another handoff

Proceed in the following order. Run each next valid stage automatically.

1. **Preflight and design.** Authenticate inputs, document live protections, implement the connected pipeline, test it on fixtures, freeze definitions and registries. Before full-scale work verify that scientific and publication paths are isolated. Start an idempotent, detached supervisor under the new workspace, with single-instance locking and a recorded PID, process start time, UTC heartbeat and progress log. Do not use the live unit or tmux session.
2. **Tests.** Cover exact boundaries and ties, convex feasibility and the movement bound, uniform and one-hot mixtures, identical experts, switched sign versus switched call, own-bank controls, no-lookahead by perturbing future labels, and timestamp/seed checks. Exercise nonmonotone fill counts from a stricter cutoff, canceled entries, overshooting and final-tick hits, timeouts, overnight exposure, gap recovery, no reversal, missing midnights, strict year-end bounds, linked peaks, zero variance and paired-draw identities. Test rejection of truncated, duplicate, stale and wrongly keyed outputs. Test bounded reads with a sentinel fixture outside the allowed interval. Never use real 2026 data for this test.
3. **Pilot.** Use fold 1, seed 42, first seven complete UTC days of 2023, all 44 policies and the actual annual guard. Extend by whole days until every account is flat and clear at the pilot boundary, or use exact continuing state and verified prefix comparisons if necessary. No forced end-of-pilot liquidation. Reproduce the six source prefixes and independently trace a cutoff-induced divergence if present. Verify own-bank arithmetic and check the same frozen policy in an independently implemented reference simulator. Exercise an interrupted write, resume from an actual saved checkpoint, reject corrupt receipts in an isolated copy and compare resumed versus uninterrupted results. Test the report and archive readers on small fixtures. Record resource usage and measured duration. A lack of profitability, few trades or identical outputs is not a pilot failure.
4. **Production.** After a passing pilot, seal a production manifest binding the design, pilot receipt and verified source identities. Verify all 54 native account keys and run the 342 new policy paths. Maintain separate receipts for native verification, baseline reconstruction and new work. Run the downstream A and B calculations, paired inference and checks when dependencies pass. A pre-existing account may be reused only after complete validation. No training subprocesses. No self-authorized grid expansion. No waiting for a second launch message.
5. **Recovery and monitoring.** Each immutable task identity binds study version, source hashes, fold, seed, bank, policy, threshold, calendar, code and upstream receipts. Atomically write temporary output, flush, rename and commit a hashed receipt last. On resume validate the exact key, payload, clock and ancestry. Quarantine invalid work only in the new directory. Resume only missing tasks and invalid descendants. Restarting a single uncommitted annual replay is allowed. Persist bootstrap indices or their deterministic generation specification. Verify the exact sets of account, day, comparison and interval keys, not just totals.
6. **Keep the user informed.** Provide the actual run directory and exact copyable commands for progress, logs, status, safe resume, archive verification and publication-only retry. Report pilot and updated production ETA from measured throughput, clearly distinguishing replays from verification and reporting time. Remain engaged until final checks. If an execution session is interrupted, the detached supervisor must continue through evaluation, archive and publication as authorized. A running PID is never scientific completion.
7. **Repair in place within Phase 3C.** Diagnose recoverable errors promptly. Preserve valid checkpoints and document amendments. Continue independent work around genuine blockers, including GitHub failure. Never disable verification to obtain a completion marker or claim an unexecuted step passed.

## 10. Produce a thesis section and an independently reviewable package

Keep a private full run directory with immutable inputs referenced by hashes, code, configuration, receipts, logs, tests, pilot, forensic traces, per-account ledgers, all tables and a data dictionary. Write separate scientific and publication status files. Generate the following deliverables automatically from verified machine-readable outputs.

- `review/REPORT.md` with a one-page advisor summary, precise definitions, baseline verification, mechanism evidence, sensitivity results, paired intervals, limitations, discrepancies and a recommendation for each investigation. Lead with the evidence on N versus A, then the joint systems and the cutoff results. Quantify whether a gate had little opportunity to matter, failed to use available discretion, or changed calls without improving realized outcomes. Distinguish findings that the sample cannot separate.
- `review/results_section.tex`, `review/standalone.tex`, a bibliography if used, native LaTeX tables, reproducible figure sources and a successfully built `review/standalone.pdf`. Include methods, equations, denominators, labeled cross-references, results and discussion in clear academic English. Keep figure paths portable. Use only verified references. Check the rendered pages for clipped tables, broken math, missing labels and unreadable legends. Keep these separate from existing thesis and advisor files.
- At minimum visualize expert dispersion and actionable disagreement, routing weight variation and actual call changes, the screen-to-fill counts, breakout reliability with support, exposure and trades per day, gross performance against cutoff, exit-class contributions, and paired Sharpe estimates with uncertainty. Use common scales, display all three years and seed dispersion, and label the fold-dependent native benchmark separately. No smoothing across thresholds or unsupported extrapolations. Include plots or tables for null and adverse findings.
- `review/tables/` and `review/figures/` with machine-readable sources for every number and panel. Include a compact paired comparison table with both component estimates, signed differences, intervals, support and undefined flags. Distinguish unique market dates, repeated seed observations, entries and events. Round only presentation output.
- `review/REPRODUCE.md` with exact environment versions and commands, plus a small independent offline verifier. The verifier must run without access to the full workspace, network, live process, checkpoints or data files outside the extracted package.

Build `phase3c_diagnostics_review_small.zip` at the run root. Target one file under **10 MiB** for upload to ChatGPT. Include this protocol, frozen design and registries, portable analysis and verification code, compact test and pilot evidence, redacted provenance, source hashes, all aggregate tables, figure sources, write-up, PDF and local recomputation inputs. Include a lossless compressed matrix of all daily returns with date, validity and policy keys, per-account extrema and terminal values, turnover and sufficient counts for the reported diagnostics. Keep raw quotes, tick arrays, individual trades, per-origin forecasts, live material, credentials, large logs, checkpoints and absolute private paths outside the ZIP. Compress or deduplicate redundant renderings before reducing scientific evidence. If the target is impossible, retain the complete verified package and report actual size and why. Never claim a smaller unverified archive is equivalent.

Use a sorted internal manifest with SHA-256 and size for every payload except the manifest itself. Verify CRC, safe unique paths, absence of symlinks, clean extraction into a fresh directory, exact manifest membership and hashes. From extracted files alone, independently recompute annual and linked economics, the 78 point contrasts and all 234 interval records with the same draws. Check every possible count, partition, ratio, displayed table and uncertainty summary against the exported evidence. Compare to the full run at the stated precision and rebuild LaTeX in the clean extraction. Specify which raw market or ledger checks were made locally and cannot be repeated from compact evidence. Record ZIP path, bytes, SHA-256, member count, checks and limitations in `ARCHIVE_VERIFIED.json` **outside** the ZIP. Do not edit the verified ZIP in place.

## 11. Publish the scoped GitHub exports

The user authorizes publication of sanitized Phase 3C research to `https://github.com/vertico-defi/btc-regime-moe.git` on `main` via HTTPS. Read the current `AGENTS.md` and `thesis/publication/README.md` in a clean, isolated checkout of that repository. Do not initialize Git in TradingUni, repurpose a dirty checkout or alter unrelated work. Keep publication separate from scientific tasks, including checkpoints and retries.

1. Prepare coherent implementation, verified pilot/progress and final results milestones as they become available. Clearly label unfinished milestones as incomplete. Use a new subtree `thesis/gate_hierarchical_moe/phase3c/<run_id>/` following the established layout. Include the sanitized protocol, source, tests, runbook, configuration, aggregate verification counts, aggregate results and intervals, methods, LaTeX and plot sources. Make the final README link to the report and explain public versus local reproducibility.
2. Review every eligible text export and all staged differences. Redact private paths and machine identifiers. Keep source and export hashes, reasons for transformations and an exclusion inventory. Never publish private datasets, raw or live observations, daily account histories, individual forecasts, trades, worker metadata, operational logs, checkpoints, archives, binaries, secrets, private manifests or unrelated files. Follow ignore rules. For aggregate tables use the repository's supported text format such as JSON if CSV is ignored. Do not bypass an ignore rule with forced staging.
3. Build a reviewed JSON array of exact checkout-relative paths for each milestone. Check the origin, branch, remote parent, clean index, file contents, expected diff and absence of secrets. Use the existing publisher from the isolated checkout. With `CHECKOUT` and `ALLOWLIST` set to the absolute checkout and private allowlist paths, run

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 3C historical diagnostics and thesis results"
```

   Adapt only the commit message for earlier milestones. Never use a broad add, force push, hard reset of a user's checkout, visibility change or credentials in logs.
4. Fetch the remote result. Verify the commit, ancestry, remote head at verification time, exact changed paths and content of every allowlisted blob against its intended export. If the remote has advanced, distinguish an included commit from the current head and check the exported files there. Record milestone, SHA, URL, branch, file counts, exclusions, verification UTC and pending items in local `github_status.json`. Keep the final receipt external to the already verified archive.
5. On transient failure retry safely with bounded backoff. Preserve a pending commit and allowlist. On an upstream conflict reconcile only owned changes using a fresh checkout and reviewed diff. Follow the documented retry path for an unpushed commit. Never overwrite another change. If publication remains blocked, finish all local work, report the exact reason and give a publication-only retry command. Git failure must never trigger scientific reruns.

## 12. Completion criteria and final response

The supervisor must derive status from verified evidence. Write each success marker only when its condition holds.

| Marker | Required evidence |
|---|---|
| `SCIENCE_COMPLETE` | Frozen design, successful preflight, tests, pilot and recovery, verified 54 baseline keys, 342 new paths, 396 annual keys, 132 linked accounts, 144,672 daily rows, both investigations, 78 contrasts, 234 interval records, reconciliations, report and compiled thesis section |
| `ARCHIVE_VERIFIED` | Clean extraction, payload hashes, successful offline checks and LaTeX rebuild, final ZIP size and SHA-256 |
| `GITHUB_VERIFIED` | Sanitized final publication remotely verified, including all intended milestone exports |
| `PHASE3C_COMPLETE` | All three conditions satisfied, with operational checks and limitations recorded |

Return a concise human-readable summary. Give the main quantified answers to A and B, native replication, focal comparisons and intervals, confidence limits on interpretation, coverage and unresolved issues. State actual runtime, resource impact observed, operational checks before and after, what could not be verified and whether any historical work paused. Confirm no retraining, no reserved data use and no changes to any forward portfolio or previous experiment, only where supported by the audit.

Give absolute local paths to the run, report, PDF, LaTeX, ZIP and receipts, exact review and verification commands, archive size and hash, GitHub links and verified counts. If only publication remains, return `SCIENCE_COMPLETE_PUBLICATION_PENDING` with archive status and the retry command. For any other true blocker give the exact failed check, completed and remaining keys, current supervisor state and safe resume command. Never declare completion based on file existence, unit tests or a process launch. Leave all existing live services alone.

