# Zero-auth is a demo, not a default

On 2026-12-20 two projects opened the same docs request within hours of each other:

- `pydantic/pydantic-ai#18856` — "docs(mcp): add public zero-auth Streamable HTTP server example in MCP Client / Capability docs"
- `openclaw/openclaw#228854` — "[Feature]: Add live zero-auth Remote MCP example to docs/tools/mcp.md"

Both asks are reasonable: a reader wants the smallest working streamable-HTTP server in the docs. The risk is what the reader copies. A zero-auth example is fine when it is bound to loopback and guarded; pasted as a deployment recipe, it is exactly the shape of the servers our ledger records as findings.

## What the 30 servers that open a port look like

`data/transport_surface.json` has one row for every server in the ledger that opened a port during probing, with listen address, inbound auth, Host/Origin guard and CORS. Counts from that file:

| property | servers |
|---|---|
| require no inbound credential | 22 of 30 (one port never answered MCP) |
| enforce a Host/Origin guard | 11 of 30 (one of them rejects the Origin and then crashes) |
| guard absent or not recorded | 18 of 30 |

Four rows show what a zero-auth example becomes in the wild — three failures and one shape to copy:

- `@modelcontextprotocol/server-pdf` 2.2.0: default `0.0.0.0:3001`, `Access-Control-Allow-Origin: *`, unauthenticated `initialize` answers 200. 2,703,943 weekly downloads on npm. Issue: `modelcontextprotocol/ext-apps#912`.
- `@larksuiteoapi/lark-mcp`: binds `127.0.0.1` but accepts a foreign `Host` + `Origin` — 200, 19 tools. Issue: `larksuite/lark-openapi-mcp#115`.
- `@letoribo/mcp-graphql-enhanced`: returns 403 for a foreign `Host` or `Origin` on `127.0.0.1`; the guard is gone once `PORT` moves the bind to `0.0.0.0` (the server warns at startup).
- `@aventurevc/mcp-server` 0.8.690 (the one to copy): default `127.0.0.1:3333`, no API key → `401` with `WWW-Authenticate: Bearer`, foreign `Origin` → `403` (`A self-hosted MCP transport accepts loopback browser origins only.`), no `Access-Control-Allow-Origin`, and `--host 0.0.0.0` is an explicit opt-in flag.
- `mcp-teams` 0.4.0 (the second one to copy): a stdio server that also opens a loopback WebSocket bridge at `ws://127.0.0.1:47393`, printed at startup; any web `Origin` (loopback or not) → `401 Unauthorized`, only no-Origin local processes or `chrome-extension://<id>` origins get the `101` + challenge, hello without the pairing token is closed with `bad token`, plain `GET /` → `426`, non-loopback interface refused; the repo's `dist/bridge.js` also carries the HMAC pairing proof.
- `tiny-http-mcp-server` 0.1.142 (clean; the install bug reported as `poe-code#805` was fixed upstream): `127.0.0.1:3000/mcp` only, no inbound credential, no CORS header on a plain request; a foreign `Host` → `403 host_not_allowed`, and **any** `Origin` not on its allowlist (loopback `http://localhost:8080` included) → `403 origin_not_allowed`, preflight → `403`. It still reflects the caller's `Origin` in `Access-Control-Allow-Origin` on the foreign `Host` + `Origin` 403, so it is a guardrail rather than a role model.
- `@upstash/context7-mcp` 4.9.20 (a presence check is not a boundary): its opt-in `--transport http` (stdio is the default) binds all interfaces (`app.listen(port)` with no host), sends `Access-Control-Allow-Origin: *` on every response including the `401`, and never checks `Host` or `Origin`; the credential gate only asks that some non-empty Bearer / `X-API-Key` string be present, so any web page can reach `initialize` and `tools/list` (2 tools) cross-origin (preflight → `200`, `Authorization` allowed). Data calls fail until the key is a valid Context7 key (`ctx7sk…`), which the API validates, so this is not a finding — just a weak default. It also opens `127.0.0.1:9464` for Prometheus metrics.
- `dbt-mcp` 2.10.4 (the third one to copy, PyPI, 21,215/week): `MCP_TRANSPORT=streamable-http` is opt-in (stdio is the default) and the listener is loopback-only at `127.0.0.1:8000` — a non-loopback request gets connection refused; the Python SDK's DNS-rebinding protection is on by default, so a foreign `Origin` gets `403 Invalid Origin header` (preflight included), a rebind `Host` gets `421 Misdirected Request`, and no `Access-Control-Allow-Origin` is sent. The endpoint itself has no inbound auth (`initialize` and `tools/list` (39 tools) answer without credentials); the loopback bind is the boundary. Note the host/port are hard-coded FastMCP defaults: `FASTMCP_HOST` / `FASTMCP_PORT` are ignored.
- `mongodb-mcp-server` 3.6.0 (clean; PyPI-free, npm 457,477/week — the bind is the boundary): `--transport http` is opt-in (stdio is the default) and the listener is `127.0.0.1:3000`; `--httpHost 0.0.0.0` **refuses to start** (exit 1, explains the risk) unless `--dangerousHostBinding` is passed. It does not check `Host`/`Origin` (foreign `Origin`, rebind `Host`, OPTIONS preflight all `200`) and sends no `Access-Control-Allow-Origin`; `initialize` + `tools/list` (27 tools) answer without a credential, and an optional `--httpHeaders` adds a custom request-header check. Copy the refusal, add the header guard.
- `@azure/mcp` 4.0.0-beta.14 (the fifth one to copy, npm 185,061/week — auth on by default): `server start --transport http` is opt-in (stdio is the default) and listens on `127.0.0.1:5000` + `[::1]:5000` only. Every request without a Microsoft Entra bearer token gets `401` + `WWW-Authenticate: Bearer resource_metadata=...`; a fake Bearer also gets `401`; the OAuth protected-resource metadata document is served `200` without a token. It does not check `Host`/`Origin` (the `401` comes from the token check and echoes the caller's Host in `resource_metadata`) and sends `Access-Control-Allow-Origin: *` on responses that carry an `Origin`. The standard Kestrel env var `ASPNETCORE_URLS=http://0.0.0.0:5099` moves the bind to all interfaces without any refusal, and a non-loopback caller still gets `401`; the only way to a zero-auth HTTP endpoint is the explicitly named `--dangerously-disable-http-incoming-auth` flag (then `initialize` `200`, `tools/list` 70 tools).
- `@cnbcool/mcp-server` 0.6.7 (the sixth failing shape; npm 463,516/week): the documented bin is stdio, but the package also ships `cnb-mcp-streamable`, an Express app on `*:3000` (all interfaces) that checks nothing inbound — `initialize` -> 200, `tools/list` -> 40 tools, foreign `Origin` and rebound `Host` -> 200, no CORS header; `tools/call` is forwarded to the CNB API and fails there 401 without a token. With `API_TOKEN` in the environment (what the README's stdio config tells you to set) the server forwards that token upstream for any request that arrives without an `Authorization` header (verified with a local capture listener). Upstream is on cnb.cool, not GitHub; not reported yet.

## If you write that example

Keep the example safe without changing what it demonstrates:

1. Bind `127.0.0.1`, never `0.0.0.0`, in the snippet.
2. Turn on the SDK's DNS-rebinding protection with an explicit allowed-hosts and allowed-origins list (in the Python SDK, `TransportSecuritySettings` passed through the transport-security setting; our `NOTES/bind-address-is-the-policy.md` has the code paths).
3. If a non-loopback bind is required, require an inbound bearer token first — seven of the 30 servers do (counting `mcp-teams`' bridge token): `firecrawl-mcp` and `@launchdarkly/mcp-server` are `clean` in the ledger, `@aventurevc/mcp-server` also rejects a foreign `Origin` with 403, and `@upstash/context7-mcp` checks for a credential header (presence only) while still binding all interfaces with `Access-Control-Allow-Origin: *`, `netsapiens-mcp` checks a real token on every `/mcp` call in its opt-in `MCP_TRANSPORT=http` mode while binding `0.0.0.0` with wildcard CORS, and `@azure/mcp` requires a real Entra bearer token by default on `127.0.0.1:5000` and still does after `ASPNETCORE_URLS` widens the bind.
4. If the point is a *remote* live example with no auth, label it: anyone with the URL can call every tool, and it is for reading, not deploying.

The same rule applies to READMEs that advertise `--host 0.0.0.0` as the convenient way to reach the server from another machine: that flag is a policy change, not a networking detail.

Data: `data/transport_surface.json` (regenerate with `python3 transport_surface.py`); evidence paths in the per-server rows and in `NOTES/bind-address-is-the-policy.md`.
