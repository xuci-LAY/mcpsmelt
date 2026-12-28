# `agent-device` 0.22.20: the tunnel proxy and the local daemon are both token-gated (1,733,339/week)

**Claim.** `agent-device` 0.22.20 is Callstack's open-source device layer for coding agents (npm; 1,733,339 downloads in 2026-12-21..27; MIT; repo `callstack/agent-device`, 5,911 stars). The MCP entry point `agent-device mcp` is stdio-only (65 tools, serverInfo `agent-device 0.22.20`) and opens no listener. The two HTTP surfaces are opt-in and both **require a bearer token on every route except the documented `/health` probe**: `agent-device proxy` (a tunnel-friendly reverse proxy in front of a local daemon; loopback by default) answers `/rpc`, `/upload*` and `/artifacts` with `401 Invalid proxy token` without the token printed at startup, and the spawned local daemon (`127.0.0.1:<ephemeral>`) answers its `/rpc`, `/upload` and `/artifacts` with `401 Invalid token` without the token stored mode-0600 in `daemon.json`. Neither adds a `Host`/`Origin` check and neither sends any CORS header, so a browser page cannot read responses and cannot supply the token. Verdict: **clean (probed)**, with hardening notes below.

**What we ran (2026-12-28, node 22.24.0, vm linux, isolated `HOME=/tmp/c256/home`, proxy env unset).**

| run | observed |
|---|---|
| `agent-device --version` / `help commands` | `0.22.20`; 81 CLI commands |
| `agent-device mcp` (stdio JSON-RPC) | `initialize` → `serverInfo agent-device 0.22.20`, protocol `2025-06-18`; `tools/list` → **65 tools** (`action-button`, `alert`, `apps`, `back`, `batch`, `boot`, …); no port opened |
| `agent-device proxy --port 8891` | stdout: `✓ Proxy listening at http://127.0.0.1:8891` and `Daemon auth token: <64-hex>`; `ss`: `LISTEN 127.0.0.1:8891` (proxy) + `LISTEN 127.0.0.1:40913` (spawned daemon); `daemon.json` mode `600`, token 48-hex |
| `GET /health` on the proxy, no token | 200 `{"ok":true,"service":"agent-device-proxy","version":"0.22.20","rpcProtocolVersion":3,"instanceId":…,"hostArch":"x86_64","capabilities":["checked-rpc"],"upstream":{…daemon version/instanceId/capabilities…}}` — unauthenticated, as documented ("Health is unauthenticated for reachability probes") |
| `POST /rpc` no token / wrong bearer | `401` `{"jsonrpc":"2.0","id":null,"error":{"code":-32001,"message":"Invalid proxy token",…}}` |
| `POST /rpc` with `Authorization: Bearer <token>` / `x-agent-device-token: <token>` | auth accepted (`-32600 Invalid Request` for `{}`, a JSON-RPC answer for a valid call) |
| `POST /rpc?token=<token>` / `?auth_token=<token>` | `401` — the token is not accepted from the URL query |
| `GET /artifacts`, `POST /upload/preflight`, `PUT /upload/direct/abc` no token | `401` (`Invalid proxy token`) on each |
| `POST /rpc` with valid token + `Host: evil.example` + `Origin: http://evil.example` | forwarded upstream; no `Access-Control-*` header on any response; `OPTIONS` → 404 |
| daemon direct: `GET /health` | 200 `{"service":"agent-device-daemon","version":"0.22.20",…}` |
| daemon direct: `POST /rpc` no token | `401` `{"error":{"code":-32000,"message":"Invalid token",…}}`; with `token` in params or `Authorization: Bearer <daemon token>` → forwarded (404 `SESSION_NOT_FOUND` with no active session) |
| daemon direct: `GET /artifacts`, `POST /upload` no token | `401 Invalid token` on each |
| `agent-device proxy --host 0.0.0.0 --port 8892` | no warning: `✓ Proxy listening at http://0.0.0.0:8892`; `ss`: `LISTEN 0.0.0.0:8892`; from the non-loopback interface address: `/health` 200, `/rpc` no token 401, `/rpc` + valid bearer + `Host: evil.example` forwarded, `/artifacts` no token 401 |

**Where it comes from.** `agent-device help proxy`: "The proxy starts or reuses a local HTTP daemon, accepts /health, /rpc, /upload … and /artifacts … Health is unauthenticated for reachability probes. Other routes require the generated bearer token printed at startup, or the explicit `--daemon-auth-token` value when provided." `help mcp`: "Start the official stdio MCP server … It accepts no other flags …". Daemon record `~/.agent-device/daemon.json` is created mode `600`; the proxy token is printed once to stdout and is not written to the state directory (state dir holds only `daemon.json`, `daemon.lock/owner.json`, `daemon.log`, `sessions/`).

**Why it is clean (probed), not a finding.** Every route that can act on a device or move files fails closed with `401` when the bearer token is absent or wrong; the token is 64 hex characters generated per proxy run (not persisted), the default bind is `127.0.0.1`, there are no CORS headers and preflight returns 404, and the default MCP entry point is stdio with no listener. Precedents in this ledger (`@fangjunjie/ssh-mcp-server`, `@playwright/mcp`) are clean for the same shape: loopback default plus an enforced credential.

**Hardening notes (not findings).** ① `--host 0.0.0.0` binds all interfaces without any warning, and the token then travels over plain HTTP; the documented path is a TLS tunnel (`cloudflared tunnel --url http://127.0.0.1:4310`, then `--public-origin https://…`), so a one-line warning on non-loopback `--host` would match the docs' own advice. ② `Host`/`Origin` are not validated on `/rpc` (the bearer token is the only gate); arbitrary `Host` and `Origin` are accepted once the token is valid. ③ Unauthenticated `/health` discloses version, `instanceId`, `hostArch`, capability list and upstream daemon capabilities — low sensitivity, documented.

**Evidence.** `findings/agent-device.transport.txt`; probe files under `/tmp/c256/` (ephemeral). No upstream issue (nothing to report).