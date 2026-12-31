# Production instrumentation cutoff

On 31 December 2026 the enrolled five-policy paper service switched to the six-file release approved in [the instrumentation proposal](../guard_repair_v1/proposal.json). The approved proposal SHA-256 was `1731503cbe8144c0170a3bb1365b482149b9f12af23bf4eb1610ee8ec877198d`. The predecessor full-tree fingerprint was `f467a83d6a2b40c16f1a4b6829373483082eb1a8a87febeb5d1b0ac761eff12a`. The instrumented tree fingerprint was `24ba8a6cce51ff902f9e3143389d738eac3b75f3295124570804d237f282c02c`. Both operating periods used the restored strict resource policy.

| Event | UTC |
|---|---|
| Final committed predecessor slot | 10:31:03.200 |
| Atomic release selection bracket | 10:31:04.618949795 to 10:31:04.624560852 |
| First committed successor slot | 10:31:08.900 |

The pre-stop and closed checkpoints each passed the flat, no-pending check for all five accounts. Enrollment and every field of each account other than the advancing clock matched. The closed journal passed SQLite integrity checking. A local, independently hashed closed copy preserves the cutoff. The successor retained the journal file identity and linked its first session to that exact checkpoint. There were 56 unobserved 100 ms grid slots between writers.

| Pre-switch table | Rows matched exactly in the successor journal |
|---|---:|
| Observations | 1,674,704 |
| Decisions | 976 |
| Accounting events | 256 |
| Daily marks | 10 |
| Sessions | 58 |
| Enrollment plans | 1 |

The first two production custody samples verified an exclusive successor writer, matching heartbeat, original retirement evidence, 32 frozen parameter identities, all six reviewed source files and the active diagnostics credential. The recovery timer was enabled and active. The independent receiver owned the private Unix socket and bounded receipt file. The dashboard subsequently measured 2,000 ms of committed progress and exchange quote ages of 311 and 309 ms. The displayed latest batch at 10:31 UTC still belonged to the predecessor. Post-warm-up acceptance is a separate measurement.

The published material contains aggregate measurements and release identifiers. Host credentials, service identities, receipts, market observations, decisions, per-account balances and both journal copies stay local.
