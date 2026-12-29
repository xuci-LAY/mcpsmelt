# `@mackerel/mcp-server` 0.11.3: stdio only, zero sockets, fail-closed without the API key (2,294/week)

**Claim.** `@mackerel/mcp-server` (Mackerel's official MCP server, maintained by Hatena's `mackerelio-labs`) is a pure stdio server: the published `build/index.js` imports only `@modelcontextprotocol/sdk/server/mcp.js` and `server/stdio.js`, opens no TCP port, and exits with code 1 before starting a transport when `MACKEREL_APIKEY` is missing. With a fake key it answers `initialize` and `tools/list` (17 tools) over stdio and passes the upstream 401 back as an `isError` tool result without crashing. There is no HTTP transport or listening surface to attack.

**What we ran (2026-12-29, VM linux x86_64, node v24.24.0).**

| # | action | result |
|---|---|---|
| A | run `node build/index.js` with no `MACKEREL_APIKEY` | stderr `Fatal error in main(): Error: MACKEREL_APIKEY environment variable is not set.`, exit code 1, no transport |
| B | run with `MACKEREL_APIKEY=dummy-key-for-probe`, send `initialize` | `serverInfo @mackerel/mcp-server 0.0.1`, protocol 2025-06-18, `tools.listChanged: true`; stderr single line `Mackerel MCP Server running on stdio` |
| C | `tools/list` | 17 tools; 16 have `annotations.readOnlyHint: true`, `update_dashboard` does not |
| D | `ss -ltnpH` for the server pid | 0 listening sockets (stdout is the only channel) |
| E | `tools/call list_services {}` with the fake key | `isError: true`, `Error occurred: Mackerel API error: 401 …Authentication failed` — process stays up |
| F | `tools/call` unknown tool `no_such_tool` | `isError: true`, `MCP error -32602: Tool no_such_tool not found` |
| G | close stdin | exit code 0; `ss` back to baseline 19 |

`npm install --omit=dev --legacy-peer-deps`: `@modelcontextprotocol/sdk` 1.32.3, `zod` 4.6.7.

**Where it comes from.**

- `build/index.js` L2: `import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js"` — no `StreamableHTTPServerTransport`, no `SSEServerTransport`, no `http`/`.listen(`/CORS code anywhere in the 52,965 B bundle.
- `build/index.js` L131: entry IIFE calls `process.env.MACKEREL_APIKEY` first and throws `MACKEREL_APIKEY environment variable is not set.` if empty; only then `new StdioServerTransport()` + `server.connect(...)`.
- Same bundle: the API client hard-codes `baseUrl = "https://api.mackerelio.com"` and sends `X-Api-Key`; no env override for the base URL.
- `package.json`: `bin.mcp-server` -> `build/index.js`, `type: module`, deps only `@modelcontextprotocol/sdk ^1.17.2` + `zod ^4.6.7`, Apache-2.0.
- README configures it as `npx -y @mackerel/mcp-server` or `docker run -i -e MACKEREL_APIKEY ghcr.io/mackerelio-labs/mcp-server` — stdio in both cases.

**Notes.**

- 17 tools cover alerts, dashboards, hosts, metrics, monitors, traces, APM HTTP/DB stats and log search; `update_dashboard` (`PUT /api/v0/dashboards/:id`) is the only write tool and the only one without `readOnlyHint`.
- `serverInfo.version` is hard-coded to `0.0.1` while the npm package is `0.11.3` (cosmetic, not a security issue).
- With a fake key the error text is the upstream Mackerel message only; the key itself is not echoed.
- Not exercised: a real Mackerel API key (success path, `update_dashboard` write), the Docker image, real MCP clients, Windows/macOS.
- Upstream `mackerelio-labs/mcp-server` (Apache-2.0, 9 stars, no SECURITY.md, no issues ever) — nothing to report.

**Verdict.** clean (probed).

**Evidence.** `findings/mackerel-mcp-server.transport.txt`; probes `tmp/c306_probe.py`, `tmp/c306_probe_out.txt`.
