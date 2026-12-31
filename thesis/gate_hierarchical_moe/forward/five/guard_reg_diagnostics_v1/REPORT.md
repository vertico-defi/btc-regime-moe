# Guard stops and REG recovery

**Production was receiving fresh quotes and warming up at 06:24:31 UTC on 31 December 2026.** The 06:15 check found a failed service with no writer. The timer began its two-minute quiet check at 06:20 and the new session committed its first slot at 06:22:07.500. At 06:24:29.864 and 06:24:31.865 the journal and quote both advanced. Quote ages were 540 and 517 ms. The latter checkpoint contained five accounts, no saved fault and 1,428 of the required 18,001 consecutive valid slots. The subsequent risk sample allowed new entries and had no alerts. The session had yet to qualify for inference. The latest three timely five-policy batches were from the previous session at 05:13, 05:14 and 05:15 UTC. Their finish delays were 3, 4 and 4 ms and all three passed risk.

## Observed recovery and interruption costs

The 30 December 23:27:03 UTC start request led to a first slot at 23:27:08.200. The preceding guard gap was 65 min 8 s between committed slots and included 65 minute boundaries. The first fresh joint inference came at 23:58:00 UTC, 30 min 57 s after the start request. It was followed by timely risk-permitted batches at 23:59 and 00:00. Across that session, 30 minute boundaries fell in initial warm-up and all 11 subsequent boundaries produced timely five-policy batches. Three of the 11 had risk vetoes. There were 14 invalid quote slots, zero omitted grid slots, zero post-warm-up unavailable decision minutes and zero late batches. Model abstentions count as forecasts.

| 30 December event, UTC | Effective guard and observation | Interpretation |
|---|---|---|
| 22:12:21.454, independent disposable arm | Driver observed +2 host pages in, 0 out, 6,069,424 KiB available, memory and I/O PSI some/full both 0/0. Production heartbeat age 454 ms. Nearest preceding disposable consumer start was 0.733 ms after its boundary. | The driver's equality check stopped the disposable worker. Its own preceding sample was healthy. |
| 22:17:07.756, coupled disposable arm | Arm watcher observed +3 host pages in, 0 out, 6,170,620 KiB available, memory PSI 0.04/0.04 and I/O PSI 0/0. Production heartbeat age 256 ms. Nearest preceding disposable processing start was 0.708 ms after schedule. | The arm's own swap check stopped it. Neither disposable delay measures production scheduling. |
| 22:22:00, production | Restored original parent reported swap activity. The matched writer's last committed slot was 22:22:00.200. Worker-side telemetry 1.062 s before that slot showed 6,782,904 KiB available, zero memory and I/O PSI, clear risk and unchanged host counters across the four nearby samples. | The stopped panel and process-exit event agree on writer and cutoff. The parent's precise counter delta, page direction, pressure at detection and writer scheduling delay are unknown. |

One host page was 4 KiB. Global swap and PSI readings do not identify a process that faulted a page. In the 24 hours ending 31 December at 06:15 UTC, service logs contained 30 guarded-drain exceptions. Fifteen named swap alone, nine memory pressure alone, two I/O pressure alone and four heartbeat or mixed lifecycle conditions. There were seven start-limit notices. These counts establish recurrence. They do not establish that an individual drain was unnecessary.

## Synthetic guard classification

The authenticated candidate copies exercised the actual parent and child handlers over local credential-checked sockets, using virtual time, synthetic counters and disposable SQLite accounting. All eleven scenario traces matched between original and instrumented handlers for admission, drain flags and committed economic events. Private-channel payloads and nonces were excluded from the diagnostic receipts.

| Stimulus | First failing check and outcome |
|---|---|
| 500 → 502 → 502, no parent reply in two ticks | No failure. Entry veto took effect immediately, canceled pending entries and remained active. |
| 500 → 501 → 502 before confirmation | Additional worker swap event on the second tick. Worker failed and drained with the channel still connected. |
| 500 → 502 with no valid quote | Quote unavailable during an active veto. Same failure and connectivity flags. |
| Malformed message from the authenticated parent | Admission challenge validation failed. Same flags again. |
| Valid block, hold, release and resume | No failure. Veto persisted through release acknowledgement and cleared on the bound resume. |
| Additional pulse 100 ms after the first | Parent policy rejected a repeat within 10 seconds and required a drain. |
| Stale acknowledgement | Parent rejected the acknowledgement at 451 ms against a 450 ms lifetime. |
| Peer EOF / one page swapped out | EOF set both worker failure and disconnection. The separate swap-out fixture tripped the parent swap-out predicate. |
| Pending or in-flight entry crossed the veto | Pending orders canceled. In-flight provisional admissions were removed. Normal exits remained available. An ambiguous physical counter change across durable fill commit preserved the committed fills and drained. |

The rolled-back loop can describe a legitimate resource stop as a guard-channel failure. It checks the combined worker failure flag after clean accounting drain. The two historical candidate sessions each completed a measured 8 KiB veto and release; neither left the first failing predicate for its subsequent drain. The synthetic cases demonstrate ambiguity and cannot identify either historical cause. The later disposable and production stops used different guards.

## Deterministic REG recovery

The 42,000-slot virtual fixture omitted only control slot 20,456. D produced minutes 30–69. A produced 30–34 and 65–69. Their ten common origins had identical inputs, all 40 stateless policy forecast records matched exactly, and all five calls agreed at every common origin. A reset to its initial HMM prior at minute 65 while D propagated its previous posterior. Replaying the same prior and reset convention in a separate filter gave exact five-policy forecast and posterior equality on all ten origins.

| Elapsed minute | Max absolute prior difference | Max absolute posterior difference | REG direction probability, D minus A | REG call |
|---:|---:|---:|---:|---|
| 65 | 0.652491 | 2.670e−6 | −7.516e−10 | Equal |
| 66 | 2.626e−6 | 5.305e−11 | +6.140e−14 | Equal |
| 67 | 5.227e−11 | 1.332e−15 | 0 | Equal |
| 68 | 1.250e−15 | 2.960e−20 | 0 | Equal |
| 69 | 2.920e−20 | 4.488e−25 | 0 | Equal |

Independent replay reconciled every committed event and all five final account states separately for each path. D recorded 12 entries and nine exits. A recorded six entries and three gap exits. Each ended with three open synthetic positions and no pending entries. This establishes recovery logic for one imposed gap. The interrupted wall-clock qualification remains inconclusive.

**Recommended next action.** Qualify a structured first-failure receipt shared by the resource supervisor, worker and recovery classifier in a disposable rehearsal. Bind it to the worker session and sequence, with the triggering predicate, both counter samples and monotonic sample times, acknowledgement age, heartbeat age and deadline lag. Use the existing ownership and checkpoint checks to distinguish an evidenced clean resource drain from a transport or identity fault. Keep ambiguous cases fail-closed. This addresses misclassification and provides the measurements needed to decide whether a sustained-pressure threshold would reduce downtime safely. The available evidence does not justify relaxing the live guard.

[Guard scenarios](veto_probe.json) · [REG aggregates](reg_probe.json) · [Source verification](provenance.json)
