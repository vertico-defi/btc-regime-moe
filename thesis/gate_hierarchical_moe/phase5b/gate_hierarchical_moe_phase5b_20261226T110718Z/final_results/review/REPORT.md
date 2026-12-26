# Phase 5B: expert complementarity

Primary K6 minus preselected S linked Sharpe: 0.1786; seven-day 95% interval [-0.0821, 0.4413], 5000/5000 finite draws.
Supplementary raw conditional log-loss K6 minus S: -0.0012; interval [-0.0016, -0.0008].

All values are retrospective, gross and zero-cost; undefined Sharpe values remain undefined. See the registered tables for all seeds, years, comparisons, support and diagnostics.

| Policy | Gross return | Sharpe | Maximum drawdown | Turnover |
|---|---:|---:|---:|---:|
| E1 | -0.2234 | -0.4234 | 0.4090 | 13672.0000 |
| E2 | 0.0000 | undefined | 0.0000 | 0.0000 |
| E3 | 0.0000 | undefined | 0.0000 | 0.0000 |
| E4 | 0.2916 | 0.6578 | 0.1353 | 10048.6667 |
| E5 | 0.0000 | undefined | 0.0000 | 0.0000 |
| E6 | 0.0000 | undefined | 0.0000 | 0.0000 |
| F4 | 0.0163 | 0.1032 | 0.1869 | 5627.3333 |
| Z6 | 0.0164 | 0.1105 | 0.1322 | 2085.3333 |
| F6 | 0.1291 | 0.5825 | 0.1184 | 2049.3333 |
| K4 | -0.0528 | -0.0302 | 0.2901 | 13198.0000 |
| K6 | -0.1448 | -0.2448 | 0.3394 | 13045.3333 |
| ACT6 | 0.0662 | 0.2285 | 0.2117 | 8502.6667 |
| OP | 0.2445 | 0.4374 | 0.2680 | 27258.0000 |
| OL | 0.3595 | 0.5586 | 0.2186 | 28098.0000 |
| S | -0.2234 | -0.4234 | 0.4090 | 13672.0000 |

## Registered comparisons

| Contrast | Estimate | Lower 95% | Upper 95% | Finite draws |
|---|---:|---:|---:|---:|
| SH01 | 0.1786 | -0.0821 | 0.4413 | 5000/5000 |
| SH02 | 1.0060 | -0.2815 | 2.2468 | 5000/5000 |
| SH03 | -0.8274 | -2.0266 | 0.4536 | 5000/5000 |
| SH04 | -0.3540 | -1.3115 | 0.6805 | 5000/5000 |
| SH05 | 0.4721 | -0.0515 | 0.9991 | 5000/5000 |
| SH06 | 0.0072 | -0.9915 | 0.9541 | 5000/5000 |
| SH07 | 0.4793 | -0.4850 | 1.3698 | 5000/5000 |
| SH08 | -0.2146 | -0.4352 | -0.0017 | 5000/5000 |
| SH09 | -0.3342 | -1.5399 | 0.8518 | 5000/5000 |
| SH10 | 0.0240 | -1.4626 | 1.3886 | 5000/5000 |
| LL01 | -0.0012 | -0.0016 | -0.0008 | 5000/5000 |

## Frozen experts and selection

| Fold | Expert | Scale | Gain | A-fit active | A-validation active loss |
|---:|---|---:|---:|---:|---:|
| 1 | E1 | 0.5421 | 0.2127 | 20078 | 0.6806 |
| 1 | E2 | 1.5234 | 0.0000 | 9667 | 0.6931 |
| 1 | E3 | 1.1218 | 0.0000 | 3030 | 0.6931 |
| 1 | E4 | 0.9273 | 0.2071 | 6884 | 0.6784 |
| 1 | E5 | 0.7049 | 0.0367 | 34841 | 0.6926 |
| 1 | E6 | 0.6130 | 0.0622 | 6831 | 0.6920 |
| 2 | E1 | 0.5917 | 0.3533 | 38993 | 0.6454 |
| 2 | E2 | 1.5599 | 0.0000 | 18427 | 0.6931 |
| 2 | E3 | 1.1610 | 0.0000 | 5939 | 0.6931 |
| 2 | E4 | 0.9993 | 0.2959 | 13611 | 0.6598 |
| 2 | E5 | 0.7337 | 0.0538 | 66289 | 0.6907 |
| 2 | E6 | 0.6381 | 0.0647 | 12432 | 0.6951 |
| 3 | E1 | 0.6131 | 0.4125 | 48143 | 0.6754 |
| 3 | E2 | 1.5674 | 0.0000 | 22388 | 0.6931 |
| 3 | E3 | 1.1709 | 0.0000 | 7420 | 0.6931 |
| 3 | E4 | 1.0057 | 0.3309 | 16979 | 0.6834 |
| 3 | E5 | 0.7235 | 0.0730 | 81159 | 0.6920 |
| 3 | E6 | 0.6384 | 0.0583 | 15660 | 0.6938 |

Fold 1 preselected E1 on B-fit. 

Fold 2 preselected E1 on B-fit. 

Fold 3 preselected E1 on B-fit. 

Fold 1 K4 weights: 1.0000, 0.0000, 0.0000, 0.0000.

Fold 1 K6 weights: 1.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000.

Fold 2 K4 weights: 1.0000, 0.0000, 0.0000, 0.0000.

Fold 2 K6 weights: 1.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000.

Fold 3 K4 weights: 0.8203, 0.0507, 0.0507, 0.0783.

Fold 3 K6 weights: 0.8077, 0.0000, 0.0000, 0.0000, 0.1923, 0.0000.

## Support and trading diagnostics

Across the matched historical clocks the high-volatility state's posterior mass share among screened observed hits was 0.8941; short-window legacy support covered 0.0971. These are fractional posterior masses, not independent event counts.
The tables preserve state-by-state support, all 15 expert pairs, neutral-adjusted ablations, matching categories, exit reasons and timeouts. Reachability is an assumed-flat upper bound and does not establish predictive skill.

## Method and limitations

Six fixed, interpretable signals were fitted only on chronological A-fit hits. Constant allocations and the single-expert selection used B-fit hits; C calibration was scoring-only. Trading used raw probabilities, the frozen p20 screen, midpoint fills and no costs. The three seeds share the same historical dates and are not independent histories. Confidence intervals are pointwise and conditional on the fitted models. Sparse states, neutral experts, flat accounts and unavailable exit-time posteriors are retained. Results do not establish live or after-cost profitability.

The complete registered diagnostic, fit, score and interval tables are in `tables/`; the figures are in `figures/`.
