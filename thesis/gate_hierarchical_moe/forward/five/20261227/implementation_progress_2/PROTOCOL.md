# Gate BTC/USDT | Preserve the original results, audit storage and deploy five paper portfolios

**Standalone Kali execution brief · 27 December 2026**

## 1. Assignment and limits

Read this document in full. It replaces both the earlier expansion plan and earlier five-account instructions. This is the only handoff file needed. Use the existing verified local infrastructure under `<PROJECT_ROOT>/experiments`. Do not ask for an earlier download or a second launch message.

Work in this order.

1. Check service identity and disk health. Save a small, verified thesis snapshot of the original 18 portfolios immediately, even if the replacement cannot launch.
2. Run a low-priority storage audit. Deliver a numbered savings proposal. **No deletion is authorized.**
3. Build, test and pilot the five-account successor while protecting the running experiment. If all safeguards pass, carry out the authorized reversible handover. Enroll exactly five accounts in total, validate live inference and leave them running.
4. Save the original cohort’s final results at the retirement boundary, verify the archive procedure, deliver local documentation and publish only the sanitized implementation.

The accompanying user message authorizes retirement solely under section 7. It also permits limited local, read-only access to the original paper journal for reporting, verification, transition safety and preservation. This supersedes older metadata-only restrictions for those purposes. Keep the report and audit private. Do not read unrelated account data, feed observations into training, change live thresholds, start Phase 6B, touch MacroHFT, connect a public website or interrupt unrelated processes.

Do not delete, truncate, move, prune, overwrite or compress any existing data in place. Do not clean caches, change database settings, run VACUUM, disable guards, install system packages or transfer data to cloud storage. Never remove SQLite journal, WAL or SHM files. Preserve frozen scripts, manifests, prior work, configuration, checkpoints, receipts, failed checks and the original prospective record. Any future removal requires separate approval of specific listed items. This task must never execute a pending cleanup automatically.

Use `<PROJECT_ROOT>/experiments/gate_moe_forward_five` as a separate versioned successor workspace. Resume a verified matching run without overwriting artifacts, resetting balances or duplicating workers. Use a single orchestration command and durable stage receipts for resume. Recheck mutable facts before each transition. Use a distinct local evidence directory outside cleanup candidates, preferably `<PROJECT_ROOT>/thesis_evidence/gate_forward_original18/<UTC-cutoff>/`. Keep interim and final versions separately.

## 2. First protect the machine and identify the original service

- Inspect the actual installation, service manager, executable, user, working directory, uptime, roster, autostart, active writer identity, lock, heartbeat, disk availability, clock and resource pressure. Expected sources are `gate_moe_forward` and `gate_moe_forward_expanded`. The original user unit is likely `gate-moe-paper.service`. Never act on a historical PID. Identify feed or dashboard dependants. If the original is already stopped, preserve its last valid evidence and establish why before any launch. Do not revive the abandoned expansion.
- Use `umask 077`, a verified compatible CPU interpreter, explicit trusted imports, `-I -B` on all Python commands and children, no bytecode writes and one numerical thread per process. Keep historical work, scans, compression and compilation at nice +15 and idle I/O where available. Sample the applicable guard roughly every two seconds. Defer background work on stale heartbeat over 3 s, active swap, under 2 GiB available memory, clock problems or stricter existing pressure limits. Resume after three healthy samples. Never pause or signal the active trading writer for an audit.
- Preserve the larger of **20 GiB** and any stricter applicable disk floor. Budget even the first small report. If space is critical, prioritize the compact numeric record and report the exact constraint. Never create an unbounded copy on a nearly full disk. Separate the health checks for the original service, transitional standby and eventual production service.

## 3. Preserve the short prospective study before cleanup or retirement

### Capture it twice

**Interim** — Capture the latest consistent committed state on initial inspection. Complete and verify the numerical export, LaTeX tables and PDF before planned retirement. If resources block later deployment, still deliver the verified report as far as safely possible.

**Final** — After clean retirement capture the exact last committed state, including any additional decisions between snapshots. Reconcile the change. Never present an interim snapshot as final. Keep an unsuccessful transition or resumed legacy run as a separate documented period. Never delay the successor’s safe activation for typesetting. Preserve the closing checkpoint identity immediately and finish the final report under the guard.

Use the actual historical roster. Expect 3A F, A, N, S and 3B Aj, Nj with seeds 42, 43 and 44, six methods and 18 distinct accounts. Verify the stored signature, balances, thresholds, training lineage and dates. Keep the original native screens in this report. Never substitute the successor’s p15 or p20 screens or choose a favorable cutoff. If unexpected rows occur, preserve and flag them, explain discrepancies and resolve before retirement.

Inspect the verified `statement.py`, `account.py`, `monitor.py` and supported report command. Prefer a short read-only, query-only SQLite transaction with a single consistent cutoff. Read the checkpoint, signature, events and needed marks from the same commit, then release the reader promptly. Never use `immutable=1` on a live file, pin a long WAL reader, copy a running database by ordinary file copy, or infer the full run from a terminal screenshot. Avoid full tape scans on the active database. If a separate consistent copy is necessary, use the supported SQLite backup mechanism only when resource-safe. Keep all private data local. The recipe should be reproducible from the archived journal.

### Required thesis tables

Write an English, thesis-ready section titled **Short prospective paper-trading evaluation of the original six strategies**. Establish that each deployed model and decision rule was fixed before its reported first decision. Call it prospective out-of-sample evidence only to the extent supported by timestamps and provenance. Disclose any interventions, changes or prior data exposure. Treat the results as descriptive. Keep this study separate from historical walk-forward replays, the reserved historical evaluation and the new five-account cohort.

| Output | Required contents |
|---|---|
| Table 1, six methods | Phase and method, number of seeds, mean end equity in USDT, mean gross return in %, mean maximum drawdown in %, mean turnover, mean closed trades and daily Sharpe status. Give seed dispersion or range for returns. Split columns across panels if needed. |
| Table 2, all 18 accounts | Method, seed, start balance, cash, marked equity, final position, gross return, annualized Sharpe where meaningful, maximum drawdown, turnover and closed trades. Retain identical paths as separate rows. |
| Coverage note | First on-time decision and exact committed cutoff in UTC, elapsed duration, full daily return count, partial days, missed slots, missing midnight marks, late decisions where recorded, outages, exceptional states and open or pending positions. Note shared feed and dates. |
| Supporting files | Full-precision account and summary CSV plus JSON, dated valid daily returns and availability flags, metric definitions, reproducible local export command, source identities, verification results and SHA-256 manifest. |

Use the registered accounting and report conventions.

- Account return is marked equity divided by verified starting equity minus one, including unrealized P&L when markable. Report signed percentages. Compare cash plus marked open P&L with equity. Never fabricate a sale or use cash as the equity of an unmarked open account.
- Maximum drawdown is the largest peak-to-trough fraction of marked wealth using the original fine grid and running high-water mark. Use the authenticated checkpoint and verify independently on the retired record where feasible. Disclose any limit on independent reconstruction. Turnover is the sum of absolute changes in unit positions. Reconcile entries, exits, pending state, closed counts and turnover against the journal.
- Returns, drawdown and turnover include partial days. Use only consecutive valid marked UTC midnights after warm-up for daily returns. Include idle days. Do not bridge missing marks. Annualized Sharpe is √365 times the mean daily return divided by its sample standard deviation, with zero risk-free rate. With fewer than two observations or zero sample deviation it is undefined. For fewer than 30 daily returns display a dash and the count in the main table with an explicit small-sample note. If defined, retain the descriptive computed value with a small-sample flag in the private appendix and numerical export. Never annualize a few hours of observations as daily evidence.
- Calculate each metric per account before equally averaging seed-level metrics. Report valid counts and missing reasons. Keep an undefined metric missing. Do not pool all accounts as independent samples or confuse mean account drawdown with drawdown of a portfolio of accounts. The seeds share one market history. Explain that midpoint paper execution omits fees, spread charges, slippage and funding. Draw no superiority or significance conclusions from a few days.
- Reconcile against the original report at the **same cutoff**, allowing only display rounding. Independently validate the six means, 18 keys, dates and accounting using full precision. If live reports advance, compare a frozen common checkpoint. Preserve gaps and unresolved issues explicitly.
- Produce `original18_section.tex` for inclusion, tables with labels and captions, a standalone wrapper and `original18_report.pdf`. Compile without shell escape in the guarded workspace, inspect for clipped content, verify reloaded tables and manifest, and print the actual six-row summary and absolute paths to the user. Protect this compact evidence from any later cleanup. A summary is insufficient to reconstruct the original market path.

## 4. Storage audit and approval list

Run a metadata-first, read-only scan of the TradingUni filesystem and relevant user-owned research caches. Start with the largest allocations. Do not inspect unrelated private documents. Count allocated blocks on the target filesystem, avoid traversing symlinks or unrelated mounts, and handle hard links, shared extents, sparse files, snapshots, inaccessible scopes and deleted-but-open files. Explicitly label uncertain reclaimable amounts. Do not double-count nested paths or savings across categories.

Review the original shared `paper.sqlite3` and sidecars, logs, the abandoned expansion including `tmp/synthetic`, old stress tests and pilots, temporary extraction directories, redundant downloads and ZIPs, intermediate forecasts, duplicated feature matrices, obsolete checkpoints and failed runs. Include package download caches for Conda, pip and npm when applicable. Check active jobs, manifests, receipt dependencies, downstream callers, reproducibility and offline needs. Some synthetic fixtures remain referenced by verification receipts. GitHub exports omit private data. Neither a filename nor a published commit proves a file disposable.

Classify each item as A reproducible scratch, B verified redundant copy, C potential lossless archive, D scientific dependency, E active-service dependency or F unresolved. Protect D–F. A–C are proposals only. Produce local `STORAGE_AUDIT.md` and `CLEANUP_OPTIONS.json` with stable item numbers, exact paths, filesystem, allocated bytes, net recoverable GiB, required temporary space, evidence, retained copy or regeneration method, risks, proposed action, dependencies and projected free space. Give a ranked, non-overlapping approval list, summed by category. Separate immediate options from options possible only after retirement. Record current free space, headroom and the smallest eligible set that could cover a measured launch shortfall. No destructive commands should run.

Aim for **60 GiB free**, exploring whether **40–50 GiB** can be recovered. These are planning goals. Do not require them for deployment if the real guard passes. Never count future savings or a stopped writer as currently free disk. Report the proposal promptly and continue all independent work while awaiting any separate cleanup decision.

### Resource decision

Recheck space before costly steps, pilot, standby, handover, archive and during operation. Measure durable five-policy growth, log growth, other writers, temporary allocation, WAL and checkpoint peaks and unexplained filesystem depletion separately. Include simultaneous legacy and successor operation when relevant. Avoid double counting. Do not extrapolate a single peak or divide the old 33-policy estimate by account count. Retain historical guard requirements and a conservative measured 24-hour operating allowance plus safe drain/recovery space above the floor. Report observation duration, assumptions, uncertainty, peak, sustained MiB/day, runway and exact deficit. If data are insufficient, continue bounded monitoring under the guard. If space blocks a step, keep the original safe and continue feasible work. Do not require a separate launch instruction once verified capacity exists.

## 5. Frozen successor roster

Use the last scheduled development deployment, fold 3, with seed 42 for every genuine seed dimension. This is the first registered seed, fixed for simplicity. In 5B and 6A it identifies the inherited breakout package. Keep deterministic directional components deterministic. Never optimize seed choice, create 15 portfolios, average signals across seeds or select from live results.

| Stable ID | Historical policy | Breakout minimum | What makes it different |
|---|---|---:|---|
| VOL | 5B E4 | 20% | One interpretable continuation expert responding to a recent shock in expanding volatility |
| NET | 3C S@p15 | 15% | One unrestricted directional neural network, with no expert router |
| FIX | 3C F@p15 | 15% | Equal 25% weights on the four frozen 3A directional experts |
| GATE | 3C N@p15 | 15% | Nonlinear market-dependent weights on the exact same four experts as FIX |
| REG | 6A H | 20% | Six economic heads with state-specific gains learned using hard training membership and mixed at inference using filtered HMM probabilities |

The 3C variants use the original 3A forecasts with a fixed 0.15 breakout screen. Do not substitute the original live native cutoff. VOL is 5B E4, distinct from 3A E4. REG uses filtered probabilities at inference, no argmax routing. Keep all internal heads, neutral slots, masks, support fallbacks and original reductions. One portfolio can evaluate several internal heads.

The primary live comparison is GATE minus FIX on matched complete UTC dates. Verify both use identical four expert outputs, feature order, breakout, rules and timing. Only aggregation varies. Record raw-call disagreements, availability and matched fills. NET is the single-network comparator. VOL and REG use different rules from the p15 group. Comparisons across these families describe whole strategies. This deployment uses one predetermined seed and offers no new multi-seed inference.

## 6. Implement, verify and pilot all five

Reuse the existing adapters, compact-storage work, tests and tooling where verified. Use the simplest durable storage that passes. Enforce an allowlist before inference, with five independent balances and no hidden accounts, extra seeds, duplicate reference group or automatic expansion. Compute common features and forecasts once where identical. Replace old workload checks only in the successor. Retain the old tests as historical evidence. Do not run 33-, 621- or 639-account workloads.

### Historical parity and time integrity

1. Bind the actual local accepted 3A/3C, amended 5B and final 6A artifacts and ancestors by receipts. Include validated 4A precision handling, approved 5A corrections, transforms, support masks, gains, HMM, weights, calibration and exact execution settings. Verify before loading. Use restricted weight readers and disable NumPy pickle. The compact reports are references only.
2. Bound all historical market reads, windows, hashes and fallbacks strictly before 2026-01-01 00:00 UTC, millisecond `1767225600000`, before I/O. Never cross into reserved tails, including November. Separately authorized prospective journal reporting and fresh incoming public observation are the only exceptions for forward records. No fitting, tuning, recalibration, live selection, backfilling, retrospective correction of missed calls or threshold changes.
3. For each policy verify at least 96 distributed valid origins from its selected full-year stream plus targeted near-threshold, gap, abstention, direction, eligibility, L1 and state cases. Compare one-at-a-time causal reconstruction to saved forecasts and independent calculations. Reconstruct the filter from an authenticated causal start with intervening minutes. Require exact masks, calls and reason codes. Preserve exact checks where registered. Otherwise use authenticated tolerances, including original forward absolute limits of 1e-6 breakout and 1e-12 direction for the relevant models. Resolve discrepancies at source. Never replay stored future predictions as live inference.

### Live simulation contract

- Use one shared public Gate spot BTC_USDT order-book stream for the successor. Reuse the verified public client and verify its current subscription during the pilot. No private APIs, exchange accounts, wallets, keys, order placement or credentials. Capture exchange and arrival times, update ID, best bid and ask with their sizes from the same valid message. Reject malformed, stale, future, backward or invalid books. Never mix feeds.
- Use 100 ms UTC slots. Require exchange time ≤ receive time ≤ slot and exchange age ≤ 2,000 ms. Log reconnects, rejected updates and missed slots. Respect the original 18,001 consecutive valid slots, 31 exact minute endpoints, source lookbacks, precise prior-minute L1 calculations, log midpoint differences and original normalizations. One decision per eligible minute. Preserve each eligibility mask and a reason for missing data.
- REG uses the frozen six-state HMM. Start with its initial prior at the first eligible minute and after eligibility discontinuities. Propagate and update causally with current emissions even while occupied or abstaining. No smoothing, midnight reset or 2025 posterior initialization. Use the original six-by-six gains, scales and state support. Apply the sigmoid per head and state before mixing by filtered probabilities, then retain the original equal-weight six-head reduction including neutral heads.
- Record features, conditional expert forecasts, applicable weights or posteriors, calibrated breakout b, raw conditional direction p, joint probabilities `[b*p, b*(1-p), 1-b]`, eligibility, raw call, action, state and reason. Check all probabilities and weights. If the screen passes, long at p ≥ 0.55 and short at p ≤ 0.45. Otherwise abstain. No direct reversal, pyramiding or same-tick re-entry. Keep blocked calls distinct from fills.
- Require the complete cohort decision and intents strictly before t + 100 ms. Suppress new entries together on incomplete or late batches. Continue risk management. Enter at the valid t + 100 ms midpoint or cancel. Preserve signed fill quantity, ±0.5% inclusive fill-relative barriers, 6,000 subsequent slots and ten-minute expiry. Final-slot hits take precedence. Retain original next-slot exit latency, missed-entry cancellation and first-valid-recovery exit during exposure gaps. Never invent marks or fills. Gross paper accounting only.
- Use an exclusive writer lock and durable transaction boundaries for slots, forecasts, intent, event IDs, account state, high-water marks and recovery cursor. Reject incompatible resumes. Handle outages without duplicated decisions, orders or fabricated history. Defer nonessential work under pressure and protect open risk. Bound log and temporary growth without discarding evidence.

### Verification before switching

Run real CLI entry points with production flags. Test scenarios end to end including a mismatched model, future-data invariance, gap resets, simultaneous orders, late decisions, durable commit interruptions, duplicate writers, stale locks, safe shutdown, dashboard detachment and a failed handover with rollback in isolation. Keep test, pilot and production stores distinct.

Stress the actual five-policy path with at least 1,000 instrumented decision batches in accelerated replay, real-time pacing checks, concurrent writes, checkpoints and the dashboard. Measure p50, p95, p99, maximum, missed slots, writer backlog, CPU, RSS and storage. Investigate prior long-write conditions and stalls spilling into the next minute. Target p99 under 75 ms and require zero ≥100 ms decision batches in the acceptance rehearsal. Retain all other applicable operational checks.

Run a separate live public-feed pilot with at least 60 seconds of uninterrupted valid slots, full feature warm-up and three consecutive on-time joint minute batches. Recompute the pilot inputs, outputs and actions independently. Verify graceful shutdown, actual process exit, released locks, integrity and restart recovery on the pilot. Never promote pilot balances, filter state or data. Seal the verified code, guard, roster, configurations, parity checks, pilot and rollback plan before transition.

## 7. Single reversible transition

1. Keep the 18 running throughout preparation. Verify the interim thesis package first. Warm the fresh production successor in data-only standby with its own single feed, no portfolio actions and enough capacity for overlap. Check service dependencies and clock health again. Record prior user-service startup settings and tested rollback commands. Stop the switch if it would break the original’s dependants.
2. Prefer an existing supported entry-drain control so open positions finish normally. Otherwise verify a fresh committed all-flat state with no pending actions and sufficient time to stop safely before the next possible entry. Check for races. Do not patch the old worker, force exits, cancel orders to manufacture a boundary or kill a process. If there is no safe boundary, continue guarded observation while feasible and preserve the original.
3. Use only supported graceful controls for the identified original paper service. Reversibly prevent its unintended autostart, without deleting or overwriting its unit, modifying system-wide settings or touching other services. Verify actual exit, released locks, committed final positions and pending actions, final cutoff and restart behavior. A printed STOPPED flag alone is insufficient. Capture closing evidence. If an action raced with shutdown, do not enroll the five. Follow the verified safe recovery path.
4. Switch from monitoring the original heartbeat to verifying its retirement and the successor heartbeat. Enable only one successor production writer, preferably `gate-moe-paper-five.service`. Start all five flat with **10,000 simulated USDT each** at the same first eligible on-time UTC decision T0 after verified retirement. Never carry balances or bridge the old and new results. Preserve every gap and interrupted start.
5. Verify three consecutive on-time joint production minutes, all 15 expected decision records, valid inputs, independent recomputation of the first batch and next-slot consequences. Abstentions are valid. Open, close and reopen the dashboard while checking that the writer and quotes advance. Verify one production writer, five independent accounts, one shared feed and no legacy restart. Leave the verified successor running. Distinguish tested terminal, logout and reboot persistence.
6. If activation fails before enrollment, first verify no successor production writer can trade, then restore the original through its tested controls when safe. After enrollment protect open positions and use successor recovery. Never run two production rosters to compensate for failures. Recheck transition state after any interruption, including uncertain commit status. Do not relaunch a healthy service for a missing receipt.

## 8. Archive, documentation and publication

**Retired cohort.** Finish the final section 3 export. Establish a lossless compressed archival procedure for the complete original journal, supporting records, configuration, code and manifest. Only after confirmed retirement, if enough space exists for both an additional archive and a separate trial restore above all operating margins, create a private archive at a new path and test the restore in isolation. Include any required SQLite sidecars as a consistent set, verify checksums, restored SQLite integrity, last checkpoint and grid time, roster, event counts, final balances and regenerated tables. Never run the restored service. Keep the originals intact. If capacity is insufficient, supply the procedure, peak-space estimate and blocker. Never claim recovery was tested or bytes were freed without evidence. A deferred archive does not invalidate a healthy deployment. It prevents removal of original evidence.

**User interface.** Supply a five-row terminal dashboard showing timestamp, feed quality, account, state, action, equity, gross return, drawdown, turnover and alerts. Support drill-down to inputs, weights, probabilities, calls and outcomes. Include a matched-date performance report using the original daily conventions and reporting small samples. Create five short local website descriptions with limitations and paper disclosures. Keep website and external telemetry disconnected.

**GitHub.** Follow `AGENTS.md` and `thesis/publication/README.md` in `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS on `main`. Publish only reviewed, sanitized code, tests, generic table templates, documentation and protocol under a separate versioned forward path. Use the established scoped dry run, clean checkout and fast-forward workflow. Verify path scope, ancestry and all exported blobs by fresh fetch. Never publish actual prospective tables, private accounts, balances, decisions, live records, local paths, audit lists, secrets, datasets, archives, checkpoints, journals or logs. Publication failures get a separate pending receipt and retry. Never rerun or disrupt trading for publication.

## 9. Return evidence to the user

Report progress with actual commands and PIDs as available. Do not end after planning, tests or a background launch. Proceed automatically through all authorized stages. Give separate statuses for thesis capture, storage, pilot, deployment, archive, and GitHub. Include the following in the final response.

- Six-row results summary and coverage, whether interim or final, number of accounts, flagged data issues, and absolute paths to LaTeX, PDF, numerical tables and verification manifest.
- Numbered cleanup options, estimated net savings, actual free space, remaining guard margin, measured storage growth and any exact shortfall. Explicitly confirm that no existing data were deleted.
- Legacy status and retirement cutoff, actual successor PID, policies, live data health, T0, observed joint decisions, verification counts, latency and independent checks. Give tested copyable commands for dashboard, drill-down, performance, status, logs, verification, restart and rollback.
- Archive and restore status, sanitized GitHub links and verified export counts. If blocked, identify what remains running, what is preserved, the precise failing check and the minimum decision or resource needed.

Use `FORWARD_FIVE_VERIFIED` only for a fully verified five-account operational transition with the original safely retired. Do not equate this operational flag with deletion authority, archive completion, thesis verification or publication.

## Published historical references

- [Phase 3C three-seed table](https://github.com/vertico-defi/btc-regime-moe/blob/33ea0eda35081691676e4bf04221c2e7ccfa6859/thesis/gate_hierarchical_moe/phase3c/gate_hierarchical_moe_phase3c_20261223T181655Z/review/tables/seed_summary.json)
- [Phase 5B report](https://github.com/vertico-defi/btc-regime-moe/blob/72cb53a2813898d5244c252871668b5cae47a717/thesis/gate_hierarchical_moe/phase5b/gate_hierarchical_moe_phase5b_20261226T110718Z/final_results/review/REPORT.md)
- [Phase 6A report](https://github.com/vertico-defi/btc-regime-moe/blob/14774a952e3d3f45688feae9760f2c4c94a25f27/thesis/gate_hierarchical_moe/phase6a/gate_hierarchical_moe_phase6a_20261226T213001Z/final_results/review/REPORT.md)
