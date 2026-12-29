# `@inkdropapp/mcp-server` 1.13.0: stdio-only Inkdrop MCP bridge, 19 tools, no listening socket (739/week)

**Claim.** `@inkdropapp/mcp-server` (Inkdrop's MCP server; bin `inkdrop-mcp-server` → `dist/index.js`) is a stdio-only MCP server that speaks to the Inkdrop desktop app's local HTTP API. The package contains no HTTP server, SSE/Streamable HTTP transport, `.listen()`, socket or CORS code; `serveStdio` from `@modelcontextprotocol/server` is the only transport. Credentials come from `INKDROP_LOCAL_SERVER_URL`, `INKDROP_LOCAL_USERNAME`, `INKDROP_LOCAL_PASSWORD` and are sent only as HTTP Basic auth to that configured base URL.

**What we ran (2026-12-29, VM linux x86_64, node v24.24.0).**

| # | action | result |
|---|---|---|
| A | `node dist/index.js`, no env, stdin closed | rc 0 after 0.19 s, stdout empty, stderr `Secure MCP Inkdrop Server running on stdio` (starts with no configuration; nothing listens) |
| B | stdio session with no env | `initialize` ok (`serverInfo Inkdrop 1.13.0`, protocol 2025-06-18, capabilities `extensions`, `resources`, `tools`); `tools/list` = 19 tools, 0 with annotations, 0 with outputSchema; `tools/call list-notebooks` / `list-notes` → `isError: true`, text `Invalid URL`; `ss -ltnpH` shows no socket owned by the process |
| C | stdio with `INKDROP_LOCAL_SERVER_URL=http://127.0.0.1:7999`, `INKDROP_LOCAL_USERNAME=user`, `INKDROP_LOCAL_PASSWORD=pass` (mock upstream on 127.0.0.1:7999) | `list-notebooks` → `GET /books` 200; `list-notes` → `GET /notes?keyword=&sort=updatedAt&descending=true&limit=100` 200; `read-note {"noteId":"note:abc"}` → `GET /note:abc` 200; `search-notes {"keyword":"hello"}` → `GET /notes?keyword=hello&limit=10&highlight=true` 200; `create-note` → `POST /notes` with JSON body and `Content-Type: application/json` 201; every request carried `Authorization: Basic dXNlcjpwYXNz` (`user:pass`) plus `Inkdrop-Agent-Session` / `-Client` / `-Client-Version` / `-Workspace` headers; no listening socket |
| D | `read-book {"bookId":"book:missing"}` | mock answered 401 → `isError: true`, text `Fetch error [401] Unauthorized`, process stays up |
| E | `no_such_tool {}` / `read-book {}` (missing arg) | `-32602 Tool no_such_tool not found` / `isError: true` `Input validation error: … bookId: Invalid input: expected string, received undefined` |
| F | empty-string env values (`…URL=""`, user/pass `""`) | `initialize` ok, `list-notebooks` → `isError: true`, `Invalid URL` |
| G | URL set, username/password unset | `list-notebooks` → 200; mock log shows `Authorization: Basic dW5kZWZpbmVkOnVuZGVmaW5lZA==` (= `undefined:undefined`): missing credential env is interpolated, not rejected |
| H | stdin close | `DELETE /agent/session` sent, exit 0, stderr only the banner; no leftover processes, `ss` back to baseline |

`npm install --omit=dev --legacy-peer-deps`: `@modelcontextprotocol/server` 2.6.0 (+ `@modelcontextprotocol/core`), `@inkdropapp/protocol-utils` 1.0.1, `inkdrop-model`, `inkdrop-consts`, `ajv`, `zod` 4.6.7 — 11 top-level node_modules entries, 19,696,612 B.

**Where it comes from.**

- `dist/index.js`: only `serveStdio` from `@modelcontextprotocol/server/stdio`; `trackAgentSession(process.stdin)`; loads bundled `skills/skills/*/SKILL.md`; `serveStdio(context => buildServer(context, { skills }), { onerror })`.
- `dist/server.js`: `new McpServer({ name: "Inkdrop", version: SERVER_VERSION })`, `SERVER_VERSION` read from `package.json` (1.13.0); registers note resource and note/tag/notebook/file/introduction tools.
- `dist/client/local-server.js`: config read once at module load from `INKDROP_LOCAL_SERVER_URL`, `INKDROP_LOCAL_USERNAME`, `INKDROP_LOCAL_PASSWORD` (no validation, no other env in `dist/`); `fetchJSON`/`postJSON` use `new URL(path, baseUrl)` with `Authorization: Basic base64(user:pass)` and the `Inkdrop-Agent-*` headers; non-2xx throws `Fetch error [<status>] <statusText>`; `sendAgentSessionSignal` POSTs/DELETEs `/agent/session` with a 3 s timeout and swallows errors.
- `dist/client/agent-session.js` + `agent-identity.js`: agent headers built from MCP client info and workspace roots; values cut to 128 UTF-16 code units and percent-encoded.
- Whole-package grep for `StreamableHTTP|SSEServerTransport|createMcpHandler|listen(|0.0.0.0|transport|allowedOrigin|allowedHost|hostHeader|cors|express` over `dist/` finds no runtime hits.

**Notes.**

- No startup validation of config: with no env the server still starts and each tool call fails with `Invalid URL`; with only the URL set, Basic auth is literally `undefined:undefined` (rows F, G). Configuration observations only — no network listener exists to expose.
- 19 tools carry no `annotations` (`readOnlyHint` / `destructiveHint` absent) even though `create-note`, `update-note`, `patch-note`, `create-book`, `update-book`, `create-tag`, `update-tag`, `create-file` write to the user's database.
- The base URL accepts `http://` and Basic credentials ride along when the operator points it at a remote host; intended target is the loopback Inkdrop app API (README links the Local HTTP Server API docs).
- Upstream `inkdropapp/mcp-server` (Apache-2.0, 58 stars, 8 forks, no `SECURITY.md`, 1 open issue, pushed 2026-12-23) — nothing to report.

**Verdict.** clean (probed).

**Evidence.** `findings/inkdropapp-mcp-server.transport.txt`; probes `tmp/c310_mock_upstream.py`, `tmp/c310_stdio_probe.py`, output `tmp/c310_probe_out.txt`, tool names `tmp/c310_tool_names.txt`, mock request log `/tmp/c310/mock_upstream.log` (copied to `tmp/c310_mock_upstream.log`).