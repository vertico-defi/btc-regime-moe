# Phase 1F execution notes

Before frozen input verification or any pilot, corrected the Phase 1 source manifest lookup to accept its actual root-relative keys as well as the previously expected absolute keys. The manifest itself remains pinned by SHA-256, and the selected file must still match its recorded hash exactly. The initial failed check is recorded in run.log.

The original protocol is included byte for byte. Its SHA-256 is 59e70e41004fe2655879c72da5fed9b401a1789befba269652c39a5c4ae2fcc1.

The user subsequently requested consistent GitHub publication of thesis work. This authorises project-specific GitHub pushes in addition to the local experiment. The runner records publication separately from scientific completion. Only the existing upstream is eligible. No raw grid, individual ledger, model file, credentials or reserved data are candidates. See GITHUB.md.

The local 1F implementation uses the verified 1E simulator with one explicit optional annual entry guard. Production passes its unchanged annual end. The pilot observes an earlier prefix while retaining that same prospective year-end guard, ending on a common flat boundary. No positions are force-liquidated. The trace adapter derives the same 1E fields with independent breakout and direction indices. The independent verifier reconstructs signals, orders, inventory and equity from the original quotes and individual trades.

For one controlled interruption the pilot intentionally stops a trace write sequence before account commit, then restarts that path from its beginning. Recovery requires the final commit marker and matching content hashes. An original ledger discrepancy, missing required local record or unresolved valuation is reported explicitly. The launcher will not estimate missing forecasts or replace observed price paths with simulated prices.

The compact 1E source supplied for offline verification contains calendar returns and aggregate counts. Its 54 relevant annual summaries can be checked without individual ledgers. Only the local Stage 1F verification can qualify accounts for reuse. The offline checks in code/baseline are for the existing calibration cells only.
