# Frozen feature dictionary



Use float64 and ordered columns. Minute offsets in this section are exact elapsed minutes. Let m be midpoint, x=ln(m), r_i=x_i−x_(i−1) and R30 the 30 returns ending at t from 31 consecutive endpoints. All logarithms are natural. Use rolling windows ending at t or earlier. Preserve P2 original values and identity-check them against independent reconstruction. Do not input an absolute log-price level as a new signal.

### Original block

```text
v      = max(population_sd(R30), 1e-8)
mu     = mean(x[t-30 : t])                       # excludes t
s      = max(population_sd(x[t-30 : t]), 1e-8)
T      = (x[t]-x[t-5])/(sqrt(5)*v)
Z      = (x[t]-mu)/s
Zprev  = (x[t-1]-mu)/s
J      = r[t]/v
I_rev  = 1{abs(Zprev)>=1 and Zprev*Z>0 and abs(Z)<abs(Zprev)}
R      = -Z*I_rev
D      = 1{T*Z>0}
h0     = [P_transform(log(v),abs(T),abs(Z)), I_rev, D]   # 5
Xbase  = [T,Z,J,R,h0...]                                 # 9
```

Use the inherited exact three-column P transform. `I_rev` is the old reversion indicator, unrelated to book imbalance. The model uses log **differences** and price-relative quantities. `log(v)` means log volatility.

### Eight extra price features U, in order

Use the same 30-minute window. Let `a=2/11` and `e10=sum((1-a)^j*x[t-j], j=0..29)/sum((1-a)^j, j=0..29)`. This is a normalized finite-window exponentially weighted log-price mean. Define `rms_k=sqrt(mean(r^2 over the last k returns))`.

| Column | Definition |
|---|---|
| u1, u2, u3 | `(x[t]−x[t-k])/(sqrt(k)*v)` for k=2,10,30 in that order |
| u4 | `(x[t]−e10)/v` |
| u5 | `log(max(rms_5,1e-8)/max(rms_30,1e-8))` |
| u6 | `sum(r*abs(r))/sum(r^2)` over R30, zero for zero denominator |
| u7 | `abs(sum(r))/sum(abs(r))` over R30, zero for zero denominator |
| u8 | `(x[t]−max(x[t-30] ... x[t]))/v` |

These capture multi-horizon motion, displacement, volatility change, signed variation, path efficiency and drawdown from the recent high. No instrument-specific optimization or discretionary indicator search.

### Eight L1 features L, in order

At an endpoint let bid and ask prices be pb and pa, and best BTC sizes qb and qa. Define `micro=(pa*qb+pb*qa)/(qb+qa)`. Use positive book quantities only.

| Column | Definition |
|---|---|
| l1 | `imb=(qb−qa)/(qb+qa)` |
| l2 | `abs(imb)` |
| l3 | `V=log(m*(qb+qa))`, top-level notional depth in USDT |
| l4 | `S=10000*(pa−pb)/m`, relative spread in basis points |
| l5 | `10000*(micro−m)/m`, signed microprice offset |
| l6 | `imb[t]−imb[t−1]` |
| l7 | `V[t]−V[t−1]` |
| l8 | `S[t]−S[t−1]` |

Here t−1 means the preceding minute. Check the identity l5 = 0.5 × S × imb within price precision. It is an interaction, not independent book evidence. These are top-of-book snapshots and changes. Do not describe them as event-level order flow or infer actual cancellations, executions or volume from them.

### Scaling and tests

Per fold, use **only common A-fit observed hits** to estimate population means and standard deviations. Match 3A scaling of the nine expert inputs. Keep the original h0 gate context unchanged. Fit U and L scalers on the same A-fit hits and use those identical frozen U and L transforms in expert and gate blocks wherever present. Standardize once, mapping training-constant columns to zero everywhere. Never normalize each split separately. Record scales, constants, nonfinite failures, training support, correlations, later drift and extremes. No tuning clips or removing columns after evaluation. Wholly absent quantities are a source failure, not a constant-column case.

The resulting ordered widths (expert, gate) are X0=(9,5), X1=(17,13), X2=(17,21), X3=(25,21). No additional calendar, position, forecast, expert prediction, barrier, outcome or availability indicator goes into a gate. Test the feature pipeline against hand calculations, chunk/month boundaries, future-only perturbations, constant prices, mirrored books, duplicate invalidation and a known missing previous-minute quote. Verify earlier inputs, masks and scores are invariant when data strictly after t change.


