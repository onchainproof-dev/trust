#!/usr/bin/env python3
"""Pay for one response with x402 (USDC on Base) and SAVE it, so you can verify it later with verify.py.

  pip install "x402[requests,evm]" eth-account
  export PRIVATE_KEY=0x...            # a wallet holding a little USDC on Base (never share this key)
  python pay.py /v1/signal/LDO        # 0.005 USDC – one token today
  python pay.py /v1/signal            # 0.01 USDC  – all tokens today

The response is written to response-<product>-<date>.json. Then:
  python verify.py response response-signal-2026-11-16.json   # today: fingerprint + Bitcoin; after 7 days: every row
Unknown tokens return 404 BEFORE any payment is requested. If the payment facilitator is down you get HTTP 503 and
nothing is charged. A safety cap refuses any single payment above MAX_USD. If what you ask for is not measured today
(for example /v1/price?token=... of a thinly traded asset), the answer is free: the reason is printed, nothing is
charged and no file is saved.
"""
import json
import os
import sys

from eth_account import Account
from x402 import SchemeRegistration, x402ClientConfig, x402ClientSync
from x402.http.clients import x402_requests
from x402.mechanisms.evm import EthAccountSigner
from x402.mechanisms.evm.exact import ExactEvmScheme

SITE = os.environ.get("SITE", "https://onchainproof.dev")
NETWORK = os.environ.get("NETWORK", "eip155:8453")          # Base mainnet; Base Sepolia test network: eip155:84532
MAX_USD = os.environ.get("MAX_USD", "$0.05")


def main(path):
    account = Account.from_key(os.environ["PRIVATE_KEY"])
    client = x402ClientSync.from_config(x402ClientConfig(
        schemes=[SchemeRegistration(network=NETWORK, client=ExactEvmScheme(signer=EthAccountSigner(account)))],
        spend_controls={"max_amount_per_payment": MAX_USD},
    ))
    session = x402_requests(client)
    r = session.get(SITE + path, timeout=60)
    print("HTTP", r.status_code)
    if r.status_code != 200:
        print(r.text[:500])
        return 1
    body = r.json()
    if body.get("measured") is False:
        # free answer: nothing requested is measured today, so there is nothing to pay for and nothing to verify
        reason = body.get("reason_text") or "; ".join(str(v) for v in (body.get("reasons_text") or {}).values()) \
            or body.get("reason") or ", ".join(body.get("reasons") or [])
        print("not measured today – nothing was charged:", reason)
        return 0
    tok = ((body.get("data") or {}).get("signal") or {}).get("token") if body.get("product") == "signal_token" else None
    out = f"response-{body.get('product')}{'-' + tok if tok else ''}-{body.get('as_of')}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False, indent=1)
    tr = body.get("track_record", {})
    print("saved:", out)
    print("proof:", body["proof"]["fingerprint_file"], "bitcoin:", body["proof"]["bitcoin_status"])
    print("read this first:", tr.get("read_this_first", "")[:120], "...")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "/v1/signal"))
