# Candidate handover journal

This incomplete implementation provides a locked, durable, hash-linked intent
journal for candidate handover decisions. Recovery checks the complete chain and
re-evaluates each decision against the candidate rules. Synthetic tests exercise
recovery and tampering. It performs no service control, account migration,
publisher changes or transactions, and it is not an operational handover.
Independent pilot acceptance and resolution of the publisher dependency remain
necessary before a production transition can be considered.
