# Aggregate boundary and standby preflight

The read-only preflight binds an aggregate original checkpoint observation to a stable writer identity and checks the standby journal and writer lock separately. A flat snapshot is not a safe retirement boundary: decisions can race shutdown, and publisher resolution, controller authorization, rollback and standby readiness remain separate requirements.

Source-bound readiness tests must be prepared and verified without disrupting a running standby. This milestone does not authorize or initiate retirement, enrollment or publisher migration.
