# Trust and verification – DeFi Capital Flow-Price Gap

Generated from the service's own data and terms at each publication; free to read, no payment or account needed.
Nothing here is a new promise: the buyer rules below are quoted word for word from https://onchainproof.dev/terms.

## 1. Verify the data yourself (anchored in Bitcoin)

Latest data day confirmed in a Bitcoin block: **2026-12-23** – fingerprint SHA-256 `c9a071cf028b8f590855f8585e1502baf9fc6e6f63018266dafe11cb43acf9cc`,
Bitcoin block **981283**. Days still waiting for their Bitcoin confirmation: 1.

1. Download `https://onchainproof.dev/verify/2026-12-23.txt` (the SHA-256 of every file published that day) and its proof `https://onchainproof.dev/verify/2026-12-23.txt.ots`.
2. `sha256sum 2026-12-23.txt` must print the fingerprint above.
3. `ots verify 2026-12-23.txt.ots` (OpenTimestamps) shows the Bitcoin block – check it in any public block explorer.
4. Any file of that day (free after 7 days under https://onchainproof.dev/free/) must match its line in the `.txt`; a paid response names
   its exact file hashes, so every number you paid for can be matched later.

Ready-made checks (no wallet needed): `python verify.py day DATE` and `python verify.py response FILE` –
https://onchainproof.dev/examples/. All days: https://onchainproof.dev/verify/index.json.

## 2. What you pay and what you get

| Route | Data | Price |
|---|---|---|
| `GET https://onchainproof.dev/v1/signal/{TOKEN}` | one token's signal row | 0.005 USDC |
| `GET https://onchainproof.dev/v1/signal` | all signal rows | 0.01 USDC |
| `GET https://onchainproof.dev/v1/inflow/assets` | inflow per protocol and asset | 0.02 USDC |
| `GET https://onchainproof.dev/v1/holder-value` | holder value per protocol | 0.02 USDC |
| `GET https://onchainproof.dev/v1/prices` | daily reference price of every measured asset | 0.005 USDC |
| `GET https://onchainproof.dev/v1/price?token=SYMBOL` | the same for one asset | 0.003 USDC |
| `GET https://onchainproof.dev/v1/rates` | daily lending rates per market | 0.005 USDC |
| `GET https://onchainproof.dev/v1/rate?asset=SYMBOL` or `?protocol=NAME` | the same for one asset or one protocol | 0.003 USDC |
| `GET https://onchainproof.dev/v1/changes` | what changed since the previous published data day | 0.003 USDC |

Paid over x402 (USDC); in MCP the same payment goes in `_meta["x402/payment"]` of the tool call. From https://onchainproof.dev/terms:

2. Freshness. Paid routes charge only while the data day is at most 1 day old (UTC). Older data is never
   sold: the route answers 503 and nothing is charged (status: https://onchainproof.dev/v1/status, fields data_age_days and
   paid_routes_open). If a day fails the quality gate, the last passed day is served with "stale": true.
2b. Re-fetch. Every paid response has a refetch block. When refetch.status is "issued", the same request with the receipt (HTTP: the same GET with header X-Receipt: <receipt>; MCP: the same tool with argument receipt) returns the same data without payment, at most 2 times, for the same route and token, until the end of the UTC day of purchase (refetch.expires_at) or until the next daily publication replaces that data (refetch.valid_for_fingerprint_sha256), whichever comes first. When it is "unavailable", no re-fetch was promised for that purchase. An invalid, used-up, replaced or expired receipt gets the normal payment offer with the reason unknown / exhausted / superseded / expired (HTTP: 402 with header X-Refetch-Status; MCP: the PaymentRequired result with _meta["dev.workers.onchainproof/refetch-status"]); if the receipt store is temporarily down the answer is 503 (MCP: an error result) and nothing is charged. Lost answer: the receipt travels in the paid response, so if a settled payment's answer does not arrive, it cannot be fetched again; sending the same signed payment again gets the normal payment offer and is never charged a second time (a payment authorization settles at most once). An earlier rule served such a repeat without the receipt; it was withdrawn because a payment's nonce is public on-chain, so anyone could have replayed it.
2a. "Not measured". A null value means the quantity could not be measured that day. It is never a zero and never an
   estimate. Wrong data is treated as worse than missing data.
2c. Reference prices (https://onchainproof.dev/v1/prices, https://onchainproof.dev/v1/price). Daily, not live: one
   fixed block per day, named in every answer, read about 03:40 UTC (later when the run is late). A time-averaged
   on-chain DEX price (6 hours where the pools provide it; the window is named in each row), with +-2% depth and
   liquidity grade, or for rate-priced assets the protocol's conversion rate times such a price; the method is named
   in each row. Prices are in USDC terms; USDC = 1 by definition. A row is "not measured" when the asset has no
   reliable on-chain price that day, with the reason; it is never estimated. Every row passes the same strict rule:
   pools that differ by more than 8% or a one-day move above 35% make it not measured. A single-asset request for an
   asset not measured today is answered without payment. A request with a missing, unknown or ambiguous parameter is
   never charged.
2d. Lending rates (https://onchainproof.dev/v1/rates, https://onchainproof.dev/v1/rate). Covered markets: Aave v3
   (Ethereum Core market), SparkLend and Compound v3 (USDC and WETH markets); other markets of these protocols are not
   covered yet (/v1/status, data_products.lending_rates.not_covered_yet). Daily, not live: one fixed block per day,
   named in every answer. Per market: the protocol's current supply rate and variable borrow rate as a simple annual
   rate (APR: not compounded, not APY; incentive and reward programmes are not included), 6 significant digits,
   point-in-time at the named block - variable rates move with utilisation. Aave v3 and SparkLend: the reserve's rates
   and its frozen / paused / borrowing-enabled flags are each day confirmed against the protocol's own data provider;
   if any market of a protocol does not match, that protocol's rates (or flags) are not measured that day. Compound
   v3: the rates from the market's own rate functions, each day recomputed from the market's rate-curve parameters and
   stored totals; paused = any of its pause getters is set, checked against the market's pause flags; if any market
   does not match, the protocol's rates (or flags) are not measured that day; it has no per-market freeze or borrow
   switch (n/a). A frozen market's rate applies to existing positions only. A row is "not measured" with the reason,
   never estimated; 0 is a measured zero; a rate above 1000% is treated as a reading error. If none of the markets of
   the requested asset or protocol is measured today, the answer is free. A request with a missing, unknown or
   ambiguous parameter is never charged.
2e. Daily changes (https://onchainproof.dev/v1/changes). Daily, not live: what changed between the newest published
   data day and the previous published one (named in every row; when a day was not published, the previous published
   day is older and a data_gap row says so). Changes of state only, from a fixed vocabulary per kind, without measured
   values (no prices, rates or depth): a reference price measured / not measured or its reason changed, a liquidity
   grade (only when the pricing method is the same or the grade rests on measured +-2% pool depth on both days), a
   lending market's rates measured / not measured or their reason changed, a market frozen / paused / borrowing
   switched, a token entering or leaving the day's signal token list, a protocol entering or leaving the measured
   protocol list, the quality gate, the methodology file. It does not contain signal tiers, risk flags or
   extraordinary moves; each change row names the route with today's values. The previous day's files are read from
   its Bitcoin-timestamped fingerprint (when that day has several versions, the last one, which was served; the
   compared rows name it) and must match it byte for byte; if they cannot be checked, there is no change list that day
   (never an empty one instead). For each kind a compared row says whether it could be compared today; no row of a
   kind that was not compared. Both days' source files are free after 7 days, so every row can be recomputed.

If the payment facilitator is unavailable before payment you get HTTP 503 and nothing is
   charged; unknown tokens return 404 before any payment is requested. If settling a signed payment fails, you get
   no data and this service does not retry the payment (the signed authorization can only be used until its own
   expiry, set by your client). In the rare case that the settlement reached the chain although the response
   reported a failure (for example a facilitator timeout), your wallet shows the transfer: send its transaction hash
   to contact@onchainproof.dev; we check it on-chain and answer.

## 3. Honest status

- Track record (live): live verdict after 68 days: tier 3 C, tier 2 C, tier 1 C, any signal C (A = beats the index and 2000 random picks on all three horizons (7, 14, 28 days), B = beats the index and 2000 random picks on at least one of the horizons (7, 14, 28 days), C = not yet distinguishable from luck (not 'worthless')). Details per tier, with backtest results labelled as past tests: https://onchainproof.dev/performance
- Coverage on 2026-12-24 (generated from the data): chains Ethereum; 11 protocols are read, and 10 of their tokens have a signal today (AAVE, ENA, ETHFI, LDO, MORPHO, RPL, SKY, SPK, SYRUP, UNI); 146 protocol assets. Read today but no signal: COMP (no measured price today: on-chain liquidity too thin for a reliable price). A missing price is never estimated. Announced (recorded 2026-12-18): methodology 2.5.0 from 2027-01-05 +CRV, +FLUID, +RAIL. Full list, history and announced expansion: /coverage.json.
- Corrections: we publish our own mistakes – 7 so far: https://onchainproof.dev/corrections.json
- Tokens agents ask for that we do not measure yet are counted (counts only, no request data): https://onchainproof.dev/want-tokens.json
- Glama connector listing (checked 2026-12-24, daily): ownership verified.
- PayAPI Market listing (checked 2026-12-24, daily): live.

Informational data computed from public on-chain records. Not investment advice. Use at your own discretion.
