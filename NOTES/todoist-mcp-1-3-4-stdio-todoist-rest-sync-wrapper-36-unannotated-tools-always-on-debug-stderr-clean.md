# todoist-mcp 1.3.4 — stdio-only Todoist REST/Sync wrapper, fail-closed without API_KEY, 36 unannotated tools, always-on debug logging to stderr (clean, probed)

**Verdict:** clean (probed) — probed on Node 22.24.0 (Linux). No defect found: pure stdio, no listener; exits 1 without `API_KEY`; the token only goes into `Authorization: Bearer` against the fixed `https://api.todoist.com/api/v1`; the path-traversal guard added in upstream PR #19 (`^[a-zA-Z0-9_-]+$` allow-list, then `encodeURIComponent`) rejects every traversal attempt before any request is sent; query strings go through `URLSearchParams`. No issue filed.

## What it is

- npm `todoist-mcp` 1.3.4 — "Todoist MCP Server". MIT; ESM; bin `todoist-mcp` → `dist/index.js`; engines node >=18; deps `@modelcontextprotocol/sdk` ^1.1.1, `uuid` ^9.0.1, `zod` ^3.0.0. 14 versions since 2025-03-29T16:41:03Z; 1.3.4 published 2026-04-12T09:34:23Z (gitHead `c75898e4…`); 39 files, 61,045 B unpacked (dist/index.js 841 B, dist/clients.js 393 B, dist/utils/helpers.js 297 B, dist/utils/TodoistClient.js 4,120 B, dist/utils/handlers.js 15,795 B, dist/tools/tasks.js 9,539 B, dist/tools/sync.js 1,220 B orphan, README 5,800 B); tarball 15,520 B, sha1 `2cdee08f6fb0a990ab4d8b78e3e2352f6e192c34` = `dist.shasum`, sha256 `cfcb11558e9621bbb240eb8fc133631f3baac9b68a6ad56c76af6485e24756ec`. Weekly downloads 2026-12-25..31 = **535** (89/59/108/78/50/69/82; dl_top old snapshot 515).
- Repo `stanislavlysenko0912/todoist-mcp-server`: public, 62 stars, 16 forks, `main`, MIT, has_issues true, not archived, created 2025-03-29T16:13:53Z, pushed 2026-06-30T05:18:24Z, tree 34 entries; no `SECURITY.md` (root or `.github/`), **PVR enabled=true**; `issues?state=all` 53 (10 open: feature-request issue #9 "Read Resources" + 9 dependabot PRs; 7 closed issues incl. #34 filter parameter, #41 priority numbering; PR #19 "Fix critical path traversal vulnerability" merged 2025-07-13).

## Transport surface

- **stdio only**: `new McpServer({name:"todoist-mcp", version})` over `StdioServerTransport` (`dist/clients.js`, `dist/index.js`). No `listen`/`createServer`/`express`/WebSocket/SSE/Streamable HTTP anywhere in `dist/`; no inbound sockets.
- **Fail closed**: `dist/index.js` exits 1 when `API_KEY` is unset/empty, after one stderr line `[DEBUG …] Missing required configuration: API_KEY`. Observed with `env -i API_KEY=` — stdout 0 B, stderr 73 B, exit 1; an SDK client sees `MCP error -32000: Connection closed`.
- **Credential**: `process.env.API_KEY` is the only env var read (`dist/utils/helpers.js`). It is sent only as `Authorization: Bearer <API_KEY>` on requests to the hard-coded base `https://api.todoist.com/api/v1` (`dist/utils/TodoistClient.js`); `Accept: application/json`, `X-Request-Id: <uuid>`, `Content-Type: application/json` on POST. No user-controlled host, URL or header.
- **Path / query handling** (`dist/utils/handlers.js`): `validatePathParameter` rejects anything not matching `^[a-zA-Z0-9_-]+$` (so `/`, `\`, `..` never pass) and then `encodeURIComponent`s it. It is applied to `{id}` placeholders in `createApiHandler`, to `itemId` in `createBatchApiHandler`, and to task/project ids in `createSyncApiHandler`. GET query parameters are built with `URLSearchParams`; POST/SYNC bodies are `JSON.stringify` of zod-validated args. No fs access, no `child_process`, no `eval`.
- **stdout purity**: `log()` writes to stderr only (`process.stderr.write`), tool errors use `console.error`; there is no `console.log`. stdout carries JSON-RPC frames only.

## Tools (live, via SDK client)

- `tools/list` → **36 tools**, **0/36 carry annotations or a title**.
- 10 single-call tools: `get_comments_list` {project_id, task_id}, `get_labels_list` {}, `get_shared_labels` {}, `get_projects_list` {}, `get_collaborators` {id}, `get_sections_list` {project_id}, `get_tasks_list` {project_id, section_id, label, ids, cursor, limit}, `get_tasks_by_filter` {query, cursor, limit}, `get_completed_tasks` {since, until, project_id, section_id, parent_id, cursor, limit}, `utils_get_colors` {}.
- 26 batch tools, all with an `items` array (per-item `success`/`error` results): comments create/get/update/delete; labels create/get/update/delete plus `rename_shared_labels`, `remove_shared_labels`; projects create/get/update/delete plus `move_projects`; sections create/get/update/delete; tasks create/get/update/close/reopen/delete plus `move_tasks` (Sync API `item_move`, `project_move`).
- Prompts: 1 (`projects_list`, renders projects and sections as markdown). Resources / resource templates → `-32601 Method not found`.
- Unknown tool → JSON-RPC `-32602 Tool does-not-exist not found` (`isError` true). Missing or mistyped args → `-32602 Input validation error`.

## Dynamic probes

- Fake key `probe_invalid_token_000` (Node 22.24.0, SDK 1.32.3 `Client` + `StdioClientTransport`, `stderr: "pipe"`, fake `HOME`): serverInfo `todoist-mcp` 1.3.4. At startup `buildInstructions()` issues three GETs — `/projects`, `/labels`, `/labels/shared` — before the transport connects; the 401 from `api.todoist.com` is caught, logged to stderr, and the server still connects (`Server connected and running`).
- Real outbound calls reached `https://api.todoist.com/api/v1` (TLS OK) and returned HTTP 401 bodies, surfaced as `isError` text for single tools (`Todoist API error (401): …`) and as `results[].error` inside a `success:false` JSON payload for batch/sync tools. `utils_get_colors` is local (10 colors, no network).
- **Traversal probes** (all blocked before any HTTP request): `get_collaborators {id:"../x"}` → `isError` `Invalid characters in path parameter 'id': Path traversal characters are not allowed`; `get_tasks` / `update_tasks` / `close_tasks` with `task_id` `"../labels"`, `"../x"`, `"../../x"` and `move_tasks` with `task_id:"../x"` → per-item error `Invalid characters in path parameter 'task_id': …`; `delete_comments` `id:"../tasks"` → per-item error.
- **Query encoding**: `get_tasks_by_filter {query:"today & @x"}` produced `GET https://api.todoist.com/api/v1/tasks/filter?query=today+%26+%40x&limit=50` (URLSearchParams). `get_completed_tasks` hit `/tasks/completed/by_completion_date` (401). `get_tasks_list` with `project_id`+`limit` also returned 401 from the same host. Outbound host was `api.todoist.com` in every call.

## Observations (not filed)

- `dist/utils/helpers.js` hard-codes `const debug = true`: every request URL and the full POST/SYNC JSON body (task titles, comments, project names) plus stack traces are written to **stderr unconditionally**. stderr is not the protocol channel and stays on the local machine, so this is log noise / data-in-logs, not a leak — but there is no way to turn it off.
- 36/36 tools have no annotations or title (read-only vs write vs destructive is not declared to the model).
- The published tarball ships an orphan `dist/tools/sync.js` that calls `todoistApi.readResources(...)` — a method `TodoistClient` does not define — and `dist/tools.js` does not import it, so `read_resources` is **not** registered in `tools/list`; upstream `main` has no `src/tools/sync.ts` either. Dead compiled file only; open issue #9 asks about read-resources support.
- Every startup makes 3 extra API calls (projects, labels, shared labels) just to build server instructions; `projects_list` prompt and tool output embed raw API data (project/section names, markdown table).
- `get_completed_tasks` `since`/`until` are free-form strings (no format validation); `fetch` has no timeout/AbortSignal.

## Method notes

- `npm install todoist-mcp@1.3.4 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts` (35 MB) in `tmp/c474/proj`, fake `HOME=/tmp/c474_fakehome`; Node 22.24.0, npm 10.9.9. Probe: `tmp/c474/proj/probe474.mjs` (modes nokey/fakekey, call lists in `/tmp/c474_calls*.json`) → `tmp/c474/probe_nokey.json`, `probe_fakekey.json`, `probe_fakekey2.json`, `probe_fakekey3.json`; no-key direct run → `tmp/c474/nokey_so.txt` (0 B), `tmp/c474/nokey_se.txt` (73 B).
- Not covered: a real Todoist account/token (write paths only reached the 401 boundary), Node 18/20/24, Windows/macOS.
