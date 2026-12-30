# Frozen feature and policy dependencies

All five issue forecasts on exact UTC minutes. An endpoint is the existing 100 ms grid observation at that minute, from the latest accepted Gate BTC/USDT full snapshot available by that slot. Exchange time ≤ local receipt time ≤ slot and exchange age ≤ 2,000 ms. Book identity, validation, ordering and invalidation still apply. The feed carries five levels. The numerical inputs below use the best bid, best ask and, where specified, their quantities.

## Price and context inputs

Let index 0 denote the current minute and −k the exact minute k minutes earlier. Write xᵢ = log((bidᵢ + askᵢ)/2) using the recorded decimal midpoint before conversion to float64, rᵢ = xᵢ − xᵢ₋₁. Over the 30 returns i = −29…0, v = max(population SD(r), 10⁻⁸). Over x₋₃₀…x₋₁, m is the mean and d = max(population SD, 10⁻⁸). All features in this table are sampled or computed once per minute. All require 31 minute prices spanning 30 minutes once their denominators or normalization are included. None reads a price strictly between minute endpoints.

| Input | Exact construction | Consumers |
|---|---|---|
| Raw volatility, log volatility | SD(r) before flooring, and log(v) after flooring | Raw diagnostic in the saved row. Log volatility feeds the shared breakout, direction context and REG emission. |
| T | (x₀ − x₋₅)/(√5 v) | Breakout via absolute value, NET/FIX/GATE directly and in context, REG trend condition |
| Z, previous standardized level | Z = (x₀ − m)/d, Zprev = (x₋₁ − m)/d, both using the same previous 30 prices | Breakout via abs(Z), direction context and reversion |
| J | r₀/v | NET/FIX/GATE, VOL and REG volatility burst |
| I | 1 if abs(Zprev) ≥ 1, Zprev × Z > 0 and abs(Z) < abs(Zprev), else 0 | Direction context and reversion |
| R | −Z when I = 1, otherwise 0 | NET/FIX/GATE, second economic signal |
| D | 1 if T × Z > 0, otherwise 0 | Direction context |
| c₀, c₁, c₂ | Elementwise frozen P-block transform of [log(v), abs(T), abs(Z)] using fold-3 seed-42 means and SDs, with denominator floor 10⁻⁸ for direction context | Context h = [c₀,c₁,c₂,I,D], supplied directly to the nonlinear gate |
| X₀, nine channels | [T,Z,J,R,c₀,c₁,c₂,I,D]. The 3A direction networks apply their own fold-3 A-fit hit means and scales to all nine channels and zero the frozen constant columns | NET single network and shared FIX/GATE expert bank. Economic signals use selected unscaled channels. |

The calibrated breakout b is shared by all five. Its input is [log(v), abs(T), abs(Z)] standardized with its own frozen seed-42 transform. A float32 affine head and sigmoid give a raw probability. The loader applies the frozen slope and intercept to the logit of the clipped raw probability, then the sigmoid. The breakout output is an admission screen and a factor in the joint probabilities. It is not a feature of the direction networks.

## Price and L1 channels materialized by the joint adapter

All rows are minute-frequency. The price channels use only the 31 price endpoints. For U₁–U₃ the numerator lag alone is insufficient because v uses all 30 returns. Summations without limits below include all 30 returns.

| Channel | Definition | Use by selected directions |
|---|---|---|
| U₁, U₂, U₃ | uₖ = (x₀ − x₋ₖ)/(√k v), k = 2, 10, 30 respectively | Economic trend, exhaustion, burst. u₁₀ also feeds REG's filter. |
| U₄ | Σⱼ wⱼ(x₀ − x₋ⱼ)/(v Σⱼ wⱼ), j = 0…29, wⱼ = (9/11)ʲ | Saved price channel only |
| U₅ | g = log(max(RMS(last 5 r),10⁻⁸)/max(RMS(all 30 r),10⁻⁸)) | VOL/REG burst |
| U₆ | Σ(r abs(r))/Σr², zero if denominator zero | Saved price channel only |
| U₇ | e = abs(Σr)/Σabs(r), zero if denominator zero | REG trend |
| U₈ | (x₀ − max(x₋₃₀…x₀))/v | Saved price channel only |

For minute j let bⱼ, aⱼ denote best bid and ask, Bⱼ, Aⱼ their positive sizes, and Mⱼ = (aⱼ+bⱼ)/2. The book helper computes these in float64 using the original operations.

| L1 input | Definition | Endpoint history | Use |
|---|---|---|---|
| L₁, L₂ | i₀ = (B₀−A₀)/(B₀+A₀), abs(i₀) | Current | Signed imbalance feeds REG. Absolute imbalance is saved only. |
| L₃ | l₀ = log(M₀(B₀+A₀)) | Current | Saved and used in depth difference |
| L₄ | s₀ = 10⁴(a₀−b₀)/M₀ | Current | Saved and used in spread difference |
| L₅ | 10⁴[(a₀B₀+b₀A₀)/(B₀+A₀)−M₀]/M₀ | Current | Saved microprice offset only |
| L₆, L₇, L₈ | Δi = i₀−i₋₁, Δl = l₀−l₋₁, Δs = s₀−s₋₁ | Current and previous minute, one minute apart | REG recovery signal |

No size, spread, depth or microprice from an intermediate 100 ms slot enters any selected direction. Four price-only policies still need genuine bid and ask prices for each midpoint.

## Six economic signals

These are signed scalar inputs evaluated at the origin. Conditions that fail return zero. The signals in order are the columns supplied to the 5B and 6A head banks.

| # | Definition | Required endpoints | Output dependency |
|---|---|---|---|
| 1 trend | u₁₀ e if T u₁₀ > 0 and u₁₀ u₃₀ > 0 | 31 prices | REG |
| 2 reversion | R | 31 prices | Computed by REG, its fold-3 hard gains are zero in all six states |
| 3 exhaustion | Let a = √2 u₂, b = √10 u₁₀ − a. Return −(b−4a)/√8 if abs(b) ≥ √8 and 0 ≤ sign(b)a < abs(b)/4 | 31 prices | Computed by REG, its fold-3 hard gains are zero in all six states |
| 4 volatility burst | J tanh(g) if g > 0, J u₂ > 0 and abs(J) ≥ 1 | 31 prices | VOL and REG |
| 5 imbalance | i₀ | Current book only | REG |
| 6 recovery | Let p = i₀ − Δi. Return sign(Δi) min(abs(p),abs(Δi)) if p Δi < 0, Δl > 0 and Δs ≤ 0 | Current and previous books | REG |

Zero-gain rows retain their neutral half-probabilities and their place in the six-head average. The full row, extra diagnostic channels and additional head outputs are part of the current production record. Pruning any of them would need its own evidence/schema decision.

## Per-policy dependency and eligibility matrix

Each row includes the shared breakout. All use fold 3 and the deployed seed-42 breakout. The 5B gain and 6A state gains are fold-specific. A raw long requires p ≥ 0.55 and a raw short requires p ≤ 0.45 after the breakout threshold passes. Joint probabilities are [bp, b(1−p), 1−b]. Only the separate account/admission path can act on the resulting call.

| Portfolio | Frozen direction calculation | Mathematical inputs and state | Historical fit/support | Current inference eligibility |
|---|---|---|---|---|
| VOL · 5B E4 | sigmoid(gain₄ × clip(signal₄/scale₄,−3,3)), breakout floor 0.20 | 31 minute midpoints. No book sizes or HMM. | 5B uses 4A-selected common price/L1 support even for price-only E4. Scale from nonzero A-fit hit signals, bounded gain fitted on directional hits. Fold-3 E4 has 16,979 active of 83,509 training hits. | Shared strict clock and full joint row |
| NET · 3C S | Affine–tanh–affine 9→40→1, sigmoid, floor 0.15 | 31 minute midpoints, standardized X₀. No L1 sizes or HMM. | Frozen 3A single network fitted/selected on A-fit/A-validation observed hits, reused under 3C screen | Same |
| FIX · 3C F | Four independent 9→8→1 tanh/sigmoid forecasts on X₀, weights exactly ¼, floor 0.15 | Same 31 prices, no L1 sizes or HMM | Same 3A A-block hit bank. Fixed reduction requires no allocator fit. | Same |
| GATE · 3C N | Same four expert forecasts as FIX. h → 5→8 tanh→4 logits, softmax, weighted sum, floor 0.15 | Same 31 prices, no L1 sizes or HMM | Frozen A-block bank. Allocator fitted/selected on purged B-fit/B-validation observed hits. 3C reuses forecasts. | Same |
| REG · 6A H | For each of six signals, apply sigmoid to clip(signal/scale,−3,3) × each state's hard-trained gain. Mix probabilities with current filtered q, preserving neutral and state-independent heads, then average the six heads. Floor 0.20. | 31 minute prices, two consecutive L1 books and prior filtered state when the emission clock continues. Hard refers to gain fitting. Production mixes over all six state probabilities. | 4A/5A common clock, frozen 5B scales, 6A hard gains on the W hit set (A-validation ∪ B-fit). C shrinkage belongs to a different comparator. | Same joint clock, plus causal filter update |

Historically, Phase 0 explicitly required finite positive midpoint values at **every** one of the 18,001 grid locations from t−30 min through t. Phase 1 transforms used eligible P rows. The breakout fit used observed hit/no-hit labels on purged A rows, followed by C calibration. Direction fits used observed upper/lower hits only. The strict supervised split boundary requires t+600,200 ms to precede the block end. A first-hit label needs a valid t+100 ms anchor and the 100 ms path until the first barrier or horizon. An earlier missing future slot censors the label. This future path is for historical targets only. A live forecast has no access to it.

Phase 3C changes screening of frozen streams. The historical 4A price/L1 common mask intersected original eligibility with 31 good minute prices plus current and preceding valid L1 at the origin. 5A joined its two emission coordinates on that selected clock. It standardized on fold-local A-fit support and fitted a six-state diagonal Gaussian HMM. The Phase 5B and 6A streams inherit that support. Endpoint-only production would expand the sampling population beyond every model's registered historical support.

The two emissions are [log(v),u₁₀]. Standardize with the fitted HMM means and scales. For contiguous eligible minutes the prior is q(previous)P. On initialization or a non-60-second step the prior is π. Multiply each state's prior by the two-coordinate diagonal-Gaussian likelihood and normalize in log space. No smoothing, future observations or midnight reset. Filtering has a 30-minute raw emission lookback and recursively depends on **every eligible emission since the last reset**, with no fixed 30-minute cutoff for its state. It advances on eligible forecasts even when entries are prohibited. The recovery path validates committed filter state and reconstructs the clock from up to 18,601 committed rows. An actual gap clears the strict clock again.

## Implementation trace

All paths below are relative to the project. The accompanying source manifest pins the inspected versions.

- Original eligibility and prices come from `experiments/gate_hierarchical_moe/{correct_phase0_eligibility,features,integration_training,label_reference}.py`.
- Direction training and frozen reuse come from the Phase 3A `code/{clock,training_data,fit_core}.py` and Phase 3C `phase3c_runner/src/inputs3c.py`.
- The historical common mask and price/L1 construction are in the Phase 4A runner's `support4a.py` and `build_features4a.py`. Phase 5A's `clock5a.py`, `hmmfit5a.py` and `hmmstage5a.py` define the filter clock, fitting partition and selection.
- Phase 5B's `features5b.py`, `models5b.py`, `training5b.py` and Phase 6A's `signals6a.py`, `training6a.py`, `core6a.py` specify the directional construction.
- The active arithmetic is in `gate_moe_forward_expanded/src/{features,features4a,signals6a,economic,regime,frozen,experts,thin_path}.py` and `gate_moe_forward_five/src/five_models.py`. Signal names refer to the arithmetic in those files, independent of dashboard labels.
