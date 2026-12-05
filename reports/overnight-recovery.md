# Overnight rehearsal recovery — in progress

The 2026-12-05 read-only audit found 935 confirmed forecasts and 933 matched outcomes before a controlled restart, with no overnight feed gaps recorded. The two then-pending forecasts were retained exactly once. Their horizons were unobservable: one passed during downtime and one fell in the partial startup bar. Both were explicitly marked with their reasons; no outcome was fabricated. Three startup-bar decisions have been skipped across the journal's lifetime.

The earliest matched forecast was independently reconstructed from 1,024,746 locally journaled messages over 337 valid bars. The replay used only receipt timestamps strictly earlier than each decision; the two model predictions matched the saved values exactly. Its source trace and per-forecast records remain local. The frozen models, historical data, existing releases, and backfill were not modified.

A controlled restart occurred on 2026-12-05 at 07:55:44 UTC. The resumed recorder resets its context and needs 337 consecutive valid bars before another forecast. **The first matched post-restart forecast is not yet verified.** Any gap restarts the warmup. This rehearsal is separate from the proposed January confirmation.

The fix records an explicit `unobservable` reason for a confirmed pending forecast if its horizon passed before restart or if its horizon decision was skipped. Synthetic tests verify retention and the missing-outcome marking. The restart itself confirmed the two pending forecasts survived without duplication, but the live post-warmup recovery outcome remains outstanding.
