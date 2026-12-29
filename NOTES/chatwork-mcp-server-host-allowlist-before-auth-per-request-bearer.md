# `@chatwork/mcp-server` 1.0.0: HTTP mode checks Host first, then demands the per-request Bearer token (2,347/week)

**Claim.** `@chatwork/mcp-server` (Chatwork's official MCP server, kubell Co., Ltd.) defaults to stdio and opens no socket. The opt-in HTTP mode (`--transport http` / `MCP_TRANSPORT=http`) serves only `POST /mcp`, binds `127.0.0.1:3000` by default, validates the `Host` header against `localhost,127.0.0.1,[::1]` **before** routing or authentication (`Host: evil.example:7391` → 403 even with a Bearer header), and requires `Authorization: Bearer <Chatwork API token>` on every request with no fallback to the server's own `CHATWORK_API_TOKEN` environment variable. Binding `HOST=0.0.0.0` keeps the loopback-only Host allowlist, so LAN Host headers still get 403 until `--allowed-hosts` / `MCP_ALLOWED_HOSTS` is set explicitly.

**What we ran (2026-12-29, VM linux x86_64, node v24.24.0).**

| # | action | result |
|---|---|---|
| A | default `node dist/index.js` (stdio), no `CHATWORK_API_TOKEN` | `initialize` ok, `tools/list` = 31 tools (13 `readOnlyHint: true`); `tools/call get_me` → `isError: true`, text `CHATWORK_API_TOKEN is not set`, process stays up |
| B | stdio with `CHATWORK_API_TOKEN=dummy-token`, `tools/call get_me` | `isError: true`, `Error: status code 401` + resource `{"errors":["Invalid API Token"]}` from `https://api.chatwork.com/v2/me`; process exits 0 on stdin close |
| C | `--transport http --port 7391` | `ss`: `127.0.0.1:7391` only; stderr `listening on http://127.0.0.1:7391/mcp` + `allowed Host names: localhost, 127.0.0.1, [::1]` |
| D | `POST /mcp` no Authorization | 401 `Unauthorized: Bearer token required`, `WWW-Authenticate: Bearer realm="chatwork-mcp-server"` |
| E | `Host: evil.example:7391` (with and without Bearer), `POST /mcp` and `GET /` | 403 `Invalid Host: evil.example` — Host check runs before path and auth |
| F | loopback Host + `Authorization: Bearer dummy-token` + `Accept: application/json, text/event-stream` | `initialize` 200 (`serverInfo Chatwork 1.0.0`, protocol 2025-06-18); `tools/list` 200, 31 tools, 13 `readOnlyHint: true` |
| G | `Origin: http://evil.example` + Bearer | 200, no `Access-Control-Allow-Origin` header; `OPTIONS /mcp` preflight → 401, no CORS headers |
| H | `Authorization: Bearer ` (empty) / `Authorization: Basic abc` | 401 |
| I | `tools/call list_rooms {}` with dummy Bearer | 200 JSON-RPC, `isError: true`, `Error: status code 401` + `{"errors":["Invalid API Token"]}` (token used per request, not echoed) |
| J | unknown tool `no_such_tool` | JSON-RPC error `-32602 Tool no_such_tool not found` |
| K | second instance `HOST=0.0.0.0 PORT=7392` + `CHATWORK_API_TOKEN=should-not-be-used` | `ss`: `0.0.0.0:7392`; LAN Host `169.254.113.172:7392` → 403; loopback Host with Bearer → 200; loopback Host without Bearer → 401 |

`npm install --omit=dev --legacy-peer-deps`: `@modelcontextprotocol/server` 2.6.0, `@modelcontextprotocol/node` 2.1.3, `zod` 4.6.7.

**Where it comes from.**

- `dist/index.js` (single 798,140 B esbuild bundle): `--transport` / `MCP_TRANSPORT` defaults to `stdio`; `http` branch calls `g0({port: e.port ?? process.env.PORT ?? "3000", host: e.host ?? process.env.HOST ?? "127.0.0.1", allowedHosts})`, `allowedHosts` from `--allowed-hosts` / `MCP_ALLOWED_HOSTS`, default `["localhost","127.0.0.1","[::1]"]`.
- `g0`: wraps `http.createServer` with the Host validator (`ew(host, allowed)` compares only the hostname, returns 403 JSON on mismatch) before calling the handler; the handler rejects any path other than `/mcp` (404), then `Bj(req)` extracts a non-empty token after `Bearer ` (else 401), then runs the MCP transport inside `AsyncLocalStorage.run(token, …)`.
- `Pe()` reads the token from that AsyncLocalStorage store, falling back to `process.env.CHATWORK_API_TOKEN` only in stdio; HTTP mode therefore never uses the server's own environment token (README: “API トークンは環境変数ではなくリクエストヘッダで渡します”).
- No `cors` / `Access-Control-Allow-Origin` code in the bundle; `AllowedOrigins` appears only inside the bundled `@modelcontextprotocol/server` library and is never configured by the app.
- 31 tools: `get_me`, `get_my_status`, `list_my_tasks`, `list_contacts`, `list_rooms`, `create_room`, `get_room`, `update_room`, `delete_or_leave_room`, `list_room_members`, `update_room_members`, `list_room_messages`, `post_room_message`, `read_room_messages`, `unread_room_message`, `get_room_message`, `update_room_message`, `delete_room_message`, `list_room_tasks`, `create_room_task`, `get_room_task`, `update_room_task_status`, `list_room_files`, `get_room_file`, `list_room_link`, `create_room_link`, `update_room_link`, `delete_room_link`, `list_incoming_requests`, `accept_incoming_request`, `reject_incoming_request`; upstream base `https://api.chatwork.com/v2`.

**Notes.**

- No Origin check and no CORS headers: a browser page cannot attach an `Authorization: Bearer` header without a preflight, and the preflight gets 401 with no CORS headers, so the missing Origin check does not expose the endpoint; there are no ambient credentials (cookies) to ride on.
- `--allowed-hosts` compares hostnames only and strips ports with a startup warning (`localhost:3000` → `localhost`); IPv6 must be bracketed (`[::1]`).
- The Bearer token in HTTP mode is the caller's own Chatwork API token, so a shared deployment does not need the server to hold a key at all.
- Not exercised: a real Chatwork API token (success path, mutating tools such as `post_room_message` / `delete_room_message`), a real MCP client, Docker, Windows/macOS, `--allowed-hosts` with extra hostnames.
- Upstream `chatwork/chatwork-mcp-server` (MIT, 54 stars, 14 forks, no SECURITY.md, Issues enabled) — nothing to report.

**Verdict.** clean (probed).

**Evidence.** `findings/chatwork-mcp-server.transport.txt`; probes `tmp/c307/probe.py` (saved copy `tmp/c307_probe.py`), `tmp/c307/stdio_probe.py` (`tmp/c307_stdio_probe.py`), outputs `tmp/c307_probe_out.txt`, `tmp/c307_stdio_out.txt`.