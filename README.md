# We are building trust!

On-chain measured DeFi data for AI agents: per-protocol TVL of the measured assets and price-neutral capital inflows/outflows (today's price applied to both days, so price moves are not counted as flow), plus a daily DeFi token signal (flow vs. price gap, with a tier and a plain-language reason) – first-hand from the chain, not a DefiLlama wrapper. Also per-asset flows and holder value (revenue, burns, buybacks, payouts, dilution). Every data answer names its chain and block; each day's files are SHA-256 fingerprinted and Bitcoin-timestamped. You pay for the latest data day; days older than 7 days are free (CC BY 4.0), so you can check past days before you buy. Pay per call in USDC on Base via x402, also inside MCP tool calls; unpaid calls return the offer and nothing is charged. Current coverage: https://onchainproof.dev/coverage.json. Not investment advice.

[![Independent verification](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml) [![Settlement-verified on PayAPI Market](https://payapi.market/badge/defi-capital-flow-price-gap.svg)](https://payapi.market/api/defi-capital-flow-price-gap)

Every day a public workflow in this repository re-checks a Bitcoin-confirmed data day with the same open script anyone can run (`examples/python/verify.py`): every original file of the day, the daily SHA-256 fingerprint and its OpenTimestamps proof against a public block explorer, plus the live track record recomputed from those files. It also fails if the newest Bitcoin confirmation gets old. Its log is public; a red badge stays visible.

## Check it yourself

- [TRUST.md](TRUST.md) – the latest confirmed day, the verification steps, prices and buyer rules (as of data day 2026-12-30)
- [SKILL.md](SKILL.md) – how an agent uses the service step by step (Agent Skill format)
- [examples/](examples/) – verify and pay scripts (MIT)
- [methodology/](methodology/) – the rules, versioned and Bitcoin-timestamped (English translation; the Hungarian file is the authoritative original)
- [records/](records/) – corrections, coverage changes, the live track record and every day's fingerprint
- [terms.md](terms.md), [privacy.md](privacy.md)
- [mcp/](mcp/) – a thin stdio bridge to the live MCP server (MIT, no dependencies)

## Use it from an MCP client

Remote MCP server (streamable HTTP): `https://onchainproof.dev/mcp` – no account, no API key.

Claude Code:

```
claude mcp add --transport http onchainproof https://onchainproof.dev/mcp
```

Clients with an `mcpServers` JSON config (the exact field names differ by client):

```json
{ "mcpServers": { "onchainproof": { "url": "https://onchainproof.dev/mcp" } } }
```

| Tool | What it returns | Price (USDC) |
|---|---|---|
| `get_status` | today's data day, data age, quality gate, whether paid tools are open, Bitcoin proof status, token list, track-record verdicts | free |
| `get_track_record` | backtest verdicts A/B/C per methodology version, observation counts, thresholds, live record, price policy | free |
| `get_coverage` | chains, protocols, tokens and data sets covered today | free |
| `list_free_days` | every data day older than 7 days: date, signal link, fingerprint, Bitcoin status | free |
| `get_free_signal` | the full daily signal of a day older than 7 days (CC BY 4.0) | free |
| `get_free_inflow_assets` | asset-level inflow/outflow per protocol of a day older than 7 days (CC BY 4.0) | free |
| `get_proof` | the SHA-256 fingerprint and OpenTimestamps Bitcoin proof of a data day | free |
| `get_token_signal` | one token today: tier + reason, protocol inflow, relative strength | 0.005 |
| `get_signal` | all tokens today: tiers + reasons, protocol inflow vs price gap | 0.01 |
| `get_inflow_assets` | asset-level inflow/outflow breakdown per protocol | 0.02 |
| `get_holder_value` | revenue, burn, buyback, payouts, dilution and net holder value per protocol | 0.02 |
| `get_prices` | daily on-chain reference price, depth and liquidity grade of every measured asset (not a live quote) | 0.005 |
| `get_price` | one asset's daily on-chain reference price, depth and liquidity grade (not a live quote) | 0.003 |
| `get_rates` | daily on-chain supply and borrow APR per lending market, with frozen / paused / borrowing state (not a live quote) | 0.005 |
| `get_rate` | one asset's or one protocol's daily on-chain lending rates (not a live quote) | 0.003 |
| `get_changes` | what changed since the previous published data day: state changes from a fixed vocabulary, without measured values | 0.003 |

Paid tools first answer with an x402 payment offer; nothing is charged until a signed payment is sent. This list is generated from the site's server card (/.well-known/mcp.json) at every sync.

Live service: https://onchainproof.dev · MCP: https://onchainproof.dev/mcp (listed in the official MCP Registry, which names this repository) · This repository is synced daily from the public site, plus the bridge in mcp/; the code of the server itself and the data collection and evaluation code are not published here.

Code: MIT ([LICENSE](LICENSE)). Data: as in the terms ([DATA-LICENSE](DATA-LICENSE)). Not investment advice.
