# `kano-agent-bridge-mcp` 0.1.1: loopback-only Streamable HTTP bridge with Host + Origin guards, a mandatory bearer token and a fail-closed unpaired start (751/week)

**Claim.** `kano-agent-bridge-mcp` 0.1.1 is the MCP/REST side of Kano Agent Bridge (npm; MIT; 3 versions since 2026-12-25, 0.1.1 published 2026-12-29; 50 files, 211,892 B unpacked, tarball 46,003 B sha256 `ef0e8c25…`; bin `kano-agent-bridge-mcp` → `dist/cli.js`; repo flying2835-dev/kano-agent-bridge, 4 stars, 0 open issues, no SECURITY.md, pushed 2026-12-29). The daemon is an HTTP bridge, and it does the transport checks explicitly: it binds `127.0.0.1` only, rejects any `Host` that is not `127.0.0.1` / `localhost` / `::1` (or that names a different port) on every HTTP request and every WebSocket upgrade, rejects non-loopback `Origin` on `/mcp`, `/api/v1/*` and `/bridge/canvas`, requires a timing-safe Bearer master token (canvas token refused on master endpoints), fails closed with 503 while unpaired, and only mints tokens with the explicit `--standalone` / `--allow-headless-without-kano` flags.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; installed from the npm tarball into `/tmp/c328/app`; three runs on ports 39231–39233 with a throwaway HOME).**

| # | action | result |
|---|---|---|
| A | unpaired (`--port 39231`, no tokens) | `ss` → `127.0.0.1:39231` only; `GET /api/v1/health` → 200 `{ok, version 0.1.1, paired:false}`; with `Host: evil.example:39231` → **403 HOST_FORBIDDEN**; `POST /mcp` initialize → **503 BRIDGE_UNPAIRED**; `Origin: https://evil.example` → **403 ORIGIN_FORBIDDEN**; `/api/v1/status`, `/api/v1/tools` → 503 |
| B | paired (`KANO_BRIDGE_TOKEN`/`KANO_BRIDGE_CANVAS_TOKEN`), no token | `POST /mcp` → **401** Missing Bearer token; `/api/v1/status`, `/api/v1/tools` → 401 |
| C | paired, canvas token on `/mcp` and `/api/v1/*` | **401** "Canvas-scoped token is not permitted on master MCP/REST/Kano endpoints" |
| D | paired, master token | initialize → 200, `mcp-session-id`, SSE result `kano-agent-bridge 0.1.1`, protocolVersion 2025-06-18; `tools/list` → **32 tools** (`kano_control_app`, `kano_download_model`, `canvas_run`, `canvas_screenshot`, `comfy_run_api_workflow`, …); REST `kano_get_status` → 200 |
| E | paired, master token + `Origin: https://evil.example` or `Host: evil.example:39232` | **403** on initialize, `tools/list`, and `OPTIONS /mcp`; no `Access-Control-*` header on any response |
| F | LAN address `http://<lan-ip>:39232/api/v1/health` | connection refused; `config.json` written `0600` |
| G | `--standalone` (no tokens passed) | binds `127.0.0.1:39233`, mints two 64-hex tokens, still answers 401 to an unauthenticated `/mcp` |

**Where it comes from.**

- `dist/http-server.js`: first line of the request handler is `guard.assertValidHost(req.headers.host)`; `/mcp` and `/api/v1/*` then call `guard.assertValidCanvasOrigin(req.headers.origin)` and `guard.assertMasterAuth(req.headers)`; `/bridge/kano/*` and the `/bridge/kano` upgrade call `assertMasterAuth({requireStrictAuth:true})`; `server.listen(config.port, '127.0.0.1', …)`; no CORS header is set anywhere; `upgrade` runs `assertValidHost` first.
- `dist/security.js`: `LOOPBACK_HOSTS = {127.0.0.1, localhost, ::1}`, `parseHostHeader`, `assertValidHost` (port must match), `assertValidCanvasOrigin` (empty allowed, else http/https loopback), `safeTokenEqual` (length + `crypto.timingSafeEqual`), `assertMasterAuth` (unpaired → 503, canvas token refused, wrong token → 401).
- `dist/config.js`: tokens are auto-minted only under `--standalone` / `--allow-headless-without-kano`; `saveBridgeConfigAtomic` writes `config.json` with mode `0o600`.
- `dist/mcp-handler.js`: `StreamableHTTPServerTransport({ sessionIdGenerator: () => crypto.randomUUID(), onsessioninitialized })` behind the guards above; unknown session → 404, non-initialize without session → 400.
- `dist/canvas-hub.js` L101: canvas WebSocket token checked on the first message (`verifyCanvasToken`), close 4003 on mismatch; `dist/cli.js` prints a `[SECURITY WARNING]` when `--allow-no-auth` or `--allow-headless-without-kano` is on.

**Notes.**

- (1) Verdict: clean (probed). The three classic transport holes (all-interface bind, missing Host/Origin check, missing credential) are all closed by default, and an unpaired daemon serves nothing but `{ok, version, paired}`.
- (2) Observations, not findings: the ORIGIN_FORBIDDEN message text says "not allowed on /bridge/canvas" even when thrown for `/mcp`; `/api/v1/health` answers unauthenticated (only `ok`, `version`, `paired`); paired mode persists the two tokens in plaintext in the 0600 config file; package is five days old with 4 stars.
- (3) Upstream state: MIT, 4 stars, 0 open issues, pushed 2026-12-29, no SECURITY.md; no finding, nothing filed.
- (4) Not exercised: `--stdio` proxy mode end to end, Kano plugin and canvas WebSocket flows, ComfyUI calls, mutating tools, the `--allow-no-auth` / `--allow-headless-without-kano` paths beyond their warning strings, Windows/macOS, other Node versions.

**Verdict: clean (probed).** Loopback bind, Host check on every request and upgrade, loopback-or-empty Origin on `/mcp` and `/api/v1/*`, mandatory timing-safe bearer with master/canvas scope separation, 503 while unpaired.

**Evidence.** `findings/kano-agent-bridge-mcp.transport.txt`; probe `tmp/c328/probe.py`; output `tmp/c328/probe_out.txt`; server logs `tmp/c328/kmcp_{u,p,s}.{out,err}`; static copy `tmp/c328/kano-agent-bridge-mcp/package/`; installed copy `/tmp/c328/app/node_modules/kano-agent-bridge-mcp/`.