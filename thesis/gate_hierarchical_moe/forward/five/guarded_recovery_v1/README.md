# Recovery after a clean guard drain

The recovery timer inspects the enabled paper service every five minutes. A healthy service, a deliberate stop and an unexplained failure require no action from the timer. An automatic attempt requires a clean worker checkpoint, an eligible resource or heartbeat drain, and a user-manager start-limit denial for the same invocation in the current boot.

After a full hour since the denial, the helper checks the sealed recovery grant, the inactive original services, the local final evidence, frozen parameters, the existing generation, capacity, writer locks, enrollment decision and journal integrity. It requires two minutes of quiet resource observations, repeats the identity checks and requests one normal start. It reserves a private receipt per failed invocation to prevent duplicate dispatch. The existing supervisor authenticates the worker and opens the enrolled journal. A refused start or an unsupported failure remains available for operator investigation.

The timer installation changes the systemd user unit directory. On installation, reconcile the manager's loaded definitions and confirm that the bound units report `NeedDaemonReload=no` before operating the supervisor. The source depends on the local host controller and its pinned interpreter. The host-specific unit definitions stay with the integration workspace.

A failed invocation now emits its recovery decision in the recovery service journal. The message carries the failed invocation ID. It distinguishes an active cooldown with remaining time, unmatched incident evidence, an existing reservation, resource deferral, and a requested start. Healthy timer polls are silent. Use `journalctl --user -b -u gate-five-recovery.service --no-pager` for the decision history.

## Offline resource-guard proposal

The worker already closes new entry admission on the first resource alert and requires three healthy samples to reopen it. Its sustained-alert drain interval is ten seconds. The parent supervisor can terminate the session on the first alert, before this worker behavior can take effect. An interrupted quote sequence also restarts the continuous feature warm-up.

The independent `shadow_swap.py` classifier and its synthetic tests explore one limited parent-guard amendment. A single observed swap-in of up to 32 KiB would keep data collection running with new entries blocked only when at least 4 GiB is available, both pressure readings remain below their existing limits, ownership and live feed are verified, and the same worker has acknowledged the veto for that particular event. At least three clean observations spanning six seconds are required before returning to the existing admission checks. A second event within ten seconds, any swap-out, an over-budget event, lost acknowledgement, stale telemetry or another guard alert triggers a drain. All existing model, storage, inference-deadline, lifecycle and recovery limits continue to apply. Run `python3 -I -B test_shadow_swap.py` for the synthetic boundary cases.

This classifier is a research fixture with no production imports or dispatch path. A deployment would require a separately checked parent/child acknowledgement protocol, disposable failure and recovery rehearsals, an approved policy amendment, and a new authenticated source binding. The production grant binds the current supervisor. Historical samples end at a drain, so replay can identify candidate events but cannot establish how the worker would have performed after them.

The bounded parent and worker have subsequently passed a disposable enrolled-journal rehearsal. The candidate measures the quiet span from the first healthy sample. The live guard still requires separate deployment approval.
