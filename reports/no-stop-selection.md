# 30-minute no-stop target selection

The original Gate primary study uses a 1,000 USDT gross long entry by walking asks, 5 bps on each side, at least 500 ms order latency on entry and exit, and a 30-minute timeout measured from the entry fill. A +20 bps net liquidation mark triggers one exit order; it counts as a confirmed target only if its delayed fill still reaches +20 bps. A slipped target exits once without retry. If no trigger occurs, the timeout submits an exit after 30 minutes. No stop is used.

## 30-second sampled proxy

The main model labels approximate this protocol with the next 30-second book as the first sampled entry after 500 ms and the next sampled book after a target or timeout decision as the delayed exit. They walk the displayed top 20 levels for 1,000 USDT gross, retain exact acquired BTC, apply 5 bps per side, and include slipped target exits and timeout exits in net P&L. Invalid books, insufficient size, missing observations, and a target at the same sampled instant as timeout are unknown. The 30-second grid cannot establish continuous sequence integrity, locate the actual first 500 ms fill, or observe intrabar triggers; these labels and P&Ls are not equivalent to native-feed fills.

Models use information strictly before decision, four chronological development quarters and three fixed seeds. The final 30 days before each evaluation quarter tune learning rate and stopping epoch; a 62-bar label-end purge prevents targets crossing a split. Thresholds use the 95th percentile of probabilities on earlier inner-validation origins, including those with unknown outcomes; evaluation signal rates may differ. Brier and realized results are conditional on known outcomes. July–August 2026 and later dates are excluded from selection.

| Model | Origins / seed | Known outcomes / seed | Brier | Signals / seed | Signal rate | Signal outcome coverage | Confirmed target / known selected | Mean P&L USDT / known selected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| moe | 1,037,933 | 1,034,132 | 0.110004 | 110,635 | 10.66% | 99.29% | 29.67% | -1.04021 |
| nonlinear | 1,037,933 | 1,034,132 | 0.109965 | 108,665 | 10.47% | 99.32% | 30.15% | -1.04033 |
| volatility | 1,037,933 | 1,034,132 | 0.111652 | 109,289 | 10.53% | 99.29% | 29.80% | -1.01638 |

## Paired seven-day intervals

| Comparison | Difference | 95% interval |
|---|---:|---|
| moe_minus_volatility Brier | -0.001647 | [-0.002335, -0.000937] |
| moe_minus_nonlinear Brier | +0.000039 | [-0.000175, +0.000262] |
| moe − volatility target_fill_rate_known | -0.133% | [-0.863%, +0.547%] |
| moe − volatility mean_pnl_usdt_known | -0.02383 | [-0.08920, +0.04034] |
| moe − nonlinear target_fill_rate_known | -0.486% | [-0.885%, -0.187%] |
| moe − nonlinear mean_pnl_usdt_known | +0.00012 | [-0.02452, +0.02587] |

Seven-day paired day-block resampling uses the same days for each selector and combines seed losses within days. Selector groups can contain different decisions and actual signal rates. Unknown outcomes are excluded from target-rate and P&L denominators; coverage reports how much is missing. Mean P&L includes target fills, slipped target exits, and timeouts with known exits.

## Selected timeout losses

Quantiles are 5th / 25th / 50th / 75th / 95th percentiles in bps of entry gross, conditional on a timeout having negative net P&L.

| Model | Timeouts / seed | Fraction of timeouts losing | Loss quantiles (bps) |
|---|---:|---:|---|
| moe | 63,584 | 86.29% | -119.62, -57.66, -33.44, -16.65, -3.70 |
| nonlinear | 61,705 | 86.49% | -122.15, -58.87, -34.07, -16.89, -3.74 |
| volatility | 62,671 | 86.32% | -118.19, -57.05, -33.34, -16.66, -3.78 |

## Native-feed verification subset

The existing original study has 109 primary-long account entries in the development history that align exactly to eligible 30-second inputs. These are sequential one-account selections, not a representative census. Their separate native-versus-sampled status cross-tab and the out-of-fold native subset scores are in `no-stop-selection.json`; they are not pooled with sampled model training. Matching timestamps do not eliminate entry-selection or sampling differences.

| Native account outcome | Sampled expiry | Sampled target fill | Sampled slipped |
|---|---:|---:|---:|
| expiry | 78 | 0 | 1 |
| target_fill | 2 | 16 | 7 |
| target_slipped | 1 | 4 | 0 |

Native account labels are reused only for a separately reported, selected-subset out-of-fold check; they do not form the training population.

The selected development architectures and date exposure remain subject to model-selection bias. No fresh confirmation dates were used. Calibration bins, per-fold aggregate signal counts, unknown coverage, and the native subset are included in the companion aggregate JSON; raw books and per-origin predictions remain local.
