# Isolated version-two program candidate

This separate source candidate models a five-record, 372-byte version-two
snapshot in a new 880-byte account layout and a distinct PDA seed. It does not
modify the version-one program or account. It is not deployed and has no
launcher, wallet, RPC endpoint or transaction code.

The candidate retains the last committed payload when a staged payload fails
its digest, layout or timestamp check. Because a failed Solana instruction
rolls state changes back, the candidate records a nonzero rejection code and
returns success for that *rejected-stage recording*. A client must inspect the
state: transaction success does not mean the snapshot committed. The matching
authority may explicitly abort a rejected stage before staging a later payload.
The Python durable fixture separately retains rejected-payload evidence.

Local unit tests call the program entry point directly with synthetic account
data. An offline client candidate parses the v2 state and prepares unsigned
instructions; a cross-language synthetic test applies its commit and abort
instructions to the Rust entry point. The abort helper currently accepts only
a matching, private synthetic archive and does not sign or send instructions.
These tests do not prove on-chain behavior, deployment compatibility, economic
costs, key control, source-switch safety or publisher readiness. Production
migration and any signing, transaction or live source switch remain prohibited
without the separate authorization and verification described in the
publisher-dependency decision memo.
