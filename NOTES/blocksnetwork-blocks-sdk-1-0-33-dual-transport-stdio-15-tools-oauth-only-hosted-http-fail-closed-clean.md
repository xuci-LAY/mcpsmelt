# `@blocks-network/mcp-server` 1.0.33 — clean (probed)

**Verdict:** clean (probed) · **Ecosystem:** npm · **Tools:** 15 · **Weekly downloads (2026-12-25..31):** 218 · **Repo:** blocksnetwork/blocks-sdk (public, 148 stars, default branch `master`) · **Published:** 1.0.33 on 2026-12-15T05:05:37.129Z

## Package

- `@blocks-network/mcp-server` 1.0.33, "MCP server for Blocks Network consumer operations"; license `SEE LICENSE IN LICENSE` (proprietary Blocks Network SDK License Agreement in `LICENSE`, npm field "SEE LICENSE IN LICENSE", GitHub API license NOASSERTION); ESM (`"type": "module"`); bin `blocks-mcp` → `dist/index.js` (446 B, shebang).
- `engines.node`: `^22.23.4 || ^24.22.1 || >=26.12.1` (README explains: older Node releases trust the eMudhra intermediate CAs whose keys were compromised in October 2026).
- Dependencies: `@blocks-network/sdk ^0.1.60` (installed 0.1.70), `@modelcontextprotocol/sdk ^1.32.0` (installed 1.32.3), `zod ^3.25.1` (installed 3.25.76).
- 31 versions, first 2026-05-12T19:56:26.858Z; 1.0.33 published 2026-12-15T05:05:37.129Z; 90 files, unpacked 421,817 B; tarball 102,751 B; sha1 `78cd412c530ac110133bab4998182d7586a0e8f9` = dist.shasum; sha256 `a4560e2cbcf817b9fe5ab1c2d97306465a34aaec3c0228045be53d4c6decc8d5`.
- `dist/` is 36 files (18 `.js` + 18 `.d.ts`): `tools.js` 30,771 B, `server.js` 11,429 B, `http.js` 10,319 B, `task-client-cache.js` 5,542 B, `oauth-grant.js` 5,404 B, `http-deps.js` 4,497 B, `registry-list.js` 4,033 B, `hosted-files.js` 3,813 B, `oauth-resource.js` 3,582 B, `billing.js` 2,851 B, `stdio.js` 2,568 B, `agent-status.js` 1,598 B, `long-call.js` 1,558 B, `ids.js` 1,104 B, `deps.js` 1,084 B, `credential-org.js` 684 B, `protocol-headers.js` 488 B, `index.js` 446 B. Also `.env.example`, `Dockerfile`, `.dockerignore`, `LICENSE`, `README.md`.
- Weekly downloads by day: 18 / 26 / 75 / 27 / 31 / 12 / 29 = **218**.

## Upstream repo & disclosure state

- `blocksnetwork/blocks-sdk`: public, 148 stars, default branch `master`, `has_issues: true`, not archived, created 2026-04-11T01:02:45Z, pushed 2026-12-15T05:02:10Z, HEAD `b58629ed3baa42e072281276a71d426126bce65a` (2026-12-15T05:01:54Z).
- Root `SECURITY.md` exists (522 B): "Do not open a public GitHub issue for security vulnerabilities. Instead, email security@blocks.ai". No `.github/SECURITY.md` (404). GitHub private vulnerability reporting: `enabled: false`.
- 61 issues/PRs total; 3 non-PR: open **#55** (2026-11-23, "Node SDK and MCP server report a fixed version; the default of `waitForTerminal` differs from Python" — already covers the hardcoded `serverInfo.version`), open **#53** (2026-11-23, docs site Node version drift), closed #34. No open issue overlaps the transport findings below.
- No issue filed by this audit (no security finding; no new functional finding). **Not covered by any draft.**

## Transport surface (static)

**Two transports in one binary** (`index.js`): `node dist/index.js --http` dynamically imports `http.js`; otherwise `stdio.js`.

### stdio (default)

- `StdioServerTransport` from `@modelcontextprotocol/sdk/server/stdio.js`; no HTTP server, no `listen`, no port, no other transport flag.
- `BLOCKS_MCP_FILE_ROOT` (default `process.cwd()`) is the allowed root for `send_task.filePath` (`validateFilePath`: `resolve` → `realpathSync` → `relative` must not start with `..` and `resolve(root, rel) === real`) and `download_artifact.savePath` (`resolveSavePath`: lexical `resolve(root, path)` + `relative` check, then `mkdirSync(dirname, {recursive:true})`). No symlink resolution on the save path (lexical only) — an in-root symlink pointing outside would be followed by `writeFileSync`; noted as an observation (requires an attacker-writable root).
- `BLOCKS_API_KEY` unset → stderr warning `Warning: BLOCKS_API_KEY is not set. Private agents and paid tasks will not work.`, server still starts.
- Task clients cached per billing mode (`free`/`paid`); `SIGINT`/`SIGTERM`/`transport.onclose` destroy them.

### Hosted mode (`--http`, MCP Streamable HTTP, stateless)

- `HOST` default **`127.0.0.1`**, `PORT` default `8080`; `parseHttpListenConfig` trims both and rejects any `PORT` not matching `/^\d+$/` or `> 65535` (0 = ephemeral). The `Dockerfile` sets `HOST=0.0.0.0` and `--http` for container use (documented in README, non-root `USER node`, `EXPOSE 8080`).
- **Fail-closed start**: requires `MCP_RESOURCE_URL` and `BLOCKS_BACKEND_URL`. `MCP_RESOURCE_URL` must be an absolute https URL (http allowed only for `localhost` / `127.0.0.1` / `[::1]`), path exactly `/mcp`, no query/hash/userinfo, and byte-identical to `${url.origin}/mcp` (so `https://example.com:443/mcp` and `https://Example.COM/mcp` are rejected with an error naming the canonical form).
- Auth is **OAuth access tokens only**: every `POST /mcp` must carry `Authorization: Bearer <JWT-shaped>`; the server does not verify signatures, it exchanges the token at `POST {BLOCKS_BACKEND_URL}/api/v1/auth/agent/consumer-token` (`Authorization: Bearer <access token>`, `Blocks-Protocol-Version: 2026-05-01`, body `{}`, 5 s timeout) and uses only the returned short-lived consumer token for backend calls. `bk_` API keys are refused locally **without** a backend call; `BLOCKS_API_KEY`, `BLOCKS_ORG_ID`, `BLOCKS_MCP_FILE_ROOT` are not read in hosted mode.
- Routes: `POST /mcp` only (`GET`/`DELETE /mcp` → 405 `Allow: POST, OPTIONS`); `GET /.well-known/oauth-protected-resource/mcp` and `/.well-known/oauth-protected-resource` → 200 metadata (`resource`, `authorization_servers: [origin]`, `scopes_supported: [blocks:mcp, offline_access]`, `bearer_methods_supported: [header]`, `Cache-Control: public, max-age=300`), other methods → 405; `GET|HEAD /healthz` → 200 `ok` unauthenticated (documented); any other path → 404 JSON-RPC error. No standalone SSE stream, no `Mcp-Session-Id` (`sessionIdGenerator: undefined`).
- Challenges: no bearer → 401 `WWW-Authenticate: Bearer resource_metadata="<origin>/.well-known/oauth-protected-resource/mcp"`; `bk_` key, malformed/expired token, or a 401 from the exchange → same header with `error="invalid_token"`; exchange 5xx / network / malformed body → 503 `Retry-After: 5`; exchange 429 → 503 with `Retry-After` clamped to 1..60.
- CORS: `Access-Control-Allow-Origin: *` on `/mcp` and the metadata paths, methods `POST, OPTIONS` (metadata `GET, HEAD, OPTIONS`), default `Allow-Headers: Authorization, Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id, Last-Event-ID`, `Expose-Headers: WWW-Authenticate, Retry-After`, `Max-Age: 86400`; on `OPTIONS` any `Access-Control-Request-Headers` is echoed back. Safe here because the endpoint accepts bearer tokens only and reads no cookies (the code comments this explicitly).
- No `Host`/`Origin` validation (not needed: no cookie/ambient authority; OS-level DNS rebinding cannot add an `Authorization` header).
- File handling over HTTP: local paths are refused before any network call (`filePath`, `savePath`); inline `file {name, mimeType, contentBase64}` validated by `decodeInlineFile` (name ≤512, not `.`/`..`, no `/` `\` control/line-separator/bidi chars; MIME `type/subtype` ≤256; strict standard base64, non-empty, decoded ≤ `MCP_HTTP_MAX_FILE_BYTES`); body limit = `4*ceil(max/3) + 1 MiB` → 413 beyond it; text budget per tool result = `MCP_HTTP_MAX_FILE_BYTES`.
- Output redaction: `transport.send` round-trips every message through `JSON.stringify` → `redactSecrets(text, [access token, ...issued consumer tokens])` → `JSON.parse`, replacing secrets with `[redacted]`.
- Client cache: `TaskClientCache`, keyed by sha256(bearer), `MCP_TASK_CLIENT_CACHE_MAX` 500 entries, idle TTL `MCP_TASK_CLIENT_IDLE_TTL_MS` 600000 ms, up to 8 issued grants remembered; idle/expired entries destroyed; `SIGTERM`/`SIGINT` stop accepting, `MCP_SHUTDOWN_GRACE_MS` (10000) grace then close connections.
- Tools: 15 in both modes (`send_task`, `get_task`, `list_tasks`, `cancel_task`, `pause_task`, `resume_task`, `retry_task`, `list_agents`, `search_agent`, `get_agent_card`, `get_agent_status`, `connect_task`, `download_artifact`, `check_balance`, `request_topup`); HTTP adds `file` to `send_task` and marks `filePath`/`savePath` as refused; `MCP_BILLING_TOOLS=false` removes `check_balance`/`request_topup` (13 tools). **0/15 tools carry `annotations` (`readOnlyHint` etc.) or `outputSchema`.**
- Tool descriptions flag third-party agent output and provider text as untrusted data, and say the server is stateless. ID validation (`ids.js`): `taskId` `/^[A-Za-z0-9_-]{1,128}$/`, `agentName` `/^[a-zA-Z0-9_]+$/`, `fileName` non-empty ≤512 (only selects a listed artifact, never a URL). Query strings built with `URLSearchParams`; provider filter quoted with embedded `"` stripped.
- `serverInfo`: `{name: "blocks-network", version: "0.1.60"}` in both modes while the npm package is 1.0.33 — the same subject as the already-open upstream issue **#55**, so not re-reported.

## Dynamic probe (Node v22.24.0, fresh install, local mock backend on 127.0.0.1)

**stdio** (`tmp/c496/probe_stdio.json`, 10 requests incl. initialize / tools/list / 8 tool calls, mock `BLOCKS_BACKEND_URL`, `BLOCKS_API_KEY=bk_stdio_key_c496`, `BLOCKS_ORG_ID=<uuid>`):

- `initialize` → `protocolVersion 2025-06-18`, `serverInfo {name: blocks-network, version: 0.1.60}`, capabilities `tools.listChanged: true`.
- `tools/list` → 15 tools, 0 annotations, 0 outputSchema; `send_task` props `agentName, duration, filePath, inputs, message, taskKind, timeoutMs` (no `file`); `list_agents`/`search_agent` props `includeOffline, limit, listing, provider, tag[, query]`.
- stdout 10/10 lines valid JSON, 0 non-JSON, stderr 0 lines, rc 0. Without `BLOCKS_API_KEY`: stderr `Warning: BLOCKS_API_KEY is not set...`, stdout still 10 JSON lines, rc 0.
- `list_agents` → `Agents (1 online of 1 total): echo_agent | Echo | Acme | public | t1` (GET `/api/v1/registry/agents?include=full&limit=100` then GET `/api/v1/agent-status?agentNames=echo_agent`, both `Authorization: Bearer bk_stdio_key_c496` + `Blocks-Protocol-Version: 2026-05-01`); `get_agent_status` and `check_balance` return the mock JSON (GET `/api/v1/billing/<org>/consumer/balance` with the API key).
- `get_task` with `taskId "../etc/passwd"` → `isError: true`, `Invalid taskId: use 1-128 letters, digits, "_" or "-".` — no backend request.
- Unknown tool → `MCP error -32602: Tool no_such_tool not found`.
- `request_topup 10` → `Top-up failed: HTTP 404 — {"error": "nf"}` (mock 404).
- `download_artifact` with `savePath "../escape.txt"` errored at the SDK's API-key→consumer-token exchange against the mock (`consumer-token failed: HTTP 404 {"error": "nf"}`) before reaching path validation; `send_task` with `filePath /etc/passwd` against the 404 mock surfaced a raw SDK TypeError text (`Cannot read properties of undefined (reading 'agentName')`). Both are mock-404 artifacts of the SDK, recorded as observations only.

**Hosted HTTP** (`tmp/c496/probe_http.json`, 41 checks; `MCP_RESOURCE_URL=http://127.0.0.1:<p>/mcp`, `BLOCKS_BACKEND_URL=<mock>`, also `BLOCKS_API_KEY=bk_env_key_c496` / `BLOCKS_ORG_ID=env-org-c496` present to prove they are ignored):

- Startup prints `Blocks MCP server listening on http://127.0.0.1:44061/mcp` / `OAuth sign-in on for resource ...`; `ss` shows `LISTEN 127.0.0.1:44061` only (default HOST is loopback).
- `/healthz` 200 `ok` (GET and HEAD, no auth); PRM suffix and root both 200 with `Access-Control-Allow-Origin: *`, `Cache-Control: public, max-age=300`; PRM POST → 405 `Allow: GET, HEAD, OPTIONS`; `OPTIONS` on PRM with `Access-Control-Request-Headers: X-Evil` → 204 ACAO `*`, Allow-Headers `X-Evil`.
- `/mcp` GET and DELETE → 405 `Allow: POST, OPTIONS`; unknown path → 404; `OPTIONS /mcp` with Origin `https://evil.example` and requested headers `X-Evil, Authorization, Mcp-Protocol-Version` → 204, ACAO `*`, Allow-Methods `POST, OPTIONS`, Allow-Headers echoed verbatim, Max-Age 86400.
- No auth → 401, `WWW-Authenticate: Bearer resource_metadata="http://127.0.0.1:<p>/.well-known/oauth-protected-resource/mcp"`, ACAO `*`, error code -32001 "Unauthorized: sign in with OAuth.".
- `Authorization: Bearer bk_live_key_c496` → 401 `error="invalid_token"` with the "accepts OAuth access tokens only" message and **0 backend hits**; `not-a-jwt`, `aa.bb.cc`, and an expired JWT (`exp` in the past) → 401 invalid_token without backend hits.
- Valid-shape JWT: exchange 200 → 200 `text/event-stream` with `serverInfo {blocks-network, 0.1.60}`, **no `Mcp-Session-Id` header**; a JWT without `exp` was also accepted (backend decides). Exchange 401 → 401 invalid_token; exchange 500 → 503 `Retry-After: 5`; exchange 429 with `Retry-After: 7` → 503 `Retry-After: 7`.
- SDK transport errors: malformed JSON → 400 `Parse error: Invalid JSON` (-32700); `Content-Type: text/plain` → 415; missing `Accept` → 406; `Mcp-Protocol-Version: 1999-01-01` → 400 listing supported versions `2025-11-25, 2025-06-18, 2025-03-26, 2024-11-05, 2024-10-07`.
- `tools/list` over HTTP → 15 tools; `send_task` schema includes `file` and the "Not available on a hosted (HTTP) server" `filePath`; `download_artifact.savePath` described as refused; 0 annotations / 0 outputSchema.
- Refusals before any backend call: `send_task filePath` → "filePath is not available on a hosted (HTTP) server..."; `file.name "../evil.txt"` → `Invalid file.name...`; `contentBase64 "!!!notbase64"` → `Invalid file.contentBase64...`; `agentName "bad-name!"` → `Invalid agentName...`; `taskId "../etc"` → `Invalid taskId...`; `download_artifact savePath` → "savePath is not available on a hosted (HTTP) server..."; `get_agent_status agentNames []` → `-32602 Array must contain at least 1 element(s)`; `search_agent {}` → "Provide at least one of `query`, `provider`, or `tag`...".
- Against the mock backend (consumer JWT whose `claims.orgId` = `11111111-2222-3333-4444-555555555555`): `list_agents` → `Agents (1 online of 2 total):\necho_agent | Echo Agent | Acme | public | t1` after GET `/api/v1/registry/agents?include=full&limit=100` and GET `/api/v1/agent-status?agentNames=echo_agent%2Coff_agent`, both `Authorization: Bearer <consumer token>` + `Blocks-Protocol-Version: 2026-05-01`; `list_agents {includeOffline:true, limit:1}` → `Agents (1 of 2 total)`; `check_balance` → GET `/api/v1/billing/<org-from-JWT>/consumer/balance` (env `BLOCKS_ORG_ID` ignored) and a mock field echoing the consumer token came back as `"echo_grant": "[redacted]"`; `request_topup 4.99` → "amountUsd must be at least $5.00 (platform minimum)"; `5.005` → "whole-cent value"; `25` → POST `/api/v1/billing/<org>/consumer/topup` and the checkout URL text.

**Small-cap / billing-off instance** (`tmp/c496/probe_cap.json`, `MCP_HTTP_MAX_FILE_BYTES=1024`, `MCP_BILLING_TOOLS=false`, mock backend):

- Body 1,100,000 B and 1,049,472 B → 413 `Payload Too Large: Request body must not exceed 1049944 bytes` (4*ceil(1024/3)+1,048,576); under-limit init 200; `tools/list` 13 tools (no `check_balance`, no `request_topup`); calling either → `-32602 Tool ... not found`.
- `send_task` inline file 2000 B → `File "a.txt" is 2000 bytes, over the 1024-byte limit for files over HTTP (MCP_HTTP_MAX_FILE_BYTES).`; exactly 1024 B accepted and reached the backend (GET `/api/v1/registry/agents?agentName=echo_agent` then POST `/api/v1/rpc`, mock 404 → `isError` text `[RPC] HTTP 404`).
- stderr line `Billing tools off: check_balance and request_topup are not listed`.

**Config fail-fast** (`tmp/c496/probe_cfg.json` + manual re-runs with a longer timeout, stdout empty, rc 1, `Fatal: ...` on stderr): missing `MCP_RESOURCE_URL`; missing or whitespace-only `BLOCKS_BACKEND_URL`; relative URL `/mcp`; `http://example.com/mcp`; wrong path `/other`; trailing slash `/mcp/`; `https://example.com:443/mcp` (must be canonical `https://example.com/mcp`); `/mcp?x=1`; `https://Example.COM/mcp`; `PORT` `80a` / `70000` / `-1`; `MCP_HTTP_MAX_FILE_BYTES` `abc` / `0` / `999999999` (over the SDK upload limit 26214400); `MCP_TASK_CLIENT_CACHE_MAX 0`; `MCP_TASK_CLIENT_IDLE_TTL_MS 1.5`; `MCP_SHUTDOWN_GRACE_MS 0`; `MCP_BILLING_TOOLS yes`; `HOST 999.1.1.1` (`getaddrinfo ENOTFOUND`). Empty `MCP_SHUTDOWN_GRACE_MS` falls back to default and starts. `MCP_RESOURCE_URL=http://[::1]:9/mcp` accepted; with `PORT=0` the server bound `127.0.0.1:<ephemeral>` (default HOST) and logged the resource as `http://[::1]:9/mcp`.

## Observations (not findings, no issue filed)

1. **No MCP tool annotations or output schemas** (0/15 in both transports): read-only tools such as `get_task`, `list_tasks`, `list_agents`, `search_agent`, `get_agent_card`, `get_agent_status`, `check_balance` carry no `readOnlyHint`/`idempotentHint`, and results are plain text instead of `structuredContent`. Clients that gate write tools on annotations cannot tell read from write.
2. `serverInfo.version` is the literal `0.1.60` while the package is 1.0.33 (SDK 0.1.70 installed) — same subject as open upstream issue **#55** (also notes the Node SDK's fixed `SDK_VERSION`); not re-filed.
3. CORS is `*` with `Access-Control-Allow-Headers` echoed from any `Access-Control-Request-Headers` on preflight. Safe by design here (bearer-only, no cookies, no ambient credentials; the code comments on this), but browsers with credentialed fetches are blocked by the wildcard.
4. `/healthz` is unauthenticated (documented as a probe endpoint) and `/mcp` performs no `Host`/`Origin` check (no cookie authority to protect).
5. `MCP_RESOURCE_URL` must be byte-identical to the canonical `${origin}/mcp`; `https://host:443/mcp` or an uppercase host is rejected with an explicit message rather than normalized.
6. Error text from the backend/SDK is surfaced verbatim in tool results (e.g. `[RPC] HTTP 404`, `consumer-token failed: HTTP 404 {"error": "nf"}`, `Top-up failed: HTTP 404 — ...`); a 404 from the agent lookup during stdio `send_task` surfaced a raw JS TypeError string from the SDK.
7. stdio `resolveSavePath` is lexical only (no `realpath`), so an existing symlink inside `BLOCKS_MCP_FILE_ROOT` pointing outside would be followed by `writeFileSync`; `validateFilePath` (reads) does resolve symlinks. Requires an attacker-writable root to matter — recorded as an observation, not tested dynamically.
8. `Dockerfile` sets `HOST=0.0.0.0` for the container image (documented in README; running `--http` directly defaults to `127.0.0.1`), runs as `USER node`, and still requires `MCP_RESOURCE_URL` + `BLOCKS_BACKEND_URL` + OAuth bearer tokens.
9. Code is unusually security-conscious for this corpus: fail-closed config, OAuth-only hosted mode, `bk_` keys refused without a backend call, token redaction in every outgoing message, body/upload/text budgets, untrusted-output wording on tool descriptions, per-token client cache with eviction and shutdown grace, realpath containment for uploaded paths.

## Evidence

- `findings/blocksnetwork__blocks-sdk.transport.txt`
- `tmp/c496/probe_http.json`, `tmp/c496/probe_cap.json`, `tmp/c496/probe_cfg.json`, `tmp/c496/probe_stdio.json`, `tmp/c496/probe_http.py`, `tmp/c496/probe_cap.py`, `tmp/c496/probe_cfg.py`, `tmp/c496/probe_stdio.py`
- `tmp/c496/gh/{repo,pvr,sec,secgh,issues,head}.json`; `tmp/c496/meta/m_blocks-network__mcp-server.json`; `tmp/c496/dl.json`; `tmp/c496/tz.tgz`; `tmp/c496/x/package/`
