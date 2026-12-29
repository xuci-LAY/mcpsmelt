# `@open-pencil/mcp` 0.19.0: HTTP transport binds 127.0.0.1:7600 with an auto-generated bearer token, a scope-limited client token and a Tauri-only CORS allowlist (51,870/week)

**Claim.** `@open-pencil/mcp` 0.19.0 (npm; MIT; **51,870 downloads** in the week of 2026-12-21 to 12-27, queried 2026-12-29; repo `open-pencil/open-pencil`, 11,708 stars, mono-repo directory `packages/mcp`, MIT, last push 2026-12-28) is the MCP server for OpenPencil, an AI-native design editor. It ships three bins: `mcp` and `openpencil-mcp` (stdio) and `openpencil-mcp-http` (Streamable HTTP for browser extensions and scripts). The HTTP binary binds **loopback only** (`127.0.0.1`, default port 7600, `PORT=0` disables TCP), generates a random 128-bit bearer token when `OPENPENCIL_MCP_AUTH_TOKEN` is unset, and refuses unauthenticated or wrongly-tokenized requests on `/mcp`, `/rpc` and `/files` with 401 + `WWW-Authenticate`. Its CORS allowlist defaults to the three Tauri webview origins, so a foreign `Origin` gets no `Access-Control-Allow-Origin`. Clean (probed); nothing to report.

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `HOME=/tmp/c295/home`, cwd `/tmp/c295/wd`, `OPENPENCIL_MCP_DISCOVERY_PATH=/tmp/c295/disc/mcp.json`).**

| check | observed |
|---|---|
| package | 0.19.0, published 2026-12-24T08:52:52Z (51 versions, first 2026-03-02); MIT; tarball 195,922 B, sha256 `dcd6c6aa7e7056dd4f546a6350ebbc0595b56ed4f959d0eb17d9e76d4eabfcae`, shasum `b2306afb3ab23f00197526860f4e31e51540274a`; 864K unpacked; ships `dist/` **and** `src/` (TypeScript); deps `@modelcontextprotocol/server ^2.0.0`, `hono ^5.0.2`, `@hono/node-server ^2.1.11`, `ws ^8.23.1`, `@open-pencil/* ^0.19.0`; `--version` → `0.19.0` |
| static bind | `src/server/lifecycle.ts` L155: `const host = '127.0.0.1'`; `ts.listen(httpPort, host)`. Default port = `AUTOMATION_HTTP_PORT` = 7600 (`@open-pencil/core` constants); `PORT=0` disables TCP and leaves the Unix socket (`--help` text) |
| static auth | `src/server.ts` L298: token = `OPENPENCIL_MCP_AUTH_TOKEN` if set, else `randomBytes(16).toString('hex')`; `clientToken` derived and scoped to `mcp` only (server token opens `mcp`/`rpc`/`files`/`app`); comparison is sha256 + `timingSafeEqual`; refusal uses the SDK OAuth shape (401 `invalid_token` / 403 `insufficient_scope`). `OPENPENCIL_MCP_AUTH_TOKEN=""` is the only way to disable auth, and prints a stderr warning when TCP is on |
| static CORS | `hono/cors` with `resolveCORSOrigins(OPENPENCIL_MCP_CORS_ORIGIN)`; default = `tauri://localhost`, `http://tauri.localhost`, `https://tauri.localhost` (`src/transport/origins.ts`) |
| static WebSocket | `wireUpgrade` accepts any upgrade, then `src/browser-rpc.ts`: unauthenticated sockets may only send `register`/`auth`; the register prompt is `{"type":"register","token":null}` and never carries the token; any other message from an unauthenticated socket closes it |
| run 1: `PORT=7391` | `ss` 19 → 20: `LISTEN 127.0.0.1:7391` (node); stderr `Socket: /run/user/1234/openpencil/mcp-7391.sock`, `HTTP: http://127.0.0.1:7391`; discovery `mcp.json` mode `600`, `authRequired: true`, `authToken` 32 hex, `clientToken` 64 hex |
| ├ `GET /health` no auth | 200 `{"status":"no_app","version":"0.19.0","installCommand":"npm i -g @open-pencil/mcp@0.19.0","authRequired":true,...}` — **no `tools` field**, no `Access-Control-Allow-Origin` |
| ├ `GET /health` with client token | 200, 45,660 B, 135 tool descriptors |
| ├ `POST /mcp` `initialize`, `Host: evil.example` + `Origin: http://evil.example`, **no** token | **401** `{"error":"invalid_token","error_description":"Unknown token"}`, `www-authenticate: Bearer error="invalid_token", ..., scope="mcp"`, **no `Access-Control-Allow-Origin`** |
| ├ same request + `Authorization: Bearer <clientToken>` | 200, `mcp-session-id: <uuid>`, `protocolVersion 2025-06-18`, `serverInfo {"name":"open-pencil","version":"0.19.0"}`; session reply is plain JSON (not SSE) |
| ├ `tools/list` on that session | 200, **129 tools**, **all 129** carry `annotations`; no `eval` (off unless `OPENPENCIL_MCP_EVAL=1`) |
| ├ `x-mcp-token: <clientToken>` instead of `Authorization` | 200 (documented header for clients that cannot set `Authorization`) |
| ├ wrong token (`Bearer deadbeef`) | 401 `invalid_token` |
| ├ `OPTIONS /mcp` `Origin: http://evil.example` | 204 with allow-methods/headers/expose-headers, **no `Access-Control-Allow-Origin`** |
| ├ `OPTIONS /mcp` `Origin: tauri://localhost` | 204, `access-control-allow-origin: tauri://localhost` |
| ├ `POST /rpc` no auth / `GET /files/` no auth / `GET /mcp` no auth | 401 `invalid_token` each |
| ├ `POST /rpc` with **client** token | 403 `{"error":"insufficient_scope"}` (client token limited to `mcp`) |
| ├ `POST /rpc` with server token (no app attached) | accepted, no response within 5 s (the RPC waits for the app; not refused) |
| ├ `tools/call eval` | 200 JSON-RPC error `-32602` `Tool eval not found` |
| ├ WebSocket `/` no auth | 101; first text frame `{"type":"register","token":null}` (token not present); an unauthenticated rpc frame → close frame (op 8); `register` with wrong token → no reply |
| run 2: no `PORT` (default) | `ss` `LISTEN 127.0.0.1:7600`; socket `/run/user/1234/openpencil/mcp.sock`; same WS behaviour; `/health` no-auth 200 |
| filesystem | nothing written to `HOME` or cwd; `ss` back to 19 after each run |

**Where it comes from.** npm 0.19.0 tarball (shipped `src/` matches `dist/`), `--help` output (documents `PORT` 7600, `OPENPENCIL_MCP_AUTH_TOKEN`, `OPENPENCIL_MCP_CORS_ORIGIN`, `OPENPENCIL_MCP_TOKENLESS_CLIENTS`, …), and upstream `packages/mcp/README.md` (`sha f9f8eedea9e426c220016452211f30afaaa92d4a`, 1,406 chars — same text as the npm README). The README says file access is limited to the MCP root and that local clients prefer a private Unix domain socket while Windows/unavailable-socket falls back to localhost TCP.

**Notes.** Residual facts: there is no `Host` header validation (none needed on a loopback bind, and a request still needs the token); `/health` is intentionally public and returns only status/version/install command/auth flag; the discovery file stores both tokens and is mode `600`; a 32-hex random `authToken` (128 bit) is regenerated on each start unless pinned via env. The opt-outs (`OPENPENCIL_MCP_AUTH_TOKEN=""`, `OPENPENCIL_MCP_TOKENLESS_CLIENTS=1`) are explicit, documented and default off. Not exercised: a real OpenPencil app attached (tool execution), Unix-socket auth, `eval` enabled, Windows/macOS.

**Verdict: clean (probed).** Loopback-only default bind + mandatory auto-generated bearer + scope-separated client token + Tauri-origin CORS allowlist + WebSocket auth gate. Matches the "loopback default + mandatory bearer → clean" rule in `transport_surface`.

**Evidence.** `findings/open-pencil-mcp.transport.txt`; probe script `tmp/c295_probe.sh`, output `tmp/c295_probe_out.txt`; WS probe `tmp/c295_ws_probe.py`, output `tmp/c295_ws_out.txt`; unpacked + deps installed under `/tmp/c295/st/op/package`.