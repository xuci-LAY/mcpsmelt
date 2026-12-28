# `@vantasdk/vanta-mcp-server` 1.2.0: stdio-only Vanta MCP server, token fetched at startup and fails closed — 0 listeners, 14 of 45 tools enabled (25,209/week)

**Claim.** `@vantasdk/vanta-mcp-server` 1.2.0 (npm; MIT; **25,209 downloads** in 2026-12-21..27; 122,800 B unpacked, 31 files; `bin` `vanta-mcp-server` → `build/index.js`; runtime deps `@modelcontextprotocol/sdk` ^1.6.0 and `zod`; repo `VantaInc/vanta-mcp-server`, 62 stars, 0 open issues, pushed 2026-06-17, **archived**, `SECURITY.md` says do not open public issues → security@vanta.com) is **stdio-only**: one `StdioServerTransport`, and 0 hits in `build/` for any HTTP/WebSocket server or `.listen(`. It is a pure client of `https://api.vanta.com` — OAuth client-credentials token at startup, then `Authorization: Bearer` + `x-vanta-is-mcp: true` on each tool call. It refuses to start (rc 1) without credentials or when the token endpoint returns 401.

**What we ran (2026-12-29, vm linux, node v22.24.0, isolated `HOME=/tmp/c273/home`, proxies unset, cwd `/tmp/c273/package`).**

| run | observed |
|---|---|
| static: `build/` (24 `.js` files) | `createServer`/`.listen(`/`express`/`fastify`/`hono`/`Bun.serve`/`Deno.serve`/`WebSocket` → **0 hits**; `build/index.js` is `new StdioServerTransport()` + `server.connect`; `build/api.js` hard-codes `https://api.vanta.com`; `build/auth.js` reads only `VANTA_ENV_FILE` (JSON `client_id`/`client_secret`) and POSTs `grant_type=client_credentials`, scope `vanta-api.all:read`; `build/config.js` hard-codes a 14-name enable list |
| A: `node build/index.js`, no `VANTA_ENV_FILE` | rc **1**, stderr `Error: VANTA_ENV_FILE environment variable is required`; 0 sockets opened |
| B: `VANTA_ENV_FILE=/tmp/c273/creds.json` with dummy `client_id`/`client_secret` | rc **1**, stderr `Error: OAuth token request failed: 401 Unauthorized - Unauthorized` — it reached `https://api.vanta.com/oauth/token` and stopped; 0 sockets opened |
| registration only (fake `server.tool` object, `registerAllOperations`) | `Registered 14 tools from 17 operation modules successfully`; `Tools skipped because they are not enabled: 31`; enabled: tests, list_test_entities, people, documents, document_resources, integrations, integration_resources, controls, list_control_tests, list_control_documents, vulnerabilities, frameworks, list_framework_controls, risks |
| `ss -ltnpH \| wc -l` | **19 before, 19 after** both runs (no listener added) |

**Why clean (probed).** No inbound surface exists in the package to misconfigure: the server only speaks MCP over stdin/stdout and only dials out to one hard-coded HTTPS host. Credential handling fails closed: `initializeToken()` runs *before* `server.connect()`, so without a `client_id`/`client_secret` pair that Vanta accepts, the process exits rc 1 and never opens a stdio session. No token is written to disk (module variable only); a 401 mid-session triggers one refresh and retry.

**Notes, not findings.**
- Repo is **archived** (last push 2026-06-17) — a maintenance signal for anyone pinning 1.2.0, not a security issue.
- 45 tools are defined across 17 operation modules but only 14 are registered; the allow-list is hard-coded in `build/config.js`. `build/index.js:19` prints `Tools enabled via VANTA_MCP_ENABLED_TOOLS: …` yet nothing reads that variable.
- `serverInfo.version` is `"1.1.0"` while the npm package is `1.2.0`.
- `tools/list` was not reached at runtime because startup requires a live Vanta OAuth token; the 14-tool count comes from running `registerAllOperations` against a fake server object.

**Upstream.** No report: verdict clean (probed), no defect. Repo is archived; its `SECURITY.md` only accepts email to security@vanta.com.

**Evidence.** `findings/vanta-mcp-server.transport.txt`; package `/tmp/c273/package` (npm pack `@vantasdk/vanta-mcp-server@1.2.0`); `transport_surface.py` entry `@vantasdk/vanta-mcp-server` (clean, note only).