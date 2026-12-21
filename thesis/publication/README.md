# Scoped thesis publication

Use an isolated checkout of `https://github.com/vertico-defi/btc-regime-moe.git` at the current `main` commit. Prepare reviewed text exports there without changing frozen experiment files. Create a JSON array containing the exact checkout-relative paths approved for publication; do not include raw data, individual records, credentials, private paths, checkpoints or archives. Preserve the existing repository's ignore rules.

Run the following from the project directory, substituting the isolated checkout and reviewed allowlist paths:

```sh
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message 'Publish thesis research milestone'
```

The first command validates the destination, remote head, clean index, text paths and ignore rules without staging. The second stages only listed paths, makes a local commit, pushes a normal fast-forward update to `main`, reads the remote head back, fetches it and verifies staged file blobs. It requires working GitHub credentials. A failed push leaves a local commit; rerun the same command with the same allowlist to retry. An already published unchanged set is a no-op. No scientific runner is invoked. Keep a separate redacted publication receipt and investigate any mismatch or rejected push. Record excluded files and source/export hashes when preparing sanitised exports.

Run isolated tests with `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_publish` from this directory. The fixtures use temporary local repositories and do not contact GitHub or run an experiment.
