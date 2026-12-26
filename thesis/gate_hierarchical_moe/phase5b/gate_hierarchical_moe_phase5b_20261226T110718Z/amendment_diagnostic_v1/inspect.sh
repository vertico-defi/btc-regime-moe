#!/usr/bin/env bash
set -euo pipefail
umask 077
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
exec "$HOME/TradingUni/experiments/macrohft_benchmark/.venv311/bin/python" -I -B "$HERE/inspect_guarded.py" "$@"
