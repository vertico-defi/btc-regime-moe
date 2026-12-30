# Reproducing the eligibility comparison

[Engineering report](REPORT.md) · [Frozen dependencies](DEPENDENCIES.md) · [Aggregate measurements](results.json) · [Source identities](source_manifest.json)

The replay requires Python 3.11, the existing approved CPU numerical environment, the frozen experiment source layout and its local authenticated model artifacts. It loads the scoring adapters only. No historical market array, label file or forecast stream is required. The source manifest lists code digests, including historical builders inspected as source only. Individual forecasts, model files, journal contents, private receipts and snapshot digests stay local.

## Snapshot and score

Prefer the already verified **closed snapshot** and its local SHA-256 receipt. Use isolated Python with bytecode writes disabled, one numerical thread and low CPU/I/O priority. In the following commands, PYTHON is the approved interpreter, EXPERIMENTS is the local experiments directory and AUDIT is this diagnostic directory. FOCUS_START_MS and FOCUS_END_MS delimit the desired inclusive interval within enrollment.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 ionice -c 3 "$PYTHON" -I -B "$AUDIT/compare.py" \
  "$SNAPSHOT" "$SNAPSHOT_SHA256" "$EXPERIMENTS" "$FOCUS_START_MS" "$FOCUS_END_MS"
nice -n 19 ionice -c 3 "$PYTHON" -I -B "$AUDIT/recorder_experiment.py" "$EXPERIMENTS"
nice -n 19 ionice -c 3 "$PYTHON" -I -B "$AUDIT/test_dependencies.py"
```

For this report the focus range was 1798644471300 through 1798646571000 ms, the previously observed post-rollback window. The full range is determined by the recorded enrollment and snapshot checkpoint. The report retains the original cutoff even as production continues.

If a fresh operationally approved snapshot is needed, the capture command takes the production generation directory, a **new** file in a private directory outside production and the current required free bytes including all operating allowances. Verify current resources first. It uses SQLite online backup through a query-only read connection, checks capacity plus two source file sizes, uses a short pinned read transaction with a progress timeout, and verifies the copy offline. It leaves unsuccessful destinations for inspection. Use the resulting closed file in mode 0400. Never point the immutable reader at a live database or copy an active main file by itself.

```sh
nice -n 19 ionice -c 3 "$PYTHON" -I -B "$AUDIT/capture.py" \
  "$GENERATION_DIR" "$NEW_PRIVATE_SNAPSHOT" "$REQUIRED_FREE_BYTES"
```

The replay asserts equality to the production strict minute set and all stored numeric forecast records. B rebuilds full rows from contiguous exact endpoints. C scores the four price-only policies from price inputs and advances a separate filter when price emissions exist. REG output requires the two full books. It also checks the effect of fencing endpoint windows at writer-session changes. The analysis never calls an account step, generates orders or awards historical fills. Alternate availability is structural. Entry deadlines and operational gates cannot be inferred for extra minutes.

## Timing controls

The virtual FIFO experiment generates each synthetic book with its exchange and arrival timestamps in the producer before enqueuing it. It compares a coupled latest-wake sampler, two bounded capacities, a producer stall and an explicit feed invalidation. It emits aggregate counts and exact common-origin comparisons. Buffer sizes are sensitivity settings, not proposed production limits. The five regression tests cover missing L1 sizes, old unused sizes, endpoint omission, writer boundaries, causal timestamp checks, queue overflow and late feature delivery.

The separate wall-clock test used the previously published timing harness with the actual public-book parser. It runs locally on synthetic input, with a second process and a 32-slot queue. Its command is `"$PYTHON" -I -B "$TIMING_REHEARSAL" "$EXPERIMENTS/gate_moe_forward_expanded/src"`. Wall-clock outcomes can vary with scheduling. [Paced harness](https://github.com/vertico-defi/btc-regime-moe/blob/7e2b62c7db0aadf80b0a6e8e8c23a5dbadc375f5/thesis/gate_hierarchical_moe/forward/five/bounded_swap_rehearsal_v1/timing_rehearsal.py)
