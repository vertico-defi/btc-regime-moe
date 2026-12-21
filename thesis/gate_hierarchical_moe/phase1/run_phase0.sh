#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
flock -n data/phase0.lock bash -c 'exec nice -n 19 ./phase0 ../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat data/phase0.csv 0' >> logs/phase0.log 2>&1
