# `@paperclipai/mcp-server` 2026.1221.0: stdio-only Paperclip MCP wrapper, fails closed without API URL and API key (67,024/week)

**Claim.** `@paperclipai/mcp-server` (Paperclip's MCP server; bin `paperclip-mcp-server` → `dist/stdio.js`) is a thin stdio wrapper over the Paperclip REST API. One transport only: MCP stdio over stdin/stdout (`StdioServerTransport`). No HTTP, SSE, socket or port code exists in the package. At startup it refuses to run without `PAPERCLIP_API_URL` and `PAPERCLIP_API_KEY` (`Missing PAPERCLIP_API_URL` / `Missing PAPERCLIP_API_KEY`, exit 1). The API key is only sent as `Authorization: Bearer <key>` to the configured API base URL (with `/api` appended). The two runtime connection tools (`connections_search`, `connection_request`) refuse to run unless their endpoint and token env vars are present.

**What we ran (2026-12-29, VM linux x86_64, node v24.24.0).**

| # | action | result |
|---|---|---|
| A | `node dist/stdio.js` with no env / URL only / key only | stderr `Failed to start Paperclip MCP server: Error: Missing PAPERCLIP_API_URL` (or `…PAPERCLIP_API_KEY`), exit 1, nothing on stdout |
| B | stdio, `PAPERCLIP_API_URL=http://127.0.0.1:7999`, `PAPERCLIP_API_KEY=fake-paperclip-key`, `PAPERCLIP_COMPANY_ID=1111…`, `PAPERCLIP_AGENT_ID=2222…`, `PAPERCLIP_RUN_ID=run-abc-123` (mock upstream on 127.0.0.1:7999) | `initialize` ok (`serverInfo paperclip 0.1.0`, protocol 2025-06-18, capabilities `tools`); `tools/list` = 44 tools, 0 with annotations, 0 with outputSchema; `ss -ltnpH` shows no listening socket owned by the server |
| C | `tools/call paperclipMe {}` | mock log `GET /api/agents/me` with `Authorization: Bearer fake-paperclip-key`; result text is the pretty-printed JSON actor, no `isError` |
| D | `tools/call paperclipListIssues {}` / `paperclipGetIssue {"issueId":"PAP-1"}` | mock answered 401; result text `{"error":"GET /companies/1111…/issues failed with 401: Invalid API key","status":401,"method":"GET","path":"…","body":{"error":"Invalid API key"}}`, no `isError`, process stays up |
| E | `tools/call connections_search {"query":"slack"}` without runtime env | result text `{"error":"Connection intent tools are available only inside an active Paperclip heartbeat run"}`; no outbound request |
| F | `tools/call no_such_tool {}` / `paperclipGetIssue {}` (missing arg) | `isError: true`, `MCP error -32602: Tool no_such_tool not found` / `-32602 Input validation error: … expected string, received undefined at issueId` |
| G | `tools/call paperclipApiRequest {"method":"POST","path":"../admin","jsonBody":"{}"}` | rejected in-process: result text `{"error":"path must start with / and be relative to /api, and must not contain '..'"}`, no outbound request |
| H | `paperclipApiRequest {"method":"POST","path":"/issues","jsonBody":"{…}"}` with run env | mock log `POST /api/issues` with `Authorization: Bearer fake-paperclip-key`, `X-Paperclip-Run-Id: run-abc-123`, `Content-Type: application/json`; 401 came back as result text, no `isError` |
| I | second run, URL with trailing slash, no company/agent/run env | `paperclipListIssues` → `{"error":"companyId is required because PAPERCLIP_COMPANY_ID is not set"}`; `paperclipCheckoutIssue` → `{"error":"agentId is required because PAPERCLIP_AGENT_ID is not set"}`; `paperclipMe` still ok; exit 0 on stdin close, stderr empty |
| J | `paperclipApiRequest {"method":"GET","path":"/%2e%2e/admin"}` | mock log `GET /admin` with Bearer: WHATWG URL normalizes percent-encoded dot segments, so the literal `..` check is bypassed and the request lands one level above `/api` on the same configured host; `//x/y` → `GET /x/y` on the same host (no host change) |

`npm install --omit=dev --legacy-peer-deps`: `@modelcontextprotocol/sdk` 1.32.3, `@paperclipai/shared` 2026.1221.0 (1,973 files, 15 MB), `zod` 4.x — 96 top-level node_modules entries, 53,124,327 B.

**Where it comes from.**

- `dist/index.js`: imports `McpServer` and `StdioServerTransport` only; `runServer()` does `server.connect(new StdioServerTransport())`; `serverInfo` version is hard-coded `"0.1.0"` (package version is `2026.1221.0`).
- `dist/config.js`: `readConfigFromEnv` requires non-empty `PAPERCLIP_API_URL` and `PAPERCLIP_API_KEY`, else throws; optional `PAPERCLIP_COMPANY_ID`, `PAPERCLIP_AGENT_ID`, `PAPERCLIP_RUN_ID`; `normalizeApiUrl` strips trailing slashes and appends `/api`.
- `dist/client.js`: `requestJson` builds `new URL(path.slice(1), apiUrl + "/")`, sends `Authorization: Bearer <apiKey>` + `Accept: application/json`, adds `X-Paperclip-Run-Id` on non-GET/HEAD methods; non-2xx throws `PaperclipApiError`; `buildErrorMessage` only includes `body.error`.
- `dist/format.js`: both success and error paths return plain `content: [{type:"text", …}]` — `formatErrorResponse` never sets `isError: true`.
- `dist/tools.js`: 44 `makeTool(...)` definitions; `callRuntimeConnectionTool` posts to `process.env[PAPERCLIP_RUNTIME_TOOLS_CONNECTIONS_SEARCH_URL | …CONNECTION_REQUEST_URL]` with `PAPERCLIP_RUNTIME_TOOLS_TOKEN`, refusing when either is missing.
- Whole-package grep for `StreamableHTTPServerTransport|SSEServerTransport|createMcpHandler|.listen(|0.0.0.0|allowedOrigins|allowedHosts|cors|express` hits nothing in runtime code; only `StdioServerTransport` (index.js) and two `fetch(` calls (client.js:76, tools.js:31).
- `dist/tools.test.js` (15,265 B) is shipped in the tarball; it uses dummy `apiKey: "token-123"` and is not imported at runtime.

**Notes.**

- 44 tools carry no `annotations` (`readOnlyHint` / `destructiveHint` absent) even though `paperclipApiRequest` can issue any method and ~16 others are writes; clients that gate writes on hints get no signal.
- API and argument errors come back as normal result text with no `isError: true`; unknown tool and missing arguments are `-32602` with `isError: true`. Protocol observations only.
- `paperclipApiRequest` blocks literal `..` but `/%2e%2e/<path>` is resolved by WHATWG URL to `<origin>/<path>` (row J) — same configured host, same Bearer, not a host change; flagged as an input-validation observation, not a transport exposure.
- Tarball ships `dist/tools.test.js`, `.d.ts` and `.map` files (31 files, 98,640 B unpacked) — cosmetic packaging remark.
- `PAPERCLIP_API_URL` accepts `http://` (README example itself uses `http://localhost:3100`); plaintext only when the operator points it at a non-TLS host.
- Upstream `paperclipai/paperclip` (MIT, 125,152 stars, 20,857 forks, 6,742 open issues, pushed 2026-12-29; `SECURITY.md` asks for GitHub private vulnerability reports, no public issues) — nothing to report.

**Verdict.** clean (probed).

**Evidence.** `findings/paperclipai-mcp-server.transport.txt`; probes `tmp/c309_mock_upstream.py`, `tmp/c309_stdio_probe.py`, output `tmp/c309_probe_out.txt`, mock request log `/tmp/c309/mock_upstream.log` (copied to `tmp/c309_mock_upstream.log`) and `/tmp/c309/mock_upstream2.log` (copied to `tmp/c309_mock_upstream2.log`).
