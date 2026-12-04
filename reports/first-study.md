# First chronological study

Source commit `8892e487dbf40c31e5997c21119b8325ad59a86f`. Data-manifest hash `94e486c45e7d9847a448f1e5306739cde3805d265f7192dd749fcab09ed7528b`. The data-manifest hash covers partition names and byte sizes, not content hashes.

Training ends before 2026-03-01 UTC, validation ends before 2026-07-01 UTC, and the final test begins on 2026-07-01 UTC. Targets crossing a split boundary are excluded from the preceding split. Contexts are 48 and 336 bars; each model chooses its context on validation data. Same eligible origins are used across models for each target.

| Target | Model | Origins | MAE USDT | Skill vs persistence |
|---|---|---:|---:|---:|
| execution | gate_linear | 99,457 | 0.834827 | -9.1286% |
| execution | cross_linear | 99,457 | 0.980698 | -28.1968% |
| execution | gate_moe | 99,457 | 0.765087 | -0.0122% |
| execution | cross_moe | 99,457 | 0.765132 | -0.0180% |
| execution | cross_moe_30s_delay | 99,457 | 0.765186 | -0.0251% |
| midpoint | gate_linear | 99,450 | 17.882186 | -0.1274% |
| midpoint | cross_linear | 99,450 | 17.877052 | -0.0986% |
| midpoint | gate_moe | 99,450 | 17.859000 | 0.0025% |
| midpoint | cross_moe | 99,450 | 17.772242 | 0.4882% |
| midpoint | cross_moe_30s_delay | 99,450 | 17.891879 | -0.1816% |

## Eligible origins by month

| UTC month | Execution | Midpoint |
|---|---:|---:|
| 2024-10 | 85,953 | 85,945 |
| 2024-11 | 83,147 | 83,137 |
| 2024-12 | 86,359 | 86,355 |
| 2025-01 | 88,498 | 88,496 |
| 2025-02 | 77,422 | 77,422 |
| 2025-03 | 88,159 | 88,157 |
| 2025-04 | 84,737 | 84,731 |
| 2025-05 | 87,378 | 87,374 |
| 2025-06 | 85,059 | 85,055 |
| 2025-07 | 88,402 | 88,398 |
| 2025-08 | 87,961 | 87,955 |
| 2025-09 | 85,954 | 85,952 |
| 2025-10 | 88,062 | 88,058 |
| 2025-11 | 85,516 | 85,512 |
| 2025-12 | 87,854 | 87,848 |
| 2026-01 | 87,711 | 87,705 |
| 2026-02 | 79,642 | 79,639 |
| 2026-03 | 87,942 | 87,938 |
| 2026-04 | 84,291 | 84,283 |
| 2026-05 | 88,498 | 88,495 |
| 2026-06 | 86,398 | 86,398 |
| 2026-07 | 88,379 | 88,375 |
| 2026-08 | 11,078 | 11,075 |

Monthly counts include train, validation, and test. Eligibility requires 336 consecutive valid two-venue input rows even for the shorter context, a usable previous OKX row for the delay test, valid targets, and uninterrupted Gate states through the outcome. The 2025-06-05 02:00–03:00 UTC origins are excluded pending resolution of the anomalous trade ID sequence. These restrictions mean the counts do not represent every potentially eligible Gate-only origin.

The OKX delay experiment substitutes the preceding archived 30-second feature row at evaluation. Recorded exchange timestamps are assumed to be available immediately; no historical network receipt times are available. The final test comprises July 1 through the available August 4 partitions. This is one chronological validation split, not an expanding walk-forward study. No older Gate-only pretraining was performed. Reconstructed books use pre-existing sequence-quality flags; original Gate book logs were unavailable for independent replay. Execution tape ties with conflicting prices are excluded, but adjacent archive completeness and cached source identity need stronger validation. These limitations preclude treating the result as a completed full-eligibility study.
