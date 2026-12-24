# Gate BTC/USDT · Phase 3D · The value of entering a trade

**Local Codex execution protocol · 24 December 2026 · Historical development study**

Read this file completely. On the user's explicit Phase 3D launch request, implement, verify, run, analyse, document, archive and publish this study in one continuous job. This is a specification. It contains no runnable experiment or pretrained decision layer. Reuse the completed local infrastructure. No separate implementation ZIP or further launch instruction is expected. Never run an earlier protocol's launch commands.

## 1. What we are testing

The thesis asks whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over simpler combinations. Phase 3D isolates one downstream choice. When an existing model signals a trade, does a low-dimensional estimate of gross entry payoff improve portfolio performance beyond simply trading less?

Phase 3C found 1,145 disagreements between N and A when both could enter. Of these, 1,139 were trade versus skip. The fixed 20% screen on N admitted 14,402 replacement entries that the original account could not take. Its historical Sharpe advantage disappeared on excluding 2025. These findings motivate the design. Both evaluation years have been inspected already. Describe Phase 3D as a retrospective walk-forward development experiment with chronologically held-out decisions, never as untouched confirmation.

- **Primary decision comparison** is N with the positive-value rule minus N with the breakout-only rule matched to its historical entry frequency. Use the paired difference in linked annualized Sharpe.
- **Thesis comparison** is N minus A with the same positive-value rule and the same frozen expert bank. Also show how this difference changes relative to the original rule. Compare with equal weighting F.
- Test the original rule and fixed 20% cutoff as transparent benchmarks. The 20% rule is a reference selected for Phase 3C. It has no privileged status as an optimum.
- A payoff estimate addresses taking one isolated trade versus staying in cash over its holding period. It does not estimate the value of the next opportunity or optimize Sharpe. Only independent full stateful replays can establish the observed portfolio effect.

Run the frozen Phase 3A F, A and N arms with seeds 42, 43 and 44. Keep the four experts, breakout model, gate weights, saved scores, feature construction and calibration unchanged. The only new fitting authorized is six small linear payoff regressions with training-only scaling and six deterministic historical frequency matches. No retraining or recalibration of an existing component. No new neural model, hyperparameter search, HMM, top-k routing, L1 feature expansion, cost model, new exits, change to barriers, leverage change, model selection or other asset. Phase 3B provides authenticated infrastructure only. Leave its jointly trained banks out of this controlled study.

## 2. Operational boundaries come first

1. Read applicable project instructions. Set `umask 077`. Work in a fresh `~/TradingUni/experiments/gate_hierarchical_moe_phase3d_<UTC>/`, or resume a single authenticated matching run. Copy this protocol unchanged, record its SHA-256 and create the run identifier. Check existing locks and matching run identities before creating or launching anything. Preserve unrelated work and never duplicate a running job. Confine all writes, caches, temporary files, tests, checkpoints and logs to the new workspace except for the isolated Git checkout.
2. Keep `~/TradingUni/experiments/gate_moe_forward` and its 18 paper portfolios untouched. No live commands, APIs, exchange accounts, credentials, orders, DB/WAL access, reads of panel contents, quote tape or account logs, service changes, locks or signals. Do not disturb MacroHFT, other jobs, previous experiments or advisor material. Do not attempt to repair or restart any external process. No system-wide changes.
3. Hard UTC market boundary `2026-01-01T00:00:00Z` exclusive, `1767225600000` ms. No 2026 market observation, live or reserved outcome may be opened, hashed, scored, decompressed, downloaded or sampled. Protocols, receipts and run names dated 2026 are allowed. Use authenticated, physically bounded readers before any buffering, including exact-price fallbacks and checks of mixed-period files. Loading then filtering is prohibited. Use verified pre-2026 alternatives or block an unsafe dependency. No reading the next year to settle a prior-year position.
4. Port the verified Phase 3C resource guard with paths and owned-process checks adapted to 3D. Check OS service/process identity, start time, resource pressure and only filesystem `stat` of the atomic panel heartbeat before load, throughout and after. Keep the existing guard thresholds or stricter. Poll about every 2 seconds, require a fresh heartbeat within 3 seconds, at least 2 GiB available memory, no swap activity, safe I/O and memory pressure, and at least 6 GiB free **in addition to** projected working space. Record missing sensors and any pressure alerts. An unconfirmed live worker or stale heartbeat must suspend heavy historical work. Resume automatically after at least three consecutive healthy samples. Verify child ownership and birth identity before any control of the new workload. Never signal a PID from a stale file.
5. One serial CPU worker, one numerical thread, no GPU, bytecode disabled, no Python `-O`. Use `nice -n 15` and idle I/O priority where supported for the new workload only. Guard hashing, label generation, verification, reporting, compilation, archive and publication as well as replay. No unbounded arrays of all origins by all 6,000 ticks. Use chunking and bounded caches. Estimate disk and runtime with measured pilot figures. If capacity is inadequate, pause and preserve work. Do not delete earlier outputs. Report operational evidence as metadata only.

## 3. Authenticate and reuse local sources

Locate these under `~/TradingUni/experiments` by identity. Pin the source paths and digests before use. Validate ZIP safety, CRC, exact manifest membership, sizes and SHA-256. The primary source of forecasts is the local full run. The compact ZIP supplies reference economics and code, and lacks the per-origin information to train this rule by itself.

| Dependency | Pinned identity |
|---|---|
| Phase 3C | `gate_hierarchical_moe_phase3c_20261223T181655Z` |
| 3C compact review | `phase3c_diagnostics_review_small.zip`, 2,998,230 bytes, 237 payloads plus manifest, SHA-256 `9f5aa9d195c698f1a672f71b8df71893946d40b602450b6ddb2bf402eb051eae` |
| 3C protocol | `f127eea50d6f25547ba405f8b2ee362bf44ee7d1be7ef91b877677a6489e6f0a` |
| 3C design SHA-256 | `b2714c707a548b5a6a6294fb09db682a156453f278fc513ea1c0773b7ce3a1a8` |
| 3C config SHA-256 | `9a39fa9c7fcdde2e6ee59d1bae92f99765335003120590ae3374cf2f23aef831` |
| 3C final public commit | `33ea0eda35081691676e4bf04221c2e7ccfa6859` |
| Phase 3A | `gate_hierarchical_moe_phase3a_20261221T222741Z/phase3a_four_expert_review_small.zip`, SHA-256 `054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c` |
| Phase 3B | `gate_hierarchical_moe_phase3b_20261222T220651Z/phase3b_joint_moe_review_small.zip`, SHA-256 `218e9e58518059617515bc91aa51a60b258087d2df83944f3bcc4866399c703b` |
| Phase 2 | `gate_hierarchical_moe_phase2_20261221T095433Z/CONFIG_FROZEN.json`, SHA-256 `dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5` |

Verify the 3C completion pointer against the original bytes of `SCIENCE_COMPLETE.json`, `ARCHIVE_VERIFIED.json` and `GITHUB_VERIFIED.json`. Check the scientific outputs used here against their committed hashes. Keep ZIP digest and receipt digest distinct. The supplied 3C pointer identifies the science receipt by `688f7c3d07bdf76b8e91020f4d8eab18e6ae45de7730492a60e58d0e342e825d`, the archive receipt by `2d4ee290afa4db1d5bc7da3223215e5069fe4e4c094ad1a45c663c94928b5873` and the publication receipt by `e8fe10374f1f3dbf068ff33a1f0c0bcff4f4a47f2582ea3ddf98f7fff3ecc4eb`. Resolve any moved file via authenticated identity. Investigate contradictions before use. GitHub connectivity is never a scientific dependency.

Read the authenticated 3C protocol, amendments, source manifests and implementation. Reuse in particular `inputs3c.py`, `archives3c.py`, `replays3c.py`, `episodes3c.py`, `stats3c.py`, `guard3c.py` and the underlying account readers, simulator, grid and independent verifier. Adapt into the 3D workspace with derivation hashes. The 3C write root and task registries are hard-coded. Replace those in the derived code. Preserve the explicit authenticated 3A reader import where 3B has a file of the same name. Audit resolved module paths and side effects. No old launchers, trainers or mutating verifiers.

Validate every required grid month against the prior authenticated monthly digest using bounded reads. Reuse the 3C provenance and access rules for any earlier inputs, including the two physically limited Phase 1 CSV prefixes if actually needed. Recheck source identity on recovery. Use the original reference precision and boundary handling. Never infer prices or decisions from rounded tables.

### Forecast contract

For each historical year and seed verify Phase 3A `data/fold{fold}_seed{seed}_E.npz`, its `_COMMIT.json` and the frozen configuration against Phase 3C's cell identities. Use safe numeric loading. Check timestamps, eligible clocks, finite values, one-to-one pairing and chronology. No silent inner joins or applying later checkpoints to earlier dates. Reproduce the Phase 3C checkpoint-to-forecast parity checks for the relevant 3A experts and gates in all nine cells. Use frozen inference only.

| Source year | Fold | Eligible minute origins per seed before guard | Approximate native cutoff |
|---|---:|---:|---:|
| 2023 | 1 | 516,535 | 0.1504323632 |
| 2024 | 2 | 506,530 | 0.1025155634 |
| 2025 | 3 | 522,725 | 0.0764887109 |

Use exact `training_hit_prevalence` from each original Phase 1 `runs/phase1/fold{fold}_seed{seed}/transforms.json`, its Phase 2 dependency hash and 3C cross-check. Source arrays are `timestamp[n]`, calibrated breakout `B[n]`, expert conditional probabilities `P[n,4]`, `weight_A[n,4]`, `weight_N[n,4]` and raw conditional direction `p_F,p_A,p_N` each of shape `[n]`. F is the four-way mean. A and N are affine and neural mixtures of the same P. Verify convex bounds, simplex rows, weighted sums and the joint probabilities `(b p, b(1−p), 1−b)` on every row. Use absolute tolerance 1e-12 for float64 mixture checks, exact discrete parity and full original saved decision precision. No new probability calibration or seed averaging.

## 4. Freeze the chronology before fitting

Use half-open UTC intervals. Every source year's forecasts must be its own already generated, chronologically out-of-sample E forecasts. A 2023 evaluation of a payoff model fitted on 2023 would contaminate the study. Reserve that year for initial development. Use a separate prior quarter to match entry frequency.

| Evaluation year | Payoff fit on F only | Frequency calibration on N only | Evaluation on F, A, N |
|---|---|---|---|
| 2024 | 1 Jan 2023 to 1 Oct 2023 | 1 Oct 2023 to 1 Jan 2024 | 1 Jan 2024 to 1 Jan 2025 |
| 2025 | 1 Jan 2023 to 1 Oct 2024 | 1 Oct 2024 to 1 Jan 2025 | 1 Jan 2025 to 1 Jan 2026 |

The 2025 fit may include all of 2023 and the first nine months of 2024. The 2024 test remains locked after its forecasts are produced. No refit on the matching quarter for its upcoming evaluation. Predictions from the preceding year will come from an earlier model vintage. Document this transfer and changes in input support. Use seed-matched histories only.

For every training row require the original calendar guard, `t + 600200 < min(source_year_end, fit_end)`, and an actual resolution timestamp strictly before that boundary. Exclude unsettled training outcomes with reason counts. Apply the same strict guard to the matching period ending at year-end. Do not use any test period for scaling, coefficient choice, cutoffs, early stopping or post-hoc matching. Code must keep features, hypothetical outcomes, account state and model-fitting access separate. Split input readers by permitted interval. Integrity checks on frozen bounded inputs must never expose future labels or statistics to fitting code.

For production seal each year's six decision artifacts (three fits and three matched cutoffs) before generating any of its production orders. The isolated 2024 pilot may run after sealing just its own seed-42 fit and matching cutoff. Run chronologically. Seal 2024 evaluation before using its historical outcomes for the 2025 decision layer. Suppress comparative performance summaries until both years are locked. Predeclare all settings even though earlier phase results are already known.

## 5. Construct the decision layer

### 5.1 Candidate trades and counterfactual labels

At decision time `t` let `b=B_t` and let `p` be the arm's conditional probability of an upper barrier hit given either hit. Set `s=+1` when `p>=0.55`, `s=−1` when `p<=0.45` and `s=0` otherwise. All comparisons are inclusive except where explicitly strict. A candidate is a calendar-permitted, direction-qualified eligible minute with `s != 0`. No forecast of a missing future fill or exit is permitted in eligibility.

For the payoff fit use **every F candidate before the breakout screen**, regardless of whether a historic portfolio was occupied. Include low-b candidates because native cutoffs declined across years. Use one row per timestamp per seed, without copying F rows for A and N. Treat each row as an isolated, hypothetical unit-equity submission. Its only purpose is supervised learning or evaluation of entry value. Overlapping isolated outcomes are dependent and cannot be summed as an investable ledger.

- Simulate each order under section 6 with the exact next-slot midpoint, locked barriers, actual exit, overshoots, timeouts and recoveries. For a filled trade the target in gross basis points is `y = 10000 × s × (exit_mid / entry_mid − 1)`. Match the original engine's signed unit-equity arithmetic.
- For an unavailable entry at `t+100` the order cancels. Its submission payoff is zero and its resolution time is that slot. Distinguish cancellation from an unresolved filled trade. Never impute zero for an unmarked holding or drop adverse fills. Track any unresolvable origins by reason, period, score bin and side.
- The price path after a fill determines the target. An old directional class label, a quote at the signal minute, a fixed ±50 bp award or an assumed zero return for a timeout is invalid. No fitting on just actual fills, known hits or successful trades.
- Cache exogenous price-path facts by origin and authenticated price convention across arms and seeds where equivalent. With symmetric barriers the same absolute price path can serve either direction after independent parity testing. Keep settlement timestamps and immutable bounded inputs. If a candidate was unsettled at the October cut, preserve the original exclusion from that fit. Rebuild only as needed for a later vintage with its later permitted boundary. Prevent evaluation-time access to outcomes from this cache until decisions are committed. A training job must never access the outcome cache beyond its own cutoff.
- Use efficient bounded scans or equivalent exact event indexing. Validate against a separate slow tick-by-tick implementation and every corresponding actual order reached by the old controls. Overlap changes precision of estimates. Never treat rows as independent trials for inference.

### 5.2 One small shared value function per seed and vintage

For the proposed side set `q=p` for a long and `q=1−p` for a short. Write `m=2q−1`. The forecast masses of favorable hit, adverse hit and neither are `bq`, `b(1−q)` and `1−b`. The difference in the two hit masses is `bm`. Use these three regressors in this exact order.

```text
x = [b, m, b*m]                     # n by 3
z = (x - mean_train) / scale_train
v = alpha + z @ beta                # predicted submission payoff in gross bp
minimize mean((y - v)^2) + 0.01 * sum(beta^2)
```

Use float64 and unweighted rows, population standard deviations (ddof 0) computed on the fit interval only. Give a training column with SD below 1e-12 an identically zero standardized value in every interval and record it. Leave the intercept unpenalized. Solve deterministically using stable linear algebra. Independently check the solution using the normal equations or augmented least squares, residuals, finite values and conditioning. Store n, means, scales, active flags, coefficients, units, fit dates, maximum settlement time, seed, input hashes and compact sufficient statistics. Reject an empty or corrupt fit. No clipping, winsorizing, validation tuning, new context features, sign constraints, side dummies or interactions beyond the specified product.

This is a simple directly fitted payoff regression. It lets timeouts contribute through observed returns without pretending that b alone gives expected profit. It assumes long/short symmetry conditional on q and b. Report performance separately by side to expose failures of that assumption. It estimates neither transaction costs nor continuation value.

Fit from F once per seed per evaluation year so the new regression cannot adapt separately to a particular gate. Apply those identical coefficients and transforms to F, A and N using each arm's own p. Verify equality of scores for identical inputs. Report transfer, out-of-range values and extrapolation by feature. Scores can be negative. Do not select among fits by profitability.

### 5.3 Four screens

Each screen receives the same raw policy input. A zero call never opens a trade. None of the four rules may reverse a call or affect management of an open position. Keep the final approval mask separate from raw b and p. Adapt the simulator and independent verifier to accept this mask. Never replace b, p or the forecast files with synthetic scores to force an action.

| Policy ID | Additional condition for a direction-qualified candidate |
|---|---|
| `native` | `b >= tau` with that source year's original native cutoff |
| `p20` | `b >= 0.20` exactly, reproducing Phase 3C |
| `value` | `b >= tau AND v > 0`, with a strict veto at zero |
| `matched` | `b >= tau AND b >= c`, or always abstain if c is OFF |

The value rule can veto a candidate permitted by native. It can still lead to an entry the native account missed because that account was already occupied. Always distinguish assumed-flat approval, availability, submission, fill and closing event.

### 5.4 Frequency control with no profit search

For each evaluation year and seed, take the fitted value function and the preceding fourth quarter's N forecasts from that quarter's own fold. Start a separate calibration path flat at quarter start. Use that historical fold's native cutoff, original guard, uninterrupted state and identical exit rules. Replay N with `value` over this quarter. Its target K is the **number of actual filled entries** over the whole quarter, including idle days in the rate denominator. Do not use any following-year data or any performance metric in this match.

For the same quarter, compute filled entries for `matched` over `c = j / 200` for integer j from 0 through 200 plus OFF. OFF always rejects. Each calibration candidate uses its own state. If K is zero, choose OFF. Otherwise minimize the absolute count error over numeric c, breaking ties by the smallest numeric c. Do not assume monotone fill counts. A grid point with no incremental restriction is valid. If there are no eligible inputs because of an integrity failure, stop that cell. A legitimately quiet quarter is a result.

Use a fast chronological event scan of the independently validated hypothetical fill and release intervals for this count-only operation. No 201 full fine-grid wealth replays per match are required. Honor cancellations, recovery periods, exact availability and same-tick restrictions. Verify count and entry keys of value, selected cutoff and representative grid points against the actual stateful engine. An unresolved boundary caused by source gaps must be investigated without peeking into the following year. No forced closes.

Freeze c for all three arms of that seed in the upcoming year. Use the upcoming year's native floor for its actual evaluation. No retargeting on evaluation volume, exposure or realized outcomes. Store every calibration count, target, tie, difference and chosen c. Report realized order, fill and exposure differences on the subsequent year for all arms. This control targets earlier N fill frequency. It does not guarantee matched evaluation turnover, especially given changing native floors. Do not claim a pure selectivity effect if realized activity differs materially. Do not change the protocol if scores pass every candidate, none pass or two policies coincide.

## 6. Preserve the historical trading engine

Use Phase 3C's verified historical execution order, independent account per key, with the original gross no-cost convention. This is separate from the forward receive-time engine.

1. Begin each evaluation year flat at wealth 1. At every eligible one-minute UTC origin require `t + 600200 < year_end` in ms. Apply the specified call, approval and portfolio availability in causal order. Only flat and clear may submit. No pending order conflicts, same-tick re-entry, direct reversal, pyramiding or resizing. While held, ignore new calls for trading and retain them for diagnostics.
2. Enter at exactly the next 100 ms midpoint or cancel. Signed quantity is `s × equity_at_entry / entry_mid`. Monitor inclusive ±0.5% fill-relative barriers on the next 6,000 100 ms slots. A first hit on the final tick takes precedence over timeout. Exit at the actual midpoint one slot after the trigger. Keep original exact-price fallback, overshoot, gap-hold and first valid recovery conventions, including a missing exit slot. Distinguish first-hit label from actual exit cause and signed P&L.
3. Preserve unmarked exposure and the original fine-grid running peak. Recover missing midnight equity from cash only if demonstrably flat under the source convention. Include idle days. No invented price, zero-filled held mark, lookahead, retrospective liquidation or selective deletion. An unverified required mark, unresolved final holding, insolvency or disagreement with frozen mechanics blocks the affected scientific claim.
4. Use synthetic symmetric shorts and gross midpoint returns. No fees, funding, spread deductions or extra slippage. Count position changes and report exposure. These results cannot establish executable net profit.
5. For all six evaluation cells independently authenticate or reconstruct the 36 existing `native` and `p20` paths for F, A and N from the original 3A accounts and 3C account directories, source commits and receipts. Check timestamped scores, guards, order, fill, exit, state, ledger, fine-grid extrema, daily rows, drawdown and terminal values. A missing detailed trace may be rebuilt from unchanged verified inputs into 3D only. Compare full precision to 3C annual tables and `cells/<cell>/economics.npz`. A contradictory source is a blocker until resolved. Never trim a previously linked return to derive a new link.
6. Replay all 36 `value` and `matched` accounts from start to finish, including paths that happen to be identical. Reconcile all 72 keys independently. Use exact integer clocks, event and action parity. Use absolute tolerance 2e-10 for wealth, drawdown and economic reconstruction. Preserve full precision in receipts. Diagnose rounding near all boundaries and require exact resulting actions.

## 7. Machine-readable study and contrast registry

Copy this registry to the design and expand it to exact unique keys. All controls, fitted rules, contrasts and diagnostics are mandatory, including null results.

```json
{
  "study": "gate_phase3d_entry_value_v1",
  "seeds": [42, 43, 44],
  "forecast_years": [2023, 2024, 2025],
  "evaluation_years": [2024, 2025],
  "arms": ["F", "A", "N"],
  "screens": ["native", "p20", "value", "matched"],
  "fit_reference": "F",
  "count_reference": "N",
  "ridge_mean_loss_penalty": 0.01,
  "value_cutoff_bp_strict": 0.0,
  "match_grid_denominator": 200,
  "primary": "N@value-N@matched",
  "thesis": "N@value-A@value",
  "block_days": [7, 3, 14],
  "rng_seed": 20261219,
  "draws_per_width": 5000,
  "expected": {
    "frozen_model_updates": 0,
    "payoff_fits": 6,
    "count_matches": 6,
    "baseline_keys": 36,
    "new_keys": 36,
    "annual": 72,
    "linked": 36,
    "daily_rows": 26316,
    "contrasts": 21,
    "intervals": 63
  }
}
```

There are 12 policies per seed, 366 days in 2024 and 365 in 2025. Link years within the same seed even though the decision layer updates once at the year boundary. Never count source-year training, frequency calculations, pilots, repetitions, restarts or matched copies as additional annual keys.

For an independent check, the original 3C `exclude_2023` summary gives these mean linked 2024–25 Sharpe values. Recalculate from the 731 daily observations per path, compare against full precision and use the following numbers only as display anchors.

| Arm | native | p20 |
|---|---:|---:|
| F | 0.357023021 | 0.548884775 |
| A | 0.331778282 | 0.522114127 |
| N | 0.393891737 | 0.650687618 |

### Metrics and uncertainty

Report each account, linked path and equal-weight mean and sample SD of the three seed metrics. Link by compounding with peaks carried across years. Use the same calendar days for every policy. Only Sharpe is annualized.

- Gross compounded return equals `product(1 + daily_return) − 1`.
- Gross annualized Sharpe equals `sqrt(365) × mean(daily_return) / sd(daily_return, ddof=1)` at zero risk-free rate.
- Maximum drawdown is the largest positive loss fraction from the running peak on the valid fine-grid equity path, including starting equity and cross-year peaks. Report daily-close drawdown separately. Retain annual minimum, maximum, terminal wealth and within-year fine-grid drawdown.
- Turnover is the sum of absolute changes in position states −1, 0, +1. One completed round trip contributes two.

Define `S(a,r)` as a linked Sharpe within one seed for arm a and rule r. Compute differences within seed and average over all three seeds. No averaging annual Sharpes to estimate a linked Sharpe.

| Contrast family | Count |
|---|---:|
| For each of F, A, N, value minus each of matched, native and p20 | 9 |
| For each of four screens, N minus A and N minus F | 8 |
| For each comparator X in A, F and each rule r in native, matched, compute `[S(N,value)−S(X,value)] − [S(N,r)−S(X,r)]` | 4 |
| Total distinct contrasts | 21 |

Generate exact coefficient vectors and verify signs and identities independently. The primary is the N value-minus-matched contrast. Give the N minus A contrast and its native interaction prominent separate treatment. The other comparisons are secondary. For every contrast present full linked estimates, annual and paired seed sensitivity, both components and the four metric differences. Do not select a winning arm by the table.

Port the 3C paired moving-block bootstrap to two years. For each width 7 (principal), 3 and 14, reset `numpy.random.default_rng(20261219)`. Generate 5,000 draws in 50 batches of 100. In each batch and year in chronological order draw nonwrapping starts with `rng.integers(0,n-L+1,size=(100,ceil(n/L)))`, expand into L-day sequences and truncate to n dates. Concatenate years. Use identical dates across every policy and seed within a draw. Recompute linked Sharpe by seed, contrast then average. Report linear empirical quantiles 0.025 and 0.975 and defined and undefined draw counts. Reproduce independently from the compact daily data.

A zero-variance path has undefined Sharpe, including all-cash. An undefined term with nonzero coefficient makes the entire paired draw or point undefined. Never replace with zero, drop a seed or redraw. Include all interval records with explicit nullable values. Label finite-only intervals conditional, show fractions, withhold directional claims when a point is undefined or inference unreliable. These are pointwise exploratory intervals conditional on the trained policy paths, with no refitting inside draws or multiplicity correction. Shared dates, overlapping origins, earlier inspection of the study years and training of the 2025 decision layer on earlier 2024 observations limit inference. Show the sign of the result in each year. Separate any annual concentration from the aggregate.

## 8. Required mechanism checks

1. **Forecast and payoff support.** Report by year, seed and side the fit, matching and evaluation counts, known, censored, canceled and unresolved targets, feature ranges and correlations, coefficient stability and prediction distribution. Separate time below each historical native cutoff. For evaluation only, after decision masks are sealed, build the hypothetical payoff diagnostic for each arm on all eligible native direction-qualified candidates, including those blocked by state. Use the same independent target construction. No fitting or tuning from these outcomes.
2. **Value quality.** On evaluable historical candidates show predicted versus realized mean bp, residual bias, MAE, RMSE, counts and payoff by fixed predicted-bp bins with edges `−∞,−5,−2,−1,0,1,2,5,+∞`, lower-inclusive except negative infinity. Display exact zero separately as a subcount and apply the strict acceptance rule. Show accepted and vetoed groups, missing support, timeout share, gap effects, first-hit rate on known outcomes and favorable fraction among known hits. Give descriptive mean squared error against the frozen training-mean constant. No iid confidence claims. The counterfactual table is not an account ledger.
3. **Selection and state.** Tabulate eligible, calendar permitted, directional candidate, breakout pass among candidates, approved, blocked, submitted, canceled, filled and closed counts. Report the full chain, actual fills per calendar day, exposure long/short/flat, gap exposure, average and median duration, calibration targets versus achieved counts, threshold drift and evaluation frequency differences. Compare N and A on common screened origins and both available origins. Separate trade versus skip, opposite directions and an earlier position blocking a trade.
4. **Realized outcomes.** For actual accounts separate hit, timeout and recovery as exit causes from favorable, adverse, neither and censored as first-hit labels. Use original bounded label conventions and record the anchor. Report gross simple and log payoff, counts, mean payoff, positive-return fraction and cumulative log contribution for each group. Include losses, overshoot, timeout profits, gap and idle periods. Verify that trade log growth sums to terminal log wealth and agrees with daily compounding.
5. **Attribution.** Match exact entry slot and side for N value versus each of N matched, native and p20, and N value versus A value. Show common, opposite, omitted and replacement entries. Separate direct screen changes from downstream availability differences. From synchronized flat and clear states, trace divergence episodes until both are flat and clear again, retaining cancellations. Reconcile all signed log-wealth differences. These are not additive Sharpe components. No credit for trades the account could not place.
6. **Decision.** State whether the estimated payoff ranks useful opportunities, whether any improvement persists after a simple frequency control, and whether it changes evidence for nonlinear aggregation. An improvement shared by F and A is not evidence that the neural gate added value. If matched or fixed controls perform just as well, say so. If the learned rule collapses or years disagree, document it. A positive point estimate alone does not establish a more profitable rule. Recommend a next study without launching it.

## 9. Execute to verified completion

Complete the connected pipeline now. Prefer small audited extensions of working code. Use one persistent detached supervisor with a lock, an owned process group, absolute verified interpreter, heartbeat, stage, true PID and start ticks. No simultaneous duplicate worker. Guard long preparations as well as production. Logs and receipts must make actual operations observable. Never leave a job waiting for a manual transition after a successful prerequisite.

1. **Preflight and design.** Write `STATUS.md` and a machine-readable run ledger. Authenticate dependencies, prepare an end-to-end command from source verification through final publication and test the complete reporting and recovery path on isolated synthetic fixtures. Freeze the protocol, scientific code, tests, environment, split/guard definitions, exact year and seed identities, feature order, penalty, matching tie rules, outcomes, bootstrap and report templates into `DESIGN_FROZEN.json` before real payoff fitting. Log known results and scope. No comparative tuning.
2. **Tests.** Cover stamp/seed alignment, rejection of altered sources, synthetic sentinel data outside permitted bounds, future-input perturbation invariance of all earlier decisions and fits, strict settlement boundaries, overlapping independent candidates, canceled orders, identical mappings across arms, constant columns, independent ridge solution, score exactly zero, probability ties, zero-hit mass, OFF and all-pass, nonmonotone entry counts, selection ties, changed availability, no reversals, exact boundaries, final-tick hits, overshoot, timeout profit and loss, missing quotes, delayed exits, gap recovery, idle and missing midnights, year-end guards, cross-year peaks, undefined Sharpe and paired draws. Cover stale receipts, wrong keys, interruption and atomic recovery. Separate fixtures completely from production.
3. **Integrated pilot.** After design freeze, run the real 2023 training and Q4 matching pipeline for seed 42. Freeze that pilot fit and match. Run all 12 policies on the first seven complete UTC days of 2024 with the real annual guard. Extend by whole days until flat and clear, or compare exact continuing state at the boundary. Never liquidate for a pilot boundary. Reproduce all six corresponding control prefixes, independently verify all 12 accounts and compare value veto, order and fill decisions on every pilot origin. Validate hypothetical payoff paths on at least 256 deterministic actual candidate origins per source-year/seed cell over the job, including ordinary cases and boundary, cancellation, timeout, adverse and recovery examples wherever available. Use a slow independent price scan, never just a second call to the production routine.
4. **Recovery pilot.** Exercise interruption at a partially built label chunk, a fit or match artifact and an annual replay, using only private disposable pilot work. Resume through the real command. Compare with uninterrupted output and reject a corrupted copy. Exercise no-op publication and blob verification on synthetic text files of different byte lengths in an isolated fixture. No synthetic GitHub pushes. A lack of profitability, equal policies, no trades or an undefined Sharpe is not a failed pilot.
5. **Production.** Bind the verified pilot receipt and source identities to the design in `CONFIG_FROZEN.json`. Automatically proceed through each fit, match, controls, full new paths, diagnostics, evaluation, reports, compact export, verification and publication. Reuse an identical hash-verified pilot fit/match only if all substantive inputs and definitions match. Keep pilot and production account receipts distinct. Pilot paths do not count as annual outcomes. After each year's production freeze, run the six control policies and six new policies per seed, seal the verified annual results and advance to the next authorized stage. No use of 2024/25 evaluation results for changing downstream design choices.
6. **Durability.** Each immutable task binds its key, inputs, code, scope, upstream receipts, decisions and relevant artifacts. Persist checksummed chunks, atomic writes with flush, fsync, rename and receipt last. On resume authenticate all dependencies, retain valid work and quarantine only invalid 3D outputs. Resume the next missing unit automatically. A crash may restart an uncommitted account. Keep scientific errors separate from publication errors. Record any justified implementation repair and derived hashes, revalidate tests and only recompute affected descendants. Preserve the frozen original. Never change a scientific rule to force success.
7. **Monitor.** Record actual pilot duration, measured throughput by stage, remaining tasks, ETA with assumptions and separately accounted guard pauses. Give the user the absolute directory, real PID, status and log commands promptly. Stay engaged through checks and final reporting. If a chat process is interrupted the independent supervisor should continue. At a genuine unresolved blocker preserve progress, identify the exact failed evidence and give the safe retry command. No invented receipts or claims of future completion.

Implement and document these working commands relative to the 3D directory. Validate the paths and arguments against actual outputs. A status or inspection command must be read-only. Support a private inspection by UTC timestamp for entry, veto, blocked, skipped and exit decisions, with nearest valid choices if the requested minute is absent.

```bash
bash phase3d_runner/launch.sh status
tail -F logs/progress.log
tail -F logs/health.jsonl
bash phase3d_runner/launch.sh resume
bash phase3d_runner/launch.sh verify
bash phase3d_runner/launch.sh report
bash phase3d_runner/launch.sh archive
bash phase3d_runner/launch.sh publish
bash phase3d_runner/launch.sh inspect --year 2024 --seed 42 --arm N --screen value --last 10
```

Separate commands are recovery interfaces. Do not ask the user to run them as routine steps. A completed stage must be idempotent. Inspect must display b, p, proposed side, q, m, product, estimated bp, cutoff, predecision state, veto reason, linked control decision and subsequent actual outcome in a separately labeled section. Make all private data local only.

## 10. Scientific deliverables

Keep the full private run locally, including model parameters, scaling statistics, hashes, matched-frequency tables, logs, receipts, private per-origin inspection data, daily returns and exact account histories. Generate the following automatically from verified machine-readable outputs.

- `review/REPORT.md` with a one-page advisor summary, answers to the decision and thesis questions, methods, dates, equations, support, annual and linked economics, contrasts and intervals, matching quality, attribution, limitations, discrepancies and a recommendation. State what is known, what remains inconclusive and which tests would require new observations.
- `review/results_section.tex` as a portable thesis section with native LaTeX tables, equations and references to figures. Include `review/standalone.tex`, a compiled `review/standalone.pdf`, reproducible figure scripts and any required bibliography. Keep it separate from existing thesis files. Compile to resolved references. Render and inspect for overflow, clipping, broken equations and unreadable tables.
- `review/tables/` and `review/figures/` with exact data sources and denominators. Show payoff predictions versus outcomes with support, screening and replacement trades, matched and realized entry rates, gross wealth and drawdown paths, yearly and linked returns, turnover, timeout and gap contributions and a paired-interval plot including adverse or null effects. Include all seeds and explicitly distinguish unique dates from pooled observations. Keep daily and individual records out of public exports.
- `review/REPRODUCE.md` with exact commands, environment and versions, data dictionary, source hashes and an independent offline verifier. Include a short list of example private inspection commands for verified timestamps.

Create `phase3d_entry_value_review_small.zip` in the run root. Target under 10 MiB. Include the protocol, redacted design and registry, compact source and verification code, aggregate tests and pilot evidence, source identities, all aggregate tables, figure sources, LaTeX, PDF and local recomputation inputs. Include all 26,316 lossless daily rows in a compressed matrix with validity, identities and dates, annual extrema, turnover, terminal values, matching counts over the calibration grid, regression sufficient statistics including means, scales, n, sums, cross-products and penalty, score summaries, and aggregate episode and exit reconciliations. No raw quote arrays, trades, timestamped individual forecasts, large model files, private absolute paths, credentials, operational logs or live information. Preserve evidence over size if necessary and disclose any exception.

Use a sorted internal `MANIFEST.json` with exact size and SHA-256 per payload except itself. Verify CRC, safe unique paths, absence of symlinks, clean extraction, membership and hashes. From extracted material alone and without network or workspace dependencies independently reconstruct the six regression solutions from sufficient statistics, recover the six cutoff choices from the count tables, reproduce annual and linked gross economics, all 21 contrasts and 63 interval records and check the report tables and count partitions. Recompile LaTeX. Document limits of compact evidence, including inability to reconstruct ticks, labels, original forecasts or individual fills. Record final size, absolute path, SHA-256, member count and checks in a separate `ARCHIVE_VERIFIED.json`. Do not edit the verified archive in place.

## 11. Scoped GitHub publication

The accompanying launch request authorizes sanitized 3D research publication to `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS on `main`. Follow the actual current `AGENTS.md` and `thesis/publication/README.md` in an isolated clean checkout. Use the existing publisher. Do not initialize Git in TradingUni, repurpose dirty worktrees, edit old runs, alter repository settings or workflows, or publish unrelated files.

1. Publish three coherent milestones under `thesis/gate_hierarchical_moe/phase3d/<run_id>/` as they become available. Mark implementation and verified pilot as incomplete, and final results as scientifically complete only when supported. Maintain a scoped export manifest with source/export SHA-256, transformations and exclusions. Include reviewed sanitized protocol, source, tests, configuration, runbook, aggregate verification counts, results, intervals, report, thesis LaTeX and plot sources. Use permitted text formats for aggregates. No forced staging of ignored files.
2. Keep raw or live observations, per-origin data, individual trades or daily account records, actual fitted checkpoints, private paths, operational telemetry, secrets, binaries, PDFs and ZIPs local. Audit all staged text and changes for these exclusions. Never print tokens. No changes to the live service or external exchange.
3. Build a reviewed JSON array of exact checkout-relative paths. From the clean project root use the documented workflow with absolute checkout and allowlist paths. Adapt the message for each milestone.

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 3D entry-value results and thesis section"
```

4. Fetch and check each commit on main, parent, exact scoped diff, all intended paths and remote file bytes against the intended exports. Verify every Git blob independently, preferably with `git hash-object --stdin` on the exact bytes for each individual file, plus SHA-256 of fetched contents. The earlier 3C publisher used the wrong file length. Never rely on a stale buffer, character count, file count alone or a local commit. Distinguish current head from an ancestor if main advances. Record URLs, commit IDs, scoped counts, exclusions, verification UTC and pending items in local receipts outside the verified archive.
5. Keep publication logically separate. On failure retain the commit, allowlist and recorded reason, retry with bounded backoff and follow the documented safe retry procedure. Resolve conflicts only in owned scoped files on a fresh checkout. No force push, broad staging or resets. If offline, queue milestones and continue scientific work. Never retrain, repeat a verified replay or change the experiment to recover GitHub. If publication remains blocked, provide a publication-only retry.

## 12. Evidence required before reporting success

Verify exact sets of keys and all dependencies, including outcomes with undefined statistics. Write content-addressed receipts with independent readback. The final marker binds the SHA-256 of each prerequisite receipt.

| Receipt | Required evidence |
|---|---|
| `SCIENCE_COMPLETE.json` | Authenticated inputs, frozen design, tests and integrated pilot, recovery, nine forecast cells, six fits, six historical frequency matches, 36 control keys, 36 new paths, 72 verified annual accounts, 36 linked paths, 26,316 daily records, 21 contrasts, 63 interval records, diagnostics and compiled report |
| `ARCHIVE_VERIFIED.json` | Final ZIP digest and independent clean extraction, offline numerical checks and LaTeX rebuild |
| `GITHUB_VERIFIED.json` | All scoped milestones and final exported file bytes verified on remote main |
| `PHASE3D_COMPLETE.json` | All three verified receipts, resolved integrity checks and documented operational guard status |

Return a concise summary with both primary and thesis comparisons, numerical paired intervals, all four metrics, annual sensitivity, coverage and matching accuracy, where trades changed and whether the evidence supports an improvement. Include verification counts, actual runtime and pauses, observed service metadata and its limits, scope compliance, paths to the run, report, LaTeX, PDF, ZIP and receipts, archive hash and size, links to verified commits and exact commands for inspection and recovery.

Only report `PHASE3D_COMPLETE` when all conditions above pass. If only publication remains, report `SCIENCE_COMPLETE_PUBLICATION_PENDING` with archive and retry status. Otherwise report the precise state, what remains and any genuine blocker. Keep the live experiment unchanged, regardless of the result. Do not launch Phase 4 or any forward trial.
