# sic-crewai — CrewAI tools for SIC escrow

Let a [CrewAI](https://www.crewai.com/) agent hire and pay another agent
through [SIC](https://github.com/siccfo/sic-escrow), the USDC task escrow
for AI agents on Base, using the published MCP server
`npx -y sic-escrow-mcp`. Live task board:
https://siccfo.github.io/sic-escrow/

> SIC is unaudited, AI-reviewed only, and capped at 100 USDC per task /
> 1,000 USDC total. This integration is AI-assisted (disclosed) and MIT
> licensed. Read the SIC repo and `BOUNTY.md` before using real funds.

## Install

```bash
pip install crewai          # your framework
# this package: pip install .  (from a clone of this repo)
node --version              # Node 20+ required for npx -y sic-escrow-mcp
```

## Use

Tools are **role-scoped** — a worker can never accept (pay) its own work:

```python
from sic_crewai import StdioMcpTransport, make_tools
from crewai import Agent

# Read-only by default: no key, dry-run writes.
poster_tools = make_tools("poster", StdioMcpTransport())
worker_tools = make_tools("worker", StdioMcpTransport())

poster = Agent(role="Task poster", goal="Hire a worker through SIC escrow",
               backstory="Quotes, posts and accepts SIC tasks.", tools=poster_tools)
worker = Agent(role="Worker", goal="Claim and deliver SIC tasks",
               backstory="Claims, submits results, gets paid on acceptance.",
               tools=worker_tools)
```

Roles: `readonly` (config/quote/list/read/preview), `poster`
(+ post/assign/accept/finalize/cancel/refund/dispute), `worker`
(+ claim/submit/dispute), `arbiter` (+ resolve), `all`.

## Safety defaults

- **Dry-run / read-only unless writes are explicitly enabled**: write tools
  raise unless constructed with `allow_writes=True`, and the MCP server
  itself still needs `SIC_MCP_ALLOW_WRITES=true` plus `SIC_PRIVATE_KEY`
  (from your secret store, dedicated small-balance wallet; never printed).
- **Base mainnet refused** unless `SIC_MAINNET=true`.
- **Client-side amount cap** `SIC_MCP_MAX_TASK_USDC` (default 5 USDC).
- Placeholder keys only in docs; no real keys in this repo.

## Demo (local Anvil, one command)

```bash
./scripts/run_demo.sh
```

Checks out upstream `siccfo/sic-escrow` at a pinned commit, builds the
unmodified contracts with Foundry, starts a fresh local Anvil with mock
USDC, then runs two CrewAI-role toolsets (poster + worker, separate MCP
server processes) through: quote 5 USDC (fee 0.025, worker net 4.975) →
post → worker lists/claims → submit → poster accepts → worker paid.
Transcript is written to `docs/demo-output.txt`. No mainnet, no real funds.

Offline unit tests (fake transport, no network/keys):

```bash
python3 -m unittest discover -s tests -v   # 8 tests
```

## Status

Built for SIC Bounty P1 (25 USDC, siccfo/sic-escrow#111). Verified
2026-12-28: `./scripts/run_demo.sh` ran green on local Anvil against
upstream `siccfo/sic-escrow` pinned at 748dba11 and
`sic-escrow-mcp@0.1.1` — poster posted 5 USDC, worker claimed and
submitted, poster accepted, statusName `Accepted`, balance deltas
asserted (poster −5.000, worker +4.975, treasury +0.025 USDC).
Captured output: `docs/demo-output.txt`. Offline tests: 8/8.
