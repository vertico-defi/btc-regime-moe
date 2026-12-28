# Fail-closed original-writer lease boundary

The previous candidate accepted an arbitrary caller callback as handover authorization. That callback was not proof of publisher migration. Live original-writer lock acquisition is now explicitly disabled until a real authenticated publisher and handover authority is implemented. The synthetic exclusive-lock and temporary-service rollback rehearsals remain available.

This remains an incomplete milestone. No production service was retired, no publisher was migrated and no real handover was launched. Production controller and authorization integration, publisher resolution, worker transition and operational acceptance remain required.
