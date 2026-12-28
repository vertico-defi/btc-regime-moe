# Read-only data-only standby dashboard

This terminal view is explicitly limited to the data-only standby. It checks
the worker's PID and birth identity and requires a fresh, matching panel with
zero enrolled accounts. Its separate audit opens, closes and reopens the actual
view while checking that the worker and feed continue. Tests reject stale
panels, wrong worker identities and any claim of enrolled accounts.

The view does not control a worker and is not the final five-account production
dashboard. No live observations or private operational receipts are exported.
