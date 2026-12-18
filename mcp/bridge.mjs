#!/usr/bin/env node
// onchainproof.dev – thin MCP stdio bridge (MIT).
//
// A local MCP client (stdio) talks to this process; every request is forwarded unchanged to the live remote server
// https://onchainproof.dev/mcp (stateless Streamable HTTP). Nothing is computed, cached or stored here.
// - No dependencies, no account, no API key. Needs Node.js 18 or newer (built-in fetch).
// - Payments: a paid tool answers with an x402 payment offer. Only if YOUR client sends a signed payment in
//   _meta["x402/payment"] of tools/call is anything charged; this bridge passes that field through and never holds a key.
// - Offline: initialize, ping, tools/list and resources/list are answered from tools.json (a daily snapshot of the live
//   tools/list) when the server cannot be reached. Tool calls always need the live server.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const DEFAULT_URL = "https://onchainproof.dev/mcp";
const VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const TIMEOUT_MS = 30000;
const MAX_BODY = 65536;

export function upstreamUrl(env = process.env) {
  const u = env.ONCHAINPROOF_MCP_URL;
  if (!u) return DEFAULT_URL;
  // only the live server or a local test server
  if (u === DEFAULT_URL) return u;
  let p = null;
  try { p = new URL(u); } catch { /* not a URL */ }
  if (p && p.protocol === "http:" && ["127.0.0.1", "localhost"].includes(p.hostname) && p.pathname === "/mcp" &&
      !p.search && !p.hash && !p.username && !p.password) return u;
  throw new Error("ONCHAINPROOF_MCP_URL must be " + DEFAULT_URL + " or a local test server (127.0.0.1 or localhost, path /mcp)");
}

export function loadSnapshot(dir = dirname(fileURLToPath(import.meta.url))) {
  try {
    const s = JSON.parse(readFileSync(join(dir, "tools.json"), "utf8"));
    return Array.isArray(s.tools) && s.server ? s : null;
  } catch {
    return null;
  }
}

// one JSON-RPC message from a JSON or a text/event-stream body (the server sends a single message)
export function parseReply(text, id) {
  const t = text.trim();
  if (t.startsWith("{")) return JSON.parse(t);
  const msgs = t.split("\n").filter((l) => l.startsWith("data:")).map((l) => JSON.parse(l.slice(5).trim()));
  return msgs.find((m) => m.id === id) ?? msgs[msgs.length - 1] ?? null;
}

const err = (id, code, message) => ({ jsonrpc: "2.0", id: id ?? null, error: { code, message } });

// a tools/call that carries a signed payment: if its answer is lost, the settlement may still have happened
export function carriesPayment(msg) {
  return msg?.method === "tools/call" && msg.params?._meta?.["x402/payment"] != null;
}
export const LOST_PAID_ANSWER = "The request carried a payment and the answer was lost: whether it was charged is unknown. " +
  "Check the payment on-chain or write to contact@onchainproof.dev (terms, section 8).";

// a valid JSON-RPC answer to this request (anything else is treated as a failed request, not passed on)
export function isReplyTo(reply, id) {
  return !!reply && typeof reply === "object" && !Array.isArray(reply) && reply.jsonrpc === "2.0" &&
    (reply.id === id || (reply.id === null && "error" in reply)) && (("result" in reply) !== ("error" in reply));
}

export function createBridge({ url = upstreamUrl(), snapshot = loadSnapshot(), fetchImpl = globalThis.fetch } = {}) {
  let version = VERSIONS[1];

  async function forward(msg) {
    const body = JSON.stringify(msg);
    if (Buffer.byteLength(body) > MAX_BODY) throw Object.assign(new Error("request too large"), { local: true });
    const res = await fetchImpl(url, {
      method: "POST",
      headers: { "content-type": "application/json", accept: "application/json, text/event-stream",
        "mcp-protocol-version": version, "user-agent": "onchainproof-mcp-bridge/1" },
      body,
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (msg.id === undefined) return null;            // notification: the server answers 202 without a body
    const text = await res.text();
    let reply = null;
    try { reply = text ? parseReply(text, msg.id) : null; } catch { reply = null; }
    if (!isReplyTo(reply, msg.id)) throw new Error(`no valid JSON-RPC answer (HTTP ${res.status})`);
    return reply;
  }

  function offline(msg) {
    const { id, method, params } = msg;
    if (!snapshot) return null;
    if (method === "initialize") {
      const v = VERSIONS.includes(params?.protocolVersion) ? params.protocolVersion : VERSIONS[1];
      return { jsonrpc: "2.0", id, result: { protocolVersion: v, capabilities: { tools: {}, resources: {} },
        serverInfo: snapshot.server, instructions: snapshot.instructions } };
    }
    if (method === "tools/list") return { jsonrpc: "2.0", id, result: { tools: snapshot.tools } };
    if (method === "resources/list") return { jsonrpc: "2.0", id, result: { resources: snapshot.resources || [] } };
    return null;
  }

  return async function handle(msg) {
    if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") {
      return msg && msg.id !== undefined ? err(msg.id, -32600, "Invalid Request") : null;
    }
    if (msg.method === "ping") return msg.id === undefined ? null : { jsonrpc: "2.0", id: msg.id, result: {} };
    if (msg.method === "initialize" && /^\d{4}-\d{2}-\d{2}$/.test(msg.params?.protocolVersion || "")) {
      version = msg.params.protocolVersion;          // the server answers with the version it supports
    }
    try {
      const reply = await forward(msg);
      if (msg.method === "initialize" && reply?.result?.protocolVersion) version = reply.result.protocolVersion;
      return reply;
    } catch (e) {
      if (msg.id === undefined) return null;
      if (e.local) return err(msg.id, -32600, `Request too large: at most ${MAX_BODY} bytes.`);
      if (carriesPayment(msg)) return err(msg.id, -32000, `${LOST_PAID_ANSWER} (Detail: ${e.message}.)`);
      return offline(msg) ?? err(msg.id, -32000, `The live server ${url} could not be reached: ${e.message}. ` +
        "Nothing was charged.");
    }
  };
}

// stdio: one JSON-RPC message (or batch) per line in, one per line out; diagnostics go to stderr only
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const handle = createBridge();
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
  const out = (m) => { if (m) process.stdout.write(JSON.stringify(m) + "\n"); };
  rl.on("line", async (line) => {
    if (!line.trim()) return;
    let msg;
    try { msg = JSON.parse(line); } catch { return out(err(null, -32700, "Parse error")); }
    if (Array.isArray(msg)) {
      const r = (await Promise.all(msg.map(handle))).filter(Boolean);
      if (r.length) out(r);
    } else out(await handle(msg));
  });
}
