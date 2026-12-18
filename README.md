# We are building trust!

On-chain measured DeFi data for AI agents: per-protocol TVL of the measured assets and price-neutral capital inflows/outflows (today's price applied to both days, so price moves are not counted as flow), plus a daily DeFi token signal (flow vs. price gap, with a tier and a plain-language reason) – first-hand from the chain, not a DefiLlama wrapper. Also per-asset flows and holder value (revenue, burns, buybacks, payouts, dilution). Every answer names its chain and block; each day's files are SHA-256 fingerprinted and Bitcoin-timestamped, and data older than 7 days is free (CC BY 4.0), so you can check it before you buy. Pay per call in USDC on Base via x402, also inside MCP tool calls; unpaid calls return the offer and nothing is charged. Current coverage: https://onchainproof.dev/coverage.json. Not investment advice.

[![Independent verification](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml)

Every day a public workflow in this repository re-checks a Bitcoin-confirmed data day with the same open script anyone can run (`examples/python/verify.py`): every original file of the day, the daily SHA-256 fingerprint and its OpenTimestamps proof against a public block explorer, plus the live track record recomputed from those files. It also fails if the newest Bitcoin confirmation gets old. Its log is public; a red badge stays visible.

## Check it yourself

- [TRUST.md](TRUST.md) – the latest confirmed day, the verification steps, prices and buyer rules (as of data day 2026-12-17)
- [examples/](examples/) – verify and pay scripts (MIT)
- [methodology/](methodology/) – the rules, fixed in advance and Bitcoin-timestamped (English translation; the Hungarian file is the authoritative original)
- [records/](records/) – corrections, coverage changes, the live track record and every day's fingerprint
- [terms.md](terms.md), [privacy.md](privacy.md)

Live service: https://onchainproof.dev · MCP: https://onchainproof.dev/mcp (listed in the official MCP Registry, which names this repository) · This repository is synced daily from the public site only; the MCP server code and the data collection and evaluation code are not published here.

Code: MIT ([LICENSE](LICENSE)). Data: as in the terms ([DATA-LICENSE](DATA-LICENSE)). Not investment advice.
