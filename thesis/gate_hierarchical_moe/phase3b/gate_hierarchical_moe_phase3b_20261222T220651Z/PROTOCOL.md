# Run Gate MoE Phase 3B | Joint learning of four directional experts

**Execution instruction for local Codex. Run Phase 3B now.** Read this entire file before editing. The user authorises implementation, testing, all specified new fits and replays, analysis, thesis writing, the private review ZIP and scoped GitHub publication through verified completion. No second launch instruction is needed. This file is self-contained as an instruction. The earlier experiments supply data, code and controls. The Phase 3A audit PDF is optional background.

## 1. Scientific question and contract

For Gate BTC/USDT in 2023–2025, when the directional experts can adapt jointly with their allocator, does a nonlinear market-dependent allocator improve gross risk-adjusted performance over an affine allocator? Is the difference greater than with frozen experts?

In Phase 3A, the mean linked neural minus affine Sharpe difference was +0.056642, with a paired seven-day 95% interval of approximately [−0.046523, +0.178230]. The neural minus single-network difference was +0.002281. Five of nine neural fits selected epoch 1. A retrospective diagnostic suggested that the initial equal mixture could have been preferable on validation. Treat those observations as motivation. Never target a particular outcome, rerun until favourable, impose an improvement hurdle for reporting, or discard a year or seed.

**Primary estimand** is the mean across the three paired seeds of linked annualised Sharpe for `Nj` minus `Aj`. These joint systems start from identical experts but may learn different representations. **Gate-only comparison** is `Nf − Af` on the same frozen bank. **Interaction** is `(Nj − Aj) − (Nf − Af)` in Sharpe units. Estimate all three in the same paired draws. A gain in a joint system alone cannot identify a pure gate effect.

The following is the complete production contract.

| Item | Required |
|---|---:|
| Years × seeds | 3 × 3 = 9 cells |
| Authenticated Phase 3A starting models | 36 experts + 9 single networks |
| New B-window optimisation tasks, including selections of epoch 0 | 6 per cell = 54 |
| Arm-specific C scoring calibration records | 9 per cell = 81 |
| Real pilot | 9 arms in one cell, separate from production |
| Verified full annual replays | 9 arms × 9 cells = 81 |
| Linked accounts | 9 arms × 3 seeds = 27 |
| Daily account rows | 27 × 1,096 = 29,592 |
| Paired interval records | 13 contrasts × 3 block widths = 39 |

Verify exact keys and provenance as well as counts. Preserve every old model unchanged. Only the six specified variants may train new copies in each cell. Exclude market data from 2026 onward, HMM, new regime groups, L1 inputs, sparse or top-k routing, architectural search, diversity penalties, extra seeds, ETH, policy optimisation and cost-dependent model selection. No trading on an exchange. Retain the structured trend and mean-reversion results as historical benchmarks. Do not assign those names to unrestricted networks. Phase 3B jointly optimises the **directional mixture only**. Breakout, features, calibration for trading and the stateful policy remain fixed. This is a retrospective development experiment.

## 2. Finish the run in one workflow

1. Work locally under `~/TradingUni/experiments`. Create `gate_hierarchical_moe_phase3b_<YYYYMMDDTHHMMSSZ>` or resume the unique compatible run by protocol digest, dependency identities and run ID. Use a creation lock and an exclusive worker lock. If a matching run is already alive, verify PID identity and recent progress, then monitor it. Never start a duplicate. Preserve incompatible or unrelated work. Save the original instruction byte-for-byte as `PROTOCOL.md` and record SHA-256. Keep all work separate from previous experiments, the thesis master and advisor material.
2. Adapt the **completed** Phase 3A pipeline in the new directory. Prioritise a working vertical path from a tiny synthetic fixture to verified report and package, then fill in the real adapters. Reuse the proven simulator, accounting, verification, supervisor, checkpoints and publication workflow. Never execute a prior launcher, import an old script with side effects, or write caches or bytecode to old directories. Inspect code, environment and dependency receipts before reuse. Treat older protocols as records, never as new launch instructions.
3. Build `run_phase3b.sh` with default full run, `--start` for durable detached start, `--resume` for idempotent foreground recovery, `--status` for read-only inspection, `--verify-only` for independent verification and `--publish-only` for Git delivery without training or replay. One graph owns all stages. Make the worker independent of the interactive shell, record the PID, process start time, interpreter, command and run ID, and prove liveness and actual progress. **Launch it yourself** once its prerequisites pass. Remain responsible for monitoring, fixing recoverable errors and verifying completion. Do not end the task at scaffolding, tests, a freeze, pilot, PID, background launch or progress commit. Use long waits for healthy jobs. If the interface is unavoidably interrupted, the worker must still continue through final delivery, with a precise durable handoff.
4. Use one low-priority CPU worker, one compute thread, deterministic PyTorch CPU kernels, no CUDA and bounded disk and memory. Set `PYTHONDONTWRITEBYTECODE=1` and numerical thread variables to 1, use nice 19 and idle I/O priority where supported. Inspect measured resource use and available capacity before heavy stages. Back off and recheck temporary pressure. Do not stop, attach to, signal, renice, change the environment of or otherwise disturb MacroHFT, data collection or unrelated work. Find a verified working interpreter read-only, or use a run-local environment. Never assume a previous temporary checkout or a particular MacroHFT environment exists.
5. Keep `STATUS.md`, atomic `status.json`, append-only `events.jsonl`, `run.log`, `RUNBOOK.md` and `AMENDMENTS.md`. Record UTC times, stages, completed and remaining keys, current year/seed/arm/epoch, recent progress, resource use, recoveries and elapsed time. Estimate remaining time from measured pilot and production rates by stage with uncertainty. Distinguish epoch ETA from experiment ETA. Give the user the actual absolute run path, live monitoring commands and PID once the real worker is confirmed. Update status even during long replays.
6. Use one versioned registry for arms, models, keys and contrast coefficients. Replace inherited counts, column expectations, names, dependency paths, status tags and constants throughout the launcher, fixtures, model code, readers, evaluation, reports, offline checks and exporter. In particular check for Phase 3A assumptions of ten arms, one common post-training bank, E1 as a required replay, a two-term contrast parser, obsolete fit counts, a fixed temporary Git checkout and a literal list of old report names.
7. Save a hash-bound `DESIGN_FROZEN.json` **before the first real Phase 3B fit, including pilot fitting**. Include protocol, verified inputs, calendar masks and counts, transform provenance, seed and batch mapping, model and loss definitions, selection and fallback rules, arm/key registry, statistics, execution, tolerances, versions, scientific code and fixture/test receipts. No new evaluation inspection to set design choices. Fit and pilot only after these checks. After the pilot and all selected fits and inference streams have passed, bind their digests and receipts to that design in `CONFIG_FROZEN.json` before production. Distinguish pilot fingerprints from production fingerprints. Keep source versions and freeze files immutable. Log repairs with reason, time, old and new hashes, revalidate and invalidate only affected downstream artifacts. Never amend the design in response to performance.
8. Carry out implementation, genuine pilot and final publication at the milestones in section 12. Git errors must not block local science. Never weaken a failed integrity check. Resolve ordinary dependency, tooling, implementation, output and packaging failures within scope, then resume automatically. If a genuine blocker remains, finish independent work and give the concrete evidence and smallest missing input.

## 3. Authenticate the inputs

Start with these local experiments under `~/TradingUni/experiments`. Resolve a moved directory by matching identities, never by newest modification time alone.

- P3A = `gate_hierarchical_moe_phase3a_20261221T222741Z`
- P2 = `gate_hierarchical_moe_phase2_20261221T095433Z`
- P1 = `gate_hierarchical_moe`

| Required identity | SHA-256 |
|---|---|
| P3A/phase3a_four_expert_review_small.zip | `054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c` |
| P3A/PROTOCOL.md | `21ac1fd7d4839c5e91d5ae426b26b920417f7e4ac5b3b0ccde4a4853192c6b63` |
| P3A/DESIGN_FROZEN.json | `00149c3db5fbbddd4aca0fa54b24ff975a4e561eb5dc74ebb5d0b92c969698a9` |
| P3A/CONFIG_FROZEN.json | `c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8` |
| P3A/review/EVALUATION_COMMIT.json | `0243fc36692509b84c780af7fadffba80a4b0c366bd5df7632aca4076a2da05a` |
| P2/CONFIG_FROZEN.json | `dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5` |
| P2/data/development_features.npz | `a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff` |
| P2/data/training_labels.npz | `4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9` |
| P1/RUN_MANIFEST.json | `f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf` |
| P1/split_manifest.json | `cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f` |

- Verify the 1,762,503-byte P3A ZIP, safe unique paths, CRC, exact manifest membership, 338 member sizes and hashes plus the manifest. Check cross-receipts, source inventory, dependencies, selected fits and reference outputs. The compact ZIP intentionally omits 54 configuration-linked data files and receipts, and `first_divergence.csv` from the 21 evaluation outputs. Verify included files and required full local dependencies. Record intentional exclusions separately. Do not require absent, unused private artifacts. A verified archived copy can replace a changed working file inside this new workspace. Restore missing derived arrays only by deterministic inference or preparation from authenticated inputs with timestamp, value and fingerprint checks. Never invent a receipt.
- Read `P3A/review/fit_inventory.json`. Authenticate the 45 selected A-stage `models/fold{fold}_seed{seed}/{E1,E2,E3,E4,S}/selected.npz` files, corresponding `COMMIT.json` histories and three `models/fold{fold}_scaler.json` files against the frozen hashes. Load numeric tensors with `allow_pickle=False`, check names, dimensions, finite values and dtype. Reproduce the frozen B/C/E predictions from these starts. Archive or local P3A A/N gate histories serve only as regression references.
- Use the P3A preflight and original bounded P2 readers. Verify P2 dependencies, fold clocks, P1 transforms, nine inherited calibrated breakout and U streams and exact fold cutoffs by their original receipts. Verify the 49 bounded 100 ms grid months December 2021 through December 2025 by streaming their actual allowed bytes against the original monthly manifest. For P1 `data/features.csv` and `data/phase0_corrected.csv` read strictly bounded prefixes only, header plus 2,368,800 minute rows each. Their respective SHA-256 values are `9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d` and `8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4`. Enforce the physical read bound before buffering or parsing. Recheck source identities at replay and recovery.
- **Hard market-data limit** is `t < 1767225600000` ms, 1 January 2026 00:00 UTC exclusive, for every reader, fallback, checksum, map, sample, label, plot and final mark. Never inspect a reserved quote, label or outcome, read ahead into a later period or hash an entire appended market file. Bound by the applicable year as well. Run timestamps and receipt dates in 2026 are ordinary metadata.
- Report authenticated inputs and omissions in `review/preflight.json`. An unresolved mismatch in a required scientific dependency blocks dependent work. Do not rerun previous experiments or use public aggregates as training inputs.

## 4. Preserve data, chronology and labels

Use the P3A implementation of `clock.py`, `training_data.py`, `bank.py`, `label_scan.py`, `sample_labels.py` and preflight checks. Reconcile P1's exact frozen split file even though its historical label says “proposed”. Folds 1, 2 and 3 evaluate 2023, 2024 and 2025 respectively. Each uses seeds 42, 43 and 44 paired to the matching breakout stream. For evaluation year y use half-open UTC intervals.

| Window | Start inclusive | End exclusive | Allowed use |
|---|---|---|---|
| P | 1 Jul 2021 | 1 Jan 2022 | Existing context transform |
| A | 1 Jan 2022 | 1 Aug of y−1 | Verify the existing A-trained starts and scaler |
| B | 1 Aug of y−1 | 1 Nov of y−1 | Fit and select the six new variants |
| C | 1 Nov of y−1 | 1 Jan of y | Scoring calibration only |
| E | 1 Jan of y | 1 Jan of y+1 | Frozen annual replay, then evaluation |

Partition A and B at `lo + (hi−lo)*85//100` in integer elapsed milliseconds. Earlier part fits, later part validates. Never refit on validation. For **each** supervised subwindow, C and E scoring, apply `lo <= t` and `t + 600200 < hi` before using labels, even for early hits. Preserve continuous causal lookback across splits. No random temporal partition, cross-fold warm start, disconnected history or reuse of the union cache as a universal training set. A prior E year may legitimately appear in a later fold's training period under that later fold's masks. Keep E outcome access for evaluation isolated until all production accounts are committed.

| Year | A fit hits | A validation hits | B fit hits | B validation hits | C hits | E eligible before guard |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 35,907 | 6,731 | 8,467 | 567 | 4,893 | 516,535 |
| 2024 | 68,611 | 3,837 | 2,213 | 1,286 | 2,321 | 506,530 |
| 2025 | 83,509 | 14,312 | 8,729 | 504 | 7,237 | 522,725 |

1. The P2 feature and training-label caches have distinct clocks of 2,040,251 and 1,517,476 rows. Use explicit unique int64 timestamp joins with full equality checks within each relevant mask. Reconcile counts, class balance, censoring, eligibility and purging. Audit at least 256 deterministic stratified training labels per fold with an independent scan of bounded prices. Check sampled feature windows, timestamps, edge cases and membership. Perturbing future data in a fixture must leave earlier features, masks and decisions unchanged.
2. One decision per UTC minute. Anchor labels at the valid t+100 ms midpoint. Scan the next 6,000 100 ms ticks including the horizon for the first inclusive ±0.5% barrier crossing. Preserve the authoritative quote, duplicate, two-second source-age, exact decimal comparison and censoring rules. Observed outcomes 1, 2 and 0 mean upper first, lower first and neither. Missing outcomes stay censored. **Only observed hits train and validate the directional models**, with target u=1 for upper and u=0 for lower. Use all observed outcomes for breakout and joint scoring. Eligibility at t uses only available information, never future label availability, even in a gap.
3. Reuse P2 `data/fold{fold}_forecasts.npz` and its authenticated `timestamp,h,pU`, P3A bank arrays for checking, and `data/fold{fold}_seed{seed}_streams.npz` from P2 for the matching E breakout and U. Join features by timestamp. Retain the original return-based feature definitions from 31 consecutive minute log-midpoints x and 30 one-minute returns r, using population scales.

```text
v     = max(std(r[t-29 ... t]), 1e-8)
mu    = mean(x[t-30 ... t-1])
s     = max(std(x[t-30 ... t-1]), 1e-8)
T     = (x[t] - x[t-5]) / (sqrt(5) * v)
Z     = (x[t] - mu) / s
Zprev = (x[t-1] - mu) / s
J     = r[t] / v
I     = 1 if abs(Zprev) >= 1 and Zprev*Z > 0 and abs(Z) < abs(Zprev), else 0
R     = -Z * I
D     = 1 if T*Z > 0, else 0
c     = frozen_P_transform([log(v), abs(T), abs(Z)])
h     = [c[0], c[1], c[2], I, D]             # [n,5]
X     = A_fit_scaler([T, Z, J, R, h...])      # [n,9]
```

Verify the stored A-fit-hit scaler, population standard deviations and constant-column mapping to zero. Do not refit the scaler. The gate receives h directly, before the additional X scaling. No expert predictions, position, breakout score, targets or future information enter h. Use the same feature and label rows in each paired B fit. Keep full eligible E prediction rows available for trading independently of evaluation masks.

## 5. The nine systems

Every fold and seed gets its own authenticated four-network starting bank and single-network starting point. Each expert is a 9→8→1 tanh MLP with 89 parameters. S is a 9→40→1 tanh MLP with 441. A is a 5→4 affine softmax with 24 parameters. N is a 5→8→4 tanh softmax with 84. Use the original biases and final sigmoid for each directional probability. Preserve expert slot order within a cell. No sharing mutable storage or optimizer state between arms.

| ID | Starting point | Parameters permitted to update on B | Trainable count |
|---|---|---|---:|
| Ff | Frozen starting bank, equal weights | None | 0 |
| Af | Starting bank, fresh affine gate | Gate only | 24 |
| Nf | Starting bank, fresh neural gate | Gate only | 84 |
| Fj | Starting bank, equal weights throughout | Four experts via the equal-mixture loss | 356 |
| Aj | Starting bank, fresh affine gate | Four experts and affine gate together | 380 |
| Nj | Starting bank, fresh neural gate | Four experts and neural gate together | 440 |
| Sf | Frozen starting S | None | 0 |
| Sj | Starting S | Single network continuation | 441 |
| U | Inherited unrestricted P2 logistic direction | None | 0 |

Use exactly `Ff, Af, Nf, Fj, Aj, Nj, Sf, Sj, U`. The six optimisation tasks are `Af, Nf, Fj, Aj, Nj, Sj`. Clones start from the selected A-stage weights only. Do not warm-start gates from B-trained Phase 3A gates. Do not refit A, U, the breakout head, historical experts or K. Frozen controls Af and Nf are newly selected under Phase 3B rules. The original Phase 3A figures remain unchanged.

### Forward pass and gradient contract

For batch size n, produce expert logits `z[n,4]`, probabilities `P=sigmoid(z)` and gate logits `g[n,4]`. For Ff and Fj use g=0. Apply softmax across experts only. With `u[n,1]` and calibrated breakout probability b at evaluation, use

```text
w_ij = softmax(g_i)_j
p_i  = sum_j w_ij sigmoid(z_ij)
q_i  = [b_i p_i, b_i (1−p_i), 1−b_i]          # upper, lower, neither
L    = −mean_i logsumexp_j(
           log_softmax(g_i)_j + logsigmoid((2u_i−1) z_ij)
       )
```

Use stable log arithmetic and natural prevalence. L is the conditional Bernoulli loss of the mixture. Never substitute the weighted mean of expert losses, average logits or a trading objective. Sj uses ordinary binary cross-entropy with logits. No class weighting, expert auxiliary losses, dropout, balancing, diversity regularisation, weight decay, trading-return tuning or extra architecture. S and U supply a single p. Handle b=0 by returning [0,0,1] and abstaining. Use the raw p for decisions.

**Critical implementation detail.** The original `fit_core.py` data helper and `mixture.py` gate loss detach expert logits. Keep that shortcut exclusively for frozen experts. For Fj, Aj and Nj, recompute all four live logits from X inside every training minibatch. Build the loss in PyTorch with an intact graph and step a single fresh Adam optimizer over exactly the permitted parameters. Do not cache detached predictions, call NumPy, use `no_grad` or detach through the joint training path. Reload the selected experts and gate from the **same epoch**. A joint arm owns its own post-training bank, including Fj.

### Optimisation and selection

1. Preserve P3A seed derivation and initialisation, including construction dtype before the original conversion to double. Reuse the authenticated `mixture.gate(fold,seed,model_id)` and `seed_for` semantics. Use model ID A for the affine gate and N for the neural gate. Clone the same fresh affine gate into Af and Aj and the same fresh neural gate into Nf and Nj. Final linear weights and biases start at zero. Retain N's random hidden layer. Draw one common epoch order for all six fits by CPU `torch.randperm` using `seed_for(fold,seed,'AN','order',epoch)`. The inherited hash is the first eight SHA-256 bytes of `p3a|fold|seed|model|purpose|epoch` with fields substituted, unsigned big-endian modulo 2^63. Use `init` at epoch 0 and one-based orders. Isolate RNGs. Use separate Phase 3B artifact identities.
2. Deterministic PyTorch CPU float64. Fresh Adam per fit, lr 0.001, betas (0.9,0.999), eps 1e−8, no weight decay. Batches of 512, including the final partial batch. Identical sorted eligible fit rows before each permutation. Use a sample-weighted mean over the full validation support, never an unweighted mean of batch means.
3. **Epoch zero is selectable in all six fits.** Before any update, compute the exact B-validation loss, store the complete initial state and history row, set best epoch 0, best loss to that value and stale count 0. Each of the five trainable mixtures must initially agree with Ff. Sj must initially agree with Sf. The fixed controls have no new training histories. For each mixture compare the initial loss on exactly the same B-validation hit rows using the same stable loss implementation. Do not use the Phase 3A retrospective proxy as a loss. After each full epoch replace the best only for `loss < best − 1e−7`. Otherwise increment stale. Reset stale on improvement. Stop after 20 consecutive non-improvements or 300 trained epochs. Reject nonfinite states. Reload the winner even when epoch zero wins. No refit, extension, hidden restarts, performance-based fallbacks or reselection on C or E.
4. Save numeric histories, fit/validation support, permutation hashes, update counts, loss, gradient norms by component, parameter movement, probability spread and saturation, best and final epochs, cap hits, epoch-zero wins, final and selected state hashes, timing and selection reason. Compare frozen A/N loss prefixes with their P3A counterparts for common trained epochs, allowing earlier stopping and changed checkpoint choices. Investigate discrepancies at matched epochs. Record differences in runtime or arithmetic. Never require old final A/N returns when the selected checkpoint differs.
5. For each selected system generate B-validation, C and full E forecasts on the correct clock with consistent inference arithmetic. Replicate P3A's prediction layout and 32,768-row batching for identical starts. Keep frozen weights, adaptive banks, p, w, timestamps, masks and receipts separate. Verify all stored forecasts by independent reload. Persist no future outcome in an execution stream.
6. Fit exactly one P2-style scoring-only C calibration record per cell and arm, after selection. Use observed C hits, positive logit slope, zero intercept, penalty 1e−4, identity fallbacks and exact neutral ties as in the authenticated method. Preserve effective cutoffs and reasons. Score raw and C-adjusted versions separately. Only the inherited calibrated breakout and **raw** direction may affect a trade.

## 6. Trading and positive controls

Use the verified P3A versions of the P2 simulator, accounting, exact-price resolver, reader and independent verifier. Adapt stream identities and metadata in the new workspace. Apply the original execution and marking rules to every account.

- Each annual account starts flat at equity 1. One eligible signal per minute. Allow entries only when `t + 600200 < E_end`. Use the same P2 timestamp vector, calibrated b and exact saved `training_hit_prevalence` cutoff for all arms in the cell. The three cutoffs are approximately 0.1504323632, 0.1025155634 and 0.0764887109. Never use rounded values in the policy.
- If flat, available and `b >= cutoff`, buy for `p >= 0.55` or sell short for `p <= 0.45`. Otherwise abstain. While occupied, hold until a prescribed exit. Ignore new entries. No direct reversal, pyramiding, resizing or same-tick re-entry.
- Fill at the valid t+100 ms midpoint or cancel. Lock signed quantity equal to ±entry equity divided by fill price. Set inclusive ±0.5% barriers relative to the actual fill. First crossing takes precedence over expiry even on the last tick. After a hit or ten-minute expiry execute at the actual midpoint one grid tick later including overshoot. Preserve original gap liquidation on first valid recovery, full exposure and gap P&L. Gross midpoint simulation with synthetic shorts, zero fees and no spread or slippage deductions.
- Use only valid marks. Include idle days, gaps, censored opportunities and exceptional dates. Recover missing midnight equity from demonstrably flat cash only. Never fabricate a quote or cross a year boundary for a mark. Flag bankruptcy, uncertain open exposure or irreconcilable accounting, retain evidence and withhold affected complete estimates.
- Define the five common accounting groups by `g0 = count_j(P0_ij > 0.5)` where P0 is the **original frozen** four-expert bank. This is shared by all nine arms, including Sf, Sj and U. Record exact ties separately. Keep adaptive votes for Fj, Aj and Nj in separate arm-specific diagnostic columns. Never use either set to change an order. If required for `engine.enrich` compatibility use the inherited calibrated-breakout/raw-direction cell `10` internally, then write Phase 3B identities and correct definitions. Do not mix legacy paths or fingerprints.
- Run all 81 annual replays even if forecasts coincide. Reconcile all 27 fixed-control replays to P3A F, S and U for the matching cells, plus U to P2. Check full-precision probabilities, clocks, decisions, fills, exits, event traces when available, daily records and all metrics. Disregard only documented metadata and diagnostic tags. If a detailed local historical trace is unavailable, reconstruct the same frozen reference stream with authenticated artifacts and compare with an independent reference engine and saved economic summaries. Label what was directly matched and what was reconstructed. Never claim an unavailable trace was matched. A genuine unexplained difference blocks scientific sign-off.
- Require exact discrete identities and clock equality. Use absolute tolerance 1e−12 for independent probability checks and 2e−10 for wealth/return reconciliation. Investigate every threshold or event discrepancy, however small. Require exact extrema and accounting semantics, and verify any numeric deviations within tolerance. Check that selected epoch-zero mixtures reproduce Ff, and epoch-zero Sj reproduces Sf, including trading decisions.

## 7. Prove the workflow before launching production

### Synthetic and integration checks

Use a small source-bound fixture through the actual launcher, selection, inference, simulator, matching, paired statistics including the interaction, report rendering, ZIP and clean-extraction verifier. Include a local disposable Git fixture for dry run, retry and delivery. It must not depend on remote credentials or push fixture data. Exercise the production code paths. A collection of disconnected component tests or manually written success receipts is insufficient.

- Verify features, scaler provenance, purged splits and inclusive hit timing. Test censored and neither cases, ties, expired barriers, missing data, exact year limit and refusal of out-of-range reads. Demonstrate that changing unavailable labels or C calibration cannot affect orders.
- Check every trainable count and optimizer membership, no cross-arm storage alias, shapes with batch size one and partial batches, row-wise normalisation, finite values, expert convex hull and simultaneous permutation of experts and gate columns. For P=[0.8,0.6,0.4,0.2] and w=[0.50,0.25,0.15,0.10], require p=0.63 and at b=0.4 joint=[0.252,0.148,0.600]. Test zero breakout, identical experts, extreme logits, constant outputs, conditional BCE against direct arithmetic and finite-difference gradients on a well-conditioned toy batch.
- On a nondegenerate identical first batch, verify that Fj, Aj and Nj agree on per-expert gradients and first expert updates. Af/Aj and Nf/Nj should respectively agree on their first gate updates. Check all intended parameters can learn, each frozen bank remains byte-identical, and optimizer steps reach the four live experts. With zero final weights a zero N hidden-layer gradient on step one is expected. Verify it after the output layer moves. Allow a genuine zero gradient for identical experts. Record real parameter movements, including when a selected initial checkpoint restores the original weights.
- Test epoch-zero wins, strict minimum improvement, patience, cap and resume at epoch 0 and later. Test exact accounting, unavailable fills, shorts, holds, no reversal, no same-tick re-entry, hit at expiry, gap recovery, flat versus held missing-midnight marks, annual guards, linked peaks, turnover and undefined Sharpe. Test identical-return arms, linear combinations on common bootstrap draws and missing, duplicated, stale or corrupt outputs. Completion must reject incomplete key sets.
- Test the new publication inventory for omissions, redaction and a failed-push retry with no dependency on fitting. Use separate fixture paths. Record test output, test-source hashes and the exact code digests exercised.

### Real pilot and automatic continuation

1. After the design freeze use fold 1, seed 42, its real starting networks, full legal B and C windows, all six new fits and all nine arms. Replay the first seven complete UTC days of 2023 using the actual annual guard. Extend by whole days until all accounts are flat with no pending action if necessary. Do not force a pilot-end liquidation. Compare Ff, Sf and U prefixes to authenticated controls. At an artificial flat pilot end compare cash and events, allowing a documented final quote-flag difference. Independently trace at least one path with fills and the first Nj versus Aj decision divergence if present. Agreement is a valid result.
2. Exercise controlled interruption and recovery of a frozen neural-gate fit, a joint neural fit including its experts and optimizer, and one uncommitted pilot replay. Use only this experiment's test processes. Compare with uninterrupted runs for order sequences, model and optimizer tensors, selected epochs, histories excluding timing, forecasts, events, trades, wealth and metrics. For whole-account restart compare the rerun before committing. Exercise recovery while epoch 0 is still best. Simulate a crash after a commit but before the progress update to prove idempotency.
3. Produce a hashed pilot receipt with all checks, elapsed times, resources and observed throughput. Fix defects, document them and repeat the affected tests promptly. A poor return, uniform gate or epoch-zero winner is no reason to delay production. Pilot replay outputs never count toward annual totals. Import verified full-window pilot model fits and calibrations only if the task fingerprints, independent reloads and predictions match exactly. Count each production key once.
4. **Automatically continue immediately after a valid pilot.** Finish all required fits, calibration and streams. Seal the production configuration. Run the entire annual matrix, verify and commit it, then evaluate, write the thesis section, package, independently verify and publish. No further user action is required for these steps.

## 8. Persistence, accounting and recovery

- Use deterministic task IDs binding the scientific design, stage, cell, arm, time limits, code, inputs and selected ancestors. Write temporary files, flush, atomically rename and write a hashed commit receipt last. On resume validate the receipts and payloads against the expected identities, contents and key set. Quarantine partial or corrupt outputs under the current run. Rebuild only invalid tasks and dependents. Never equate a filename, PID, log line or count alone with successful completion.
- Checkpoint the training process at epoch zero and after every completed epoch. Retain the selected state, latest recoverable state and preceding validated recovery point. Save expert and gate states together, optimizer, RNG and permutation information, best epoch and loss, stale counter, updates, sampler state, histories and fingerprints. Recompute any interrupted partial epoch deterministically. Keep bulky state local. Replay recovery may restart the single uncommitted account. Verify a committed account against its exact streams, labels excluded, ledger, trace, daily records and input fingerprint before reuse.
- Publish heartbeat and progress from actual worker activity. Include counts of unique fits, calibrations, verified annual accounts and remaining tasks. Recheck PID ownership and progress on reattachment. Under normal load, launch and verify these commands in the actual run directory, documenting equivalent absolute commands. Do not start a second worker while checking.

```bash
./run_phase3b.sh --start
./run_phase3b.sh --status
tail -n 40 -F run.log
```

Use `./run_phase3b.sh --resume` only when recovery is needed. Stop following a log once the worker finishes and check its receipts. The supervisor must continue into reporting and publication even if the terminal closes.

## 9. Performance and paired inference

Open the bounded E outcome reader for scoring after production commits. Verify common support. Use all 365, 366 and 365 UTC days, including idle days. Each cell has one complete annual path per arm. Link years within the same seed and arm in calendar order by rebasing each year's equity to the preceding terminal equity. Never concatenate seeds, pool their returns into one pretend account or treat them as independent market histories.

Report every annual year/seed/arm row, annual means, linked seed/arm rows and means across the three linked seeds.

- Gross compounded return = product of daily wealth factors minus 1. The linked figure is cumulative.
- Annualised Sharpe = sqrt(365) × mean daily simple return / sample standard deviation, ddof 1 and zero risk-free rate. A constant series has undefined Sharpe.
- Maximum drawdown = maximum positive loss fraction relative to the running peak on the fine marked path, including starting equity and peaks carried between years. Separately report daily drawdown. Retain annual minimum, maximum and terminal equity to allow independent fine drawdown reconstruction.
- Turnover = sum of absolute changes in position states −1, 0, +1. One complete round trip contributes two one-way units.

Reconcile independently to positions, trade exits and daily cash/equity. Only Sharpe is annualised. Use the full precision of source rows. Preserve explicit missing or undefined reasons.

### Frozen contrasts and resampling

Define a coefficient vector over the nine arm Sharpes for each row below. Compute within seed first, then take the unweighted mean of the three paired values. Use this same registry for observed returns, daily resampling, report and verification. The interaction needs four terms.

| ID | Sharpe contrast | Interpretation |
|---|---|---|
| C01 | Nj − Aj | Primary, nonlinear versus affine joint systems |
| C02 | Nf − Af | Gate form with identical frozen experts |
| C03 | Nj − Aj − Nf + Af | Change in the nonlinear advantage when experts adapt |
| C04 | Nj − Nf | Adaptation with the neural gate |
| C05 | Aj − Af | Adaptation with the affine gate |
| C06 | Fj − Ff | Adaptation with fixed weights |
| C07 | Sj − Sf | Extra training of a single network |
| C08 | Nj − Fj | Neural routing versus adaptive equal mixture |
| C09 | Aj − Fj | Affine routing versus adaptive equal mixture |
| C10 | Nj − Sj | Joint neural mixture versus continued single network |
| C11 | Nj − Ff | Joint neural system versus original equal mixture |
| C12 | Nj − U | Inherited logistic reference |
| C13 | Nf − Ff | Frozen neural gate versus equal mixture |

For each width 7, 3 and 14 days reset `numpy.random.default_rng(20261219)`. Seven days is primary. Generate 5,000 paired, non-wrapping moving-block draws in batches of 100. In each batch process years in chronological order. For a year of length n and width L draw uniform integer starts from 0 through n−L inclusive with shape `(100,ceil(n/L))`. Concatenate consecutive blocks within the year, truncate the last to n sampled days total and keep years in order. **Use the same starts for every arm and seed.** Recalculate all 27 linked Sharpes for each draw. Apply coefficient vectors inside each draw, including C03, then average the three per-seed contrasts. Check C03 equals C01−C02 and C04−C05 for every defined draw.

Give the 2.5th and 97.5th linear percentiles, point estimate, width, valid and undefined draw counts on all 39 rows. A missing required constituent makes that draw undefined. Ignore zero-coefficient entries when checking missingness. No dropping a seed, zero imputation or subtracting interval endpoints. Flag conditional-on-defined intervals and report an undefined interval if no valid draws exist. Treat any interval containing zero as inconclusive. Only C01 at seven days is primary. Other results are exploratory and pointwise without multiplicity adjustment. Explain dependence on the realised market history, fixed fits and repeated development use. Never claim significance from the ordering of mean results.

Show annual, per-seed, linked and leave-one-year-out estimates. For C01, C02, C03, C08 and C10 also recompute paired estimates omitting each individual day, calendar month, quarter and seed in turn. Use saved daily paths with matched dates removed, never zero-filled. Include a direct Q3 2024 sensitivity and the 2025 outcomes. This is descriptive only. Retain all dates in primary results. Do not alter trading, selection or features based on these summaries.

## 10. Explain the mechanism

Produce machine-readable tables by fold and seed with denominators, plus appropriately pooled summaries. Keep training, B-validation, C calibration, E evaluation, assumed-flat signals and actual fills distinct. Keep diagnostic work downstream of selection. Do not fit additional models or add trading arms.

1. **Learning and selection.** For all six fits compare epoch-zero and selected B-validation loss, training loss, selection timing, cap hits, parameter movement, effective update count and subsequent E loss. Report how often each arm keeps its initial state and where whole accounts coincide. Check whether a headline improvement is concentrated in cases where a comparator changes and the neural system stays uniform.
2. **Expert differentiation.** For the starting bank and each of Fj, Aj and Nj, report all six pairwise probability correlations, absolute differences, exact duplicates, ties, pairwise non-tie side disagreement, proportion of rows containing both sides, opposing 0.45/0.55 calls and between-expert spread. On identical resolved hits add pairwise error or residual correlations, directional log loss by slot and the difference from own-bank equal weighting. Compare B-validation to E, recording how often the validation winner remains best or beats own-bank equal weights. Use common supports and report tie handling. Do not align expert roles between independently fitted cells.
3. **Gate use.** For Af, Nf, Aj and Nj give per-expert weight means, quantiles, dispersion, fraction over 0.90, maximum-weight concentration, effective count `exp(−sum_j w_j log w_j)` per row and utilisation with tied maxima credited fractionally. Include equal weights as a reference. Report B-validation and E, separating eligible, calendar-permitted and breakout-passing E rows. Include original fixed context I, D and volatility strata with boundaries estimated only on A-fit. Never choose new partitions from E. Identify collapsed or nearly uniform behaviour without forcing diversity.
4. **Probability changes.** On identical origins compare against Ff, the joint system's own uniform mixture, the paired frozen system and the main competitor. Check the exact identity `p_joint − mean(P0) = [p_joint − mean(P_joint)] + [mean(P_joint) − mean(P0)]` using row means for Aj and Nj. Summarise signed and absolute shifts, sign changes, shifts across 0.45/0.55, trade versus abstain and opposite calls, including a 3×3 call table. Label this an algebraic decomposition of probabilities. It cannot attribute Sharpe or separate causal effects of training. No extra portfolio replays for these diagnostic forecasts.
5. **Predictive evidence.** For the shared breakout, conditional direction and upper/lower/neither distribution, report appropriate log loss, Brier score, precision, recall, F1, accuracy, coverage, class counts and reliability diagrams with ten fixed equal-width bins and denominators. Use raw and scoring-only C-adjusted probabilities and identical outcome masks. Show breakout passes and failures separately. Use the actual breakout cutoff, the directional 0.5 boundary with exact ties separate and selective 0.45/0.55 calls. Apply the P3A conventions. Never score censored outcomes as neither. Log loss clipping for reporting must be documented and confined to scoring.
6. **Matched trades.** At minimum match Nj against Aj, Nf, Fj, Sj, Ff and U, and match Nf against Af, for every cell. Compare common-time signals and then signals when both accounts were available. Match by fold, seed, entry timestamp and side. Check shared entries have the same prices, exit times, reasons and unit returns. Record simultaneous opposite entries once per pair. For unique fills classify counterpart signal and availability including pending, occupied, closing, cancellation and flat states. Keep an individual first-divergence example locally per comparison when present. Reconcile category counts, signed log growth and differences to both ledgers.
7. **Execution.** Give the funnel from eligible minutes through calendar guard, breakout, directional qualification, flat availability, orders, cancellation and fills. Include exposure, holding time, barrier, expiry and gap recovery shares, trade log growth, mean log basis points, five starting-bank vote groups and unanimous versus split groups. Distinguish split-vote incidence at origins and actual entries. Reconcile aggregate log growth to terminal wealth by year and seed. Report the fixed-path sensitivity with whole recovery-trade payoffs zeroed. Never remove the original trades. Any cost scale belongs only in a supplementary note, e.g. 10,000 times summed seed log wealth divided by summed turnover, undefined for zero turnover. No cost enters the four primary metrics.
8. **Historical context.** Keep prior verified P3A E1–E4, F, K, A, N, S and U results and earlier structured trend and reversion benchmarks in a separate labelled table with periods, provenance, metric conventions and comparability limits. Use saved results only. State where matched history is unavailable. No retrospective selection of the best expert on E. Do not conflate previous phases with the nine-arm experiment. Address 2025 weakness, Q3 2024 sensitivity, shared seeds, possible lack of specialisation and what the evidence can and cannot say about the registered thesis question.

## 11. Deliver the thesis section and private review

### Report and thesis files

Generate `review/REPORT.md`, `review/results_section.tex`, `review/standalone.tex` and `review/standalone.pdf`, with local supporting data and the exact build command. Use English academic prose and native LaTeX equations, booktabs tables and reproducible TikZ/PGFPlots or equivalent source-generated vector plots. The embeddable section must work via `\input` without its own document class or preamble. Use a unique `p3b:` label prefix and relative paths. Provide required packages, captions, references, units and clear arm definitions. Never edit the user's thesis master or advisor files. Never fabricate citations or results.

Write a thesis-ready account of the research question, model and loss, matched initialisation, chronology and fit counts, controls, checkpoint selection including epoch zero, trading assumptions, statistical estimator, results, mechanisms and limitations. Distinguish directional training from return optimisation, development from held-out evidence and joint-system performance from pure gate effects. Report null, adverse or identical outcomes fully. Give a concise advisor summary and a single evidence-based recommendation. Do not initiate the next phase.

Generate at least the following from the verified tables, with a value-level consistency check and no manual transcription.

- Architecture and gradient flow, plus a calendar/partition diagram or table.
- Nine-arm linked comparison for all four metrics, annual results and seed-level appendix.
- Gross equity curves and drawdowns for primary systems and relevant controls. For a mean curve average rebased seed equity levels. Compute mean reported metrics independently per seed.
- Paired interval plot with a zero line and primary result highlighted, plus block-width and omission sensitivities.
- Selection and loss histories, epoch-zero frequencies, before/after expert diversity and gate use, and probability calibration.
- Trade matching, entry disagreement, turnover and exit contributions.

Compile the standalone report twice in a clean location using available isolated TeX tools with shell escape disabled. Inspect rendered pages for clipping, unreadable tables, unresolved references and plot or font errors. Check the embeddable section in a minimal wrapper. Supply all dependencies or reproducible generation instructions. Repair normal build failures. If PDF creation is genuinely impossible, retain the sources, identify the exact dependency and keep report delivery explicitly incomplete. Do not let a rendering failure discard scientific results or suppress other eligible deliverables.

### One compact private archive

Create `phase3b_joint_moe_review_small.zip` at the run root, targeting **under 10 MiB** and uploadable to ChatGPT. Keep a single authoritative ZIP. Include a short index and reproduction guide, protocol, portable design/configuration and hashes, immutable input references, environment, code and tests, pilot, verification and recovery summaries, selected compact numeric weights or deduplicated starting tensors, all 54 fit histories including epoch 0, selection and movement tables, 81 calibration records, production and evaluation receipts, annual and linked summaries, **all 29,592 daily records** with calendar/quote/cash validity and arm/seed keys, annual extrema, 39 paired intervals, statistical diagnostics, forecast/reliability counts, routing/diversity, matched-trade and exit aggregates, thesis sources and PDF, and an independent offline verifier. Preserve the seed, calendar and contrast definitions needed to recompute the primary difference and interaction from scratch. Include missingness explicitly. Exclude credentials, raw quotes, full prediction/decision streams, individual trading ledgers, first-divergence records, bulky optimizer states and unrelated material. Leave the full scientific state, local paths and complete private records in the run directory.

Use portable relative names, no symlinks, no duplicate members and no pickle requirement for compact tensors. Compress CSV/JSON histories and large numeric tables, deduplicate identical starting states and omit redundant build logs before sacrificing any required content. Include a manifest with exact SHA-256 and bytes for every member except the manifest. Build atomically. Check CRC, exact membership and sizes, safe extraction to a fresh directory and all member hashes.

Run the included **independent offline verifier on the clean extraction** without prior run paths, fitting, market access, network or imports of production metric code. Reconstruct annual and linked returns, daily drawdowns, sample Sharpes, turnover using trade counts, and linked fine drawdown using annual minima, maxima and within-year drawdowns. Independently recompute the 39 interval rows, including C03 inside draws, by an alternative implementation such as block sums and sums of squares. Verify the matched categories, total gross log growth, key counts and report values. Prove the report can be rebuilt with the included files. Resolve discrepancies. If a size target is missed, continue compacting losslessly, retain all essential outputs and report any true remaining distribution constraint.

Save external `ARCHIVE_VERIFIED.json` with absolute path, exact bytes, final SHA-256, member count, extraction, offline verification, size and LaTeX results. Do not put a hash of the ZIP inside itself. Label any archived status as a pre-packaging snapshot. Never retrain to regenerate a report, rebuild an archive or retry a push.

## 12. Authorised GitHub delivery

The user authorises pushing **all eligible Phase 3B work and results** to `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS, branch `main`, exclusively under `thesis/gate_hierarchical_moe/phase3b/<run_id>/`. Use the current repository's `AGENTS.md`, `thesis/publication/README.md` and `thesis/publication/publish.py`. Publish at implementation, verified pilot/progress and final reporting. Clearly mark intermediate material incomplete. A progress push never counts as final publication.

1. Use an isolated clean checkout of current remote main. Verify both fetch and push URL, branch and presence of P3A final commit `e10eb467e805a21e061a3e5e5722e0d7a1bf76d3` in its ancestry. Use existing HTTPS credentials without printing them. Never initialise Git in `~/TradingUni`, modify the user's other checkout, force push, rewrite history, change visibility or touch unrelated work.
2. Build the public inventory from actual Phase 3B evaluation and report receipts. Review and include all eligible source, tests, launcher, sanitised protocol, portable configuration, methods, results summary, thesis LaTeX and figure source, and aggregate tables for performance, contrasts, learning, controls, prediction, calibration, routing, diversity, matching, exits and sensitivities. Generate safe aggregate JSON exports when CSV is ignored. Render private daily figures locally. Use aggregate-only public plot inputs or a portable generator that reads private data locally. Make the public LaTeX buildable with aggregate-only equivalents or explicit private-figure fallbacks. Never publish daily observations encoded in plot coordinates, individual examples or full logs. Verify that every required category is present before declaring final delivery. Do not reuse the stale P3A literal export list.
3. Enforce scoped UTF-8 text, current ignore rules and the publisher's 5 MiB limit per file. No credentials, account identifiers from local paths, private absolute paths, raw data, individual records, daily account files, full forecasts, model tensors, checkpoints, archives, binaries, virtual environments or unrelated files. Do not bypass ignore rules. Store original and exported hashes, transformation notes, reasons for exclusions and stage in `EXPORT_MANIFEST.json`, avoiding self-hashes. Keep redacted Git receipts outside the files they describe. Do not alter frozen originals.
4. Create `ALLOWLIST` outside the checkout as a JSON array of exact approved checkout-relative file paths. Review staged and unstaged scope including new files, scan for secrets and verify the remote state. From the isolated checkout run the documented publisher. Set `CHECKOUT` to the absolute checkout path and `MILESTONE` for that stage. Run the second command only after a successful dry run.

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 3B $MILESTONE"
```

5. Fetch remote main after each push. Verify the intended commit is reachable, its diff is scoped, the manifest and every exported file match fetched blobs, and the final public snapshot contains the complete reviewed set. Verify unchanged/no-op cases too. Record SHA, URL, remote head, count, verified paths, milestone, timestamp and exclusions in redacted receipts. For pending direct-child pushes retry with the same allowlist as documented. For concurrent advancement fetch the new head, inspect and reapply only reviewed conflict-free material in a fresh checkout. No destructive operation. Retry transient errors with bounded backoff.
6. If GitHub is unavailable, record pending stages, exact redacted reason, allowlist and hashes in `github_status.json`. Continue scientific work, reports and ZIP creation. Retry at later milestones and finalisation. If early publication failed, include all eligible implementation and pilot work in final delivery and document the history. Never expose a token or ask for one in chat. `--publish-only` must verify existing receipts and repair publication only.

## 13. Completion contract

Before exiting, reopen the saved receipts and independently reconcile all required sets. Keep separate machine-readable flags for scientific results, report compilation, archive verification and final remote publication. Healthy running work warrants monitoring. A correct negative or inconclusive result counts as completed science. A progress announcement, estimated time or successful process exit by itself cannot certify completion.

- Emit `PHASE3B_COMPLETE` only when all required results, reports, the verified private compact ZIP and the complete final remote export are confirmed.
- If only GitHub remains genuinely blocked, emit `PHASE3B_SCIENCE_COMPLETE_GITHUB_PENDING` with the concrete cause and exact publication-only command in the run directory.
- For any other unresolved deliverable use `PHASE3B_INCOMPLETE` with its precise failed check, actual completed counts, last verified stage, saved state and working recovery command. Distinguish a live worker from a stopped one. Do not invent a launch or require another instruction for work you can still complete.

The final response must give the run path, actual elapsed times, test and pilot evidence, recovery checks, exact counts, control reproduction, deviations, nine-arm linked table, C01, C02 and C03 estimates and 95% intervals, comparisons to Fj and Sj, epoch-zero frequency, expert differentiation, routing effects, year and seed stability, Q3 2024 and 2025 sensitivities, trade and exit findings, and a defensible thesis conclusion. Include the thesis file paths, **one upload-ready ZIP path with bytes and SHA-256**, and verified GitHub commit links, exported file count and exclusions or the exact pending state. Confirm the protected period, preservation of earlier runs and MacroHFT non-interference from checks actually performed. **Stop after Phase 3B.**

