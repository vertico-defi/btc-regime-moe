# GitHub delivery for TradingUni

The user authorised pushing thesis work to their existing GitHub repository after the Phase 1F protocol was written. That instruction permits the scoped Git publication described here. The original freeze on earlier experiments, the evaluation holdout and other transmissions remains in effect.

## What the local launcher does

The launcher calls `github_sync.sync(work, stage)` at milestones. The helper uses the current TradingUni branch and its existing GitHub tracking branch. It verifies both remote URLs, checks the remote commit, fetches the upstream branch when necessary and issues a normal explicit push of the checked commit. It verifies the remote hash after pushing. A retry with unchanged inputs leaves history intact. An unrelated local commit, divergent branch, rejected push, missing repository or unavailable credentials produces a pending receipt. Research work proceeds independently.

The selected files include implementation code, protocol, tests, baseline arithmetic checks, the frozen experiment configuration, compact tables and thesis text. The helper honours ignore rules and checks for obvious credential patterns. It leaves out raw data, environment files, private run logs, account traces, compressed archives, model files and full trade ledgers. The complete compact review ZIP stays on the project machine. Only the text outputs on the allowlist are Git candidates. A clean, compatible root `AGENTS.md` receives a standing instruction for future thesis work. Existing Git instructions or uncommitted edits require local reconciliation.

## Check the receipt

In the timestamped experiment directory, inspect `github_status.json`. A successful receipt contains the exact branch and `verified_remote_commit`. Inspect the `ignored`, `excluded` and `policy` entries as well. If a Git operation failed, recover the configured upstream and reconcile any pending work. Retry after checking the relevant paths. This command only attempts publication of the implementation, configuration and final text outputs. It does not start or repeat a replay.

```bash
python3 -B code/github_sync.py results
```

## Instructions for local Codex

The user requests that completed work consistently be pushed to GitHub. Verify the actual project root, tracking branch, intended GitHub repository, branch policy and existing `AGENTS.md`. Make the standing instruction durable if the automated addition was blocked. Resolve prior missing pushes as part of this task. Review `git status --short --branch`, the diff and the unpublished commits against the fetched upstream. Inspect the existing convention for earlier Gate MoE phases. Include previous unsynced thesis source, protocols, tests, configuration and compact results in carefully scoped commits. Keep other projects, unrelated staged work, private notes, credentials, caches, virtual environments, raw market data, full ledgers, checkpoints and large archives out. Do not disturb ongoing MacroHFT work or read reserved data.

If the previously used thesis repository lives elsewhere, confirm its existing remote and established layout before copying authorised files there. Preserve earlier experiments unchanged. Respect protected branches, use the normal review branch or pull request workflow when needed, and avoid broad staging commands, force pushes, history rewrites, visibility changes or publishing unrelated commits. Report the exact GitHub URL and independently confirmed commit hash, or state the remaining blocker and local publication status. A passing test with disposable local repositories does not establish a GitHub transfer.
