#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 9>data/fingerprint.lock
flock -n 9 || exit 75
exec nice -n 19 ionice -c 3 python -u fingerprint_data.py >> logs/fingerprint.log 2>&1
