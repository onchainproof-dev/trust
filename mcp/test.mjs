// Tests for the thin MCP bridge – no network (a fake fetch stands in for the live server).
import test from "node:test";
import assert from "node:assert/strict";
import { createBridge, parseReply, upstreamUrl } from "./bridge.mjs";

const SNAP = { server: { name: "s", title: "S", version: "1.0.0" }, instructions: "i",
  tools: [{ name: "get_status", title: "Status", description: "d", inputSchema: { type: "object", properties: {} } }],
  resources: [{ name: "trust", uri: "https://onchainproof.dev/trust.md" }] };
const H = "http" + "://";   // keeps literal foreign links out of the repository text
const sse = (m) => `event: message\ndata: ${JSON.stringify(m)}\n\n`;

test("forwards a tool call unchanged (payment field included) and reads an event-stream answer", async () => {
  let sent;
  const fetchImpl = async (url, init) => { sent = { url, init }; return new Response(sse({ jsonrpc: "2.0", id: 7, result: { ok: 1 } })); };
  const handle = createBridge({ url: "https://onchainproof.dev/mcp", snapshot: SNAP, fetchImpl });
  const msg = { jsonrpc: "2.0", id: 7, method: "tools/call",
    params: { name: "get_signal", arguments: {}, _meta: { "x402/payment": { x402Version: 2, payload: { signature: "0x1" } } } } };
  const r = await handle(msg);
  assert.deepEqual(r, { jsonrpc: "2.0", id: 7, result: { ok: 1 } });
  assert.equal(sent.url, "https://onchainproof.dev/mcp");
  assert.deepEqual(JSON.parse(sent.init.body), msg);
  assert.match(sent.init.headers.accept, /text\/event-stream/);
});

test("offline: initialize, tools/list and resources/list come from the snapshot", async () => {
  const handle = createBridge({ snapshot: SNAP, fetchImpl: async () => { throw new Error("offline"); } });
  const init = await handle({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18" } });
  assert.equal(init.result.protocolVersion, "2025-06-18");
  assert.equal(init.result.serverInfo.version, "1.0.0");
  const tl = await handle({ jsonrpc: "2.0", id: 2, method: "tools/list" });
  assert.deepEqual(tl.result.tools.map((t) => t.name), ["get_status"]);
  const rl = await handle({ jsonrpc: "2.0", id: 3, method: "resources/list" });
  assert.equal(rl.result.resources.length, 1);
});

test("offline: a tool call is an error that says nothing was charged; without a snapshot tools/list is an error too", async () => {
  const handle = createBridge({ snapshot: SNAP, fetchImpl: async () => { throw new Error("offline"); } });
  const r = await handle({ jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "get_signal" } });
  assert.equal(r.error.code, -32000);
  assert.match(r.error.message, /Nothing was charged/);
  const bare = createBridge({ snapshot: null, fetchImpl: async () => { throw new Error("offline"); } });
  assert.equal((await bare({ jsonrpc: "2.0", id: 5, method: "tools/list" })).error.code, -32000);
});

test("notifications get no answer; ping is answered locally; invalid requests are refused", async () => {
  let calls = 0;
  const handle = createBridge({ snapshot: SNAP, fetchImpl: async () => { calls++; return new Response(null, { status: 202 }); } });
  assert.equal(await handle({ jsonrpc: "2.0", method: "notifications/initialized" }), null);
  assert.deepEqual(await handle({ jsonrpc: "2.0", id: 9, method: "ping" }), { jsonrpc: "2.0", id: 9, result: {} });
  assert.equal((await handle({ id: 10, method: "tools/list" })).error.code, -32600);
  assert.equal(calls, 1);
});

test("an oversized request is refused before anything is sent", async () => {
  let calls = 0;
  const handle = createBridge({ snapshot: SNAP, fetchImpl: async () => { calls++; return new Response("{}"); } });
  const r = await handle({ jsonrpc: "2.0", id: 11, method: "tools/call", params: { name: "x", arguments: { a: "y".repeat(70000) } } });
  assert.equal(r.error.code, -32600);
  assert.equal(calls, 0);
});

test("the server address can only be the live server or a local test server", () => {
  assert.equal(upstreamUrl({}), "https://onchainproof.dev/mcp");
  assert.equal(upstreamUrl({ ONCHAINPROOF_MCP_URL: H + "127.0.0.1:8787/mcp" }), H + "127.0.0.1:8787/mcp");
  for (const bad of ["https" + "://other.example/mcp", H + "onchainproof.dev/mcp", H + "127.0.0.1:8787/x"]) {
    assert.throws(() => upstreamUrl({ ONCHAINPROOF_MCP_URL: bad }), /must be/);
  }
});

test("parseReply: JSON or event stream, the message with the request id", () => {
  assert.deepEqual(parseReply('{"jsonrpc":"2.0","id":1,"result":{}}', 1), { jsonrpc: "2.0", id: 1, result: {} });
  assert.equal(parseReply(sse({ jsonrpc: "2.0", id: 2, result: { a: 1 } }), 2).result.a, 1);
});
