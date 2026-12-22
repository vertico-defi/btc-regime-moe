# Finish the existing Phase 3A experiment

**Resume and execute now in `~/TradingUni/experiments/gate_hierarchical_moe_phase3a_20261221T222741Z`.** The user authorises the remaining work through the private review ZIP and verified scoped GitHub publication. No second launch request is needed. This is a continuation, with no change to the scientific design. Work on the Linux machine containing the verified data.

Read the run's `PROTOCOL.md` in full, SHA-256 `21ac1fd7d4839c5e91d5ae426b26b920417f7e4ac5b3b0ccde4a4853192c6b63`. It governs all scientific decisions, tests, outputs and restrictions. Read local status, amendments, runbook, receipts, logs, locks and uncommitted code. The progress reference on `vertico-defi/btc-regime-moe` is `6b9332b9d341df11b18fcdd1c79bd3e1922a2d6d`. Respect verified later progress. Preserve the protocol byte for byte and save this continuation separately. No fresh run, duplicate worker, reset, protocol redesign or retraining of old phases.

The published state has input checks, 768 sampled labels, fitting and replay functions, but no complete launcher. Sixty synthetic tests were reported. **The next task is to connect the existing functions.** Do not spend the session re-planning the architecture. Retain valid receipts, check required fingerprints and rerun checks where required by the protocol or changed dependencies. No full rescan merely to reproduce an earlier log. No 2026 market observations, reserved bytes, later marks, changes to prior runs, MacroHFT, advisor files or shared environments.

## 1. Complete one restartable execution path

Inspect the completed sibling `gate_hierarchical_moe_phase2_20261221T095433Z/code/`. Adapt its working functions in the existing Phase 3A workspace. Do not execute Phase 2's runner. Its driver assumes training has already happened. This one must include fitting.

Start by wiring the real `run_phase3a.sh` entry point and driver with `--status`, `--resume` and `--publish-only`. Make each stage call the next automatically on verified success. Use a single lock, atomic receipts, durable local supervision, one low-priority CPU worker and the existing compatible interpreter. Enable assertions. Do not use Python `-O`. Run a tiny integration fixture through this same driver, including evaluation, reporting, ZIP extraction and local mock publication, before the real pilot. A fixture uses its own paths, cannot set real completion markers and cannot push to GitHub. Where parallel editing is available, split work by file ownership between orchestration, evaluation, and reporting with archive verification. Run real science serially.

| Stage | Reuse or adapt |
|---|---|
| Supervision and receipts | Phase 2 `phase2_driver.py` and `phase2_run_paths.py`, updated for Phase 3A and the two freezes |
| Fitting and selection | Existing Phase 3A `bank.py`, `allocators.py` and `compile_streams.py` |
| Pilot and production | Adapt P2 `resolver`, `year_grid`, `identity`, `pilot` and `production` to use Phase 3A `paths.run_account` |
| Evaluation | Adapt P2 `phase2_evaluate.py`, `evaluation_labels.py` and `match_phase2.py`. Use Phase 3A `forecast_scoring.score` and `paired.compute` |
| Report, ZIP and Git | Adapt P2 `phase2_report.write`, `phase2_package.package`, `phase2_package.audit` and `phase2_publish.publish`, replacing all hard-coded paths, result assumptions, tables, allowlists and completion conditions |

Write and validate the **full** `DESIGN_FROZEN.json` required by the protocol before any real fit, including the pilot. Verify `bank.design()` returns the intended design and digest. Its reader expects `status="frozen_complete"` and `code_sha256` keyed by filenames relative to `code/`. A placeholder JSON would invalidate the experiment. Freeze the complete design and actual source inventory. Separate immutable fit dependencies from reporting and Git receipts. The entire design digest participates in model fingerprints. Never rewrite a signed-off freeze for a presentation or Git change. Record repairs with a separate amendment, dependency hashes and impact analysis. Verify changed code properly and invalidate only affected artifacts.

## 2. Run the existing model functions in dependency order

For each (fold, seed), invoke these functions in this order under the driver. This is an integration map. It requires the real preconditions, receipt checks, pilot isolation and recovery logic around it.

```python
bank.fit_bank(fold, seed)
bank.build_forecasts(fold, seed)
allocators.fit_allocators(fold, seed)
compile_streams.compile_streams(fold, seed)
compile_streams.calibrate_C(fold, seed)
compile_streams.compile_E(fold, seed)
```

Run the isolated real pilot for fold 1, seed 42. The actual modules derive their roots from `__file__` and some import `P` by value. Patching just `bank.P` can split outputs between workspaces. Use an explicit consistent root through all writers or the original protocol's verified full-window fit reuse option with separate pilot receipts. Keep pilot accounts and interruption tests isolated. Use `fit_core.fit(..., interrupt_after=...)` with dedicated scratch checkpoints for an expert and N. Use `interrupt_after_trace=True` in the pilot replay recovery test. Compare uninterrupted and resumed scientific outputs, excluding timing metadata.

Bind the compiled `data/fold{fold}_seed{seed}_E.npz` to its commit digest. Use `timestamp`, `B`, `p_<arm>` and `group`. The constant `weight_K` is a four-vector. Slice time-dependent fields consistently and retain the actual annual guard. Bind the exact cutoff from the matching authenticated transform and verify against `review/preflight.json`. Do not supply labels or C-adjusted direction to trading. The account call returns **four** values.

```python
account, trace, receipt, reused = paths.run_account(
    dest, (fold, seed, arm), fingerprint,
    pilot=pilot, lo=lo, hi=hi, guard_end=year_end,
    t=t, b=b, p=p, groups=groups, grid=grid,
    cutoff=cutoff, decimal_direction=exact,
)
```

Use `phase3a_reader.read_phase3a` on committed accounts. Verify real ledger equivalence and cash at the pilot boundary, not just file existence. Follow the seven-day pilot, common flat extension, slow reference, U control and all other original checks. A synthetic pass cannot authorise production on its own.

**After pilot success, automatically finish all remaining verified fits, seal `CONFIG_FROZEN.json` and launch all 90 annual replays.** Preserve every completed key and all ten arms, including flat paths. When the first real model checkpoint and the first verified production account appear, provide progress updates with actual PID/session, log, stage, receipts, measured throughput and ETA. Never stop just to request another launch.

## 3. Carry the results through delivery

- Preserve P2's exact bounded scoring restrictions. Use E outcomes only for scoring after replay. Keep `cell='phase3a'` in both annual and daily tables for `engine.linked`. Omit seed from means. Replace all legacy arm, group, neutral-pair, no-opposite and old count assertions with the actual protocol invariants. Complete the diversity, weight, context, predictive, exit and matched-trade diagnostics. Match N against A, F, S and U. Validate U against P2 across all nine keys.
- Require 9 banks, 63 selected Adam fits, 9 K solutions, 90 scoring calibrations, 90 verified annual accounts, 30 linked paths, 32,880 account-days and 33 paired interval rows. Call `paired.compute(daily_dataframe, review_dir)`. The appendix provides a tested independent interval check. Integrate it or an equivalent verified routine. Do not drop the separate checks of annual and linked economics, attribution and thesis figures.
- Finish original sections 9–12. Generate `review/REPORT.md`, native LaTeX, figures, PDF where available and `phase3a_four_expert_review_small.zip`. Check extraction, CRC, member hashes and recomputation offline. Record external size and SHA-256. Publish the scoped verified progress and final eligible results under the existing Phase 3A run prefix on `vertico-defi/btc-regime-moe` main. Follow current `AGENTS.md` and `thesis/publication/README.md`. Fetch and verify remote blobs. Keep private records, parameters, traces and archives local. A Git retry must never rerun science.
- Stay through completion and repair recoverable errors. If a session limit is unavoidable, leave the durable driver active through the remaining stages and verify advancing progress. If genuinely blocked, provide the exact failing command, first actionable error, affected keys, attempted fixes and working recovery command. Distinguish unfinished implementation from a failed scientific check. Never claim a launch from a script or PID alone. Do not start Phase 3B.

## Appendix — independent check for the paired table

This is reusable Python source for `code/verify_daily.py`. The `check` function needs only the two CSV files, NumPy and pandas. It uses counts of sampled UTC days rather than the production bootstrap's resampled return arrays. The separate `smoke` function exercises the existing `paired.py` in a new disposable directory. It deliberately makes E4 flat for one seed. The test should pass all 33 rows with zero valid N−E4 draws. Repeat locally, reject a deliberately altered interval, and use `check` on the real extracted review files. Never mix synthetic output with production.

```python
"""Independent check of the daily-return panel and 33 paired rows. No market I/O."""
from pathlib import Path
import numpy as np
import pandas as pd

ARMS = "A E1 E2 E3 E4 F K N S U".split()
PAIRS = "N-A N-F N-K N-S N-U N-E1 N-E2 N-E3 N-E4 A-K K-F".split()
SEEDS = [42, 43, 44]
WIDTHS = (7, 3, 14)

def check(daily_path, paired_path):
    d = pd.read_csv(daily_path, float_precision="round_trip")
    dates = pd.date_range("2023-01-01", "2025-12-31")
    day = dates.to_numpy().astype("datetime64[D]").astype("int64")
    idx = pd.MultiIndex.from_product([day, SEEDS, ARMS], names=["day","seed","arm"])
    t = d.set_index(list(idx.names), verify_integrity=True).sort_index()
    if not t.index.equals(idx) or not np.array_equal(
            t["fold"].to_numpy(), np.repeat(dates.year.to_numpy()-2022, 30)):
        raise ValueError("Incomplete, extra or misassigned account-day keys")
    for name in ("quote_start_valid","quote_end_valid"):
        if not t[name].isin([True,False]).all() or t[name].groupby(level="day").nunique().max()!=1:
            raise ValueError("Invalid or inconsistent quote flag")
    for _,v in t.groupby("fold"):
        q = v.groupby(level="day").first()
        if not np.array_equal(q.quote_end_valid.to_numpy()[:-1], q.quote_start_valid.to_numpy()[1:]):
            raise ValueError("Midnight flags disagree within year")
    r = t["return"].to_numpy(dtype=float).reshape(len(day),30)
    if not np.isfinite(r).all() or (r<=-1).any():
        raise ValueError("Invalid daily returns")
    # Use daily frequencies, independently of paired.py's sampled row arrays.
    n = len(day)
    def estimates(freq):
        mu = (freq @ r)/n
        m2 = freq @ (r*r)
        ss = m2-n*mu*mu
        s = np.divide(np.sqrt(365)*mu, np.sqrt(np.maximum(ss,0)/(n-1)),
                      out=np.full_like(mu, np.nan), where=ss>0)
        # Recheck possible near-constant samples without cancellation.
        for i,j in zip(*np.where((m2>0)&(ss<=1e-8*m2))):
            a = np.repeat(r[:,j],freq[i])
            s[i,j] = np.sqrt(365)*a.mean()/a.std(ddof=1) if np.ptp(a)>0 else np.nan
        m = s.reshape(-1,3,10).mean(axis=1)
        return np.stack([m[:,ARMS.index(k.split("-")[0])] -
                         m[:,ARMS.index(k.split("-")[1])] for k in PAIRS],axis=1)
    point = estimates(np.ones((1,n),dtype=np.int64))[0]
    ref = pd.read_csv(paired_path, float_precision="round_trip").set_index(
        ["contrast","block_days"],verify_integrity=True)
    if set(ref.index)!={(k,L) for k in PAIRS for L in WIDTHS}:
        raise ValueError("Unexpected paired table keys")
    for L in WIDTHS:
        rng = np.random.default_rng(20261219)
        draws = []
        for batch in range(50):
            years = []
            for size in (365,366,365):
                lengths = np.minimum(L,size-np.arange(0,size,L))
                start = rng.integers(0,size-L+1,size=(100,len(lengths)))
                delta = np.zeros((100,size+1),dtype=np.int64)
                row = np.arange(100)[:,None]
                np.add.at(delta,(row,start),1)
                np.add.at(delta,(row,start+lengths),-1)
                years.append(delta[:,:-1].cumsum(axis=1))
            draws.append(estimates(np.hstack(years)))
        samples = np.vstack(draws)
        for j,k in enumerate(PAIRS):
            a = samples[:,j]
            valid = a[np.isfinite(a)]
            ci = np.percentile(valid,[2.5,97.5]) if len(valid) else [np.nan,np.nan]
            rr = ref.loc[(k,L),:]
            actual = [rr[c] for c in ("estimate","lower","upper","valid_draws","undefined_draws")]
            np.testing.assert_allclose(np.asarray(actual,float),
                [point[j],*ci,len(valid),5000-len(valid)],rtol=0,atol=2e-10,equal_nan=True,
                err_msg=f"Mismatch in {k} at {L} days")
    return {"days":n,"rows":len(t),"paired_rows":len(ref),"status":"pass"}

def smoke(work):
    # Use a new disposable directory only. E4 is deliberately flat for seed 44.
    import paired
    work = Path(work)
    work.mkdir(parents=True,exist_ok=False)
    days = pd.date_range("2023-01-01","2025-12-31")
    rng = np.random.default_rng(319)
    keys = pd.MultiIndex.from_product([days,SEEDS,ARMS],names=["utc","seed","arm"])
    d = keys.to_frame(index=False)
    d["day"] = d.utc.to_numpy().astype("datetime64[D]").astype("int64")
    d["fold"] = d.utc.dt.year-2022
    d["return"] = rng.normal(0.0001,0.008,len(d))
    d.loc[(d.arm=="E4") & (d.seed==44),"return"] = 0.0
    d["quote_start_valid"] = d["utc"]!=pd.Timestamp("2024-08-03")
    d["quote_end_valid"] = d["utc"]!=pd.Timestamp("2024-08-02")
    daily = work/"daily_returns.csv.gz"
    d.drop(columns="utc").to_csv(daily,index=False,float_format="%.17g")
    paired.compute(pd.read_csv(daily,float_precision="round_trip"),work)
    return check(daily,work/"paired.csv")
```
