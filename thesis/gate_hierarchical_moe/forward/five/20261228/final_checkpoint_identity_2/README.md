# Final checkpoint identity preparation

This candidate captures a compact, hash-bound identity of the last committed
original checkpoint in a read-only SQLite transaction. Its production entry
requires the original unit to be inactive and disabled, an exclusive original
writer lease held by the caller, a matching flat checkpoint, an unchanged
journal identity, source hashes matching independently verified interim
evidence, the same stored signature, a final cutoff no earlier than the interim
cutoff and the existing measured disk allowance.
It never stops or starts a service, creates a retirement proof, or produces the
final thesis tables. It refuses to overwrite an existing receipt.

A synthetic journal and stopped temporary systemd fixture test the real capture
function and its rejection of an exposed account and an existing receipt. The
source-bound lifecycle suite passed 53 tests. The production entry has not been
executed. A future authenticated controller must still enforce the complete
resource guard, independently verify retirement and final reporting, and
integrate this capture without delaying safe successor activation.
