# `@respawn-app/tool-filter-mcp` 0.5.0: stdio-only MCP tool-filter proxy — allow/deny regexes enforced before `tools/list` and `tools/call` (denied tool → -32601), 0 listening sockets, 0 outbound traffic of its own — clean (1,552/week)

**Claim.** `@respawn-app/tool-filter-mcp` 0.5.0 (bin `tool-filter-mcp` → `dist/index.js`, MIT, Respawn LLC) is a stdio MCP proxy that sits in front of an upstream MCP server (HTTP/SSE via `--upstream <url>` or stdio via `--upstream-stdio -- <cmd>`) and exposes only the tools that survive `--allow` / `--deny` regex lists. The proxy itself always speaks `StdioServerTransport` (`dist/server.js`): no `.listen(`, no `createServer`, no inbound HTTP. The only HTTP client code (`dist/client.js`) talks to the user-supplied upstream URL.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install --registry=https://registry.npmjs.org @respawn-app/tool-filter-mcp@0.5.0` → 96 packages, 30 MB in `tmp/c360/proj`).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c360/package/`) | 67 files, 92,581 B unpacked, shasum `6be95746…`, tarball 22,916 B sha256 `37595891…`; 9 versions (created 2025-10-01), `latest` = 0.5.0 (2026-11-01T23:55:45Z); MIT; bin `tool-filter-mcp`; node `^22.12.0 \|\| ^24.0.0 \|\| >=26.0.0`; deps `safe-regex2@5.1.2`, `@modelcontextprotocol/sdk@1.32.2`; api.npmjs.org 2026-12-23..29 = **1,552/week** |
| B | static grep of `dist/**/*.js` | `.listen(` 0, `createServer` 0, `express` 0, `hono` 0; `StreamableHTTPClientTransport` only on the **client** side (`dist/client.js:3,139`) against `--upstream`; `StdioServerTransport` only for the proxy (`dist/server.js`); no telemetry/analytics/segment/sentry code; the only literal URL is an `--help` example (`dist/cli-args.js:79`) |
| C | filter semantics (`dist/filter.js`, `dist/server.js`, `dist/proxy.js`) | `applyFilters` builds `RegexFilter` over `safe-regex2`-validated patterns (ReDoS-safe check); deny wins over allow; `tools/list` returns only the cached allowed list; `tools/call` checks `proxy.isToolAllowed(name)` **before** touching upstream and throws JSON-RPC `-32601 Tool not found: <name>` |
| D | stdio probe with mock upstream (`tmp/c360/up.mjs` — 4 tools: `read_file`, `get_file_text`, `dangerous_delete`, `search_code`; proxy args `--upstream-stdio --deny "dangerous_.*,.*_file$" --allow "^read_file$,^dangerous_delete$,^search_code$" -- node up.mjs`; `tmp/c360/probe_stdio.py` → `tmp/c360/probe_out.txt`) | `initialize` → protocol 2025-06-18, caps `{tools:{}}`, serverInfo `{"name":"tool-filter-mcp","version":"0.5.0"}`; `tools/list` → **1 tool: `["search_code"]`** (deny beat allow for `read_file` and `dangerous_delete`, `get_file_text` denied by `.*_file$`); `tools/call read_file` → **-32601** `Tool not found: read_file`; `tools/call dangerous_delete` → **-32601**; `tools/call get_file_text` → **-32601**; `tools/call search_code` → `{"content":[{"type":"text","text":"CALLED search_code"}],"isError":false}`; `resources/list` → -32601 `Method not found`; stderr: `Proxy ready. Filtered 1 tools from upstream.` |
| E | listening surface | `ss -ltnpH` while running: 19 lines total, **0 owned by node** (`tmp/c360/ss_during.txt`); VM-wide 19 → 19 |
| F | outbound spy (`NODE_OPTIONS=--require tmp/c360/netspy.cjs`, hooks `http/https.request` + global `fetch`; `SPY_LOG=tmp/c360/netspy.log`) | empty log: the proxy made **0 network requests** of its own (stdio mode; upstream is local) |
| G | shutdown | SIGTERM → `Shutting down...` on stderr, proxy and child mock upstream both exit (`pgrep -a node` empty afterwards) |
| H | repo check (`tmp/c360_repo.json`) | `respawn-llc/tool-filter-mcp`: public, not archived, MIT, 36 stars, has_issues = true, pushed 2026-11-01; no SECURITY.md in repo root → nothing to report (clean) |

**Where it comes from.**

- `dist/index.js`: parses CLI args, creates the upstream client (`createUpstreamClient` for `--upstream`, `createStdioUpstreamClient` for `--upstream-stdio`), runs `ProxyOrchestrator.startup()` (connect → `tools/list` → `applyFilters`), then `createMCPServer(proxy)` over `new StdioServerTransport()`.
- `dist/server.js`: `Server` with `capabilities: {tools:{}}`; `ListToolsRequestSchema` returns `proxy.getCachedTools()` mapped to name/description/inputSchema; `CallToolRequestSchema` throws `{code:-32601, message:"Tool not found: <name>"}` when `!proxy.isToolAllowed(name)` before forwarding to `upstreamConnection.callTool`.
- `dist/client.js`: `SSEClientTransport` + `StreamableHTTPClientTransport` used only as a **client** to `--upstream` (transport chosen by path suffix `/sse` or `/mcp`, falls back on 405); `--header` values support `$VAR` / `${VAR}` expansion (`dist/utils/header-parser.js`) and are sent only to the upstream URL; header values are never logged (only header names in `Custom headers: ...`).
- `dist/utils/regex-validator.js`: patterns validated with `safe-regex2`; invalid/unsafe patterns abort startup.
- README documents stdio output, allow/deny precedence, and that denied tools disappear from `tools/list` and cannot be called.

**Notes.**

- (1) Clean, not a finding: stdio-only, 0 inbound sockets, no outbound traffic besides the configured upstream, denied tools hidden and rejected with -32601, no telemetry.
- (2) Observations: (a) cosmetic bug — `dist/cli-args.js:73` prints `Warning: Positional arguments are only applicable with --upstream-stdio and will be ignored` even when `--upstream-stdio` **is** given (condition lacks `!upstreamStdio`); only noise on stderr, no functional impact, left as note, no issue filed; (b) server advertises only `tools` capability — `resources/list` returns -32601 even if upstream has resources; (c) in stdio mode the child gets the SDK's default safe env (`getDefaultEnvironment`) merged with the `--env` pairs (`sdk/dist/esm/client/stdio.js:66-69`).
- (3) No report filed: nothing to report.
- (4) Not exercised: `--upstream <url>` HTTP/SSE mode against a live HTTP upstream, `--list-tools` output formats, `--env` with real secrets.

**Verdict: clean (probed).** Stdio-only proxy, regex allow/deny enforced on both listing and calls, 0 listening sockets, no telemetry.

**Evidence.** `findings/tool-filter-mcp.stdio.txt`; probe `tmp/c360/probe_stdio.py` → `tmp/c360/probe_out.txt`, mock upstream `tmp/c360/up.mjs`, spy `tmp/c360/netspy.cjs` → `tmp/c360/netspy.log` (empty), `tmp/c360/ss_during.txt`; registry `tmp/c360_npm.json`; repo `tmp/c360_repo.json`; package snapshot `tmp/c360/package/`; install `tmp/c360/proj`. Not in `transport_surface.py` (no socket).
