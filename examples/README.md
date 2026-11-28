# Examples – call, pay, verify (DeFi Capital Flow-Price Gap)

Working code for an agent or a developer. Nothing here requires trusting us: every check uses free public files and a
public Bitcoin block explorer.

| File | What it does |
|---|---|
| `python/verify.py day DATE` | the daily fingerprint (SHA-256) + every original file of the day + the Bitcoin block (OpenTimestamps) |
| `python/verify.py response FILE` | a paid response you saved: fingerprint, source-file hashes, and after 7 days every number of every row against the original CSV (`source_file` + `source_row`) |
| `python/verify.py outcomes` | every live track-record observation recomputed from the free fingerprinted files |
| `python/pay.py PATH` | pay with x402 (USDC; network and price: /openapi.json and /llms.txt) and save the response for later verification |
| `node/pay.mjs PATH` | the same in Node.js (`@x402/fetch`) |
| `node/verify.mjs DATE` | fingerprint + files check in Node.js (no dependencies) |

## Quick start

```
python verify.py day 2026-10-25          # free, no wallet needed
python verify.py outcomes                # free
PRIVATE_KEY=0x... python pay.py /v1/signal/LDO     # price: /llms.txt ("Paid" section)
python verify.py response response-signal_token-<date>.json
```

## What the checks prove
- **The data was not changed after publication:** each day's files are fingerprinted (SHA-256) and the fingerprint is
  committed to a Bitcoin block (OpenTimestamps). A paid response names the exact file hashes; 7 days later the original
  files are free and byte-identical, so every number you paid for can be matched to its original row.
- **The track record is recomputable:** `/performance-outcomes.csv` lists every matured live observation whose files are all free (horizon end at least 7 days old); `outcomes`
  recomputes each one from the free files.
- **What it does not prove:** whether the signal predicts prices. That is shown per tier in `track_record`
  (A / B / C verdicts with the rules fixed in advance) – see `/performance`.

Not investment advice. Licence of this code: MIT.
