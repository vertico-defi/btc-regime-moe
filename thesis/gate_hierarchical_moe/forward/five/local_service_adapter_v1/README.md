# Local user-service adapter and five-policy verification

The service adapter takes an explicit unit roster, expected unit identities and an action-authorization callback. It checks systemd user-unit configuration, records reversible startup settings, requests graceful stops and checks the resulting unit state. The caller supplies the authorized unit inventory and handles durable transition state.

The verification module opens read-only dashboard views, checks writer ownership and replays the enrollment decision and next-slot accounting from committed quotes. It uses the frozen feature clock, the five-policy inference modules and the independent arithmetic oracle from the forward research implementation.

This source export contains the reusable adapter and verifier. Host-bound service definitions, authorization state, journals, operational records and experiment results stay private.
