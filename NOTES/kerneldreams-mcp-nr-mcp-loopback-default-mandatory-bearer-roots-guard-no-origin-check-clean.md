# `@kerneldreams/mcp` 0.1.0 (`nr-mcp`): loopback-only by default, bearer mandatory on `/mcp`, `/agent` and `/agent/<session>` (timing-safe compare, header only), 32+ char connector path secret for `/c/<secret>/mcp`, roots guard enforced on every file/exec tool — no Origin/Host check, clean (20/week)

**Claim.** `@kerneldreams/mcp` 0.1.0 (`nr-mcp`) is the machine side of KernelDreams' agent stack: one process that offers `read`, `ls`, `find`, `grep`, `write`, `edit`, `apply_patch`, `exec`, `process` over MCP Streamable HTTP on `POST /mcp` (JSON replies), a host-agent SSE channel on `GET /agent` + `POST /agent/<session>`, and an optional header-less connector entry at `POST /c/<secret>/mcp` (npm; MIT; 2 versions, `0.1.0` published 2026-11-17; 25 files, 67,154 B unpacked, shasum `6e3858bd…`; bin `nr-mcp` → `dist/cli.js`; deps `@kerneldreams/chat-store`, `@kerneldreams/host-agent`, `@kerneldreams/tools` 0.1.0; repo KernelDreams/kd public, MIT, 0 stars, 0 open issues, created 2026-11-17, no SECURITY.md). `nr-mcp init` writes `~/.config/nr-mcp/config.md` mode `0600` with a fresh `randomBytes(32)` base64url token; `nr-mcp serve` listens on `127.0.0.1:7890` by default (`$listen` in the config). The token is read only from `Authorization: Bearer`, compared with `timingSafeEqual`; the connector secret (forced ≥ 32 chars) is compared the same way on `/c/<secret>/mcp`, and without `$connector` that route does not exist (404).

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; registry tarball installed into `/tmp/c338/app` with `--ignore-scripts`; `HOME=/tmp/c338/home node dist/cli.js init --name=probe --roots=/tmp/c338/home/work --port=39810 --listen=127.0.0.1`, then `serve`).**

| # | action | result |
|---|---|---|
| A | `nr-mcp init` then `serve` | config file `-rw-------` (364 B), token length 43; startup log `probe: http://127.0.0.1:39810 · корни /tmp/c338/home/work · тулы read, ls, find, grep, write, edit, apply_patch, exec, process · коннектор /c/***/mcp` (no secret); `ss` → **`127.0.0.1:39810`** only |
| B | `GET /health` (no auth; also `Host: evil.example:39810`, `?x=1`) | **200** `{"ok":true,"host":"probe","platform":"linux","arch":"x64","version":"0.1.0","tools":[...9 names...]}`; `/health/` → 404 |
| C | `POST /mcp` initialize no auth / wrong bearer / lowercase `bearer` / `Bearer Bearer <token>` / `Basic <token>` / `?token=<token>` | **401** every time, `{"error":"unauthorized"}` |
| D | `POST /mcp` initialize `Bearer <token>` | **200** JSON, `mcp-session-id` (UUID), `serverInfo nr-mcp 0.1.0`, protocol `2025-06-18`, instructions name the roots; `notifications/initialized` → **202** |
| E | `tools/list` (auth) | **200**, **9 tools**: read, ls, find, grep, write, edit, apply_patch, exec, process (full inputSchemas) |
| F | `tools/call read` `/tmp/c338/outside/secret.txt`, `../../outside/secret.txt`, `link.txt` (symlink out), `ls /etc`, `write` outside, `exec workdir=/tmp/c338/outside`, `apply_patch` `+++ ../../outside/p.txt` | **200 `isError:true`** "outside the roots of probe" for every escape; `read a.txt`, `grep hello`, `exec "echo hi && ls"` work; unknown tool → `isError` |
| G | `POST /mcp` auth + `Origin: http://evil.example`; auth + `Host: evil.example:39810` | **200** `{"result":{}}` — no Origin/Host check (no credential is accepted from them; auth is still the bearer) |
| H | `OPTIONS /mcp` Origin evil, no auth / with auth | **401** / **405** `allow: POST, DELETE` — no CORS headers anywhere → browser preflight fails |
| I | `GET`, `PUT /mcp` auth; bad JSON; empty body | **405** `allow: POST, DELETE`; **400** `-32700 Parse error` |
| J | batch `[initialize, ping]` (auth) | **200** JSON array + `mcp-session-id` |
| K | `GET /agent` no auth; auth | **401**; **200** `text/event-stream` first event `hello` `{version 0.2.0, os, arch, node, home, realHome, caps, roots, session, host}` (home/roots only after auth) |
| L | `POST /agent/<sid>` auth `ping` / bad op / no auth / unknown sid / after stream closed | **200** `{ok:true}` / **200** `{ok:false, not_supported}` / **401** / **404** / **404** (`no agent session`) |
| M | `POST /c/<wrong>/mcp`; `POST /c/<correct>/mcp` initialize + `tools/list`; `GET /c/<correct>/mcp`; `/c/<correct>/mcp/`, `/c/<correct>%2fmcp`, `/c/../mcp` | **404**; **200** + **200** (same MCP, no bearer) ; **405**; **404** each |
| N | `POST /mcp` with `?token=<token>` in the query only | **401** — query tokens are not read |
| O | `DELETE /mcp` auth + sid / no auth; `DELETE /c/<correct>/mcp` | **200** / **401** / **200** |
| P | `POST /health`, `/health/`, `/HEALTH`, `/`, `/nope`, `/mcp/../health`, `/agent/` | **404** `{"error":"not_found"}`; `/MCP`, `//mcp`, `/mcp/` → **404** |

**Where it comes from.**

- `dist/config.js:54-80`: `$token` required (empty → error), `$policy` only `auto`, `$connector` ≥ 32 chars if present, `$listen` default `'127.0.0.1'`, `$port` default 7890, roots default `[home]`; `configTemplate` written mode `0600` (`dist/cli.js:49`).
- `dist/server.js:23-29` `sameToken` = length + `timingSafeEqual(Buffer('Bearer ' + token))`; `samePath` the same for the connector; `:34` `safeUrl` masks `/c/<secret>` in logs.
- `dist/server.js:148-160`: `/health` before auth (GET only); then `authed = sameToken(req.headers.authorization, cfg.token)`; `/mcp` → authed ? mcp : 401; `/c/<secret>/mcp` → `samePath` else 404; `/agent` GET and `/agent/<session>` POST → authed else 401; everything else 404.
- `dist/server.js:76-90` `mcp()`: GET → 405, DELETE kills the session's processes, POST only; `readBody` caps 64 MB; batch allowed; `session = sid ?? (initializing ? randomUUID() : 'mcp')`; responses are `application/json` (allowed by Streamable HTTP).
- `dist/mcp.js:10-18` `outside()` only inspects `path` and `workdir`; but every filesystem call goes through `guardFs` (`dist/roots.js:57-77`) which runs `guard.check` (resolve + realpath of the existing prefix) on every path — confirmed for read/ls/write/apply_patch and for exec's workdir; `exec` itself runs a shell in the root with `$deny: []` by design ("страховка, не защита", `dist/config.js:9`).
- `README.md` routes table: `/health` no token, `/mcp` bearer, `/agent` bearer, `/c/<secret>/mcp` connector secret, `DELETE` kills session processes; config docs say `$listen: 0.0.0.0` when behind a tunnel.

**Notes.**

- (1) Clean, not a finding: loopback default, token only from `Authorization: Bearer` with `timingSafeEqual`, fail-closed 401 on `/mcp`, `/agent`, `/agent/<session>` (including OPTIONS and bare `GET /mcp` without auth), connector route absent unless a 32+ char secret is configured and 404 for wrong/encoded/traversal variants, roots guard blocks absolute, `..`, symlink and patch escapes, no CORS headers and preflight fails (401/405).
- (2) Observations, not findings: no Origin/Host check and no DNS-rebinding protection (a browser can't attach `Authorization: Bearer` without a passing preflight, and text/plain POST gets 401, so only authenticated clients are affected); `GET /health` without auth discloses host name, platform, arch, version and the tool-name list (documented); Node strips trailing whitespace from header values so `Bearer <token> ` passes; `exec` is a full shell inside the root with `$deny: []` and no approvals (`policy: auto`) — the bearer is full machine access by design; `$listen: 0.0.0.0` accepted with no startup warning; `DELETE /mcp` kills the session's processes; non-initialize calls without a session share the literal session id `mcp`.
- (3) Not exercised: `$hub`, `$stdio_<name>` child MCPs, `runz` tools, `$deny` masks, `$listen: 0.0.0.0`, the bun single-file binaries, Windows/macOS, real Tunnel/Access gateway in front of `/c/`.
- (4) Nothing reported upstream: no defect, clean verdict; repo has no SECURITY.md, no open issues.

**Verdict: clean (probed).** `nr-mcp` binds `127.0.0.1:7890` by default and fails closed without the header bearer (or the connector path secret) on every route except the documented keyless `GET /health`; the roots guard held on absolute, relative, symlink and patch escapes.

**Evidence.** `findings/kerneldreams-mcp.transport.txt`; probe `tmp/c338/probe.py` → `tmp/c338/probe_out.txt`, `tmp/c338/probe2.py` → `tmp/c338/probe2_out.txt`; server logs `tmp/c338/srv.out`, `tmp/c338/srv.err`; installed copy `/tmp/c338/app/node_modules/@kerneldreams/mcp/`; registry metadata `tmp/c338_npm.json`; GitHub `tmp/c338_gh_repo.json`, `tmp/c338_gh_root.json`.