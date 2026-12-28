# Publisher dependency: decision preparation

The current publisher consumes the original 18-account journal. Its version-one
payload is 1,256 bytes, and the inspected deployed-program source and collector
expect that layout. The proposed five-account fixture is version two and 372
bytes; it is not accepted by those version-one components. The current loop
requires a strictly newer source timestamp, so an unchanged publisher reading a
retired, unchanging journal will retry rather than continue producing new
observations. The snapshot adapter marks old observations stale.

The active user instructions prohibit changing the active publisher, sending
blockchain transactions, accessing wallet secrets or connecting live successor
results to the public website. Therefore no real migration or source switch is
authorized by the present work. The original paper service must remain active
until a dependency arrangement is approved and independently verified.

Possible choices for later review:

1. **Separate version-two migration.** Prepare and independently test a new
   program/account and private consumer while preserving version-one history.
   Actual deployment, any signing or transactions, and a live source switch
   would require separate explicit authorization. A public website connection
   remains separately prohibited. An undeployed v2 program candidate now
   passes local synthetic entry-point tests and a Rust/Python wire round-trip;
   this does not prove deployment, on-chain behavior, fees or live migration.
   Its rejected-stage instruction returns successfully after recording a
   rejection code, so a client must inspect state before treating any payload
   as committed.
2. **Freeze the legacy publication at its final observation.** Preserve and
   verify the final legacy snapshot and accept that the unchanged publisher
   cannot advance from the stopped source. Any required publisher reconfiguration
   or change in operational expectations needs explicit authorization. This
   choice does not publish successor results and must not be represented as a
   continuously updating legacy feed.
3. **Defer the handover.** Keep the original service and publisher operating,
   continue isolated successor verification, and revisit the dependency once
   the pilot and a concrete migration plan are independently verified.

These are decision alternatives, not authorization or a claim that the real
handover, rollback, migration or pilot recovery has passed.
