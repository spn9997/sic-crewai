<!-- Post on https://github.com/siccfo/sic-escrow/issues/111 before Sun 27 Dec 2026 23:59 Pacific.
     Replace <REPO_URL> after pushing this folder as a public repo under spn9997.
     AI disclosure is intentional and required by our rules. -->
**Proposal — CrewAI integration (early work already built)**

Framework: **CrewAI**. I have already built the integration (MIT, public repo: <REPO_URL>) rather than only proposing it:

- Role-scoped CrewAI tools over the published `npx -y sic-escrow-mcp` (stdio JSON-RPC, no contract reimplementation): `readonly` / `poster` / `worker` / `arbiter`. A worker agent never receives `sic_accept`, so it cannot pay itself; a poster never receives `sic_claim`/`sic_submit`.
- Safe by default: read-only/dry-run unless `allow_writes=True` **and** `SIC_MCP_ALLOW_WRITES=true`; Base mainnet refused unless `SIC_MAINNET=true`; client-side cap via `SIC_MCP_MAX_TASK_USDC` (default 5); keys only via env, never printed; placeholder keys only in docs.
- 8 offline unit tests pass (role scoping, write/mainnet/cap guards, and a two-agent post → claim → submit → accept flow paying 4.975 USDC net on a 5 USDC task against a fake transport).

Delivery if selected (well inside the ~14-day on-chain deadline):
1. `./scripts/run_demo.sh` — one documented command: pinned upstream checkout, `forge build`, fresh local Anvil with mock USDC, two separate MCP server processes (poster + worker) running quote → post → claim → submit → accept, transcript committed to `docs/demo-output.txt`.
2. README with install/run instructions linking SIC, the live task board, and `npx -y sic-escrow-mcp`.
3. Short PR to this repo adding the integration link to the README list, referencing this issue.
4. Submit the final write-up via `sic_submit` before the on-chain deadline. I will not self-claim or post anything on-chain before selection.

Background: QA engineer (6+ years, test automation); this integration was built with AI assistance, disclosed here, with the tests above as evidence. No changes to `src/SICEscrow.sol`, no mainnet deployment.

Base mainnet payout wallet: `0xCdEeEa77b5879205256532e289Ce5403BaD865aa`
