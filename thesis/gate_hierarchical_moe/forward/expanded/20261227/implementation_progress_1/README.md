# Gate MoE expanded prospective paper trading — implementation in progress

The existing paper-trading experiment is separate and must not be modified. This workspace has no running writer or enrolled expansion accounts. No order placement or exchange-account access is implemented.

The authenticated protocol is `PROTOCOL.md`. `MODEL_INVENTORY.json` enumerates 621 protocol labels only; it is not an authenticated deployment registry. `SOURCE_INVENTORY.json` records predecessor receipt identities without asserting deployment eligibility. Candidate aliases, source lineage, full historical parity, an integrated accounting engine, load testing, public-feed pilot, service and dashboard remain incomplete. Never use the partial verification receipts as enrollment approval.

`./moe status`, `./moe inventory`, and `./moe verify --read-only` report the current partial state. Run synthetic tests through the separate inherited resource guard using `python -I -B src/guarded_tests.py` with the verified interpreter; tests use synthetic data. Historical partial checks explicitly identify their scope in `receipts/`. The guard must see the legacy worker and fresh heartbeat; it pauses its own worker when protection checks fail.

The supported production service, durable journal, full dashboard, full inventory and recovery procedure are not yet implemented. Do not start a writer until the protocol's checks are complete.
