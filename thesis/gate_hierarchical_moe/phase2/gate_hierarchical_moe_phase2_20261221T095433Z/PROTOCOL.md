# Run Phase 2 | Can a nonlinear gate use a second directional signal?

This is the complete execution request for local Codex in `~/TradingUni`. Read it all, then implement and run Phase 2 now. Take it from verification through real pilot, full production, independent checks, interpretation, LaTeX, compact ZIP and scoped GitHub publication. Proceed automatically between stages. No other launch message is required. Earlier protocols, reports and scripts are references only. Do not execute their launch instructions. Do not stop at scaffolding, passing unit tests or an estimated launch time.

## 1. Research decision

The thesis asks whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over individual strategies and simpler combinations. Here we test the strategy gate with one pooled group, fixed experts at inference and no regime layer. This is a new, prespecified **development** comparison on already examined Gate BTC/USDT years. It is chronological within each fold. It cannot provide untouched confirmation.

Phase 1B already compared learned gates with the original reversion forecast and with 0.5. Nearly every entry in the main neural mixture followed trend. The original signed reversion gain reached zero in all 21 Phase 1C fits and the incremental reversion term reached zero in all three Phase 1D folds. Q in 1E/1F follows displacement. Calling Q reversion would reverse its economic meaning. Phase 1F also showed how calibration can move an entry cutoff and how losses on expiry can consume most gains on hits.

Make **one new economic hypothesis** explicit. A price stretched away from its historical mean may continue moving toward it once a partial return has begun. Test the rule below exactly once. Allow the estimated response to be zero. There is no parameter search for better reversion. A neutral result, a negative Sharpe or no trades is an admissible outcome.

The primary estimate is the paired difference in linked annualised gross Sharpe, nonlinear gate minus affine-logit gate. The main mechanism check compares the nonlinear gate with a separately trained nonlinear gate whose second expert is neutral. Hold the information, execution and evaluation clock constant. A performance difference from Phase 1B is descriptive because several definitions have changed. Draw inferences from the matched comparisons **within** Phase 2.

This assignment authorises the new directional fits, gates, comparator and calibration checks specified below. Keep all existing experiments frozen. No HMM fitting, regime routing, L1 size or depth features, ETH, deeper experts, end-to-end optimisation, payoff model, grid search, alternative barrier, costs, live orders or later phase. Retain the joint mixture API for the eventual six-state study. Stop after the Phase 2 review.

## 2. Workspace, immutable inputs and boundaries

Create `~/TradingUni/experiments/gate_hierarchical_moe_phase2_<UTC timestamp>` or resume the unique compatible existing run. Use a single-instance lock and a stable run ID. Apply the publication instructions in section 9 throughout. Copy this file unchanged, hash it and maintain `STATUS.md`, machine-readable status, append-only events, a runbook and amendments. Preserve earlier experiments, the thesis master and advisor materials. Disable writes and Python bytecode in older trees. Work with one low-priority CPU worker, bounded thread and memory use, no GPU reservation and no shared-package changes. Check disk and active jobs. Never stop, signal, attach to, reconfigure or compete aggressively with MacroHFT, collection or other experiments.

Use trusted local originals. Find relocated workspaces by run and content identity. The GitHub baseline is `vertico-defi/btc-regime-moe` at `39335efe7669013c34979747306e12b51602dbd7`. The public `thesis/gate_hierarchical_moe/EXPORT_MANIFEST.json` distinguishes source and sanitised export hashes. It is a reference for locating files. The reviewed public text exports do not contain the full replay dependencies.

| Local reference under `~/TradingUni/experiments` | SHA-256 |
|---|---|
| `gate_hierarchical_moe/RUN_MANIFEST.json` | `f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf` |
| `gate_hierarchical_moe/split_manifest.json` | `cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f` |
| `gate_hierarchical_moe_phase1e_20261219T191902Z/phase1e_trading_review_small.zip` | `5823dfe117d9104404107bef63a4d8fc87638bcab838ac1f27700e2919a106df` |
| `gate_hierarchical_moe_phase1f_20261220T173246Z/phase1f_calibration_review_small.zip` | `e0d751c822956757339ef8852282f0ca7daa625fc0edd1b544c938ddb2ff56ff` |

Verify relevant frozen inputs, manifests, ZIP integrity and actual local source versions. Equivalent payloads require demonstrated hash equivalence. Account for documented amendments and later log appends separately. Reuse inspected feature, calibration, simulator, verification and bootstrap logic via local copies or read-only adapters. The separate independent Phase 1F ZIP is optional. Do not rerun previous experiments or revalidate every historical path.

**No reserved data.** The exclusive upper limit on market observations is 2026-01-01 00:00:00 UTC. Never open a reserved partition, read a later quote, hash an appended file in full, consult later labels or use 2026 for valuation, tuning or troubleshooting. Apply the bounded unbuffered prefix reader from 1F `code/inputs_f.py` to the two original `data/` CSVs. Verify 2,368,800 one-minute rows from 2021-07-01 through 2025-12-31 plus the header. Check these prefix digests.

- `features.csv` — `9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d`
- `phase0_corrected.csv` — `8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4`

The old 1F loader slices away dates before 2023. Adapt it in Phase 2 so early training rows remain available. Audit the 100 ms midpoint grid via bounded monthly byte ranges against the original `data/midpoint_hashes.json` and its manifest. Verify the months used here including December 2021 for January warm-up and January–May 2022. The 43 months checked for 1F alone are insufficient. Access only needed development ranges. Beyond the December warm-up, use the verified frozen P transforms without rescanning the entire P grid. Preserve the historical quote validity, duplicate handling, two-second age bound, decimal tie resolution, continuous history and clock.

## 3. Calendar and labels

Use integer UTC milliseconds, half-open intervals and the actual frozen split file even though its status says proposed. For each y in {2023, 2024, 2025} use the following windows.

| Block | Start inclusive | End exclusive | Purpose |
|---|---|---|---|
| P | 1 Jul 2021 | 1 Jan 2022 | Original frozen context transforms |
| A | 1 Jan 2022 | 1 Aug y−1 | Directional experts and direct comparator |
| B | 1 Aug y−1 | 1 Nov y−1 | Gate fitting and selection |
| C | 1 Nov y−1 | 1 Jan y | Existing breakout calibration and scoring-only direction calibration |
| E | 1 Jan y | 1 Jan y+1 | Frozen annual evaluation |

Split A and B at 85% of **elapsed time**. Use only the earlier parts for fitting. A-validation is a diagnostic for deterministic fits. B-validation selects iterative gate checkpoints. Never refit on validation. For every supervised part, including calibration and primary predictive scoring, require `t + 600200 < part_end` even on early hits. Apply the time mask before accessing outcome values for estimation or scoring. Do not inspect horizon-spanning outcomes at the final boundary, even if a cached field is populated. Save the cutoffs, purged counts and source dependencies. Past context may cross a contiguous boundary. A later fold may train on earlier calendar years as scheduled. Rebuild independent fitted states for each fold. Do not let an earlier fold use later parameters or decisions.

There is one decision per scheduled UTC minute. Use the corrected `eligible_at_t` and finite original features only for the historical eligibility clock. The year-end guard is separate. Before that guard expect 516,535, 506,530 and 522,725 E origins respectively. Verify one-to-one timestamps against the shared breakout series. Never drop a tradable origin using future quote availability, censoring, labels, reversion activation or profitability.

Keep the historical first-hit label. Anchor at the exact t+100 ms midpoint and scan the next 6,000 grid ticks through ten minutes inclusive. The first inclusive ±0.5% crossing wins. Preserve the corrected missing-data rules. An unobservable outcome stays censored. Code 0 means observed neither, 1 upper first and 2 lower first when `label_observed` is true. Mask before computing a loss. Check a reproducibly sampled set of training labels with an independent scan and test boundary and gap cases. Use all observed outcomes for breakout and joint scoring, and only observed resolved hits for directional training and scoring. Do not feed any label field to the execution policy.

## 4. One new reversion hypothesis and fixed expert forecasts

Keep 31 consecutive minute endpoints, 30 one-minute returns [N,30,1] and full underlying grid continuity. Use the same timestamp and history across heads. Compute references in float64, natural logs and population standard deviations. Let x be log midpoint and r its one-minute change. At t use exactly

```text
eps = 1e-8
v = max(std(r[t-29], ..., r[t]), eps)
mu = mean(x[t-30], ..., x[t-1])
s = max(std(x[t-30], ..., x[t-1]), eps)
T = (x[t] - x[t-5]) / (sqrt(5) * v)
Z = (x[t] - mu) / s
Zprev = (x[t-1] - mu) / s
J = r[t] / v
I = 1 if abs(Zprev) >= 1 and Zprev*Z > 0 and abs(Z) < abs(Zprev), else 0
R = -Z * I
D = 1 if T*Z > 0, else 0
c = frozen_P_transform([log(v), abs(T), abs(Z)])
h = [c[0], c[1], c[2], I, D]
```

Use the **same** mu and s for both distances. Recompute Zprev against the window ending at t−1. A lagged rolling Z would change the reference mean. The previous observation was at least one standard deviation from the mean. Price moved inward without crossing or reaching it. For example +1.4 to +1.1 gives R=−1.1, −1.4 to −1.1 gives R=+1.1, and +1.4 to +1.5 or −0.1 gives R=0. Preserve exact zeros. Use a single canonical computation for sign and threshold boundaries. Verify the three old features against the frozen rows and reconcile any discrepancy that changes a screen. Recompute new quantities from underlying endpoints without adding an eligibility restriction.

**Breakout.** For seeds 42, 43 and 44 use the matching 1E `data/fold{fold}_seed{seed}_breakout.npz`, with timestamps and the original C-calibrated probability b. Verify hashes against 1F provenance, raw b against Phase 1 `predictions_e.npz` and calibration against `transforms.json`. Restore missing forecasts only by verified forward inference from the identical frozen A checkpoint and coefficients. Preserve stored precision and crossing decisions. No breakout retraining. The A-fitting prevalence cutoffs are approximately 0.1504323632, 0.1025155634 and 0.0764887109. Use the exact stored values.

**Direction.** Fit separately once per fold on A-fit observed hits. Define pT = sigmoid(gT T) and pM = sigmoid(gM R), conditional upper-first probabilities. Each head sees its signed scalar, with no free intercept or directional bypass. Fit each g ≥ 0 using mean binary log loss plus `0.5 × 10^-6 × g²`. Use the same tiny fixed penalty throughout for finite solutions under separation. The derivative at zero is mean[(0.5−u)X], with u=1 for upper and 0 for lower and X the signed feature. If nonnegative, set g exactly to zero. Otherwise solve the monotone derivative including the penalty by bracketed root finding, verify first-order conditions and cross-check against a second numerical method. Zero inputs give exactly 0.5. Include inactive rows as constant losses. Do not remove them from gate training.

Run two cheap **forecast-only** references using the same scalar fitting rule on A-fit. Use the old −Z signal and the latest move `I × J`. On the active set, sign(R) equals sign(J). This is an important limitation. Compare the latter head with pM on identical active hits to see whether remaining distance or last-move magnitude gives better confidence. They cannot distinguish sides there. Never claim that good predictions alone identify an economic cause. No replays or selection for these probes.

Log support, classes, derivatives at zero, gains, saturation, variance and non-neutral coverage by block. A signal absent in training or a fitted zero is a documented neutral head. Do not force a minimum gain, change the trigger, swap in Q, pool across time or discard a fold. If an entire required supervised block is missing or lacks necessary target support, diagnose it and withhold affected estimates. Genuine sparse activity or a valid all-flat strategy is a finding. Carry all valid comparisons through the review even on collapse.

## 5. Frozen-head experiment matrix

Freeze, reload and hash the heads before fitting gates. Build one immutable per-fold, time-keyed forecast and context table for the subsequent blocks. Keep targets and availability in a separate keyed scoring table. Store T, M forecasts and h on B, C and E. Join the E-only breakout cache solely to E. Neither b nor its C calibration is needed to train or select gates. Scalar heads are deterministic across seeds. All applicable arms receive identical pT, pM, b and clocks. Verify that cached forecasts reproduce from their saved parameters. The strategy gate takes h [N,5] in parallel with the experts. It receives no predictions or outcomes as inputs. Use a trend weight a of shape [N,1], the complement for reversion and **probability-space** pooling.

| ID | Conditional upper probability p | Interpretation |
|---|---|---|
| T | pT | Trend alone |
| M | pM | Reversion alone, neutral when inactive |
| F | 0.5 pT + 0.5 pM | Fixed equal weights |
| K | a pT + (1−a) pM | Fitted scalar weight in [0,1] |
| A | a(h) pT + (1−a(h)) pM | Affine logit with sigmoid output |
| N | a(h) pT + (1−a(h)) pM | Neural gate |
| A0 | a0(h) pT + (1−a0(h)) 0.5 | Independently fitted affine neutral control |
| N0 | a0(h) pT + (1−a0(h)) 0.5 | Independently fitted neural neutral control |
| U | sigmoid(intercept + linear score) | Unrestricted single directional classifier |

Use `A` in result files as an arm ID distinct from the temporal block A. Fit U by logistic regression on A-fit hits with features `[T,Z,J,R,h]` of width 9. Use A-fit-only scaling for its columns, zero constant columns, an unpenalised intercept, mean BCE plus `0.5 × 10^-4 × ||weights||²`, deterministic converged float64 optimisation and a gradient check. Like the individual heads, U is a benchmark. It receives no fitting updates on B.

Fit K, A, N, A0 and N0 on B-fit observed hits only. Use natural-prevalence mean conditional binary log loss on the final mixture p. No gradient to any expert, no breakout weighting, resampling, profit loss or in-sample expert predictions. K is a deterministic one-dimensional convex solve including endpoints. Record flat objectives as unidentified and use 0.5 in the flat case. Share K across seeds. Use stable log probabilities, numerically protected only for logs. Keep decision probabilities unchanged.

A and A0 are Linear(5,1) followed by sigmoid. N and N0 are Linear(5,8), tanh, Linear(8,1), sigmoid. Use identical context including I and D even for neutral controls. Initialise each real/neutral pair identically per architecture, train independently, use identical B rows and deterministic epoch permutations across all four gates per seed. Use paired seeds 42, 43 and 44, CPU PyTorch, Adam 0.001, batches of 512, cap 300 epochs, patience 20, minimum validation improvement 1e−7. Select earliest best B-validation conditional log loss under that rule. Record training curves, best and final epochs, gradient norms, saturated weights and cap hits. This is the single extended Phase 1B budget. No post-result extensions. If pM is identically 0.5 in a fold, verify equality of the paired real and neutral fits and paths under identical inputs.

**One execution policy.** Use calibrated b and the raw pooled direction p in every trading arm. Separate per-arm direction recalibration under fixed numeric cutoffs would move the effective decision boundaries. This choice isolates the allocator in the primary comparison. It follows prior inspection of Phase 1F and is exploratory. Do not select among past calibration settings or compare the new result to a selected historical winner as a controlled effect.

For predictive analysis only, also fit a positive slope with zero intercept for each distinct direction stream on purged C hits. Reuse the Phase 1 `calibrate` method including penalty 1e−4, identity fallbacks and exact neutral ties. Report raw and calibrated scores and effective raw cutoffs. Verify that transforming both cutoffs with the same strictly increasing transform as the forecast preserves threshold decisions in exact arithmetic. Investigate rounding or saturation using logit comparisons. No second trading grid.

For one regime the regime weight is one. Here arm K denotes a constant allocator. Compute `[b p, b(1−p), 1−b]` in UP, DOWN, NEITHER order [N,3]. Test dimensions, finiteness, nonnegativity and row sums. With b=0 return [0,0,1], abstain and treat the conditional direction implied by joint mass as unavailable. Retain the existing six-state arithmetic regression tests. Future multi-regime implementations must sum the within-state joint masses weighted by w, never multiply independently averaged marginals.

## 6. Frozen simulator and pilot

Implement one restartable launcher for verification, pilot, production, reporting and archive verification. Reuse the corrected 1F simulator, exact-price routine, accounting and independent verifier. Adapt hard-coded arms, clocks, cells, group counts and paths in Phase 2 only. Preserve their event ordering. Compare a bounded reference trace with a saved 1F trace to check the adapter. Do not repeat the prior research runs.

1. Each E account starts flat at equity 1. One outstanding instruction or one position with a possible pending exit. No direct reversal, pyramiding, resizing or same-tick re-entry. Only when eligible, flat, permitted and `t+600200 < E_end`, buy for `b >= b_min` and `p >= 0.55`, sell short for `b >= b_min` and `p <= 0.45`. Otherwise hold flat. Ignore new entry signals while occupied. Hold an open position until a prescribed exit.
2. Enter at the exact t+100 ms valid midpoint or cancel. Lock signed quantity ±entry equity divided by fill price. Set symmetric 0.5% barriers from the actual entry. A first hit, including on the last tick, takes precedence over expiry. Submit the exit on the trigger and fill 100 ms later at the actual midpoint including overshoot. Preserve original gap liquidation on first valid recovery, full gap exposure and P&L. No stale fill, invented instrument price, cost, spread deduction or slippage. Shorts are synthetic.
3. Include idle time, expiry returns, exceptional dates, censored opportunities and end buffers. Mark inventory at valid midpoints. Recover a missing midnight account valuation only from provably flat cash. Never obtain a post-2025 mark. Flag unresolved exposure, bankruptcy or irreconcilable accounting and withhold affected complete comparisons. Reconcile positions, orders, turnover, fills, exit timing, equity, daily returns and fine-grid peaks and drawdowns independently.

**Before any new E performance inspection**, freeze protocol, data and code hashes, transforms, UTC splits, parameter counts, optimisers, seed mappings, analysis contrasts, bootstrap, precision tolerances, simulation rules and expected keys in `CONFIG_FROZEN.json`. Record repairs with before/after hashes, invalidate only dependent checkpoints and repeat affected checks. Never repair disappointing results by altering the hypothesis.

Test sign symmetry, activation boundaries and mean crossings, constant prices, scalar boundary solutions, inactive-head gradients, endpoint weights, matched neutral identities, shapes and loss masks. Include synthetic fills, no trades, shorts, exact barriers, horizon ties, cancellation, outages, midnight cash, exposure, calendar limits and accounting. Perturb or remove later prices and label flags with parameters frozen. Earlier features, eligibility, forecasts and actions must remain unchanged. Changing only scoring labels cannot affect the trading path. Verify every fitted object's latest dependency precedes its forward use.

Run an isolated real BTC pilot using fold 1, seed 42, true A/B/C chronology and all nine arms and the first seven UTC days of 2023. Use the actual year-end guard. Extend by whole days until the first common flat boundary with no outstanding instruction, without selecting on returns. Preserve the full production clock. Check a nonzero-fill path with a separate slow reference, including its first several fills and first divergence between gates if one occurs. All-flat individual arms are valid. If all nine are flat, test nonzero fills separately on the saved active 1F pilot reference, without changing the new rules or rerunning a full historical path. Test a deliberate interruption of a gate fit and an interrupted replay in the pilot. Compare with uninterrupted output, including histories excluding timing, selected weights, predictions, orders, trades and daily equity. Never signal unrelated workers. Keep pilot and production artifacts separate. Do not tune from pilot metrics.

## 7. Launch, recovery and completion criteria

After verification passes, start production automatically in the same assignment. There are exactly **9 arms × 3 folds × 3 seeds = 81 annual account keys**, 27 linked paths and 29,592 UTC account-day rows on complete coverage. There are 36 separately trained iterative gate fits across A, N, A0 and N0, plus three deterministic K fits. The fits share data and are statistically dependent. Reuse each deterministic per-fold fit across breakout seeds. Account keys must remain auditable even for identical policies. Duplicated predictions are not independent evidence.

Use atomic checkpoints and fingerprints for every dependency. Persist model, optimiser, best state, patience counter, epoch, sampler and RNG states. Resume only compatible states. An interrupted annual replay can restart cleanly at its own beginning. Verify completed keys before skipping, and reject missing or duplicate days. Record current stage, fold, seed, arm, epoch, completed/total, throughput, resource use and measured ETA with assumptions. Keep a single supervisor responsible through final reporting, verification and archiving. Give exact status, follow-log and resume commands. If temporarily resource constrained, back off and automatically recheck.

Resolve implementation errors in scope and continue. Never bypass data integrity, fabricate completion or wait for permission to take an already authorised step. If a long process must outlive the session, use a durable local supervisor, verify its actual progress and give its identifier and monitoring commands. Distinguish running, pending and completed states. A genuine unresolved integrity issue requires a precise blocker, retained evidence, affected keys and a resume command. Finish all independent work.

## 8. Analysis plan

Calculate per year and seed, then chain the three annual accounts within each seed. Use all 1,096 UTC dates including idle days.

- Gross compounded return = product of daily wealth factors minus one.
- Annualised Sharpe = sqrt(365) times arithmetic mean daily simple return divided by sample standard deviation, zero risk-free rate. Constant series have undefined Sharpe.
- Maximum drawdown = largest positive peak-to-trough loss fraction on fine-grid marked equity, rebased and carrying the historical peak across years. Also give daily drawdown separately.
- One-way turnover = sum of absolute position-state changes, two units per round trip.

Average metrics only after computing each linked seed result. For arm X let S(X) be mean linked Sharpe over paired seeds. Estimate these in order.

1. **Primary** Δ = S(N) − S(A). Does the nonlinear gate add value over the same-context affine logit?
2. **Mechanism** S(N) − S(N0), S(A) − S(A0), S(N0) − S(A0), and Δ − [S(N0) − S(A0)]. Does any advantage persist when the second head carries no directional information?
3. **Benchmarks** N minus each of K, F, T, M and U. Also show K minus F. Do not switch primary comparator after seeing the results.

Use the 1F paired non-wrapping moving-block bootstrap of UTC daily simple returns. Sample blocks within each year and truncate to that year's length. Pair dates across all arms and seeds. Recompute linked Sharpe per seed, form paired contrasts and average within each draw. Use 5,000 draws, NumPy default_rng(20261219) reset per width, batches of 100, years in order. Primary width seven days, sensitivities three and fourteen. Report pointwise 2.5/97.5 percentiles and valid/undefined draw counts. Never substitute zero Sharpe, drop a failed seed or subtract interval endpoints. Undefined constituent metrics make that contrast undefined. Report any conditional-on-defined intervals as such. Show per-year and seed contrasts, leave-one-year-out and single-day influence on Δ. Keep all dates in the main result. The seeds share one history. Intervals condition on frozen fits and follow repeated development use. Describe a primary interval spanning zero as inconclusive. Secondary comparisons are exploratory and unadjusted.

**What did the gate actually do?**

- Report activation, nonneutrality, disagreement, opposing threshold calls, side changes, confidence changes and trend-weight distributions. Separate active disagreements, active agreements, active ties and inactive origins. Use the sign of (pT−0.5)(pM−0.5) on active rows, negative for disagreement, positive for agreement, zero for ties. Report the geometric I and D flags separately. An inactive or zero-gain expert cannot count as opposing trend. Include all eligible, B-passing (breakout screen), calendar-permitted, assuming-flat, actually available, submitted, cancelled and filled counts with denominators. Show whether N ever takes the side opposite T, including filled trades. For these counts require a nonneutral trend forecast and a filled side opposite its sign. Report trend ties separately. Report support by year and distinct active days. Do not infer use of a second strategy from average weights alone.
- At N's own weights compute the score-only neutral substitution `p_same = a pT + (1−a)0.5`. Check `pN−p_same = (1−a)(pM−0.5)` and measure direction and threshold changes. Distinguish this mechanical effect from the independently refitted N0. On inactive rows N and N0 can still differ because their learned weights differ.
- For N versus A and N versus N0, match by fold, seed, entry timestamp and side. Verify common entries have the same prices, exits, reasons and unit returns. Explain unmatched entries by signal and account availability at the decision. Include the first reproducible divergence. Attribute log growth by entry group and by barrier, expiry and recovery. Report counts, holding time, exposure, mean trade log basis points and summed log growth. Reconcile to log terminal wealth and matched-versus-unique differences. Do not add Sharpe contributions. A no-hit probability leaves the payoff at expiry unspecified. Future exit reasons and outages must never determine entry.
- Supplementary predictions include log loss, Brier, coverage, non-tie accuracy, precision, recall, F1 and ten-bin reliability with counts. Use positive hit at b_min for breakout, upper first at p>0.5 on observed hits with ties separately, and the 0.45/0.55 selective rule with abstention and coverage. State confusion-matrix denominators and undefined cases. Score the three-class joint vector with log loss and multiclass Brier. Report raw and C-calibrated direction on identical rows, before and after the breakout screen. Preserve the difference between predictive samples and filled positions.

## 9. Review package and GitHub delivery

Write an English `REPORT.md` and a thesis-ready `results_section.tex` with native LaTeX tables and reproducible plots. Include a standalone wrapper. Compile and check it if available, otherwise give the exact missing dependency. Cover the sample, equations, training chronology, execution, four financial metrics, paired intervals, annual and seed breakdowns, predictive results and limitations. Plot linked gross equity, yearly gate contrasts, weight distributions on disagreement and the signed exit contributions. Separate evidence on nonlinear allocation, reversion versus neutral, and the one-minute continuation explanation. State whether the mechanism was actually identifiable. Recommend one next experiment without launching it. Do not equate predictive improvement with trading improvement or development evidence with deployable returns.

Keep a complete local review with source, frozen configuration, fitted coefficients, best and resumable checkpoints, histories, ledgers, forecasts, accounting checks, logs and reports. Produce one uploadable `phase2_strategy_gate_review_small.zip` targeting under 10 MiB. Include the protocol, amendments, environment, relative path map, hashes, source, tests, launcher, pilot and resume results, gate histories, fitted parameters, calibration, all annual and linked summaries, compressed daily returns with validity flags, paired results, forecast and support tables, matched trades in aggregate, expiry attribution, selected diagnostics, report, LaTeX and checksum manifest. Include small selected gate weights in a portable numeric form for private review. Keep raw quotes, full ledgers, per-origin arrays and bulky checkpoints outside the ZIP.

Extract to a clean directory, validate ZIP CRC and each manifest entry, and independently recompute the primary paired estimate and intervals from the archived daily records without market access or training. Reproduce key report values and record discrepancies. Verify the exact absolute archive path, size and external SHA-256. Do not allow optional publication problems to block archive creation.

### Authorised publication throughout the run

At implementation, verified progress and final reporting milestones, publish eligible Phase 2 work to `https://github.com/vertico-defi/btc-regime-moe.git`, branch `main`, under `thesis/gate_hierarchical_moe/phase2/<run_id>/` with a separate scoped manifest. Read and follow the current repository `AGENTS.md` and `thesis/publication/README.md`. Run the documented publisher from the isolated checkout after reviewing the diff. Set CHECKOUT to that checkout and ALLOWLIST to an external JSON array of the exact approved checkout-relative paths.

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 2 milestone"
```

Only run the second command after the dry run passes. Verify the fetched remote commit and exported blobs. Use an isolated checkout of current main and verify the known backfill commit is an ancestor. Do not treat `~/TradingUni` as a Git checkout or initialise Git there. Leave the nearby checkout, its unpublished instruction commit and unrelated reports intact.

Publish only reviewed, sanitised source, tests, protocol, configuration, methodology, LaTeX and compact aggregate text results. Respect the existing text export and ignore rules, including CSV-to-JSON representation where needed. Keep source and export hashes. No credentials, personal metadata, private absolute paths, raw data, individual records, account traces, model checkpoints, ZIPs, large binaries or unrelated files. No force pushes, history rewrites or visibility changes. Keep separate redacted receipts. If blocked, record the exact problem and pending paths, continue the scientific work and retry publication separately where feasible. Never rerun science to fix Git.

### Final response

Give the run directory, checks passed, key counts, actual runtime, archive path, size, SHA-256, main results table, paired Δ and its interval, neutral-control evidence, number of genuine opposite-side entries, expiry contribution, limitations, and verified GitHub commit links or exact pending state. Confirm the protected data boundary and that other experiments were untouched. Do not silently mark partial work complete. Stop after Phase 2.

