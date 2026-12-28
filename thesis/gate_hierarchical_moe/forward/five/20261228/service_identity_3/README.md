# Read-only service and writer-lock observation

The handover preflight now uses the same read-only observer tested against a
uniquely named transient systemd writer. The observer checks a stable service
identity, process birth, user, working directory and command, and verifies that
the corresponding process owns the expected existing advisory writer lock.
It rechecks service and process identity around the kernel lock observation.

The fixture exercises a real service and lock and rejects wrong commands,
unheld locks, changed service identity and a stopped service. The source-bound
synthetic lifecycle suite passed 51 tests. A separate local read-only preflight
confirmed the existing original paper writer and its lock; no service control
or lock acquisition was performed.

A separate post-stop observer checks the inactive unit, exclusive held lease,
and absence of matching Python writer processes. The production wrapper also
requires the original unit to be loaded and disabled. A temporary systemd unit
and a separate competing fixture process exercise these checks, including an
unexpected restart of the stopped unit. Process
arguments are inspected only for same-user Python candidates whose working
directory matches the writer. This observer is not yet a production lifecycle
provider and has not been run against a retired original service.

An observation is not retirement authority or a final checkpoint. The actual
handover controller, publisher dependency, production lifecycle attestation,
safe boundary and real rollback remain separately gated and incomplete.
