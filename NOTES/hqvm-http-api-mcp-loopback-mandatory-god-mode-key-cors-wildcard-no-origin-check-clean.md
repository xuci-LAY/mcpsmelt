# `@profullstack/hqvm` 0.1.7: `hqvm serve` is loopback-only (127.0.0.1:7780) and puts a mandatory God Mode key on every /api/v1 route, POST /mcp and the VNC websocket; CORS is wildcard on purpose for the hosted PWA, Origin/Host unchecked beyond the key — clean (291/week)

**Claim.** `@profullstack/hqvm` 0.1.7 is a QEMU VM manager with a CLI, TUI, stdio MCP server, and `hqvm serve` — one HTTP process carrying the JSON API (`/api/v1`), the PWA, a noVNC websocket bridge and a stateless Streamable HTTP MCP endpoint on `/mcp` (npm; MIT; 9 versions since 2026-12-15, 0.1.7 published 2026-12-27; 54 files, 362,824 B unpacked, shasum `57115a8e…`; bin `hqvm` → `dist/cli.js`, Node ≥ 20; deps hono ^4.6.14, @hono/node-server ^1.13.7, @modelcontextprotocol/sdk ^1.12.0, ws ^8.18.0, zod ^3.24.1, @novnc/novnc 1.7.0, @profullstack/hqtui/css/charts; repo profullstack/hqvm public, MIT, 2 stars, 0 open issues, no SECURITY.md — `.github` only has workflows). `hqvm serve` defaults to `127.0.0.1:7780`; the 48-hex-char key comes from `HQVM_KEY` or `~/.config/hqvm/key` (mode 0600), is compared with `timingSafeEqual`, and is required on every `/api/v1/*` route, on `POST /mcp`, and on the VNC websocket upgrade (or a 60 s single-use ticket). `/api/*` and `/mcp` send `Access-Control-Allow-Origin: *` and no Host/Origin check exists outside `/api/auth/coinpay/start`; with the key mandatory, the only keyless routes are `GET /api/health` and `GET /api/auth/status`.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; registry tarball installed into `/tmp/c337/app` with `--ignore-scripts`; `HQVM_KEY=<test key> node dist/cli.js serve -p 39780 -H 127.0.0.1`).**

| # | action | result |
|---|---|---|
| A | start `serve -p 39780 -H 127.0.0.1` | banner `hqvm 0.1.6 listening on http://127.0.0.1:39780` (prints the key in the PWA/API/MCP lines); `ss` → **`127.0.0.1:39780`** only |
| B | `GET /api/health` (no key, with/without `Origin: http://evil.example`) | **200** `{"ok":true,"name":"hqvm","version":"0.1.6"}`, `Access-Control-Allow-Origin: *` |
| C | `GET /api/v1/vms` no key / `bearer <key>` / wrong key / `<key>x` / `?key=wrong` / `?key=` | **401** every time, ACAO `*` |
| D | `GET /api/v1/vms?key=<key>` | **200** `[]` (query-string key accepted) |
| E | `GET /api/v1/vms` Bearer key + `Origin: http://evil.example` (and + `Host: evil.example`) | **200** `[]`, ACAO `*` — Origin/Host not checked |
| F | `OPTIONS /api/v1/vms` Origin evil (`DELETE`, `authorization,content-type`) | **204**, ACAO `*`, allow-methods `GET,POST,PATCH,DELETE,OPTIONS`, allow-headers `authorization,content-type` |
| G | `POST /api/v1/rpc {"op":"host"}` no key / with key; `GET /api/v1/host`, `/api/v1/ops` | no key **401**; with key **200** (`{"result":{hostname,kvm:false,accel:"tcg",…}}`, ops list) |
| H | `GET /api/auth/status` Origin evil | **200** `{"coinpay":{"available":true,"owner":null},"w3bs":null}` + ACAO `*` (no key) |
| I | `GET /api/auth/coinpay/start` (Host `127.0.0.1:39780`) / with `Host: evil.example` | **302** to `https://coinpayportal.com/api/oauth/authorize?...redirect_uri=http%3A%2F%2F127.0.0.1%3A39780%2Fcallback...code_challenge_method=S256` / **400** loopback-only message |
| J | `GET /callback` no state, `?state=abc&code=x` | **302** to `/#signin_error=…expired…` |
| K | `OPTIONS /mcp` Origin evil | **204**, ACAO `*`, allow-headers `authorization, content-type, mcp-session-id, mcp-protocol-version` |
| L | `POST /mcp` initialize no key / wrong key | **401**, `WWW-Authenticate: Bearer`, `{"error":"unauthorized"}` |
| M | `POST /mcp` initialize Bearer key / `?key=` + Origin evil / Bearer + Origin evil / Bearer + `Host: evil.example` | **200** `text/event-stream` (`protocolVersion 2025-06-18`, `serverInfo hqvm 0.1.6`); `tools/list` → **36 tools** |
| N | `POST /mcp` Accept json only / no Accept / `Content-Type: text/plain` / bad JSON | **406** / **406** / **415** / **400** `-32700` |
| O | `GET`, `PUT`, `DELETE /mcp` with key | **405** "Method not allowed." |
| P | WS `/api/v1/vms/x/vnc` no key / bad ticket / other path; `?key=<key>` | **401** / **401** / **401**; key accepted then **409** (no such VM) |
| Q | `/..%2f..%2fetc%2fpasswd`, `/%2e%2e/%2e%2e/etc/passwd`, `/vendor/novnc/..%2f..%2fpackage.json`, `/vendor/hqvm/package.json` | 200 index.html (SPA fallback) / 400 / 404 / 404 — no traversal |
| R | `POST /api/v1/vms/x/__proto__ {}` with key; `GET /system` style unknown paths | **500** `Cannot read properties of undefined (reading 'shape')`; unknown GET → index.html 200 |

**Where it comes from.**

- `dist/server.js:57` `hostName = o.host || process.env.HQVM_HOST || '127.0.0.1'`; `dist/cli.js:240-246` default port 7780, `-H` option, banner printing the key, and the `0.0.0.0|::` warning "The key is God Mode: put TLS in front of it before exposing it to the internet."; `README.md:166-168, 180-183` say `hqvm serve` listens on `127.0.0.1:7780` and the key is full access; `README.md:136-138` says the hosted app at `https://hqvm.pwa.pit.world/app/` "can talk to your server" (why CORS is open).
- `dist/server.js:22-33`: `serverKey()` = `HQVM_KEY` or generated `hqvm_` + `randomBytes(24)` kept at `~/.config/hqvm/key` mode `0600`; `same()` = length check + `crypto.timingSafeEqual`.
- `dist/server.js:65`: `app.use('/api/*', cors({origin:'*', allowHeaders:['authorization','content-type'], allowMethods:['GET','POST','PATCH','DELETE','OPTIONS'], maxAge:86400}))`.
- `dist/server.js:71` `/api/health`; `:76-92` `loopback` regex + `/api/auth/status` + `/api/auth/coinpay/start` (Host check); `:94-107` `/callback` (state from `pending`, 600 s expiry, PKCE `connect.js:31-50`, owner by `sub`, redirect `/#key=<key>`; the web app strips it from the URL, `web/app.js:127-132`).
- `dist/server.js:110-116`: `/api/v1/*` middleware — `'Bearer '` prefix in `authorization` or `c.req.query('key')`, else 401; `:143` `ops[action].schema.shape` without a guard; `:159` `app.route('/api/v1', v1)`; `:160-171` `/vendor/:pkg/*` (3 known packages only) and SPA fallback `app.get('*')`.
- `dist/server.js:173-206`: `/mcp` branch — `access-control-allow-origin: *` and allow-headers set before auth, `OPTIONS` → 204, Bearer or `?key=` → 401 on mismatch, non-POST → 405, unbounded body read, `new StreamableHTTPServerTransport({sessionIdGenerator: undefined})` (no `enableDnsRebindingProtection`, no `allowedOrigins`), errors → 400 `-32700`.
- `dist/server.js:211-237`: upgrade handler — path must match `/api/v1/vms/:name/vnc`, accepts `?key=` or a 60 s single-use ticket bound to the VM name (`tickets` filled at `:146-152`), 401 otherwise, 409 when the VM socket is missing.
- `dist/version.js:1` `VERSION = '0.1.6'` while `package.json` is `0.1.7` → banner, `/api/health` and host facts report `0.1.6`.

**Notes.**

- (1) Clean, not a finding: loopback-only default with a mandatory, timing-safe 48-hex-char key on every `/api/v1` route, on `POST /mcp` and on the VNC websocket; `-H 0.0.0.0` prints an explicit God-Mode/TLS warning. The wildcard CORS is deliberate (the hosted PWA and the mobile app call a server on another origin) and with the key required a cross-origin page reads only `/api/health` (name/version) and `/api/auth/status` (CoinPay owner display name, w3bs state); everything else is 401 even with `Origin: evil` / `Host: evil`.
- (2) Observations, not findings: no Origin/Host validation on `/api/v1` or `/mcp` (the MCP guidance asks for Origin validation; `/api/auth/status` leaks the owner display name to any page while signed in); the key is also accepted as `?key=` and printed in the CLI banner and the `/#key=` redirect; `0.1.7` reports `0.1.6`; `POST /api/v1/vms/x/__proto__` → 500 TypeError; `/mcp` is POST-only (405 for GET/PUT/DELETE); unknown GET paths return `index.html` 200 (SPA fallback); `/api/v1/vms?key=` style keys can land in browser history/logs.
- (3) Not exercised: real CoinPay sign-in and owner match, a real VM lifecycle (QEMU is not installed in this VM), the noVNC RFB stream through a ticket, `-H 0.0.0.0`, Windows/macOS, Electron/Expo apps, Node 20/22 exactly.
- (4) Nothing reported upstream: no defect, and the repo has no SECURITY.md and no issue templates.

**Verdict: clean (probed).** `hqvm serve` binds `127.0.0.1:7780` by default and fails closed (401) on every `/api/v1/*` route, `POST /mcp` and the VNC upgrade without the key (or a single-use 60 s ticket); CORS `*` and the absent Origin/Host check are by-products of the hosted PWA/mobile app design and do not expose a keyless path beyond `/api/health` and `/api/auth/status`.

**Evidence.** `findings/hqvm.transport.txt`; probe `tmp/c337/probe.py`, output `tmp/c337/probe_out.txt`, server log `tmp/c337/srv.out`, `tmp/c337/srv.err`; installed copy `/tmp/c337/app/node_modules/@profullstack/hqvm/`; registry metadata `tmp/c337_npm.json`; GitHub `tmp/c337_gh_repo.json`, `tmp/c337_gh_root.json`.
