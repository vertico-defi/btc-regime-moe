# Gate MoE expanded prospective paper trading — implementation in progress

The existing paper-trading experiment is separate and must not be modified. This workspace has no enrolled live expansion accounts; isolated synthetic tests may have their own writer. No order placement or exchange-account access is implemented.

The authenticated protocol is `PROTOCOL.md`. `MODEL_INVENTORY.json` enumerates 621 protocol labels only; it is not an authenticated deployment registry. `SOURCE_INVENTORY.json` records predecessor receipt identities without asserting deployment eligibility. `ADDITIONAL_DISCOVERY.md` records preliminary metadata-only checks of other sources. Candidate aliases, source lineage, full historical parity, acceptance load testing, public-feed pilot, service and dashboard remain incomplete. Never use the partial verification receipts as enrollment approval.

`./moe status`, `./moe inventory`, and `./moe verify --read-only` report the current partial state. Run synthetic tests through the separate inherited resource guard using `python -I -B src/guarded_tests.py` with the verified interpreter; tests use synthetic data. Historical partial checks explicitly identify their scope in `receipts/`. The guard must see the legacy worker and fresh heartbeat; it pauses its own worker when protection checks fail.

A restricted journal and state machine support isolated synthetic and pilot fixtures. The cohort journal contains a separately gated production scope, but no production enrollment is authorized by the current evidence and later-cohort admission remains incomplete. Synthetic rehearsals include 621 candidate labels and separate fixture references and do not establish live acceptance. The preliminary public-feed pilot loop, risk controller and fixture viewer are not certified and are not production launchers. The supported production service, full dashboard, full inventory and recovery procedure are not yet implemented. Do not start a live writer until the protocol's checks are complete.

For a synthetic fixture or an isolated pilot only, the preliminary terminal
viewer can be opened from this directory with:

```bash
../macrohft_benchmark/.venv311/bin/python -I -B src/dashboard_tui.py /absolute/path/to/fixture-or-pilot
```

Press `q` to close it. It opens the isolated journal read-only and refuses the
original forward directory. Its use does not certify a production dashboard.
For an additive-cohort synthetic fixture, use `src/cohort_dashboard.py` with
the same interpreter and directory argument; it keeps cohort account identities
separate. Production use remains blocked until its own acceptance checks pass.

Preliminary read-only commands are wired through the separate `./moe` wrapper:
`view`, `report`, `trace`, and same-cohort `compare`. They refuse to select a
production folder until one exists. In a synthetic test only, `--fixture`
selects an isolated fixture directory and the output is explicitly marked as
synthetic. The terminal viewer uses `q` to detach. If a policy exists in more
than one cohort, `trace` and `compare` require `--cohort` to prevent mixing
start dates. Live operation, complete reporting and the required end-to-end
viewer acceptance are still unverified.
