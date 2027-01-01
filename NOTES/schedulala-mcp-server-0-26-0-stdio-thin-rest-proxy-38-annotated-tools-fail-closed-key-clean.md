# @schedulala/mcp-server 0.26.0 — stdio-only thin REST proxy for the Schedulala API, 38/38 annotated tools, fail-closed without a key (clean)

**Verdict:** clean (probed) — probed on Node 22.24.0 (Linux). No defect found; no issue filed. Upstream `schedulala/schedulala-agent` has no `SECURITY.md`, PVR is off and has never had an issue (0 total), so any defect would have gone to a public issue.

## What it is

- npm `@schedulala/mcp-server` 0.26.0 — "MCP server for Schedulala — schedule social media posts from AI tools": a thin stdio wrapper over the Schedulala Developer REST API (`/api/v1/*`). MIT; ESM; bin `schedulala-mcp` → `build/index.js`; main + exports `.` and `./lib` (side-effect-free re-export entry); engines node >=18; deps `@modelcontextprotocol/sdk` ^1.29.0, `zod` ^3.25.76; `mcpName: com.schedulala/schedulala`. 24 versions since 2026-07-12T17:28:31Z; 0.26.0 published 2026-12-26T22:33:37Z; 56 files, 441,696 B unpacked (build/index.js 3,012 B, build/lib/api-client.js 14,149 B, 13 tool modules, README 16,404 B); tarball 98,469 B, sha1 `c4e2b89be58d29b3bce40424cea36841436a422b` = `dist.shasum`, sha256 `7caebfb53fe677429a8bb53d93ca9e807f1b44788297b3c0009b8966e8bdf730`. Weekly downloads 2026-12-25..31 = **591** (50/227/115/56/67/33/43).
- Repo `schedulala/schedulala-agent`: public, 3 stars, 0 forks, `main`, MIT, has_issues true, not archived, created 2026-07-24T00:34:28Z, pushed 2026-12-22T02:46:39Z, tree 25 entries; 0 issues ever (issues?state=all empty). No `SECURITY.md` (root or `.github/`), PVR disabled. The repo is an Agent Skill (`.claude-plugin/`, `skills/schedulala/SKILL.md`, `references/`, `examples/`) and does not contain the TypeScript source of the npm package — `build/` ships with source maps but the repo has no `src/`.

## Transport surface

- **stdio only**: `new McpServer({name:'schedulala-mcp-server', version:'0.6.0'})` over `StdioServerTransport` (`build/index.js`). No HTTP/SSE/WebSocket transport, no `listen`, no socket. `console.error` only (stdout reserved for JSON-RPC); no `console.log` anywhere in `build/`.
- **Fail closed**: `SchedulalaApiClient.fromEnv()` exits 1 with a 3-line stderr message when `SCHEDULALA_API_KEY` is unset/blank (probe: connect fails with `MCP error -32000: Connection closed`, stderr `[schedulala-mcp] FATAL: SCHEDULALA_API_KEY environment variable is required.` + where to get one). No tools listed without a key.
- Env read: `SCHEDULALA_API_KEY` (sent only as `Authorization: Bearer <key>`) and `SCHEDULALA_API_URL` (default `https://schedulala.com`, documented as a local/dev override). Key never logged or echoed; no other env read.
- Outbound requests: single `fetch` in `build/lib/api-client.js`; every path with an interpolated id wraps it in `encodeURIComponent` (`getPost`, `cancelPost`, `updatePost`, `retryPost`, `appendUploadChunk`, `completeChunkedUpload`, `abortChunkedUpload`); query strings built with `URLSearchParams`; request bodies `JSON.stringify` of zod-validated args. No fs, no `child_process`, no `eval`.
- **38 tools, 38/38 annotated** (title + readOnlyHint + destructiveHint on every one): 22 `readOnlyHint: true` (`list_posts`, `get_post`, `validate_post`, `list_accounts`, `get_usage`, `get_post_analytics`, `get_follower_growth`, `get_best_posting_times`, `get_google_business_performance`, `list_comments`, `list_mentions`, `get_video_transcript`, `get_video_retention`, `search_instagram_music`, `search_instagram_locations`, `search_tiktok_music`, `search_feeds`, `lookup_profile`, `list_feed_keywords`, `list_media`, `connect_account`, `get_upgrade_link`), 16 `readOnlyHint: false` (`create_post`, `cancel_post`, `update_post`, `retry_post`, `bulk_create_posts`, `create_thread`, `reply_to_comment`, `hide_comment`, `like_comment`, `delete_comment`, `create_pinterest_board`, `update_feed_keywords`, `upload_media`, `begin_generated_media_upload`, `append_generated_media_chunk`, `finish_generated_media_upload`), 12 `destructiveHint: true`, 17 `openWorldHint: true`. No resources, no prompts (`-32601 Method not found`).
- Errors: unknown tool → JSON-RPC error `-32602 Tool does-not-exist not found` (`isError` true); missing/typed-wrong arg → `-32602 Input validation error: Required at postId` / `Expected string, received number at postId`; API failures → tool result `isError: true` text `Schedulala API error [<code>]: <message>` (+ `Details:` JSON block when the API returns `error.details`).

## Live probes (clean)

- `tmp/c472/proj/probe472.mjs` → `tmp/c472/probe_nokey.json`, `tmp/c472/probe_fakekey.json`; SDK 1.32.3 `Client` + `StdioClientTransport`, env `{PATH,HOME}` + `SCHEDULALA_API_KEY=sk_live_probe_invalid_000`, `SCHEDULALA_API_URL=http://127.0.0.1:9` (closed port). Node 22.24.0, npm 10.9.9, fake `HOME=/tmp/c472_fakehome`, node_modules 35 MB.
- Without key: process exits 1, 3 stderr lines, no handshake.
- With fake key: `serverInfo {'name':'schedulala-mcp-server','version':'0.6.0'}`; `tools/list` 38 tools; stderr exactly 1 line (`[schedulala-mcp-server] v0.6.0 ready on stdio.`); stdout JSON-RPC only. `list_accounts {}` → `isError true` `Schedulala API error [network_error]: Failed to reach Schedulala API at http://127.0.0.1:9: fetch failed` (1–17 ms; sandbox has no route to schedulala.com, upstream success path not exercised).
- Fake API probe (`tmp/c472/fakeapi_run.py` → `tmp/c472/fakeapi_log.json`, `tmp/c472/fakeapi_out.txt`, `tmp/c472/proj/probe_fakeapi.json`): local HTTP server on 127.0.0.1:38481; observed `GET /api/v1/accounts`, `GET /api/v1/usage`, `GET /api/v1/posts/..%2F..%2Fetc%2Fpasswd%3Fx%3D1` for `get_post {postId:"../../etc/passwd?x=1"}` (a single percent-encoded segment — no path traversal), `GET /api/v1/posts/probe-id-123`; every request `Authorization: Bearer sk_live_probe_invalid_000`, `User-Agent: schedulala-mcp-server/0.5.0`, no cookies, no other hosts contacted.
- Unknown tool → `MCP error -32602: Tool does-not-exist not found` (isError true). `get_post {}` → `-32602 Required at postId`; `get_post {postId:123}` → `-32602 Expected string, received number at postId`; `get_post {postId:"../../etc/passwd?x=1"}` reached the client encoded.

## Observations (not filed — no defect)

- `serverInfo.version` is hard-coded `0.6.0` in `build/index.js` and the `User-Agent` is hard-coded `schedulala-mcp-server/0.5.0` while the npm package is 0.26.0.
- `fetch` has no timeout/AbortSignal; a hung API stalls a tool call.
- `./lib` re-export entry is side-effect-free (no transport connect, no argv read) — safe to import.
- Non-API failures (e.g. a response missing `data`) fall through to `Unexpected error: Cannot read properties of undefined (reading '…')` (`isError` true, no stack leak).
- The public repo `schedulala/schedulala-agent` holds the Agent Skill docs only; the npm package's TypeScript source is not in the repo (source maps are shipped in the tarball).
- README also mentions a hosted remote endpoint `https://schedulala.com/api/mcp` (OAuth sign-in) — not part of this package, not tested.

## Method notes

- `npm install @schedulala/mcp-server@0.26.0 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts` (35 MB), fake `HOME=/tmp/c472_fakehome`, fake API on 127.0.0.1:38481; all processes exited, `ss -ltnpH | wc -l` back to 19.
- Not covered: real Schedulala API (no account), hosted `schedulala.com/api/mcp`, Node 18/20/24, Windows/macOS.
