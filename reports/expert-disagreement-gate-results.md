# Exploratory expert-disagreement gate

The [protocol](expert-disagreement-gate-protocol.md) and [calibration fits](expert-disagreement-calibration.json) were committed before scoring. All four models use identical scoring timestamps; negative differences favor the disagreement gate. Seven-day intervals jointly resample calendar dates, with seeds grouped within dates.

| Fold | Calibration origins | Scoring origins | Generalist | Original router | Constant | Disagreement gate | Gate − constant [95%] | Gate − original [95%] | Gate − generalist [95%] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 85,929 | 176,132 | 28.1470 | 28.1471 | 28.1498 | 28.1516 | +0.00186 [+0.00072, +0.00298] | +0.00452 [+0.00217, +0.00700] | +0.00459 [+0.00008, +0.00912] |
| 2025-10-01 | 85,454 | 175,720 | 39.3394 | 39.3357 | 39.3361 | 39.3382 | +0.00210 [-0.00019, +0.00439] | +0.00253 [+0.00056, +0.00435] | -0.00117 [-0.00295, +0.00060] |
| 2026-01-01 | 84,733 | 170,335 | 37.2554 | 37.2528 | 37.2507 | 37.2529 | +0.00223 [+0.00077, +0.00362] | +0.00009 [-0.00461, +0.00488] | -0.00250 [-0.00757, +0.00266] |
| 2026-04-01 | 84,161 | 174,771 | 24.6911 | 24.6918 | 24.6915 | 24.6946 | +0.00312 [+0.00080, +0.00588] | +0.00277 [-0.00003, +0.00608] | +0.00353 [+0.00082, +0.00668] |
| pooled | 340,277 | 696,958 | 32.3283 | 32.3270 | 32.3272 | 32.3295 | +0.00233 [+0.00133, +0.00334] | +0.00249 [+0.00078, +0.00416] | +0.00114 [-0.00105, +0.00326] |

[Aggregate JSON](expert-disagreement-gate-results.json) includes direct gate-versus-original and gate-versus-generalist intervals, weights and per-seed counts. Forecast records remain local.

The disagreement gate was worse than its calibration-fitted constant on the pooled scoring dates by 0.00233 USDT, with the paired interval entirely above zero. Its point estimate was worse in all four quarters; three quarterly intervals exclude zero. The gate's calibration MAE was lower than the constant's in all twelve fits, but that did not carry to the later scoring dates. This is an exploratory development result, not a fresh confirmation.
