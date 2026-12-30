# Bounded swap-in guard production period

The amended guard ran in two writer sessions. Neither session completed the continuous 30-minute feature warm-up. The amendment produced zero simultaneous decision batches against an acceptance requirement of three consecutive five-policy batches. The operator selected the original release for rollback.

The amended six-file guard manifest has SHA-256 `75db26a0e70a83b2f74b6be8aa03cfd70bcb79706dac02bb9cc6d751f6cf9c08`. The digest covers the sorted, compact JSON map of file names to SHA-256 digests. [Reviewed implementation](https://github.com/vertico-defi/btc-regime-moe/commit/7e2b62c7db0aadf80b0a6e8e8c23a5dbadc375f5)

## Operating periods

| Evidence | UTC |
|---|---|
| Original guard, last committed slot | 2026-12-30 13:57:11.600 |
| Amended release, exchange confirmed | 2026-12-30 13:57:12.848137966 |
| Amended guard, first committed slot | 2026-12-30 13:57:17.300 |
| First amended session, clean final checkpoint | 2026-12-30 13:57:32.800 |
| Second amended session, first committed slot | 2026-12-30 13:58:08.300 |
| Second amended session, clean final checkpoint | 2026-12-30 14:25:12.600 |
| Original release selected for rollback | 2026-12-30 14:25:44.303 |
| Restored original guard, first committed slot | 2026-12-30 15:27:51.300 |

The five enrolled portfolios were flat with no pending entries at the switch. Across the amended sessions the journal recorded 16,395 observation rows and zero accounting events. All five balances and the original enrollment were verified at the final checkpoint.

The closed pre-switch copy matched every prior journal row by row identifier and value. The comparison covered 1,095,485 observations, 559 decision batches, 108 accounting events, 35 sessions, 5 daily marks and one cohort plan.

## Guard behavior and rollback

Two authenticated isolated swap-in events each measured 8 KiB. Quiet windows measured 6.619 and 6.613 seconds from the first healthy challenge. The journal committed 178 causal, fresh observations across 178 scheduled slots during those veto intervals. Both releases completed. There were no entry signals or fills during either interval.

Both amended workers drained accounting cleanly and exited with a guard-channel failure. The worker collapsed several failure paths into the same message, so the exact failing condition remains unknown. Systemd restarted the first worker from its final checkpoint. Its configured start limit rejected the next automatic restart and the immediate rollback start. The recovery timer examined the incident and declined dispatch because the guard-channel failure did not match its enrolled resource-drain or heartbeat evidence.

There were 28 scheduled UTC minute boundaries between the first and last amended slots. A writer recorded a slot at 27 boundaries. The remaining boundary fell between sessions. All 28 lacked an eligible five-policy decision. Within the two sessions, two gaps omitted 5 slots. The longest uninterrupted valid run was 7,219 observations against the required 18,001.

After the existing one-hour cooldown and a verified two-minute quiet period, the restored supervisor started its sole writer from the amended worker's final checkpoint. Two samples from that writer advanced by 2,500 ms. Their exchange quote ages were 594 and 177 ms. The dashboard independently observed advancing commits for all five accounts. Checks confirmed the active recovery timer, journal integrity, original source manifest and all 32 frozen parameter hashes.

The 35-minute post-rollback observation ended at 2026-12-30 16:02:51.327 UTC. Three consecutive five-policy decisions had not been verified by that time.
The latest committed slot was 2026-12-30 16:02:51.000 UTC with a current uninterrupted run of 2,451 valid slots.

During the 35-minute follow-up, the restored writer recorded 20,990 observation rows. Across 3 gaps it omitted 8 scheduled slots. Its longest uninterrupted valid run was 6,422 slots and it committed 0 decision batches. The final live dashboard check showed five accounts, an advancing journal and an active writer under the original guard.
