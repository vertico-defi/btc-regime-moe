# Five-policy availability and recorder decision

**Recommend one isolated 120-minute public-input shadow. Retain the strict production guard.** The recorder passed controlled delay, overflow, interrupted persistence, deterministic filter recovery and accounting checks. The directly observed production interruption after cutover arose from a freshness failure and reconnect in the same writer. Additional storage headroom is a separate priority for the seven-day objective. [Reviewed scope and execution command](SHADOW.md) · [Qualification](QUALIFICATION.md)

## Production observation

From the confirmed 10:31:04.624 UTC instrumentation switch through the committed 11:49:16.000 UTC slot on 31 December 2026, all five portfolios retained the same authenticated supervisor, exclusive writer, journal generation and original enrollment. Two production snapshots advanced 2,000 ms, with exchange quote ages of 448 and 533 ms. The latest verified exchange timestamp was 11:49:15.845 UTC. The independent receiver owned its expected socket and bounded file. It held 0 bytes. The recovery timer was active and enabled.

| Scheduled UTC minute classification | Count |
|---|---:|
| All scheduled minute boundaries after switch | 78 |
| Complete and timely five-policy inference | 18 (23.08%) |
| Timely with entry permission / timely with an entry veto | 18 / 0 |
| Initial cold warm-up | 30 |
| Later broken lookback | 30 |
| Between writers / late or partial / eligible without a batch | 0 / 0 / 0 |

All scheduled minutes are included. Over the 48 minutes after initial warm-up, 18 were timely (37.50%). Recorded finish delays ranged from 2 to 5 ms, with a median of 3 ms. Timing is measured through decision completion; durable commit and execution are distinct events. Final in-scope decision at 11:49:00.000 UTC. Production's all-time missed-slot counter has a different denominator.

### Interruption evidence

| UTC interval or event | Verified outcome |
|---|---|
| 10:31:03.200 predecessor cutoff to 10:31:08.900 first successor slot | Planned cutover, 56 unobserved between-writer grid slots, zero scheduled minute boundaries between them. |
| 10:31:08.900–10:31:10.200 | Fourteen recorded startup slots with no usable book. First valid successor slot 10:31:10.300. Thirty cold-start minutes. First timely batch at 11:02:00.000. |
| 11:18:21.700–11:18:24.600 | Thirty consecutive recorded slots without a usable quote. The prior valid slot was 11:18:21.600 with an exchange timestamp of 11:18:19.694. Its age reached 2,006 ms at the first invalid boundary. The reader logged a ValueError reconnect at 11:18:22.335, resubscribed at 11:18:24.357, and the writer recorded a fresh book at 11:18:24.700. |

A fresh five-policy decision was committed at 11:49:00.000 UTC, the first eligible minute following the gap. There were zero omitted grid slots inside the successor session. The reconnect, source invalidation, grid continuity and resulting strict-clock reset are confirmed. The precise upstream cause of the stale interval and the offending message or exception subtype are unknown. Network delay, feed behavior and local reader scheduling cannot be separated from these records. An independent recorder cannot recover prices that were never observed in time.

### Resources, heartbeat and recovery

All 2,275 retained operational samples since the switch showed a cumulative swap delta of zero pages in and out across the observed endpoints. Minimum available RAM was 4,383,064 KiB. Maximum memory PSI avg10 some/full was 0.36/0.36 and maximum I/O PSI was 2.5/1.99. The 4 samples within 3.5 seconds of the reconnect had at least 6,243,620 KiB available, zero swap delta, zero memory and I/O PSI, and clear alerts. There was one expected bootstrap alert and zero subsequent guard drains, heartbeat-failure notices, recovery starts or cooldowns in this observation. The timer helper completed 15 ordinary checks. The writer remained the same process. Diagnostic silence alone was never used to establish health.

Independent health watchers recorded 164 samples during disposable tasks, with a maximum production committed-slot age of 568 ms. The deployment heartbeat and lease checks also passed at current observation. The exact heartbeat age at the earlier feed exception was not retained. One read-only custody probe rejected its freshness sample. The next probe authenticated the same writer and the complete session grid shows no extra invalid-price interval there. The three historical host-file mismatches in the older recorder preflight were resolved by checking both signed-off release trees.

The earlier 24-hour review associated 449 missed minutes with swap-only stops and 258 with memory pressure. Prior disposable events measured isolated 8 and 12 KiB swap-ins. This instrumented production period supplied zero new swap-, memory- or I/O-triggered stops. It provides no production basis for relaxing any threshold or shortening cooldown. Continue collecting naturally correlated parent and worker samples, deadline lag and clean closure evidence before reopening a bounded entry-veto proposal. [Earlier incident evidence](../availability_guard_protocol_v2/REPORT.md)

## Storage and runway

At 2026-12-31T11:49:16.918+00:00, free space was 33,764,782,080 bytes against the 32,914,573,422-byte complete operating requirement, leaving **850,208,658 bytes (0.792 GiB)**. The initial (11:20:57 UTC) check had 33,886,842,880 bytes free. The local qualification directory currently accounts for 109,367,296 allocated bytes.

| Basis | Measured growth or net consumption | Conditional runway to the operating threshold |
|---|---:|---:|
| Enrolled main journal plus appended operational health rows since the switch | 3,280,896 + 1,063,587 bytes over 1.30 hours, 80.0 MB/day | 10.6 days with only that growth |
| All allocated blocks in the enrolled generation, including WAL, SHM and panels | 1,572,864 bytes over 0.46 hours, 82.0 MB/day | 10.4 days at that rate |
| Entire shared filesystem, 2026-12-30T11:49:15.014+00:00 to 2026-12-31T11:49:15.274+00:00 | 633,384,960 bytes net over 24.00 hours, 633.4 MB/day | **1.34 days** at that rate |

These are conditional estimates. The shared-filesystem rate includes competing allocations, releases, retained experiment evidence and the closed cutover copy. It can change abruptly. At the observed daily net rate, seven days would require another 3.34 GiB above current headroom. The protected reserve and operating allowance remain fully budgeted. An independently stored, byte-identical duplicate installer accounts for 92,180,480 bytes. Two large downloaded installation images are possible off-volume archival candidates subject to owner review. No files were removed. The production journal, sidecars, checkpoints and retained experiment evidence are excluded from cleanup.

## Next decision

Approve only the isolated shadow described in the proposal if its start-time resource and custody checks pass. The proposal SHA-256 is `65906145126b80d96fddf7d9561a6db029f9a9b28bb793ebd9bdbccc813d598f`. Its source and fixture branch are connected through the guarded entry point. Production accounts and service definitions are outside its scope. The previous long paced comparison remains incomplete; the new qualification demonstrates the specified delays, safety properties and recovery under controlled conditions. A live shadow is needed to measure exchange input, divergence between independent public subscriptions and sustained capture during actual host contention.

The synthetic paired result was 89 timely batches for independent capture versus 29 for coupled capture. The real 245 and 450 ms pause cases, controlled overflow, warm HMM restart, late-entry veto and independent 110-event accounting replay passed. The trial is a measurement proposal and the public branch awaits separate authorization. [Detailed measurements](QUALIFICATION.md)

The target of greater than 99% timely joint inference permits at most 14 missed minutes in each full UTC day. A single three-second invalid-book interval in this production session cost a fresh 30-minute lookback. The shadow should separately count genuine source gaps and avoidable consumer-induced capture losses. Seven full days with zero accounting, causality and ownership violations require additional observation and storage capacity. [Verified implementation milestone](https://github.com/vertico-defi/btc-regime-moe/commit/4fdcb42d80b0ed33a4f0d487e54c39fd4a46c553)
