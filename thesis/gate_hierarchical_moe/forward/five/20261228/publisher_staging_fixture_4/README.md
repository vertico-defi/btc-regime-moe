# Synthetic version-two staged publisher model

This in-memory fixture explores a five-account version-two payload and a
separate staged commit with contiguous chunks, a digest, monotone sequence and
source time, and an isolated versioned consumer. The authority is synthetic
bytes. Tests cover resuming a partial stage, rejected authority and chunks,
digest failure and preservation of the prior snapshot.

An isolated SQLite fixture now records terminal digest, payload and timestamp
rejections. Only the matching synthetic authority can abort a rejected stage;
its payload and hashes remain in rejection history. Tests close the first
process, recover the rejected stage in a second process, reject an unauthorized
abort, retain the previous committed snapshot and commit a later valid payload.

No wallet, real account, blockchain transaction, live source or network is
accessed. This is not a Solana program, a deployed account layout, a verified
publisher migration or permission to change the active publisher.
The inspected legacy program's existing begin instruction can replace an
incomplete stage; this fixture's explicit rejected-stage abort is a proposed
version-two behavior and is not an implemented legacy-chain instruction.
