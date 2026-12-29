# `mcp-server-gsc` 0.4.0: stdio-only Google Search Console server; its only listener is the `auth login` loopback callback on 127.0.0.1 gated by a 48-hex state + PKCE, and the separate Cloudflare Worker build fails closed without OAuth (9,286/week)

**Claim.** `mcp-server-gsc` 0.4.0 is a Google Search Console MCP server (npm; MIT; 6 versions since 2024-12-04, 0.4.0 published 2026-11-24; 20 files, 127,933 B unpacked, tarball 36,296 B sha256 `acb69fcf…`; bin `mcp-server-gsc` → `dist/index.js`, node >= 18; repo ahonn/mcp-server-gsc, 298 stars, no SECURITY.md, open: issue #20 and PR #21). The CLI is stdio only: no `--transport`, `--port` or `--host` exists, and the server exits 1 before connecting when no credential is configured. Two other surfaces exist: `mcp-server-gsc auth login` opens a loopback OAuth callback on `127.0.0.1:<ephemeral>/oauth2callback` with a 48-hex `state`, PKCE S256, a 5-minute timeout and a `600` token file, and rejects everything else with 404/400; and a separately deployed Cloudflare Worker (`wrangler.toml` main `src/remote.ts`) that returns 500 on `/mcp` unless OAuth client id/secret, `OAUTH_KV` and `ALLOWED_EMAILS` are all set, after which `/mcp` requires an OAuthProvider bearer with scope `gsc`, re-checks `ALLOWED_EMAILS` per call, and validates the Google ID token (iss, aud, exp, nonce, email_verified).

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm tarball into `/tmp/c326/app`; saved-token fake files and a fake Desktop-app client secret JSON for the `auth login` path).**

| # | action | result |
|---|---|---|
| A | `node dist/index.js` with no credentials | stderr "No credentials found…", exit 1, no socket |
| B | stdio `initialize` / `tools/list` / `prompts/list` (fake saved token, read-only scope) | serverInfo `mcp-server-gsc 0.4.0`, protocolVersion 2025-06-18, caps tools+prompts; **15 tools** (all readOnlyHint/idempotentHint/openWorldHint true); 3 prompts; `resources/list` → -32601 |
| C | same with `GSC_ALLOW_WRITE=true` + `webmasters` scope | **19 tools** (the 15 + submit_sitemap, delete_sitemap, add_site, delete_site); instructions grow 666 → 755 chars |
| D | `auth login --client-secret fake.json` | stderr prints Google URL with 48-hex `state`, `code_challenge_method=S256`, `redirect_uri=http://127.0.0.1:40957/oauth2callback`; `ss` → `127.0.0.1:40957` only |
| E | callback: `GET /`, `/oauth2callback?code=abc`, wrong state, wrong state + `Host: evil.example` + `Origin: https://evil.example`, `OPTIONS`, `POST` with wrong state, `/oauth2callback/../` | 404; **400 Invalid state** on every callback variant whatever the Host/Origin or method; 404 on traversal; no `Access-Control-*` header on any response |
| F | callback with the real state but no `code` | 400 "Login failed. Return to the terminal."; login rejects, process exits, socket closed (`ss` back to 19) |

**Where it comes from.**

- `dist/index.js:1-35`: single bin, `StdioServerTransport` only; `auth` subcommand → `runAuthCommand`; missing credentials → `process.exit(1)`.
- `dist/oauth-login.js:50` `server.listen(0, '127.0.0.1', …)`; `:57` `state = randomBytes(24).toString('hex')`; `:64-89` handler: pathname must equal `/oauth2callback` else 404, `state` must match else 400 ("Ignore forged requests"), missing `code` → 400 + reject; `:94` `redirect_uri` is `http://127.0.0.1:<port>/oauth2callback`; `:100-105` `code_challenge` + `CodeChallengeMethod.S256`; `:91` 5-minute timer; `:31-43` `writePrivateJson` mkdir `0o700`, file `0o600`.
- `dist/remote-app.js:13-17` `isOAuthConfigured` (client id + secret + `OAUTH_KV` + non-empty `ALLOWED_EMAILS`); `:110` `app.all('/mcp')` → 500 "OAuth is not configured" (fail closed) when not configured; `dist/remote.js:17-42` `OAuthProvider` (apiRoute `/mcp`, required scope `gsc`, access token 3600 s, refresh 30 d); `:223-227` `handleMcpRequest` re-checks `ALLOWED_EMAILS` → 403; `:42-70` `readGoogleIdentity` (iss ∈ {accounts.google.com, https://accounts.google.com}, aud, exp, nonce, email_verified); `:28` `escapeHtml` on consent page fields.

**Notes.**

- (1) Verdict: clean (probed). No HTTP transport in the CLI, the loopback callback is state-gated (48 hex = 192 bits) with PKCE and refuses every wrong-state request before touching anything, and the Worker build fails closed until all OAuth settings exist.
- (2) Observations, not findings: the callback handler does not check `Host` or HTTP method (the state comparison is the gate; foreign Host/Origin still gets 400); the Worker's `/mcp` CORS defaults to `Access-Control-Allow-Origin: *` unless `CORS_ORIGIN` is set (no credentials mode, calls need a bearer the page cannot read); `auth login` passes `client_secret` into the 0600 token file (Google Desktop-app clients' documented shape); the Dockerfile is a Smithery-generated single-stage run of `node dist/index.js`.
- (3) Upstream state: MIT, 298 stars, push 2026-11-24, no SECURITY.md, CHANGELOG 0.4.0 lists the remote `/mcp` hardening ("no longer allows unauthenticated access"); no finding, nothing filed.
- (4) Not exercised: real Google OAuth consent/token exchange, real Search Console API calls, a Worker deployment on Cloudflare, write tools, Windows/macOS, Node 18–22, upstream `master` after 0.4.0.

**Verdict: clean (probed).** stdio by default with no listening socket; `auth login` binds `127.0.0.1` ephemeral with state + PKCE and 404/400 for everything else; the Worker build returns 500 on `/mcp` until OAuth is fully configured.

**Evidence.** `findings/mcp-server-gsc.transport.txt`; probes `tmp/c326/stdio_probe.py`, `tmp/c326/stdio_probe_w.py`, `tmp/c326/probe.py`; outputs `tmp/c326/stdio_probe_out.txt`, `tmp/c326/probe_out.txt`, `tmp/c326/run/login.err`; package `/tmp/c326/v/package/`; installed copy `/tmp/c326/app/node_modules/mcp-server-gsc/`.