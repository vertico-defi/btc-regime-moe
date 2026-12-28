# Read-only standby journal and ownership attestation

The handover preflight now independently checks the standby worker identity, its held exclusive writer lock, the generation signature and a fresh committed checkpoint. It rejects any saved accounts, pending cohorts, decisions, events or cohort plans. It reads no market values and does not authorize or initiate a handover.

This remains an incomplete milestone. A successful empty-journal check does not establish warm-up readiness, publisher resolution, production authority, controller integration or operational acceptance. The production lease remains disabled.
