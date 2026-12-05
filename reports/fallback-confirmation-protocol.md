# Registered offline confirmation: two-expert freshness fallback

Registered **2026-12-05 UTC**, after the development comparison and before inspecting outcomes on a new period. This protocol is separate from the January 2027 V1 protocol and its primary comparison.

## Frozen models and selection

Use the three existing 2026-04-01 fold models for each rule, separately by seed 11, 23 and 37. The candidate is the 517-parameter two-neural-expert 18-input model; the incumbent is the original 16-input nonlinear model; the secondary comparator is the 521-parameter 18-input single network. The fold used chronological training before the 30-day inner validation ending 2026-04-01; within each model and seed, the already saved minimum inner-validation MAE over learning rates 0.001 and 0.005 and at most 20 epochs selected the checkpoint. No fresh-period data or results may change these choices. Model weights and their training-only means and scales are frozen inside the selected checkpoints; their SHA-256 digests and preprocessing hashes are in the companion freeze manifest. Do not retrain, reselect epochs, average seed weights, or fit preprocessing on confirmation dates. Treat seeds as repeated models on common dates, not independent samples.

## Decision, target and timing

At UTC 30-second decisions, predict the Gate midpoint exactly 60 seconds later. Compute the existing gap-safe 336-observation history and two signed-volume features from updates strictly before decision, applying the archived exchange timestamp as a proxy for receipt; do not infer observed internet latency. A verified no-trade bar is zero and missing or conflicting tape remains missing. Keep the prior feature, book-quality, target-availability and exact timestamp checks and report exclusions. The candidate and secondary single use their frozen 18-input predictions on the current-feed scenario; the incumbent uses its frozen 16-input prediction. For the one-bar-stale scenario, **all three predict exactly the current Gate midpoint**, so their pairwise errors are identically equal. Do not substitute a stale model output.

Current and stale are separately prespecified counterfactual input-availability conditions: current uses the last completed OKX bar before decision, while one-bar stale uses the previous completed OKX bar, with current Gate data. Freshness is determined only by whether that bar is available at the decision under the imposed timing scenario, not by the future target. Require a valid current Gate and enough gap-safe history; do not infer a live-feed freshness state from archive age alone. There is no assumed mixture of current and stale conditions and no pooled live performance claim.

## Evaluation and date selection

Primary comparison: current-condition paired 60-second midpoint MAE, candidate minus incumbent, in USDT on identical eligible decision times. Report each seed, quarter/date-level coverage and the pooled result with 95% paired seven-calendar-day block intervals, combining seeds within dates. Secondary: candidate minus 521-parameter single on identical origins. Report the stale scenario separately with an exact equality check to persistence. Preselect no thresholds, and do not alter models or exclusions after seeing outcomes. An interval excluding zero is descriptive evidence for this one frozen comparison, not a guarantee of live improvement.

To avoid previously exposed historical periods, consider dates **from 2026-11-01 onward**; Gate archive opportunity analyses previously inspected data through October 2026. Exclude the January 2027 V1 protocol window entirely. Select the chronologically earliest 14 contiguous UTC calendar days for which both venues have verified, reconstructible 30-second books and trade tape, at least 337 prior contiguous valid bars for each admitted stretch, and 60 seconds of target follow-through. Source availability and quality metadata—not price outcomes or model performance—govern selection. Require at least 2,500 eligible decisions on each day and report all excluded decisions and reasons. Include a pre-period warmup without scoring it. If no such period is locally available, leave confirmation pending; do not replace it with a previously examined period or use live rehearsal records. Freeze the exact selected interval before loading its outcomes, evaluate it once, and publish aggregate results only.

The prior +0.2% scalp analysis is outside this forecasting confirmation. Raw market data and per-origin predictions remain local.

| Rule | Seed | Checkpoint SHA-256 | Scaler SHA-256 | Selected learning rate | Epoch |
|---|---:|---|---|---:|---:|
| candidate | 11 | `f6e4ff4ec9ad69994931d603b57d68296ed400552588110ed304ab599f8b6758` | `5e898cd7a37ef2502f20a7a08e53b721855ba844b5f1f36e709cdf007b7fb891` | 0.005 | 6 |
| incumbent | 11 | `466b6708ea1195752fbac6985aae4a45d3be5bfd04dfb64f78b96e9ed0a40bf4` | `ab4f915cfc66861fcbf14e354c12181a138a61870c904e6f02790af04dd67cb2` | 0.001 | 14 |
| single | 11 | `99c74c2e463486938866f1f41ee36625ad816f1d4c3947af28e211696730394d` | `5e898cd7a37ef2502f20a7a08e53b721855ba844b5f1f36e709cdf007b7fb891` | 0.001 | 14 |
| candidate | 23 | `16f5511dfeebaa3f4dbdeef7a4a818fe1e3861f90385fe44c5a21f9a512b757b` | `5e898cd7a37ef2502f20a7a08e53b721855ba844b5f1f36e709cdf007b7fb891` | 0.005 | 5 |
| incumbent | 23 | `33d4040a03d41b3a9b446a6582fa8a50e602ad208ff8697c8c09f93ac5e5b2a0` | `ab4f915cfc66861fcbf14e354c12181a138a61870c904e6f02790af04dd67cb2` | 0.005 | 5 |
| single | 23 | `6899073bdc88dde5a52697749143639d5faf1b57419fe53919be4885b4939fd1` | `5e898cd7a37ef2502f20a7a08e53b721855ba844b5f1f36e709cdf007b7fb891` | 0.005 | 5 |
| candidate | 37 | `accc07a51202c3fa622b1d6478eb9cf4b7e6e46c77cec97ffacb9a66bacba13c` | `5e898cd7a37ef2502f20a7a08e53b721855ba844b5f1f36e709cdf007b7fb891` | 0.005 | 8 |
| incumbent | 37 | `b730b79ed774607d0a72ae2cdf545b56e0c2a26086a6c1676e578121e0395fe9` | `ab4f915cfc66861fcbf14e354c12181a138a61870c904e6f02790af04dd67cb2` | 0.005 | 8 |
| single | 37 | `d3f57d7afb2b9e61d1722d079130e23085c35c996cdc2dd0322fcf22b451b552` | `5e898cd7a37ef2502f20a7a08e53b721855ba844b5f1f36e709cdf007b7fb891` | 0.001 | 19 |
