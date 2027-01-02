# Public market data and endpoint eligibility

**Decision. Keep the integrated repair staged.** The original two-second endpoint policy must support the five paper accounts before a coordinated live switch is justified. Longer-lived books can support a separate forecast stream. A forecast alone is insufficient to admit a trade or value a barrier crossing.

The registered 45-minute window on January 2, 2027 contained 27,000 slots and 45 scheduled forecast origins, including 15 after initial warm-up. All four sources used the same UTC grid. The first minute was 13:57 and the last was 14:41. The primary C/E result was 0/15 timely batches.

| Source | Persisted slots | Fresh within 2 s | New in slot | Valid endpoints /45 | Longest uninterrupted fresh interval | Raw / accepted / rejected / duplicates |
|---|---:|---:|---:|---:|---:|---|
| A | 25563 | 10506 (38.91%) | 1943 | 16 | 9.3 s | Unavailable / 1967 / unavailable / unavailable |
| B | 26306 | 11042 (40.90%) | 2093 | 18 | 17.6 s | 2155 / 2105 / 16 / 0 |
| C | 26305 | 10017 (37.10%) | 898 | 16 | 9.3 s | 1303 / 1250 / 7 / 0 |
| D | 26296 | 9241 (34.23%) | 1743 | 17 | 17.6 s | 5898 / 5801 / 68 / 0 |

A is the existing production snapshot. B uses the identical independent five-level snapshot subscription, C the book ticker, and D the 50-level sequenced depth feed. Raw includes acknowledgements. A exposes committed frames and its accepted counter. Its wire-level rejects and duplicates are unobservable. Fresh includes causally sampled previous books within two seconds. New in slot means a real message arrived during that 100 ms interval.

| Source | S | E | F3 | F5 | F10 |
|---|---:|---:|---:|---:|---:|
| A | 0/15 | 0/15 | 0/15 | 0/15 | 1/15 |
| B | 0/15 | 0/15 | 0/15 | 3/15 | 6/15 |
| C | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| D | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |

Each cell counts a full five-policy batch finished within 100 ms on prospective input. The private oracle independently reconciles the captured endpoint provenance, eligibility, probabilities, calls and HMM state with the unchanged full inference engine. The JSON reports short and long histories, carry incidence, per-model counts, forecast latency, missing-origin causes and pairwise common support. A zero common-origin count makes a probability, call or HMM comparison undefined.

| Source | Exchange intervals, ms (median/p95/p99/max) | Receipt intervals, ms (same quantiles) | Sampled peak RSS MiB | Sampled CPU s | TCP receive MiB, lower bound |
|---|---|---|---:|---:|---:|
| A | 101.0/5343/5844/6153 | 104.0/5215/5747/6000 | 40.6 | 8.82 | 0.48 |
| B | 101.0/5284/5844/6153 | 103.0/5191/5746/5999 | 43.0 | 4.35 | 0.59 |
| C | 174/5485/5893/6161 | 225/5448/5859/5979 | 43.8 | 4.20 | 0.20 |
| D | 21.0/4238/5488/6466 | 22.0/4150/5387/6000 | 47.9 | 5.58 | 1.29 |

A intervals are for distinct observed books on its durable tape. The independent intervals exclude reconnect boundaries. The aggregate file includes payload bytes, SQLite and raw-evidence sizes, end-receipt CPU and RSS, per-rejection categories, sequence checks, disconnect counts, TCP sampling duration and per-source storage writes. TCP coverage excludes partially observed connections.

B had 484 same-connection receipt gaps over two seconds. In 484 the exchange message-envelope timestamps also advanced by more than two seconds. 34 independent REST replies inside stale B intervals had an exchange update time between the adjacent websocket times and a higher ID than the preceding book. 33 showed a changed top. In 34 cases the next websocket ID was still lower than the intervening REST ID. Only 0 met the stronger two-sided ID bracket. These clocks and identifiers cannot justify splicing the feeds for execution. The measurements establish delivery gaps despite market activity. The exact upstream component responsible is unknown.

Across aligned REST probes, 10/32 yielded a genuine two-second endpoint received before the origin. A fresh HTTP response can contain an older exchange book. No REST observation entered either model or accounting. The common fresh endpoint ceiling across the four websocket sources was 18/45 before imposing any 31-origin requirement.

The streams repeatedly delivered bursts separated by several seconds. Per-third spectra and autocorrelation are in the aggregate file. The six-second receive timeout forces reconnects on sufficiently long silence. Snapshot and ticker parsers additionally rejected later IDs paired with regressing exchange timestamps. Those packets keep their true times in the wire evidence. D also rejected stale initial snapshots. The corrected depth parser accepts omitted delta sides and independently verifies contiguous update ranges before using either side. Its original 98.65-second reader prefix is included in the headline denominator. The corrected common suffix is tabulated separately.

## Connected candidate and accounting

The staged independent reader’s corrected suffix started at 14:29:00 UTC. It finished 4/13 timely F10 batches and 0/13 timely E batches. Its owner check stopped the reader when the subscribed recorder exited. A separate SQLite reader witnessed 3 full F10 commits within 100 ms. Its HMM was initialized independently at qualification handoff. Input-only warm-up rows never count as forecasts. The unchanged comparison reader retains the original fifteen-minute denominator.

The starting candidate could miss a previously invisible predecessor when a single SQLite transaction published multiple frames. The original fixture is preserved. B, C and D stopped on their reserve at 14:32:45 UTC. One guarded rejoin used new recorder generations for the remainder of the original registration. Their earlier endpoints could not supply a same-generation warm-up. The corrected reader takes a complete coherent suffix after the endpoint becomes visible, bounded by the original deadline. Independent results on the corrected suffix include 20 paired model calls, 0 disagreements and HMM L1 statistics {'n': 4, 'median': 6.847682428079912e-08, 'p95': 0.0005848990338772778, 'p99': 0.0005848990338772778, 'max': 0.0005848990338772778}.

The entry model requires a genuine coincident execution book independently witnessed within deadline, original exchange age within two seconds, no recorder entry veto and a timely forecast. The simulated ledger uses the unchanged Account implementation. The counts are an upper bound on admission because production host handshakes were unavailable for the comparison accounts. Stale feature books cannot set execution or barrier prices.

| B policy | Market-side admissible minutes | Modeled entries | Completed trades | Aggregate realized change, simulated USDT |
|---|---:|---:|---:|---:|
| S | 0 | 0 | 0 | 0.000000 |
| E | 0 | 0 | 0 | 0.000000 |
| F3 | 0 | 0 | 0 | 0.000000 |
| F5 | 3 | 7 | 7 | -7.256873 |
| F10 | 3 | 7 | 7 | -7.256873 |

B/F5 and B/F10 admitted the same three modeled decision minutes. All seven modeled entries subsequently had a gap before exit. A missing timely visibility witness is sufficient to block a mark in this conservative replay. The modeled difference is neither a production transaction nor evidence of profitability.

The actual enrolled production writer committed 26627 ticks and 0 timely five-model batches in the registered interval. Its original five enrollments were independently matched. The disposable native accounting service ran 10.4 s on genuine input with 65 executable marks before its outer resource guard stopped it. An independent SQLite check verified a clean final checkpoint, five unchanged fixture balances, flat positions and zero economic events. It did not complete native warm-up.

The comparison scorer reached its reserve at 14:15:42 UTC. Its warm-up receipts have a four-minute hole. The preserved books initialized the next prospective reader before the first eligible decision. No missed forecast was retrospectively credited. The untouched production recorder also experienced naturally triggered resource stops during the trial. A single shared host cannot rule out indirect resource contention.

## Recommendation

Retain the independent snapshot subscription as the reference feed. This comparison does not justify replacing it with the ticker or reconstructed depth. Keep the forecast and economic paths independent. Treat F5 and F10 as feature-age sensitivity results. A longer-lived feature may justify further forecast-only observation once its frozen probabilities and state stability can be compared on more common origins. A relaxed forecast age has no authority to open a position or revise a gap exit. Preserve the incumbent economics.

The coordinated candidate has one review and rollback path in candidate/PROPOSAL.md. Its production gate is closed. Additional live evidence would need to demonstrate timely exact-dependency forecasts and genuine executable prices together, plus a completed native-accounting qualification. Fifteen nominal origins cannot demonstrate seven days above 99% availability.

On the independent snapshots, F5 and F10 had 3 common five-policy origins. Their directional probability delta statistics were {'n': 15, 'median': 0.0, 'p95': 0.0, 'p99': 0.0, 'max': 0.0}, their shared expert probability deltas were {'n': 12, 'median': 0.0, 'p95': 0.0, 'p99': 0.0, 'max': 0.0}, and 0 calls disagreed. With no common E output, these numbers cannot establish parity with the two-second policy.

The candidate keeps E inference inside the enrolled accounting owner for economic decisions and evaluates E/F10 independently for forecast evidence. The extra restricted scorer increases memory demand. A newer REST book ID during a websocket gap also warrants resolving cross-source chronology before adding any economic fallback. Its native service recorded about 240 MiB peak in the corrected fixture. The reserve trip used a combined available-memory and free-disk predicate; its exception did not record the individual counter. Assigning the exact threshold crossing would require a contemporaneous sample.

The post-window B replay also ran all 27000 scheduled slots through the staged accounting Worker, original frozen inference engine and a disposable enrolled SQLite ledger. It consumed 1133 independently witnessed executable marks and reconciled the five accounts and final checkpoint with the separate account replay.

Production recorder incidents recorded by its native service manager during the registered interval:
- 2027-01-02 14:00:02 UTC — capture guard memory_pressure
- 2027-01-02 14:00:47 UTC — Started gate-five-capture.service
- 2027-01-02 14:06:18 UTC — capture guard memory_pressure
- 2027-01-02 14:07:03 UTC — Started gate-five-capture.service
- 2027-01-02 14:09:28 UTC — capture guard io_pressure
- 2027-01-02 14:10:14 UTC — Started gate-five-capture.service
- 2027-01-02 14:22:01 UTC — supervisor requested a guarded drain: ['paper_process_unconfirmed', 'missing_or_stale_panel_stat', 'handover_authorization_unverified']
- 2027-01-02 14:22:32 UTC — Started gate-five-local.service
