# Connected synthetic panel transition

The isolated candidate transition now supplies the authenticated lifecycle panel generation to the actual active worker during standby adoption and recovery. The connected synthetic test retains both earlier standby and active panels, rejects stale heartbeat evidence, and verifies a fresh worker heartbeat and journal recovery. Negative tests reject an unbound or non-private generation before opening the journal.

This milestone is incomplete: the connected transition is fixture-only. No production service, existing publisher, wallet, or blockchain state was changed. Controller integration, authorized publisher migration, and end-to-end operational acceptance remain outstanding.
