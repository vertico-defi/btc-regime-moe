# Phase 3A status

Phase 3A is complete. The original design freeze, the source-bound synthetic integration fixture, 71 integration tests and the seven-day real-data pilot passed. The pilot covered all ten arms, matched U to the saved Phase 2 prefix, and verified expert and neural-gate fit recovery and interrupted-account recovery.

The completed production matrix contains nine banks, 63 selected Adam fits, nine constant-gate solutions, 90 scoring calibrations and 90 independently verified annual accounts. Evaluation produced 30 linked paths, 32,880 daily rows and 33 paired intervals; U matched Phase 2 for all nine fold/seed keys. Consult `review/EVALUATION_COMMIT.json` and `review/REPORT.md` for the verified results and their limitations.

The private `phase3a_four_expert_review_small.zip` passed CRC, clean extraction, offline recomputation and LaTeX checks. Its authoritative path, byte size and SHA-256 are in `ARCHIVE_VERIFIED.json`. The archive contains a labelled pre-packaging status snapshot; this file is the subsequent completion update.

The scoped final results and aggregate supplement were published and their remote commits and exported blobs verified. Publication receipts are recorded in `github_final_results_status.json` and `PUBLICATION_SUPPLEMENT_STATUS.json`. The authoritative live status is in `status.json`.
