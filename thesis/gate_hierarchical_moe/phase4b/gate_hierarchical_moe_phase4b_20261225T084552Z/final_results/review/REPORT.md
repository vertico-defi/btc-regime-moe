# Phase 4B crossed-seed robustness

Off-diagonal primary interaction: 0.0959; 95% seven-day interval [-0.0547, 0.2584]. Interpretation: inconclusive at the reported pointwise interval.

This retrospective diagnostic reuses historical dates and previously fitted upstream models. Date intervals condition on fixed fits and are pointwise; they do not establish independent confirmation or deployment readiness. Upstream row effects include the original breakout stream. Gate-seed effects include minibatch order and neural initialization.

Gross returns assume zero transaction costs, no funding, and midpoint execution. Idle dates are retained and annual paths are linked before Sharpe is computed.

The four annual configurations, 3×3 matrices, component effects, confidence intervals, account counts, trade matching, predictive and gate diagnostics are recorded in the accompanying machine-readable tables.

## Methods and chronology

The directional experts and their A-fit scalers are inherited and frozen. B runs from August 1 to November 1 of the prior year; its first 85% by elapsed time trains each gate and its last 15% validates checkpoint selection. C runs from November 1 to January 1 and fits only a positive, zero-intercept scoring slope; adjusted probabilities never enter trading. E is the following full UTC calendar year. Each supervised slice uses the 600,200 ms purge, observed first-hit labels and the original common eligible minute clock.

Each bank uses 17 standardized expert inputs. X1 gating uses 13 inputs; X2 adds eight Level-1 features for 21 inputs. Affine and neural softmax gates combine the same four expert probabilities. The upstream seed selects both the frozen bank and its matching calibrated breakout stream; the gate seed determines initialization and minibatch order. Gate training uses float64 Adam, batch 512, learning rate 0.001, a 300-epoch cap and selection by validation loss with 20 non-improving epochs. The p20 screen, directional thresholds, delayed midpoint fills, barriers and timeout use the frozen historical rules.

The registered B-fit, B-validation and C hit counts by fold are respectively (8467, 567, 4893), (2213, 1286, 2321) and (8729, 504, 7237). Full feature definitions, coverage and independently audited support appear in the feature-support table.

## Linked trading metrics

Mean across paths within each named group; return and drawdown are decimal fractions. The nine crossed paths share market dates.

| Condition | Gate | Group | Paths | Gross return | Sharpe | Max drawdown | Turnover |
|---|---|---|---:|---:|---:|---:|---:|
| X1 | A | diagonal | 3 | 0.4047 | 0.5969 | 0.2321 | 27328.0 |
| X1 | A | off_diagonal | 6 | 0.3772 | 0.5761 | 0.2415 | 27319.0 |
| X1 | A | all | 9 | 0.3864 | 0.5830 | 0.2384 | 27322.0 |
| X1 | N | diagonal | 3 | 0.2258 | 0.3974 | 0.2630 | 27336.7 |
| X1 | N | off_diagonal | 6 | 0.2971 | 0.4763 | 0.2808 | 27351.7 |
| X1 | N | all | 9 | 0.2734 | 0.4500 | 0.2748 | 27346.7 |
| X2 | A | diagonal | 3 | 0.2417 | 0.4350 | 0.2648 | 27332.0 |
| X2 | A | off_diagonal | 6 | 0.2684 | 0.4627 | 0.2548 | 27327.3 |
| X2 | A | all | 9 | 0.2595 | 0.4535 | 0.2582 | 27328.9 |
| X2 | N | diagonal | 3 | 0.2719 | 0.4673 | 0.2703 | 27349.3 |
| X2 | N | off_diagonal | 6 | 0.2729 | 0.4589 | 0.2599 | 27390.3 |
| X2 | N | all | 9 | 0.2726 | 0.4617 | 0.2634 | 27376.7 |

## Paired uncertainty

Intervals use 5,000 common-date block draws per block length, resampled within year, with fitted paths fixed. Undefined draws are reported and intervals are conditional on finite draws if any are undefined.

| Block days | Off-diagonal estimate | Lower | Upper | Valid | Undefined |
|---:|---:|---:|---:|---:|---:|
| 7 | 0.0959 | -0.0547 | 0.2584 | 5000 | 0 |
| 3 | 0.0959 | -0.0690 | 0.2589 | 5000 | 0 |
| 14 | 0.0959 | -0.0449 | 0.2591 | 5000 | 0 |

Seven-day component contrasts:

| Contrast | Estimate | Lower | Upper | Valid | Undefined |
|---|---:|---:|---:|---:|---:|
| T_diag | 0.2318 | 0.0500 | 0.4297 | 5000 | 0 |
| T_all | 0.1412 | -0.0054 | 0.2999 | 5000 | 0 |
| N_change_off | -0.0175 | -0.1392 | 0.1143 | 5000 | 0 |
| A_change_off | -0.1134 | -0.2627 | 0.0269 | 5000 | 0 |
| D1_off | -0.0998 | -0.2700 | 0.0606 | 5000 | 0 |
| D2_off | -0.0038 | -0.1784 | 0.1655 | 5000 | 0 |
| row42_excess | 0.5833 | 0.2213 | 0.9530 | 5000 | 0 |
| column42_excess | 0.0663 | -0.1003 | 0.2342 | 5000 | 0 |
| pair42_interaction | 0.2724 | -0.1636 | 0.6954 | 5000 | 0 |

## T matrix

Rows are upstream seeds 42, 43, 44; columns are gate seeds 42, 43, 44.

| Upstream | 42 | 43 | 44 |
|---:|---:|---:|---:|
| 42 | 0.6953 | 0.3563 | 0.5386 |
| 43 | -0.1848 | -0.0058 | -0.0221 |
| 44 | 0.0458 | -0.1582 | 0.0060 |

## N_change matrix

Rows are upstream seeds 42, 43, 44; columns are gate seeds 42, 43, 44.

| Upstream | 42 | 43 | 44 |
|---:|---:|---:|---:|
| 42 | 0.2667 | 0.0561 | 0.2771 |
| 43 | -0.2484 | -0.0394 | -0.1180 |
| 44 | 0.0844 | -0.1560 | -0.0174 |

## A_change matrix

Rows are upstream seeds 42, 43, 44; columns are gate seeds 42, 43, 44.

| Upstream | 42 | 43 | 44 |
|---:|---:|---:|---:|
| 42 | -0.4287 | -0.3001 | -0.2615 |
| 43 | -0.0636 | -0.0337 | -0.0959 |
| 44 | 0.0386 | 0.0023 | -0.0234 |

## D1 matrix

Rows are upstream seeds 42, 43, 44; columns are gate seeds 42, 43, 44.

| Upstream | 42 | 43 | 44 |
|---:|---:|---:|---:|
| 42 | -0.7848 | -0.7798 | -0.5537 |
| 43 | 0.1348 | 0.0585 | 0.2731 |
| 44 | 0.1090 | 0.2180 | 0.1277 |

## D2 matrix

Rows are upstream seeds 42, 43, 44; columns are gate seeds 42, 43, 44.

| Upstream | 42 | 43 | 44 |
|---:|---:|---:|---:|
| 42 | -0.0894 | -0.4235 | -0.0151 |
| 43 | -0.0500 | 0.0527 | 0.2509 |
| 44 | 0.1548 | 0.0598 | 0.1336 |

## Stability and diagnostics

The six off-diagonal interactions have 3 positive, 0 zero, 3 negative and 0 undefined values; median 0.0118, range [-0.1848, 0.5386]. Year-by-year, omit-one-year, row, column and seed-exclusion matrices are in `tables/descriptive.json`.
- 2023 mean off-diagonal interaction: 0.1106.
- 2024 mean off-diagonal interaction: -0.0563.
- 2025 mean off-diagonal interaction: 0.2923.
- e42_only: mean 0.4474 across 2 pairings.
- g42_only: mean -0.0695 across 2 pairings.
- neither42: mean -0.0902 across 2 pairings.
Across 108 within-cell comparisons, matched same-side entries total 457367, simultaneous opposite entries 37, and unique entries 34534 left / 35026 right. These overlapping contrasts are descriptive, not an additive Sharpe decomposition.
Gate diagnostics contain 324 screened/all-minute records; the unweighted mean of defined largest-weight summaries is 0.4828. Selection histories, saturation, predictive reliability, breakout-mask disagreements and trade exit/timeout statistics are in the accompanying tables.
The inherited X1 fixed-weight p20 benchmark is contextual only: 3 linked upstream paths, each counted once; its mean linked Sharpe is 0.4374.

## Research interpretation

The present interval does not establish a positive interaction; a hierarchy should be treated as an open research question rather than a confirmed improvement. No later experiment is authorized by this report.
