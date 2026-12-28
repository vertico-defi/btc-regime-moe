# Offline publisher commit observation

The candidate client now distinguishes an observed committed snapshot from a
pending stage, a rejected stage and an unchanged account. A transaction response
alone is never treated as proof of commitment. Rejected-stage recovery requires
an explicitly authorized, matching synthetic archive; the observer then checks
that the prior committed snapshot remains unchanged before recognizing a later
commit. State observations do not establish transaction attribution or finality.

Ten Python fixture tests cover digest, invalid-payload and timestamp rejections,
restart, archived recovery and a subsequent observed commit. A guarded offline
Rust fixture produced synthetic account states from the candidate program, and
the Python observer independently classified its rejection, abort and later
commit. The source-bound lifecycle suite passed 82 synthetic tests.

No chain, wallet, RPC, transaction, live publisher or real account was accessed.
This remains an undeployed candidate and does not resolve the publisher
dependency or authorize a live migration.
