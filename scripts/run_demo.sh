#!/usr/bin/env bash
# Local-Anvil demo for sic-crewai (SIC Bounty P1 acceptance demo).
# Requires: git, node 20+, Foundry (anvil/forge) on PATH. No mainnet, no real funds.
# NOTE: written against the upstream mock-USDC deploy flow described in
# siccfo/sic-escrow (examples/agent-demo); pin + env names are re-verified
# against the checked-out revision before the delivery transcript is recorded.
set -euo pipefail
PIN="${SIC_PIN:-main}"
WORK="${SIC_DEMO_WORK:-/tmp/sic-crewai-demo}"
mkdir -p "$WORK" docs
if [ ! -d "$WORK/sic-escrow" ]; then
  git clone https://github.com/siccfo/sic-escrow.git "$WORK/sic-escrow"
fi
cd "$WORK/sic-escrow" && git checkout "$PIN" && forge build
anvil --port 8545 >"$WORK/anvil.log" 2>&1 &
ANVIL_PID=$!
trap 'kill $ANVIL_PID 2>/dev/null || true' EXIT
sleep 2
# Deploy mock USDC + SICEscrow to local Anvil via upstream script/flow,
# export SIC_RPC_URL=http://127.0.0.1:8545 SIC_ESCROW_ADDRESS=... SIC_USDC_ADDRESS=...
# (addresses parsed from the deploy output), SIC_MCP_ALLOW_WRITES=true,
# poster/worker keys = Anvil's well-known local test keys (never real funds).
echo "TODO at delivery: run upstream deploy, then: python3 demo_two_agents.py | tee docs/demo-output.txt"
echo "Expected transcript: quote 5 USDC -> post task -> claim -> submit -> accept -> worker net 4.975 USDC"
