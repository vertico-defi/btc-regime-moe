# Solana research publisher: preliminary validation

This prototype is not yet a deployed or operational public dashboard. On 2026-12-25, eight Python snapshot, codec and export tests, two Rust unit tests, publisher wire and synthetic browser-decoder checks, and the static-site build passed. A point-in-time comparison of all 18 local portfolio equities with the matching checkpoint and grid midpoint agreed within 0.000001; no equity was unavailable. This check is local only and does not establish on-chain or public-page reconciliation.

The Solana 2.1 SBF toolchain initially rejected newer transitive dependencies requiring a newer Cargo; compatible versions were pinned locally and the SBF build was in progress at this milestone. Validator integration, recovery and browser tests, finalized Devnet deployment, independent publisher operation, and public GitHub Pages verification remain outstanding. No research experiment was rerun for publication. Private source records, credentials, raw data, ledgers, build artifacts and local state are excluded.

## Follow-up validation

The single-job SBF release build succeeded with compatible versions pinned in the local Cargo lockfile. On a separately keyed, low-priority local Solana 2.1 validator, signed transactions against that compiled binary passed initialization, rejection of a premature commit, two contiguous chunk writes, finalized payload readback, and rejection of a replayed sequence. The validator was stopped after the test. This is a partial integration test: independent-wallet authorization, interruption and timeout recovery, stale data and browser end-to-end rendering remain to be tested before deployment. No Devnet deployment, service activation, public Pages deployment, or public/on-chain reconciliation has been completed.

Local artifact SHA-256: Cargo.lock `755f31895b32a317b77842a21df57cf3ea5f0257ff368c17192264a3016dcaef`; validator test `b4e49b825f1f968747e73a88945a66d7f4ba56f7b7e17a5d0d8011143cdeef41`; SBF binary `1fb5e0264c8f973e9e2e90b840410680b9694e834b6130b79114e002f009f27a`. Artifacts remain local and are excluded from this report.
