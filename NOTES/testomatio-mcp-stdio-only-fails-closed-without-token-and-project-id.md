# `@testomatio/mcp` 3.6.0: stdio-only Testomat.io MCP server, fails closed without token and project ID (2,193/week)

**Claim.** `@testomatio/mcp` (Testomat.io's official MCP server for Testomat.io Public API v2) has one transport: MCP stdio over stdin/stdout (`StdioServerTransport` from `@modelcontextprotocol/sdk`). No HTTP, SSE, socket or port code exists in the published package. At startup it refuses to run without a project token and a project ID (`ConfigurationError`, exit 1), so it cannot come up unauthenticated. The token is only sent upstream as `Authorization: Bearer <token>` to the configured base URL (default `https://app.testomat.io`).

**What we ran (2026-12-29, VM linux x86_64, node v24.24.0).**

| # | action | result |
|---|---|---|
| A | `node index.js` with no token / token but no project ID / `--tools nope` | each prints `Configuration error: …` and exits 1 before any transport is created |
| B | stdio, `TESTOMATIO_PROJECT_TOKEN=fake-token-123`, `TESTOMATIO_PROJECT_ID=proj-42`, `TESTOMATIO_BASE_URL=http://127.0.0.1:7999` (mock upstream answering 401) | `initialize` ok (`serverInfo testomatio-mcp-server 3.6.0`, protocol 2025-06-18); `tools/list` = 18 tools; `ss -ltnpH` shows no listening socket owned by the server |
| C | `tools/call project_info {}` | result text `{"error":"Request failed with status 401","status":401,"url":"http://127.0.0.1:7999/api/v2/proj-42/info","details":{"error":"Invalid token"}}`; process stays up |
| D | mock upstream request log | `GET /api/v2/proj-42/info` with `Authorization: Bearer fake-token-123`; `tests` `list` → `GET /api/v2/proj-42/tests?slim=true` with the same Bearer; `tags` `search x` → `GET /api/v2/flag-proj/tags/x` with `Bearer flag-token-overrides-env` (CLI flag wins over env) |
| E | `tools/call system_ping {}` | local reply `{"status":"ok","projectId":"proj-42","baseUrl":"http://127.0.0.1:7999","apiVersion":"v2"}`, no upstream call |
| F | `tools/call no_such_tool {}` | JSON-RPC error `-32603 Tool "no_such_tool" is not registered in this MCP server` |
| G | `tools/call tests {"command":"delete","id":"t-1"}` | result text `{"error":"Missing required argument: test_id"}`, process stays up |
| H | `--tools read --token … --project …` | `tools/list` = 14 tools (no `steps`, `snippets`, `labels`, `rungroups`); calling `steps` → `-32603 … is not registered` |
| I | stderr while running | only `[info] Tool call { toolName: '…' }` lines — no arguments, no token; stdin close → exit 0 |

`npm install --omit=dev --legacy-peer-deps`: `@modelcontextprotocol/sdk` 1.32.3, `commander` 12, `dotenv` 17 (96 packages, 18.7 MB).

**Where it comes from.**

- `src/mcp/server.js`: imports only `StdioServerTransport`; `run()` does `this.connect(new StdioServerTransport())`. Grep of the whole package for `StreamableHTTPServerTransport|SSEServerTransport|createMcpHandler|.listen(|0.0.0.0|--transport|--port|allowedOrigins|allowedHosts|cors|express|enableJsonResponse` hits only a TQL help string.
- `src/config/load-config.js`: `token` = `--token` || `TESTOMATIO_PROJECT_TOKEN` || `TESTOMATIO_API_TOKEN`; `projectId` = `--project` || `TESTOMATIO_PROJECT_ID`; missing → `ConfigurationError`; `--tools` / `TESTOMATIO_TOOLS` must be `full` (default, 18 tools), `core` (14) or `read` (14), otherwise `ConfigurationError`.
- `src/cli/main.js`: catches `ConfigurationError` → `console.error("Configuration error: …")` + `process.exit(1)`; the only CLI flags are `--token`, `--project`, `--base-url`, `--host`, `--tools`.
- `src/config/constants.js`: `DEFAULT_BASE_URL = "https://app.testomat.io"`; `--host` expands to `https://<host>`, `--base-url` / `TESTOMATIO_BASE_URL` wins.
- `src/api/http-client.js`: `fetch(url, {headers: {Accept: 'application/json', Authorization: 'Bearer ' + token, ...}})`; errors throw `ApiError` with status + URL (token not included).
- `src/core/logger.js`: all logs go to `console.error` (stderr) at level `LOG_LEVEL` (default `info`).
- Tools (18): `system_ping`, `tql_help`, `project_info`, `tests`, `suites`, `runs`, `testruns`, `rungroups`, `steps`, `snippets`, `labels`, `tags`, `milestones`, `issues`, `plans`, `requirements`, `branches`, `approvals` — one CLI-style tool per entity with a `command` enum (`list`/`get`/`create`/`update`/`delete` plus entity-specific commands).

**Notes.**

- No tool `annotations` at all (`readOnlyHint` / `destructiveHint` absent), even though write commands such as `delete` and `bulk_upsert` are exposed alongside reads — clients that rely on hints to gate writes get no signal.
- Upstream/argument errors come back as a normal tool result text with no `isError: true` (MCP spec expects tool execution errors to be flagged), and an unknown tool name returns JSON-RPC `-32603` instead of `-32602`. Neither is a transport exposure; recorded as protocol observations only.
- `dotenv` is declared in `dependencies` but never imported in `src/` — no `.env` file is read automatically.
- `--base-url http://…` is accepted: a user who points it at a plain-HTTP host sends the project token in cleartext and to that host. Default is HTTPS `https://app.testomat.io`; this is explicit operator configuration, not a default exposure.
- Local file reads exist only in the upload commands (`attachments_upload`, requirements file upload): `fs.readFile(path.resolve(filePath))` on the path the caller passes — inherent to a file-upload tool, not a network surface.
- Upstream `testomatio/mcp` (package MIT; GitHub reports no license file, 9 stars, 5 forks, not archived, Issues enabled, pushed 2026-12-28; no SECURITY.md) — nothing to report.

**Verdict.** clean (probed).

**Evidence.** `findings/testomatio-mcp.transport.txt`; probes `tmp/c308_mock_upstream.py`, `tmp/c308_stdio_probe.py`, output `tmp/c308_probe_out.txt`, mock request log `/tmp/c308/mock_upstream.log` (copied to `tmp/c308_mock_upstream.log`).