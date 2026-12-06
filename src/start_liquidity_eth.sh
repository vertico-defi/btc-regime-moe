#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/liquidity_eth
session() {
 local name="$1" command="$2"
 tmux has-session -t "$name" 2>/dev/null || tmux new-session -d -s "$name" "$command"
}
session liquidity-eth-dev 'cd /home/vertico/TradingUni/btc-regime-moe && bash src/run_liquidity_eth.sh >> runs/liquidity_eth/progress.log 2>&1'
session liquidity-eth-calibration 'cd /home/vertico/TradingUni/btc-regime-moe && bash src/run_liquidity_eth_calibration.sh >> runs/liquidity_eth/progress.log 2>&1'
session liquidity-eth-download 'cd /home/vertico/TradingUni/btc-regime-moe && bash src/run_liquidity_eth_download.sh >> runs/liquidity_eth/eth-download.log 2>&1'
printf '%s\n' 'Preparation and download sessions started or already running. ETH extraction and model training are not yet implemented.'
