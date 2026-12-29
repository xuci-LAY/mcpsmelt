# `@instantdb/mcp` 1.0.67: a wrong-length `state` or `clientToken` crashes the self-hosted HTTP OAuth server (13,709/week)

**Claim.** `@instantdb/mcp` 1.0.67 is InstantDB's MCP server (npm; Apache-2.0; 3,117 versions since 2025-06-06, 1.0.67 published 2026-08-31; **13,709 downloads** in the week of 2026-12-22 to 12-28, queried 2026-12-30; 175,870 B unpacked, tarball 39,806 B, sha256 `b249c3c6…`; deps express `^4.18.2` → 4.22.3, `@modelcontextprotocol/sdk` `^1.17.2` → 1.32.3; bin `instant-mcp` → `dist/index.js`; repo instantdb/instant, 10,591 stars, package dir `client/packages/mcp`, no SECURITY.md). The default `bin` is stdio (token via `--token`/`INSTANT_ACCESS_TOKEN`). With `SERVER_TYPE=http` it also runs a self-hosted OAuth 2.1 proxy (`/mcp` Streamable HTTP + legacy `/sse`, bearer required, OAuth via Dynamic Client Registration + PKCE, proxying to Instant's platform OAuth). Two of its OAuth route handlers compare attacker-supplied strings with `crypto.timingSafeEqual` **without a length check**. A length mismatch throws `RangeError`, Express 4 does not catch the rejected async handler, and the Node process exits — one unauthenticated request kills the server. The **published** 1.0.67 also interpolates `client_name` unescaped into `/oauth/start`; `main` fixed that in #2928 (`e541bc76e1`, 2026-09-26) but no npm release has shipped since.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm tarball into `/tmp/c323/app`).**

| # | action | result |
|---|---|---|
| A | `SERVER_TYPE=http PORT=7391 SERVER_ORIGIN=http://localhost:7391 … node dist/index.js`, `ss -ltnpH` | `LISTEN 127.0.0.1:7391` (host is `localhost`; `IN_FLY` env → `0.0.0.0` + `trust proxy 2`); no CORS middleware, no Host/Origin check |
| B | `POST /mcp` `initialize` no auth; `Authorization: Bearer at_fake`; `GET /sse` no auth | 401 + `WWW-Authenticate: Bearer …`; 401 `Token not found.`; 401 |
| C | `POST /register` (DCR, no auth) `client_name: "<script>alert(document.domain)</script><img src=x onerror=alert(1)>"` | **201**, `client_id 28a42c69-…` |
| D | `GET /authorize?response_type=code&client_id=…&redirect_uri=http://localhost:9999/cb&code_challenge=…&code_challenge_method=S256&state=…` | 302 → `/oauth/start`, `Set-Cookie: __session=_imcp_…; Path=/oauth; HttpOnly; SameSite=Lax` |
| E | `GET /oauth/start` with that cookie | 200 HTML contains the raw `<script>…` and `<img … onerror=alert(1)>` in `<title>` and `client-name` (1.0.67; main escapes it) |
| F | `POST /oauth/redirect-from-start` (cookie, `clientToken=x`) | no response; log `RangeError: Input buffers must have the same byte length` at `oauthRedirectFromStart` (`dist/oauth-service-provider.js:516`, `ERR_CRYPTO_TIMING_SAFE_EQUAL_LENGTH`) → **process exited** |
| G | new process: `/register` → `/authorize` → `/oauth/start` → `GET /oauth/external-redirect?code=abc&state=x` (cookie) | no response; `RangeError … at oauthExternalRedirect` (`dist/oauth-service-provider.js:564`) → **process exited** |
| H | `OPTIONS /mcp` `Origin: https://evil.example`; `GET /` `Host: evil.example` | 200 `Allow: POST,GET,HEAD,DELETE`, no `Access-Control-Allow-*`; 200 (Host not checked, but `/mcp` needs a bearer) |
| I | `POST /messages?sessionId=abc` (legacy SSE endpoint, no bearer) | 400 `No transport found for sessionId` (UUID session lookup; not reachable without a live session) |

No Instant app was available, so a local stub answered `POST /admin/query` and `/admin/transact` in memory (a fetch preload rerouted `api.instantdb.com`); both crashes occur inside `@instantdb/mcp`'s own route handler. The servers were killed afterwards (`ss -ltnpH` back to 19). Not tested: a real InstantDB app end to end, `IN_FLY=1` deployment, other Node versions, Windows/macOS.

**Where it comes from (main 2026-12-30, `client/packages/mcp`).**

- `src/oauth-service-provider.ts` L703-710 — `if (!req.body.clientToken || !crypto.timingSafeEqual(Buffer.from(req.body.clientToken, 'utf-8'), Buffer.from(redirect.clientToken, 'utf-8')))`; L788-794 — same for `state` vs `redirect.state`.
- L838-846 and L863-869 — `POST /oauth/redirect-from-start` and `GET /oauth/external-redirect` are plain `async` handlers with no `try/catch`; `package.json` has `express ^4.18.2` (Express 4 → unhandled rejection → Node exit).
- `/register` and `/authorize` come from the SDK's `mcpAuthRouter` and are unauthenticated by OAuth design; an attacker uses their own flow's cookie, so no victim or credential is needed.
- `src/index.ts` L577-584 / L588 — `PORT` default 3123, `host = IN_FLY ? '0.0.0.0' : 'localhost'`, `SERVER_TYPE === 'http'`.
- L492/L495 — `escapeHtml(…)` on main (added in #2928, `e541bc76e1`); published 1.0.67 `dist/oauth-service-provider.js` L326-328 has no escaping.

**Notes.**

- (1) Verdict: finding (medium). The auth posture is otherwise clean (bearer required on `/mcp` and `/sse`, loopback bind by default, no CORS headers) — but the HTTP mode is meant to be put behind a reverse proxy, where any anonymous visitor can crash it repeatedly. Same class as earlier process-crash findings (medium).
- (2) The XSS half is already fixed on main (#2928) and was not reported as a separate item; 1.0.67 (latest) still has it only because no release followed.
- (3) Equal-length wrong tokens return 400 cleanly — it is only the length mismatch that throws. A refresh-token reply also returns a negative `expires_in` (`Math.floor((Date.now() - expiresAt) / 1000)`); already tracked upstream as #2962, not repeated here.
- (4) Upstream: issue instantdb/instant#2967 filed 2026-12-29T21:18:39Z (open, public; repo has no SECURITY.md). Suggested fix: length-check (or hash) before `timingSafeEqual`, catch async handler rejections (or Express 5), and cut a release containing #2928.

**Verdict: finding (medium).** `@instantdb/mcp` 1.0.67 in `SERVER_TYPE=http` mode lets an unauthenticated caller end the Node process with one OAuth-callback request whose `state` or `clientToken` differs in length; the published version also still serves the unescaped `client_name` fixed on main.

**Evidence.** `findings/instantdb-mcp.transport.txt`; probe `tmp/c323_probe.py`, `tmp/c323_probe2.py`, outputs `tmp/c323_probe_D.txt`, `tmp/c323_probe_E_crash2.txt`; stub `tmp/c323_mock_instant.mjs`, preload `tmp/c323_preload.mjs`; rendered page `tmp/c323_oauth_start.html`; crash logs `tmp/c323_server_after_crash1.log`, `tmp/c323_server_after_crash2.log`; upstream source `tmp/c323_client_packages_mcp_src_oauth-service-provider.ts`, `tmp/c323_client_packages_mcp_src_index.ts`; issue `tmp/c323_issue_body.md`, `tmp/c323_issue_req.json`, `tmp/c323_issue_resp.json`.