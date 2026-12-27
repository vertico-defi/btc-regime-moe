# Candidate causal recovery

This incomplete implementation milestone reconstructs the rolling feature clock and restores the last committed regime-filter posterior from a locked journal. Synthetic in-memory tests compare the next feature row and filtered state against an uninterrupted clock. The code has no network or order interface and does not provide production supervision, deployment authorization or live recovery verification. Actual integration, interrupted-worker testing and full safety review remain mandatory.
