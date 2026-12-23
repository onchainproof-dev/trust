# Examples – call, pay, verify (DeFi Capital Flow-Price Gap)

Working code for an agent or a developer. Nothing here requires trusting us: every check uses free public files and a
public Bitcoin block explorer.

| File | What it does |
|---|---|
| `python/verify.py day DATE` | the daily fingerprint (SHA-256) + every original file of the day + the Bitcoin block (OpenTimestamps) |
| `python/verify.py response FILE` | a paid response you saved: fingerprint, source-file hashes, and once the day is free (7 days later, with that day's daily publication) every number of every row against the original CSV (`source_file` + `source_row`); a field that is not in the original row fails |
| `python/verify.py outcomes` | every live track-record observation recomputed from the free fingerprinted files: each file is downloaded once and the same bytes are hashed and computed from, every day read is checked against its Bitcoin block, and no data day or flagged token-day may be left out |
| `python/pay.py PATH` | pay with x402 (USDC; network and price: /openapi.json and /llms.txt) and save the response for later verification |
| `node/pay.mjs PATH` | the same in Node.js (`@x402/fetch`) |
| `node/verify.mjs DATE` | fingerprint + files check in Node.js (no dependencies) |

## Quick start

```
python verify.py day 2026-10-25          # free, no wallet needed
python verify.py outcomes                # free
PRIVATE_KEY=0x... python pay.py /v1/signal/LDO     # price: /llms.txt ("Paid" section)
python verify.py response response-signal_token-LDO-<date>.json
```

## What the checks prove
- **The data was not changed after publication:** each day's files are fingerprinted (SHA-256) and the fingerprint is
  committed to a Bitcoin block (OpenTimestamps). A paid response names the exact file hashes; 7 days later the original
  files are free and byte-identical (they appear with that day's daily publication, not at 00:00 UTC), so every number
  you paid for can be matched to its original row.
- **The track record is recomputable, complete and exact:** `/performance-outcomes.csv` lists every matured live
  observation whose files are all free (horizon end at least 7 days old); `outcomes` recomputes each one from the free
  files. No flagged token-day can be left out and no row can be added: an observation without a measured end price must
  be in `/performance-dropped.csv`, the record starts on the first live day fixed in the script, and the summary in
  `/performance` is recomputed from the checked rows. What the script does not check (the A / B / C verdict, the random
  benchmark, observations that are not free yet) it prints as `NOT CHECKED`.
- **What it does not prove:** whether the signal predicts prices. That is shown per tier in `track_record`
  (A / B / C verdicts with the rules fixed in advance) – see `/performance`.

Not investment advice. Licence of this code: MIT.
