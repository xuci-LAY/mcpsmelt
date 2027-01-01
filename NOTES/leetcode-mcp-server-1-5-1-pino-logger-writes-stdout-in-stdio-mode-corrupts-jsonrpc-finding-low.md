# @jinzcdev/leetcode-mcp-server 1.5.1 — stdio LeetCode server with opt-in loopback Streamable HTTP, 22 unannotated tools, pino error logs on stdout (finding, low)

**Verdict:** finding (low) — probed on Node 22.24.0 (Linux). One defect: the pino logger writes to stdout, which is the JSON-RPC channel in stdio mode, so error-path records corrupt the protocol stream and startup errors are lost. Public issue filed: https://github.com/jinzcdev/leetcode-mcp-server/issues/32 (repo has no `SECURITY.md`, PVR is off, 0 open issues before this).

## What it is

- npm `@jinzcdev/leetcode-mcp-server` 1.5.1 — "MCP Server for LeetCode API (supports leetcode.com and leetcode.cn)". MIT; ESM; bin `leetcode-mcp-server` → `build/index.js`; deps `@modelcontextprotocol/sdk` ^1.32.2, `leetcode-query` ^2.0.1, `minimist` ^1.2.8, `pino` ^9.6.0, `ts-node` ^10.9.2, `zod` ^3.24.2. 8 versions since 2025-04-14T08:24:22Z; 1.5.1 published 2026-11-12T04:13:29Z; 102 files, 385,247 B unpacked (build/index.js 7,025 B, build/utils/logger.js 334 B, build/transport/streamable-http.js, 13 service/tool/resource modules, README 24,070 B); tarball 71,351 B, sha1 `2399ef4f77b7421ed2e9e496824e84212dd119ea` = `dist.shasum`, sha256 `68c13e0348f712891909d7c08adcdf3931846736505272cceff7b19c839e9237`. Weekly downloads 2026-12-25..31 = **430** (86/67/81/58/44/54/40).
- Repo `jinzcdev/leetcode-mcp-server`: public, 167 stars, 32 forks, `main`, MIT, has_issues true, not archived, created 2025-04-12T18:13:47Z, pushed 2026-11-12T04:11:09Z, tree 78 entries (57 blobs); `issues?state=all` 26 (18 PRs + 8 issues, all closed — incl. #22/#23 adding username output encoding and validation, #24 SDK 1.32.2 + tool-input element bound); 0 open issues before #32. No `SECURITY.md` (root or `.github/`), PVR disabled.

## Transport surface

- **stdio by default**: `new McpServer({name:"LeetCode MCP Server", version})` over `StdioServerTransport` (`build/index.js`). `maxToolInputElements` is raised to 1,007 (1,000 `tags` + 6 envelope keys + 1).
- **Opt-in Streamable HTTP**: `--transport http` (or `LEETCODE_TRANSPORT=http`), `--host` default `127.0.0.1` (env `LEETCODE_HTTP_HOST`), `--port` 3000, `--endpoint` `/mcp`. `build/transport/streamable-http.js` builds the app with SDK `createMcpExpressApp({host})`. For loopback hosts the SDK adds `localhostHostValidation()` (DNS-rebinding Host check: foreign Host → 403 JSON-RPC error); for `--host 0.0.0.0` or `::` the SDK only prints `Warning: Server is binding to 0.0.0.0 without DNS rebinding protection…` and no check is installed. `express.json({inflate:false})`. Sessions are stateful: `StreamableHTTPServerTransport` with `sessionIdGenerator: () => randomUUID()`, stored in an in-memory plain-object map `transports[sessionId]`. No CORS middleware (no `Access-Control-Allow-Origin` on any response); no `Origin` validation; no HTTP authentication of its own.
- **Credential**: `--session` (alias `-c`) or `LEETCODE_SESSION`; `LeetCodeServiceFactory.createService` builds one `Credential` and one service at startup and every HTTP session shares it. Startup always makes an outbound request before any transport connects (see observations). `--site cn|global` selects leetcode.cn or leetcode.com; HTTP mode has no other auth layer.
- Routing: POST/GET/DELETE `<endpoint>`; POST without a session ID and a non-initialize body → 400 `Bad Request: No valid session ID provided`; GET/DELETE without a valid session → 400 text. `GET /` → 404 Express HTML.
- No fs writes, no `child_process`, no `eval`; `readFileSync` only reads the package's own `package.json` for the version string.

## Tools (live, via SDK client)

- Without session (9 tools): `get_daily_challenge`, `get_problem`, `search_problems`, `get_user_profile`, `get_recent_submissions`, `get_recent_ac_submissions`, `get_user_contest_ranking`, `list_problem_solutions`, `get_problem_solution`.
- With `LEETCODE_SESSION` set (22 tools; registers 13 more): `get_user_status`, `get_problem_submission_report`, `get_problem_progress`, `get_all_submissions`, `list_problem_lists`, `get_problem_list`, `create_problem_list`, `update_problem_list`, `add_problems_to_list`, `reorder_problem_list`, `remove_problems_from_list`, `run_code`, `submit_solution`. Note tools are registered only for `--site cn` (not in the 22 above).
- **0 of 22 tools carry annotations or a title**; input schemas are zod-derived (`titleSlug`, `username`, `questionSlug`, `favoriteSlug`, `topicId`, `typedCode`, ...); `run_code`/`submit_solution` add `timeoutMs`/`pollIntervalMs`.
- Resources: 3 static (`categories://problems/all`, `tags://problems/all`, `langs://problems/all`) and 2 templates (`problem://{titleSlug}`, `solution://{topicId}`); prompts → `-32601 Method not found`. Unknown tool → JSON-RPC `-32602 Tool does-not-exist not found` (`isError` true).

## Finding (low) — pino logger writes to stdout in stdio mode, corrupting the JSON-RPC stream

`build/utils/logger.js` calls `pino({...})` with no destination, so pino writes to fd 1 (stdout). In stdio mode stdout is the protocol channel. `logger.error` is called on:

- `build/index.js` L162 `Failed to start LeetCode MCP Server: %s` (startup failure)
- `build/index.js` L75–89 invalid `--site` / `--transport` / `--port` / `--endpoint`
- `build/leetcode/leetcode-global-service.js` L155 and `build/leetcode/leetcode-cn-service.js` L170 `Error parsing similarQuestions: %s` — reached inside `tools/call` (`fetchProblemSimplified`) on a live session

Repro (Node 22.24.0, SDK 1.32.3 `Client` + `StdioClientTransport` with `stderr: "pipe"`):

- Startup failure with `LEETCODE_SESSION` set, clean env (the initial leetcode.com csrftoken fetch fails with a TLS error): the process writes the pino record to **stdout** (300 B) and exits 1, stderr 0 B — `{"level":"ERROR",…,"message":"Failed to start LeetCode MCP Server: FetchError: request to https://leetcode.com/graphql/ failed, reason: self-signed certificate in certificate chain"}`. Through the SDK client the same launch ends with `MCP error -32000: Connection closed` and **0 stderr lines**: the host never receives the diagnostic.
- `node build/index.js --site bogus`: pino ERROR line on stdout (190 B), stderr 0 B, exit 1.
- The `similarQuestions` parse path would emit the same kind of record in the middle of an active stdio session, interleaving with the JSON-RPC frames of the same `tools/call`.

Evidence: `tmp/c473/startup_fail_stdout.txt` (300 B) vs `tmp/c473/startup_fail_stderr.txt` (0 B); `tmp/c473/bogus_so.txt` (190 B) vs `tmp/c473/bogus_se.txt` (0 B); `tmp/c473/probe_fakesession.json` (`connectError: MCP error -32000: Connection closed`, `stderrLines: 0`). Suggested fix: `pino({...}, pino.destination(2))`. HTTP-mode logs (`MCP session initialized`, listening URL) come from the same logger; in HTTP mode stdout is not a protocol channel, so only stdio is affected.

## Live HTTP probes (opt-in, default loopback)

- `tmp/c473/http_probe.py` → `tmp/c473/http_probe.json`, `tmp/c473/http_38471.err`, `tmp/c473/http_38472.err`.
- Default host (`--transport http --port 38471 --site global`): `ss` → `LISTEN 127.0.0.1:38471` (loopback only). `OPTIONS /mcp` with `Origin: https://evil.example` → 200 `text/plain`, `Allow: DELETE, GET, HEAD, POST`, **no CORS headers**. `POST /mcp` initialize with `Host: evil.example:38471` → **403** `Invalid Host: evil.example` (SDK host validation). `POST /mcp` initialize with `Origin: https://evil.example` → 200 text/event-stream + `mcp-session-id` (Origin not checked; no ACAO so a browser cannot read the reply and the JSON preflight is not granted). With that session: `tools/list` 200 (9 tools, streamed), `/mcp` SSE GET with evil Origin stayed open until the client timeout. `mcp-session-id: __proto__` and `constructor` → 500 `Internal server error` (lookup hits `Object.prototype`, `transport.handleRequest is not a function`, logged — no pollution). `DELETE` without session → 400.
- `--host 0.0.0.0 --port 38472`: `ss` → `LISTEN 0.0.0.0:38472`; SDK warning only; `POST /mcp` with foreign Host and Origin → 200 + session; `tools/list` → 9 tools; `tools/call get_daily_challenge` → 200 with live LeetCode data (real outbound call succeeded). This is explicit opt-in: the default stays on 127.0.0.1 with the Host check, and the README does not warn about it.

## Observations (not filed)

- No tool annotations or titles on any of the 9/22 tools (readOnly vs write not declared).
- `--host 0.0.0.0` silently drops the DNS-rebinding Host check (SDK warns on stderr) and the server has no inbound auth; with `LEETCODE_SESSION` set, any network client could use the operator's session (including `run_code`/`submit_solution`). Opt-in and undocumented in the README.
- HTTP sessions live in an unbounded `transports` map with no expiry/limit; `mcp-session-id` values that hit `Object.prototype` produce a 500 instead of a 400.
- Startup always fetches a csrftoken before connecting — even with `--site cn` the code calls the global `Credential.init` and contacts `https://leetcode.com/graphql/` (observed in the `--site cn` error message), so cn users still need leetcode.com reachable at launch.
- `--session` on the command line exposes the LeetCode cookie in process argv (env `LEETCODE_SESSION` is the safer option and is documented).
- `ts-node` is a runtime dependency (size only).
- Prior issue #22/#23 addressed output encoding for `get_user_profile`; current build validates usernames. `GET /mcp` SSE streams are long-lived by design.

## Method notes

- `npm install @jinzcdev/leetcode-mcp-server@1.5.1 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts` (74 MB) in `tmp/c473/proj`, fake `HOME=/tmp/c473_fakehome`; Node 22.24.0, npm 10.9.9. Probes: `tmp/c473/proj/probe473.mjs` (stdio, modes nokey/fakesession), `tmp/c473/http_probe.py` (HTTP default + 0.0.0.0). All processes exited, `ss -ltnpH | wc -l` back to 19.
- Not covered: real LeetCode account flows (`run_code`, `submit_solution`, notes, cn site end-to-end), Node 18/20/24, Windows/macOS.
