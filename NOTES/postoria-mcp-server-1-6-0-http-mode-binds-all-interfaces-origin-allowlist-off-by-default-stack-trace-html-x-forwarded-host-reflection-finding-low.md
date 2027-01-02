# @postoria/mcp-server 1.6.0 — HTTP mode binds all interfaces with Origin allow-list off by default; HTML stack traces; X-Forwarded-Host reflected

- Package: `@postoria/mcp-server` 1.6.0 (npm), Postoria Public API MCP server (social posts, media, analytics, Social Inbox)
- License: MIT · ESM · `bin postoria-mcp-server -> dist/index.js` (650 B) · engines node >=20.0.0
- Repository: https://github.com/postoria-app/postoria-mcp-server (public, 1 star, 0 forks, main HEAD `6083fdd7`, pushed 2027-01-01T15:56:01Z, no issues or PRs ever)
- Security policy: root `SECURITY.md` exists ("Do not open public issues for vulnerabilities. Email security concerns to the Postoria maintainers."), GitHub private vulnerability reporting disabled, public contact `contact@postoria.io` (npm maintainer and commit author). **A private report draft is queued in `autopilot/STATE.md`; no public issue was opened.**
- Weekly downloads (2026-12-25..31): 122 (20/11/20/21/20/17/13) · Tools: 28 (stdio) / 27 (HTTP; `upload_media_from_file` is stdio-only)
- Tarball: 309,687 B unpacked, 88 files, sha256 `e304d0b54acaf7f9b6c2c20d687cadc1a29c4f8df589e0f874a6b13e5ddd3c35`, shasum `6ffdfb6d` matches `dist.shasum`
- Deps: `express ^4.19.2`, `zod ^3.23.8`, `@modelcontextprotocol/sdk ^1.29.0`

## Verdict: finding (low)

### What was probed
Published tarball only, Node v22.24.0, all HTTP requests from a Python client to `node dist/index.js http` (or `MCP_TRANSPORT=http`) with `POSTORIA_API_BASE_URL` pointed at a local mock API that records every outbound call. Stdio was driven with 9 JSON-RPC lines.

### Transport surface (live)
- stdio (default): `StdioServerTransport`; fails fast without `POSTORIA_API_KEY` (stderr `POSTORIA_API_KEY is required for stdio mode.`, rc 1); stdout 8/8 JSON-RPC lines, stderr empty; 28 tools (13 without annotations, 0 outputSchema), 1 resource `postoria://api-info`, 1 prompt `postoria_create_social_post`. `upload_media_from_file` reads any local path (e.g. `/etc/hostname` uploaded as `note.png`) by design.
- HTTP (`http` / `streamable-http` arg or `MCP_TRANSPORT=http`): Express + `StreamableHTTPServerTransport`, session id UUID per `initialize`, `/health`, optional OAuth protected-resource metadata, Bearer required on `/mcp` (`pst_live_` prefix = passed through to Postoria API, anything else = token exchange via `OAUTH_TOKEN_EXCHANGE_*`).

### Findings (all reproduced)
1. **Binds all interfaces by default.** `app.listen(port)` with `PORT || 3000`; no HOST option or env. `ss -ltnpH` shows `*:38112`; `/health` answered 200 over the machine's non-loopback address (`169.254.120.183`); stderr says `Postoria MCP server listening on http://0.0.0.0:38112/mcp`. README calls this "Local HTTP endpoint http://localhost:3000/mcp".
2. **Origin allow-list is off unless `ALLOWED_ORIGINS` is set** (default empty; `.env.example` says "Leave empty for local development"). With the default config, `POST /mcp` with `Origin: https://evil.example` and a session is answered 200 (tools/list). The MCP spec asks HTTP servers to validate the Origin header to prevent DNS rebinding. When `ALLOWED_ORIGINS=https://good.example`, evil Origin gets 403 `Origin is not allowed.` and the good one 200.
3. **`/health` skips the Origin check even when configured.** `app.get('/health')` is registered before the Origin middleware: with `ALLOWED_ORIGINS=https://good.example`, `GET /health` with `Origin: https://evil.example` returns 200 `{"status":"ok"}`.
4. **Malformed JSON body returns an HTML stack trace with filesystem paths.** `express.json({limit:'2mb'})` sits in front of every route; `POST /mcp` with `{bad json` (even unauthenticated) returns 400 `text/html` containing `SyntaxError ... at parse (<install>/node_modules/body-parser/lib/types/json.js:96:19)` and the full stack, which is also written to stderr. A >2 MB body returns 413 HTML `PayloadTooLargeError` with the stack. JSON-RPC clients get HTML instead of a JSON-RPC error.
5. **`X-Forwarded-Host` is trusted and reflected.** 401 `WWW-Authenticate` for `X-Forwarded-Host: evil.example` becomes `Bearer resource_metadata="https://evil.example/.well-known/oauth-protected-resource/mcp"`. With `OAUTH_AUTHORIZATION_SERVER` set, `GET /.well-known/oauth-protected-resource/mcp` with that header returns `{"resource":"https://attacker.example/mcp",...}`.

### Observations (not counted as findings)
- A session created with bearer `pst_live_fakeAAA` could be driven with a different bearer `pst_live_otherUSER`; the upstream mock received `Authorization: Bearer pst_live_otherUSER`, so the token used is always the calling request's, but the session id is not bound to the credential that created it.
- Any string starting with `pst_live_` passes the MCP-layer check and is only validated by the Postoria API downstream.
- `/mcp` requires `Authorization: Bearer` before session lookup (401 with JSON-RPC `-32002` + `WWW-Authenticate`); unknown session 404 `-32001`; POST without session and not initialize 400 `-32000`; `DELETE /mcp` closes the session (next call 404).
- OPTIONS `/mcp` returns 200 with `Allow: POST,GET,HEAD,DELETE` and no CORS headers (browsers cannot read cross-origin responses).
- `MCP_PATH=mcp` (no leading slash) yields stderr `http://0.0.0.0:38114mcp` and 404 at `/mcp`; `getProtectedResourceMetadataPath` normalises the slash, the routes do not.
- 13 of 28 tools have no annotations (including `delete_post`, `publish_post_now`, `schedule_post`, `add_post_to_queue`, `upload_media_from_file`); 0 outputSchema. `delete_post` description says it is destructive but carries no `destructiveHint`.
- Signed-URL upload PUT sends no `Content-Type` header (`upload_media_from_file`, stdio).

### Suggested fixes
- Default HTTP listen host to `127.0.0.1` with a `HOST` override, and say so in stderr / README.
- Treat an empty `ALLOWED_ORIGINS` as "reject any request carrying an Origin header" (or require the env in HTTP mode) and register the Origin middleware before `/health` and the metadata route.
- Add an Express JSON error handler that returns a JSON-RPC error and never sends `err.stack` or `err.message` with paths; set `NODE_ENV=production` behaviour explicitly.
- Only trust `X-Forwarded-Host` / `X-Forwarded-Proto` when `OAUTH_PROTECTED_RESOURCE_URL` / `MCP_PUBLIC_URL` is unset AND an explicit `TRUST_PROXY` flag is on; otherwise use the configured public URL.

### Evidence
- `findings/postoria-app__postoria-mcp-server.transport.txt`
- `tmp/c498/proj/probe_http.py` -> `tmp/c498/proj/probe_http.json`
- `tmp/c498/proj/probe_stdio.py` -> `tmp/c498/proj/probe_stdio.json`
- Private report draft: `tmp/c498_private_report.md` (to contact@postoria.io; not sent)
