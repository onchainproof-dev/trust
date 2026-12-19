---
name: onchainproof
version: 1.0.11
description: First-hand on-chain DeFi data with Bitcoin-timestamped proofs - per-protocol TVL, price-neutral capital flows, holder value, lending rates, reference prices and a daily token signal. Free after 7 days; pay per call in USDC on Base via x402, over HTTP or MCP.
---

# onchainproof.dev - verifiable on-chain DeFi data

## When to use this skill
- You need DeFi numbers measured directly from the chain (not a DefiLlama wrapper), with the chain and block named in every answer.
- You need to check the data before you rely on it or pay for it.

Not for: live or intraday prices (the data is daily), trading advice, or chains and protocols outside the coverage list (https://onchainproof.dev/coverage.json).

## Quick start
1. Connect the MCP server: https://onchainproof.dev/mcp (Streamable HTTP, no sign-up). Or call the HTTP routes below directly.
2. Call `get_status` first, once per session: is today's data published, which paid tools are open, the next update.
3. Try a free day before paying (next section).

## Try it free first
- `list_free_days` - dates of the free days (older than 7 days, CC BY 4.0). HTTP: https://onchainproof.dev/free/index.json
- `get_free_signal(date)` - the full signal of one free day. HTTP: https://onchainproof.dev/free/{date}/signal.json
- `get_free_inflow_assets(date)` - the asset-level inflow table of one free day, the same table `get_inflow_assets` sells for today (columns as of that day). HTTP: https://onchainproof.dev/free/{date}/inflow_assets.json
- The raw files of a free day are byte-identical to the files fingerprinted on that day; the JSON answers above are built from them, and every row names its source file and row.

## Verify a day
1. `get_proof(date)` - the day's SHA-256 fingerprint and its Bitcoin timestamp proof. HTTP: https://onchainproof.dev/verify/index.json
2. Compute SHA-256 of each file of that day; it must match its line in the fingerprint file.
3. Check the OpenTimestamps proof against the Bitcoin block it names.
A ready script: examples/python/verify.py in github.com/onchainproof-dev/trust.

## Paid tools (today's data)
| MCP tool | HTTP route | Price (USDC) |
|---|---|---|
| get_token_signal | GET /v1/signal/{token} | 0.005 |
| get_signal | GET /v1/signal | 0.01 |
| get_inflow_assets | GET /v1/inflow/assets | 0.02 |
| get_holder_value | GET /v1/holder-value | 0.02 |
| get_prices | GET /v1/prices | 0.005 |
| get_price | GET /v1/price?token= | 0.003 |
| get_rates | GET /v1/rates | 0.005 |
| get_rate | GET /v1/rate?asset= or ?protocol= | 0.003 |
| get_changes | GET /v1/changes | 0.003 |

## How payment works
- An unpaid call returns the x402 offer (HTTP 402, or a PaymentRequired result in MCP). Nothing is charged.
- Pay on Base in USDC with any x402 client (for example @x402/fetch); in MCP, put the payment in `_meta["x402/payment"]`.
- One call, one listed price. Every paid response names its chain, block and the day's fingerprint.
- Re-fetch: a paid response may carry a receipt to get the same data again without paying; the exact rules are in https://onchainproof.dev/terms, 2b.
- Prices: an increase is announced 30 days ahead (https://onchainproof.dev/terms, 8).

## Budget controls
- Call `get_status` before paying: it lists which data products are available today. A product that is not available today answers HTTP 503 and nothing is charged.
- Use `get_changes` to see what changed since the previous day before buying a full table.
- Prefer the single-item tools (`get_token_signal`, `get_price`, `get_rate`) when you need one item.

## What this service does not give
- Not investment advice. The signal is a hypothesis tested in the open: https://onchainproof.dev/performance shows the live and backtest results, good or bad.
- If something could not be measured, the answer says "not measured" - never an estimate and never 0.

## More
- https://onchainproof.dev/docs - overview, FAQ, who runs it
- https://onchainproof.dev/llms.txt - short guide for language models
- https://onchainproof.dev/methodology.en - the rules, versioned and fingerprinted
- https://onchainproof.dev/terms - terms of use
