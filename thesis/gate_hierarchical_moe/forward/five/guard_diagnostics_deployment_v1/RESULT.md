# Production verification

The instrumentation deployment passed at 2026-12-31T11:04:20.149Z. The same enrolled exclusive writer produced three consecutive timely batches for VOL, NET, FIX, GATE and REG. The verification covered 19,201 consecutive eligible 100 ms observations through the third origin, including the first origin's complete 18,001-slot lookback.

| Scheduled origin, UTC | Decision finish delay | New-entry risk permission |
|---|---:|---|
| 2026-12-31T11:02:00.000Z | 3 ms | Permitted |
| 2026-12-31T11:03:00.000Z | 5 ms | Permitted |
| 2026-12-31T11:04:00.000Z | 3 ms | Permitted |

The two authenticated journal samples advanced 2,000 ms. Exchange quote ages were 448 and 532 ms. The dashboard independently observed an advancing journal and five accounts. The timer was active and enabled. The receiver process held both its private datagram socket and the private output file, with 0 bytes used of 4 MiB at verification. No diagnostic incident was injected. Future incident capture still depends on delivery and independent corroboration.

[Cutover and historical reconciliation](CUTOVER.md) · [Aggregate measurements](verification.json) · [Reliability priorities](RELIABILITY.md)
