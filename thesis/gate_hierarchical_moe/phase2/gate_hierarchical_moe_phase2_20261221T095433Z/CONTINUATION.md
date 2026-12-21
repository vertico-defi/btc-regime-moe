# Finish the existing Phase 2 run

Resume now in `~/TradingUni/experiments/gate_hierarchical_moe_phase2_20261221T095433Z`. This is a continuation of that run through the final review, archive and approved GitHub delivery. The original, local `PROTOCOL.md` is authoritative for the science. Its SHA-256 is `5d621442cbc2684a337c857297e74aa5c990a50348996b2638fe2de54b044906`. Read it in full along with `STATUS.md`, `status.json`, `RUNBOOK.md`, `AMENDMENTS.md`, the stage configs, receipts, and current logs. Use commit `7cf3d4da15b4910b2a32be2de52310bbbbb8d7bb` as the progress reference. Respect verified later progress. Do not start a parallel worker, create a new experiment, rerun healthy fits, or invoke `run_gate_fits.sh` as the launcher. It only fits gates.

The immediate deliverable is a working continuation from the saved forecast streams. Finish the missing execution and review stages in this session. Advance automatically after each verified milestone. Preserve every scientific rule and historical artifact. No access to 2026 or any reserved observation, including read-ahead, later labels or valuations. No changes to MacroHFT, other jobs, shared packages, earlier phases or advisor materials. Continue with the original bounded one-worker resource policy.

## 1. Confirm the starting state once

Check the lock and live workers, hashes and exact stage dependencies. The existing run has six stage configurations but still needs a complete frozen configuration. Reconcile the 49 verified grid months, sampled label scan, three sets of head parameters, three K fits, 36 iterative gate records, 81 scoring-only C calibration keys and nine streams with their stored receipts. These are preparation counts. The 81 calibrations are unrelated to the 81 trading accounts. Do not rerun valid preparation just to recreate a log.

Write `review/TRAINING_REVIEW.md` now with a prominent interim label and links to the receipts. Use each local `heads/fold{fold}.json` to report active training hits, class counts, gains, derivatives at zero and original validation losses. Include gate checkpoint epochs, cap hits and actual fit support. Publish only sanitised aggregates. Recheck the constrained boundary optimum directly from frozen A-fit features and labels by verifying the derivative at zero and convexity, without updating any fit. In `signals.py` the boundary branch returns `second_method_difference=0` directly. Do not cite that field alone as an independent solver check.

An estimated M gain of zero is a valid result. It makes pM exactly 0.5. For a trend weight a the mixture becomes `0.5 + a*(pT-0.5)`. It can reduce confidence or suppress a trade. It cannot change the side. Keep the primary N minus A comparison and all controls unchanged. Do not force activity, change thresholds, extend training or replace an expert.

## 2. Implement the missing path from saved streams to the review

Build a single restartable `run_phase2_remaining.sh` and a small driver in this same workspace, with preflight, freeze, pilot, production, evaluation, reports, packaging and publication. Write status and monitor commands to the runbook. Integrate the existing code instead of reimplementing its simulator.

- Read `data/fold{fold}_seed{seed}_streams.npz` with `allow_pickle=False` after checking `review/E_stream_verification.json` and `E_STREAM_CONFIG.json`. The fields are `timestamp`, `B`, `group`, `I`, `D`, `N_weight` and `p_{arm}`. Use the exact saved calibrated breakout and **raw** conditional direction. Preserve the float64 comparison to the full-precision `training_hit_prevalence` in the matching verified Phase 1 transforms. Never recompute the cutoff from these streams.
- Use `code/decision_stream.py` for the nine arm IDs. Use `code/replay_adapter.py::replay_arrays`, the audited bounded grid slice and decimal resolver pattern in `code/verify_adapter_reference.py`. Bind to the correct fold, seed, pilot flag, bounds, year guard, source hashes and threshold. Do not pass evaluation labels to the simulator.
- Fix a prospective integration failure before production. The adapter returns `cell=phase2`, `mode=phase2`, `breakout_mode=calibrated`, `direction_mode=raw`. The original `engine.read_path` parses a two-digit 1F cell, so reloading a Phase 2 account through it raises `KeyError: 'p'`. This is a compatibility issue, not evidence that the earlier run failed there. Keep the reference reader intact. Use a Phase 2 reader, as illustrated in the appendix. Never falsify cell metadata to placate the old reader.
- Use `engine.save` in an isolated result directory for each key. Require the final commit marker and hashes, rebind to the exact inputs, and call `verify_account` before counting a path. Test a nonempty account, a flat account, different policy or pilot flags, corrupt hashes and interruption between writes. Quarantine partial writes, preserve forensic evidence and restart an uncommitted inexpensive replay from flat. Do not skip by file existence.
- Before a Phase 2 pilot or performance inspection, persist the full `CONFIG_FROZEN.json` required by the original protocol, with exact dependencies on the existing stage hashes, corrected reader, implementation, estimator, analysis, policy and 81 expected keys. Record the actual time of this freeze. Disclose that training outcomes, including the neutral M result, were known beforehand. Preserve earlier stage freezes. Never backdate a freeze, introduce a performance-selected rule or silently invalidate a checkpoint. Verify causal invariance, the test suite and both required interruption paths. Test training recovery in a disposable pilot fixture without overwriting production fits.
- Once the required implementation and checks pass, launch the actual Phase 2 pilot using the existing fold 1, seed 42, all nine arms and first seven UTC days of 2023. Retain the annual guard, extend by whole days until a common flat boundary, follow the protocol's flat-account fallback and slow-reference checks. The recorded three-trade 1F adapter test is not this pilot. Compare interrupted and uninterrupted results exactly apart from timing. Preserve separate pilot and production keys.
- After pilot success launch all 81 annual replays automatically. Keep 27 linked paths and 29,592 daily records if complete. Do not drop flat or duplicate arms. Record advancing counts, timings, measured ETA, terminal checks and live status. If the run must outlive the session, start a persistent supervisor that also runs evaluation, reporting and archive verification. Verify real progress before returning its exact PID or session, log path, monitoring and recovery commands. A plan, test count or newly written script is not completion.

## 3. Report the identified question

Check exact paired N=N0 and A=A0 forecasts, signal masks, orders, fills, exposures, equity and daily returns within every fold and seed. Compare economic content rather than elapsed times, arm names or per-file hashes. Check no active opposing forecasts and no mixture entries opposite a nonneutral trend. A discrepancy needs investigation. The independent U classifier is outside this identity.

For the M-only arm expect flat equity, zero turnover, return and drawdown, undefined Sharpe, and hence undefined N minus M. Preserve those daily rows. Never impute zero for undefined Sharpe. Keep all other defined contrasts. Where defined, N minus N0 and A minus A0 and the interaction must equal zero. N minus A must equal N0 minus A0. A zero-width interval from duplicate paths is an algebraic identity. Report any N minus A advantage as evidence about context-dependent selection of trend opportunities on reused development years. Two-way strategy switching remains untested.

Use `code/paired_phase2.py` with all required columns and an independent recomputation from the exported daily file. Complete sections 8 and 9 of the original protocol, including three block widths, uncertainty, support, event matching, expiry and gap attribution, calibration, figures and all four trading metrics. Explicitly document undefined cases and reconcile every exceptional day. Create `review/REPORT.md`, `review/results_section.tex`, native tables and figures, a standalone PDF when compilation is available, and `phase2_strategy_gate_review_small.zip` at the run root. Verify CRC, manifest, clean extraction and offline recomputation. Print their absolute local paths, archive size and hash.

Use the current `AGENTS.md` and `thesis/publication/README.md` in the isolated `vertico-defi/btc-regime-moe` checkout. Publish only approved text files at milestones through the allowlisted publisher to the same Phase 2 run on `main`. Preserve checkpoints, trading records, raw data, private paths and ZIPs locally. Confirm fetched remote blobs and commit URLs. A Git issue must not block research. If materially blocked, finish independent tasks and report the exact failing command, error and affected scope. No Phase 3 or new model.

## Appendix | Reference reader for the local implementation

Use this as a starting point for `code/phase2_reader.py` with the reviewed Phase 2 modules. Check imports resolve to the intended files. The expected key is (fold, seed, arm). The caller must pass the correct sliced, verified stream and a fingerprint derived from the actual frozen inputs, with pilot and production isolated. The example verifies a committed account. It does not launch a replay. Re-run local integration tests against the actual installed environment.

```python
from pathlib import Path
import numpy as np
import engine
from verify import verify_account

def read_phase2(dest, key, fingerprint, *, pilot, lo, hi, guard_end,
                t, b, p, groups, grid, cutoff, decimal_direction):
    dest = Path(dest)
    def require(ok, field):
        if not ok:
            raise ValueError("Phase 2 result failed verification / " + field)
    marker = engine.get(dest / "COMMIT.json")
    account = dest / "COMPLETE.json"
    trace = dest / "decision_trace.npz"
    require(bool(fingerprint) and marker["input_hash"] == fingerprint, "input hash")
    require(marker["account_sha256"] == engine.sha(account), "account hash")
    r = engine.get(account)
    require(r["frozen_sha256"] == fingerprint and r["complete"] is True, "completion")
    require(r["trace_sha256"] == engine.sha(trace), "trace hash")
    require((r["fold"], r["seed"], r["arm"]) == tuple(key), "key")
    require(r["pilot"] is bool(pilot), "pilot flag")
    require((r["start"], r["end"], r["guard_end"]) == (lo, hi, guard_end), "time")
    require((r["cell"], r["mode"], r["breakout_mode"], r["direction_mode"])
            == ("phase2", "phase2", "calibrated", "raw"), "policy")
    tr = engine.load(trace)
    for name, value in (("timestamp", t), ("B", b), ("direction", p), ("group", groups)):
        require(np.array_equal(tr[name], value), name)
    receipt = verify_account(r, tr, grid, cutoff, decimal_direction)
    require(receipt["status"] == "pass", "accounting")
    return r, tr, receipt
```

Synthetic check for local Codex to repeat. Use a single 2023 UTC day of 864,000 slots starting at the fold boundary, a decision every 60 seconds, b=0.4, cutoff=0.15, annual guard, group 3 for the first 100 decisions and 0 thereafter. Start the midpoint at 100 and set slots 775 onward to 101. First set p=0.5 throughout for a flat M fixture. For the second fixture set p[1]=0.7 and p[13]=0.4, using zero-based minute indices. Expect two fills of entry orders, a long exit after a barrier crossing and a short exit after expiry. For both, save and reload. Reject a changed pilot flag, guard, direction, breakout, account bytes, trace bytes or missing commit marker. This checks persistence and key binding only. The real pilot is still required.

