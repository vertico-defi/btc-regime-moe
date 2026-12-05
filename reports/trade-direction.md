# Trade direction and 60-second Gate midpoint forecast

Buyer-initiated minus seller-initiated BTC volume, divided by total BTC volume, is computed for each venue in the last completed 30-second bar. Verified no-trade bars are zero; missing or conflicting tape and mismatches with validated trade counts/volume are excluded. Both feature sets and architectures are retrained on identical eligible training, validation and evaluation origins. They are trained on current OKX observations; the one-bar-stale case is a frozen-checkpoint sensitivity test. The previous nonlinear forecast is reused for the frozen fixed rule: original nonlinear on current OKX, persistence on stale OKX. All models use four chronological development quarters, three seeds, 20 epochs maximum, two learning rates, MAE objective and earlier inner-validation selection. July–August 2026 and later dates are excluded.

Gate and OKX use exchange timestamps as proxy for historical receipt; all trades in [decision-30s,decision) strictly precede decision. Delayed condition uses prior completed OKX bar for all OKX features including trade imbalance and computes OKX/Gate difference and age at current decision. No live network latency is inferred.

| Model | Current OKX MAE USDT | One-bar-stale OKX MAE USDT |
|---|---:|---:|
| Persistence | 32.32111 | 32.32111 |
| Fixed rule | 32.07246 | 32.32111 |
| Single network, baseline | 32.07246 | 32.52939 |
| Single network, plus trade direction | 32.06859 | 32.53368 |
| MoE, baseline | 32.08110 | 32.88960 |
| MoE, plus trade direction | 32.07165 | 32.51957 |

## Paired differences

Negative direction-minus-baseline means lower MAE with trade direction. A negative difference in added effect means trade direction helps the MoE more than the single network. Seven-day intervals resample paired daily sums; seeds share origin dates.

| Comparison | MAE difference USDT | 95% seven-day interval | 2025 Q3 | 2025 Q4 | 2026 Q1 | 2026 Q2 |
|---|---:|---|---:|---:|---:|---:|
| nonlinear_current_direction_minus_base | -0.00387 | [-0.00624, -0.00155] | +0.00218 | -0.00389 | -0.00913 | -0.00478 |
| moe_current_direction_minus_base | -0.00945 | [-0.01330, -0.00592] | -0.01722 | -0.00924 | -0.01157 | +0.00029 |
| current_moe_minus_nonlinear_added_effect | -0.00558 | [-0.00969, -0.00166] | -0.01941 | -0.00535 | -0.00244 | +0.00507 |
| nonlinear_delayed_direction_minus_base | +0.00429 | [-0.01331, +0.02219] | -0.06689 | -0.04494 | +0.07571 | +0.05565 |
| moe_delayed_direction_minus_base | -0.37003 | [-0.46642, -0.28321] | -0.89733 | -0.24713 | -0.12050 | -0.20610 |
| delayed_moe_minus_nonlinear_added_effect | -0.37432 | [-0.45884, -0.29884] | -0.83044 | -0.20219 | -0.19621 | -0.26175 |

Evaluation includes 1,038,173 origins per seed. The companion JSON records monthly coverage and fold/seed results. Raw trades and per-origin predictions remain local. Historical archive side conventions: [Gate historical CSV](https://www.gate.com/help/annlist/others/21688/Gate.io-Makes-all-Historical-Data-Downloads-Available-Transactions-Depth-Contract-Snapshots-for-Quantitative-Backtesting) records 1 sell and 2 buy; [Gate public trades](https://www.gate.com/docs/developers/apiv4/ws/en/) identifies public side as taker side. [OKX public trade documentation](https://app.okx.com/docs-v5/en/#order-book-trading-market-data-get-trades) identifies side as the taker side and spot size as base currency.
