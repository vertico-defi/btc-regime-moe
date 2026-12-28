# Legacy stop-boundary verification

A synthetic, source-bound test exercises the unmodified legacy engine and checkpoint assessment. An on-time decision after a flat checkpoint can create 18 pending simulated entries, which the subsequent checkpoint guard rejects; a late decision creates none. The retirement timing check rejects the immediate minute boundary. The test uses no real market observations, service actions, checkpoints or trading records.

This confirms the need for a stopped-writer, held-lock final checkpoint check before successor enrollment. It does not prevent admissions, stop a real service, verify rollback or complete the production controller. The live transition is not authorized by this milestone.

A separate read-only recovery observer checks the production generation and journal identity, fixed roster, checkpoint and cohort-plan fingerprint before classifying standby or successor recovery state. Five synthetic tests cover an empty standby, intact pending cohort, tampering, malformed checkpoint and orphan plan. A read-only check was also performed against the existing standby. Classification does not prove process identity, held ownership, permission to enroll, or restart safety; it is not connected to the active supervisor and cannot control services.

The observer additionally binds an empty standby classification to the existing independently checked process-birth identity and held writer lock before and after the journal read. This is only a point-in-time standby ownership observation: production transition authority and active successor recovery remain unimplemented.
