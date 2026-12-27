# Additional source discovery — provisional

This is a metadata-only discovery record, not a reconciled deployment inventory.
No additional model is approved for enrollment by this document.

| Source | Evidence inspected | Provisional disposition |
| --- | --- | --- |
| `gate_state_trading_moe` | `PROTOCOL.md` describes a separately trained state policy, synthetic short exposure, fees and a distinct next-minute contract. `comprehensive_review/experiment_configuration.csv` states that validation extends to 2026-01-12. | Excluded under this protocol's no-reserved-period model-selection rule: the documented validation period crosses into 2026. A separately authenticated pre-2026-selected checkpoint would need independent evidence before reconsideration. Do not map the policy to the hierarchical execution contract. |
| `gate_deeplob_minute` | `PROTOCOL.md` specifies ten book levels and a validation boundary in 2026. | Blocked pending provenance: the available five-level feed and pre-2026 model restriction must be independently reconciled; do not load its models based on this record. |
| `gate_time_moe` | `README.md` and the Gate report describe exploratory forecast-error comparisons and distinct endpoint clocks. | Excluded for that documented experiment: it reports forecasts, not a registered paper-trading execution contract. Other Time-MoE runs still require separate review. |
| `gate_dlinear_config1` | `report.md` describes forecasting errors and full-history refits using validation-selected epochs; the reported test starts in January 2026. | Excluded for that documented forecast experiment: no paper-trading rule is registered in the report. Other DLinear runs still require separate temporal and execution-contract review. |
| `macrohft_benchmark` | `README.md` describes a gated preparation queue and quarantined 2026 test outcomes. | Pending: independently authenticate current completion and trading contract using metadata only; do not inspect or disturb the active process. |
| `gate_four_paper_baselines` | `PROTOCOL.md` includes forecast-only comparisons, partial fits and a 2026 evaluation fold. | Pending: assess individual final pre-reserved artifacts and execution contracts; a pilot or unfinished fit is not a completed trading policy. |
| Phase 1C and 1D | Their protocols explicitly describe scalar diagnostics and prohibit policy simulation; 1D says it is not a trading experiment. | Excluded as standalone trading accounts: neither protocol registers an independent trading execution contract. Their frozen coefficients remain relevant as inputs to the separately inventoried 1E/1F policies. |
| Phase 1B diagnostics | `INSTRUCTIONS.md` describes a read-only audit of existing Phase 1B forecasts, paths and accounting; `REPRODUCE.md` lists diagnostic and replay-check scripts. | Excluded as a separate trading family: its audited Phase 1B policies are already in the named matrix. No extra trading rule is registered by the diagnostic instructions. |
| `gate_one_minute_rules` | `PROTOCOL.md` registers one-minute VWAP forecasts and forecast comparisons. | Excluded for that documented experiment: no paper account or execution rule is specified. |
| `gate_hmm_adaptive` | `PROTOCOL.md` states that state assignments use full-history fitted parameters and are retrospective. | Excluded as a prospective frozen policy: its retrospective state assignments cannot be reproduced causally without a new, unauthorized fit. |
| `gate_vwap_breakout` | `PROTOCOL.md` specifies trade-derived VWAP and ten-level book inputs. | Blocked for this one-connection five-level book deployment: the registered inputs require public trade data and deeper book levels. Do not invent replacements. |
| `gate_exit_moe` | `PROTOCOL.md` registers a trade-tape entry/exit policy and requires executions and MoFE inputs. | Blocked for this five-level-book-only deployment because the registered trade-tape inputs and execution contract are unavailable. Its temporal selection must also be authenticated before any other possible enrollment. |
| `gate_hmm_mofe`, `gate_intraday_mofe`, `gate_mofe_intraday`, `gate_direction_moe` | Their protocol or method files describe prediction tasks and model fitting. | Pending: determine whether a separate completed, pre-reserved frozen trading execution contract exists; predictor outputs alone do not authorize a trading rule. |

The named protocol labels and these extra candidates remain unreconciled. This
record deliberately makes no claim that the source scan is complete.

Further metadata-only review: `gate_hmm_mofe/PROTOCOL.md` registers hourly
forecast MAE rather than an independent paper-account execution rule and
requires trade-derived and deeper-book inputs. `gate_direction_moe/PROTOCOL.md`
registers a class-prediction task and states that its test period was previously
examined; it does not itself specify an executable paper-account contract.
`gate_oprea/PROTOCOL.md`, `gate_price_dlinear/README.md`,
`gate_timemoe_config1/PROTOCOL.md` and `gate_timemoe_native/README.md` describe
forecasting studies, not by themselves authenticated live trading policies.
These observations do not dispose of other associated experiment directories;
separately registered and temporally valid trading rules still need review.

Additional registered strategy requiring review: `gate_calendar_forecast` has
a Table 10 sign-of-forecast long/cash simulation and a frozen five-minute
forecast decision. Its protocol also specifies development in February–March
2026 and a later vintage, so it must not be added on the assumption that its
selected checkpoint is pre-2026. A separately authenticated pre-2026 selected
model and a feasible causal public-feed input contract are still required.
`gate_oprea_endpoint/PROTOCOL.md` describes endpoint forecast error and
explicitly excludes trading outcomes; `gate_book_regimes/PROTOCOL.md` says its
retrospective assignments are neither a forecast nor a trading model. These
metadata findings do not establish completeness of the additional-source scan.
