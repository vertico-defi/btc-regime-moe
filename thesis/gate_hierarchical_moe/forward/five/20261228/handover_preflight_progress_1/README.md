# Read-only handover preflight

This incomplete component reports transition blockers using legacy service identity, independently checked pilot status, publisher status and data-only standby identity and freshness. Synthetic tests cover stale and mismatched standby evidence. It does not stop or start a service, resolve publisher dependencies, perform rollback or authorize retirement. A safe retirement boundary and reversible transition remain separately required.
