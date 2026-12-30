# `@tickernelz/wardmote-mcp-server` 2026.1230.3: stdio-only MCP client over the Wardmote REST API — 68 core / 491 full tools, 0 listening sockets, HTTP endpoint `/api/mcp/wardmote` only in the private server repo — clean (7,901/week)

**Claim.** `@tickernelz/wardmote-mcp-server` 2026.1230.3 (bin `wardmote-mcp-server` → `dist/stdio.js`) is a thin stdio MCP wrapper around a remote Wardmote REST API: `dist/index.js` imports only `StdioServerTransport`, `dist/client.js` only calls `fetch()` on `WARDMOTE_API_URL`, and no non-test file in `dist/` contains `.listen(`, `createServer`, `StreamableHTTP`, `SSEServerTransport` or a `hono` import. The README documents a server-hosted `POST /api/mcp/wardmote` endpoint (Bearer + `X-Wardmote-Run-Id`), but that code lives in the `tickernelz/wardmote` server repo, which answers 404 to the GitHub API (private or absent), and is not in the npm package.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm i @tickernelz/wardmote-mcp-server@2026.1230.3 --registry=https://registry.npmjs.org` into `/tmp/c355`, 96 top-level entries in `node_modules`, 0 vulnerabilities; env `PATH`, `HOME=/tmp/c355`, `WARDMOTE_API_URL=http://127.0.0.1:9` (closed port), `WARDMOTE_API_KEY=probe-key`).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c355/src/package/`) | 54 files, 1,515,682 B unpacked, shasum `17a696ef…`, tarball sha256 `3db68a54…`; 162 versions (created 2026-11-08, **27 published in the last 7 days**), latest 2026-12-30T12:13:47Z; MIT; node >=24.11.0; deps `zod ^4.4.3`, `@modelcontextprotocol/sdk ^1.31.0`, `@tickernelz/wardmote-shared 2026.1230.3`; no install/postinstall scripts; 11 `*.test.js` files ship in `dist/` |
| B | static grep of `dist/*.js` excluding tests (`tmp/c355/src/package/dist/`) | `hono` 0, `.listen(` 0, `createServer` 0, `Bun.serve` 0, `StreamableHTTP` 0, `SSEServerTransport` 0; `StdioServerTransport` 1 (`dist/index.js`); the `hono` hits in the scan come from `@modelcontextprotocol/sdk` 1.32.3 pulling `hono` 4.13.28 + `@hono/node-server` 2.2.0 |
| C | stdio probe, default toolset (`tmp/c355/probe_stdio.py`, output `tmp/c355/probe_out.txt`) | `initialize` → protocol 2025-06-18, caps `tools.listChanged`, serverInfo `{"name":"wardmote","version":"0.1.0"}` (hardcoded, not the package version), instructions = shared tool notes; `tools/list` → **68 tools**, 52,116 B JSON; `tools/call no_such_tool` → `isError: true`, text `MCP error -32602: Tool no_such_tool not found`; `wardmoteMe` with closed API port → `isError: true` `{"error":"fetch failed"}`; `wardmoteListIssues` without `WARDMOTE_COMPANY_ID` → `isError: true` `companyId is required…`; `resources/list` → -32601 |
| D | listening surface | `ss -ltnpH` while running: 19 lines total, **0 owned by node**; VM-wide 19 → 19; stderr empty; exit 0 |
| E | `WARDMOTE_MCP_TOOLSETS=full` | `tools/list` → **491 tools**, 238,374 B JSON; same initialize/serverInfo and same `isError` paths; 0 listening sockets |
| F | README (in tarball; registry README is empty) | describes the package as a thin MCP wrapper over the REST API; `POST /api/mcp/wardmote` server-hosted endpoint: stateless streamable HTTP, `Authorization: Bearer <run agent key>` + `X-Wardmote-Run-Id`, agent actors only (board → 403, missing credential → 401), GET/DELETE 405, companyId/agentId from the authenticated agent; README says 61 core tools / ~33 KB — probe measured 68 / 52,116 B |
| G | GitHub repo check | `GET /repos/tickernelz/wardmote` → **404**; no SECURITY.md, tree or issues reachable → nothing to report against per rule (repo 404); the HTTP endpoint could not be source-reviewed |

**Where it comes from.**

- `dist/index.js` (1,765 B, minified): `new McpServer({name:"wardmote",version:"0.1.0"},{instructions: sharedToolNotes().join(" ")})`; `connect(new StdioServerTransport)`; at startup `resolveManagementAuthority()` calls `GET /agents/me` and swallows any error, falling back to `WARDMOTE_AGENT_ROLE` (`ceo`/`board` are management roles).
- `dist/config.js`: `readConfigFromEnv()` throws `Missing WARDMOTE_API_URL` / `Missing WARDMOTE_API_KEY`; `normalizeApiUrl` strips trailing slashes and appends `/api`; toolset parsing (`core` default, `full` superset, deprecated `all`/`extended` → `full` with a one-time stderr warning, `openwa` optional).
- `dist/client.js`: `requestJson(method, path, {body})` → `fetch(apiUrl + path, {Authorization: Bearer <WARDMOTE_API_KEY>, Accept: application/json, Content-Type on body, X-Wardmote-Run-Id on write methods})`; non-2xx → `WardmoteApiError` with `status/method/path/body`; no other network target.
- `dist/tools.js`, `dist/generated-tools.js`, `dist/catalog.js`, `dist/tool-overrides.js`, `dist/generated/api-tools.json`: curated tools + generated tools from the server's OpenAPI registry (441 for an agent, 716 for company authority per README); `wardmoteApiRequest` limited to `/api` paths.
- `package.json`: bin `wardmote-mcp-server` → `dist/stdio.js` (148 B: `runServer().catch(...)`, exit 1 on failure); scripts only test/build/clean/typecheck.

**Notes.**

- (1) Clean, not a finding: published artifact is stdio-only, no inbound socket, no HTTP server code, no credential persistence (key from env, sent only as `Authorization` to `WARDMOTE_API_URL`); unknown tool → `isError: true` with -32602 text; argument and API errors → `isError: true`.
- (2) Observations: `serverInfo.version` is hardcoded `0.1.0`; README count/size (61 tools, ~33 KB) is stale vs probe (68, 52,116 B); 11 test files ship in `dist/`; release cadence 162 versions in ~7 weeks; the README's `POST /api/mcp/wardmote` is in the private server repo (404) and unreviewable.
- (3) No report filed: the package has no defect to report (clean), repo `tickernelz/wardmote` is 404, and the HTTP endpoint is not in the published artifact.
- (4) Not exercised: any real Wardmote API call (no account/key), the server-hosted endpoint, `openwa` toolset, board-authority path.

**Verdict: clean (probed).** Stdio-only REST client, 68 core / 491 full tools, 0 listening sockets, no inbound surface, unknown tool → `isError: true` -32602.

**Evidence.** `findings/wardmote-mcp-server.stdio.txt`; probe `tmp/c355/probe_stdio.py`, `tmp/c355/probe_out.txt`; registry `tmp/c355_npm.json`; repo `tmp/c355_gh_repo.json` (404); package snapshot `tmp/c355/src/package/`; install `/tmp/c355`. Not in `transport_surface.py` (no socket).
