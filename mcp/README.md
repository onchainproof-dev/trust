# Thin MCP bridge (stdio)

For MCP clients that can only start a local stdio server. The bridge forwards every request unchanged to the live remote
server `https://onchainproof.dev/mcp` and returns its answer. It computes, caches and stores nothing.

```
node mcp/bridge.mjs
```

Client config (JSON; the exact field names differ by client):

```json
{ "mcpServers": { "onchainproof": { "command": "node", "args": ["/path/to/mcp/bridge.mjs"] } } }
```

- No dependencies, no account, no API key; Node.js 18 or newer.
- Paid tools answer with an x402 payment offer. Only if your client sends a signed payment in `_meta["x402/payment"]` of
  `tools/call` is anything charged; the bridge passes that field through and never holds a key.
- `tools.json` is a daily snapshot of the live `tools/list` (synced from `https://onchainproof.dev/mcp-tools.json`). When
  the server cannot be reached, `initialize`, `tools/list` and `resources/list` are answered from it; tool calls always
  need the live server.
- Tests: `node --test mcp/test.mjs` (no network).

Clients that support remote servers can skip the bridge and use `https://onchainproof.dev/mcp` directly.

MIT ([LICENSE](../LICENSE)). Not investment advice.
