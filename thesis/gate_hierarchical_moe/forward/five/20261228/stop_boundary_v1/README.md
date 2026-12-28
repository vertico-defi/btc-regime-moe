# Legacy stop-boundary verification

A synthetic, source-bound test exercises the unmodified legacy engine and checkpoint assessment. An on-time decision after a flat checkpoint can create 18 pending simulated entries, which the subsequent checkpoint guard rejects; a late decision creates none. The retirement timing check rejects the immediate minute boundary. The test uses no real market observations, service actions, checkpoints or trading records.

This confirms the need for a stopped-writer, held-lock final checkpoint check before successor enrollment. It does not prevent admissions, stop a real service, verify rollback or complete the production controller. The live transition is not authorized by this milestone.
