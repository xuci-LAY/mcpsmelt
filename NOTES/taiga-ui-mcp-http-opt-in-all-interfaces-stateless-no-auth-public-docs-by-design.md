# `@taiga-ui/mcp` 0.5.0: opt-in `--transport http` binds `0.0.0.0:8080`, stateless, no auth and no Host/Origin check; read-only public docs, no CORS headers (2,992/week)

**Claim.** `@taiga-ui/mcp` 0.5.0 is the Taiga UI documentation MCP server (npm; Apache-2.0; 25 versions since 2025-10-16, 0.5.0 published 2026-12-15; 51 files, 175,741 B unpacked; bin `taiga-ui-mcp` → `dist/index.js`; repo taiga-family/taiga-ui-mcp, 17 stars; no SECURITY.md). It speaks stdio by default (4 read-only tools: `get_overview`, `get_list_components`, `get_component_example`, `get_migration_guide`). `--transport http` (documented for remote clients, AI Tools Hub and the bundled Dockerfile) starts a `node:http` server on `0.0.0.0:8080` by default via `@modelcontextprotocol/node` `toNodeHandler(createMcpHandler(...))` — a stateless handler that builds a fresh McpServer per request. It has no credential, no Host validation, accepts any `Origin`, and sends no `Access-Control-Allow-Origin` header at all; `/health` and `/ready` answer 200 `ok` unauthenticated.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm registry tarball into `/tmp/c332/app`).**

| # | action | result |
|---|---|---|
| A | `node dist/index.js --source-url=https://taiga-ui.dev/llms-full.txt` (default) | stdio `initialize` → `serverInfo` `taiga-ui-mcp` 0.5.0, `protocolVersion 2025-06-18` |
| B | `--transport http --port 39461 --source-url https://taiga-ui.dev/llms-full.txt` | logs `MCP server listening on http://0.0.0.0:39461/mcp`; `ss` → **`0.0.0.0:39461`**; `GET /health` → 200 `ok`; `GET /ready` after docs load → 200 `ok` |
| C | `POST /mcp` initialize, no credential: no Origin / `Origin: http://evil.example` / `Origin: http://localhost:3000` | all **200**, `text/event-stream`, `serverInfo taiga-ui-mcp 0.5.0`, no `mcp-session-id` (stateless) |
| D | same with DNS-rebinding headers `Origin: http://evil.example:39461` + `Host: evil.example:39461` (and Host alone, no Origin) | **200** SSE; no Host check |
| E | `tools/list` and `tools/call` with the rebinding headers, no credential | `tools/list` 200 → **4 tools** (`get_overview`, `get_list_components`, `get_component_example`, `get_migration_guide`); `get_overview` and `get_list_components` 200 with Taiga UI documentation JSON; a wrong-argument `get_component_example` call returns the schema validation message |
| F | `OPTIONS /mcp` with evil Origin and `Access-Control-Request-Method: POST` | 405 `Method not allowed.` — no CORS preflight, no `ACAO` header on any response |
| G | `POST /other` | 404 |

**Where it comes from.**

- `dist/index.js:22-25`: `transport: 'stdio'`, `port: parsePort(process.env.PORT)` (8080), `host: process.env.HOST || '0.0.0.0'`, `endpoint: '/mcp'`; `:77-100` flags `--transport stdio|http`, `--source-url`, `--port`, `--host`, `--endpoint`; no auth/CORS/origin flags exist.
- `dist/index.js:134-169` (HTTP branch): `createMcpHandler(() => buildServer(sourceUrl), { onerror })` → `toNodeHandler(handler, { onerror })`; `createServer` routes `/health` → 200 `ok`, `/ready` → 200/503, `config.endpoint` → `nodeHandler(req, res)`, else 404; `server.listen(config.port, config.host)`.
- `dist/server/server.js:11-15`: `buildServer(sourceUrl)` calls `setSourceUrl(sourceUrl)` and creates `new McpServer({ name: 'taiga-ui-mcp', version }, { capabilities: { tools: {} } })`. No `hostHeaderValidation` / `localhostHostValidation` / `originValidation` from `@modelcontextprotocol/node` is imported anywhere.
- `package.json`: deps `@modelcontextprotocol/node 2.1.2`, `@modelcontextprotocol/server 2.4.0`, `zod 4.6.7`; package files `dist/`, `README.md`, `LICENSE`.
- `README.md` (0.5.0), "HTTP transport (Streamable HTTP)": "The server can run as a stateless Streamable HTTP endpoint — useful for remote clients and AI Tools Hub registration"; example passes `--host 0.0.0.0`; "`--host` / `--port` — bind host/port (defaults `0.0.0.0` / `$PORT` or `8080`)"; Docker section says the image runs HTTP mode on port 8080 as the unprivileged `node` user. No statement about authentication.
- Upstream `main` (fetched 2026-12-30): `package.json` version still 0.5.0; `src/index.ts` same defaults. Issue search `repo:taiga-family/taiga-ui-mcp`: 11 issues, none about HTTP auth/Host/Origin (e.g. #143 MCP apps, #37 "Add readonly and local-only flags like angular cli", #50 tests).

**Notes.**

- (1) By design, not a finding: HTTP is opt-in, documented as a stateless remote/container endpoint with default host `0.0.0.0`, and the only thing reachable over it is read-only search over public Taiga UI documentation (`get_overview`, `get_list_components`, `get_component_example`, `get_migration_guide`; no user data, no filesystem, no write tool). There is no credential to steal and nothing to change. No issue was filed.
- (2) Observations, not findings: `--host` defaults to `0.0.0.0` and there is no loopback default; no auth or token option exists at all; no Host check (DNS-rebinding-shaped `Host`/`Origin` answered 200); the server accepts every `Origin` server-side but emits no CORS headers, so a cross-origin browser fetch (and `OPTIONS` preflight → 405) cannot read responses — only a rebinding or non-browser client can; `/ready` reports documentation load state; `buildServer` calls the module-level `setSourceUrl(sourceUrl)` on every request.
- (3) No SECURITY.md in taiga-family/taiga-ui-mcp (contents lookup for `/SECURITY.md` and `/.github/SECURITY.md` both 404).
- (4) Not exercised: tools over the LAN IP, `--host`/`--endpoint` overrides, `init`/`remove` subcommands, Docker image, Windows/macOS, Node 20–22, a hostile `--source-url`.

**Verdict: not a finding (by design).** The unauthenticated all-interfaces HTTP listener is opt-in, documented (README HTTP section, `--host` default `0.0.0.0`, Dockerfile), stateless, and serves only read-only public documentation; the missing Host/Origin guard is at most a hardening observation with no data exposure.

**Evidence.** `findings/taiga-ui-mcp.transport.txt`; probe `tmp/c332/probe.py`, `tmp/c332/probe2.py`; outputs `tmp/c332/probe_out.txt`, `tmp/c332/probe2_out.txt`, `tmp/c332/stdio_out.txt`, `tmp/c332/stdio.err`; server log `/tmp/c332/a.err`; installed copy `/tmp/c332/app/node_modules/@taiga-ui/mcp/`; metadata `tmp/c332_reg.json`, `tmp/c332_repo.json`, `tmp/c332_sec.json`, `tmp/c332_issues.json`, upstream `tmp/c332_main_package.json`, `tmp/c332_main_src_index.ts`.