# Phase 1C: conditional mean-reversion diagnostic

The prespecified pooled validation R minus S log-loss difference on disagreement hits is **0.00000000**, with the conditional seven-day block interval **[0.00000000, 0.00000000]** (18,461 hits; 5,000/5,000 defined draws). All fitted reversion gains are exactly zero, so R and S are the same fitted forecast, the reversion mixture coefficient is unidentified, and the zero-width interval is mechanical. This does not establish that the underlying displacement Z has no conditional information under a different model.

The three original A fitting/validation counts reproduce exactly. F and W are successive portions of the original A fitting window, with the strict 600.2-second purge at their boundary. No new boundary hit removals occurred. Input chronology, groups, volatility medians and software are in `CONFIG_FROZEN.json`, `SPLITS.json`, and `GROUP_THRESHOLDS.json`. No B/C/E forecast, test, trading simulation, HMM or neural training was used.

## Fitted gains

| Population | Trend F1 | Reversion F1 | Trend F2 | Reversion F2 | Trend F3 | Reversion F3 |
|---|---:|---:|---:|---:|---:|---:|
| disagree | 0.190653 | 0.000000 | 0.227992 | 0.000000 | 0.288735 | 0.000000 |
| agree | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| all | 0.158191 | 0.000000 | 0.189922 | 0.000000 | 0.244489 | 0.000000 |
| disagree_low | 0.484904 | 0.000000 | 0.609003 | 0.000000 | 0.911657 | 0.000000 |
| disagree_high | 0.137649 | 0.000000 | 0.180728 | 0.000000 | 0.237889 | 0.000000 |
| agree_low | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| agree_high | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |

All 21 reversion fits were at the nonnegative boundary; the 21 mixture fits are `neutral_unidentified`. Trend gains are zero for the agreement populations, so neither fitted expert provides a nonneutral direction there. Volatility-split groups are exploratory. Derivatives, shrinkage coefficients, W losses, support and exact cuts are in the CSVs.

## Primary disagreement validation scores

| Fold | Hits | Trend log loss | Neutral/reversion log loss | S = R log loss | Trend directional accuracy |
|---:|---:|---:|---:|---:|---:|
| 1 | 4,897 | 0.682628 | 0.693147 | 0.683810 | 57.63% |
| 2 | 2,870 | 0.642760 | 0.693147 | 0.642760 | 73.31% |
| 3 | 10,694 | 0.675352 | 0.693147 | 0.675352 | 61.49% |

Across 18,461 validation hits, pooled trend, neutral/reversion, and S/R log losses are 0.672215, 0.693147 and 0.672529. Trend is nonneutral on all 18,461; the fitted reversion forecast is exactly 0.5 on all 18,461. For accuracy only, a tie at 0.5 is assigned to lower; all neutral predictions are ties and their apparent accuracy is not directional skill. Stable-logit expert losses and clipping counts are in `scores.csv`.

## Support and limitations

The validation sets are disjoint calendar periods, but the fitting histories overlap. Resampling is by seven contiguous UTC calendar days within each validation fold, including zero-hit days; intervals condition on fitted parameters. Overlapping minute labels and shared historical trends reduce the effective information, so hit counts must not be interpreted as independent events. First and last validation dates can be partial. Across the three disagreement validation folds, the largest hit cluster shares were 2.74%, 1.85% and 1.07%. The per-day R-minus-S contrast is exactly zero on every date because the reversion forecast is neutral. The largest single-date hit shares were 8.54%, 5.96% and 4.30%, respectively. Full F/W/V class counts, censoring, active dates, cluster counts and zero-product counts are in `counts.csv`.

The negative nonneutral trend loss relative to 0.5 is retrospective predictive evidence only, not a Sharpe estimate or trading result. The constrained reversion gain found no positive fitted direction in these populations, including exploratory volatility subgroups. Because the coefficient is at a constraint and the R model reduces to S, this comparison cannot test conditional information in Z outside the specified scalar, sign-constrained reversion family. A later, separately approved analysis could test a prespecified alternative conditional signal without changing the present comparison.
