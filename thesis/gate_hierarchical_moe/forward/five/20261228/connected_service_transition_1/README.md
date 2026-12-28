# Connected synthetic service-to-worker transition

A uniquely named temporary user service, synthetic writer lock and synthetic evidence are used to exercise the connected standby-to-active worker, one retained reader and journal, and three five-policy synthetic decisions. The test uses a simulated quote clock and simulated heartbeat; a separate fixture checks a real worker-generated heartbeat. Related isolated lock, supervisor, capture and rollback checks also run.

This remains an incomplete milestone. No production service was retired, no publisher was migrated and no real handover was launched. Production authorization, publisher resolution, controller and worker integration, and operational acceptance remain required.
