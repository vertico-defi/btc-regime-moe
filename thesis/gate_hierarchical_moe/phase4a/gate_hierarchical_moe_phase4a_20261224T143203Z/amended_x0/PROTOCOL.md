# Gate BTC/USDT · Phase 4A · What information helps the gate?

**Execution protocol for local Codex · 24 December 2026 · Version 1.0**

Read this entire document. The accompanying launch message authorizes implementation, verification, new Phase 4A fits, an integrated pilot, automatic production, analysis, thesis materials, an independently verified review ZIP and scoped GitHub publication. This is a specification. No additional implementation ZIP or separate production approval is required. Work on the user's Kali machine using the real local project under `<PROJECT_ROOT>`. Earlier protocols supply evidence and reusable methods only. Never invoke their launch instructions.

## 1. Research question and endpoint

The registered thesis asks whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over simpler combinations. Phase 4A asks whether **giving a gate Level-1 order-book information changes the incremental value of nonlinear routing** when its directional experts stay identical. Also measure whether giving L1 to the experts helps and whether more price features alone suffice.

These are retrospective development comparisons on previously examined Gate BTC/USDT spot years. Decisions must be chronological out of sample in each fold. The years cannot be called untouched confirmation. The 20% screen was already examined in Phases 3C and 3D. Freeze it as the principal benchmark for this study and keep the original screen for sensitivity. A positive or statistically significant finding is never required for completion.

Run **Phase 4A only**. Preserve the frozen calibrated breakout forecast, four general directional expert slots, separate expert and gate training, historical execution and two entry screens. New training is confined to the specified offline directional experts, allocators and scoring-only transforms. No previous model changes, live changes, breakout refit, threshold search, learned entry layer, joint optimization, HMM, new regime groups, top-k routing, ETH, costs, new stop/exit logic or Phase 4B. This isolates an information change before changing architecture. General experts have no imposed economic roles. Retain the earlier structured trend and mean-reversion work as historical evidence, without relabelling learned slots or claiming this stage finishes the registered regime comparison.

### Frozen matrix

Use these exact IDs everywhere. A is the affine-logit softmax gate, N the one-hidden-layer softmax gate and F the fixed 25% mixture. The letter A also denotes a calendar block in older code. Keep block and arm namespaces distinct.

| Condition | Directional expert inputs | Gate inputs | Bank | Question |
|---|---|---|---|---|
| X0 · 4A.1 | Original 9 | Original 5 | B0 | Phase 3A reference on common support |
| X1 · 4A.2 | Original + 8 price | Original + 8 price | B1 | Does expanded price information help the system? |
| X2 · 4A.3 | Same as X1 | Original + 8 price + 8 L1 | **Exactly B1** | Does L1 help routing with unchanged experts? |
| X3 · 4A.4 | Original + 8 price + 8 L1 | Same as X2 | B3 | Does L1 in the experts add value with refitted gates? |

For each row run F, A and N under both `native` and `p20`. Both screens consume identical predictions. Train **once** per unique model key. X2 reuses every B1 logit and probability on every split. F in X2 is an audited alias of F in X1. Any divergence in their scores, actions, paths or metrics is an integration error. X3 uses newly fitted experts and new gates on that bank. The X3−X2 difference for A and N includes gate adaptation. The F comparison isolates the changed bank. X1−X0 changes both input sets.

Let S(X,G,r) be the linked annualized Sharpe for one seed, where G is an aggregator and r is a screen. Define D(X,r) = S(X,N,r) − S(X,A,r).

**One primary estimate** is the three-seed mean of

```text
D(X2,p20) − D(X1,p20).
```

This asks how adding L1 to the router changes the neural advantage over affine routing. Report its paired seven-day 95% interval, both D terms, N2−N1, A2−A1, N2−F2 and each component level. A positive interaction can result from a weaker affine gate. Separately report whether N itself improved and whether it outperformed its controls. An interval crossing zero leaves that comparison inconclusive. The primary result must appear first even if another comparison looks better.

## 2. Safety, identity and operating limits

1. Read applicable project instructions. Set `umask 077`. Locate matching runs before doing work. Use one private `<PROJECT_ROOT>/experiments/gate_hierarchical_moe_phase4a_<UTC>/` or resume a single authenticated match. Copy this file unchanged, hash the bytes and record the actual absolute directory. Use an experiment-wide singleton lock with process identity and start time. If already active, follow the existing job. Keep all caches, temps, Python imports with potential writes, model files, reports, logs and receipts inside this run, except the isolated publication checkout. No modifications to earlier runs, data, advisor material or the main thesis file.
2. Protect the prospective service under `<PROJECT_ROOT>/experiments/gate_moe_forward` and all 18 paper portfolios, MacroHFT, data collection and other work. No live command, API request, exchange credentials, real order, experiment process signaling, live database/WAL, tape, panel contents, account log, locks or dashboard interaction. No configuration edits, shared dependency upgrades or system changes. Only OS service/process identity, start time, resource counters and filesystem stat of the existing atomic heartbeat are permitted for operational checks. A historical PID is never proof of current identity.
3. Hard UTC market boundary **2026-01-01 00:00:00 exclusive**, `1767225600000` ms. Never access, hash, decode, download, sample, fit on or evaluate any 2026 historical or live observation or outcome. File names, protocols and receipts dated 2026 are allowed. Use pre-2026 partitions and authenticated physically bounded readers before any buffering. No whole-file reads of mixed-period data, spillover row groups, speculative reads of reserved payloads, unbounded decompression or load-then-filter. Apply the limit to audits, price fallbacks, labels, diagnostics and hashing. Do not fetch a later observation to finish 2025.
4. Port the verified 3D resource guard into this run first. Guard heavy data discovery, hashing, Parquet extraction, fitting, replay, statistical work, compilation, archive and publication. Use one serial CPU worker, one numerical thread, no GPU, `nice -n 15`, idle I/O priority where supported, and the verified isolated Python environment with bytecode disabled and assertions enabled. Use bounded chunks, one month or smaller on disk and limited row groups in memory. No materialization of the full 50-level history. Set OMP, MKL, OpenBLAS, NumExpr, Torch and Arrow threading appropriately. Avoid spawning a nested pool.
5. Keep existing guard thresholds or stricter. Poll about every 2 seconds, require confirmed service identity and freshness within 3 seconds, at least 2 GiB available memory, no active swapping, safe I/O and memory pressure, and 6 GiB free **beyond** remaining projected work and other jobs' headroom. Pause only the new workload on pressure, stale heartbeat or unconfirmed service identity. Verify owned child identity before control. Resume after at least three consecutive healthy samples. Never repair another process. Record gaps in telemetry, pressure, pauses and final operational state. A metadata check establishes no facts about live observations or account contents.

## 3. Reuse verified local infrastructure

Find runs by identity under `<PROJECT_ROOT>/experiments`. Check the expected hashes below before consuming those dependencies. Prefer intact local originals. Paths may have moved. Use safe ZIP paths, sizes, CRC, exact manifest membership, content digests and safe numeric array loading. Never treat a progress receipt, public text export, synthetic fixture or rounded report as production training data.

| Anchor | SHA-256 or identity |
|---|---|
| P1 `gate_hierarchical_moe/split_manifest.json` | `cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f` |
| P2 `gate_hierarchical_moe_phase2_20261221T095433Z/CONFIG_FROZEN.json` | `dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5` |
| P2 `data/development_features.npz` | `a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff` |
| P2 `data/training_labels.npz` | `4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9` |
| 3A `gate_hierarchical_moe_phase3a_20261221T222741Z/phase3a_four_expert_review_small.zip` | `054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c` |
| 3A `DESIGN_FROZEN.json` | `00149c3db5fbbddd4aca0fa54b24ff975a4e561eb5dc74ebb5d0b92c969698a9` |
| 3A `CONFIG_FROZEN.json` | `c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8` |
| 3C `gate_hierarchical_moe_phase3c_20261223T181655Z/phase3c_diagnostics_review_small.zip` | `9f5aa9d195c698f1a672f71b8df71893946d40b602450b6ddb2bf402eb051eae` |
| 3D `gate_hierarchical_moe_phase3d_20261224T081945Z/phase3d_entry_value_review_small.zip` | `356cd87c768275a201edf5ed2ba85c9ce19c64b2f5b2d0d7da273ceba883b260` |
| Public source references for 3A, 3C, 3D | `e10eb467e805a21e061a3e5e5722e0d7a1bf76d3`, `33ea0eda35081691676e4bf04221c2e7ccfa6859`, `dc4898c0326f1ee726b9881e5a4b9cbdcd4ae7f8` |

- Read the relevant freeze, amendments, manifests, completion pointers and underlying receipts. Distinguish archive digest from receipt digest. Verify all **used** dependencies, including the actual 3A bank, time series, checkpoint and upstream P2/P1 transform hashes. Use historical 3B helper code only if needed by the verified 3C/3D stack. Do not depend on unrelated models, old publishing credentials or online GitHub availability for science. Derive repaired or relocated copies only in Phase 4A. Record all substitutions, paths, input/output hashes and evidence of equivalence.
- Adapt 3A's `clock.py`, `training_data.py`, `mixture.py`, `fit_core.py`, `bank.py`, `allocators.py`, `compile_streams.py`, forecast scoring and replay readers. Audit hard-coded widths, fit-count assertions, run roots, clock joins, paths, imports and cache IDs. Preserve the authenticated 3A/3B reader disambiguation. Port 3C/3D's working guard, supervisor, exact replay, paired inference, diagnostic aggregation, inspection, packaging and publication checks. Do not rerun an earlier launcher. No code may write back through an old path.
- Verify all used 100 ms midpoint months against the original bounded month digests. The expected 49 months are December 2021 through December 2025, including warm-up. Never read or hash a mixed-period midpoint cache in full. If the P1 CSV prefixes are needed, use the existing bounded unbuffered readers, exactly header plus 2,368,800 minute rows each. Their prefix SHA-256 values are `9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d` for `features.csv` and `8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4` for `phase0_corrected.csv`. Respect byte limits before reads.
- For all nine 3A `data/fold{fold}_seed{seed}_E.npz` files check commit markers, ordered int64 clocks, eligibility, calibrated breakout B, contexts, P, F/A/N weights and raw p. Independently reconstruct a deterministic sample of archived expert/allocator predictions including near-threshold rows per cell. Verify the exact stored native cutoff from P1 `runs/phase1/fold{fold}_seed{seed}/transforms.json` key `training_hit_prevalence`. Retain the complete calibrated B stream and original cutoff **unchanged** across all four feature rows per seed/fold, even if overlap shrinks. X0 is a directional baseline conditional on that common availability. Do not refit or re-estimate the inherited breakout model or its prevalence.

## 4. Data audit and common support before fitting

### 4.1 L1 extraction

Use historical **Gate** BTC/USDT spot. Inspect P1 `source_month_manifest.py`, `decimal_midpoint.py`, source reconciliation and `studies/gate_midpoint_05pct/extract.py`. The expected multi-venue source is `<PROJECT_ROOT>/orderbooks_100ms_top50/BTCUSDT_spot_orderbook_100ms_top50_YYYY-MM.parquet`. A midpoint file alone cannot supply sizes. First inspect metadata of authorized partitions and test a small bounded scan. Prefer a verified existing L1 projection if fully equivalent. Otherwise stream the minimum columns from safe monthly sources. Never start a multi-year network download or write into an old cache.

- Validate instrument, exact exchange `gate`, schema, units, row order and historical clock conventions. Use exact UTC minute `grid_ts_utc` endpoints. Verify actual Arrow time units before conversion. The earlier resolver expects grid milliseconds and `last_book_ts_utc` nanoseconds. Compare as integers, requiring `0 <= grid_ns - source_ns <= 2_000_000_000`. Use the source status set `valid_50, slice_20, partial_depth, uncertain_depth` under the original best-level validity rules. Require finite positive best bid price and size, ask price and size and ask strictly above bid. Use the first entries of bids and asks with `price_usdt` and `quantity_btc`. Reproduce original duplicate invalidation, including crossing chunk boundaries. No arbitrary first/last duplicate, nearest-time join, retrospective repair, interpolation, backward fill or extra carrying of stale books.
- Retain only the exact authorized projected snapshots needed for features, including any previous-minute context. Extract at most once per source chunk and reuse across all folds, seeds and arms. Hash projected timestamps, original quantities, prices, validity and age in a canonical lossless format. Record source identity, schema, bounds, counts, lineage, hashes where available and verification limits. A file size, an old receipt or a midpoint hash cannot authenticate book quantities. Pin the new L1 projection and recheck source identity and projection digests on resume. Never run unconstrained glob scans over later markets.
- Reconcile **every used snapshot midpoint** to the frozen price grid under its documented numeric representation. Use exact decimal checks for ambiguous cases. Independently decode at least 32 deterministic valid Gate endpoints per used month where available, including edge cases, and available invalid and duplicate examples. Check sizes, time units, source age, side order and statuses with a separate reference path. Record coverage and exceptions by month. Resolve systematic discrepancies before training. Historical source times describe exchange-time availability, without measuring actual network latency.
- If missing, inspect safe equivalent local sources or reconstruct from verified local pre-2026 records. Do not invent quantities, derive fake L1 from returns, silently drop years, or treat an unprocessed source month as an outage. Distinguish genuine data gaps from implementation and provenance failures. Complete independent verification tasks if a dependency remains blocked. Never rename a price-only subset as completed 4A.

### 4.2 Time blocks and independent eligibility

Use the authentic P1 split file despite its legacy proposed label, P2 integer splits and 3A `clock.py`. All times UTC, half-open. Let y be 2023, 2024, 2025 in folds 1, 2, 3. Pair seeds 42, 43, 44.

| Block | Start inclusive | End exclusive | Role |
|---|---|---|---|
| P | 2021-07-01 | 2022-01-01 | Inherited original price transforms only |
| A | 2022-01-01 | 1 August of y−1 | Expert fit and selection |
| B | 1 August of y−1 | 1 November of y−1 | Frozen-bank gate fit and selection |
| C | 1 November of y−1 | 1 January of y | Scoring calibration only |
| E | 1 January of y | 1 January of y+1 | Frozen replay and subsequent prediction scoring |

Divide A and B at `lo + (hi-lo)*85//100` in elapsed integer milliseconds. Earlier part fits, later validates. For every supervised part, including validation, C and E scoring, apply `lo <= t` and `t + 600200 < hi` **before** choosing labels, even on early hits. Preserve contiguous historical inputs across splits. No random partition, stitching disconnected windows, warm-start across folds, validation refit or selecting with later results. The same date can enter a later training fold only when its legal training mask permits.

Reproduce these pre-overlap counts, then report actual common counts separately. Never force them by adding rows.

| E year | A fit hits | A val hits | B fit hits | B val hits | C hits | E eligible before guard |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 35,907 | 6,731 | 8,467 | 567 | 4,893 | 516,535 |
| 2024 | 68,611 | 3,837 | 2,213 | 1,286 | 2,321 | 506,530 |
| 2025 | 83,509 | 14,312 | 8,729 | 504 | 7,237 | 522,725 |

Build the full eligible minute clock by timestamp, preserving P2 eligibility and continuous fine-grid history. The feature cache and label cache have different row sets. Use checked one-to-one keys, no positional zip or silent inner join. Define `common_t = original_eligible_t AND valid_price_window_t AND valid_L1_t AND valid_L1_(t-1min)`. Require all specified inputs finite. Use **the same contemporaneous mask for X0–X3**, including A/B/C and E. Freeze its digest and a loss waterfall by month, block and reason. Availability is evaluated as of t. No later quote, entry fill, barrier, eventual resolution, future price, future label coverage or end-of-day validity may determine this mask. Keep the calendar guard separate. Preserve excluded times in the audit clock. During a missing-input minute abstain from new submissions in all arms. Continue pending orders, positions, exits, recovery and marking on the original fine grid.

Check source completeness and class support before fitting. A documented isolated unavailable minute is not a failed extraction. Investigate any entire missing month, unexpected systematic mismatch, concentrated loss or loss of training classes. Require verified coverage of all evaluation years and both classes in A/B fit and validation for the registered fits. Keep counts of sparse or censored subsets. If a necessary input is untrustworthy, record the affected keys and stop dependent work after trying equivalent local sources. Never optimize the overlap using outcomes.

### 4.3 Labels

At each decision minute t, anchor the hypothetical entry at the exact next 100 ms midpoint. Scan the **following** 6,000 slots through the ten-minute endpoint. The first inclusive ±0.5% barrier wins, including on the last tick. Apply the original missing-anchor, gap-censoring and decimal-boundary rules. Outcomes 1, 2 and 0 mean upper, lower and observed neither. Censored outcomes are unknown. Only observed hits train directional experts and gates, with y=1 upper and y=0 lower. Neither is undefined for the directional target. Use all observed outcomes for breakout and joint metrics. Entry eligibility never queries these labels.

Independently verify at least 256 deterministic training origins per fold with a separate bounded scan, including edge and censoring cases where present. Keep the E outcome scoring reader closed until the corresponding annual decisions and account paths are committed. Earlier years' eligible training records may be used for later folds only under the frozen calendar. Log masks and hashes. No hindsight-selected opportunity census.

## 5. Frozen feature dictionary

Use float64 and ordered columns. Minute offsets in this section are exact elapsed minutes. Let m be midpoint, x=ln(m), r_i=x_i−x_(i−1) and R30 the 30 returns ending at t from 31 consecutive endpoints. All logarithms are natural. Use rolling windows ending at t or earlier. Preserve P2 original values and identity-check them against independent reconstruction. Do not input an absolute log-price level as a new signal.

### Original block

```text
v      = max(population_sd(R30), 1e-8)
mu     = mean(x[t-30 : t])                       # excludes t
s      = max(population_sd(x[t-30 : t]), 1e-8)
T      = (x[t]-x[t-5])/(sqrt(5)*v)
Z      = (x[t]-mu)/s
Zprev  = (x[t-1]-mu)/s
J      = r[t]/v
I_rev  = 1{abs(Zprev)>=1 and Zprev*Z>0 and abs(Z)<abs(Zprev)}
R      = -Z*I_rev
D      = 1{T*Z>0}
h0     = [P_transform(log(v),abs(T),abs(Z)), I_rev, D]   # 5
Xbase  = [T,Z,J,R,h0...]                                 # 9
```

Use the inherited exact three-column P transform. `I_rev` is the old reversion indicator, unrelated to book imbalance. The model uses log **differences** and price-relative quantities. `log(v)` means log volatility.

### Eight extra price features U, in order

Use the same 30-minute window. Let `a=2/11` and `e10=sum((1-a)^j*x[t-j], j=0..29)/sum((1-a)^j, j=0..29)`. This is a normalized finite-window exponentially weighted log-price mean. Define `rms_k=sqrt(mean(r^2 over the last k returns))`.

| Column | Definition |
|---|---|
| u1, u2, u3 | `(x[t]−x[t-k])/(sqrt(k)*v)` for k=2,10,30 in that order |
| u4 | `(x[t]−e10)/v` |
| u5 | `log(max(rms_5,1e-8)/max(rms_30,1e-8))` |
| u6 | `sum(r*abs(r))/sum(r^2)` over R30, zero for zero denominator |
| u7 | `abs(sum(r))/sum(abs(r))` over R30, zero for zero denominator |
| u8 | `(x[t]−max(x[t-30] ... x[t]))/v` |

These capture multi-horizon motion, displacement, volatility change, signed variation, path efficiency and drawdown from the recent high. No instrument-specific optimization or discretionary indicator search.

### Eight L1 features L, in order

At an endpoint let bid and ask prices be pb and pa, and best BTC sizes qb and qa. Define `micro=(pa*qb+pb*qa)/(qb+qa)`. Use positive book quantities only.

| Column | Definition |
|---|---|
| l1 | `imb=(qb−qa)/(qb+qa)` |
| l2 | `abs(imb)` |
| l3 | `V=log(m*(qb+qa))`, top-level notional depth in USDT |
| l4 | `S=10000*(pa−pb)/m`, relative spread in basis points |
| l5 | `10000*(micro−m)/m`, signed microprice offset |
| l6 | `imb[t]−imb[t−1]` |
| l7 | `V[t]−V[t−1]` |
| l8 | `S[t]−S[t−1]` |

Here t−1 means the preceding minute. Check the identity l5 = 0.5 × S × imb within price precision. It is an interaction, not independent book evidence. These are top-of-book snapshots and changes. Do not describe them as event-level order flow or infer actual cancellations, executions or volume from them.

### Scaling and tests

Per fold, use **only common A-fit observed hits** to estimate population means and standard deviations. Match 3A scaling of the nine expert inputs. Keep the original h0 gate context unchanged. Fit U and L scalers on the same A-fit hits and use those identical frozen U and L transforms in expert and gate blocks wherever present. Standardize once, mapping training-constant columns to zero everywhere. Never normalize each split separately. Record scales, constants, nonfinite failures, training support, correlations, later drift and extremes. No tuning clips or removing columns after evaluation. Wholly absent quantities are a source failure, not a constant-column case.

The resulting ordered widths (expert, gate) are X0=(9,5), X1=(17,13), X2=(17,21), X3=(25,21). No additional calendar, position, forecast, expert prediction, barrier, outcome or availability indicator goes into a gate. Test the feature pipeline against hand calculations, chunk/month boundaries, future-only perturbations, constant prices, mirrored books, duplicate invalidation and a known missing previous-minute quote. Verify earlier inputs, masks and scores are invariant when data strictly after t change.

## 6. Learning and forecast contract

Use PyTorch CPU deterministic algorithms. For n rows and active widths d,g, input matrices have shapes [n,d] and [n,g]. Use the 3A training schedule and losses. No parameter tuning, refit on validation, class balancing, weighting by breakout, architecture search or averaging across seeds.

1. For each of B0, B1 and B3 train four independent d→8→1 MLPs with tanh hidden layers and sigmoid output probabilities. Use natural-prevalence mean binary cross-entropy with logits on A-fit observed hits only. Select each checkpoint separately on A-validation hits. No shared layers, forced roles or slot ranking. A bank contains `4*(8*(d+1)+9)` parameters.
2. Reload the selected checkpoints, set evaluation mode and disable expert gradients. Persist immutable, timestamp-keyed logits and probabilities P[n,4] for B, C and E. Use separate supervised keys. A gate never trains on A rows or in-sample predictions. Verify B1 is shared by X1 and X2 using the same underlying bytes. Recheck bank hashes after every gate fit.
3. For each condition, F has weights [0.25,0.25,0.25,0.25]. A has `softmax(Linear(g,4))` with 4(g+1) parameters. N has `softmax(Linear(8,4)(tanh(Linear(g,8)(h))))` with 8(g+1)+36 parameters. Use the expert axis for each row. Zero the final weights and biases of both learned gates, starting at uniform. Train A and N independently on B-fit observed hits. Select using B-validation mixture loss only. Optimize the negative log likelihood of the **mixture** given observed hit direction. For expert logits z and router logits a use the stable row loss below.

```text
p_j = sigmoid(z_j)
w   = softmax(a)
p   = sum_j w_j p_j
loss(y) = -logsumexp_j(log_softmax(a)_j + logsigmoid((2y-1)*z_j))
joint = [b*p, b*(1-p), 1-b]
```

All four experts participate. F uses the arithmetic probability mean. Check weights [n,4], p and b [n], joint [n,3], nonnegativity, row sums, finiteness and convex-hull bounds. With b=0 use [0,0,1] and abstain. No averaging of logits or weighted sum of separate expert training losses. Decisions use the calibrated inherited b and **raw** conditional p. The same b is shared within a cell across all conditions. One breakout stream makes this a directional information study. It does not test whether L1 improves breakout prediction.

4. Use the exact 3A deterministic generator mapping. Seed by the first eight SHA-256 bytes of the UTF-8 string `p3a|fold|seed|model|purpose|epoch` with substituted fields, unsigned big-endian modulo 2^63. Use E1–E4, A or N, init epoch 0 and one-based order epochs with AN for both gates' permutations. Preserve the archived constructor sequence, dtype conversion to double and independent generators. For wider models copy the **untrained** original initial weights on existing columns, biases, hidden and output layers. Append zero-initialized trainable columns for U and/or L. All active inputs may learn immediately once the corresponding gradients exist. Never copy a trained smaller model as initialization. Verify equality of all paired initial outputs, identical epoch permutations on matching row keys and gradients into extra columns on nondegenerate fixtures after the first steps. N's zero initial output weights imply zero hidden gradient on the first update. Report the extra parameters as a limitation of interpreting information gains.
5. Adam lr 0.001, betas (0.9,0.999), epsilon 1e-8, no weight decay, batch 512 including the final short batch, 300 epochs maximum, patience 20, minimum improvement 1e-7. Select first finite epoch and then only `validation_loss < best - 1e-7`. Stop after 20 non-improving epochs or at cap. Reject nonfinite states. Keep train and validation paths, gradient norms, update counts, learning state, saturation, cap hits and best and final epochs. No best-seed selection.
6. Apply the 3A/P2 scoring-only C method once per unique directional forecast F, A, N per condition and cell, sharing the F alias. Use the original zero-intercept positive slope, 1e-4 penalty, exact neutral ties and documented identity fallbacks. Report raw and adjusted E scoring separately. No adjusted direction enters eligibility, orders, hyperparameters or the principal outcome. Preserve the original b calibration.
7. For X0, reuse an earlier selected artifact only after exact identity of relevant training and validation rows, transforms, seeds, initialization, hyperparameters, dependency hashes and selected outputs is demonstrated. If common support differs, fit affected X0 components afresh in Phase 4A and invalidate their downstream gates as necessary. If only E is reduced, apply the common clock and replay the resulting paths. Keep original full-support parity checks separate. Require exact agreement on identical support and downstream discrete actions. If reuse is impractical, make a deterministic X0 replication within this workspace. Never count either strategy twice.

## 7. Replay and paired statistics

Use the verified historical state machine, independently for each unique year, seed, condition, gate and screen. Validate 3A native and 3C p20 references against full-precision sources on their original clocks, including 3D overlap for 2024–2025. Verify the original reference scope separately whenever the common mask changes. Reuse an annual reference account only with identical input scores, clock, guard, engine, state, events and economics. No filtering a prior ledger to approximate a changed policy.

- Start flat at wealth 1 each E year. Mark inventory, process due fills, risk triggers and scheduled decisions in the verified order. Require `t+600200 < E_end` in ms. Native uses that fold/seed's exact stored training hit prevalence. The p20 threshold is exactly 0.20 probability, not a percentile. At a permitted common minute, require b at least the threshold. Call long for p ≥ 0.55 and short for p ≤ 0.45, otherwise abstain. Record the assumed-flat signal even if blocked. Only flat and clear may submit. No same-tick re-entry, direct reversal, resizing, overlapping inventory or pyramiding.
- Enter at t+100 ms at the midpoint or cancel if unavailable. Signed quantity is side × entry wealth / entry price. Lock ±0.5% inclusive fill-relative barriers, monitor the following 6,000 100 ms slots and prioritize a final-slot hit over expiry. Exit one slot after the trigger at the actual midpoint. Preserve exact decimal fallback, overshoot, gap-hold, delayed exit, first-valid-recovery and unmarked exposure rules. Classify labels, trigger types, execution and realized gains separately.
- No transaction costs, funding, spread deductions or added slippage. Synthetic symmetric shorts at gross midpoint. No claim of executable net profitability. Retain all idle days and adverse outcomes. Recover missing UTC midnight equity only from proven flat cash. Never synthesize a quote, drop a difficult day, silently substitute a zero return for a held gap or look past the calendar limit. Investigate discrepancies, unverified held marks, nonpositive wealth or unresolved final inventory before a complete scientific claim.
- Reconcile ledger, mark-to-market, daily changes, state, fees equal to zero, turnover, intraday extrema and terminal equity independently. Require exact discrete identities, 1e-12 absolute mixture arithmetic and 2e-10 absolute economic reconstruction tolerance. Investigate even smaller floating differences that change actions. A possible optimization is one shared scan of exogenous quote paths with independent account state. Require parity against the reference replay and ban future-derived eligibility.

### Counts and keys

Enforce the Cartesian product of keys, not just totals. One cell is a fold and seed. Include 2023 because 4A uses the 3A calendar and has no preceding-year entry-value fit. The full linked results span 2023–2025. Show the 2024–2025 slice separately as descriptive context for 3D, computed from the correct annual data. Never claim these slices are additional independent tests.

| Required item | Per cell | All nine cells |
|---|---:|---:|
| Bank identities B0, B1, B3 | 3 | 27 |
| Selected expert slot records | 12 | 108 |
| Learned gate records, four conditions × A/N | 8 | 72 |
| Unique aggregate-direction scoring calibration records | 11 | 99 |
| Logical annual accounts | 24 | 216 |
| Canonical annual accounts | 22 | 198 |
| Verified X2-F annual aliases | 2 | 18 |

With full X0 reuse, 36 expert and 18 gate records are inherited, leaving 72 new expert and 54 new gate fits. Up to 54 X0 annual controls can be reused if identical, leaving 144 new canonical paths. Otherwise refit or replay the affected keys and declare the exact breakdown. Do not equate tasks with fresh work. Pilot accounts never count. Only X2-F is a structural alias. Other coincidentally identical paths retain their own keys and checks.

There are **66 canonical linked seed/policy accounts**, 72 with aliases, on **1,096 UTC dates**. Store 72,336 canonical daily rows, 78,912 if expanded to include the 6,576 alias rows. Require a bijective expansion from the canonical keys and the alias mapping. Never use an alias as independent evidence.

### Primary metrics

For every year, linked period, seed and policy report the four registered metrics and the equal-weight mean and sample SD of the three seed metrics.

1. Gross compounded return = product of (1 + UTC daily return) minus 1.
2. Annualized Sharpe = sqrt(365) × mean daily return / sample SD of daily returns, zero risk-free rate.
3. Maximum drawdown = maximum positive loss from the running peak on the valid fine-grid equity path. Include initial equity and carry scaled wealth and peaks across years. Also label daily-close drawdown separately.
4. Turnover = sum of absolute changes in position states −1, 0, +1. One completed round trip contributes two.

Scale and chain annual equity paths for each seed. Never average annual Sharpes to get linked Sharpe or average forecasts across seeds. Retain annual minimum, maximum, terminal wealth and within-year fine-grid drawdown for independent reconstruction.

### Contrast registry

Write exact coefficient vectors before fitting. At each screen separately use subscript i for Xi, N_i/A_i/F_i for the corresponding linked Sharpe and D_i=N_i−A_i. Expand aliases before reducing coefficients to canonical keys. Verify signs and uniqueness.

| Per-screen family | Count |
|---|---:|
| D_i and N_i−F_i for i in 0,1,2,3 | 8 |
| N_j−N_i, A_j−A_i and F_j−F_i for steps (0,1), (1,2), (2,3), excluding the deterministic F2−F1 | 8 |
| D1−D0, D2−D1, D3−D2 | 3 |
| N3−N1, A3−A1, D3−D1 | 3 |
| Total per screen | 22 |

This yields **44 distinct linked Sharpe contrasts and 132 interval records**. The only primary is D2−D1 under p20 with seven-day blocks. Show annual, seed and leave-one-year-out point estimates and component metrics for each contrast. The remaining contrasts and sensitivity intervals are exploratory. Explain that F3−F2 already measures F3−F1.

Port the paired 3C moving-block bootstrap. For each width L in 7, 3, 14 reset `numpy.random.default_rng(20261219)`. Generate 5,000 draws in 50 batches of 100. In each batch and year in chronological order draw nonwrapping starts with `rng.integers(0,n-L+1,size=(100,ceil(n/L)))`, expand to L-day sequences and truncate to n dates. Preserve year lengths 365, 366, 365. Apply exactly the same sampled dates to all seeds, conditions, screens and arms within a draw. Recompute linked Sharpe per seed, then the contrast, then the mean across the three seeds. Report empirical linear 2.5% and 97.5% quantiles, defined and undefined draw counts.

Zero-variance or invalid Sharpe remains undefined. If any required term with nonzero coefficient is undefined, that paired point or draw is undefined. No dropping a seed, zero substitution or redraws. Keep all records with nullable values. Label finite-only intervals conditional and withhold directional claims where inference is unreliable. These are pointwise exploratory intervals conditional on trained paths. No refitting in draws, independence claim for seeds, or selection of a winning configuration from multiple comparisons.

## 8. Required diagnostics

Generate from actual keyed observations. Keep exact counts, denominators, mask identifiers, units and clear missing values. Report yearly and linked outcomes and seed dispersion. Avoid aggregate totals that double-count X2-F or duplicate expert banks.

- **Inputs and support.** Monthly extraction, stale/invalid/duplicate counts, overlap and purge waterfall, join failures, time coverage and gaps. Feature dictionary, scaling, missingness, quantiles, outliers, drift by year, constant columns and redundancy. Confirm identical row hashes across treatments at every stage. Report the small B validation hit counts rather than assuming gates are well identified.
- **Prediction.** On observed outcomes score the shared breakout and three-class joint forecasts. On observed hits score conditional direction for each aggregator and individual expert. Show log loss, Brier score, calibration/reliability with fixed ten equal-width probability bins and support, accuracy, precision, recall and F1 with explicit positive class, threshold 0.5 and deterministic tie handling. For breakout report additional confusion counts at native and p20. Directional scores use upper-first as positive. Show conditional scores on all hits and those passing each breakout screen. Preserve undefined rates. Distinguish E scoring from actual fills and C-adjusted scores from traded raw p.
- **Experts and gates.** Compare pairwise forecast and residual correlations, directional disagreement, neutral ties, dispersion and individual predictive loss. Show average and distribution of weights, entropy, effective expert count exp(entropy), deviation from uniform, concentration and change across contexts. Compare N vs A within each bank, and X2 vs X1 for N and A on B1. Attribute shifts to inputs or a changed bank only where identified. Keep previous individual-strategy results labelled separately. No claim of beating individually traded experts without corresponding identical-clock evidence.
- **Decisions.** Count common eligibility, breakout passes, directional submissions if flat, trade versus skip, opposite directions, actual availability, blocked calls, orders, cancellations, fills, long/short/flat time, turnover, holding times, hit/timeout/gap exits and realized gross P&L. Separate differences while both accounts can enter from downstream differences after their holdings diverge. For each screen match exact entry time and side for X1-N vs X2-N, X1-A vs X2-A, X2-N vs X2-A, X3-N vs X3-A and X3-N vs X2-N. Report common, opposite, unique and replacement entries. Show timeout and barrier contributions to log wealth, separately from any Sharpe calculation.
- **Interpretation.** Look for gains in F as evidence of improved directional information without routing. Examine whether L1 changes the gate enough to change decisions, whether changed calls help, whether a finding depends on 2025, and whether turnover or exposure also changed. Under a fixed b, the unconditional number of breakout passes on a common screen must be identical across conditions. The number of actual fills can differ. The frequency of trades is not an independent census of breakouts. Do not assume observed time variation proves an HMM will help.

## 9. Execute without a second launch request

**Own the full run.** Build a connected pipeline using the existing working components. Begin with the resource guard, source and L1 audit, then one vertical path through features, fitting, replay, evaluation, packaging and publication dry-run using fixtures. Extend through the complete registered matrix. Do not spend a turn merely reading, creating a directory or issuing a plan. Reuse 3D's runner structure and proven stage checks. No extra sign-off is needed between steps. Keep the supervised job independent of the interactive terminal.

1. **Preflight and design.** Persist a guarded, resumable extraction plan. Use genuine data for provenance checks, coverage and bounded reference verification. Implement all stages and run an end-to-end synthetic rehearsal before expensive fits. Freeze `DESIGN_FROZEN.json`, `CODE_MANIFEST.json` and the machine-readable registry with protocol digest, upstream identities, ordered feature definitions, geometry, masks, support hashes, labels, splits, seed map, loss, budgets, policy and contrast keys, tolerances, solver, engine, expected deliverables and software versions **before the first real 4A fit**. No comparative E inspection or tuning. Record historical knowledge of 3A–3D. A completed guarded preflight may run under the same supervisor that continues automatically after freeze.
2. **Tests.** Exercise input shapes, equality boundaries at ±0.5%, guard and conditional cutoffs, censoring, gaps, cancellation, timeout priority, blocked calls, no direct reversal, no same-tick re-entry, missing UTC marks, turnover and chained peaks. Test safe I/O boundaries with synthetic sentinels. Check timestamps, standardization isolation, no expert updates on B, no C or E leakage, nonzero extra-column gradients, loss against an independent formula, frozen hashes, identical B1/F aliases and deterministic seeds. Test `P=[0.8,0.6,0.4,0.2]`, `w=[0.50,0.25,0.15,0.10]`, `b=0.4` giving p=0.63 and joint [0.252,0.148,0.600]. Include b=0, duplicate experts, neutral gates, permuted paired weights, missing or corrupted keys and undefined Sharpe. Test a known paired-bootstrap fixture, tampered archive, stale lock, guard pauses and Git blob verification on different-length files. Fixture outputs must carry a synthetic namespace, never a production receipt.
3. **Integrated real pilot.** Use fold 1, seed 42, actual A/B/C windows, all four conditions and the first seven complete UTC days of 2023 for replay. Use the actual year-end guard. Continue as needed until a common flat, no-pending boundary, without inventing a liquidation. Where a boundary is mid-day, check only complete UTC days as daily rows. Run all 22 canonical pilot paths and verify the two aliases. Compare X0 to legacy on identical support and separately validate original support parity. Independently recompute feature snapshots, gate weights, probabilities, threshold decisions, a nonzero-fill path and economic accounting. Trace the first X1/X2 disagreement if one exists. Agreement, sparse trades or negative performance never fail a scientifically valid pilot.
4. **Recovery test.** Force controlled interruptions on isolated Phase 4A pilot copies during L1 chunk extraction, an expanded expert fit, a neural gate fit and an account replay. Restore and compare against uninterrupted reference hashes, steps, selected weights, forecasts, events, daily records and economics. Reject stale dependencies and corrupt receipts. Never signal other jobs or experiment on an actual live service.
5. **Production.** Bind the passing pilot and frozen design in `CONFIG_FROZEN.json`. Automatically proceed with all nine cells. Seal each selected model, ordered scaler, forecast stream and replay input hash before the dependent replays. A pilot fit may be reused only when it is a complete, verified identical production fit under the same frozen design. Do not count pilot replays. Persist full daily and yearly state and check every account before evaluation. Continue automatically through diagnostics, paired inference, thesis build, independent archive validation and final publication.
6. **Persistence.** Use one durable supervisor such as a dedicated detached tmux session or appropriate user service. Capture real PID, worker PID, start identities, exact interpreter and stable resume command. Make stages idempotent and content-addressed. Atomic writes with flush, fsync, rename and receipt last. Checkpoint extraction chunks, model, optimizer, RNG states, epoch/permutation cursor, patience, selected and latest state, input keys, replay inventory, pending orders, barriers, cash, peak, gap state, daily progress and committed offsets. A short uncommitted replay may restart deterministically if demonstrated safe. Never rerun verified work to fix a report or publication. Preserve failed artifacts privately and repair genuine code errors with a dated amendment, old/new hashes, affected dependency set and revalidation. No retrospective change to the design or definition of success.
7. **Keep the user informed.** Once running, provide the real absolute directory, supervisor and worker identifiers, health evidence and tested monitoring commands. Measure scan rate, model fit times, replay throughput, peak RSS, free space and ETA by stage including pause assumptions. Update the estimate as measurements accumulate. Monitor through all terminal checks. Do not present a PID, time estimate or successful launch as a result. If the chat ends unexpectedly, the autonomous supervisor must still handle the remaining stages. On return authenticate status and continue. If an actual blocker survives reasonable repair attempts, name the failed invariant, last good receipt, remaining work and precise retry command. Do not fabricate a pass or ask for routine relaunch permission.

Provide these working interfaces from the actual run directory. Implement and test them. Use `resume` as a safe start-or-resume command that refuses duplicate ownership. Status and inspection are read-only. Report, archive and publish operate on verified upstream outputs and must never implicitly launch new training.

```bash
bash phase4a_runner/launch.sh status
tail -F logs/progress.log
tail -F logs/health.jsonl
bash phase4a_runner/launch.sh resume
bash phase4a_runner/launch.sh verify
bash phase4a_runner/launch.sh report
bash phase4a_runner/launch.sh archive
bash phase4a_runner/launch.sh publish
bash phase4a_runner/launch.sh inspect --year 2024 --seed 42 --condition X2 --arm N --screen p20 --event entry --last 10
bash phase4a_runner/launch.sh inspect --year 2024 --seed 42 --condition X2 --arm N --screen p20 --compare X1 --event disagreement --last 10
```

Also support UTC origin lookup, blocked, skipped, exit and unavailable rows. Display timestamp, field names, raw and transformed features, source age and validity, b, all expert p and w, aggregate p, joint outcomes, thresholds, predecision portfolio state, reason, order, fill and comparison. Place future outcomes and exit results in a separate clearly labelled section. An unavailable timestamp must never be silently replaced.

## 10. Review and thesis package

Keep all full-precision local records, training histories, selected checkpoints, input provenance, private feature streams, ledgers, daily returns, logs and receipts. Build the following from machine-readable outputs. Avoid retyping metrics.

- `review/REPORT.md` including an advisor summary, primary interaction and both simple effects, four metrics for every policy, support, annual and seed sensitivity, training, calibration, gating diagnostics, entries, timeout effects, limitations and recommendations. Explicitly separate directional feature gains from nonlinear allocation gains. Give an evidence-based recommendation for a later HMM study without running it.
- `review/results_section.tex`, native LaTeX equations and tables, `review/standalone.tex`, compiled `review/standalone.pdf`, all referenced figures, plotting scripts, sources and bibliography as needed. Define all notation, captions, denominators, gross assumptions, uncertainty and prior inspection. Include the experimental diagram and timeline. Render and check legibility, overflow, missing references and clipping. Do not edit the existing thesis.
- `review/tables/`, `review/figures/`, `review/REPRODUCE.md`, feature dictionary, count ledger, formula registry, environment and offline verifier. Show coverage, price and L1 drift, reliable support indicators, expert correlations, gate weights and decision disagreement, calibration, turnover/exposure, wealth and drawdown, annual metrics and a paired-interval forest plot highlighting the primary comparison. Show adverse years and undefined values.
- `phase4a_feature_expansion_review_small.zip` at the run root, target **under 10 MiB**. Include redacted protocol/configuration, compact source, tests and verification summaries, aggregate results and diagnostics, figure code, LaTeX and compiled PDF, offline verifier, lossless compressed matrix of canonical daily returns plus UTC dates, keys, validity and aliases, annual extrema, fine drawdowns, terminal values, turnover and aggregate reconciliation inputs. Omit raw books, per-origin features and forecasts, individual trades, checkpoints, live information, private paths, operational logs and credentials. This ZIP stays local for the user to upload privately. Optimize compression before sacrificing verification evidence. Document any size exception.
- Add sorted internal `MANIFEST.json` with member sizes and SHA-256 excluding itself. Validate unique safe paths, no links, CRC, exact membership and hashes. Extract into a clean directory, disconnect from the workspace and network, and use independent arithmetic to reconstruct all annual and linked economics, the alias mapping, all 44 contrasts, all 132 bootstrap records and report figures from the packed numeric inputs. Rebuild the LaTeX. Document limits of compact verification, including inability to reconstruct historical L1, fills or checkpoint predictions without local data. Record a separate `ARCHIVE_VERIFIED.json` with path, size, hash, member count and actual checks. Never edit a verified ZIP in place.

## 11. Scoped GitHub publication

The user's accompanying message authorizes the reviewed sanitized exports only, via HTTPS to `https://github.com/vertico-defi/btc-regime-moe.git` branch `main`. Read the current repository `AGENTS.md` and `thesis/publication/README.md`. Use a separate clean checkout at the current main. Preserve dirty worktrees and unrelated commits. No initialization of Git in TradingUni, changes to workflows, visibility or credentials, force push, broad staging, ignore-rule bypass or unrelated edits.

1. Publish three coherent milestones under `thesis/gate_hierarchical_moe/phase4a/<run_id>/` with stage IDs `implementation`, `pilot`, `final_results`. Explicitly label the first two incomplete. Prepare immutable reviewed snapshots so queued milestones can be published in order. Include sanitized protocol, source, tests, registry, runbook, aggregate verification counts, aggregate results, intervals, report, thesis LaTeX and figure source. Use approved text formats. Provide `EXPORT_MANIFEST.json` with logical source IDs, source and export hashes, sanitization and exclusions. Count the manifest separately.
2. Exclude all private datasets, raw or timestamped market information, daily or individual account records, per-origin tables, checkpoints, binary figures, PDFs, ZIPs, operational logs, proprietary paths and secrets. Review staged content including embedded data, test fixtures and plots. No tokens in logs or source. Generate a JSON array of exact approved checkout-relative paths and run the documented publisher using absolute path arguments from the isolated checkout.

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 4A feature expansion milestone"
```

3. Fetch main, verify each actual commit, parent, exact scoped diff, expected files and remote contents. Independently check every exported Git object using `git hash-object --stdin` on that file's own bytes and SHA-256 on fetched content. Check the manifest itself. Avoid the Phase 3C stale-length defect. Distinguish current head from a verified ancestor if main advances. Record verified URLs, counts and exclusions locally.
4. Publication is independent of scientific execution. On failure retain snapshots, allowlists, local commits and the actual reason. Retry with bounded backoff using the documented safe workflow. If main advances, recover only owned files in an isolated clean checkout. Never repeat verified science for Git. If offline or blocked continue science and archive work, report pending items and give a publication-only retry.

## 12. Acceptance and final response

Write independently checked, content-addressed receipts. Verify prerequisite files from disk rather than trusting a stage flag. Do not create self-referential hashes.

| Receipt | Required evidence |
|---|---|
| `SCIENCE_COMPLETE.json` | Validated sources, masks, design, tests, pilot, recovery, nine forecast cells, 27 banks, 108 selected expert records, 72 learned gates, 99 calibration records, verified new/reused split, 198 canonical annual accounts plus 18 aliases, 66 canonical linked paths, 72,336 canonical daily rows, 44 contrasts, 132 intervals, diagnostics and compiled report |
| `ARCHIVE_VERIFIED.json` | Final ZIP digest, safe extraction, independent recomputation, LaTeX rebuild and limitations |
| `GITHUB_VERIFIED.json` | All three milestone commits on main, reviewed paths and fetched export bytes verified |
| `PHASE4A_COMPLETE.json` | Binds SHA-256 of all three validated receipts with final guard evidence and no unresolved integrity failures |

Only report `PHASE4A_COMPLETE` after all of the above pass. If only publication remains, use `SCIENCE_COMPLETE_PUBLICATION_PENDING` with archive evidence and publication recovery instructions. Otherwise state the actual stage, evidence, and remaining work. Never issue completion from a synthetic test, a process exit, an unchecked path count or a promise of future execution.

The final reply must give the primary numerical result and paired interval, component effects on N and A, both screens, annual sensitivity, all four metrics for every configuration, information and gate diagnostics, support losses, verification counts, measured runtime and protective pauses, operational metadata with its limits, exact paths to report/LaTeX/PDF/receipts, absolute ZIP path with bytes and SHA-256, verified remote URLs, and tested commands for inspection and recovery. Leave earlier experiments, live policies and the reserved period untouched. **Stop after Phase 4A.**
