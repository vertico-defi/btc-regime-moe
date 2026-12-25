# Solana research publisher: Devnet deployment

The publisher is a paper-research prototype, not evidence of live trading or validated performance. A first finalized snapshot of all 18 portfolios was decoded from Devnet and reconciled with the exact local source checkpoint and grid quote. The source accounts and transaction-level records remain local. The source inference was stale during validation, and the dashboard is designed to expose that status.

The original SBPF v0 deployment was rejected by the Devnet loader. The unused buffer was closed and its rent returned to the dedicated wallet. The program was rebuilt for SBPF v3 and passed local Solana 4.3 initialization, staged write, finalized readback, premature commit and replay rejection checks. A separate local test checked rejection of a different signing wallet; publisher recovery after a deliberately interrupted finalized commit was also tested. The SBPF v3 binary SHA-256 is `0a58691486965fd6b500ff1738c125c6b055c9fc6e147f5369a94164e3a8f500`.

Public Devnet program: `AMtYRDH44RBPXRFLnkx54x88cDXPDivPWt2GuDbZqWbk`  
Public authority: `3qbFEJvpoP2U6TgRsbZYH3Fdsv1JxbpWwNeePRk9aNZ5`  
Public research account: `DyMSYGD5N6q4ybLrVrEPyhyTi3qCwbCXCs3DfRkxTjnL`

The independent publisher service is enabled and running. The initial committed sequence is 1. The website source was pushed in portfolio commit `06d41dd66c9c668eec0fe3c67bbb28cb3a2cf911`; its Pages deployment and repeated public cycles remain to be verified at this milestone. Credentials, keys, source account records, raw data, ledgers and binaries are excluded from this publication. No experiment was rerun for delivery.
