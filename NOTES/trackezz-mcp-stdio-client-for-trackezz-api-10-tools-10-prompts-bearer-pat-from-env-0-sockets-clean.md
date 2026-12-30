# `@trackezz/mcp` 0.1.1: stdio client for the user's TrackEzz API — 10 tools, 10 prompts, PAT from env, outbound only to configured base URL — 0 listening sockets — clean (17/week)

**Claim.** `@trackezz/mcp` 0.1.1 (bin `trackezz-mcp` → `dist/index.js`, plus `trackezz-install-cursor-commands` → `dist/install-commands.js`; MIT, 20 files, 28,687 B unpacked) is a stdio-only MCP server that forwards workspace/issue operations (10 tools, 10 prompts) to a TrackEzz instance at `TRACKEZZ_API_URL` with `Authorization: Bearer $TRACKEZZ_API_TOKEN` (a `tezz_pat_…` personal access token).

**What we ran (2026-12-31, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install --registry=https://registry.npmjs.org` in `tmp/c366/proj`, SDK resolves to 1.32.3, zod 4.6.7).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c366_npm.json`, `tmp/c366/package/`) | 20 files, 28,687 B unpacked, shasum `2cb76184…`, tarball sha256 `388188d3…`; 2 versions (`0.1.0` 2026-06-24T09:52:50Z, `0.1.1` 2026-06-26T10:32:34Z); MIT; maintainer `sunnymodi`; repository `sunnymodi29/trackezz-project-management-app` public, not archived, `has_issues = true`, no SECURITY.md; deps `@modelcontextprotocol/sdk` ^1.25.0, `zod` ^4.4.3; api.npmjs.org 2026-12-23..29 = **17/week** (2/1/4/0/2/1/7) |
| B | full source read (`dist/index.js` 204 lines, `dist/client.js` 59, `dist/prompts.js` 160, `dist/install-commands.js` 25; README 151 lines) | `index.js` imports `McpServer` + `StdioServerTransport` only; `client.js` only calls `fetch(`${baseUrl}${path}`)` with the bearer header; 0 hits for `.listen(`, `createServer`, `express`, `hono`, telemetry/analytics/sentry/posthog, other hosts; no hardcoded URL — base URL comes from env; `TRACKEZZ_API_URL` / `TRACKEZZ_API_TOKEN` required, missing → stderr + exit 1; serverInfo `trackezz` 0.1.1 matches package; 10 tools, 10 prompts |
| C | start without env / with URL only (`tmp/c366/probe_stdio.py`) | exit 1 `Missing required environment variable: TRACKEZZ_API_URL` / `… TRACKEZZ_API_TOKEN`; no sockets opened |
| D | stdio probe against a local fake HTTP API (`127.0.0.1:<port>`, base URL given with trailing `/`; `tmp/c366/probe_out.txt`) | `initialize` → protocol 2025-06-18, caps `{tools:{listChanged:true}, prompts:{listChanged:true}}`, serverInfo `trackezz` 0.1.1; `tools/list` → **10 tools**; `prompts/list` → **10 prompts**; all 10 tools called: GET `/api/v1/projects`, `/api/v1/bootstrap`, `/api/v1/issues/i-1`, `/api/ai/*` POSTs and issue POST/PATCH all succeeded, `projectKey` `A/B C` path-encoded as `A%2FB%20C`; `create_issue` defaults filled (`type:"task"`, `priority:"medium"`); `update_issue` PATCH body only `{status:"done"}`; `prompts/get tezz-issues` returns prompt text with the project key |
| E | error paths | API 403 `{"error":"forbidden"}` → `isError:true` text `forbidden`; non-JSON 500 → `isError:true` `HTTP 500`; missing `projectKey` → `isError:true` `MCP error -32602: Input validation error…`; unknown tool `no_such_tool` → `isError:true` `MCP error -32602: Tool no_such_tool not found` |
| F | listening surface (`ss -ltnpH` during probe → `tmp/c366/ss_during.txt`) | 20 lines = 19-line VM baseline + the probe's own fake HTTP server; **0 sockets from the MCP server** |
| G | outbound spy (`NODE_OPTIONS=--require tmp/c361/netspy.cjs`, hooks `http/https.request` + global `fetch`, log `tmp/c366/netspy.log`) | **12 `fetch` total**, all to `127.0.0.1:<port>` (the configured base URL only), payloads are just the tool arguments; no telemetry host, token only in the `Authorization` header |

**Where it comes from.**

- `dist/index.js` `main()`: `requireEnv("TRACKEZZ_API_URL")`, `requireEnv("TRACKEZZ_API_TOKEN")` → `new TrackEzzClient(baseUrl, token)` → `runStdioMcpServer(client)` → `new StdioServerTransport()`; `McpServer({name:"trackezz", version:"0.1.1"})`.
- `dist/index.js` tools: `list_projects` GET `/api/v1/projects`; `get_workspace` GET `/api/v1/bootstrap`; `list_issues` GET `/api/v1/projects/{encodeURIComponent(projectKey)}/issues`; `get_issue` GET `/api/v1/issues/{id}`; `create_issue` POST `/api/v1/projects/{key}/issues`; `update_issue` PATCH `/api/v1/issues/{id}`; `triage_issue` POST `/api/ai/triage`; `find_similar_issues` POST `/api/ai/similar-issues`; `summarize_issue_comments` / `draft_issue_comment_reply` POST `/api/ai/issue-comments` with `mode`.
- `dist/client.js` `TrackEzzClient`: `url(path)` strips one trailing `/` from base and joins; `headers()` sends `Authorization: Bearer <token>`, `Accept` + `Content-Type: application/json`; `parse()` expects `{data: …}` and throws `TrackEzzApiError(json.error ?? "HTTP <status>")` on non-2xx; thrown errors surface as MCP `isError: true` results.
- `dist/install-commands.js`: separate CLI bin that copies `cursor-commands/tezz-*.md` (10 files) to `~/.cursor/commands` (or `./.cursor/commands` with `--project`) with `force: true`; does not run as part of the MCP server.
- `dist/prompts.js`: 10 static prompt templates (`tezz-*`) that instruct the model to call the tools; no network.

**Notes.**

- (1) Clean, not a finding: stdio-only client — 0 listening sockets, no HTTP surface, no telemetry; every request goes only to the user-configured `TRACKEZZ_API_URL` with the user's PAT in the `Authorization` header; unknown tool and bad input return `MCP error -32602` with `isError: true`.
- (2) Observations: (a) `TRACKEZZ_API_URL` is accepted as any `http://` or `https://` string — a plain-HTTP remote URL would send the PAT in cleartext (user's choice; localhost dev default is ordinary); (b) README's own setup mentions a repo-only `npm run db:migrate` step that npm-only users cannot run, and the "Publish to npm" section is developer docs shipped in the public README; (c) the second bin `trackezz-install-cursor-commands` overwrites same-named `tezz-*.md` files in `~/.cursor/commands` with `force: true` (intended by its name); (d) the API contract (`{data}` envelope, error field) is server-side and was only exercised against a fake API.
- (3) Not reported: clean, nothing to file (repo `sunnymodi29/trackezz-project-management-app` is public with issues enabled and no SECURITY.md).
- (4) Not exercised: a real TrackEzz instance and real PAT; `trackezz-install-cursor-commands`.

**Verdict: clean (probed).** Stdio-only TrackEzz API client: 10 tools + 10 prompts, PAT from env, requests only to configured base URL, unknown tool → `-32602` / `isError: true`, 0 listening sockets, no telemetry.

**Evidence.** `findings/trackezz-mcp.stdio.txt`; probe `tmp/c366/probe_stdio.py` → `tmp/c366/probe_out.txt`; spy `tmp/c366/netspy.log`; `tmp/c366/ss_during.txt`; registry `tmp/c366_npm.json`; repo meta `tmp/c366_repo.json`; package snapshot `tmp/c366/package/`. Not in `transport_surface.py` (no socket).
