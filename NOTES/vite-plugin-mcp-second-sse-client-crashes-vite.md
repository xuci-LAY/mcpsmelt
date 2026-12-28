# `vite-plugin-mcp` 0.3.2: one shared McpServer per dev server — a second SSE client kills the Vite process (8,122/week)

**Claim.** `vite-plugin-mcp` 0.3.2 (npm; MIT; **8,122 downloads** in 2026-12-21..27; repo `antfu/nuxt-mcp-dev`, 915 stars, no `SECURITY.md`, monorepo package) mounts an MCP endpoint on the Vite dev server at `/__mcp/sse` + `/__mcp/messages`. `setupRoutes` creates **one** `McpServer` in `configureServer` and calls `await server.connect(transport)` for every incoming SSE request. Connecting a **second** SSE client while the first is still open throws `Error: Already connected to a transport` inside the async middleware; Node 22 exits on the unhandled rejection, so the whole Vite dev server dies. Vite's `hostValidationMiddleware` blocks foreign `Host` (403) and the default listener is loopback-only (`127.0.0.1`), but `Origin` is not checked — any web page the developer visits can open two `EventSource` connections to `http://localhost:<port>/__mcp/sse` while `vite dev` runs. Two read-only tools (`get-vite-config`, `get-vite-module-info`) are exposed; no CORS header is returned, so cross-origin reads are not exposed, only the crash is.

**What we ran (2026-12-29, vm linux, node v22.24.0, vite 8.4.6, @modelcontextprotocol/sdk 1.32.3, proxies unset, cwd `/tmp/c275/app`).**

| run | observed |
|---|---|
| static `dist/index.mjs` | one `McpServer` per Vite server; `/__mcp/sse` handler creates `SSEServerTransport` then `await server.connect(transport)` (dist/index.mjs:20); `/__mcp/messages` POST requires `?sessionId=`, `transport.handlePostMessage`; no Host/Origin/auth check in the plugin |
| default listener | `Listen 127.0.0.1:7341` only; console "MCP: Mcp server is running at http://localhost:7341/__mcp/sse" |
| foreign Host | `Host: evil.example:7341` and `Host: evil.example` -> **403** "Blocked request. This host is not allowed." (Vite `hostValidationMiddleware`); `Host: 192.168.1.5:7341` (IP literal) -> 200 |
| foreign Origin | `GET /__mcp/sse` with `Origin: http://evil.example` -> **200** `text/event-stream`, `Vary: Origin`, **no `Access-Control-Allow-Origin`** |
| single client | `GET /__mcp/sse` -> `event: endpoint` / `data: /__mcp/messages?sessionId=<uuid>`; `initialize` -> 202, SSE returns `serverInfo {name:"vite", version:"0.3.2"}`; `tools/list` -> **2** tools: `get-vite-config`, `get-vite-module-info`; POST without `sessionId` -> 400 |
| second concurrent SSE | curl `-m 2` -> `Empty reply from server` (http 000); server process **exits** (`protocol.js:221` `Error: Already connected to a transport...`, frame `vite-plugin-mcp/dist/index.mjs:20:18`); port 7341 no listener. Reproduced 3/3 on fresh servers |

**Why finding (medium).** Crash-DoS of a developer's local Vite dev server with two ordinary SSE connections; the second request is a one-line browser action (`new EventSource(localURL)` twice) from any origin because `Origin` is not validated and the Vite host guard only checks `Host` (which a `localhost` EventSource satisfies). No data exposure was observed: tools are read-only and no ACAO header is sent, so cross-origin response reading is blocked by the browser. Same class as the `@ivotoby/openapi-mcp-server` crash-on-foreign-Origin finding (medium). The bug is already described in open PR `antfu/nuxt-mcp-dev#48` (2026-07-27, unmerged, 0 comments), which proposes one `McpServer` per SSE connection; we did not open a duplicate issue.

**Notes.**
- Vite 8 `hostValidationMiddleware` is effective: foreign Host -> 403. DNS rebinding is blocked; the crash vector is cross-origin from a browser already talking to `localhost`.
- The plugin auto-rewrites `.cursor/mcp.json`, `.vscode/mcp.json`, `~/.codeium/windsurf/mcp_config.json` and `.mcp.json` when present (`updateConfig` default `"auto"`), unrelated to transport.

**Upstream.** No new issue (duplicate of PR #48). Comment on PR #48: https://github.com/antfu/nuxt-mcp-dev/pull/48#issuecomment-8164454491 .

**Evidence.** `findings/vite-plugin-mcp.transport.txt`; probe app `/tmp/c275/app`; logs `/tmp/c275/vite3.log`.