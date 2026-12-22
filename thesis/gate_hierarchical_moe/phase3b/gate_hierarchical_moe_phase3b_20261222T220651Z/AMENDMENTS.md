# Phase 3B amendments

No scientific design amendments have been made. The Phase 3A source files copied into `code/` are reference material unless explicitly imported by a Phase 3B component. They are not Phase 3B launchers.

## Pilot grid import repair

2026-12-22T22:48:04.647982+00:00 UTC: The first pilot stopped on a missing `os` import in the bounded grid reader. The import was corrected; the source guard now accepts only the documented hash-bound repair after the full source-bound test and integration receipts pass. The original design and six completed fitting checkpoints remain unchanged. No scientific design or selection rule changed. File hashes, validation receipts and the affected scope are recorded in `review/code_repair.json`.
