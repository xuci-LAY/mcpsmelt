# `hlims-mcp` 1.0.0: 93-line stdio↔Streamable HTTP proxy, no listener of its own (18,610/week)

**Claim.** `hlims-mcp` 1.0.0 (npm; MIT; 18,610 downloads in 2026-12-21..27; 5,002 B unpacked, 3 files, one 93-line `src/index.js`; one dependency `@modelcontextprotocol/sdk ^1.8.0`; `bin` `hlims-mcp` → `src/index.js`; node >=18; **no `repository` field**; description "HLIMS Agent MCP Server - stdio proxy for remote HLIMS MCP service (硬件中心实验室信息管理系统)") is a stdio MCP proxy in front of a remote HLIMS MCP endpoint. It opens no inbound socket: the only process-level sockets are its own outbound HTTP client connections to the `HLIMS_MCP_URL` you configure.

**What we ran (2026-12-29, node v22.24.0, vm linux, isolated `HOME=/tmp/c267/home`, proxies unset, cwd `/tmp/c267`).**

| run | observed |
|---|---|
| static: `src/index.js` (93 lines) | no `.listen(` / `createServer` / HTTP server import: `Server` + `StdioServerTransport` from the MCP SDK for the local side, `Client` + `StreamableHTTPClientTransport` to the remote; URL comes from `HLIMS_MCP_URL` or `argv[2]`, token from `HLIMS_MCP_TOKEN` or `argv[3]` (sent as `Authorization: Bearer`); top-level `await remote.connect(...)` at startup, `process.exit(1)` on failure; proxies `tools/list`, `tools/call`, `resources/list`, `resources/read`, `resources/templates/list` verbatim |
| A: no URL | exits **rc 1**; stderr `hlims-mcp: 缺少服务器地址` + usage; nothing listens |
| B: `node src/index.js http://127.0.0.1:9781/mcp` (closed port) | exits **rc 1**; stderr `hlims-mcp: 无法连接 http://127.0.0.1:9781/mcp - fetch failed` |
| C: `HLIMS_MCP_URL=http://127.0.0.1:9782/mcp HLIMS_MCP_TOKEN=probe-token-xyz` with a fake Streamable HTTP remote on 9782 | process stays alive; `ss -ltnpH` / `-tanpH` / `-lunpH` for its pid: **0 listeners, 2 TCP (outbound client connections to 9782), 0 UDP**; local `initialize` → `serverInfo` `hlims-mcp` `1.0.0`, `protocolVersion` 2025-06-18 (echoed), capabilities `tools` + `resources`; remote saw `POST /mcp` `initialize` (`protocolVersion` 2025-11-25, clientInfo `hlims-mcp-proxy` 1.0.0) with `Authorization: Bearer probe-token-xyz`, `notifications/initialized`, an SSE `GET /mcp`, then `tools/list`; local `tools/list` returned the fake remote's tool (`hlims_ping`); closing stdin → rc 0; `ss -ltnpH` back to 19 |

**Why clean (probed).** The MCP side is stdio only; the process never listens (`0 listeners / 0 UDP`; the 2 TCP entries are established outbound connections from the client to the configured remote). It will not start without a URL, and it exits if the remote cannot be reached. The optional token is forwarded as a Bearer header to the remote — that is outbound authentication, not an inbound surface. Tool calls are forwarded verbatim to the remote, so the upstream's own access control applies.

**Notes, not findings.** ① No `repository` field on npm, so there is no upstream issue channel anyway (verdict clean; no report). ② The proxy forwards any remote tool/resource response without filtering or description rewriting. ③ `HLIMS_MCP_TOKEN` is optional: without it the proxy simply connects unauthenticated and lets the remote decide. ④ Not probed: a real HLIMS server (the default in the README is `http://your-server:8020/mcp`), nor any real tool call.

**Upstream.** No report: verdict clean; no `repository` field.

**Evidence.** `findings/hlims-mcp.transport.txt`; probe script `tmp/c267_probe.py`; `transport_surface.py` entry `hlims-mcp` (clean, note only).