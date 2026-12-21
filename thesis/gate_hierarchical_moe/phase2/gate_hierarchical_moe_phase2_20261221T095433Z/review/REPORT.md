# Phase 2: one pooled strategy gate

This is a retrospective, fee-free chronological development study on Gate BTC/USDT in 2023–2025. Scalar directional heads were fitted on purged A hits; fixed-head affine and neural gates were fitted on B and selected on B-validation. C calibrations were used only for scoring; execution used calibrated breakout and raw pooled direction. The complete execution freeze occurred after the training result that the M gain was zero was known. All 1,096 UTC days, including idle days, are retained. The results are conditional on reused development years and frozen fits, not untouched confirmation or deployable net returns.

## Method and execution

At each eligible minute, v is the population standard deviation of the last 30 one-minute log returns, floored at 1e-8. Both Z and Zprev use the same mean and standard deviation of the 30 preceding log-midpoint endpoints. The trigger I requires absolute Zprev at least one, the same nonzero sign, and a smaller absolute current Z; R=-Z I. The heads are pT=sigmoid(gT T) and pM=sigmoid(gM R), with nonnegative gains fitted on A-fit hits. The context contains the frozen P-scaled log volatility, absolute trend and displacement plus I and D. The gate pools conditional probabilities as p=a pT+(1-a)pM; the joint vector is [b p, b(1-p), 1-b]. The exact calibrated-breakout cutoffs for the three folds are 0.150432363, 0.102515563, 0.076488711. Orders enter 100 ms later, exit after a 0.5% barrier or ten-minute deadline with one-grid-step latency, and include recovery gaps, with no fee or slippage deduction.

## Linked account metrics

| Arm | Gross return | Sharpe | Fine drawdown | Daily drawdown | Turnover |
| --- | --- | --- | --- | --- | --- |
| T | -0.3186 | -0.2885 | 0.5606 | 0.5504 | 48590.0 |
| M | 0.0000 | undefined | 0.0000 | 0.0000 | 0.0 |
| F | -0.2433 | -0.3897 | 0.5126 | 0.4903 | 24426.7 |
| K | -0.2872 | -0.2437 | 0.5214 | 0.5071 | 47446.7 |
| A | -0.0219 | 0.0913 | 0.4149 | 0.4001 | 40233.3 |
| N | 0.0272 | 0.1639 | 0.4033 | 0.3938 | 41844.7 |
| A0 | -0.0219 | 0.0913 | 0.4149 | 0.4001 | 40233.3 |
| N0 | 0.0272 | 0.1639 | 0.4033 | 0.3938 | 41844.7 |
| U | 0.1998 | 0.3522 | 0.2874 | 0.2698 | 52660.0 |

## Paired linked Sharpe contrasts

Seven-day non-wrapping moving blocks are sampled within years, with identical sampled dates across arms and seeds. Intervals are 2.5/97.5 percentiles, conditional on defined replicates when applicable. Three- and fourteen-day sensitivities are in paired.csv.

| Contrast | Estimate | 95% interval | Valid | Undefined |
| --- | --- | --- | --- | --- |
| N-A | 0.0726 | [-0.1927, 0.3228] | 5000 | 0 |
| N-N0 | 0.0000 | [0.0000, 0.0000] | 5000 | 0 |
| A-A0 | 0.0000 | [0.0000, 0.0000] | 5000 | 0 |
| N0-A0 | 0.0726 | [-0.1927, 0.3228] | 5000 | 0 |
| interaction | 0.0000 | [0.0000, 0.0000] | 5000 | 0 |
| N-K | 0.4077 | [-0.1581, 1.0045] | 5000 | 0 |
| N-F | 0.5537 | [-0.3781, 1.5084] | 5000 | 0 |
| N-T | 0.4524 | [-0.0706, 1.0283] | 5000 | 0 |
| N-M | undefined | [undefined, undefined] | 0 | 5000 |
| N-U | -0.1883 | [-0.9655, 0.5534] | 5000 | 0 |
| K-F | 0.1460 | [-0.9142, 1.2089] | 5000 | 0 |

## Annual and seed primary contrast

| Period | Seed | N minus A |
| --- | --- | --- |
| 2023 | 42 | 0.4068 |
| 2023 | 43 | 0.0900 |
| 2023 | 44 | 0.2706 |
| 2023 | mean | 0.2558 |
| 2024 | 42 | -0.0436 |
| 2024 | 43 | 0.3029 |
| 2024 | 44 | -0.1702 |
| 2024 | mean | 0.0297 |
| 2025 | 42 | -0.0382 |
| 2025 | 43 | -0.0402 |
| 2025 | 44 | -0.0300 |
| 2025 | mean | -0.0361 |
| linked | 42 | 0.0655 |
| linked | 43 | 0.1829 |
| linked | 44 | -0.0306 |
| linked | mean | 0.0726 |

### Leave-one-year-out

| Excluded year | N minus A |
| --- | --- |
| 2023 | 0.0335 |
| 2024 | 0.0785 |
| 2025 | 0.0916 |

### Largest single-day influences

All dates remain in the primary result.

| UTC day | N minus A without day | Absolute change |
| --- | --- | --- |
| 2024-08-05 | 0.0214 | 0.0512 |
| 2024-12-23 | 0.0936 | 0.0209 |
| 2025-03-06 | 0.0922 | 0.0196 |
| 2024-03-21 | 0.0920 | 0.0194 |
| 2024-08-04 | 0.0916 | 0.0190 |

## Matched trades

| Contrast | Common | Left only | Right only | Mean log difference |
| --- | --- | --- | --- | --- |
| N-A | 52291 | 10476 | 8059 | 0.050205 |
| N-N0 | 62767 | 0 | 0 | 0.000000 |

N entries opposite a nonneutral trend forecast: 0. Mean linked N expiry log-growth contribution: -4.219160. Trade-level additive log contributions do not decompose Sharpe.

## Predictive scores

Counts pool the three shared historical seed paths for descriptive scoring; they are not independent samples. Calibration is scoring-only. Losses weight each observed row equally.

| Arm | Mode | Subset | Hits | Observed | Direction log loss | Joint log loss |
| --- | --- | --- | --- | --- | --- | --- |
| T | raw | all | 250341 | 4624545 | 0.6829 | 0.1925 |
| T | raw | B_pass | 153497 | 611129 | 0.6905 | 0.6854 |
| T | C_calibrated_score_only | all | 250341 | 4624545 | 0.6853 | 0.1926 |
| T | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6990 | 0.6876 |
| M | raw | all | 250341 | 4624545 | 0.6931 | 0.1930 |
| M | raw | B_pass | 153497 | 611129 | 0.6931 | 0.6861 |
| M | C_calibrated_score_only | all | 250341 | 4624545 | 0.6931 | 0.1930 |
| M | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6931 | 0.6861 |
| F | raw | all | 250341 | 4624545 | 0.6860 | 0.1926 |
| F | raw | B_pass | 153497 | 611129 | 0.6893 | 0.6851 |
| F | C_calibrated_score_only | all | 250341 | 4624545 | 0.6850 | 0.1926 |
| F | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6980 | 0.6873 |
| K | raw | all | 250341 | 4624545 | 0.6827 | 0.1924 |
| K | raw | B_pass | 153497 | 611129 | 0.6899 | 0.6853 |
| K | C_calibrated_score_only | all | 250341 | 4624545 | 0.6853 | 0.1926 |
| K | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6989 | 0.6876 |
| A | raw | all | 250341 | 4624545 | 0.6815 | 0.1924 |
| A | raw | B_pass | 153497 | 611129 | 0.6883 | 0.6849 |
| A | C_calibrated_score_only | all | 250341 | 4624545 | 0.6827 | 0.1924 |
| A | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6989 | 0.6876 |
| N | raw | all | 250341 | 4624545 | 0.6814 | 0.1924 |
| N | raw | B_pass | 153497 | 611129 | 0.6882 | 0.6849 |
| N | C_calibrated_score_only | all | 250341 | 4624545 | 0.6828 | 0.1924 |
| N | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6995 | 0.6877 |
| A0 | raw | all | 250341 | 4624545 | 0.6815 | 0.1924 |
| A0 | raw | B_pass | 153497 | 611129 | 0.6883 | 0.6849 |
| A0 | C_calibrated_score_only | all | 250341 | 4624545 | 0.6827 | 0.1924 |
| A0 | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6989 | 0.6876 |
| N0 | raw | all | 250341 | 4624545 | 0.6814 | 0.1924 |
| N0 | raw | B_pass | 153497 | 611129 | 0.6882 | 0.6849 |
| N0 | C_calibrated_score_only | all | 250341 | 4624545 | 0.6828 | 0.1924 |
| N0 | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.6995 | 0.6877 |
| U | raw | all | 250341 | 4624545 | 0.6730 | 0.1919 |
| U | raw | B_pass | 153497 | 611129 | 0.6892 | 0.6851 |
| U | C_calibrated_score_only | all | 250341 | 4624545 | 0.6792 | 0.1923 |
| U | C_calibrated_score_only | B_pass | 153497 | 611129 | 0.7071 | 0.6896 |

The M, old negative-displacement and active last-move references are scored on the same active-hit rows.

| Probe | Active hits | Direction log loss |
| --- | --- | --- |
| M | 22461 | 0.6931 |
| old_negative_Z | 22461 | 0.6931 |
| active_J | 22461 | 0.6931 |

N direction metrics use non-tie calls for precision and recall; selective coverage uses the 0.45/0.55 rule.

| Mode | Subset | Hits | Non-tie coverage | Accuracy | Precision | Recall | F1 | Selective coverage | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw | all | 250341 | 0.9994 | 0.5699 | 0.5561 | 0.5642 | 0.5601 | 0.3031 | 0.2442 |
| raw | B_pass | 153497 | 0.9997 | 0.5415 | 0.5278 | 0.5255 | 0.5267 | 0.3208 | 0.2475 |
| C_calibrated_score_only | all | 250341 | 0.9994 | 0.5699 | 0.5561 | 0.5642 | 0.5601 | 0.5366 | 0.2442 |
| C_calibrated_score_only | B_pass | 153497 | 0.9997 | 0.5415 | 0.5278 | 0.5255 | 0.5267 | 0.5252 | 0.2519 |

The full entry, support, calibration, reliability, annual, seed, paired, matching and exit-attribution tables accompany this report.

## Limitations and interpretation

The M gain is zero in all three folds: the second head is neutral, cannot generate an opposing direction, and the gate can only attenuate trend confidence. The separately fitted A/A0 and N/N0 identities therefore make their zero-width contrasts algebraic identities, not evidence that a learned nonlinear gate used two directional strategies. The active latest-move and remaining-distance signals share a sign, so forecast performance cannot establish an economic reversion mechanism. Expiry and recovery payoffs are distinct from the first-hit probability, and costs, spread, slippage, live fills, regime routing and untouched evaluation are outside this study. Seeds share one historical path. Intervals are exploratory, pointwise and unadjusted.

The primary N minus A interval spans zero and is inconclusive. Any observed difference concerns context-dependent selection or attenuation of trend opportunities under the fixed policy; it cannot establish a two-way strategy-switching advantage. A suitable next experiment would be a separately preregistered evaluation with a genuinely nonneutral second directional hypothesis and an untouched period, without launching or consulting it here.
