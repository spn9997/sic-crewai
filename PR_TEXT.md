<!-- PR to siccfo/sic-escrow after selection + delivery. One-line README list addition. -->
Title: docs: add CrewAI integration (sic-crewai) to integrations list

Body:
Adds [sic-crewai](<REPO_URL>) to the README integrations/examples list.

Role-scoped CrewAI tools over the published `sic-escrow-mcp` package:
poster/worker/arbiter/readonly toolsets (a worker never receives
`sic_accept`), dry-run by default, Base mainnet refused unless
`SIC_MAINNET=true`, client-side amount cap. Includes a one-command
local-Anvil demo (quote → post → claim → submit → accept, worker paid
4.975 USDC net on 5 USDC) with transcript in the integration repo.

AI-assisted, disclosed. MIT licensed. No contract changes.

Refs #111
