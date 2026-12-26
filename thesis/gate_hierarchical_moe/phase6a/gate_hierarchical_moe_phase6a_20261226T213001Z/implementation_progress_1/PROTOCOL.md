# Gate BTC/USDT • Phase 6A • Does regime specialization add useful information?

**Execution protocol v1.0 | 26 December 2026 | Retrospective thesis development study**

Read this file completely. On the user's instruction to run Phase 6A, implement, verify and execute the study on the existing Kali research machine. Continue through the connected rehearsal, freeze, pilot, production, evaluation, thesis, compact review and verified GitHub publication without further launch instructions. This Markdown file and the verified local predecessors are sufficient. No new starter ZIP or independent review PDF is required.

## 1. Decision this experiment should support

The thesis asks whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over individual strategies and simpler combinations. Phase 6A isolates a prerequisite. **Can the same economically interpretable expert learn a more useful response in different market conditions, and can those responses change trades?**

The Phase 5C comparison of the actual E5 vote against its neutral substitution in 2025 gave a mean Sharpe difference of −0.525 with a seven-day 95% interval of [−1.135, 0.035]. In the independent review, E1, K6N and K6 each scored worse than a constant 0.5 on screened 2025 hit log loss and Brier score. The 30 busiest dates contained 61.6% of the screened hit observations pooled across seeds. An apparent trading improvement can come from fewer entries or a small number of volatile dates. Those facts motivate the design. They do not predict the outcome.

Hold the six economic signals, their fixed equal allocation, breakout forecasts, entry rule, market clock and simulator constant. Vary how the directional gains are estimated. Include a separate control that can reduce global confidence without using regimes. Use the existing six-state HMM as a fixed causal input. Each specialized bank contains 36 potential state-by-signal responses. A state can strengthen, weaken or silence a signal. It cannot reverse the economic sign. A sign reversal by one head is an implementation error. The mixture can change direction when opposing heads change their relative strength.

**Primary estimand** is the mean over the three matched breakout seeds of the 2023–2025 linked annualized Sharpe difference, partially pooled specialization minus the all-condition bank (`P − G`). Use a paired seven-calendar-day block bootstrap. The key secondary comparison is `P − GC`. Evaluate whether the same origins receive better predictions and which experts actually change decisions. Report unfavorable, flat and undefined results honestly.

The years have been examined in earlier development studies. Describe results as retrospective chronological walk-forward evidence conditional on fitted models. Preserve the reserved period. No new learned gate, hard inference router, top-k routing, learned decision layer, joint optimization, new indicators, neural benchmark, recalibration sweep, threshold search, state count search, ETH, live deployment or later phase is authorized. This study alone cannot answer whether a nonlinear gate beats one neural network.

## 2. Scope, isolation and resource safety

- Work under `<PROJECT_ROOT>/experiments`. Resume a genuine matching `gate_hierarchical_moe_phase6a_<UTC timestamp>` by protocol digest, parent identities and verified receipts. Otherwise create one isolated run. Save the input bytes as `PROTOCOL.md` and record SHA-256. Use a singleton lock and verify process identity before attaching. Never duplicate a running job. Reverify an accepted run without relaunching it. Synthetic work must have a separate namespace and cannot supply a real receipt.
- Keep prior runs, their approval disclosures, manifests, sources, checkpoints, data, accounts, outputs and documents immutable. No retraining, filling in missing predecessor artifacts, rewriting parent launchers or changing prior evidence. Only the new 6A parameters in Section 5 may be learned. Never call a parent scheduler, writer, fit-on-miss or replay-on-miss helper. Adapt verified pure code inside 6A and authenticate all transitive imports.
- Historical Gate BTC/USDT data only. Enforce `timestamp_ms < 1767225600000` before market I/O, including hashes, sample checks, lookup, warm-up, recovery and marking. Use physically bounded sources or verified prefix readers. Never scan a mixed source through 2026. A synthetic calendar endpoint for terminal cash accounting is permissible. Never read a live observation, database, panel contents, portfolio or order. No exchange operations, credentials requests, service changes or system-wide changes.
- Protect `gate_moe_forward`, MacroHFT, other jobs and unrelated worktrees. Reuse the authenticated Phase 5C guard and its stricter inherited requirements for preflight, tests, processing, inspection, reporting, verification and publication. Check live service identity, process metadata and heartbeat-file **stat only**. Never signal unrelated PIDs. Monitor about every two seconds, require heartbeat age at most three seconds, at least 2 GiB available memory, no active swapping and healthy inherited pressure checks. Pause only the verified owned historical worker group on pressure, stale service metadata or unknown safety. Require three consecutive healthy samples for automatic resume. Log events and elapsed pause time. Distinguish swap occupied from active swap traffic.
- Establish actual filesystem free bytes and existing guard thresholds before staging. Retain the greater of the inherited combined floor including its overhead, the workstation's protected reserve and 20 GiB on the research filesystem. Count a reservation only once. Budget other jobs, remaining growth and peak temporary copies above the floor. Measure again after the pilot and through publication. Stream one bounded grid at a time. Reuse immutable inputs read-only, save shared predictions once per fold, use compact typed arrays and hash-bound manifests, and avoid per-seed copies of the 36-column history. No lossy casts, duplicate data lakes, automatic deletion of user files, changing disks, mounting devices or weakening reserves. If genuinely blocked, give the measured shortfall and safely wait or preserve recoverable state.
- Verify the local interpreter, expected at `<PROJECT_ROOT>/experiments/macrohft_benchmark/.venv311/bin/python`. Use isolated Python `-I -B` with assertions enabled for every invocation and child, explicit verified import roots, one CPU worker, one numerical thread, float64, nice +15 and idle I/O if available. No GPU, package installation or bytecode writes. For syntax checks use `ast.parse` or in-memory `compile`. Avoid `py_compile` and `compileall`. Verify no parent writes. Never fake a guard environment.

## 3. Authenticate the predecessor chain

Read actual local protocols, amendments, manifests, receipts and interfaces before integration. Parent paths below are relative to the experiments root. Identify files by role, receipt and SHA-256 of exact bytes. Hash references are integrity checks, never targets to manufacture. Resolve path differences by authenticated lineage. A mismatch in required evidence must be explained and resolved before dependent work. Never substitute the most recent similarly named file.

| Parent run | Artifact | Expected SHA-256 |
|---|---|---|
| `gate_hierarchical_moe_phase5a_20261225T152253Z` | Frozen design | `54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9` |
| 5A | Code manifest | `0ceaa5b93788c13fcd874b9e94b9d04e5da9317be87a81020c38eedf51642e9f` |
| 5A | Accepted corrected review ZIP | `144ded3011ab92ed9e6647396ba7f3e15fee5cf26a965a126b6c411e3125ec89` |
| `gate_hierarchical_moe_phase5b_20261226T110718Z` | Frozen design | `d38fd35d64f9e1beaf01cb034f46d9623a766306d51098bb3b2966f9525a6e06` |
| 5B | Code manifest | `f28363766603e538b4190d4641e9b09f15900ce9dae98cec5317e7943b97b3b5` |
| 5B | Science receipt | `78931e3246308c839a6a459fdbf6bace842a9463be569210a87b121b9c319682` |
| 5B | Accepted review ZIP, 3,411,187 bytes | `2391865201045ffaf57d8dc7888a600f411e3b45fcef396888158023aa664d31` |
| `gate_hierarchical_moe_phase5c_20261226T174325Z` | Frozen design | `be72c66864e8486b1c531fb1ce2d66dd896377e62f09be66279e8170d8a9d533` |
| 5C | Science receipt | `b124bc9f07bc8e492b9dc3dd0622b48f7826f6efff7e94a5c8b2d93ecbd27e58` |
| 5C | Accepted review ZIP, 380,683 bytes | `c82645b61218e8ea733af603b88429dbeff28c466a230b05157f08733565ac9b` |

Use amended 5A and 5B acceptance records and the 5C completion chain. Verify ZIP CRC, manifests, safe member paths and the source bindings needed here. In 5A the original annual gross-return table was superseded. In 5B the supported inspector is additive and the original pre-freeze inspection requirement was missed. The accepted 5B ZIP is under `amendments/diagnostic_v1/accepted/`, distinct from the original root ZIP with the same basename. The 5C ZIP is `review/accepted/phase5c_e5_neutral_control_review_small.zip`. The 5C bytecode incident approval does not carry forward.

### 3.1 Local adapter and positive controls

1. Start with the verified 5C bridge, guarded scheduler, inspector, replay, accounting, matching, bootstrap and publication helpers. Inspect the 5B signal, fit, label and forecast readers and the 5A HMM pipeline. Bind upstream 4B `gate_hierarchical_moe_phase4b_20261225T084552Z` code manifest `db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5` and the authenticated 4A run `gate_hierarchical_moe_phase4a_20261224T143203Z` as applicable. Load arrays with pickle disabled. Use authenticated readers without changing parent enumerations.
2. Resolve 5B `features/YYYY-MM.npz`, `labels/fold{f}.npz`, `models/fold{f}/E{j}/`, `forecasts/fold{f}_e{e}/arrays.npz` and `accounts/fold{f}_e{e}_F6_p20/` via committed payloads. Validate all nine full E breakout streams by timestamp and value against parent evidence and the 4B reader using `Key(f,e,e,'X1','A')` as a parent lookup only. No gate-seed dimension in 6A. Do not assume the 5B B/C arrays supply a breakout predictor trained for use on those earlier dates.
3. Reconstruct the frozen 5B six expert forecasts and F6 using their original gains, scales, operation order and full clocks. Check exact archived E forecasts, calls, bindings, saved annual state/wealth evidence and daily reductions across nine cells. Use the verified F6 panel as a positive control only. Mean linked gross return 0.12909232526416448, Sharpe 0.5825443847846135, maximum drawdown 0.11840235096365763 and turnover 2049.3333333333335. **G must be fitted afresh on the 6A window.** F6 used different training dates.
4. Reproduce the original 5C 2025 K6 minus K6N mean Sharpe difference −0.5246215301670695 and its seven-day bounds −1.1346199606947704 and 0.034595613439569586 from the original numerical evidence with the registered sampler. Use exact counts, dates, masks and calls, absolute aggregate tolerance 1e−10. For the reported 2025 E1/K6N tie discrepancy, audit exact versus near-0.5 values on the original scoring mask and any 0.45/0.55 boundary crossings. Record denominators and any differences without revising parent output. Keep this reporting diagnostic separate from the new comparison.

## 4. Data, chronology and the state filter

Use UTC int64 milliseconds and increasing unique keys. Verify exact alignment across sources. No inner join may hide lost minutes. On the common price/L1 clock require 494,461 / 516,535 / 506,530 / 522,725 selected minutes in 2022 / 2023 / 2024 / 2025, totaling 2,040,251 before supervised purges. Use the original quote age, gap, duplicate, midpoint and L1 continuity rules. Build features on intact chronological histories before masking rows. Never concatenate disconnected periods to form a window or impute future observations.

For fold `f = 1, 2, 3` set `y = 2022 + f`. Define half-open calendar blocks in UTC with midnight endpoints. A starts 1 January 2022 and ends 1 August of y−1. B follows until 1 November of y−1. C follows until 1 January y. E is calendar year y. Split each of A and B at `lo + (hi−lo)*85//100` in integer ms. For each supervised slice separately require `lo ≤ t` and `t + 600200 < hi`. Do not recover purged rows at a join.

| Slice | Role in Phase 6A |
|---|---|
| A-fit | Authenticate the existing HMM and six original signal scales. No training on the HMM's in-sample posterior rows. |
| Former A-validation and B-fit | Their two independently purged sets form W, the only gain-training sample. A-validation has a new, declared training role. |
| B-validation | Post-fit forward diagnostic only. No selection, threshold or fallback tuning. |
| C | Estimate one confidence coefficient for GC from sealed G predictions. Nothing else learns from C. |
| E | Frozen predictions and stateful trading. Unlock evaluation outcome scoring only after all 45 accounts are committed and independently checked. |

Verify each fold's **observed resolved hits**, before signal activation or state weighting, from the bounded labels. The frozen split is authoritative. Diagnose any mismatch without forcing counts.

| Fold | A-fit | Former A-validation | B-fit | W | B-validation | C | E year |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 35,907 | 6,731 | 8,467 | 15,198 | 567 | 4,893 | 2023 |
| 2 | 68,611 | 3,837 | 2,213 | 6,050 | 1,286 | 2,321 | 2024 |
| 3 | 83,509 | 14,312 | 8,729 | 23,041 | 504 | 7,237 | 2025 |

Fold 3 B-validation has 255 upper and 249 lower hits. Verify label encoding against source, with 1 upper, 2 lower, 0 neither, and the observation mask distinguishing censoring. On observed hits only define `y_i = 1` for upper and 0 for lower. No breakout screen, account filter, seed replication or inverse class weighting in W or C. An earlier evaluation year can legitimately be history in a later fold. Enforce access by fold and role. Prefrozen parent checks and historical replay may use the data necessary for those roles. Never expose a fold's E outcomes to fitting, selection, or eligibility.

### 4.1 Causal six-state input

Use 5A `hmm/fold{f}/filtered.npz` with `timestamp, q`, original reset evidence, `FILTERED.json`, `SELECTED.json`, selected parameter arrays, `data/hmm_emissions.npz`, clock join and chunk commitments. Verify the actual receipt chain including the selection receipt as distinct from the numerical parameter file. Confirm that HMM preprocessing, estimation and initialization selection ended within A-fit before W. Check the original two emissions, Phase 2 log volatility and the Phase 4A ten-minute signed standardized displacement `U[:,1]`, their training-only standardization, diagonal Gaussian parameters, transition orientation and stored permutation. Never reorder states a second time.

- Validate the original unsupervised A-fit cutoff on all eligible times before the split, independent of supervised label purges. Expected HMM fit counts are 240,738 / 673,394 / 1,098,970. Full filtered fold prefixes through E contain 1,010,996 / 1,517,526 / 2,040,251 rows. Bind posterior arrays `[N_f,6]` by exact timestamp. State indices k run from 0 to 5 in each fold's canonical order. Expert indices j run from 1 to 6 and have no one-to-one relationship with states.
- Independently check the forward recursion from complete segment starts. For the first row or when the preceding selected timestamp is not exactly 60,000 ms earlier, use prior π. Otherwise use `prior_k = Σ_l q_previous,l T_lk`. Multiply by the current emission density and normalize stably in log space. No other resets at purges, months, years, batches or W boundaries. Use no smoothed probabilities, Viterbi paths, retrospective state relabeling or future emissions. Filtering may carry A-fit history into W.
- Require finite nonnegative stored q and row sums within 1e−12 of one. Verify exact archived array bindings, test causality by changing a synthetic suffix and check independent numeric reconstruction on contiguous spans including gaps, split boundaries and each E year. Use the original verified q for all calculations. Report state occupancy, posterior entropy, dominant mass, switching and effective dates by fold and stage. Describe states by their fitted emissions. Avoid assuming that the same state number has the same interpretation in every fold.

### 4.2 Economic signals

Use 5B's exact signed, pre-gain `signal_fold{f}` matrix `[N,6]`, including the original clipping and activation conventions at feature construction. Independently reconstruct a deterministic sample of at least 256 eligible training rows per fold from verified upstream features and check an additional 256 hit labels per fold against the bounded first-hit reader. Include gaps, month ends and both directions, with edge fixtures when historical examples are absent. Audit all six scales against active A-fit hits. Never derive new model inputs by inverting the old probabilities. A zero old gain can hide a nonzero raw signal.

| j | Signal retained from Phase 5B | Economic meaning |
|---|---|---|
| E1 | Trend continuation | A persistent efficient move confirmed across horizons |
| E2 | Mean reversion | A stretched price has begun moving back |
| E3 | Momentum exhaustion | A slowing move favors the opposing direction |
| E4 | Volatility breakout continuation | A recent shock aligns with a short move in expanding volatility |
| E5 | Best-quote pressure | Signed displayed bid/ask size imbalance |
| E6 | Imbalance recovery | Prior pressure unwinds as depth rises without spread widening |

The original formulas and provenance control. Keep zero signal as exact neutrality. For each head use `a_j = max(sqrt(mean_active(s_j²)), 1e−8)` on active A-fit hits, 1 if empty, and `x_ij = clip(s_ij / a_j, −3, 3)`. Never center, reverse, drop or rescale by state. An empty scale-training set makes the corresponding head unsupported throughout the fold. E5 and E6 represent snapshot information only.

## 5. Frozen intervention and fitting

All five policies use the same six signals, scales, W rows, later market clock and seed-specific breakout stream. Each configured gain is a nonnegative scalar. Fit **once per fold**, independent of breakout seed. Keep equal weight 1/6 on every head, including neutral heads. There is no fitted strategy gate.

| ID | Training rule | Inference |
|---|---|---|
| G | Six global gains on all active W hits | Equal-weight mean of the six experts |
| GC | Reuse G unchanged and fit one global shrinkage factor on C | Shrink the combined G probability toward 0.5 |
| H | Fit local gains using hard dominant-state membership on W | Average the state probabilities with filtered q |
| S | Fit local gains using soft posterior weights on W | Same filtered q averaging |
| P | Partially pool S gains toward their G counterparts | Same filtered q averaging |

H versus S changes training membership and the resulting support masks. H uses soft inference so the comparison does not conflate hard training with hard routing. GC is a procedure-level control with access to a later calibration slice. It is not a trade-count-matched control. The primary P versus G comparison has identical gain-training dates and no C adjustment on either side.

### 5.1 Weighted gain estimation

For head j, let `A_ij = 1[s_ij ≠ 0]`. On W hits use weights `u_i = A_ij` for G, `A_ij × 1[argmax_l q_il = k]` for H and `A_ij × q_ik` for S. The first state in stored order wins an exact argmax tie. Set `m = Σ_i u_i`. For supported fits minimize

```text
L(g) = Σ_i u_i [logaddexp(0, g x_ij) − y_i g x_ij] / m + 0.001 g² / 2
L′(g) = Σ_i u_i x_ij [sigmoid(g x_ij) − y_i] / m + 0.001 g
0 ≤ g ≤ 2
```

Use stable float64, ascending timestamp order and a deterministic reduction. Choose 0 if the derivative at 0 is nonnegative, 2 if the derivative at 2 is nonpositive, otherwise run 64 derivative bisections and use the final midpoint. Check the derivative independently to tolerance 1e−10. It must be nonnegative at the lower bound, nonpositive at the upper bound or zero in the interior. Preserve objective, boundary derivatives, final derivative, gains, support, reason codes and fit lineage. A supported optimum of zero is a valid result.

### 5.2 Sparse support and partial pooling

The following thresholds and the pooling constant are prespecified 6A design choices. Apply them to W only. Never search them or lower them in response to results. For each G, H and S candidate record mass, class masses, active rows, weighted days and Kish size `m² / Σ_i u_i²`. For zero mass record zero Kish size and zero effective dates by convention, flag unsupported and skip division and optimization. Require all of the following.

- Mass at least 100, Kish size at least 100, and mass at least 20 for each direction.
- At least 10 distinct UTC dates each carrying at least 1 unit of active weight.
- At least 20 non-overlapping opportunity windows. Scan active eligible hits in chronological order. For G use all active hits, H only the assigned state, S only rows with `q_ik ≥ 1/6`. Keep the earliest, then the earliest strictly after the prior retained time plus 600,200 ms, and repeat without resetting at midnight. This checks coverage only. Keep the full eligible weighted likelihood for fitting. Non-overlap cannot prove statistical independence.

If G is unsupported, set its gain and every corresponding local gain to zero with distinct reasons. Otherwise an unsupported H or S cell uses that signal's G gain. P inherits S's support. Never replace a supported zero optimum by a fallback. Report eligibility, failures of each test and overlapping causes. For each supported S cell define

```text
m_d     = Σ_{i on UTC date d} u_i
D_eff   = m² / Σ_d m_d²
rho     = D_eff / (D_eff + 30)
g_P,jk  = g_G,j + rho (g_S,jk − g_G,j)
```

For fallback cells set rho to 0 and copy G exactly. This deterministic shrinkage gives equal local/global influence at 30 effective dates. It is a heuristic for concentration, not an independence estimate or a fitted Bayesian model. Preserve S and G separately. Check P is between them. Report how much posterior mass actually uses local estimates, broken out by active signal. Keep H and S masks and their intersection for interpretation.

### 5.3 From fitted gains to probabilities

For policy R in H, S, P, compute on every eligible row, including those on which an account is occupied,

```text
v_tjk    = sigmoid(g_R,jk × x_tj)                       [n,6 signals,6 states]
p_R,tj   = 0.5 + Σ_k q_tk (v_tjk − 0.5)               [n,6 signals]
p_R,t    = 0.5 + (1/6) Σ_j (p_R,tj − 0.5)             [n]
p_G,tj   = sigmoid(g_G,j × x_tj)
p_G,t    = 0.5 + (1/6) Σ_j (p_G,tj − 0.5)
p_GC,t   = 0.5 + alpha (p_G,t − 0.5)
```

Use bounded batches, a fixed reduction order and exact copies for identical state predictions and for alpha endpoints. Guarantee all-neutral rows yield exactly 0.5, all-fallback rows reproduce G, and one-hot q recovers the corresponding state's predictions. Average probabilities, never logits or gains across states. Keep near-0.5 diagnostics separate from exact ties. No rounding, epsilon voting or clipping for trading.

After sealing G, H, S, P and the timestamp-keyed G forecasts on C, fit **one alpha per fold** on all observed C hits. Minimize unpenalized mean binary log loss with `alpha ∈ [0,1]`. For `d_i = p_G,i − 0.5` and `r_i = 0.5 + alpha d_i` use derivative `mean[d_i (r_i−y_i)/(r_i(1−r_i))]` and the same endpoint/bisection rule with bounds 0 and 1. If there are no C hits or all d are exactly zero, use identity 1 with a reason. No C feedback to the gain estimators and no per-seed fitting.

For each verified breakout seed e let b be the original probability of either barrier. For every policy p report `[b p, b (1−p), 1−b]` for upper first, lower first and neither. Require finite values in [0,1] and sums within 1e−12 of one. Check against an explicit state-by-state joint calculation. The formula factors here because every state shares the identical b. If b is zero the joint masses are [0,0,1]. Never divide by zero. No new breakout fit or scoring calibrator.

## 6. Frozen replay and cohort accounting

Use the verified historical p20 simulator. If the internal 4A replay accepts only F, A, N, use F purely to transport a supplied scalar directional forecast after demonstrating parity. Record the actual 6A policy ID independently.

1. One decision per eligible minute with `t + 600200 < E_end`. If b ≥ 0.20 and p ≥ 0.55 the flat-account call is LONG. If b ≥ 0.20 and p ≤ 0.45 it is SHORT. Otherwise ABSTAIN. Keep raw calls even while occupied. An available flat account alone may submit. Position state is short, flat or long. Buy opens long or closes short, sell opens short or closes long, otherwise hold. No flipping, resizing, pyramiding, discretionary exits or same-exit-tick re-entry.
2. Start each annual account flat at wealth 1. Fill at the valid t+100 ms historical midpoint or cancel under the original rule. Signed quantity is side × entry wealth / fill price. Observe the next 6,000 100 ms slots for inclusive ±0.5% fill-relative first passage. A last-slot hit beats timeout. Apply the original one-slot exit latency, exact decimal fallback, missing-quote, cancellation, pending, recovery and marking rules. Preserve open exposure through gaps and reconcile terminal exposure within the physical bound. Never invent a price.
3. Preserve the observed upper, lower, neither and censored label distinctions. Censoring in scoring cannot suppress a decision, fill or trade. Availability cannot depend on a future valid fill, eventual label, future outage or future screen. A gap recovery may produce an economic return even when the hypothetical forecast outcome is unknown.
4. Zero fees, zero funding, midpoint execution, no slippage adjustment. Use the same common clocks, risk constraints and marks for all arms. Reconcile each annual ledger to independent reconstruction of calls, state transitions, fills, holdings, exits, cash, marks, equity, daily returns and extrema. Exact discrete equality and inherited absolute economic tolerance 2e−10. Preserve all trades, including gaps and extreme outcomes.

### Expected production inventory

| Unit | Required logical count |
|---|---:|
| Folds / previously fitted HMM filters / breakout streams | 3 / 3 / 9 |
| Global gain slots / GC coefficients | 18 / 3 |
| H, S, P state-by-signal slots | 108 each, 324 combined |
| Distinct fold-policy directional series before seed screens | 15 |
| New annual replay keys, 3 folds × 3 seeds × 5 policies | 45 |
| Linked accounts, 3 seeds × 5 policies | 15 |
| Daily rows, 1,096 dates × 3 seeds × 5 policies | 16,440 |
| Ordered policy pairs / registered statistics / interval rows | 7 / 14 / 42 |

Run all 45 annual policy keys with their own state and receipts. Identical paths remain visible and are never independent replications. No inherited annual account substitutes for a new policy. Exclude pilots and F6 controls from production totals. Distinguish the 216 possible H/S fits from supported optimizations, unsupported slots and P's 108 derived slots. Report effective numbers of active, nonzero and distinct experts alongside configured counts. Never force a nonzero solution or a trade.

## 7. Registered analysis

### 7.1 Estimands and data layout

Freeze the daily return array with named axes `[1096 UTC dates, 3 seeds, 5 policies]` and the annual extrema array `[3 years, 3 seeds, 5 policies, 5 fields]` in inherited field order, explicitly mapping low, high, end, within-year drawdown and turnover. Policy order G, GC, H, S, P. Seeds 42, 43, 44. Verify dates, axes, uniqueness and leap day. Check every annual slice by year, seed and policy against terminal wealth **before** averaging. Include a regression test that fails under the old 5A indexing defect.

For each annual path and each date-linked path calculate gross compounded return `prod(1+r_d)−1`, annualized Sharpe `sqrt(365) mean(r_d)/sd(r_d,ddof=1)` with no risk-free deduction, fine-grid maximum drawdown as a positive loss and turnover `Σ |Δposition|` using unit states. Link annual wealth multiplicatively. Carry prior peaks so cross-year drawdown uses scaled intrayear lows relative to prior peaks as well as within-year drawdowns. Sum turnover. Reconcile daily compounding and scaled year-end wealth. Report individual seed paths and equally weighted means of path metrics. Do not average annual Sharpes to estimate linked Sharpe.

For each pair below compute left minus right in (i) annualized linked Sharpe, larger better, and (ii) raw conditional log loss on common observed hits passing each seed's b ≥ 0.20 screen across all three years, smaller better. Include every such hit irrespective of portfolio state. The point estimate is the mean of three within-seed differences. An undefined required seed makes that statistic undefined. Record why. Zero-variance Sharpe remains undefined even for an all-cash path. Keep the other metrics.

| Pair | Question |
|---|---|
| P − G | Primary Sharpe comparison. Does partial pooling improve on global training? |
| P − GC | Does specialization outperform a simpler reduction in confidence? |
| GC − G | How much does that confidence adjustment alone change performance? |
| H − G | What happens with hard training assignments? |
| S − G | What happens with soft training membership? |
| S − H | How sensitive are results to training membership and support? |
| P − S | What does pooling add to soft training? |

For log loss, store per-date, per-seed paired loss sums and counts including zero-count dates. Sum over dates then divide by the seed's total screened hits, then average the three differences. Clip only inside logs at 1e−12. Never replace a zero denominator. Check the identities `P−G = (P−GC)+(GC−G) = (P−S)+(S−G)` and `S−G = (S−H)+(H−G)` on finite estimates and paired draws to numerical precision.

### 7.2 Uncertainty

Use the verified 5B/5C paired within-year calendar-day moving-block procedure. The sole primary interval is seven days for P − G linked Sharpe. All other intervals are secondary, diagnostic or sensitivity analyses. For each block length L in 7, 3, 14 reset NumPy `default_rng(20261219)`. In each of 50 batches of 100 replicates visit years in order, n = 365, 366, 365. Draw `rng.integers(0,n-L+1,size=(100,(n+L-1)//L))`. Expand consecutive L-day blocks per row, flatten in block order, truncate to n, offset by the year start and concatenate. Use the same date indices for all arms, metrics and seeds. Recompute the full statistic each time. No retraining or resampling individual trades or seeds.

Record all 5,000 attempted draws per interval, finite and missing counts and reasons. Use linear 2.5% and 97.5% quantiles of finite draws. No redraws, zero substitutions or renormalizing over surviving seeds. Flag intervals with missing draws and do not claim robust improvement from an incomplete distribution. Report 42 rows even when some limits are unavailable. Intervals are pointwise, conditional on fitted models, shared dates and the development design. A zero-crossing interval leaves the comparison inconclusive. The same history across seeds is not independent market evidence.

### 7.3 Expert, forecast and decision evidence

Answer the user's question **which experts actually change decisions, when and how often?** Report denominators alongside percentages. Use shared origins before account availability to isolate forecasts, and complete replays to measure economic differences.

1. **Support and specialization.** By fold, state and signal show raw activity, weighted upper/lower mass, effective observations, qualifying dates, non-overlap counts, effective dates, largest date share, fallback reason, G/H/S/P gains and rho. For E report posterior-weighted active coverage, fallback mass, mean absolute change from G, share of single heads moving between neutrality and activity, changes in strength, unique supported responses, and state dependence by dominant state. Identify heads that remain neutral, revive from a global zero or never influence a decision. A nonzero gain or weight alone does not demonstrate contribution.
2. **Predictive evidence.** Show all observed hits, each seed's screened hits, the intersection of the three screens and active-only slices separately. Compare the global and specialized versions of each expert and their mixtures on matched rows. Show class counts, raw binary log loss, Brier, ties, reliability deciles with counts and a 0.5 reference (log 2 and 0.25). Use lower-inclusive bins, including 1 in the last bin. Record exact ties separately and within 1e−12 for diagnosis. Report directional precision, recall and F1 for non-abstaining screened calls with coverage and separate LONG/SHORT confusion counts. Report the shared breakout classifier's p20 precision, recall and F1 on observed outcomes, plus three-class raw joint log loss including neither. Keep clipped scoring and raw trading distinct. Exclude censored outcomes only from the relevant scores.
3. **Individual contribution.** For each arm and each j, replace just that head's post-state probability by exactly 0.5 at the same 1/6 weight. Apply the same alpha afterwards for GC. Keep every other head fixed. Separately, for H/S/P replace one specialized head at a time by its G head. Recompute probability differences, screened log-loss differences and raw calls only, with explicit signs and denominators. Count entries enabled, calls vetoed, flips and unchanged calls, plus changes on origins where the original account was available. Reconcile centered contributions `(p_j−0.5)/6` to the forecast, with the GC multiplier as appropriate. These diagnostics have no new stateful ledgers. Never infer counterfactual portfolio returns from them or add individual counts as if mutually exclusive.
4. **Diversity and confidence.** On jointly active dates and origins report overlap, opposing directions, disagreement, correlation of nonconstant predictions and paired errors, with explicit undefined reasons. Show signed changes and the distribution of absolute distance from 0.5, threshold crossings, changes in confidence without direction flips, and P versus GC. Report per-seed fractions screened, calling, eligible, filled and exposed. A global confidence reduction can suppress trades. A P advantage over GC still does not establish a causal mechanism or equal frequency.
5. **Account paths.** For each registered pair match by fold, seed, entry-decision UTC and side, checking fills at identical timestamps. Separate both-flat changes, blocked calls, cancellations, identical fills, opposite-side calls, vetoes, replacements while the other account was occupied, and left/right-only actual fills. Cross-tabulate call changes versus availability. Reconcile match totals to both ledgers. Summarize holding times, timeout, favorable/adverse barrier and gap recovery outcomes, and gross log-wealth contributions where defined. Do not describe contributions as an additive Sharpe decomposition.
6. **Dependence.** By year and seed give all four metrics, active dates, screened hits, top 1/10/30 busiest dates' shares, paired daily difference correlations and leave-one-year-out descriptive estimates for P − G and P − GC. Report dates with no activity. Flag results driven by a year, a few dates, a single head, reduced exposure or near-identical paths. No additional primary hypothesis, winner selection or tuning.

### 7.4 Interpretation for the next research decision

Start the review with three plain-English answers. Did the pooled bank improve linked Sharpe versus G? Did it improve forecasts or decisions beyond GC? Which heads materially changed calls across several dates? If specialization is sparse, report the coverage limitation. If neutralizing heads scarcely changes calls, state that the economic case for a more elaborate router is weak. If P mainly suppresses activity, show what the simpler control achieves. If supported differences survive across dates, identify a future comparison of a learned gate against the same fixed bank and an unrestricted single network under matched information. Only recommend. Do not launch it.

## 8. Execution order and acceptance

Build one end-to-end scheduler using the verified 5C components. Implement a working vertical path first. Avoid a chain of disconnected utilities. Use `bash phase6a_runner/launch.sh run` to start or resume all stages. Also support `status`, `resume`, `verify`, `inspect` and publication-only `publish`. A detached singleton supervisor must survive terminal closure, enforce the guard and continue from its verified stage ledger. Keep atomic per-unit commits, locks, dependencies, hashes, measured elapsed times, errors, pause history and a readable current status. Keep a log outside terminal scrollback.

### A. Preparation and connected rehearsal

- Complete parent verification, causal clock checks, provenance and resource planning. Establish the data-access boundary separating fitting, locked forecast generation, replay, and post-lock evaluation scoring. Test rejection of unknown files, mismatched masks, stale hashes, duplicate timestamps, reserved dates, smoothed states and misordered state or expert columns. Test suffix invariance and filtering across a calendar boundary and a gap.
- Test dimensions, class mapping, split purges, weight denominators, support boundaries, one-class and inactive heads, fallback, sign constraints, hard/soft equivalence for one-hot q, global equality for identical state gains, and the difference between probability averaging and applying sigmoid to an averaged logit. Test stable exact neutrality and neighboring representable values around 0.20, 0.45, 0.50 and 0.55. Test alpha including 0 and 1, b=0 and b=1, and validate the joint probability simplex.
- Numeric fixtures for the solver alone may bypass support counts, never production logic. Equal weights, x=(1,1) and y=(1,0) give gain 0. With y=(1,1) the bounded gain is 2. At 30 effective dates, G gain 0.2 and S gain 0.8 give P gain 0.5. For C predictions (0.75,0.75,0.75,0.25,0.25,0.25) and labels (1,1,0,1,0,0), alpha is 2/3. Check independent finite differences and a separate numerical minimization against representative weighted cases.
- Test opening and closing both sides, occupied calls, gap timing, final-slot hits, expiry, cancellation, no reversal, midnight accounting, year linkage, leap day, no trades, undefined Sharpe, bootstrap masks and matching totals. Inject interrupted writes and wrong dependencies. Reject corrupt committed artifacts. Preserve failed attempts without treating them as resume evidence.
- Drive a deterministic synthetic rehearsal through the real scheduler, all five arms, all years and seeds, supported and sparse regimes, receipt persistence, recovery, diagnostics, statistics, thesis build, ZIP verification and export to a disposable local Git remote with network disabled. No mocked stage success or GitHub writes from the fixture. Verify correct exits of child processes and actual lock release.

**Pre-freeze inspection is mandatory.** Test the exact public shell command in isolated mode, under the guard, invoked by resolved absolute path from a clean working directory. Exercise a committed synthetic P case and an authenticated parent F6 historical case via a dedicated read-only reference option. Include exact UTC lookup, changed call, veto, blocked, no-match, bad timestamp and an out-of-period rejection before market I/O. Compare returned values to stored records. Save the invocation, interpreter and module origins, real exit code, output digest and independent check before freeze. A direct helper call is insufficient. Verify the detached entry point, recovery and inspection with the same code and paths to be frozen.

### B. Design seal, real pilot and recovery

1. **Before fitting any new real gain**, seal immutable `DESIGN_FROZEN.json` and `CODE_MANIFEST.json` binding the protocol, source and dependencies, parent identities, masks and role permissions, signals and scales, filtered-state order, thresholds, solver, support rules, inference, simulator, policy and seed axes, contrasts, bootstrap, independent checker, inspection, reporting, guard and environment. Record passed prerequisites. Do not edit frozen files. A necessary repair requires separate versioned provenance, impact assessment and revalidation of affected stages, preserving the original evidence. Never claim retroactive compliance or approve deviations on the user's behalf.
2. Run the guarded real-data pilot for fold 1, breakout seed 42, all five policies, first seven UTC days of 2023 using the actual historical W and C computations and the registered annual guard. Validate a frozen 5B F6 reference prefix separately. Use bounded quote data, extend all prefixes together by whole days until a safe common flat end if needed. No manufactured liquidation. Check independent gain calculations, fallback, q and forecast alignment, progress, availability, fills, state transitions, exit paths, marks, return totals, drawdown and changed-call reporting. Report actual coverage of cases. Test absent cases with fixtures, never tune to obtain activity.
3. Exercise interruption and recovery of a real fit-stage transaction, forecast write and replay account at controlled boundaries using owned pilot processes only. Check committed-unit reuse, clean resumption, no duplicate fills, identical outputs and rejection of altered receipts on isolated copies. Keep pilot evidence separate from production accounts. Bind identical verified fold-1 fit artifacts for reuse by hash when the production recipe is identical. Never select gains based on pilot performance.
4. Seal pilot and `CONFIG_FROZEN.json` binding the accepted design, measured resource budget, pilot and execution plan. Automatically continue without further instructions. A GitHub outage must not delay scientific progress.

### C. Production, evaluation and supervision

- Train the remaining registered parameters once per fold. Verify all keyed W and C dependencies, q alignment, prediction ranges and immutable parameter hashes before and after each forecast. Commit forecasts before replay. Run and verify all annual keys. If interrupted, verify committed work and restart only unfinished units. A corrupt committed item requires diagnosis and preserved evidence. Do not silently overwrite it.
- Seal the annual account lock, unlock the matched evaluation scoring, and run all checks, comparisons and reports. Write a separate science receipt. Keep reporting, archive and publication retryable without repeating science.
- Remain engaged while the process runs. Provide actual supervisor and worker PIDs, status path, measured throughput, remaining work, realistic ETA range and guard pauses once observed. Report counts by stage with the latest completed key. Use separate estimates for replay and downstream work. Continue monitoring through completion. A passed unit suite, rehearsal, pilot, PID, intermediate table or zero exit code alone is insufficient.
- For a genuine blocker, distinguish running, safely paused, failed and complete stages. State the failed condition, evidence, work preserved, what remains, precise recovery command and any decision strictly required. Continue safe independent work. Never issue an unverified completion marker.

## 9. Review package and user-facing tools

Write `review/REPORT.md`, aggregate JSON, local numerical tables, plots with reproducible sources, an includable `review/thesis/phase6a.tex`, standalone LaTeX wrapper and `review/thesis/phase6a.pdf`. Explain the equations, cohorts, all five arms, support decisions, dependence, negative findings, limitations and the scope of any observed benefit. Include full annual and linked trading tables, all seven paired comparisons for both metrics, three block lengths, uncertainty, support and ablations. Include at minimum a state-by-expert gain/fallback heatmap, confidence and calibration plot, linked gross wealth trajectories, paired effect intervals with a zero line, and a call-to-fill comparison. Label units, seeds and denominators clearly. Compile with shell escape disabled. Inspect rendered figures and tables for clipping and overfull content.

Provide these commands from the run directory and verify the actual post-production invocation against independent saved evidence.

```bash
bash phase6a_runner/launch.sh status
tail -n 40 logs/progress.log
tail -n 10 logs/health.jsonl
cat review/REPORT.md
bash phase6a_runner/launch.sh inspect --year 2025 --seed 42 --policy P --compare G --event changed-call --last 10
bash phase6a_runner/launch.sh inspect --year 2025 --seed 42 --policy P --compare GC --event entry --last 10
bash phase6a_runner/launch.sh verify
```

Support exact `--timestamp` in UTC and filters for entry, abstention, veto, flip, blocked, timeout and fallback. Show both arms' b, raw signals, scales, filtered q, gains, support status, expert probabilities and centered contributions, GC multiplier if relevant, joint probabilities, raw call, availability, action, fill, exit and wealth. Distinguish a shadow call from an actual execution. Return a truthful empty result where appropriate. Keep individual traces private. Give the user a tested timestamp command from a real in-scope case. Document `resume` and `publish` separately.

Build `review/accepted/phase6a_regime_specialization_review_small.zip` targeting under 10 MiB. Include the protocol, compact source and tests, environment and configuration, redacted provenance, support and parameter summaries, aggregate diagnostics, thesis and figure sources, numerical evidence and a standalone independent verifier. Include the labeled daily panel, annual extrema and terminal checks, per-date screened loss sums and counts, other score numerators/denominators, binned reliability totals, matching and ablation counts. Keep raw quotes, features, full posterior/forecast streams, checkpoints, private paths, credentials and individual trades outside. Numerical daily evidence is for the private compact review only.

Verify unique safe member paths, CRC, a complete inventory and SHA-256 manifest, clean extraction and an independent recomputation in a network-disabled environment without access to the project. Rebuild the LaTeX and recompute every annual and linked metric, point estimate, bootstrap interval, support classification, pooling identity and count reconciliation supported by the compact evidence without calling the original report functions. Test that mutations of a year or policy axis, a fallback, a confidence coefficient, a score denominator and a trade total are rejected, including a test beyond the integrity check using deliberately inconsistent synthetic evidence. Retain sufficient compact inputs for these tests. Document exactly which raw-data, model and execution checks require local sources. Record the final ZIP size, SHA-256 and member count externally to avoid circular dependencies.

## 10. Publication and final response

Publish sanitized implementation, verified pilot and final-results milestones to `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS on `main`, scoped to `thesis/gate_hierarchical_moe/phase6a/<run-id>/`. Follow the repository's current `AGENTS.md` and `thesis/publication/README.md`. Use an isolated clean checkout, reviewed allowlist, `thesis/publication/publish.py` dry run, export manifest and normal fast-forward workflow. Publish reviewed source, tests, protocol, documentation, sanitized configuration, aggregate JSON results, report, thesis LaTeX and figure sources. Keep datasets, daily paths, transaction records, local observations, private paths, model binaries, credentials, PDFs, ZIPs and ignored files local. No unrelated changes, force pushes or changes of repository visibility.

For each milestone, verify scoped changes, commit identity, ancestry on freshly fetched main, and every exported blob's bytes and digest against its sanitized snapshot. Use each blob's own byte length if checking Git object identities. A newer unrelated main commit is acceptable if the milestone remains reachable and its scoped contents verify. Save receipts with counts and links. On failure retain the staged sanitized snapshot, queue publication separately and retry safely. Never repeat science to repair publishing.

Issue `PHASE6A_COMPLETE` only when a final receipt binds all verified prerequisites, design, code, pilot, recovery, production, evaluation, inspection, thesis, accepted archive and publication evidence. State explicitly if any stream remains incomplete. The acceptance decision concerns execution integrity and is independent of performance.

In the final response give the following.

1. P versus G and P versus GC, with uncertainty, trading and predictive interpretation. Explain whether several experts affected decisions, whether specialization mainly changed confidence, and what remains uncertain.
2. All five policies' four gross trading metrics, yearly stability, sample support, fallback prevalence, active experts, matched fills and the most important limitations.
3. Verified counts versus the registered inventory, tests, pilot, interruptions, elapsed and paused time, process exit status, last live-service metadata check and its limited scope.
4. Absolute report, TeX, PDF and accepted ZIP paths with bytes, SHA-256 and verification scope. Include all verified GitHub links and export counts.
5. Exact commands for monitoring, review, historical inspection and safe recovery. Recommend the next research decision in one paragraph. Do not start Phase 6B or alter any live experiment.

