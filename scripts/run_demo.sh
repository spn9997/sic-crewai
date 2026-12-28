#!/usr/bin/env bash
# One-command local-Anvil demo for sic-crewai (SIC Bounty P1).
# Fetches upstream siccfo/sic-escrow at a pinned commit, builds the
# unmodified contracts, deploys MockUSDC + SICEscrow via upstream
# script/DeployLocal.s.sol, then runs demo_two_agents.py (poster + worker
# CrewAI-role toolsets, separate sic-escrow-mcp@0.1.1 processes):
# quote -> post -> claim -> submit -> accept -> worker paid 4.975 USDC.
# Local Anvil only, public test keys, no mainnet, no real funds.
# Requires: git, node 20+, python3, Foundry (anvil/forge/cast).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PIN="${SIC_PIN:-748dba11}"
WORK="${SIC_DEMO_WORK:-/tmp/sic-crewai-demo}"
PORT="${SIC_DEMO_PORT:-18545}"
RPC="http://127.0.0.1:${PORT}"
export PATH="${HOME}/.foundry/bin:${PATH}"
for cmd in git node npx python3 forge anvil cast; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "Missing $cmd" >&2; exit 1; }
done
mkdir -p "$WORK" "$ROOT/docs"
if [ ! -d "$WORK/sic-escrow/.git" ]; then
  git clone https://github.com/siccfo/sic-escrow.git "$WORK/sic-escrow"
fi
cd "$WORK/sic-escrow"
git fetch --quiet origin
git checkout --quiet "$PIN"
echo "upstream sic-escrow pinned at $(git rev-parse --short HEAD)"
if [ ! -d lib/forge-std ] || [ ! -d lib/openzeppelin-contracts ]; then
  forge install foundry-rs/forge-std@v1.11.0 OpenZeppelin/openzeppelin-contracts@v5.3.0
fi
forge build --quiet
if timeout 1 bash -c "echo >/dev/tcp/127.0.0.1/${PORT}" 2>/dev/null; then
  echo "Port ${PORT} already in use" >&2; exit 1
fi
anvil --host 127.0.0.1 --port "$PORT" --chain-id 31337 --silent >"$WORK/anvil.log" 2>&1 &
ANVIL_PID=$!
trap 'kill $ANVIL_PID 2>/dev/null || true' EXIT
for _ in $(seq 1 50); do
  cast chain-id --rpc-url "$RPC" >/dev/null 2>&1 && break
  sleep 0.2
done
# Anvil account #0: public Foundry-book key, local only, no value.
export PRIVATE_KEY="0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
DEPLOY_OUT="$(forge script script/DeployLocal.s.sol:DeployLocal --rpc-url "$RPC" --broadcast --non-interactive 2>&1)"
echo "$DEPLOY_OUT" | grep -E "USDC|ESCROW|POSTER" || true
export SIC_USDC_ADDRESS="$(echo "$DEPLOY_OUT" | awk '$1=="USDC"{print $2}' | tail -1)"
export SIC_ESCROW_ADDRESS="$(echo "$DEPLOY_OUT" | awk '$1=="ESCROW"{print $2}' | tail -1)"
[ -n "$SIC_USDC_ADDRESS" ] && [ -n "$SIC_ESCROW_ADDRESS" ] || { echo "Could not parse deploy addresses" >&2; echo "$DEPLOY_OUT" >&2; exit 1; }
export SIC_RPC_URL="$RPC"
cd "$ROOT"
python3 demo_two_agents.py 2>&1 | tee docs/demo-output.txt
