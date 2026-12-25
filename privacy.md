# Privacy – DeFi Capital Flow-Price Gap

(Point 10 of https://onchainproof.dev/terms.)

   No accounts, no API keys, no cookies and no tracking scripts. Request logging of the service (Cloudflare Workers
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
