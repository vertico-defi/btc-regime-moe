# Storage recovery and production availability · 31 December 2026

**All 36 authorized caches were removed, and the offline forecast comparison qualified for separate approval.** Production committed 218 timely simultaneous five-policy decisions out of 311 scheduled minutes (70.10%) from the instrumentation exchange at 10:31:04.624 through the committed cutoff at 15:42:31.000 UTC. One timely batch completed under an entry veto. The census includes each UTC minute after the exchange through the closed read cutoff.

## Production minute disposition

| First UTC minute | Last UTC minute | Count | Observed disposition |
|---|---|---:|---|
| 10:32 | 11:01 | 30 | Initial feature warm-up |
| 11:02 | 11:18 | 17 | Timely, entries permitted |
| 11:19 | 11:48 | 30 | Invalid quote inside strict lookback |
| 11:49 | 15:05 | 197 | Timely, entries permitted |
| 15:06 | 15:06 | 1 | Timely, entries vetoed |
| 15:07 | 15:08 | 2 | Automatic restart, feature warm-up |
| 15:09 | 15:09 | 1 | Between writers |
| 15:10 | 15:39 | 30 | Automatic restart, feature warm-up |
| 15:40 | 15:42 | 3 | Timely, entries permitted |

The ranges partition the entire schedule. The local CSV contains the policy count, actual finish delay and risk permission separately for each origin. A warm-up or a between-writer minute is counted once even when several earlier incidents could have prevented eligibility.

## Interruptions and recovery

At startup, 14 recorded slots lacked a valid book. At 11:18:21.700–11:18:24.600 UTC, 30 consecutive observations lacked a valid book. A public reader ValueError triggered a reconnect at 11:18:22.335 and it resubscribed at 11:18:24.357. The resource samples bracketing the reconnect showed no alerts. The exact offending message was unavailable. The 30 missed origins from 11:19 through 11:48 follow directly from the frozen 18,001-slot lookback.

| Guard trigger UTC | Swap-in / out | Available RAM | Memory PSI some/full | I/O PSI some/full | Final clean slot UTC | Successor first slot UTC |
|---|---:|---:|---|---|---|
| 15:05:29.719 | 4 / 0 KiB | 6.54 GiB | 0.00/0.00 | 0.00/0.00 | 15:06:07.500 | 15:06:42.900 |
| 15:08:04.663 | 132 / 0 KiB | 6.50 GiB | 0.00/0.00 | 0.01/0.01 | 15:08:04.700 | 15:08:40.300 |
| 15:08:59.278 | 0 / 260 KiB | 5.55 GiB | 0.00/0.00 | 0.00/0.00 | 15:08:59.300 | 15:09:34.800 |

The receiver records authenticate 3 strict swap-triggered drains. Systemd scheduled 3 automatic service restarts. The recovery timer completed 62 polls over the census. The systemd service restart path performed these recoveries. Each closed writer left a clean checkpoint. The inter-session gaps can span a scheduled origin even though there were zero omitted grid slots inside the recorded writer sessions. Fresh subscriptions after restart each began with missing books. Per-process attribution for the swap I/O is unavailable. The three triggering samples preceded the start of the destructive cleanup pass. One disposable preview stopped at a production heartbeat alert and later completed under healthy checks.

The last five-policy decision at the cutoff was 15:42:00.000 UTC. The latest authenticated sample measured a quote age of 569 ms. The same five production accounts retain their enrollment. The finish delays at the final three origins were 2, 2, 2 ms, in chronological order. Production controls were read only.

## Reclaimed space and runway

The deletion receipts identify 7,857,254,400 allocated bytes removed (7.318 GiB), with a filesystem increase of 7,852,306,432 bytes (7.313 GiB) during the operation. Independent per-file previews matched all 36 originals. All 1,095 named daily arrays and the retained dependency identities were checked again after removal. A post-removal restore of 71,969,040 bytes matched the original hash with the original cache path absent.

At 15:43:06.417 UTC the filesystem had 41,482,485,760 bytes available and 8,567,912,338 bytes (7.98 GiB) above the 32,914,573,422-byte operating requirement. Adjusting the trailing 24-hour filesystem change for the known released allocation gives 670.4 MB/day and **12.8 days of estimated runway**. The pre-cleanup 24-hour draw independently implies 14.8 days at current headroom. The production main journal and health log alone imply 105.5 days. Shared-host demand varies. These are projections to the operating threshold.

## Next decision

The connected E branch reproduced all 89 eligible five-policy forecasts and REG posteriors on the accepted public interval. The synthetic interior-gap fixture added 30 forecast-eligible minutes. The real interval added zero. The prospective 24-hour result remains unknown. Approve only the isolated comparison and its proposed separate storage allocation if desired. Sealed proposal SHA-256 `d24b05c832ecce126622468fdd5e1b42800ce220c0c4ad6dc6f0b328d6db0574`. [Qualification results](QUALIFICATION.md) · [Experiment scope](PROPOSAL.md) · [Exact execution commands](EXECUTION.md) · [Restoration procedure](../group2_storage_recovery_v1/RESTORATION.md)
