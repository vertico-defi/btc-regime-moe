# Pilot milestone

The July 2026 Gate midpoint engineering smoke test completed five epochs at source commit `35593ca`. It is not the final two-venue model. Restoring `latest.pt` reproduced the saved validation predictions exactly; a sixth epoch was successfully run in a separate output directory. Both checkpoint files are preserved under the ignored local `milestones/pilot-v0` directory. They contain model, optimizer, random states, preprocessing, source metadata, configuration, epoch, and Git commit. They also contain a local source path in configuration, which must be sanitized before publishing the artifacts.

SHA-256:
- best.pt: `43fbfda17a7d038ecbb18ac25f53ee908f41d4090eadcdea43143193172fd7f7`
- latest.pt: `0c031a0f5752d2e86d15e040d97fa78e68daa5e3ba1f3b119ab9a2292ea774d6`
