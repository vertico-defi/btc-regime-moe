# Gate BTC/USDT Phase 5B — Six economically distinct directional experts

**Execution protocol v1.0 • Historical development only • 26 December 2026**

Execute this file on the user's Kali machine after the accompanying launch instruction. Read it all, including Appendix A. The file is self-contained as a protocol. The existing private TradingUni infrastructure remains necessary. No new starter ZIP or second launch instruction is needed. The numerical appendix is reference source, not a production runner.

## 1. Decision and research question

Phase 5A found little stable evidence of better nonlinear gating, with highly correlated forecasts and limited supported state rankings. Test a new expert bank before increasing routing complexity. Ask whether **combining six economically distinct, separately trained experts yields better linked gross Sharpe than selecting one of those same experts in advance**. Can we identify complementary predictive value on the actual breakout screen? Can the L1 pair contribute after accounting for the dilution introduced by neutral predictions?

The single primary comparison is `K6 − S`, defined in sections 5 and 8. K6 combines expert probabilities with weights learned once per fold and held fixed through evaluation. S is the single expert selected independently in each fold on the same B-fit observations. Compare out of sample in the walk-forward sense, with frozen rules. Earlier work used these market years repeatedly. This is retrospective development, with no independent final holdout claim. Report negative, zero, sparse, undefined and inconsistent findings faithfully.

The registered thesis question on nonlinear market-dependent aggregation remains open. This phase measures whether there is anything useful to allocate. No new neural or affine gates, no top-k rule, no regime-conditioned training, no HMM refit, no joint optimization, no new breakout model, no threshold search, no trading deployment. Use the fixed 5A HMM for diagnostic weights only. Reuse earlier gated outcomes as context, never as new replications. No Phase 5C or later study is authorized.

### Scope at a glance

| Stage | Frozen choice |
|---|---|
| Input | Gate BTC/USDT, common aligned price and L1 clock from 4A |
| Labels | First hit of ±0.5% in ten minutes, conditioned on an observed hit for directional learning |
| Model | Six sign-constrained scalar logistic heads, each with a different economic signal |
| Fitting | A-fit for experts, B-fit for the constant allocators and single-expert comparator |
| Trading | Same inherited breakout probabilities and p20 portfolio machine for every policy |
| Evaluation | 2023, 2024, 2025, three upstream seeds, gross midpoint outcomes |
| Deliverables | Protected runnable pipeline, expert diagnostics, verified accounts, statistics, thesis section and PDF, compact ZIP, sanitized GitHub milestones |

Implementation order matters. Build one connected production path, test it through final verification on synthetic data, freeze, conduct the real pilot, automatically complete production and follow it through acceptance. Implementation progress is never a substitute for results.

## 2. Boundaries, provenance and system protection

### 2.1 Preserve all existing work

Resolve `<PROJECT_ROOT>/experiments` on Kali. Find an existing matching Phase 5B by original protocol bytes and run identity. Follow a valid active supervisor, resume a valid stopped run or verify a completed one. Otherwise create one private `gate_hierarchical_moe_phase5b_<UTC>/` with `phase5b_runner/`, `receipts/`, `logs/`, `models/`, `forecasts/`, `accounts/`, `review/` and private staging. Record the full new path and protocol SHA-256. Use umask 077. No duplicate workers. Never repurpose a fixture or overwrite a mismatched run.

Treat every earlier experiment, its data, manifests, sources, reports, completed receipts and frozen launchers as read-only. In particular preserve the amended 5A inspection arrangement and the superseded files. Never edit the original thesis, advisor materials, system services, shell configuration or external checkout in place.

Hard stop at `2026-01-01T00:00:00Z` exclusive, epoch ms `1767225600000`. Do not access any reserved 2026 market observation, label, quote, outcome or live data, even for validation, peeking, year-end marks or hashing. Protocols, source and receipts dated 2026 are fine. Restrict mixed sources before reading, using the existing authenticated prefix and grid readers. Never hash or load a complete mixed-year file or memory-map an unbounded source. No network market calls, exchange accounts, credentials or orders.

Protect `gate_moe_forward`, all 18 paper portfolios, MacroHFT, other running jobs and the publisher/dashboard infrastructure. No database or WAL reads, portfolio queries, dashboard, live logs or heartbeat contents. Permitted checks are OS process and service identities, start times, system resource counters and metadata-only stat of the existing heartbeat. Never stop, signal, restart, change or compete aggressively with unrelated processes. An operational sample does not certify feed quality or portfolio status.

### 2.2 Resource and storage guard

Adapt the final 5A guard and strict probe first. Apply real protection to preflight, tests, reads, computation, reporting, checks and publication. Use the known interpreter after verifying it, isolated `-I -B` with assertions enabled and no bytecode writes throughout, explicit verified imports, CPU float64, single numerical worker, one BLAS/OpenMP/NumExpr/Torch/Arrow thread, deterministic reductions, nice +15 and idle I/O if available. No GPU or global installs. Use a singleton lock, process group ownership with verified birth times and durable, detached supervision. Keep service identity and telemetry requirements at least as strict as 5A, including heartbeat age ≤3 seconds, healthy memory and I/O pressure, available memory ≥2 GiB and no swap activity. Sample about every two seconds. Pause only the owned worker on pressure or unverifiable safety, resume after three healthy samples, and record pauses.

Estimate workspace peak storage before heavy work from measured historical account sizes, one representative compressed pilot account, temporary files, grid access, reports, ZIP verification and headroom for ongoing jobs. Preserve the 5A protected reserve of at least **10 GiB** plus remaining projected growth and other-job headroom. Report free bytes, committed bytes, forecast remaining need and reserve separately. No lowering the reserve, deleting caches or removing any other data. Share each fold's deterministic directional forecasts across seeds. Reference inherited accounts by authenticated location and hash. Never copy full grids or duplicate historical datasets. Use one annual grid at a time and release all references before loading the next. If capacity genuinely blocks safe work, pause, report the exact shortfall and retain recovery state.

### 2.3 Authenticate the accepted parent

Primary run `gate_hierarchical_moe_phase5a_20261225T152253Z`, with additive `correction_v1`. Verify both private source evidence and the accepted reporting amendment. Use corrected annual fields. The earlier annual gross return table is superseded. The supported parent inspector is `bash inspection/inspect.sh`. Do not activate the staged successor. Check original 5A source inventory (88 files), code and design identities, configuration, parent science chain, selected HMM and filter receipts, annual lock, corrected evidence, archive and local publication receipts. Match remote versions by identity and actual source paths. An unrelated later main commit is allowed. A network outage alone must not trigger recomputation of earlier science.

| Source | Pinned identity |
|---|---|
| GitHub correction | `2d4c37bb8cd73363f8eaf8f702138a50538aadcc` |
| GitHub acceptance | `113a6e0edb79469e5df4c269c2d5c1c75da24963` |
| 5A corrected ZIP, 1,801,755 bytes | `144ded3011ab92ed9e6647396ba7f3e15fee5cf26a965a126b6c411e3125ec89` |
| 5A design | `54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9` |
| 5A code manifest | `0ceaa5b93788c13fcd874b9e94b9d04e5da9317be87a81020c38eedf51642e9f` |
| 5A original science receipt | `7fc0213ebff3e5b5d4bb8cff36223ff8c6db486b97930e902433ea1e07164ba0` |
| 5A canonical NPZ content | `766b4501c80f55a7fcaf4db4af9de496614ce5e9b1399c16320787498e2c7944` |
| 5A annual lock | `60b81b024fa3ce011a31df2e4db458b246610bd7e35f4e1f6c7e7ba89002177e` |
| 4B code manifest | `db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5` |
| 4A amended design | `4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37` |
| 4A science receipt | `22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0` |
| Original `gate_hierarchical_moe/split_manifest.json` | `cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f` |

Locate the exact corrected ZIP by its receipt and digest. Verify CRC, safe unique paths, regular files, bounded extraction, inventory and all member hashes. Resolve the panel by its digest, never an assumed nested ZIP path. Do not execute code from a ZIP. Authenticate the 5A acceptance files `CORRECTION_ACCEPTED.json` and `INSPECTION_ACCEPTED.json` and their references. Record precisely what is private versus remotely verifiable. Check local scientific dependencies and bindings before any import. Use original versions for evidence. Do not silently substitute the earlier synthesis ZIP.

### 2.4 Mandatory numerical positive control

From the authenticated 5A daily panel, recompute returns of all 108 parent annual accounts against terminal extrema, all 12 corrected means and all 36 linked paths. Original axes are `[day,e,g,condition,arm]`. Use `d[..., ci, ai]` including **both** seed axes, shape `[days,3,3]`. Assert nine unique returns per year and configuration. Regression check that the erroneous four-index slice reproduces the 12 superseded values on the original evidence only. Compare full precision to the authenticated correction, not the rounded display below.

| Evaluation | X1 A | X1 N | X1H A | X1H N |
|---|---:|---:|---:|---:|
| 2023 | +3.2043% | +1.2708% | +0.5277% | +1.4478% |
| 2024 | +52.5994% | +51.9447% | +54.2400% | +52.0499% |
| 2025 | −12.0268% | −17.8465% | −13.7176% | −17.1674% |

Recompute the original 10 contrasts and 30 intervals from the original panel using the registered bootstrap. Check definitions and finite counts. For example, 5A `DH_all` at seven days is −0.06309004111647538, 95% limits [−0.2139026190020325, +0.06965251118127991], all 5,000 draws defined. Tolerances are 2e−10 absolute for economics, 1e−10 for intervals and exact for discrete values. This is a pipeline control only. Keep the 5A panel out of 5B's statistical sample.

## 3. Historical interfaces and chronology

### 3.1 Use the working readers

Use `gate_hierarchical_moe_phase4a_20261224T143203Z` (amended), `gate_hierarchical_moe_phase4b_20261225T084552Z` (final) and the accepted 5A run. These are directories under `<PROJECT_ROOT>/experiments`. Consult the private authenticated source signatures. The following is an integration map. Adapt in the 5B namespace only.

- Start with 5A `clock5a.py`, `labelcheck5a.py`, `core5a.py`, `replay_bridge5a.py`, `scoring5a.py`, `ranking5a.py` and the completed guard/scheduler/receipt flow. Read 4B `context4b.Parent` and `input_bridge.py`, plus 4A `features4a.py`, `feature_stage4a.py`, `training_labels4a.py`, `forecast_stage4a.py`, `replay_stage4a.py` and `store4a.py`. Authenticate imported files, transitive sources and module locations against the appropriate original manifest. Never use a previous writer, fake guard environment or a prototype.
- The complete A clock is **not** contained in 4B's late-year training adapter. Read the verified monthly `features/YYYY-MM.npz` for January 2022 through December 2025, using the 4A design's `feature_months` identities. Validate month membership and the exact increasing unique UTC int64 ms key `selected_timestamp`. Align `X_fold{f}` [n,9], `h_fold{f}` [n,5], `U` [n,8] and `L` [n,8]. These are the raw archived blocks before the later bank scalers. Check `X[:,4:] == h`. Use only the signal columns specified below. Array loads must disable pickle.
- Retain the original 2,040,251 selected minutes, including the price/L1 intersection. No inner join may hide missing keys. Require 494,461 / 516,535 / 506,530 / 522,725 rows in calendar years 2022 / 2023 / 2024 / 2025 before supervised purges. Use source support, stale quote, duplication, midpoint, gap and previous-minute rules unchanged. Recheck a deterministic bounded sample including month boundaries independently from the authenticated midpoints and L1 projections.
- `parent.labels` or its verified bounded equivalent supplies `timestamp, observed, outcome` and prefix identity. Use the complete common timestamp set preceding each fold's E to build A/B/C masks exactly as in `labelcheck5a.py`. Authenticate the bounded labels against the 4A support receipt. Never access a mixed source beyond the authorized prefix.
- Use the original `forecasts/fold{f}_seed{e}/E.npz`, with `timestamp` and `B` for the frozen breakout stream and `P_B1, P_B3, p_X1_F, p_X3_F` for old controls. Bind actual source commitments. Cross-check all nine clocks and breakout streams against the authentic 4B evaluation reader, e.g. its original key `Key(f,e,e,'X1','A')`. That key is only a parent lookup. Do not copy its gate-seed dimension into new results.
- `parent.market(f)` provides the bounded annual grid, identity, monthly hashes, exact decimal fallback and replay function. Preserve the grids' scientific identity. `replay4a.account` accepts only F, A, N for its internal arm. Use `F` as the neutral transport key for a supplied scalar directional forecast after testing equivalence. Store every actual 5B policy under its own scientific key. Do not modify the parent or pass a new name into its fixed enumerations. Port the new shape and identity checks into the new adapter.
- Obtain the six filtered posterior columns from 5A `hmm/fold{f}/filtered.npz`, fields `timestamp,q` with `FILTERED.json` and `SELECTED.json`. Validate against the **5A** design and hashes, including earlier selection and filter provenance. Join by exact timestamp, no forward filling. Use the filtered rows on B, C and E for diagnostics only. No fitted HMM parameter, posterior, latent-state index or evaluation label may enter an expert or a policy.

### 3.2 Splits and first-hit labels

For fold f = 1, 2, 3 set y = 2022 + f. Use the original UTC calendar with consecutive block boundaries at 00:00 UTC. A runs from 1 Jan 2022 to 1 Aug of y−1, B runs to 1 Nov of y−1, C runs to 1 Jan y, E runs to 1 Jan y+1. All intervals are left-closed and right-open. Split A and B independently at `lo + (hi−lo)*85//100` in integer ms. For each of A-fit, A-validation, B-fit, B-validation, C and E separately retain supervised origins satisfying `lo ≤ t` and `t + 600200 < hi`. Construct transformations and rolling features on complete chronological windows before applying any outcome masks. No concatenation of disconnected windows. The broader B diagnostic is the union of the two already purged B masks. Do not restore boundary observations.

| Fold | A-fit hits | A-val hits | B-fit hits | B-val hits | C hits |
|---|---:|---:|---:|---:|---:|
| 1 | 35,907 | 6,731 | 8,467 | 567 | 4,893 |
| 2 | 68,611 | 3,837 | 2,213 | 1,286 | 2,321 |
| 3 | 83,509 | 14,312 | 8,729 | 504 | 7,237 |

Check both class counts for every split programmatically from the authenticated support receipt and raw bounded labels. Fold 3 B-validation is **255 upper, 249 lower** as amended. If any inconsistency appears, preserve it and resolve the source. Never swap label codes or alter the masks to hit a count.

At decision time t all observations and rolling windows end at or before t. Use the hypothetical valid midpoint at t+100 ms as anchor. Scan the next 6,000 100 ms observations through t+600100 ms for the first inclusive ±0.5% barrier crossing. Preserve exact decimal comparisons at floating boundaries. Invalid anchor or a gap before first resolution censors the label. Upper first code 1 maps to yhit=1, lower first code 2 maps to yhit=0, code 0 means neither, and unknown remains separate. Only observed hits enter conditional direction training. Retain neither for observed joint scores. Independently recheck at least 256 deterministic A/B origins per fold including difficult categories where available.

**Label availability is never a live eligibility input.** Never use a later fill, missing future quote, hit indicator or known trade outcome to decide whether to issue a call. Entry decisions use only the causal common clock, time-to-year-end guard, b, p and account state. Lock evaluation scoring labels away until all annual accounts are committed and verified. Later folds can include prior evaluation dates only as authorized by their own calendars. Validate source and cutoff access by purpose and fold. Train-time functions never receive E outcomes. No post-selection from the pilot. The previously released 5A data may be read to verify its registered results. Keep that control separate from the locked 5B evaluator.

## 4. Six learnable directional experts

Each expert predicts `Pr(upper first | either barrier hit, information at t)`. Their structural hypotheses differ. These are deliberately small, sign-constrained models for this phase. Learning zero response is a scientifically meaningful outcome. No unrestricted shared trunk, intercept, reciprocal switching of signs, diversity regularizer or forced disagreement.

### 4.1 Feature dictionary

Use the following symbols, with **one-based** U and L column names here and zero-based NumPy indices in Appendix A.

- x = natural log of midpoint, r = adjacent one-minute log difference, v = max(population SD of the last 30 one-minute returns, 1e−8). Use 31 valid minute endpoints. No absolute price-level predictor.
- The first four X columns are T (five-minute standardized displacement), Z (distance in standard deviations from the preceding 30 log-price levels excluding t), J = r_t/v and R = −Z times the inherited reversion flag. T = (x_t−x_(t−5))/(√5 v). Use the archived R. The flag requires previous abs(Zprev) ≥1, unchanged sign and reduced absolute stretch relative to the same preceding mean and SD. Preserve its exact arithmetic.
- U1, U2, U3 are two-, ten- and thirty-minute signed log displacements divided by √k v. U5 is log of the ratio of five-minute to thirty-minute RMS return with the parent floors. U7 is absolute net change divided by sum of absolute changes over 30 returns, zero when its denominator is zero. It measures path efficiency.
- L1 denotes the first L column here, signed best-level BTC imbalance I = (bid size − ask size)/(bid size + ask size). L6 = ΔI, L7 = change in log combined best-level notional depth, L8 = change in spread in basis points. The differences use exactly the preceding minute. Previous imbalance is I−ΔI. No use of order events that the snapshots cannot identify.

### 4.2 Raw signal s and activation

All signals are computed at every eligible minute. Return zero when the stated condition fails. Economic activation is `s != 0` before learning. This keeps activation independent of fitted performance. The formulas and boundary conventions in Appendix A are normative.

| ID | Economic mechanism | Fixed hypothesis and signed signal |
|---|---|---|
| E1 | Trend continuation | Require T, U2 and U3 to have the same strict sign. Use U2 × U7. Persistent efficient moves receive more magnitude. |
| E2 | Mean reversion | Use R. An already stretched price must begin moving back. A rising market alone never triggers an automatic short. |
| E3 | Momentum exhaustion | Let a = √10 U2 − √2 U1 be the earlier eight-minute move in units of v. Let c = √2 U1 be the latest two-minute move. If abs(a) ≥ √8 and 0 ≤ sign(a)c < abs(a)/4, use −(a−4c)/√8. Predict against a slowing move before a two-minute reversal. |
| E4 | Volatility breakout continuation | Require U5 > 0, J × U1 > 0 and abs(J) ≥1. Use J × tanh(U5). This is a recent shock during expanding volatility. It has no access to the future barrier. |
| E5 | Order-book pressure | Use I, positive for greater displayed bid size. This is a best-quote snapshot. |
| E6 | Imbalance recovery | Let Iprev = I − ΔI. Require Iprev × ΔI < 0, L7 > 0 and L8 ≤ 0. Use sign(ΔI) × min(abs(Iprev), abs(ΔI)). This is a proxy for pressure unwinding while depth rises and spread does not widen. |

E2 and E3 can overlap. E5 and E6 can agree or oppose. Measure overlap explicitly. Describe E6 as snapshot evidence only. These models do not identify orders, cancellations or trader intent. Chosen thresholds are fixed hypotheses, with no empirical threshold sweep in 5B.

### 4.3 Fit once per fold, independently per column

Let `S_raw` have shape [n,6]. Fit to **all market conditions** on observed A-fit hits. Each column has a predefined economic activation, with no regime loss weights. For a given head, keep active rows for scaling and the gain fit. Excluding inactive rows omits a constant likelihood term. Because the penalty is specified per active observation, use this exact active denominator.

```text
scale_j = max(sqrt(mean_active(s_j²)), 1e−8)
x_j     = clip(s_j / scale_j, −3, 3)
p_j     = sigmoid(gain_j × x_j)
L_j     = mean_active[softplus(gain_j × x_j) − yhit × gain_j × x_j]
          + 0.001 × gain_j² / 2
0 ≤ gain_j ≤ 2
```

No centering. Zero remains zero, so neutral is exactly 0.5. If the active A-fit set is empty use scale=1, gain=0 and mark unsupported. Otherwise use the unique convex boundary/interior solution by derivative checks and 64 bisection steps. Record one-class, low-support, zero and saturated fits. Use the fixed penalty, no manual removal or rescaling of a weak expert. Save active counts, parameters, objective, solver trace, derivatives and bound conditions. Check the derivative sign on the boundaries or near-zero interior gradient. Report effective active support, training and A-validation scores on both all hits and active hits. A-validation is a forward diagnostic only. Never refit on it.

These 18 scalar fits are deterministic. Seal full timestamp-aligned B and C probabilities from the fitted heads before allocation. Save the original six probabilities for identical reuse by all policies. B receives forecasts made by experts trained exclusively on earlier A-fit. Hash and verify scale/gain artifacts before and after each allocation fit. Save E features only as necessary to reproduce predictions locally, with no future label access.

## 5. Comparison arms and exact inventory

Use the ordered policy axis below. Every row receives the same b in a given (fold, upstream seed). All directional probabilities are **raw** for trading. Neither the old nor the new bank receives regime information as a trading input in this phase.

| # | ID | Definition |
|---:|---|---|
| 1–6 | E1, E2, E3, E4, E5, E6 | Standalone probability from each of the six new heads. |
| 7 | F4 | Equal probability mean of E1–E4. New price-only baseline. |
| 8 | Z6 | Same four heads plus two fixed 0.5 predictions. Divide the sum of all six by six. |
| 9 | F6 | Literal equal probability mean of E1–E6 including neutral heads. |
| 10 | K4 | Learned constant simplex weights over E1–E4. |
| 11 | K6 | Learned constant simplex weights over E1–E6. |
| 12 | ACT6 | Equal mean over economically active signals only. If none are active return exactly 0.5. |
| 13 | OP | Authenticated 4A X1 F p20, the original four-expert price benchmark. |
| 14 | OL | Authenticated 4A X3 F p20, the original four-expert price and L1 benchmark. |

`S` is an additional comparator **by reference**. For each fold choose the single E1–E6 with minimum all-hit B-fit mean raw conditional log loss, exactly the sample available to K6. For exact ties use lowest expert ID. Freeze before B-validation scoring and E trading. Select regardless of trade count or activity. If the selected expert is neutral, preserve it. For each upstream seed, construct S by linking that fold's chosen standalone account. It may legitimately change at year boundaries. It adds no fit, replay or canonical daily row. For S reuse that head’s own score slope. Record S as a fold-level policy alias and never reselect it per upstream seed. Never select by future return or Sharpe. Report the chosen identity per fold and B-validation performance. The strongest single in hindsight may be labelled descriptive only.

Z6 addresses a critical ambiguity. `Z6 = 0.5 + (4/6)(F4−0.5)`. Thus F6 versus Z6 changes the two book predictions alone at fixed denominator. Z6 versus F4 measures mechanical shrinkage. F6 versus F4 is the total change. ACT6 always counts an economically active head even if learning gave it zero gain. It is a deterministic market-dependent rule, not a trained gate. K6 versus K4 measures the opportunity to use L1 plus reallocation and changed simplex dimension. Comparisons to OP and OL bundle architecture, features and fitting differences.

### Learned constant allocation

For m=4 and 6 separately fit one vector w per fold on B-fit observed hits only. Use `F` of shape [n,m] in head order. A global B training average is permitted because all head parameters were frozen earlier. Use no conditioning on breakout score, label availability outside training, posterior, or scenario.

```text
Q_ij = F_ij when yhit_i = 1, otherwise 1 − F_ij
minimize  −mean_i log((Qw)_i) + 0.001/2 × sum_j (w_j−1/m)²
subject to w_j ≥ 0, sum_j w_j = 1
```

Use uniform initialization and the deterministic reference in Appendix A or an equivalent solver agreeing on synthetic and real checks. Require finite values, simplex residual ≤1e−12 and infinity norm of `w − project_simplex(w − gradient)` ≤1e−9. A constant subtraction from the gradient is immaterial on this simplex. Record convergence, objective, weight path, active constraints, projected residual and optimality check. Confirm the penalized objective is at most that of the uniform solution up to 1e−12. Never force specialization. Preserve a solution with equal weights when appropriate. B-validation measures temporal stability only.

For the 12 new policy streams per fold reproduce the original C-only `calibrate(p,y,intercept=False,penalty=1e-4)` on C directional hits, using its documented identity fallback with reason on constant inputs or failure. Log and inspect every fallback. Other numerical failures remain blockers. Use fitted slopes **only** for supplementary predictive scores. Keep old calibrations unchanged and reuse them when reporting adjusted OP/OL scores. The raw comparison is primary for diagnostics. With no dependence on e in the new directional inputs or C labels, 36 distinct scoring-slope records suffice. Preserve exact 0.5 for neutral input after slope adjustment. When every probability entering K4 or K6 is exactly 0.5, store the corresponding directional probability as exactly 0.5 to avoid a spurious floating-point vote.

### Legacy references and account keys

Verify all 18 parent accounts before reuse. Physical source is 4A `cells/fold{f}_seed{e}/accounts/{X1_F_p20 or X3_F_p20}/account.npz` and corresponding account and cell commits, referenced by the authenticated chain. Check the original `E.npz` forecasts and common b. Reproduce the archived F mixtures with the original operation `np.sum(P_bank * 0.25, axis=1)` for B1 and B3 respectively. Authenticate any aliases and verify the corresponding saved `p_X1_F` and `p_X3_F`. Never substitute X2, the X1A/N gate, or X1H. Use original array order, precision, timestamp and batch conventions. Check complete preexisting traces, marks, extrema, clocks, fills and ledger with the independent verifier. Do not silently substitute new replays for unverifiable controls.

| Required production evidence | Count |
|---|---:|
| Walk-forward folds, upstream breakout seeds per fold | 3 × 3 |
| Unique new expert banks, gains and learned constant vectors | 3, 18, 6 |
| New C score-only slope records | 36 |
| New annual replay keys | 12 × 3 × 3 = 108 |
| Inherited annual keys | 2 × 3 × 3 = 18 |
| Total canonical annual accounts | 126 |
| Canonical linked paths | 14 × 3 = 42 |
| Canonical UTC daily records | 42 × 1,096 = 46,032 |
| Sharpe contrasts and intervals | 10 and 30 |
| Supplementary predictive contrast and intervals | 1 and 3 |
| Total registered contrast IDs and intervals | 11 and 33 |

Seeds e=42,43,44 identify the inherited breakout and old bank package. The new bank and mixtures are deterministic across e. There is **no gate-seed axis** in 5B. Never replicate the same deterministic fit as if it were independent. Unscreened predictive scores of a new head are counted once per fold. Preserve all policy records even if a pair of accounts coincides. Zero-action portfolios still require a validated replay through the entire calendar. Keep old 5A four-arm results in a contextual table only.

## 6. Trading and accounting

Each policy produces its own conditional direction probability p. All policies in the same fold and upstream seed share the same frozen breakout probability b at each origin. Form `[b p, b (1−p), 1−b]` for upper first, lower first and neither. Require finite probabilities in [0,1] and row sums within 1e−12, exact neutrality for structural zeros in individual heads, valid mixture bounds and correct b=0 mass. ACT6 uses its selected subset and the empty-set fallback. This is a one-bank experiment. Do not replace the original future hierarchical formulation with independent averages.

Port the verified historical state machine exactly. Start each evaluation year flat at wealth 1. Decisions are one minute apart on actual eligible origins. Require `t+600200 < E_end`. When b ≥0.20 call long at p ≥0.55 and short at p ≤0.45, otherwise abstain. A raw call is the signal assuming flat. Only a genuinely available flat account submits. A long opens by buying and closes by selling. A short opens by selling and closes by buying. Hold an open position until the original exit rule. No re-entry on an exit tick, reversal, pyramiding, leverage changes or resizing.

Enter at t+100 ms at the actual midpoint or cancel on invalid fill. Signed quantity is side × entry wealth / entry price. Lock inclusive ±0.5% fill-relative barriers for the next 6,000 slots. Final-slot hit takes precedence over timeout. Exit one slot after the trigger at the actual available midpoint under the frozen rules. Honor exact decimal fallback, gaps, delayed exits, overshoot, recovery, pending actions and the actual calendar. A gap before resolution censors that predictive label even if the simulator later realizes a return. Preserve the trade. A missing midnight instrument quote can use account cash only when provably flat. Flag unresolved carried exposure as a blocker. No synthetic marks, forced year-end fill, future quote or removal of difficult cases. Gross, zero transaction costs, zero funding, midpoint, no extra slippage.

Independently verify all 126 decision and account records against the bounded grid and the causal probability streams. Verify calls, orders, legal transitions, cancellations, first trigger, gap rules, quantities, returns, marked equity, midnight balances, maximum drawdown and terminal wealth. Exact discrete parity and 2e−10 absolute economic tolerance. Any changed action at a numerical boundary requires investigation. Separate a signal's barrier outcome, realized trade P&L and exit reason.

## 7. Complementarity, activity and support

### 7.1 Prediction quality and scope for different decisions

After locking all 126 accounts, release the bounded E labels for scoring. Preserve observed upper, lower, neither and unknown separately. Use the same keys for all models, including abstentions. Report on (a) all observed hits, (b) each own p20 screen, and (c) common p20 intersection across all three b streams. Include an union-of-seeds p20 sample only when explicitly labelled exploratory. B/C have no presumed causal b stream. Do not manufacture one or filter training by the eventual screen.

Keep thresholds fixed even if K6 or F6 produces no entries. For new and legacy configurations calculate raw and calibrated conditional log loss, Brier score, precision, recall, F1, accuracy, calibration reliability, supported counts and ties. For binary direction classification use p>0.5 as the positive prediction, count p=0.5 separately, and show abstention and accuracy among actual 0.45/0.55 calls separately. For breakout report the b≥0.20 confusion matrix and proper scores on observed outcomes. Include three-class raw joint log loss and Brier on all observed labels including neither. Reliability bins are [0,.1), …, [.9,1]. Use 1e−12 clipping only in scoring logs. Zero denominators are missing with a reason.

For all 15 pairs of new heads, compare active fractions and overlap, forecast dispersion, correlations, conditional disagreement, simultaneous errors, 0.45/0.55 action disagreement and performance when both are active. Distinguish shared neutrality from true agreement. Mark a correlation with zero variance undefined. Compute leave-one-out equal-mixture loss differences for each head. Show both dropping the head with renormalization and replacing it by 0.5 at the same denominator. Positive loss without a head minus loss with it means it helped that specific mixture. No new replay for these diagnostics.

On all time-eligible E origins passing p20, use the min and max of the individual probabilities of each bank, including neutral heads. Report the fraction permitting more than one assumed-flat action under any convex weights and the fraction permitting both directions.

```text
any change = (lo ≤ .45 and hi > .45) or (lo < .55 and hi ≥ .55)
both directions = lo ≤ .45 and hi ≥ .55
```

This is an upper bound on one-step action variation. Compare 4A B1, B3, new price four and new six using identical times. Separate mechanical effects from neutral probabilities, count threshold-only cases and report actual policy differences, especially changes from abstention to entry versus long to short. Show predicted spread, number active, zero-gain frequency and exposure. A larger attainable range alone does not establish skill.

### 7.2 Address the Phase 5A validation-support finding directly

Use frozen, causally filtered q, shape [n,6]. Keep column IDs within each fold. For a common diagnostic label only, identify the state of highest fitted log-volatility emission mean separately in each fold from the A-fit model. No E-based state matching. Posterior mass is fractional, not a count of independent events.

For each of two windows, **short B-validation** and **broad purged B-fit union B-validation**, rank the six A-frozen standalone heads by state-weighted mean raw conditional log loss on all observed hits. Do this before pilot trading for fold 1 and before any respective E replay for later folds. Seal the ranking maps. The broader window is an expert diagnostic because all heads were frozen on A. It is not independent validation for the B-fitted K policies or S. Do not use any ranking to change a trade. Run both rankings using a new 5B function rather than changing the 5A four-head, late-B-only validator. Keep the 5A short-window benchmark on the earlier bank as context. For an apples-to-apples diagnostic, use the authenticated old B1 BC streams to compute the same broad and short rankings when comparing old versus new expert stability, once per legacy bank. Do not pool the legacy banks as independent samples. Keep raw ranks ordered by loss with ties broken by ID. Report ties, fractional winning credit for exact tied best experts as a sensitivity, and the number of unique forecasts.

Per state, window and E scoring subset use weights q_tk. Report mass M, effective sample size `M²/Σq²`, weighted upper and lower masses, days with daily mass ≥1 and unique dates. Retain the 5A support rule of M≥100, effective size≥100, both classes' masses≥20 and at least 10 such active days. Keep sparse cases visible. With no support do not claim a winner. Use the equal mixture as fallback in an explicitly labelled all-state diagnostic. Calculate rank stability and preselected minus equal loss for cells supported in both selection and evaluation. Compare broad and short on the common supported subset as well as natural coverage, so gains are not confused with changing membership. State support is independent of head identity. Also report effective active support for each head within the state.

Measure how much of actual p20-screened hit mass is covered by each selection window. For each e use Σ over screened observed E hits and k of `q_tk × 1{window supported k}` divided by that screen's observed hit count. Report E-supported intersection separately. Show the related mass shares over all eligible minutes, p20 passes, resolved p20 hits, actual entries and exits separately. At exits distinguish decision-time state from exit-time state and omit unavailable exit-time q rather than inventing one. For each fold examine the highest-volatility state's class counts, activation and losses versus 0.5 and equal mixtures. Do not equate volatility with directional persistence.

Positive controls from the original 5A frozen evidence, restricted to the same historical clock, count each (fold,e) once. There were 282,674 screened bank-minutes, 91,861 permitting a change, 651 permitting both sides for B1, and 103,580 screened observed hit rows. On those hit rows the highest-volatility state accounted for approximately 89.41% of q mass. The short validation window's supported states covered approximately 9.71%. Verify definitions against original evidence. Never tune the new bank to reproduce these last two rounded percentages. The identical screen, q and support calculation should leave them unchanged.

### 7.3 Trade matching

Match each registered economic pair within fold and e on actual UTC entry time and side. Derive S from the correct annual standalone ledger. Use mutually exclusive common same-side, simultaneous opposite-side, left-only time and right-only time categories. Reconcile both sides exactly. Explain unique fills by different raw calls, occupancy, pending exits, blocked re-entry and cancellations, and quantify replacement trades created by different prior holdings. Report duration, long/short shares, time exposed, hit, expiry and gap counts and gross log-wealth components. Match claims of added decision value against activity changes and timeout outcomes. Components of log wealth are not components of a Sharpe ratio.

## 8. Statistical analysis fixed before fitting

### 8.1 Primary economic metrics

Report all four metrics for every canonical policy and S by year, seed and linked period. Returns are daily simple returns on consecutive marked UTC midnights. Include idle days and leap day. Link the three annual paths by reinvesting terminal wealth, carrying the high-water mark across years. Use the original zero-cost assumptions and no risk-free deduction.

1. Gross compounded return = product of (1 + daily return) minus one.
2. Annualized Sharpe = √365 × mean daily return / sample SD (ddof 1). A constant series has undefined Sharpe, including cash.
3. Maximum drawdown is a positive loss fraction on fine-grid marked equity, not a daily proxy. Link the within-year drawdowns and cross-year declines using the extrema of each verified account.
4. Turnover = sum of absolute changes in unit positions, two per completed round trip.

Preserve a private `numeric/canonical.npz` with named ordered axes, int seeds, policy IDs and exact dates. Daily return shape `[1096,3,14]` in day, e, policy order. Annual extrema shape `[3,3,14,5]` in year, e, policy, field order, fields low, high, terminal, worst intraday drawdown, turnover. Store S's three exact policy indices separately. Build S by annual gathering first, then link it. A bootstrap draw resamples the dated S path already formed. No post-bootstrap selection or copying gate seeds.

Avoid the 5A error. Independently retrieve every annual series using explicit year, e and policy, compound it and compare with its own ledger, private account terminal and extrema. Separately compute `prod(1+d_year[...,policy_index],axis=0)−1`, asserting shape [3]. Average the three returns only after compounding. For the linked result compute each of the three full path metrics first and average them with equal weights. Do not average annual Sharpes, compound pooled annual means or treat three seeds as independent histories. For each policy also report trades and active days, proportion of zero returns, defined Sharpe count and concentration by year. Sparse or flat arms stay in the report.

### 8.2 Exactly ten paired Sharpe contrasts

Each difference is left minus right, computed inside the paired e first. The statistic is the equally weighted mean over all three e. Use no renormalization over surviving seeds. Use the seven-day interval for the sole primary `K6−S`. Everything else is secondary or sensitivity analysis.

| ID | Difference | Interpretation |
|---|---|---|
| SH01 | K6 − S | Does the learned constant blend outperform advance single-expert selection? |
| SH02 | F6 − S | Does simple averaging outperform selection? |
| SH03 | K6 − F6 | Does learned constant allocation help the same bank? |
| SH04 | ACT6 − F6 | What changes when economically inactive votes are excluded? |
| SH05 | F6 − Z6 | Incremental book votes at the same denominator |
| SH06 | Z6 − F4 | Dilution by the two neutral slots |
| SH07 | F6 − F4 | Total change from adding two book experts |
| SH08 | K6 − K4 | Book information plus reoptimized constant allocation |
| SH09 | F4 − OP | New versus old four-price-expert equal blend |
| SH10 | F6 − OL | New six versus old four with L1, an architecture bundle |

Assert SH07 = SH05 + SH06 for each defined observation and paired draw. Report gains against both legs, the weights, and each individual strategy. A positive first contrast alone does not prove a diversified system. K6 may choose essentially one expert or simply abstain more.

### 8.3 One registered supplementary predictive contrast

`LL01` is raw conditional log loss of K6 minus S on observed p20 hits at eligible origins assuming flat. Negative favors K6. Clip only for scoring. For each e save private UTC-day sums of loss differences and contributing counts, including days with no hits. Within each seed divide the total difference by total count for that seed over the linked sample, then average the three ratios. Use the exact same date draws as the trading contrasts. No conditioning on subsequent fills. A zero denominator is undefined. Publish only aggregate results. This diagnostic remains available if a strategy rarely trades. It does not replace the primary result.

### 8.4 Paired time-series inference

Reuse the authenticated 5A sample-index generator or reproduce it exactly. For each L in 7, 3, 14 reset NumPy `default_rng(20261219)`. Generate 50 batches of 100 replicates. Within each batch visit calendar years 2023, 2024 and 2025 in order (365,366,365). For length n draw `rng.integers(0,n-L+1,size=(100,(n+L-1)//L))`. Expand to contiguous L-day blocks, truncate each year's sample to n, offset and concatenate. No crossing a year boundary or circular wrapping. The draw is identical across arms and seeds. Recompute linked Sharpe contrasts and LL01 from sampled dates. Do not resample trades, independently shuffle arms, retrain or select models in a bootstrap.

Use linear 2.5% and 97.5% quantiles of finite replicates. Record exactly 5,000 attempted draws for each of the 33 interval records. Any required undefined value makes the contrast or draw undefined. Report null limits for an empty finite set. Never replace undefined Sharpe by zero, silently discard a seed, redraw or move the threshold. If the point estimate is undefined, call the contrast non-estimable even when a diagnostic quantile exists. With few valid draws disclose the conditional nature of the interval and avoid a strong claim. Provide descriptive leave-one-year-out and leave-one-e-out effects, including omission of 2024, without refitting. Report the two positive/negative legs separately. Intervals are pointwise, conditional on fitted models, shared dates and this retrospective design. No multiplicity-adjusted discovery claim.

## 9. Connected implementation and automatic execution

### 9.1 Build the whole route before real fitting

Port a **single connected**, resumable stage graph to `phase5b_runner`. Inspect the completed 5A supervisor, guard, stage plan, worker, handlers, annual lock, numerical, inspector addendum and publication components. Use tested implementations where possible. Map all inherited names deliberately. Replace hardwired `X1H` paths, gate-seed logic, fixed four-head assumptions, old sample shapes, receipt validators and completion strings. Do not do a blind project-wide string replacement. Store hashes for every source and dependency, enforce provenance at every resume and log UTC stage changes.

Implement the entire 5B operator interface **before** the design freeze, including the actual inspector module, argument parser and downstream dispatch. Test the public command, not just its Python function. The freeze must cover the launcher, inspector, tests, runtime and source manifest, verification, archive and export code. No post-freeze launcher swaps. Verify that `verify` is read-only with regard to scientific artifacts and completion receipts. Use separate verification logs. Restrict publish-only to verified immutable snapshots.

Support these commands, from the actual new run directory, and print their tested absolute forms to the user.

```bash
bash phase5b_runner/launch.sh status
tail -n 40 logs/progress.log
tail -n 12 logs/health.jsonl
bash phase5b_runner/launch.sh inspect --fold 1 --bank-seed 42 --policy K6 --event entry --last 10
bash phase5b_runner/launch.sh inspect --fold 2 --bank-seed 43 --policy ACT6 --event abstention --last 10
bash phase5b_runner/launch.sh verify
```

Also implement `resume` and `publish-only`. For `inspect` accept an exact UTC timestamp, policy including S and legacy controls, and entry, abstention, blocked or all filters. Validate clock, key, root, source hashes and cutoff. Reject reserved dates before any market access. Output signed features and raw units, activation, learned scales/gains, six p values, five relevant aggregate probabilities plus ACT6, selected policy weights and effective votes, old control probabilities as applicable, filtered q marked diagnostic, b, joint probabilities, guard conditions, call, portfolio state, actions, fills, exits and gross return. Indicate the actual four old weights for old controls. A legitimate empty search returns a clear count and no fabricated event. Keep individual traces private. Use a protected read-only operator path and avoid lock collisions.

### 9.2 Verification sequence

1. **Preflight.** Complete all provenance, safety, disk, time, feature and label audits. Validate inherited account source maps, the 5A numerical control, and posteriors. For each fold independently check at least 256 raw feature observations, including active and boundary cases where available. Use bounded verified input readers. Document the reference comparison tolerance before examining errors and retain the original arithmetic for decisions. Check future perturbation invariance on isolated copies, including through the current decision. No gap may masquerade as an adjacent minute.
2. **Tests.** Verify every mechanism and sign, exact neutral output, reversal of signs under mirrored signed inputs, sign-appropriate activation, scale isolation, no active examples, a one-class active sample, an entirely neutral bank, identical experts, saturation, ties, mixture optimality against an independent constrained optimizer and all formulas. Verify both L1 identity and old timestamp alignment. Test even the equality edges of b=0.20, p=0.45/0.55 and both barriers. Include delayed order, outage, timeout priority, same-tick restrictions, year end, leap day, idle days, zero standard deviation, cross-year drawdown, weighted support and null bootstrap cases. Add sentinel and axis-permutation regression tests for all e and policy indices, including the old 5A error. Test corrupted/stale commitments, resumed interruption, protection pauses, wrong roots, path escapes, publication failure and missing inspector rejection.
3. **Connected rehearsal.** With isolated synthetic data, exercise the production scheduler through real numerical handlers, accounts, lock, diagnostics, statistical reduction, figures, TeX, archive, independent offline verification, CLI inspection and a disposable local-only Git remote. No mocked stage success. Use small fixture sizes where needed, marked private fixture receipts, and exclude recursive self-invocation. Require independently known sentinel outcomes, including a deliberately broken annual reduction rejected by the verifier. Check no fixture can be read as real evidence. No network publication of synthetic results.
4. **Freeze.** Before fitting any 5B model on real observations seal the complete design, protocol, input fingerprint map, tests, operator commands, build and interpreter information, split logic, model constants, screen, statistics, seeds, report schema and publication rules. Verify the sealed inventory and CLI dependencies. Publish the scoped implementation snapshot marked incomplete. If a necessary implementation correction arises, preserve the old freeze, record a versioned amendment with scope and old/new hashes, retest affected dependencies and evidence. No unapproved bypass of a rejection. Never change a scientific choice to improve a result.
5. **Real pilot.** Use fold 1 and e=42. Fit the six actual A heads, both B constant allocators, S, both ranking windows and 12 C scoring slopes. Seal all selections and timestamp-aligned B/C/E forecast outputs for this fold. Score full E inputs before slicing for replay. Pilot all 14 policies on the first seven complete UTC days of 2023, using the full-year timing guard. If any account is open or pending at the cutoff, extend all together by whole UTC days to the first suitable common boundary. Compare OP and OL to exact verified parent prefixes and all new policies to the independent checker. Test actual inspector commands on the private pilot scope including nonempty records when available, an exact timestamp and blocked/reserved rejection. Interrupt disposable copies during an expert fit, a mixture optimization and an account replay. Demonstrate equivalent committed states and deterministic numerical recovery. Reject corrupted commitments. A partially completed small fit or account may restart from its own beginning. Never repeat committed work just to test recovery.
6. **Automatic production.** On pilot success seal the pilot and production configuration. Reuse the pilot's verified fold-1 fits, S, sealed rankings, calibrations and forecasts by immutable reference exactly once. Rebuild annual accounts from year start. Pilot prefixes are never annual accounts. Publish verified pilot evidence marked incomplete. Proceed through all three folds and nine (fold,e) cells without further launch instructions. Verify all 126 annual accounts before opening E scoring labels. Complete tests, evaluation, reports, review archive and publication automatically. Continue through final independent receipt verification.
7. **Recovery and progress.** Use atomic temporary files, fsync, rename, and the binding receipt last. Store every source identity, key, stage, clock, parent dependencies, mathematical options, solver status, weights and state. Resume from the last verified unit. Preserve interrupted files and reject altered completed artifacts. Report absolute workspace, actual supervisor and worker PID with start identities, current guard status, exact monitoring commands, completed units, remaining disk, measured throughput and ETA including uncertainty. Do not claim training or throughput from preflight. Follow production through the real end. Persist continuation state through context compaction. If blocked by a genuine integrity or resource failure give the exact command, error, key, last good receipt and safe recovery state. Diagnose and resolve in-scope integration errors autonomously.

## 10. Review, publication and acceptance

### Research deliverables

Generate `review/REPORT.md`, `review/thesis/phase5b.tex` as an includable section, a standalone wrapper and `review/thesis/phase5b.pdf` compiled without shell escape. Inspect layouts, units, labels, warnings and clipping. Save configuration, all fit histories and hashes, models, scalers, timestamped expert and policy outputs, decisions, annual ledgers, dated daily arrays, trade diagnostics, tables, figure sources, reproducible runbook, tests, software versions and manifests locally. Include a plain-language executive conclusion. List experimental deviations and negative findings.

Required figures include the six mechanisms and data flow, fold-wise activity and gain estimates, raw and active-only pairwise disagreement, all-neutral frequency, p20 reachability, movement from abstention to entry, K4/K6 weights, validation support and high-volatility coverage by fold, expert conditional losses and calibration, matched trade differences, linked wealth and drawdown, year and seed sensitivity and the registered interval plots. Distinguish daily-sampled figures from fine-grid drawdown. Label the highest-volatility results by fold-specific criteria. No unsupported generalization about 2026 or tradability after costs.

Build a private `phase5b_expert_complementarity_review_small.zip` at the run root, target below 10 MiB. Include the protocol, compact source and tests, frozen configuration, provenance, solver traces or loss histories in compact form, all essential review results, complete corrected-format annual, linked, support and interval tables, private canonical panel, dated LL01 sufficient statistics, S indices, match and diagnostic sufficient statistics, data dictionary, TeX, figures, PDF and an independent offline verifier. Preserve raw market data, full minute-level streams, decision records, individual ledgers, large checkpoints and full operational logs outside the ZIP. No credentials. No automatic upload of the private ZIP.

Verify all ZIP paths and file types, unique names, exact manifest, SHA-256 per member, total size, CRC, safe clean extraction and a genuinely network-isolated rebuild without project access. Recompute all 126 annual and 42 linked paths, S by verified per-year alias, metrics, all 11 contrasts and 33 interval records, aggregate counts and support from sufficient statistics, using an independent implementation. Check the actual archived path `numeric/canonical.npz`. Reject injected index and receipt faults. Recompile LaTeX. Document limits of the portable evidence. No circular hash or manufactured receipt.

### Publication

When authorized by the launch message, publish **sanitized 5B text exports only** to `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS on `main`. Read current `AGENTS.md` and `thesis/publication/README.md` in a clean isolated checkout. Use `thesis/gate_hierarchical_moe/phase5b/<run_id>/{implementation,pilot,final_results}/`. Separate the three immutable snapshots. Include only reviewed protocol, source, tests, approved aggregate tables, aggregate-only figures' source, methods, LaTeX and sanitized summaries. Include `EXPORT_MANIFEST.json` listing original/export hashes, sizes, sanitizations and exclusions, with manifest checked separately. No reserved data, market quotes, private absolute paths, credentials, individual accounts, private daily series, ledgers, live data, model checkpoints, private archives, PDFs, operational logs or fixture results. Do not bypass ignore rules. Prefer JSON aggregate tables for the repository.

Use the documented exact JSON allowlist, dry run and publisher interface from the isolated checkout after verifying the current interface. Never force-push, modify workflows, change access or overwrite unrelated work.

```bash
python3 -B thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 -B thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 5B expert comparison milestone"
```

Fetch independently. Confirm each commit, parent, ancestry on main, exact path inventory and all export hashes against each fetched blob's own bytes. Publication cannot interrupt or repeat scientific work. Queue a failed snapshot, retain the real error, retry publication only through the existing workflow.

### Acceptance

Require independently revalidated `SCIENCE_COMPLETE.json`, `INSPECTION_VERIFIED.json`, `ARCHIVE_VERIFIED.json` and `GITHUB_VERIFIED.json`. Bind these four hashes, the frozen sources, real test evidence and final guard evidence in `PHASE5B_COMPLETE.json`. Require a real invocation through the production inspector on committed data and verify the resulting local rows against saved inputs. Ensure verification rejects a missing inspector module even if every economic result exists. No unqualified completion until every dependency passes. If publication alone remains, report `SCIENCE_COMPLETE_PUBLICATION_PENDING`. Otherwise report the precise unresolved stage.

The final user response must give the primary point and interval, all four economic metrics by policy, the preselected expert IDs and mixture weights, evidence of complementary skill or collapse, the L1 versus neutral-slot decomposition, high-volatility support, sensitivity, actual inventory, runtime, protective checks and their limits, the tested status and historical inspection commands, local report, TeX and PDF paths, archive absolute path, byte size, SHA-256 and verified GitHub links. Keep recommendations separate from findings.

**Decision after 5B.** Assess whether a signal contributes beyond a neutral vote on the same origins, whether useful differences recur across folds, and whether the gate would have room to act. If the improvement is solely mechanical abstention, call it that. If disagreement increases but predictive quality deteriorates, reject diversity as a sufficient criterion. If gains vanish or support remains weak, report this and prioritize reassessing economic hypotheses or partial pooling. A selected zero gain or flat policy is valid evidence. Do not relax constraints, promote the best arm, or launch Phase 5C automatically.

## Appendix A. Tested numerical reference

The following NumPy code fixes signal arithmetic, boundaries, learning conventions and policy order. It was checked on synthetic arrays. It contains no reader, access check, split logic, or execution engine. The production runner must implement the surrounding checks and use separate authenticated data. Capture solver iterations for audit without changing the optimization. Validate shapes, scales, finiteness, ranges and column order at the adapters. Use floating arrays and flatten the conditional target to [n]. Use only the appropriate earlier fit rows for each call.

```python
"""Phase 5B mathematical reference. Caller owns clocks, splits and validation."""
import numpy as np

def signals(X, U, L):
    # Raw pre-scaler columns from the verified common clock.
    X, U, L = [np.asarray(a, dtype=np.float64) for a in (X, U, L)]
    n = len(X)
    if (X.shape != (n,9) or U.shape != (n,8) or L.shape != (n,8)
        or not all(np.isfinite(a).all() for a in (X,U,L))):
        raise ValueError("features")
    T, Z, J, R = X[:,:4].T
    u2, u10, u30, _, growth, _, efficiency, _ = U.T
    imb, _, _, _, _, di, dv, ds = L.T
    trend = np.where((T*u10>0) & (u10*u30>0), u10*efficiency, 0.)
    two = np.sqrt(2.)*u2
    prior8 = np.sqrt(10.)*u10 - two
    along = np.sign(prior8)*two
    stall = ((np.abs(prior8) >= np.sqrt(8.)) & (along >= 0.)
             & (along < np.abs(prior8)/4.))
    exhaustion = np.where(stall, -(prior8 - 4.*two)/np.sqrt(8.), 0.)
    burst = np.where((growth>0) & (J*u2>0) & (np.abs(J)>=1.),
                     J*np.tanh(growth), 0.)
    prev = imb - di
    recover = (prev*di<0) & (dv>0) & (ds<=0)
    recovery = np.where(recover, np.sign(di)*np.minimum(np.abs(prev),np.abs(di)), 0.)
    return np.column_stack((trend,R,exhaustion,burst,imb,recovery))

def fit_head(s,y):
    # Only purged A-fit observed hits. Scale without moving zero.
    s,y = np.asarray(s,dtype=float),np.asarray(y,dtype=float)
    if (s.ndim!=1 or s.shape!=y.shape or not len(s) or not np.isfinite(s).all()
        or not np.isin(y,[0.,1.]).all()):
        raise ValueError("head data")
    active = s!=0.
    if not active.any():
        return 1.,0.
    u,y = s[active],y[active]
    scale = max(float(np.sqrt(np.mean(u*u))),1e-8)
    x = np.clip(u/scale,-3.,3.)
    def grad(a):
        return float(np.mean(x*(1./(1.+np.exp(-a*x))-y)) + 1e-3*a)
    lo,hi = 0.,2.
    if grad(lo)>=0.: return scale,lo
    if grad(hi)<=0.: return scale,hi
    for _ in range(64):
        mid = (lo+hi)/2.
        if grad(mid)>0.: hi = mid
        else: lo = mid
    return scale,(lo+hi)/2.

def forecasts(S, scales, gains):
    x = np.clip(S/np.asarray(scales),-3.,3.)
    return 1./(1.+np.exp(-x*np.asarray(gains)))

def project(v):
    u = np.sort(v)[::-1]
    shift = (np.cumsum(u)-1.)/np.arange(1,len(u)+1)
    j = np.flatnonzero(u>shift)[-1]
    return np.maximum(v-shift[j],0.)

def fit_constant(F,y):
    F,y = np.asarray(F,dtype=float),np.asarray(y,dtype=float)
    if (F.ndim!=2 or len(F)==0 or F.shape[1] not in (4,6)
        or y.shape!=(len(F),) or not np.isin(y,[0.,1.]).all()
        or not ((F>0.) & (F<1.)).all()):
        raise ValueError("mixture data")
    # Probability of the observed class from each expert.
    Q = np.where(y[:,None]==1., F, 1.-F)
    w0 = np.full(F.shape[1],1./F.shape[1])
    w = w0.copy()
    Qc = Q - Q.mean(axis=1,keepdims=True)
    step = 1.
    for _ in range(50000):
        prob = Q@w
        g = -np.mean(Qc/prob[:,None],axis=0) + .001*(w-w0)
        if np.max(np.abs(w-project(w-g)))<=1e-9:
            return w
        step = min(1024.,2.*step)
        for _ in range(60):
            nxt = project(w-step*g)
            dx = nxt-w
            # Bound the increase in directional derivative along this step.
            norm2 = dx@dx
            curvature = np.mean((Qc@dx)**2 / (prob*(Q@nxt))) + .001*norm2
            if norm2>0. and step*curvature <= .95*norm2:
                w = nxt
                break
            step *= .5
        else: raise ArithmeticError("line search")
    raise ArithmeticError("projected gradient did not converge")

def policies(S,F,w4,w6):
    active = S!=0.
    count = active.sum(1)
    avg = np.full(len(F),.5)
    np.divide(np.sum(np.where(active,F,0.),axis=1), count,
              out=avg, where=count>0)
    # E1..E6, F4, Z6, F6, K4, K6, ACT6. No historical controls here.
    k4 = np.sum(F[:,:4]*w4, axis=1)
    k6 = np.sum(F*w6, axis=1)
    k4[np.all(F[:,:4]==.5,axis=1)] = .5
    k6[np.all(F==.5,axis=1)] = .5
    return np.column_stack((F, F[:,:4].mean(1), (F[:,:4].sum(1)+1.)/6.,
                            F.mean(1), k4, k6, avg))
```
