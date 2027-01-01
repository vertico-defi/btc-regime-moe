# Recovery of continuous five-policy paper inference

The strict service resumed on the existing journal on January 1, 2027 at 13:52:40.900 UTC. Its December 31 shutdown had a verified clean checkpoint. Two later service invocations failed during retired-writer identification because a process working directory could not be inspected. The native start-limit denial belonged to the final invocation. Requiring every receipt and denial under that invocation excluded the original clean checkpoint. The current bounded classifier verifies the chain, receiver evidence, exclusive leases, frozen configuration, accounting and operating headroom before authorizing an ordinary start.

## Recorder and memory

The first independent-recorder release shut down on five resource checks. It lost approximately 46 seconds of observations on each native restart. During two of those incidents, half-second host samples recorded 4,175,092 and 4,083,712 KiB available. At those samples memory pressure (some/full, ten-second averages) was 0/0 and 0.14/0.14 respectively. I/O pressure was 0/0 and the physical swap counters were stable across the dips. The original recorder combined all its resource predicates into one error. The individual trigger for the earlier unsampled incidents cannot be established exactly.

Version `bounded-causal-l1-v2` was selected at 14:44:39.310 UTC. Its first accounting slot was 14:44:43.900 UTC. It preserves the 4 GiB recorder start requirement. A running recorder can retain genuine L1 samples through a dip to 3.75–4 GiB for less than five seconds. The persistence queue must contain fewer than 32 of its 128 slots, a durable commit must be less than 300 ms old, swap-in and swap-out counters must be unchanged and memory and I/O pressure must satisfy the tighter collection-only limits. Each such frame carries an entry veto. The accounting worker cancels pending entries and applies the ordinary exit and gap logic to genuine quotes. At least three healthy observations spanning six seconds are required to release the veto. A second dip within ten seconds, a prolonged or deeper dip, unavailable service health or breach of the hard resource limits fails closed. The separate parent/child admission protocol still applies to host swap activity.

## Causality and accounting

The recorder persists a real book only when its exchange and receive times are causal and within the two-second freshness rule. The consumer may recover an on-time recorder observation for feature construction. When a processing interval is absent it can carry the last eligible quote for features and records the source slot, exchange time, receive time and book identifier. A carried price never reaches booking, first-hit monitoring or a retrospective origin.

One missing non-minute slot can retain the elapsed feature window when immediately bracketed by valid slots in the same source generation. The original minute endpoint history is preserved and the missing slot remains explicitly missing. Its two bracketing timestamps are recorded when the next real input establishes isolation. Adjacent missing slots, a missing minute endpoint and an unresolved source discontinuity retain the cold-reset path. All five policies continue to use their original transforms, probabilities, thresholds and risk rules. The original strict clock is reported at committed decision origins.

The reporting commands distinguish books newly received within a grid interval, prior fresh books sampled by the recorder, feature-only carries and missing input. The calendar-day report counts deadlines that elapsed during an outage.

## Verification

The source and synthetic tests are read-only review exports or disposable fixtures. The isolated connected rehearsal used the actual parent and child adapters and preserved 69 veto-tagged sample slots. It drained cleanly and reopened the same enrolled fixture under the preceding version. The first fixture rollback exposed a missing simulated capture path in the rehearsal harness. The corrected run verified the actual version loaded on both sides of the switch.

The live switch reached a closed, flat checkpoint. The recorder's former generation had consumed the native restart allowance. The release continued from the verified checkpoint when the native interval opened, using ordinary service starts. No start-limit reset was needed.

From this publication directory, set `PYTHONPATH` to the verified five-policy source directory and the expanded forward source directory, in that order. Run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B -m unittest discover -s tests -p 'test_*.py'
```

The acceptance audit checks the authenticated supervisor, writer, receiver and recorder, all five original accounts, every post-switch economic event price, the dashboard and the recovery timer. The origin auditor reproduces all three accepted feature vectors from durable public books. The guard audit checks every restricted frame and corresponding economic action. Private journals, local credentials, balances, individual forecasts and systemd launch authority remain on the host.
