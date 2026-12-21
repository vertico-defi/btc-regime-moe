#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
flock -n data/phase0.lock bash -c 'exec nice -n 19 python -u resume_phase0.py' >> logs/phase0.log 2>&1
