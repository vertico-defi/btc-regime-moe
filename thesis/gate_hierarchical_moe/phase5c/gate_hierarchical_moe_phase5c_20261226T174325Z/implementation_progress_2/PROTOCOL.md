# Gate BTC/USDT • Phase 5C
## Does order-book pressure add information to a frozen trend strategy?

**Execution protocol v1.0 • 26 December 2026 • Retrospective development analysis**

Read this document completely. When instructed to run Phase 5C, execute the entire study on the existing Kali research machine. The launch message authorizes implementation, verification, the pilot, three new annual control replays, analysis, thesis reporting, compact archive verification and sanitized GitHub publication. Continue autonomously through the final checks. This file is self-contained as an instruction set. Use the existing verified research infrastructure. No separate starter ZIP is required.

### 1. Scope and scientific question

Preserve the original small follow-up to Phase 5B. The only intervention is to substitute a neutral probability of 0.5 for expert E5 inside the frozen K6 directional calculation. Keep E5's weight. Compare the resulting control to the original K6 and E1. Run **exactly three new full-year accounts**, one per existing breakout seed in 2025. All other annual results come from authenticated reuse.

Phase 5B fitted one constant weight vector per fold. For 2023 and 2024 it allocated 100% to trend continuation E1. For 2025 it allocated approximately 80.77% to E1 and 19.23% to best-quote order-book pressure E5. The preselected expert S was E1 in all folds. K6 reduced the 2025 loss relative to E1. That difference combines two possible effects.

1. Giving part of the weight to a neutral vote moves forecasts toward 0.5 and can veto marginal entries.
2. Deviations of E5 from 0.5 may make those vetoes or entries more useful.

**Primary question.** In 2025, did the actual E5 vote improve gross annualized Sharpe compared with keeping its weight and replacing its forecast by 0.5?

This is a post hoc, mechanism-focused comparison on previously examined data. It evaluates a particular E5 forecast at fixed weights. A small weight can change a marginal entry. A large weight can leave every trade unchanged. Measure the effect on both probabilities and realized paths. It cannot establish the value of all L1 data, prove a six-expert system is needed, test nonlinear routing, or determine whether a single network could do equally well.

**Scope is closed.** Zero training, zero optimization, zero recalibration, zero model or threshold selection. No new classifier, gate, regime model, loss, activation, learned decision rule, routing rule, fee study, instrument, time horizon or allocation. No other expert ablations or new annual strategies. No Phase 5D or Phase 6. Do not change any previous study, live experiment or ongoing job.

### 2. Workspace, historical cutoff and resource protection

- Use the existing research root `<PROJECT_ROOT>/experiments`. Find a genuine matching Phase 5C run by protocol hash, parent identities and receipts. Resume verified work if present. Otherwise create one separate `gate_hierarchical_moe_phase5c_<UTC timestamp>` directory. Preserve this file verbatim as `PROTOCOL.md`, record SHA-256, store the resolved path, and use relative internal paths. Do not create competing runs. If an earlier run is already accepted, verify and report it without relaunching.
- Restrict market inputs to the authenticated historical Gate BTC/USDT development data ending strictly before `2026-01-01T00:00:00Z` (1767225600000 ms). No 2026 historical or live records, even for warm-up, gap recovery, final prices, checksums or comparisons. A synthetic calendar boundary for terminal cash accounting is permissible. Use physically bounded sources or verified prefix readers. Never read a mixed file to its end to hash it.
- Protect `gate_moe_forward`, the paper service, MacroHFT, other jobs and unrelated worktrees. Never read the live feed, panel contents, account database, portfolios or private trading records outside the scoped historical study. Limit live health checks to service identity, process metadata and heartbeat-file stat. No exchange operations, credentials requests, restarts or system changes.
- Port the verified Phase 5B supervisor and strict resource probe into the new workspace. Use the same or stronger protection for substantial reads, checks, pilot, worker, analysis, archive, inspection and publication. Verify the existing interpreter, expected at `<PROJECT_ROOT>/experiments/macrohft_benchmark/.venv311/bin/python`. Use isolated Python `-I -B`, assertions enabled, explicit authenticated import paths, no bytecode writes, one CPU worker, one numerical thread, float64, nice +15 and idle I/O where supported. No GPU or global installs.
- Keep the existing guard, including the actual combined disk floor in the inherited code (the 5B probe adds 6 GiB to the recorded reserve). Check heartbeat age at most 3 seconds, process identity, pressure telemetry, available memory at least 2 GiB and swap activity. Sample about every two seconds. Pause only the verified owned worker group on pressure, stale service metadata or unknown safety. Require three consecutive healthy samples to resume automatically. Never signal unrelated PIDs. Log cause, elapsed pause and recovery. Storage already in swap and current swap traffic are different measurements.
- Budget remaining growth, verification copies, ongoing jobs and the inherited protected reserve using actual filesystem capacity and pilot measurements. Preserve at least 10 GiB of protected reserve plus applicable existing overhead. Do not reduce a stricter 5B guard, double-count the same reservation, free space by deleting user files, or duplicate grids. Report a genuine shortfall in bytes. Use only one bounded grid at a time. No AI agent needs access to a private key or personal access token.

### 3. Authenticate Phase 5B before using its accounts

Parent directory under the research root is `gate_hierarchical_moe_phase5b_20261226T110718Z`. Its status is `PHASE5B_AMENDED_ACCEPTED`. The user accepted only the missed pre-freeze inspection test and the supported separate inspector. The original pre-freeze inspection requirement was unsatisfied. Preserve that disclosure. No deviation transfers to 5C.

Use these expected SHA-256 values as checks against actual bytes.

| Parent artifact | SHA-256 |
|---|---|
| Accepted review ZIP, 3,411,187 bytes | `2391865201045ffaf57d8dc7888a600f411e3b45fcef396888158023aa664d31` |
| Original review ZIP, 1,000,890 bytes | `85c17340c565ba71a1238bf7e882d97b6821f1800da9f00f6b68fcff6c6da791` |
| DESIGN_FROZEN.json | `d38fd35d64f9e1beaf01cb034f46d9623a766306d51098bb3b2966f9525a6e06` |
| CODE_MANIFEST.json | `f28363766603e538b4190d4641e9b09f15900ce9dae98cec5317e7943b97b3b5` |
| CONFIG_FROZEN.json | `ef965f28997483f3ea64645499333f57f968c66f40e0a9e8720c122d89e9863a` |
| SCIENCE_COMPLETE.json | `78931e3246308c839a6a459fdbf6bace842a9463be569210a87b121b9c319682` |
| receipts/annual/ALL_VERIFIED.json | `0d898dcbbff3205ddbc74ebb58221fd69df4e59555f7dd37fa560ea5c481b78d` |
| numeric/canonical.npz | `877f0463b0f50282cbb68fd012ef4afafa4026506aa9429caeaf1a5a07599a7a` |

Both parent ZIPs have the same basename. Look first at `amendments/diagnostic_v1/accepted/phase5b_expert_complementarity_review_small.zip`. Resolve by verified receipt and hash, never basename or mtime. The root-level ZIP contains the original science. Do not mistake it for the accepted archive. Verify amended acceptance, inspection disclosure, ZIP integrity, manifest, frozen source identities, required scientific dependencies and scoped publication receipts. Match the GitHub acceptance and receipt references `6ea4e83f9c6eb1faa4c900c4f15188f3ba6b2729` and `ec9b764ed252fd1e5aab8e819e6f98c90cbf4399` through the local verified evidence. A subsequent remote head is normal. Network availability is independent of scientific progress.

Read Phase 5B's actual protocol, frozen runner, receipts and data layouts. Adapt the numerical, replay, validation, trade-matching, report and publication helpers only in 5C. Verify transitive imports and their locations. Never invoke a parent scheduler, writer, import-time initializer with side effects, fit-on-miss helper or replay-on-miss helper. Never spoof guard variables or substitute a fixture. All array reads must disable pickle.

Use the following as a map and resolve the exact verified locations.

- `forecasts/fold{f}_e{e}/` holds committed full-clock arrays including `timestamp`, `experts` with six columns, `policies`, `selected` and `breakout`. Use the recorded policy order, usually E1 at index 0 and K6 at 10. Authenticate the annual clock and the original upstream breakout stream independently. Check fold-specific weights from the fitted allocation records and the frozen report.
- `accounts/fold{f}_e{e}_{policy}_p20/` holds committed annual arrays, binding and commit. Follow `SCIENCE_COMPLETE.json`, the forecast stage receipts and annual lock to the actual payloads. Validate all 18 inherited E1 and K6 account identities, source and payload hashes, forecast bindings, calls, state transitions, fill/exit records, cash, daily accounting and extrema. Reconcile against the canonical panel. Use saved verification evidence plus independent read-only checks. Do not simulate full baseline accounts again.
- Inspect `models5b.py`, `streams5b.py`, `registry5b.py`, `replay5b.py`, `annual_lock5b.py`, `score_stage5b.py`, `trade5b.py` and `evaluation5b.py`. Adapt their fixed policy registries and shape checks in the 5C namespace. Use the authenticated older market reader and historical account implementation used in 5B. The internal transport arm `F` may carry the scalar direction only after parity testing. Keep the actual scientific policy identity in every binding.

Require exact increasing int64 millisecond keys and full common-clock counts of 516,535 / 506,530 / 522,725 for 2023 / 2024 / 2025, before the end guard. Require seed identities 42, 43 and 44. Never silently intersect misaligned clocks, forward-fill, round a forecast, or infer timestamps from row numbers.

### 4. Frozen intervention and accounting

For each clock row, let F be the six original raw conditional upward probabilities. Let w be the original six K6 weights and b the original breakout probability for that fold and seed. All three policies use identical b, quote history, account rules and clock.

| Policy | Definition | Source |
|---|---|---|
| E1 | Original trend probability F₁, also the preselected S | Reuse |
| K6 | Original sum of wⱼ Fⱼ | Reuse |
| K6N | Identical weighted sum after substituting 0.5 for F₅ only | Alias or replay |

Assert S = E1 for each fold. Check the full learned vectors against the authenticated records. For folds 1 and 2 require exactly (1, 0, 0, 0, 0, 0). For fold 3 expect (0.8077384700378316, 0, 0, 0, 0.19226152996216828, 0). Use the actual serialized float64 inputs. Never reconstruct one weight as one minus another.

Reconstruct the archived K6 probabilities exactly over the full clock using the original summation order. Derive K6N on a private copy. In zero-based NumPy notation the essential operation is

    neutral = experts.copy()
    neutral[:, 4] = 0.5
    p_K6N = np.sum(neutral * w6, axis=1)
    p_K6N[np.all(neutral == 0.5, axis=1)] = 0.5

Preserve the original exact-neutral convention. Keep the original features intact. Do not remove a column, redistribute weights, recompute other heads, use Phase 5B's Z6, or adjust the decision thresholds. Z6 was a different fixed-weight experiment. Validate the identities below independently up to round-off. Use the exact original weighted reduction for trading.

- p(K6) − p(K6N) = w₅ × (F₅ − 0.5).
- In 2025, p(K6N) = 0.5 + w₁ × (F₁ − 0.5) up to floating-point rounding. Effective E1 cutoffs are approximately 0.5619012240 and 0.4380987760. These values explain the mechanism only.
- Each joint distribution is [b p, b (1 − p), 1 − b]. Check finiteness, bounds, weight and probability sums within 1e−12 and zero-hit mass. Require exact discrete actions. Investigate every threshold discrepancy. No rounding or tolerance-based decision changes.

For 2023 and 2024 verify exact E1/K6/K6N forecasts, calls and inherited E1/K6 path parity before binding K6N to the verified K6 accounts by hash. No additional annual computation. If an identity fails, diagnose its source and preserve evidence. Do not add a replay to conceal a mismatch.

For 2025 replay K6N independently for each breakout seed, starting each account flat with unit wealth. Use the unchanged historical state machine.

- Decision every eligible minute. Require t + 600200 ms strictly before the UTC year end. If b ≥ 0.20, call long at p ≥ 0.55 and short at p ≤ 0.45. Otherwise abstain. A raw call assumes the account is flat. Only an available flat account submits. No pyramiding, reversals, resizing or same-exit-tick re-entry.
- Fill at the valid t + 100 ms historical midpoint or cancel under the frozen rule. Signed quantity equals side × entry wealth / fill price. Use inclusive fill-relative ±0.5% barriers over the next 6,000 100 ms slots. A final-slot hit beats timeout. Preserve one-slot exit latency, exact decimal fallback, first gaps, recovery, pending actions and the parent mark conventions. Never fabricate a price or drop a difficult trade. Terminal exposure must reconcile within the bounded period.
- Gross midpoint execution, zero fees, zero funding, no extra slippage. Future outcome, future quote validity, eventual fill and hit status are never decision inputs. Do not simply delete or reprice E1 trades. Different entry decisions change subsequent portfolio availability.

### 5. Execution sequence and recovery

Build one connected path in the new directory. Prioritize reuse over new infrastructure. Make `bash phase5c_runner/launch.sh run` execute or resume all remaining stages. Include `status`, `resume`, `verify`, `inspect` and `publish` commands. Publication-only retry must be independent of simulation.

1. Authenticate the inputs and record work, memory and disk budgets. Verify the inherited controls. Separate parent verification from the new comparison. Prevent exposure of new outcomes during development.
2. Exercise the connected route with clearly isolated synthetic data, including all three policies, both alias years, a nonzero E5 case, stateful replay, statistics, reporting, ZIP verification and publication preparation to a disposable local repository. No mocked stage success. Test clock mismatch, missing inputs, wrong E5 column, rounding boundaries, b=0, E5=0.5, either sign of E5 pressure, cancellations, gaps, final-slot hits, timeouts, leap day, loss denominators, flat accounts, single-day outliers, annual indexing, corrupt receipts and interrupted writes.
3. **Before design freeze**, run the actual shell inspection entry point through its isolated interpreter and guard, from a clean working directory. Exercise a synthetic K6N case and an authenticated inherited case on committed data. Check filters, exact timestamp lookup, rejection of reserved timestamps before data access, and agreement with stored fields. Capture invocation, real exit status, module origins and output digest. Testing a helper import alone failed to detect the prior launcher problem. Keep private output local.
4. Freeze the protocol, design, code manifest, registered contrasts, environment, source bindings, bootstrap and reporting logic before examining new real control results. Preserve evidence and validate immutable inputs on restart. Only documented additive versioning may fix an actual integration defect. Never overwrite a freeze, reduce checks, grant a deviation on the user's behalf or silently change the estimand.
5. Under the guard, run an integrated chronological pilot beginning 1 January 2025 UTC for seed 42, initially seven days, all three arms. Use original annual guards with a physically bounded pilot grid. The 5B adapter hard-codes an earlier pilot key. Support the actual 5C pilot in the new adapter only. If the end cuts an open order or position, extend all pilot prefixes by whole UTC days to the first safe common end, within 2025. Verify K6 and E1 prefixes against saved accounts, independent K6N math and accounting, exact actions, trade paths, marks and terminal reconciliation. Exclude pilot-only boundary artifacts from like-for-like checks with reasons. Test actual interruption and recovery on the pilot, including no duplicate committed work and rejection of changed dependencies. Keep pilot evidence separate from production. Never use pilot performance to revise a rule.
6. Seal the verified pilot and execution configuration. Automatically continue into a detached, resumable singleton supervisor for the three new accounts, verification, analysis, reports, archive and publication. Maintain atomic per-stage receipts, source and output hashes and separate logs. Restart uncommitted units only. Verify each committed annual result independently against the bounded grid and rules with exact decisions and the inherited economic tolerance of 2e−10 absolute. Confirm calls, orders, availability, fills, exit paths, holdings, marks, wealth, daily returns and extrema. Seal all accounts before opening evaluation labels for scoring.
7. Monitor until final verification. Provide actual PID and verified worker identity, status and log commands, measured throughput, remaining time with uncertainty, pauses and stage transitions. A stopped test process, launch, successful exit alone or work-in-progress log is insufficient. Work through recoverable failures without waiting for another launch instruction. If genuinely blocked, preserve state, identify the exact failed check, distinguish active versus stopped work and provide the precise recovery command. Never manufacture a pass or success marker.

### 6. Locked analysis

Each seed shares the same history. Compute statistics per seed before taking the equal-weight mean across all three. No pooling as independent market histories or selecting successful seeds. Retain the exact 365, 366 and 365 UTC days including idle days. Require the following inventory.

| Item | Expected |
|---|---:|
| Inherited E1 and K6 annual account keys | 18 |
| New K6N 2025 full-year replays | 3 |
| Earlier K6N aliases with verified lineage | 6 |
| Annual policy × year × seed rows, including aliases | 27 |
| Linked policy × seed paths | 9 |
| Daily rows from 18 inherited keys | 6,576 |
| New production daily rows | 1,095 |
| Logical daily rows including aliases | 9,864 |
| 2025-only daily rows across all three policies | 3,285 |
| New fits or calibrations | 0 |

Do not count pilot samples, reinspection or identical aliases as new evidence. Maintain a labeled [1096 dates, 3 seeds, 3 policies] panel in fixed E1, K6N, K6 order and [3 years, 3 seeds, 3 policies, 5 extrema fields] in the authenticated parent field order. Verify axes by IDs. Calculate every annual return within its own date slice, reconcile to terminal wealth for every seed and policy before reduction, and assert correct linked compounding. Include a regression test that fails under the previous annual-indexing error.

**Trading metrics.** For every annual and linked path report gross compounded return, annualized Sharpe using √365 times daily mean divided by sample SD with no risk-free deduction, fine-grid maximum drawdown as a positive loss fraction with the high-water mark carried across linked years, and turnover as the sum of absolute unit-position changes. Use inherited within-year extrema together with scaled historical peaks for cross-year declines. Show annual, per-seed and mean tables. No annualized return substitution or daily-only drawdown.

**Scoring.** After the account lock, use exactly the bounded 5B evaluation labels. The hypothetical valid t+100 ms midpoint anchors the inclusive first-hit test. Preserve upper, lower, neither and censored separately. On eligible observed hits passing each seed's b ≥ 0.20 screen, measure raw conditional direction log loss irrespective of account state or fill. Clip solely for scoring logs at 1e−12. Store per-date, per-seed loss differences and counts, including days with no hits. Divide the total paired loss difference by total hits per seed before averaging. Also report raw Brier score and reliability summaries with counts. Treat neither as an observed joint outcome only. For the three-class joint score, report raw log loss on known outcomes including neither. Record all exclusions and ties. No recalibration.

**Three fixed comparisons.** Use left minus right throughout.

| ID | Difference | Interpretation |
|---|---|---|
| I | K6 − K6N | Incremental E5 vote with the weight held fixed |
| M | K6N − E1 | Mechanical change from shrinking E1 toward neutral |
| T | K6 − E1 | Total observed 5B change and positive control |

The sole primary statistic is the 2025 annualized Sharpe difference I with seven-day blocks. This window isolates the only year in which the allocation gives E5 any weight. Report the other comparisons and the linked 2023–2025 view as supporting analyses. For each of the three differences, compute paired Sharpe difference and paired conditional log-loss difference in both windows. This produces 12 estimates and 36 interval records over three block lengths. For the same metric and dates, require T = I + M within numerical tolerance on every defined point and paired draw. Never add confidence limits, treat overlapping samples as independent replications or attribute Sharpe additively to individual trades.

**Uncertainty.** Reuse the original Phase 5B paired calendar-day block generator. For each block length 7, 3 and 14 reset NumPy default_rng(20261219). In each of 50 batches of 100 replicates visit years in order. For n days draw starts via rng.integers(0, n-L+1, size=(100,(n+L-1)//L)), expand consecutive L-day blocks, truncate to n, then offset and join. Use the 2025 portion of the very same draws for the annual analysis. Apply identical draws to all arms, seeds and metrics. Recompute the full statistic each time. Use linear 2.5% and 97.5% quantiles over finite draws. Record 5,000 attempted draws, defined and missing counts and reasons per interval. Any missing required seed or denominator makes that statistic undefined. Keep zero-variance Sharpe undefined. No zero substitution, redraws or renormalizing over surviving seeds. Label intervals pointwise and conditional on fitted models, shared dates and this retrospective design.

**Positive controls from the verified original numerical panel.** Before accepting 5C, reproduce all inherited T results for registered 5B SH01 and LL01 at all block lengths. Use original full-precision tables and daily sufficient statistics. Numerical checks on aggregate estimates and quantiles may use 1e−10 absolute tolerance. Require exact counts and masks.

| T metric | Expected result |
|---|---|
| Linked mean Sharpe difference | +0.1786036363091724 |
| Linked seven-day 95% Sharpe interval | [−0.0820647874576507, +0.44127149810640265] |
| Linked mean conditional log-loss difference | −0.0011665556041412744 |
| 2025 mean Sharpe difference | +0.4202546263568929 |
| 2025 mean conditional log-loss difference | −0.003124039281124803 |
| 2025 screened observed hit counts, seeds 42 / 43 / 44 | 12,905 / 12,886 / 12,887 |
| 2025 E1 / K6 fills, summed over seeds | 7,110 / 6,170 |
| E1 calls kept / suppressed by K6, 2025 | 18,634 / 3,557 |
| K6-only raw calls / opposite calls, 2025 | 0 / 0 |
| K6-only fills, all while E1 occupied, 2025 | 1,023 |

These are results of the two inherited policies only. No target, minimum effect, required sign or expected count is imposed on the new K6N account outcomes. A null result is valid.

### 7. Explain the mechanism

For 2025 and each seed compare all three pairs on the same UTC clock. Keep signals, actual trading and realized profitability distinct.

- Count raw calls assuming flat, retained signals, newly allowed signals, vetoes, side reversals, both abstaining and exact ties. Cross-tabulate K6N versus K6 differences by E5 above, equal to or below 0.5 and agreement with the E1 direction. Check that a neutral E5 cannot change a K6N call. Show the magnitude of the raw probability adjustment and distances to the two entry thresholds.
- Match actual entries by timestamp and side. Report common fills, simultaneous opposite fills and unique fills. Classify each unmatched fill by the other account's contemporaneous availability, abstention, occupied position, pending order or cancellation. Reconcile both sides to totals with a second implementation. Identify opportunities missed or newly available because of earlier positions.
- Report exposure, trade count, average holding time, cancellation counts, hit, timeout and gap exits. Reconcile sums of log wealth changes by exit reason to account log wealth, separately for each strategy. These are descriptive accounting contributions. Do not claim a causal trade-level attribution.
- Report seed dispersion and monthly 2025 gross returns, raw loss differences and activity, including months with weak or reversed effects. No subgroup selection, new screens or parameter search.
- Explain whether K6 improves on K6N, whether K6N itself improves on E1, whether predictive and economic signs agree and how much the actual order-book vote changes actions. If the primary interval includes zero, state that the trading increment is unresolved. A similar point estimate does not prove equivalence. A positive log-loss difference is worse. Improvement relative to another losing account does not imply profitability.

### 8. Deliverables and publication

Produce a compact review package and a thesis-ready account of this narrow experiment. Keep paths unambiguous. The final accepted ZIP must have a unique filename distinct from the original 5B ZIP and any 5C draft.

1. Write `review/REPORT.md`, machine-readable aggregate tables, local daily panel, annotated figure sources, an includable `review/thesis/phase5c.tex` with labels and captions, a standalone wrapper and compiled PDF. Include the frozen intervention equation, effective thresholds, dates, p20 rules, state dependence, three contrasts, uncertainty, limitations and a short plain-English verdict. Show 2025 wealth, paired intervals, and raw-call changes versus actual fills in clear figures. Keep the zero-cost assumption visible. Check compilation with shell escape disabled and inspect for clipped content.
2. Provide a working guarded historical inspector. The exact user-facing command from the run directory must support `bash phase5c_runner/launch.sh inspect --year 2025 --seed 42 --policy K6N --event entry --last 10`, plus UTC timestamp lookup, changed-call, veto, blocked and timeout cases. Show b, E1, E5, weights, actual and control directional probabilities, joint probabilities, calls, portfolio state, execution and exit reasons side by side. Keep individual rows local. After production, independently check real outputs against stored data and test the actual published invocation again. Empty filters must be truthful.
3. Create `review/accepted/phase5c_e5_neutral_control_review_small.zip`, target below 10 MiB. Include the protocol, compact source, tests, frozen configuration, provenance, redacted receipts, alias map, tables, figures, thesis, numeric daily returns, extrema, loss totals and counts, aggregate matching sufficient statistics, manifest and independent verification instructions. Keep private records, credentials, raw prices and full decision streams outside the ZIP. Include sufficient portable aggregates to verify the reported statistics. Record explicit limits on reconstructing private inputs.
4. Check CRC, safe unique paths, clean extraction, complete member inventory and SHA-256 values. In an isolated, network-disabled temporary environment without the project mounted, independently recompute all primary metrics, contrasts, intervals, counts and accounting reconciliations available from the package, and rebuild the thesis. Do not just call the reporting functions. Include negative tests for a changed weight, alias, year axis, score denominator and trade count. Record the actual ZIP bytes, member count and SHA-256 in an external receipt to avoid circular hashes. Keep only the finalized file at the definitive path. Use a candidate path until verified. Include daily aggregate economic evidence locally, never private ledger rows.
5. Publish sanitized milestones for implementation, verified pilot and final results to `https://github.com/vertico-defi/btc-regime-moe.git` on `main` via HTTPS, under `thesis/gate_hierarchical_moe/phase5c/<run-id>/`. Follow current `AGENTS.md` and `thesis/publication/README.md`. Use an isolated clean checkout, reviewed allowlist, `thesis/publication/publish.py` dry run, normal fast-forward and scoped export manifests. Include reviewed source, tests, protocol, sanitized configuration, aggregate JSON, report, LaTeX and figure sources. Keep datasets, daily paths, individual decisions, private filesystem paths, credentials, environment files, binaries, PDFs and ZIPs local. Respect ignored files. No unrelated changes, force pushes or visibility changes.
6. Independently fetch each resulting commit. Verify membership on main, parentage, changed path scope, exact inventory, manifest and every exported file's length and SHA-256 from the fetched blob bytes. Use the current file's actual byte count for each blob. Save a separate verified publication receipt. Never rerun science for a Git failure. Continue science with queued exports, retry publication separately and report any remaining actual blocker accurately.

### 9. Finish

Record scientific, archive and publication status separately. Only issue `PHASE5C_COMPLETE` after all required checks actually pass and the final receipt binds the design, parent, pilot, recovery, science, inspection, thesis, archive and publication evidence. State elapsed time, verified counts, resource pauses, last operational metadata check and its limitations. Report the four trading metrics for all three policies, the primary difference and interval, the two supporting differences, predictive evidence and the trade-matching explanation.

Return exact absolute report, TeX, PDF and accepted ZIP paths with ZIP size and SHA-256, verified commit links, exact shell commands for status, logs, review, inspection and interruption recovery, and a short recommendation. Explain what remains unanswered about a single neural network versus a mixture. Do not implement that comparison, start any later phase or alter the live experiment. Stop after verified completion.
