# Six guards that hold

Across the 67 servers in `data/transport_surface.json` that opened a port during probing, 37 enforce a `Host`/`Origin` guard and 17 require an inbound credential. Most do neither: 49 of the 67 ask for no inbound credential, and 30 have no guard or none recorded.

Six of the clean rows are worth reading as a set, because each one closes a door the failures leave open. Together they carry 683,073 weekly downloads. Copy the pattern; each entry says what the probe actually saw and what the server still does not do.

| # | pattern | server (version) | weekly downloads | evidence |
|---|---|---|---|---|
| 1 | loopback bind + the SDK's DNS-rebinding guard | `dbt-mcp` 2.10.4 (PyPI) | 21,215 | `findings/dbt-mcp.transport.txt`, `.guard.py` |
| 2 | refuse a non-loopback bind unless an explicit dangerous flag is passed | `mongodb-mcp-server` 3.6.0 (npm) | 457,477 | `findings/mongodb-mcp-server.transport.txt`, `.guard.py` |
| 3 | auth on by default, and it stays on when the bind widens | `@azure/mcp` 4.0.0-beta.14 (npm) | 185,061 | `findings/azure-mcp.transport.txt`, `.guard.py` |
| 4 | loopback default + required bearer + loopback-only browser `Origin` allowlist | `@aventurevc/mcp-server` 0.8.690 (npm) | 16,946 | `findings/aventurevc-mcp-server.transport.txt` |
| 5 | `Origin` allowlist that survives `--host 0.0.0.0` + a required header once bound wide | `@trycompai/mcp-server` 0.7.25 (npm) | 625 | `findings/trycompai-mcp-server.transport.txt`, `.guard.py` |
| 6 | a loopback bridge with its own pairing token and browser-origin allowlist | `mcp-teams` 0.4.0 (npm) | 1,749 | `findings/mcp-teams.transport.txt`, `.guard.py` |

Added after this note was written: **`postgres-mcp` 0.4.0** (PyPI, 166,631/week) is the newest clean row and the strongest guard shape so far — `--transport streamable-http` is opt-in and binds `127.0.0.1:8000` only; foreign `Origin` → `403 Invalid Origin header`, rebound `Host` → `421 Invalid Host header`, no CORS header, no inbound credential (`initialize` + `tools/list` 9 tools); and after `--streamable-http-host 0.0.0.0` moves the bind to all interfaces **both guards still hold** (a non-loopback IP with its own `Host` → `421`; more names only through `--allowed-hosts`). That is the one thing the six below do not combine: a wide bind with the Host allowlist still on. Evidence: `findings/postgres-mcp.transport.txt`, `.guard.py`. The counter-example is the official reference server: `@modelcontextprotocol/server-everything` 2026.8.31 (npm, 300,865/week) binds `*:3001` with `Access-Control-Allow-Origin: *`, no auth and any `Host` in its opt-in `streamableHttp`/`sse` modes (`findings/server-everything.transport.txt`).

Added later: **`obsidian-mcp-server` 3.1.5** (npm, 9,289/week) is another clean default: `MCP_TRANSPORT_TYPE=http` is opt-in and binds `127.0.0.1:3404` in the probe; with `MCP_AUTH_MODE` unset it answers `initialize` and `tools/list` (12 tools) with no credential, a foreign `Origin` → `403 Invalid origin. DNS rebinding protection.` (loopback origins only; still enforced on `MCP_HTTP_HOST=0.0.0.0`), and `MCP_ALLOWED_ORIGINS` replaces the fallback list. What it lacks: no `Host` check (a rebound Host with no Origin → `200`), wildcard `Access-Control-Allow-Origin: *` on every response including the 403s, and `MCP_HTTP_HOST=0.0.0.0` starts with auth off and only log lines. Evidence: `findings/obsidian-mcp-server.transport.txt`, `.guard.py`.

Added later: **`nx-mcp` 0.25.5** (npm, 137,472/week) is `clean` on both transports: `--transport http` is opt-in and binds `127.0.0.1:3405` + `[::1]:3405` by default, with its own middleware allowing only the loopback names in `Host` and `Origin` (rebind Host → `403 Invalid Host`, foreign Origin → `403 Invalid Origin`), and no CORS headers at all. `--host 0.0.0.0` warns that there is no authentication, drops the Host check and keeps the Origin allowlist loopback-only; `--host <ip>` keeps both for loopback + that IP. Evidence: `findings/nx-mcp.transport.txt`, `.guard.py`.

Added later: **`mcp-atlassian` 0.25.0** (PyPI, 268,735/week) is the per-request-credential neighbour: `--transport streamable-http` is opt-in and the host-less run binds `0.0.0.0:3412` with no warning, yet every `/mcp` request without an Atlassian credential (POST, GET, OPTIONS) gets `401` `{"error": "Authentication required: no Atlassian credentials were provided."}` from its own middleware at the transport boundary; credentials ride on each request (`Authorization: Bearer|Token|Basic`, `X-Atlassian-*-Token`), a dummy Bearer passes `initialize` + `tools/list` (98 tools) and Atlassian validates on the first tool call. Host/Origin: none on the `0.0.0.0` bind; `--host 127.0.0.1` → `421 Misdirected Request` for a rebound Host and `403 Forbidden Origin` for a foreign Origin (FastMCP 3.4.17 `auto` guard); `ALLOW_GLOBAL_CRED_FALLBACK=true` switches it to `auto` + a local-origin allowlist. No CORS header.
Added later: **`mcp-grafana` 2.10.0** (PyPI, 190,978/week; a Go binary in the wheel) is the guard-first neighbour: `-transport streamable-http` is opt-in and the `-address` default `localhost:8000` binds loopback only (non-loopback IP refused). Two defaults of its own middleware do the work: `-allowed-origins` is empty, so any request carrying an `Origin` header is refused (`http://evil.example`, `null`, even `http://localhost:3000` → `403 forbidden: origin not allowed`), and `-allowed-hosts` defaults to the loopback variants of `-address`, so a rebound `Host` → `403 forbidden: host not allowed`. On loopback with no token it answers `initialize` + `tools/list` (89 tools, 0 empty descriptions; unknown tool → JSON-RPC `-32602`) and logs a WARN. `-address 0.0.0.0` binds all interfaces but logs an ERROR-level `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a startup error in a future release`, and the loopback-only Host allowlist answers a LAN client's real `Host` with 403 (a spoofed `Host: localhost` → 200; any Origin → 403). `-server-auth-token` makes every `/mcp` call require `Authorization: Bearer` (`401` + `WWW-Authenticate: Bearer` otherwise; `/healthz` stays 200). No CORS header anywhere; `OPTIONS /mcp` → `405 Allow: POST`.
Added later: **`mcp-clickhouse` 0.10.0** (PyPI, 74,870/week) is the fail-closed neighbour: `CLICKHOUSE_MCP_SERVER_TRANSPORT=http` is opt-in and the server exits 1 with `ValueError: Authentication is required for HTTP/SSE transports. Configure exactly one of: ...` until one of `CLICKHOUSE_MCP_AUTH_TOKEN`, `FASTMCP_SERVER_AUTH` or `CLICKHOUSE_MCP_AUTH_DISABLED=true` is set; the bind defaults to `127.0.0.1` and `CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` refuses to start until `CLICKHOUSE_MCP_ALLOWED_HOSTS` names the public host. With a static token every `/mcp` call needs `Authorization: Bearer` (`401` + `WWW-Authenticate: Bearer` otherwise; `initialize` + `tools/list` 3 tools with it), and its own `DNSRebindingProtectionMiddleware` is on for every HTTP/SSE app: rebound `Host` → `421 Invalid Host header`, any request with an `Origin` → `403 Invalid Origin header` while `CLICKHOUSE_MCP_ALLOWED_ORIGINS` is empty (the default). No CORS header. Evidence: `findings/mcp-clickhouse.transport.txt`, `.guard.py`.

Added later: **`awslabs-aws-api-mcp-server` 1.6.2** (PyPI, 98,078/week) is the two-layer neighbour: HTTP is opt-in and fails closed without `AUTH_TYPE` (exit 1), the default bind is `127.0.0.1`, and `AUTH_TYPE=no-auth` answers `initialize` + `tools/list` (2 tools) with no credential while `AUTH_TYPE=oauth` returns `401` + `WWW-Authenticate: Bearer` for no token and `401 invalid_token` for a bad one. FastMCP's guard covers the loopback bind (421 / 403); the package's own `HTTPHeaderValidationMiddleware` runs on every bind but returns HTTP `200` + JSON-RPC `-32602` and compares the port-stripped header with the raw env string — an `ALLOWED_ORIGINS` entry with a port is rejected even for its own Origin, and on `AWS_API_MCP_HOST=0.0.0.0` the FastMCP guard is off, real Hosts are rejected and a spoofed `Host: 0.0.0.0` passes (awslabs/mcp#5417). No CORS header anywhere.

Added later: **`@softeria/ms-365-mcp-server` 0.208.1** (npm, 110,250/week) is the OAuth-shaped neighbour: `--http` is opt-in, every `/mcp` request without an `Authorization` header gets `401` + `WWW-Authenticate: Bearer resource_metadata=...`, and CORS is a fixed `http://localhost:3000` (never `*`). What keeps it out of this list is the guard: `Host` and `Origin` allowlists exist only when `--http` names a loopback host (`403 Invalid Host` / `Invalid Origin`, `Origin: null` included); the documented default (`--http 3000`, all interfaces) skips both and logs no warning, and the bearer gate itself is only a presence check — any non-JWT string gets `initialize` and `tools/list` (196 tools), with Microsoft Graph turning the first data call into a `401` challenge. Evidence: `findings/ms-365-mcp-server.transport.txt`, `.guard.py`.

## 1. `dbt-mcp` — loopback plus the SDK guard

`MCP_TRANSPORT=streamable-http` is opt-in (stdio is the default). The listener is `127.0.0.1:8000`; a request to the non-loopback interface gets connection refused. A foreign `Origin` gets `403 Invalid Origin header` (OPTIONS preflight included), a rebound `Host` gets `421 Misdirected Request`, and no `Access-Control-Allow-Origin` is sent. `initialize` and `tools/list` (39 tools) answer without a credential — the loopback bind is the boundary.

What to copy: when you take the SDK's HTTP transport, do not disable its DNS-rebinding protection, and leave the host on loopback. Note the host and port are hard-coded FastMCP defaults (`FASTMCP_HOST` / `FASTMCP_PORT` are ignored), so "bind wider" is a code change, not an env var.

## 2. `mongodb-mcp-server` — the bind is the policy

`--transport http` is opt-in; the listener is `127.0.0.1:3000`. `--httpHost 0.0.0.0` without `--dangerousHostBinding` exits 1 and explains the risk. It does not check `Host`/`Origin` (foreign `Origin`, rebound `Host`, OPTIONS preflight all `200`) and sends no CORS header; `initialize` + `tools/list` (27 tools) answer without a credential.

What to copy: a refusal is cheaper than a check nobody writes. Pair it with a header guard (see 5), since the flag alone leaves the wide bind open.

## 3. `@azure/mcp` — auth that follows the bind

`server start --transport http` is opt-in and listens on `127.0.0.1:5000` + `[::1]:5000`. A POST with no token gets `401` + `WWW-Authenticate: Bearer resource_metadata=...`; a fake Bearer also `401`; the protected-resource metadata document is served `200` without a token. Setting `ASPNETCORE_URLS=http://0.0.0.0:5099` widens the bind to all interfaces with no refusal — and a non-loopback POST still gets `401`. The only zero-auth path is the explicitly named `--dangerously-disable-http-incoming-auth` flag.

What to copy: put the credential check on every request, not behind a "is this remote?" branch, so widening the bind cannot turn it off. What it still lacks: no `Host`/`Origin` check, and `Access-Control-Allow-Origin: *` on responses that carry an `Origin`.

## 4. `@aventurevc/mcp-server` — token and Origin allowlist on loopback

Default `127.0.0.1:3333`. No credential (or an `X-API-Key`) gets `401` with `WWW-Authenticate: Bearer`; a dummy key passes the server's gate and fails at upstream validation (`503`). A foreign `Origin` gets `403` ("accepts loopback browser origins only"); a foreign `Host` alone gets `401` before any MCP handling; no CORS header is sent and `OPTIONS` is `405`. `--host 0.0.0.0` is a documented opt-in flag, and the server deletes its own credential environment variable after reading it.

What to copy: the browser `Origin` allowlist limits which loopback pages can reach the port. It is the only one of the six that combines a required credential with an Origin list on a loopback default (ledger verdict `needs_credentials`, because the tool surface needed a real key).

## 5. `@trycompai/mcp-server` — the guard that survives `--host 0.0.0.0`

`mcp-server serve` is opt-in (the default subcommand is stdio) and listens on `127.0.0.1:2718`. On loopback the SDK's Host check answers a rebound `Host` with `403 Invalid Host`, and a foreign `Origin` gets `403 Origin not allowed` on every bind; a loopback browser origin (`http://localhost:5173`) is echoed in `Access-Control-Allow-Origin`, preflight `204`. `--host 0.0.0.0` binds all interfaces, keeps the Origin guard, turns off the SDK Host check (the server logs a warning), and then every POST without an `apikey` header gets `401 An apikey request header is required`. `--disable-static-auth` forces the same header requirement on loopback. The CLI `--apikey` is only leant to loopback clients; the header is a presence check and the CompAi API rejects a dummy key with `401 Invalid or expired API key` on `tools/call`.

What to copy: the Origin allowlist is enforced in your own middleware, so it does not depend on the bind address. What it still lacks: the request header is presence-only (the upstream validates the value), and on `0.0.0.0` there is no Host check.

## 6. `mcp-teams` — a bridge that is not a web endpoint

A stdio server that also opens a loopback WebSocket bridge at `ws://127.0.0.1:47393`, printed at startup. Any web `Origin` (loopback or not) gets `401 Unauthorized` at the upgrade; a rebound `Host` + `Origin` gets `401`. Only a no-`Origin` local process or a `chrome-extension://<id>` origin gets the `101` + challenge nonce, and a hello without the pairing token is closed with `bad token`. Plain `GET /` gets `426 Upgrade Required`; the non-loopback interface is refused.

What to copy: a browser extension talking to your server is still a browser. Allowlist the extension origins you support, and require a pairing token with an HMAC proof, not just a port on loopback.

## What none of the six get for free

Every one has a gap the next author should close:

- 1 and 2 have no inbound credential on loopback, and 2 has no `Host`/`Origin` check at all.
- 3 has no `Host`/`Origin` check and sends a wildcard `Access-Control-Allow-Origin` on responses that carry an `Origin`.
- 4 validates the key upstream, not locally.
- 5 checks the `apikey` header for presence only and drops the Host check when bound wide.
- 6 guards the bridge; over stdio it asks for nothing.

The smallest combination that covers all of it: loopback by default, the SDK's Host/Origin guard on, refuse a wide bind unless an explicit flag is passed, require a real token on every request once the bind is wide, and allowlist browser `Origin`s in your own code. `@trycompai/mcp-server` is the closest single server to that today.

## Five requests to run against your own server

Point the port at your HTTP transport and check each answer:

1. From the non-loopback interface, POST to the MCP path → connection refused, or `401`.
2. `curl -H "Host: rebind.evil.example:PORT"` → `403` or `421`.
3. `curl -H "Origin: http://evil.example"` → `403`; `curl -X OPTIONS -H "Origin: http://evil.example"` → `403` or no `Access-Control-Allow-Origin`.
4. POST without a credential → `401` with `WWW-Authenticate: Bearer ...` (if your bind is wider than loopback).
5. POST with no credential and inspect what `tools/list` returns — that is what a local web page would reach.

Data: `data/transport_surface.json` (regenerate with `python3 transport_surface.py`); per-server transcripts and replay scripts in `findings/`. Longer read: [`zero-auth-is-a-demo.md`](zero-auth-is-a-demo.md), [`bind-address-is-the-policy.md`](bind-address-is-the-policy.md).