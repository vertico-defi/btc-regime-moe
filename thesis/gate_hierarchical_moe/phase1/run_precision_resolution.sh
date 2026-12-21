#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
flock data/phase0_precision.lock bash -c 'python precision_audit.py && ../macrohft_benchmark/.venv311/bin/python resolve_precision.py' >> logs/precision_resolution.log 2>&1
