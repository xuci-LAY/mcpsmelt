# `@kickflow/mcp-server` 1.5.12: stdio-only binary, 3 generic API tools, fail-closed without a token, 0 listeners (992/week)

**Claim.** `@kickflow/mcp-server` 1.5.12 (npm; MIT; **992 downloads** in the week of 2026-12-21 to 12-27, queried 2026-12-29; repo `kickflow/kickflow-mcp-server`, 4 stars, 4 open issues, last push 2026-12-29, no SECURITY.md, Issues open) is Kickflow's official MCP server for the Kickflow API (Japanese-language UI text). The shipped binary (`dist/index.mjs`, a 15.7 MB rolldown bundle that still imports `@modelcontextprotocol/sdk` from `node_modules`) is stdio-only: `new StdioServerTransport()` is the only transport, there is no HTTP/SSE mode and no `--transport`/`--port`/host option. In a live run it opened no listener, refused to start without a token (exit 1), answered `initialize` (`2025-06-18`), listed 3 tools, and its outbound `call_api` request reached a local mock with `Authorization: Bearer <token>`. Clean (probed).

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `HOME=/tmp/c293/home`, cwd `/tmp/c293/wd`, mock upstream on 127.0.0.1:7398).**

| check | observed |
|---|---|
| package | 5 files / 75,393,708 B unpacked (tarball 4,811,996 B; `dist/index.mjs.map` is 59.6 MB of that); published 2026-12-24T02:18:48Z (first 2025-05-02, 48 versions); `bin` `@kickflow/mcp-server` → `dist/index.mjs`; engines node >=22.18.0; deps `@modelcontextprotocol/sdk 1.32.2`, `axios 1.22.0`, `zod 4.6.7` (resolved to the same versions); npm provenance attestation (SLSA) present |
| static transport (`dist/index.mjs`, 184,632 lines) | `import { StdioServerTransport }` (line 2) and `const transport = new StdioServerTransport()` (line 184623) are the only transport code; no `StreamableHTTPServerTransport`/`SSEServerTransport`, no `.listen(`, no `http.createServer`/`express`/`hono`/`fastify`, no `cors`/`allowedOrigins`/`allowedHosts`, no `0.0.0.0`, no `--transport`/`--port` flags; `createServer()` at line 184561 just wraps `McpServer` and registers 3 tools; no `writeFile`/`mkdir`/`homedir` calls |
| token handling | CLI `--kickflow-access-token=<token>` wins over env `KICKFLOW_ACCESS_TOKEN`; missing token → exit 1 with a Japanese error on stderr, nothing on stdout; outbound base URL `KICKFLOW_API_BASE_URL` (default `https://api.kickflow.com`), header name `KICKFLOW_ACCESS_TOKEN_HEADER` (default `Authorization`), extra headers from `KICKFLOW_API_HEADERS` (JSON object) |
| no token | `node dist/index.mjs` → rc 1, stderr `エラー: Kickflow アクセストークンが必要です ...` (fail-closed); `--help` → rc 0, 15 lines of usage on stdout |
| `ss -ltnpH` while running | the server pid owns no listening socket (19 baseline listeners + the 127.0.0.1:7398 mock = 20 before and during the run) |
| `initialize` (stdio, newline JSON-RPC, env token) | `protocolVersion` `2025-06-18`; `serverInfo` `kickflow` `1.5.12` |
| `tools/list` | **3** tools: `discover_apis` (no arguments), `get_api_info(operationId)`, `call_api(operationId, pathParams, queryParams, requestBody)`; descriptions are Japanese, 81 / 78 / 131 chars; **no annotations** (`readOnlyHint`/`destructiveHint` absent on all 3) |
| `tools/call discover_apis` | local, no network: 2,523 chars, 96 operations (first line `listCategories: カテゴリの一覧を取得`) |
| `tools/call get_api_info listCategories` | local: 744 chars of JSON Schema (queryParams `page`, `perPage`, ...) |
| `tools/call call_api listCategories` | mock at `127.0.0.1:7398` received `GET /v1/categories?page=1&perPage=25` with `Authorization: Bearer kf-PROBE-TOKEN-123` (env token) and `Content-Type: application/json`; mock JSON response was returned as tool text with `isError` unset |
| CLI token | without env token, `--kickflow-access-token=kf-CLI-ARG-456`: `initialize` ok, `call_api` → mock saw `Authorization: Bearer kf-CLI-ARG-456` |
| unknown `operationId` | normal tool text `不明なoperationId: noSuchOperationXYZ / discover_apisツールで利用可能なAPIを確認してください。` (`isError` not set) |
| filesystem / exit | nothing written to cwd or `HOME`; stderr 1 line (`Kickflow MCP Server running on stdio`); SIGTERM → exit by signal, no socket left behind |

**Notes.**
- No HTTP/SSE transport ships in the package, so there is no listen address, inbound auth, Host/Origin check or CORS surface to audit. Nothing to report upstream; the repo has no SECURITY.md and there is nothing to report.
- Outbound only: the process talks to `KICKFLOW_API_BASE_URL` over HTTPS with the operator's token. `KICKFLOW_API_HEADERS` lets the operator add arbitrary headers, but the token header is set after them.
- Repo `main` (`src/index.ts`, 75 lines) matches npm 1.5.12: same `StdioServerTransport`, same token check; recent commits are lock-file maintenance (last push 2026-12-29T04:27:10Z, `chore(deps): lock file maintenance (#545)`).
- Non-transport observations (not findings): none of the 3 tools declares annotations, and `call_api` is a generic pass-through that can reach write operations with the operator's token; the token may also be passed as `--kickflow-access-token=`, which is visible in the process list. Both are standard for a local stdio client that the MCP host already trusts.
- Not exercised: the real Kickflow API (`https://api.kickflow.com`), a real token, and write operations through `call_api` (the mock only answered a GET).
- Clean (probed) in the mcpsmelt sense: no check in `probes.py` fired; it is not a security certification.

**Evidence.** `findings/kickflow-mcp-server.transport.txt`; tarball unpacked and `npm install --omit=dev --legacy-peer-deps` under `/tmp/c293/package`; probe scripts `/home/user/Doubao/chats/38461482884207106/tmp/c293_probe.py` and `/tmp/c293/probe2.py`, outputs `/tmp/c293/probe_out.txt` and `/tmp/c293/probe2_out.txt` (copies under `tmp/`); mock `/tmp/c293/mock_upstream.py`, request log `/tmp/c293/mock.log` (copy `tmp/c293_mock.log`).
