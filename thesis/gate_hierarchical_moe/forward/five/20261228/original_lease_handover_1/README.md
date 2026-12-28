# Original-writer lease candidate

The candidate checks separately supplied handover authorization and original service state before opening the existing lock, uses nonblocking exclusive flock, and rechecks authorization, service state and lock identity afterward. It is connected to the temporary-service handover, capture and rollback rehearsal. The actual active service was rejected before opening its writer lock in a read-only check.

This remains an incomplete milestone. The callback is not an authorization provider or proof of publisher migration. No production service was retired, no publisher was migrated and no real handover was launched. A production controller, authenticated publisher resolution, worker transition and operational acceptance remain required.
