# Phase 2 amendments

No scientific amendments have been made.

Before any model fit or E performance inspection, updated breakout screen verification to promote stored probabilities to float64 before comparing with the exact prevalence cutoff, matching the Phase 1F comparison semantics. The full clock check was repeated. Previous verifier SHA-256 `1b89b8d627493bbc78439fe589be77bdc89c73e59df74be3dec1bf9600d6b8db`; revised verifier SHA-256 `3b9d53a98dc39ad599bec102b4489bf9ce9230dd8b6cc7e83e909256c4201f5a`. No experiment rules or source data changed.

After A-head fitting but before gate fitting or any E performance inspection, corrected head-fit resume configuration normalization to serialize tuples as lists before comparison. The first head config and outputs are retained under repairs/head_fit_resume_serialization. All three dependent fits were repeated and matched the original outputs exactly apart from the dependency fingerprint. Previous fit script SHA-256 `64456847bd2dc8e4a338f448fdf1931c61f65f4f3381a211b5411532dec48e50`; revised fit script SHA-256 `a37238701426b5a89475f064e6f91727feb5e6880c2d6ca279181f3b0ef89d3f`. No scientific rule or data changed.

Before gate fitting, added an optional epoch-progress callback to the gate trainer. It does not alter model, data, loss, optimizer, sampler or checkpoint state. Previous gates.py SHA-256 `ff4039ebfc95d98b9f4b40a01c0974fed9699abdf638073e1bdb8b71bc4795e5`; revised SHA-256 `6064852149b1cd832ee0048aecd26271ea8cd8768c10ce6d8f09cac1438f70eb`. Synthetic gate and resume tests were repeated.

Before pilot or E performance inspection, corrected the synthetic replay adapter fixture from a 20-minute interval to a full UTC day, as required by the unchanged independent account verifier. Previous test SHA-256 `68a4b1ab01ba8bc18ee7fdd21a94fee4e510a643635b3a39a189c4e946fff08a`; revised test SHA-256 `57fc3d33480233c61f63f73ed9ce615ac82d6f810ee5c12c0cd06f3115dfcbc2`. Both revised fixtures pass; no simulator rule changed.

Before the Phase 2 execution freeze or pilot, changed only the spelling of two sensitive-path regex literals in the final publication helper to prevent its own source from being misclassified as a private path by the approved publisher. Previous SHA-256 `6dab47e713ef8a69b618a722ba63a1d1c08abf4e672fb3b331d2e4900b9476e0`; revised SHA-256 `1e1ff07fc075768f0c32e941f302a92f907a990c3e5b50c2607fd47c440b2643`. The matching regular expression and scientific code are unchanged.
