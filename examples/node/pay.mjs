// Pay for one response with x402 (USDC on Base) and SAVE it, so you can verify it later.
//   npm install @x402/fetch@2.28.0 @x402/evm@2.28.0 viem
//   PRIVATE_KEY=0x... node pay.mjs /v1/signal/LDO      (0.005 USDC)   |   node pay.mjs /v1/signal   (0.01 USDC)
// Unknown tokens return 404 BEFORE any payment is requested; HTTP 503 = facilitator down, nothing charged.
import { wrapFetchWithPaymentFromConfig } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm";
import { privateKeyToAccount } from "viem/accounts";
import { writeFileSync } from "node:fs";

const SITE = process.env.SITE || "https://onchainproof.dev";
const NETWORK = process.env.NETWORK || "eip155:8453"; // Base Sepolia test network: eip155:84532
const path = process.argv[2] || "/v1/signal";
const pk = (process.env.PRIVATE_KEY || "").trim();
const account = privateKeyToAccount(pk.startsWith("0x") ? pk : "0x" + pk);
const pay = wrapFetchWithPaymentFromConfig(fetch, { schemes: [{ network: NETWORK, client: new ExactEvmScheme(account) }] });

const r = await pay(SITE + path);
console.log("HTTP", r.status);
if (r.status !== 200) { console.log((await r.text()).slice(0, 500)); process.exit(1); }
const body = await r.json();
const tok = body.product === "signal_token" ? body.data?.signal?.token : null;
const out = `response-${body.product}${tok ? "-" + tok : ""}-${body.as_of}.json`;
writeFileSync(out, JSON.stringify(body, null, 1));
console.log("saved:", out, "| proof:", body.proof.fingerprint_file, "| bitcoin:", body.proof.bitcoin_status);
console.log("read this first:", (body.track_record?.read_this_first || "").slice(0, 120), "...");
