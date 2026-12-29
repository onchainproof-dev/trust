# Terms – DeFi Capital Flow-Price Gap (on-chain data)

Provider contact: contact@onchainproof.dev

1. What this is. Informational data computed from public on-chain records (Ethereum), by fixed, published rules
   (https://onchainproof.dev/methodology).
   Coverage on 2026-12-29 (generated from the data): chains Ethereum; 11 protocols are read, and 10 of their tokens have a signal today (AAVE, ENA, ETHFI, LDO, MORPHO, RPL, SKY, SPK, SYRUP, UNI); 146 protocol assets. Read today but no signal: COMP (price measured today, but not on 2026-12-22, so no 7-day comparison). A missing price is never estimated. Announced (recorded 2026-12-18): methodology 2.5.0 from 2027-01-05 +CRV, +FLUID, +RAIL. Full list, history and announced expansion: /coverage.json.
   Not investment advice. No buy, sell or price-target statements are made. Use at your own
   discretion; no warranty of fitness, completeness or availability.
   What you pay for: measured on-chain data (capital inflow, holder value, prices). The data is verifiable today: every published day is SHA-256 fingerprinted and Bitcoin-timestamped, and anyone can re-check it (https://onchainproof.dev/verify/index.json).
   Its value does not depend on whether the signal predicts prices. The signal's predictive power is a separate claim,
   scored openly by rules fixed in advance (point 4): the backtest verdict per tier, and the live verdict once at
   least 60 live days exist; today's state: https://onchainproof.dev/performance. No return is promised.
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
3. Signal tiers are descriptive states (3 strong, 2 candidate, 1 watch) with a numeric reason (tier_reason). A tier
   name describes the measured on-chain state; it does NOT say how well that tier is proven. Every signal response
   carries a track_record block with each tier's current verdict and observation counts; details at https://onchainproof.dev/performance.
   Risk flag (r1, from methodology 2.2.0): a separate, descriptive output for capital LEAVING a protocol while its token
   price holds up (outflow-price gap; 2 aggravated, 1 basic, 0 none; reason in risk_reason). It is NOT a sell signal and
   carries no performance claim until it has its own live record.
4. Track-record verdicts, per tier, on 7, 14 (main) and 28-day horizons. An observation = one flagged token on one day
   (consecutive days overlap). The last 4 calendar months of the data are the test segment (in effect about 3: the newest
   month holds few matured observations); each horizon needs at least 20 test observations. Placebo: 2000 random selections.
   A = works: every horizon passes (mean relative return > 0 and > random, better in more than half of the months),
       beats at least 1976 / 2000 random selections on the 14-day horizon and at least 1901 / 2000 on the 7 and 28-day
       horizons, and the relative return is >= 0 in both rising and falling markets.
   B = partial: at least one horizon passes and beats at least 1976 / 2000 there.
   C = cannot be distinguished from luck with the data so far (NOT "worthless").
   Backtest results are labelled "past test" and are shown per methodology version, never added together. The live
   verdict (from methodology 2.3.1) uses the same tests on the whole live period of the current major version, only
   after at least 60 live days. Every matured live observation whose files are all free (its horizon
   end is at least 7 days old) is listed with its numbers in
   https://onchainproof.dev/performance-outcomes.csv and can be recomputed from the free, fingerprinted daily files; the exact
   computation is described in https://onchainproof.dev/performance (verdict_rules.computation). The verdict tests and thresholds have
   been in a Bitcoin block since 2026-10-20, before the first backtest (2026-11-02), and have not changed since;
   other rules changed only through dated methodology versions, and each backtest is shown under its own version
   (https://onchainproof.dev/methodology; English translation: https://onchainproof.dev/methodology.en – the Hungarian text is authoritative).
5. Licence. Fresh (paid) data: for your own use. You may pass a fresh answer on to someone else only if you bought it from
   us for that delivery: one purchase = one delivery to one recipient. Every further delivery, to the same or another
   recipient, needs a new purchase from us, and you must name onchainproof.dev as the source. Storing fresh answers to
   serve them again, or selling copies of them, is not allowed. This rule ends when the data day becomes CC BY 4.0: every
   data day becomes CC BY 4.0 7 days after its date (field license.cc_by_from); then anyone may use it for any
   purpose with attribution (field attribution).
6. Verification. Every data day is fingerprinted (SHA-256) and timestamped on Bitcoin (OpenTimestamps). Files older
   than 7 days are free, byte-identical to the fingerprinted ones (https://onchainproof.dev/free/index.json, https://onchainproof.dev/verify/); they are
   published with that day's daily publication (not at 00:00 UTC; if that publication is late or does not pass the quality gate, with the next one). Every
   row of a paid response names its original file and row (source_file, source_row). Example code that checks all of
   this: https://onchainproof.dev/examples/.
7. Corrections are never silent. Rule changes are versioned in advance and listed in the change log of
   https://onchainproof.dev/methodology.en. Any published value later found wrong, or confirmed after doubt, is listed with the published
   and the correct value, the reason and a reference in https://onchainproof.dev/corrections.json (also .csv). Published, fingerprinted
   files are never rewritten.
8. Prices. Prices rise only if BOTH measurable demand (at least 100 returning paying addresses: paid on at least 2
   different UTC days within 30 days; own and test addresses excluded) AND evidence (a B or A
   verdict on the live track record, or materially wider coverage) exist; an increase is announced 30 days ahead with
   its reason (field price_change_notice); decreases can take effect at any time. The current state of both conditions is public: https://onchainproof.dev/performance
   (price_policy). If the payment facilitator is unavailable before payment you get HTTP 503 and nothing is
   charged; unknown tokens return 404 before any payment is requested. If settling a signed payment fails, you get
   no data and this service does not retry the payment (the signed authorization can only be used until its own
   expiry, set by your client). In the rare case that the settlement reached the chain although the response
   reported a failure (for example a facilitator timeout), your wallet shows the transfer: send its transaction hash
   to contact@onchainproof.dev; we check it on-chain and answer.
9. MCP access. The same data, prices, rules and proofs are available as tools at https://onchainproof.dev/mcp (Model Context
   Protocol; x402 payment inside the tool call). Every MCP answer is the same JSON as the corresponding HTTP route, and
   these terms apply to it in full.
10. Privacy. No accounts, no API keys, no cookies and no tracking scripts. Request logging of the service (Cloudflare Workers
   observability) is switched off: we do not store IP addresses, user agents or request contents. Re-fetch receipts
   (2b): we store only the SHA-256 of the random receipt, the route and the data version, and delete them at the
   end of the UTC day; the payer address is not stored. (The withdrawn lost-answer rule also stored the SHA-256 of a
   settled payment's one-time nonce; no new one is stored, and any leftover is deleted at the end of its UTC day.)
   Besides that we keep only daily counters, per UTC day:
   - For every request we record the route group and the response status, as a count (for example "free signal day,
     200: 41").
   - For MCP requests we also record, from fixed lists: the protocol revision the client named; which request-format
     fix we applied, if any; for a rejected request (status 400), the error class (for example "invalid JSON"); the
     rough type of the Accept header (JSON, event stream, both, any, none); and whether a session-id header was
     present – never its value.
   - For paid routes we also record the HTTP method and whether a payment header was present (x402 v1 or v2) – never
     its content.
   - For payments we count payments, re-fetches and rejections.
   - For requests we could not serve, we also record, from fixed lists: the token ticker asked for, only if it is on our
     published list of tracked tokens (https://onchainproof.dev/want-tokens.json; anything else is counted as "other"); and the rough kind
     of data a not-found path or tool name asked for (for example "price", "tvl", "yield") – never the path or name itself.
   - We record a rough client type (for example "python-aiohttp", "node", "browser", "monitor", "other"), derived from
     the user agent during the request and then discarded – never the user agent itself. Clients that name themselves
     as a monitor, probe, directory or research tool are counted as "monitor", so that their checks are not mistaken
     for demand. For paid routes we also count, per rough client type, the response status and whether a payment
     header was present. We also count which of our two web addresses a request was sent to and
     whether it came over plain http. Requests that name themselves as one of our own tools and monitors (the
     published verify example, deploy checks, the listing keep-alive) are also counted separately by rough kind of
     route, so that our own checks are not mistaken for demand.
   In the service itself we never record IP addresses, user agents, header values, request bodies, query strings,
   exact paths, payer addresses or the time of day. Separately, from the public Base blockchain we keep a private
   ledger of the payments that reached our receiving address: date and time, amount, paying address and transaction
   hash, sometimes with a short note on that address's other publicly visible on-chain activity. We use it to count
   revenue and to see whether a buyer returns; we do not publish it and do not combine it with request data. We also
   read from Cloudflare's analytics request counts and the security events of our zone (which rule acted, rough
   client type, kind of path) and store only counts.
   Third parties, under their own policies: Cloudflare (hosting) processes connection data such as IP addresses; the
   x402 payment (payer address, amount, signature) is processed by the Coinbase CDP facilitator and settles on the
   public Base blockchain, where anyone can see it; the Coinbase x402 Bazaar publicly shows call and payer counts per
   route. E-mails to contact@onchainproof.dev are forwarded by Cloudflare Email Routing to the operator's mailbox and kept there only
   to answer them; they are not shared; to have yours deleted,
   write to the same address. This text is generated from the service's code and configuration and the build stops if
   a statement here stops being true (https://onchainproof.dev/privacy).
