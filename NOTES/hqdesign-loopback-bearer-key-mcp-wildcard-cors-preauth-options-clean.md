# `@profullstack/hqdesign` 0.1.0 (`hqdesign serve`): loopback web app + API + MCP on 127.0.0.1:4747, random bearer key on every data route, `/mcp` answers `ACAO: *` and pre-auth `OPTIONS 204`, no Host/Origin check — clean (probed) (42/week)

**Claim.** `@profullstack/hqdesign` 0.1.0 ships a CLI, TUI, stdio MCP (`hqdesign mcp`) and an opt-in HTTP server (`hqdesign serve`, default `127.0.0.1:4747`) that serves the web app, `/api/v1/*` and `POST /mcp` from one process. npm; MIT; `0.1.0` published 2026-12-15; 35 files / 161,411 B unpacked, shasum `b07c97c2…`; bin `hqdesign` → `dist/cli.js`; node >=22; 10 deps (`hono`, `@hono/node-server`, `@modelcontextprotocol/sdk` ^1.12.0, `zod`, `commander`, `@profullstack/css`, `@profullstack/hqtui`, `@profullstack/modern-css`, `@profullstack/ai-providers`); repo profullstack/hqdesign public, MIT, 0 stars, created 2026-12-15, no SECURITY.md.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm i @profullstack/hqdesign@0.1.0 --registry=https://registry.npmjs.org` into `/tmp/c349/app`, 104 packages; `hqdesign serve -p 38481 --host 127.0.0.1` with fresh HQDESIGN_HOME/HQDESIGN_CONFIG).**

| # | action | result |
|---|---|---|
| A | start + `ss` (`tmp/c349/probe2_out.txt`) | listens `127.0.0.1:38481` only (default port 4747, default host 127.0.0.1); server pid owns 1 LISTEN socket and 1 TCP socket total; VM-wide listeners 19 → 20 → 19 after stop |
| B | static read `dist/server.js` (169 lines) | `serverKey()` = `HQDESIGN_KEY` env, else `~/.config/hqdesign/key` (0600), else `crypto.randomBytes(24).toString('base64url')`; constant-time compare (`timingSafeEqual`); `/api/v1/*` middleware requires `Authorization: Bearer` or `?key=`; `/mcp` requires the same key; no `Host`/`Origin` read anywhere in `dist/*.js` |
| C | unauthenticated probes (`tmp/c349/probe_out.txt`) | `GET /api/health` → 200 `{"ok":true,"name":"hqdesign","version":"0.1.0"}`; `GET /api/v1/ops` → 401; `GET /api/v1/ops` with `Origin: http://evil.example` → 401; `GET /` → 200 (static web app, 5,402 B); `GET /p/deadbeef/demo/index.html` → 404 (preview token is `sha256('preview:'+key)` truncated to 24 chars) |
| D | `/mcp` CORS and preflight | `OPTIONS /mcp` with `Origin: http://evil.example` → **204 before auth** with `access-control-allow-origin: *` and `access-control-allow-headers: authorization, content-type, mcp-session-id, mcp-protocol-version`; `POST /mcp` with no key → 401 `{"error":"unauthorized"}` also carrying `ACAO: *` and `WWW-Authenticate: Bearer` |
| E | `/mcp` with key + foreign Origin (`tmp/c349/probe_out.txt` #6, #7) | `initialize` → 200 `text/event-stream`, serverInfo `hqdesign` 0.1.0, protocolVersion `2025-03-26`, instructions ~700 chars, `ACAO: *` on the response; `GET /mcp` → 405 `-32000 Method not allowed.` |
| F | tools (`tmp/c349/probe2_out.txt`) | `tools/list` → 20 tools: `styles, style_get, style_save, style_remove, kinds, prompt, projects, project_get, project_create, project_update, project_remove, generate, revise, auto, write, read, restore, lint, shoot, export`; `tools/call no_such_tool` → `isError:true`, text `MCP error -32602: Tool no_such_tool not found`; `tools/call styles` → style list JSON |
| G | Host spoof / query key | `GET /api/health` with `Host: evil.example` → 200 (no Host validation); `GET /api/v1/ops?key=<KEY>` → 200 |

**Where it comes from.**

- `dist/server.js` L20-31 `serverKey()`; L32 `same()` = `crypto.timingSafeEqual`; L43 preview token `sha256('preview:' + key).base64url.slice(0, 24)`.
- L50-56 `app.use('/api/v1/*')`: `Authorization: Bearer` or `c.req.query('key')`; missing or mismatch → 401.
- L105-121 `GET /p/:token/:name/*`: preview token check, then `sendFile` with a sandboxed CSP (`connect-src 'none'; form-action 'none'`); L122-126 `/vendor/*` and the static web app.
- L128-163: only requests whose path is `/mcp` enter the raw handler: `ACAO: *`, allow-headers, `OPTIONS → 204` before the bearer check, 401 JSON + `WWW-Authenticate: Bearer`, non-POST → 405, POST → `StreamableHTTPServerTransport({sessionIdGenerator: undefined})` + `buildMcp()`.
- L164-167 `server.listen(o.port ?? 4747, o.host || '127.0.0.1')`; `dist/cli.js` `serve` `--host` default `127.0.0.1`, any other host prints `listening beyond this machine: anyone with the key can design and delete projects`.
- `dist/mcp.js`: `McpServer({name:'hqdesign', version})` registering every op from `ops`; `hqdesign mcp` uses `StdioServerTransport`.

**Notes.**

- (1) Clean, not a finding: the key is mandatory on every `/api/v1/*` and `/mcp` request and is a random 192-bit value generated on first run (mode 0600) — a DNS-rebound page or a foreign Origin cannot read or call anything without it, and the API paths emit no CORS headers. The unauthenticated surface is `GET /api/health` (name + version) and the static web app shell.
- (2) Observations, not findings: `/mcp` sets `Access-Control-Allow-Origin: *` on every response (including the 401 and the pre-auth `OPTIONS 204`) with no allowance for `Access-Control-Allow-Methods`; neither `Host` nor `Origin` is ever checked; the key is also accepted as `?key=` query on `/api/v1` and `/mcp`; `--host 0.0.0.0` proceeds with only a console warning (all data routes still need the key). None of these bypasses the bearer key.
- (3) Not exercised: `generate`/`revise`/`auto` (need a model key via `@profullstack/ai-providers`), `lint`/`shoot` (spawn headless Chrome), `write`/`project_create` write paths; repo has no SECURITY.md — nothing to report.

**Verdict: clean (probed).** Loopback-only by default, bearer key generated and enforced on every data route (`timingSafeEqual`), external bind warns; `/mcp` wildcard CORS and missing Host/Origin checks noted but not exploitable without the key.

**Evidence.** `findings/hqdesign.transport.txt`; probes `tmp/c349/probe_out.txt`, `tmp/c349/probe2_out.txt`; registry `tmp/c349_npm.json`; GitHub `tmp/c349_gh_repo.json`; source snapshot `tmp/c349/src/package/`. Transport surface entry 163 in `transport_surface.py`.
