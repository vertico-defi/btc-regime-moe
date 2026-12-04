# Forward rehearsal status

NOT READY for activation. The journal and forecasting components are not connected to a live bar builder or an automatic decision/outcome scheduler. There has been no end-to-end live rehearsal, so no start/resume forecasting command is provided. Do not treat receive-only data as January confirmation forecasts.

Checks completed so far:

- A short public-feed journal test connected to Gate and OKX. Offline reconstruction replayed an OKX snapshot and 158 incremental book messages, retaining 400 levels on each side and a continuous sequence over that sample.
- An artificial sequence-gap test invalidated the local OKX book and required a new snapshot.
- Historical prepared-bar replay matched 4,513 online feature vectors to the historical feature function.
- A synthetic bar-component test exercised V1, persistence, and the frozen all-feature linear model, durable forecast inserts, restart replay with duplicate suppression, an outcome insert, and feature warmup after a gap. A separate ledger test rejects conflicting duplicates and early outcomes.

These component tests do not demonstrate that live messages are timestamped, aggregated, scheduled, and durably forecast end to end under disconnect, restart, clock skew, and delayed writes. Automatic recovery and scoring need to be implemented and rehearsed with actual feed timing. The January primary and secondary comparisons remain documented in `forward-protocol.md`; that protocol remains inactive.
