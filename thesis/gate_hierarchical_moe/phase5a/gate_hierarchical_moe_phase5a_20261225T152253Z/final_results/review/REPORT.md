# Phase 5A causal regime information

Primary DH_all (7-day blocks): -0.0631, 95% interval [-0.2139, 0.0697], 5000 valid draws.

Retrospective development on 2023–2025; intervals condition on fitted models and shared historical dates. Returns are gross, zero-cost, no funding, and midpoint-based. Statistical HMM states are fold-specific and are not causal market labels. HMM representation, memory and gate capacity change together.

| Condition | Gate | Mean gross return | Linked Sharpe | Fine-grid maximum drawdown | Turnover |
|---|---|---:|---:|---:|---:|
| X1 | A | 0.3864 | 0.5830 | 0.2384 | 27322.0000 |
| X1 | N | 0.2734 | 0.4500 | 0.2748 | 27346.6667 |
| X1H | A | 0.3305 | 0.5334 | 0.2461 | 27369.3333 |
| X1H | N | 0.2833 | 0.4704 | 0.2699 | 27331.3333 |

## Registered seven-day comparisons

| Contrast | Estimate | Lower | Upper | Valid | Undefined |
|---|---:|---:|---:|---:|---:|
| DH_all | -0.0631 | -0.2139 | 0.0697 | 5000 | 0 |
| DH_off | -0.0645 | -0.2270 | 0.0747 | 5000 | 0 |
| D0_all | -0.1330 | -0.3010 | 0.0214 | 5000 | 0 |
| D0_off | -0.0998 | -0.2700 | 0.0606 | 5000 | 0 |
| GN_all | 0.0203 | -0.0603 | 0.0968 | 5000 | 0 |
| GN_off | -0.0015 | -0.0920 | 0.0852 | 5000 | 0 |
| GA_all | -0.0496 | -0.1443 | 0.0434 | 5000 | 0 |
| GA_off | -0.0367 | -0.1347 | 0.0624 | 5000 | 0 |
| I_all | 0.0699 | -0.0415 | 0.1875 | 5000 | 0 |
| I_off | 0.0352 | -0.0856 | 0.1524 | 5000 | 0 |

## Interpretation and limitations

The primary comparison is the nonlinear-minus-affine gap with the same HMM inputs. GN and GA separately measure changes against the corresponding inherited price-only gates; I is their difference. An interaction may reflect changes in either arm. Six states and the shared historical support were prespecified, and no new expert or breakout model was trained. State-specific expert rankings were sealed using B-validation before E trading. The common support inherits the earlier L1-availability restrictions even though L1 is not an input here.

Full matrices, state-support flags, preselected expert scores, decision reachability, trade matching, annual risk, source limitations and all 30 intervals are in the accompanying machine-readable tables. The midnight drawdown figure is illustrative; reported maximum drawdown uses fine-grid annual extrema.
