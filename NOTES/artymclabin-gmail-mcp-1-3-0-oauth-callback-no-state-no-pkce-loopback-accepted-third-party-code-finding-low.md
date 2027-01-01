# @artymclabin/gmail-mcp 1.3.0 — OAuth `auth` callback without `state` or PKCE (finding low)

**Verdict:** finding (low) — probed on Node 22.24.0 (Linux). One upstream issue filed: https://github.com/ArtyMcLabin/Gmail-MCP-Server/issues/71.

## What it is

- npm `@artymclabin/gmail-mcp` 1.3.0 — "Lean Gmail MCP server with auto authentication support (maintained fork of GongRzhe/Gmail-MCP-Server)". MIT, author Arty McLabin, ESM, bin `gmail-mcp` → `./dist/index.js`, engines node >=20, `mcpName` io.github.ArtyMcLabin/Gmail-MCP-Server.
- Deps: `@modelcontextprotocol/sdk` ^1.27.1 (resolved 1.32.3), `googleapis` ^129.0.0, `google-auth-library` ^9.4.1 (9.15.1), `nodemailer` ^10.6.1 (10.6.11), `open` ^10.0.0, `zod` ^4.6.7, `email-addresses`, `mime-types`.
- 6 versions since 2026-07-10; latest 1.3.0 published 2026-12-31T12:13:47Z; 17 files, 182,088 B unpacked; tarball 41,523 B, sha1 `4def04783ce610c05a482243ce84a4eb2ac1e849` = `dist.shasum`, sha256 `4e0f7fe3f8228f83b35e2eb681c92bb73d7b3ce20344bdd559fb8614337ee9aa`. Weekly downloads 2026-12-25..31 = **1338** (35/54/207/165/239/121/517).
- Repo ArtyMcLabin/Gmail-MCP-Server: public, 262 stars, 68 forks, default `main`, has_issues true, not archived, MIT, pushed 2026-12-31T12:16:56Z; **no SECURITY.md** (root and `.github/` both 404), GitHub private vulnerability reporting disabled; 2 open issues before this report (Docker support #45, default-format #61). Fixed earlier this week: arbitrary file write #57 → PR #66.

## Transport surface

- **The MCP server is stdio only**: `Server("gmail", "1.0.0")` over `StdioServerTransport`, capabilities `tools` only (`prompts/list` and `resources/list` → -32601). No HTTP/SSE transport, no listener while serving.
- Config: `GMAIL_OAUTH_PATH`, `GMAIL_CREDENTIALS_PATH` (defaults `~/.gmail-mcp/gcp-oauth.keys.json` and `credentials.json`), `GMAIL_MCP_TOOL_PREFIX` or `--tool-prefix`; subcommands `auth`, `doctor`. Credentials are written with mode 0600, the config dir 0700; `loadCredentials` copies a `gcp-oauth.keys.json` found in the cwd into the config dir (documented).
- With no OAuth keys: still starts, still lists tools, every `tools/call` returns `isError: true` "Gmail is not connected: OAuth keys file not found at …" (deliberate, PR #67 — lets directories introspect `tools/list`). Unknown tool and scope-gated tool return plain text (no `isError` flag).
- **30 tools** with the default stored scopes (`gmail.modify`, `gmail.settings.basic`); `delete_email` / `batch_delete_emails` need `gmail.full` and are hidden unless that scope was granted. **Every tool carries MCP annotations** (30/30: 11 `readOnlyHint`, 9 `destructiveHint`); 0 with `outputSchema`.
- `download_attachment` confines writes: filename is `path.basename`-sanitised (200-byte cap) and the resolved path must stay under `savePath` (live: `filename: "../../tmp/c464_evil.txt"` → `c464_evil.txt` inside `savePath`; metadata filename `../../evil.txt` → `evil.txt` inside `savePath`). `download_email` writes `${messageId}.${format}` under `savePath` without a separate containment check, but only after Gmail accepted the message id, so no traversal input reaches the write.
- `read_email`, `download_attachment`, `download_email`, `get_thread` are marked `readOnlyHint: true` although two of them write files to disk (observation).

## Finding (low) — the `auth` subcommand's loopback OAuth callback has no `state` and no PKCE

While `auth` waits for the browser redirect it runs a one-shot HTTP listener on `127.0.0.1` and `::1` (port from the callback URL, default 3000, path `/oauth2callback`). `onRequest` accepts **any** request whose URL starts with that path and carries a `code` parameter; nothing in the request is compared with a value this run generated.

Live evidence (`probe_auth464.mjs` → `auth_probe.out`; real `dist/index.js auth http://localhost:8464/oauth2callback`, stub OAuth keys, token endpoint stubbed by the `https.request` hook):

1. The printed authorization URL has query keys `access_type, prompt, scope, response_type, client_id, redirect_uri` — **no `state`, no `code_challenge`, no `code_challenge_method`**. (google-auth-library 9.15.1 `generateAuthUrl` does not add a `state` by itself.)
2. Listener bound: `127.0.0.1:8464` and `[::1]:8464`.
3. A plain `GET /oauth2callback?code=THIRD-PARTY-CODE-464` from another process (a code this run never requested) → `200 Authentication successful! You can close this window.`; the server POSTed to `https://oauth2.googleapis.com/token` with body `client_id=…&code_verifier=&code=THIRD-PARTY-CODE-464&grant_type=authorization_code&redirect_uri=…&client_secret=…`; `credentials.json` was rewritten from the pre-existing `ORIGINAL-ACCESS`/`ORIGINAL-REFRESH` pair to the exchange result; stdout printed `Credentials written to …`, `Authentication completed successfully`, exit code 0.
4. A single `GET /oauth2callback` with no `code` → `400 No code provided` and the auth process exits 1 with `Server error: Error: No code provided`. A GET to any other path gets **no response at all** (client times out).

Why it matters: locally the listener is loopback-only, but during `auth` anything on the machine — or a web page open in the browser (`<img src="http://localhost:3000/oauth2callback">`) — can reach it. In the documented "Cloud Server Authentication" setup (`auth https://<domain>/oauth2callback` behind a reverse proxy forwarding to local port 3000, see `docs/installation.md`) anyone on the internet who can reach that domain reaches the listener for the whole consent window. Without `state`, a callback the run never initiated is indistinguishable from the real one: if the delivered code was issued for the same OAuth client (someone consenting with their own Google account), the server stores that account's tokens; with any other code the sign-in fails. Not observed end-to-end with a real Google code (no real account was used); the acceptance and the credentials rewrite above are observed. Suggested fix: random `state` per run + reject mismatching callbacks (400, keep waiting), optional PKCE via `generateCodeVerifierAsync` + `code_verifier` in `getToken`, and 404 for non-callback paths.

## Method notes

- Stdio probe `probe_stdio464.mjs` → `probe_run.out`: Node 22.24.0, minimal env, `HOME=/tmp/c464_fakehome`, `netlog_pass2.mjs` intercepts `fetch` and `node:http(s).request` for non-loopback hosts (googleapis uses node-fetch → `https.request`), logs URL/method/headers/body and answers `{}` (or canned Gmail payloads for `/messages/msg1` and `/attachments/`).
- A: no keys — initialize protocol 2025-11-25, serverInfo gmail 1.0.0, 30 tools listed, `read_email` isError true, unknown tool plain text error, prompts/resources -32601, no outbound request.
- B: stub keys + credentials — `read_email {messageId:"msg1"}` → `GET https://gmail.googleapis.com/gmail/v1/users/me/messages/msg1?format=full` with `Authorization: Bearer fake-access-464`; attachment download → `GET …/messages/msg1/attachments/att-1`.
- Not exercised: real Google OAuth consent / real Gmail API, `doctor` against Google, Node 20/24, Windows/macOS, Docker.
