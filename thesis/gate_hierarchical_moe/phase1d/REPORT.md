# Phase 1D: does market context change the value of trend?

**Primary result:** the four-cell trend model P2 had lower pooled validation directional log loss than the single-gain trend model P0 by 0.010552 per hit, with a paired seven-day 95% block interval of [−0.013973, −0.008258]. This is retrospective development evidence, conditional on fitted parameters; it is neither a trading result nor fresh confirmation.

P2 allows nonnegative trend strength to vary by sign relationship and the predeclared F-volatility median. P1 varies only by sign relationship. Q is a positive displacement-continuation baseline, not a mean-reversion expert. U is an additive constrained trend-plus-reversion model. All scores use the same 24,880 observed validation hits.

| Model | Pooled log loss | Brier | Non-tie accuracy | Ties |
|---|---:|---:|---:|---:|
| neutral | 0.693147 | 0.250000 | -- | 24,880 |
| P0 | 0.681497 | 0.244200 | 56.99% | 22 |
| P1 | 0.677616 | 0.242249 | 62.30% | 6,419 |
| P2 | 0.670944 | 0.239277 | 62.30% | 6,419 |
| Q | 0.669283 | 0.237908 | 61.28% | 0 |
| U | 0.681497 | 0.244200 | 56.99% | 22 |

| Contrast | Difference | 95% interval, seven-day blocks |
|---|---:|---:|
| P2 − P0 (primary) | -0.010552 | [-0.013973, -0.008258] |
| P1 − P0 | -0.003881 | [-0.004922, -0.002873] |
| P2 − P1 | -0.006671 | [-0.009588, -0.004797] |
| P2 − Q | +0.001661 | [-0.001780, +0.004517] |
| U − P0 | approximately 0 | approximately [0, 0] |

The U−P0 persisted difference is around 2.1e−16; its tiny positive numerical bootstrap interval reflects floating-point rounding, not evidence against U. The constrained U optimum has g=0 in every fold, and its one-sided g derivatives at the P0 fit are positive. P2−Q is positive at the point estimate and its interval crosses zero; conditioning trend was not shown to outperform the simpler continuation control.

## Sign and tie reconciliation

All inferred reference counts matched: 24,880 V hits; 18,461 disagreement hits with 11,502 correct trend signs; 6,397 agreement hits with 2,665 correct trend signs; and 22 zero-product hits, 13 lower first. Positive Z was correct on 15,234 of 24,858 nonzero-product hits. On disagreement hits trend was correct in 2,139/2,830 low-volatility cases and 9,363/15,631 high-volatility cases.

P0 and U tie at exactly 0.5 on the 22 zero-product hits. P1 and P2 tie on 6,419 hits: the 22 zero-product hits plus 6,397 agreement hits, where the fitted trend gain is zero. Q is nonneutral on all 22 zero-product hits because T is zero while Z is nonzero. Neutral forecasts are never credited with an arbitrary tie-breaking accuracy.

## Integrity and dependence

The Phase 1C ZIP and all its recorded members, the original split and feature/outcome fingerprints, and 32 monthly cached-grid slices matched their historical hashes. All 1,298,787 eligible A-union minutes were independently recomputed from 31 minute-endpoint midpoints; no economic-sign mismatches occurred. The largest absolute discrepancies were 8.88e−16 for T, 3.55e−15 for Z and 1.78e−15 for log volatility. Sixty deterministic stratified labels and 18 boundary/prefix cases passed. The input timestamps are exchange-time grid observations, not proof of local receipt time.

All original fit/validation hit counts matched Phase 1C, and all 21 Phase 1C trend gains reproduced within 1.2e−16. The V periods are disjoint, but F histories overlap and minute labels can overlap. Seven-day intervals use the same sampled dates across models and include zero-hit days; 3- and 14-day sensitivities, fold contributions and leave-one-fold-out estimates are in `contrasts_bootstrap.csv`. The cluster sensitivity groups touching/overlapping hit windows without filtering any decision. P2−P0 is −0.005218 per equally weighted cluster across 2,461 clusters, compared with −0.010552 per hit; in fold 1 the cluster-weighted difference is +0.009324 despite a hit-weighted difference of −0.001495.

The model comparison changes scalar conditioning in a prespecified manner. It does not show that a neural MoE or a trade policy earns higher Sharpe, and the same development history has already informed research choices. If a later trading study is authorized, it should preregister P2, P0 and Q as matched forecast inputs and use a genuinely untouched evaluation where available; the present evidence does not justify claiming an incremental advantage over Q.

For the P2-minus-Q comparison, equal weighting of the 2,461 hit clusters gives -0.000493 per cluster, whereas hit weighting gives +0.001661 per hit. This change in weighting reverses the point-estimate sign and reinforces that neither value should be treated as a definitive ranking. The U-minus-P0 values near 2e-16 and the corresponding microscopic interval are numerical roundoff around the exact g=0 boundary, not a substantive difference.

`daily_sign_counts.csv` supplies raw signs and hit rates for all 261 validation calendar dates, including 15 dates without a hit. It is separate from `daily.csv`, which contains daily model loss sums and paired contrasts.
