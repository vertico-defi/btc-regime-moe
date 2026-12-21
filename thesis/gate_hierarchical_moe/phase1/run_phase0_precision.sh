#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
flock -n data/phase0_precision.lock bash -c 'exec nice -n 19 ./phase0_exact_candidate ../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat data/phase0_precision.csv 0' >> logs/phase0_precision.log 2>&1
