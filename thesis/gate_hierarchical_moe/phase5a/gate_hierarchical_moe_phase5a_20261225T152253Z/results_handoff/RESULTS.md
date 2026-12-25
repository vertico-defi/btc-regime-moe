# Phase 5A results handoff

**Scientific results are available; the protocol-required inspection entry point remains unresolved.** The figures below are retrospective, gross of transaction costs and funding, and conditional on fixed fitted models. Shared dates recur across seed pairs.

## Linked trading outcomes

Means across nine linked crossed-seed pairs; gross return and maximum drawdown are fractions. Turnover is summed across the three linked years.

| Configuration | Gross return | Sharpe | Maximum drawdown | Turnover |
|---|---:|---:|---:|---:|
| X1 A | 0.3864 | 0.5830 | 0.2384 | 27322.0 |
| X1 N | 0.2734 | 0.4500 | 0.2748 | 27346.7 |
| X1H A | 0.3305 | 0.5334 | 0.2461 | 27369.3 |
| X1H N | 0.2833 | 0.4704 | 0.2699 | 27331.3 |

## Paired seven-day bootstrap comparisons

Intervals use the same historical dates across models and 5,000 draws. All are pointwise intervals; only DH_all is the registered primary.

| Contrast | Estimate | 95% interval |
|---|---:|---:|
| DH_all | -0.0631 | [-0.2139, +0.0697] |
| DH_off | -0.0645 | [-0.2270, +0.0747] |
| D0_all | -0.1330 | [-0.3010, +0.0214] |
| D0_off | -0.0998 | [-0.2700, +0.0606] |
| GN_all | +0.0203 | [-0.0603, +0.0968] |
| GN_off | -0.0015 | [-0.0920, +0.0852] |
| GA_all | -0.0496 | [-0.1443, +0.0434] |
| GA_off | -0.0367 | [-0.1347, +0.0624] |
| I_all | +0.0699 | [-0.0415, +0.1875] |
| I_off | +0.0352 | [-0.0856, +0.1524] |

DH is nonlinear minus affine with HMM context; D0 is the corresponding price-only gap. GN and GA compare each gate with and without HMM context; I = DH − D0. The primary interval includes zero, and the interaction interval also includes zero. A positive interaction can result from a weaker affine gate.

## Annual sensitivity

Each row is the mean of nine annual seed-pair accounts. Annual Sharpes are descriptive and are not averaged to obtain the linked Sharpe above.

| Year | Configuration | Gross return | Sharpe | Maximum drawdown | Turnover |
|---:|---|---:|---:|---:|---:|
| 2023 | X1 A | 0.0118 | 0.2398 | 0.1617 | 7876.0 |
| 2023 | X1 N | 0.0066 | 0.1547 | 0.1836 | 7932.9 |
| 2023 | X1H A | 0.0199 | 0.1028 | 0.1709 | 7924.0 |
| 2023 | X1H N | -0.0019 | 0.1619 | 0.1699 | 7909.3 |
| 2024 | X1 A | 0.5243 | 1.8289 | 0.1539 | 9988.0 |
| 2024 | X1 N | 0.5081 | 1.8122 | 0.1613 | 9977.8 |
| 2024 | X1H A | 0.5071 | 1.8638 | 0.1468 | 9991.6 |
| 2024 | X1H N | 0.5299 | 1.8165 | 0.1694 | 9984.0 |
| 2025 | X1 A | -0.1418 | -0.4511 | 0.2336 | 9458.0 |
| 2025 | X1 N | -0.1396 | -0.7378 | 0.2704 | 9436.0 |
| 2025 | X1H A | -0.1468 | -0.5319 | 0.2417 | 9453.8 |
| 2025 | X1H N | -0.1644 | -0.7089 | 0.2655 | 9438.0 |

Leaving out one upstream seed changes DH_all from -0.1803 to +0.1218; leaving out one gate seed gives -0.1012 to -0.0429. Fold-specific E-state occupancy ranges from 0.037 to 0.549; state identifiers are not aligned across folds.

Across 54 unique-bank expert pairs, forecast correlations range from 0.921 to 0.989; directional disagreement ranges from 0.039 to 0.111. These pairs share dates and are not independent replications.

Across nine unique fold/upstream packages, 282,674 of 4,637,280 eligible origins pass p20. At 91,861 of those, the expert convex hull permits at least two assumed-flat actions; 651 permit both directions. This bounds instantaneous action reachability, not profit or subsequent path differences.

For states supported in both validation and evaluation, the validation-selected expert remained the evaluation winner in 6 of 45 repeated gate-seed rows (2 of 15 unique bank/state cells). Its mean evaluation log loss exceeded the equal mixture by 0.000637. This is descriptive and does not establish a causal regime effect.

## Trade matching

Mean annual comparison counts across 27 fold/seed cells. Unique fills are reported jointly across both sides of each comparison; occupied counts indicate a unique fill when the other account was occupied. These are aggregate counts, not individual trade records.

| Comparison | Common same-side fills | Unique fills, both sides | Unique fills while other occupied | Opposite-side simultaneous fills |
|---|---:|---:|---:|---:|
| X1H_N_minus_A | 4206.9 | 702.8 | 453.1 | 0.07 |
| X1H_minus_X1_A | 4408.5 | 297.8 | 192.4 | 0.22 |
| X1H_minus_X1_N | 4354.0 | 405.0 | 267.6 | 0.00 |
| X1_N_minus_A | 4167.3 | 775.6 | 508.1 | 0.63 |

## Evidence and limits

The logged stage sequence spans 3.37 hours from its first entry to the final verified stage; this is not a measurement of total project wall time. The recorded inventory comprises 3 selected HMM fits from 9 starts, 54 inherited controls, 54 new gates, 108 annual accounts, 36 linked accounts, 39,456 daily returns, 10 contrasts and 30 intervals.

The compact review archive omits private prices, labels, fitted checkpoints and individual ledgers; its offline verifier cannot independently recreate those excluded inputs. The HMM representation, memory and added gate capacity change together, so the results do not isolate a causal regime effect. A future study should evaluate genuinely complementary experts against matched controls on a previously untouched evaluation period.

The original scientific and report receipts remain intact. Automatic approval review rejected replacing the frozen launcher; the required original inspection entry point is not yet available.
