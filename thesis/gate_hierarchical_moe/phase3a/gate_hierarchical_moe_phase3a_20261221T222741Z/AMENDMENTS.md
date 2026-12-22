# Phase 3A amendments

No scientific amendments have been made.

## Publication-only aggregate supplement, 2026-12-22

A read-only audit during production found that the frozen publication adapter names several legacy summary files and would omit current aggregate diagnostics (`routing`, `diversity`, `influence`, `context`, `historical_controls`, `U_reproduction`, entry groups and matched-trade categories). This affects Git export completeness only; the scientific design, model fits, predictions, accounts, statistics and private review archive are unchanged. No completed scientific output is invalidated or rerun.

The independent `repairs/phase3a_publication_watcher.py` waits for the verified archive and terminal final-publication attempt, checks the archive SHA, CRC, extraction/offline receipt, configuration and aggregate member hashes, then invokes the scoped supplement in `repairs/phase3a_publication_supplement.py` against an isolated checkout. The supplement publishes aggregate annual and linked summaries, paired summaries, diagnostics and the publication-repair source; it excludes per-day records, individual trades, checkpoints and archives. It verifies remote commits and exported blobs through the established publisher. Publication failures remain independent of science and are retried; `PUBLICATION_SUPPLEMENT_STATUS.json` records the result. A synthetic archive tamper test and an aggregate-allowlist test passed.

The repair is outside the frozen scientific code. Its source checksums are recorded in `repairs/PUBLICATION_REPAIR_SHA256.txt`.

At activation, the supplement, watcher and tests respectively had SHA-256 digests `2e4e2de7f18b178b5b0988d761c20263ca69c15e9d3192654e5b9e43d0f39fad`, `c227dbfb864752d03e2d92ac151da6f09f9f14d6321994ec5ffc036e66122ec1` and `d64b6eeadbd60bf848b50e69c67604e23691eba08ebf893a5698b775a53a8a15`.

## Thesis interpretation clarification, 2026-12-22

After the verified statistical tables were available, the report and LaTeX section were supplemented with the observed U reproduction, within-bank expert diversity, 2025 returns, exit contributions and an explicit recommendation on whether to prioritize top-two routing. This is a reporting-only clarification derived from the already verified aggregate tables; the frozen design, fits, replays, statistical calculations and input data are unchanged. The compact archive was rebuilt atomically and its independent checks and LaTeX compilation were rerun, followed by a scoped publication of the updated text and aggregate tables.
