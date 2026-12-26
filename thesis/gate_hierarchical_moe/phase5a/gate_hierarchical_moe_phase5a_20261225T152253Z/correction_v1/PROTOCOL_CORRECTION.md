# Gate BTC/USDT Phase 5A · Annual return correction and historical inspection

**Codex handoff for the existing Kali run** · 26 December 2026

Use this document only when the user explicitly authorizes this reporting correction and operational amendment. Work on one existing run. This is a retrospective correction to saved evidence. Do not start a new experiment, select a model, tune any parameter, or launch Phase 5B.

## 1. Scope and protection

Run root on Kali

```bash
cd "$HOME/TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z"
```

Read the original `PROTOCOL.md`, the fold-3 count erratum, freeze, actual receipts and the existing inspection addendum. Identify active processes and previous correction attempts before writing. Use the existing resource-protected, isolated, bytecode-disabled Python environment for all work. Preserve the guard limits, including disk reserve. Observe service identity and heartbeat metadata only. Protect all 18 forward portfolios, MacroHFT, other jobs and previous experiments. No live data, 2026 market observations, reserved outcomes, exchange access, or account credentials. Historical inputs for this task are verified saved development artifacts only.

**The frozen launcher was rejected for replacement by automatic approval review. Respect that decision.** Leave the launcher, source inventory, original freeze, configuration, receipts, reports, prior archives, staged successor and Git history untouched. Do not add a module inside the frozen tree, redirect its imports, activate an overlay, or substitute a patch for approval. The previous command remains unavailable. Any approval requirement that still applies to an additive correction must be honored. Work in a new sibling directory named `correction_v1/` inside the run root, outside the frozen runner and original `review/`, or resume an authenticated identical correction there. Keep all existing evidence immutable. The existing external inspector may append only its own operational logs and guard records as already authorized. If the run's actual freeze covers a proposed new path, use an isolated sibling workspace outside that freeze and document the path.

**No HMM fit, expert training, gate fit, calibration, forecast regeneration or replay.** No new market reads or change to the original estimands. Recompute summary statistics only. Do not run any legacy verification command that overwrites existing receipt files. A legacy completion marker alone cannot establish that historical inspection works.

## 2. Authenticate before computing

The source checks below refer to different versions of the same review bundle. Match actual bytes, manifests, internal file sizes and safe paths. Compare the authenticated numerical content across versions and with the locked local results. Resolve differences explicitly. If a ZIP was intentionally superseded and is missing, use its authenticated recorded identity and verify the underlying preserved contents, stating what could and could not be rehashed. Never invent missing evidence.

| Artifact | SHA-256 |
|---|---|
| Original compact ZIP, 1,231,852 bytes, 145 members | `87f56a28a6a940cafff094e5ef2ec8213328c94f3bb2935e62388cbfef1f7820` |
| Expanded synthesis ZIP, 1,679,300 bytes, 225 members per GitHub receipt | `f2fbe7f7bf82e7f17dd4d17424a707d1bc316ef39f1b69c8932f5aa7ec1b05e6` |
| Original `numeric/canonical.npz` | `766b4501c80f55a7fcaf4db4af9de496614ce5e9b1399c16320787498e2c7944` |
| Frozen design | `54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9` |
| Original `phase5a_runner/src/report5a.py` | `bf20a439d16f8f7173dc4a013e038c7a41355838575331d4cafa0692bab40c06` |
| Original `review/tables/annual_metrics.json` | `efb2db929b399af20246e366d8e6c8707afca124d796f6691c2be91cf9cb3313` |

The expanded ZIP was referenced by the results handoff at `synthesis_v2/review/phase5a_regime_gate_review_small.zip`. Check rather than assume that location. The uploaded original provided the numerical evidence for this handoff. Its source, annual table, linked summary and interval table matched the published versions byte for byte. The expanded ZIP's bytes were not part of this independent review.

## 3. Correct the annual gross return calculation

At line 58 of [the original report generator](https://github.com/vertico-defi/btc-regime-moe/blob/c8131666e7428e4a289374f02af5bf5879a0030c/thesis/gate_hierarchical_moe/phase5a/gate_hierarchical_moe_phase5a_20261225T152253Z/final_results/src/report5a.py#L58), `d` has axes `[day, upstream seed, gate seed, condition, arm]`. Indexing `d[:, :, ci, ai]` fixed the gate seed and condition and left both arms mixed. This produced a 3 × 2 array of compounded returns. Every one of the 12 reported annual gross means matches that erroneous calculation. The published [annual table](https://github.com/vertico-defi/btc-regime-moe/blob/c8131666e7428e4a289374f02af5bf5879a0030c/thesis/gate_hierarchical_moe/phase5a/gate_hierarchical_moe_phase5a_20261225T152253Z/final_results/review/tables/annual_metrics.json) and [results handoff](https://github.com/vertico-defi/btc-regime-moe/blob/46b90977d7b5e9a2afb70e2c1748ae28a5ea08de/thesis/gate_hierarchical_moe/phase5a/gate_hierarchical_moe_phase5a_20261225T152253Z/results_handoff/RESULTS.md) carry those values.

Use `d[:, :, :, ci, ai]` or `d[..., ci, ai]`. Compound daily returns within each of the nine seed pairs first. Then average those nine returns with equal weights. Use the original UTC calendar, disjoint year masks and zero-cost conventions. Do not compound a cross-seed average daily series. Never compute linked return from the product of three annual cross-seed means.

The following independent numerical reference ran successfully on the original ZIP. It is a check for the additive correction. Never import or execute bundled code just to open a ZIP. Authenticate paths and use NumPy with `allow_pickle=False`.

```python
def annual_reference(dates, daily, extrema):
    """Read-only reference. Inputs come from authenticated numeric/canonical.npz."""
    import math
    import numpy as np
    if daily.shape != (1096, 3, 3, 2, 2) or extrema.shape != (3, 3, 3, 2, 2, 5):
        raise ValueError("unexpected axes")
    expected = np.arange(np.datetime64("2023-01-01"), np.datetime64("2026-01-01"))
    np.testing.assert_array_equal(dates.astype(str), expected.astype(str))
    if not np.isfinite(daily).all() or np.any(daily <= -1) or not np.isfinite(extrema).all():
        raise ValueError("invalid input")
    result = {}
    for y, year in enumerate((2023, 2024, 2025)):
        d = daily[np.char.startswith(dates.astype(str), str(year))]
        for ci, condition in enumerate(("X1", "X1H")):
            for ai, arm in enumerate(("A", "N")):
                ret = np.prod(1.0 + d[:, :, :, ci, ai], axis=0) - 1.0
                if ret.shape != (3, 3):
                    raise ValueError("both seed axes required")
                checked = []
                for i in range(3):
                    for j in range(3):
                        one = d[:, i, j, ci, ai]
                        r = math.prod(1.0 + float(v) for v in one) - 1.0
                        terminal = float(extrema[y, i, j, ci, ai, 2])
                        if abs(r - ret[i, j]) > 2e-10 or abs(1 + r - terminal) > 2e-10:
                            raise ValueError((year, condition, arm, i, j))
                        checked.append(r)
                result[year, condition, arm] = math.fsum(checked) / 9
    return result
```

### Acceptance values

Compute every field from the saved evidence. Use the rounded values here solely to identify mismatches. Column Δ is corrected minus original gross return in percentage points. X1 uses the four frozen price experts and a price-only gate. X1H adds six filtered HMM probabilities to the gate. A denotes affine and N denotes nonlinear. Drawdown uses the supplied fine-grid extrema.

| Year | Model | Gate | Published | Corrected | Δ (pp) | Sharpe | Max DD | Turnover |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 2023 | X1 | A | +1.1825% | +3.2043% | +2.0218 | 0.2398 | 16.17% | 7,876.0 |
| 2023 | X1 | N | +0.6555% | +1.2708% | +0.6154 | 0.1547 | 18.36% | 7,932.9 |
| 2023 | X1H | A | +1.9870% | +0.5277% | -1.4593 | 0.1028 | 17.09% | 7,924.0 |
| 2023 | X1H | N | -0.1946% | +1.4478% | +1.6424 | 0.1619 | 16.99% | 7,909.3 |
| 2024 | X1 | A | +52.4348% | +52.5994% | +0.1647 | 1.8289 | 15.39% | 9,988.0 |
| 2024 | X1 | N | +50.8138% | +51.9447% | +1.1309 | 1.8122 | 16.13% | 9,977.8 |
| 2024 | X1H | A | +50.7146% | +54.2400% | +3.5254 | 1.8638 | 14.68% | 9,991.6 |
| 2024 | X1H | N | +52.9944% | +52.0499% | -0.9445 | 1.8165 | 16.94% | 9,984.0 |
| 2025 | X1 | A | -14.1765% | -12.0268% | +2.1497 | -0.4511 | 23.36% | 9,458.0 |
| 2025 | X1 | N | -13.9649% | -17.8465% | -3.8815 | -0.7378 | 27.04% | 9,436.0 |
| 2025 | X1H | A | -14.6777% | -13.7176% | +0.9601 | -0.5319 | 24.17% | 9,453.8 |
| 2025 | X1H | N | -16.4379% | -17.1674% | -0.7295 | -0.7089 | 26.55% | 9,438.0 |

### Required verification

1. Confirm the original faulty slice reproduces all 12 superseded means. Treat this as a negative control only. Add a synthetic test with unique values across both seeds, model and arm, plus seed-axis permutation tests. Require the exact nine keys for every configuration per year.
2. Independently reconcile all 108 compounded returns to terminal wealth minus one from the annual extrema and the original private annual records. Check the 54 inherited controls against Phase 4B by exact year, upstream seed, gate seed, condition and arm. Preserve the 2e−10 absolute economic tolerance. Inspect the first difference if anything fails.
3. Recheck all remaining annual fields, 36 linked paths, 39,456 dated returns and all 30 registered bootstrap records from the original frozen daily panel. Reconcile all 10 contrasts for blocks 7, 3 and 14, with 5,000 paired draws per block size and the registered seed and batch order. No refitting or new selection. The original annual Sharpe, drawdown and turnover means matched the uploaded panel. All linked metrics and intervals matched in the independent computation. Seven-day DH_all was −0.0630900411 with interval [−0.2139026190, +0.0696525112]. The interaction was +0.06992957 with interval [−0.04151824, +0.18754282]. Verify those claims on the actual local run.
4. Trace all downstream consumers of the faulty annual fields, including handoff, figures, thesis, prose, derived rankings and public data. Mark superseded fields precisely. The published thesis synthesis main table uses linked values and need not change those numbers. Its reference to the annual table should point to the correction. In 2023 X1H N changes sign and in 2024 X1H A overtakes X1H N. Report any other changed interpretation. Do not infer a treatment effect from one year's ranking.
5. Produce versioned corrected JSON and CSV, before/after table, handoff, report erratum, includable LaTeX table and compiled PDF with no shell escape. Inspect the layout. Provide a compact, separately named private review ZIP with corrected tables, all relevant prior context, the exact numerical panel and extrema, provenance, source, tests, updated offline verification and explicit links between versions. Freeze the correction source before acceptance and use a separate verifier. Check CRC, exact manifest, clean extraction, isolated rebuild and independent per-account to annual and linked reductions. The new verifier must reject a fixture with the old annual return bug. Preserve all old ZIPs. Keep the final ZIP hash in a separate receipt.

## 4. Document an operational amendment without modifying the frozen runner

If the user authorizes this handoff as written, the only amended operational requirement is accepting the already separate guarded inspector as the supported historical inspection command. The registered command `bash phase5a_runner/launch.sh inspect ...` remains unavailable because `src/inspect5a.py` was absent in the original manifest. Record both facts. Never assert that the original command passed.

Inspect and verify the [existing inspector](https://github.com/vertico-defi/btc-regime-moe/blob/b6659b1494b841d509d1c8c6aa7310d5fe6e37a6/thesis/gate_hierarchical_moe/phase5a/gate_hierarchical_moe_phase5a_20261225T152253Z/inspection/README.md), its sources, verification hashes and later checks. Confirm they correspond to this run and that the inspector will use only authenticated historical artifacts under the guard. If verified, exercise the supported command from the actual run directory.

```bash
bash inspection/inspect.sh --fold 1 --bank-seed 42 --gate-seed 43 --condition X1H --arm N --event entry --last 10
```

Verify a known UTC lookup, entry, blocked and abstention cases, inherited diagonal and crossed controls and X1H. Compare the actual fields against sealed local records, including q, weights, forecasts, accessible actions and account state. Test reserved-date rejection without loading any reserved data. Check failure on altered hashes with an isolated fixture only. Do not disclose any individual row externally. Verify the frozen runner's 88 files and original scientific evidence hashes before and after the amendment. Keep this optional-path acceptance separate from numerical validation.

## 5. Publication and final status

Only if authorized by the accompanying message, publish the sanitized additive correction and inspection documentation to `vertico-defi/btc-regime-moe`, HTTPS, branch `main`. Follow the current repository `AGENTS.md` and `thesis/publication/README.md` using an isolated clean checkout and exact allowlist. Add only a clearly indexed `correction_v1/` under the existing Phase 5A run's publication directory. Include a correction notice naming superseded paths, corrected aggregates, human-readable handoff, TeX, source, tests and sanitized verification summary. Preserve all original exports. Avoid publishing private paths, raw data, individual records, daily panels, checkpoints, live observations, credentials, PDFs, ZIPs or operational logs. Verify fetched commit ancestry, changed path scope, manifest and every exported blob. Publication failure never triggers a scientific rerun.

Produce separate, versioned correction and inspection acceptance receipts with actual timestamps. Bind the original scientific evidence, amendment authorization, corrected evidence, guards, archive and publication verification. Reconcile any previous completion marker with the original unresolved requirement. Report exactly which original and amended requirements passed. Declare acceptance under this amendment only when all original scientific requirements and all amended obligations have passed. Do not issue an unqualified original-protocol completion claim. If a requirement remains open, give the precise outstanding check. No repeated attempts to change the frozen launcher.

Return the corrected table, the impact on the conclusions, affected files, an exact supported inspection command, local corrected TeX/PDF and archive paths, size, hash, new verified GitHub link and evidence limits. No additional study is authorized.
