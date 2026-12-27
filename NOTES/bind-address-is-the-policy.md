# The bind address is the security policy

*Data: `data/transport_surface.json` (71 servers, transcripts under `findings/`), a live check on
2026-12-25 against `mcp==2.4.1` (`uvx duckduckgo-mcp-server`, 0.8.0). Reproduce the ledger side
with `python3 transport_surface.py`.*

In the Python MCP SDK, DNS-rebinding protection is on by default **only when the host is
loopback**. The same SDK, same function, started with `--host 0.0.0.0` runs with the Host and
Origin checks fully off, and the SDK maintainers have closed a request to change that as not
planned. For a server you run over HTTP, the bind address is the security decision.

## 1. What the SDK does (mcp 2.4.1)

- `mcp/server/lowlevel/server.py`, `streamable_http_app(host="127.0.0.1")`:

  ```python
  if transport_security is None and host in ("127.0.0.1", "localhost", "::1"):
      transport_security = TransportSecuritySettings(
          enable_dns_rebinding_protection=True,
          allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*"],
          allowed_origins=["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"],
      )
  ```

  The same block is in `mcpserver/server.py` for FastMCP's `streamable_http_app()` and
  `sse_app()`.
- `mcp/server/transport_security.py` line 87:
  `self.settings = settings or TransportSecuritySettings(enable_dns_rebinding_protection=False)`.
  If the host is anything other than loopback and nobody passed settings, there is no check.
  (`TransportSecuritySettings` itself defaults `enable_dns_rebinding_protection` to `True`;
  it is the middleware fallback that turns it off.)

So this is not a bug in the SDK: `modelcontextprotocol/python-sdk#3562` asked for a safer
default on non-loopback binds and was closed as not planned (closing comment 2026-10-06). The
maintainer's reasons: the loopback default is protected, a request for a real hostname gets a
`421`, and for `0.0.0.0` "there's no hostname we could build an allowlist from". The docs say
to pass `transport_security=` when you pass a non-localhost `host=`.

The gap opens one layer up: a server package adds a `--host` flag or a README recipe for
`0.0.0.0` and passes the value through with no settings. Then "no flag" looks protected and is
not.

## 2. Measured: duckduckgo-mcp-server 0.8.0

Live check on 2026-12-25, `uvx duckduckgo-mcp-server` (0.8.0, which resolves `mcp==2.4.1`),
`POST /mcp` with an `initialize` body, no transport-security flags set:

| started with | Host sent | Origin sent | result |
|---|---|---|---|
| `--host 127.0.0.1 --port 7071` | `127.0.0.1:7071` | (none) | 200, JSON-RPC initialize |
| `--host 127.0.0.1 --port 7071` | `evil.example:7071` | (none) | **421** Invalid Host header |
| `--host 127.0.0.1 --port 7071` | `127.0.0.1:7071` | `http://evil.example` | **403** Invalid Origin header |
| `--host 127.0.0.1 --port 7071` | `192.168.1.5:7071` | (none) | **421** |
| `--host 0.0.0.0 --port 7072` | `evil.example` | (none) | **200**, initialize succeeds |
| `--host 0.0.0.0 --port 7072` | `evil.example` | `http://evil.example` | **200**, initialize succeeds |
| `--host 0.0.0.0 --port 7072` | LAN address `:7072` | (none) | **200** |

`--host 0.0.0.0` is the package's own documented way to expose the HTTP transport.
`_build_transport_security()` returns `None` when no flags are set, so the loopback
auto-enable never fires. Source and both tables are in
[nickclyde/duckduckgo-mcp-server#89](https://github.com/nickclyde/duckduckgo-mcp-server/issues/89#issuecomment-8057268247);
the original report read `mcp==2.1.1` from the lockfile, where the loopback default was not
protected either — on 2.4.1 the loopback half holds, the `0.0.0.0` half does not.

## 3. The same shape across the 71 servers in `transport_surface`

From `data/transport_surface.json` (each row is backed by a saved transcript, not a README):

| what | servers | which |
|---|---:|---|
| listen on all interfaces in some mode | 37 / 71 | 15 by default (incl. `mcp-atlassian` on its default `--transport streamable-http` without `--host` (`0.0.0.0:3412`), `@softeria/ms-365-mcp-server` `*:3000` on the host-less `--http` (`@modelcontextprotocol/server-everything` moved off this default in 2.5.1: `127.0.0.1:3001`, `HOST=0.0.0.0` widens), `mcp-server` `0.0.0.0:4333`, `shadcn-mcp` `*:3176` and `@cnbcool/mcp-server` `*:3000`, whose second bin `cnb-mcp-streamable` is an Express app on all interfaces); `@bytebase/dbhub` and `@upstash/context7-mcp` opt-in via `--transport http`, `mcp-server-motherduck` via `--host 0.0.0.0` or env `MCP_HOST=0.0.0.0` (guard off on that bind), `netsapiens-mcp` via `MCP_TRANSPORT=http`, `@azure/mcp` when the standard Kestrel env var `ASPNETCORE_URLS` replaces its loopback default, `@trycompai/mcp-server` via `--host 0.0.0.0` (which makes an `apikey` request header mandatory and keeps its Origin allowlist), `postgres-mcp` via `--streamable-http-host 0.0.0.0` (which keeps both its Host and Origin allowlists), `kubernetes-mcp-server` via `port` in its TOML config (default `bind_address` of `0.0.0.0`; `bind_address = "127.0.0.1"` is loopback-only), `freee-mcp`'s remote bin `freee-remote-mcp` on `PORT` (no host variable, bearer JWT required), `@scavio/mcp-server` via `TRANSPORT=http` (Hono `serve({port})` names no host, binds `*:3000`), `obsidian-mcp-server` via `MCP_HTTP_HOST=0.0.0.0` (loopback default `127.0.0.1`; auth still off, the Origin guard still on), `nx-mcp` via `--host 0.0.0.0` (loopback `127.0.0.1` + `[::1]` default; auth none, the Host check is dropped and the Origin guard stays loopback-only), `mcp-grafana` via `-address 0.0.0.0` (loopback `localhost:8000` default; its own loopback-only Host allowlist stays on, so the LAN IP's real Host → 403 until `-allowed-hosts` names it, and any Origin → 403), `mcp-clickhouse` via `CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` (loopback `127.0.0.1` default; refuses to start unless `CLICKHOUSE_MCP_ALLOWED_HOSTS` names the public host, and keeps its Host/Origin guard on; `@zereight/mcp-gitlab` via `HOST=0.0.0.0` (loopback `127.0.0.1` default; every non-allowlisted `Host` → 403 until `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL` names it, Origin guard stays on), `@supabase/mcp-server-supabase` via `--bind-address 0.0.0.0` (loopback `127.0.0.1` default; refuses to start without `--http-token`, and the LAN IP's `Host` -> 403 until `--allowed-host <lan-ip>` names it - hostname only), `awslabs-aws-api-mcp-server` via `AWS_API_MCP_HOST=0.0.0.0` (loopback default; no warning; the default `ALLOWED_HOSTS` is `0.0.0.0` itself, and on this bind the app's own middleware is the only guard)) , `workspace-mcp` 2.11.2 via `WORKSPACE_MCP_HOST=0.0.0.0` (loopback `127.0.0.1` default on the unauthenticated legacy HTTP lane; the Origin guard stays on and 403s every foreign/null/LAN-IP Origin on that bind, the Host check is off unless `WORKSPACE_MCP_ALLOWED_HOSTS` names the host; OAuth 2.1 mode binds all interfaces by default behind a Bearer 401) |
| switch to `0.0.0.0` when `PORT` is set | 1 more | `@letoribo/mcp-graphql-enhanced` (default `127.0.0.1`) |
| enforce their own Host/Origin allowlist on those binds | 16 of 37 | `agentation-mcp` (non-loopback → 403), `@llmindset/hf-mcp-server` (Host allowlist → 403), `@bytebase/dbhub` (foreign Host/Origin → 403), `@trycompai/mcp-server` (foreign Origin → 403 on every bind; the `apikey` header is required on the `0.0.0.0` bind), `postgres-mcp` (foreign Origin → 403, rebind Host → 421, both still enforced on `0.0.0.0`; only loopback names unless `--allowed-hosts` adds more), `obsidian-mcp-server` (loopback-only Origin allowlist, configurable via `MCP_ALLOWED_ORIGINS`, still enforced on `MCP_HTTP_HOST=0.0.0.0`; the `Host` header is not checked), `nx-mcp` (loopback `Host` + `Origin` allowlist on the default bind; on `--host 0.0.0.0` the `Host` check is dropped and only the loopback `Origin` allowlist stays; on `--host <ip>` both become loopback + that IP), `mcp-grafana` (own Host allowlist = loopback variants of `-address` and empty Origin allowlist, both still enforced on `-address 0.0.0.0`: real LAN Host → 403, any Origin → 403; `-allowed-hosts` opts an IP in; `-server-auth-token` adds a required bearer on `/mcp`), `mcp-clickhouse` (own Host/Origin middleware, `421 Invalid Host header` / `403 Invalid Origin header`, on by default on every bind; on `CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` it only starts when `CLICKHOUSE_MCP_ALLOWED_HOSTS` is set, a Host outside it → 421 and any Origin → 403 because the Origin allowlist is empty; entries match the full host:port); `awslabs-aws-api-mcp-server` 1.6.2 (own Host/Origin middleware on every bind, mismatch → HTTP 200 + -32602; entries with a port never match and bare hostnames do — awslabs/mcp#5417; on 0.0.0.0 the default list '0.0.0.0' rejects real LAN Hosts but lets a spoofed `Host: 0.0.0.0` in); `@softeria/ms-365-mcp-server` is not counted: its Host + Origin allowlist is attached only when `--http` names a loopback host, and its documented default binds all interfaces without it; `mcp-atlassian` is not counted either: the host-less `--transport streamable-http` binds all interfaces with no guard (FastMCP `auto` only for loopback binds or with `ALLOW_GLOBAL_CRED_FALLBACK`) `comfyui-mcp` 1.3.0 (npm, 69,312/week): `--host 0.0.0.0` refuses to start without a token (exit 1); with a token every request needs Bearer / X-API-Key (`401` otherwise) and the Origin/Host gate is off by design; the explicit `--allow-unauthenticated-non-loopback` opt-in WARNs, drops the Host check and still 403s any Origin; `@zereight/mcp-gitlab` 3.5.3: Host allowlist = loopback + `MCP_ALLOWED_HOSTS` + `MCP_SERVER_URL`, Origin allowlist = loopback origins + `MCP_ALLOWED_ORIGINS`, both enforced on `HOST=0.0.0.0`; `@supabase/mcp-server-supabase` 0.23.0: Host allowlist = `localhost` / `127.0.0.1` / `[::1]` + `--allowed-host` names (hostname only), enforced on `--bind-address 0.0.0.0` too; no Origin check, 0 CORS headers; `workspace-mcp` 2.11.2 (own Origin middleware 403 `Origin not allowed` for foreign/null/LAN-IP origins and foreign preflight on every bind; FastMCP's HostOriginGuardMiddleware adds 421 on a rebound Host on the loopback default; on `WORKSPACE_MCP_HOST=0.0.0.0` the Host check is off unless `WORKSPACE_MCP_ALLOWED_HOSTS` lists the name, then others → 403 `Host not allowed` and wildcards are refused at startup; OAuth 2.1 opt-in (`MCP_ENABLE_OAUTH21=true` + `GOOGLE_OAUTH_CLIENT_ID`, exit 1 without it) binds all interfaces behind `401` + `WWW-Authenticate: Bearer`) |
| all-interface, no guard recorded | 19 | `@modelcontextprotocol/server-pdf`, `@cnbcool/mcp-server` (second bin `cnb-mcp-streamable`), `nextcloud-mcp-server` (metrics port), `threejs-devtools-mcp`, `infy-mcp-playwright`, `mcp-server` → ledger **findings**; `mcp-proxy` (npm), `supergateway` → `by_design` gateways; `shadcn-mcp` → `timeout` (its port answers 404 to JSON-RPC); `mcp-server-motherduck` → `clean` (loopback default guarded; the explicit `--host 0.0.0.0` / `MCP_HOST=0.0.0.0` bind is all-interface with no guard, no auth and no warning), `@upstash/context7-mcp` → `clean` (asks for a credential header, presence only, `ACAO: *`), `netsapiens-mcp` → `needs_credentials` (validates a real token on every `/mcp` call, `ACAO: *`), `@azure/mcp` → `clean` (loopback by default; `ASPNETCORE_URLS` widens it to all interfaces, where every request still needs a real Entra bearer token → `401`, `ACAO: *`); `@modelcontextprotocol/server-everything` → `clean` in the ledger, by design for a test server (opt-in `streamableHttp`/`sse` modes bind `*:3001` with `ACAO: *`, no auth, any Host); `kubernetes-mcp-server` → `needs_credentials` (opt-in `port`, default `0.0.0.0`, no credential, Host checked on a loopback accept only, logs a WARN); `freee-mcp` → `needs_credentials` (deployment bin, all interfaces on `PORT`, every `/mcp` request needs an HS256 bearer JWT, no Host/Origin guard needed behind that), `@softeria/ms-365-mcp-server` → `clean` (an Authorization bearer header is required on /mcp; Host/Origin guard only on an explicit loopback `--http` host; CORS is the fixed `http://localhost:3000`, not `*`), `mcp-atlassian` → `clean` (per-request Atlassian credential required on /mcp → 401 without it; no CORS header; Host/Origin guard only on a loopback bind), `opensearch-mcp-server-py` → **finding (low)** (opt-in `--transport stream` defaults to 127.0.0.1, no Host/Origin guard on either bind, `--host 0.0.0.0` starts with no warning; opensearch-project/opensearch-mcp-server-py#384) |
| require an inbound credential in the mode we ran | 18 / 71 | `firecrawl-mcp`, `@launchdarkly/mcp-server`, `@aventurevc/mcp-server`, `mcp-teams` (its loopback WebSocket bridge requires a pairing token; the stdio side needs none), `@upstash/context7-mcp` (presence-only Bearer / `X-API-Key`), `netsapiens-mcp` (real token check on every `/mcp` call), `@azure/mcp` (real bearer check on every request; `--dangerously-disable-http-incoming-auth` opts out), `freee-mcp`'s remote bin (real HS256 bearer check on every request), `@scavio/mcp-server` (presence-only `x-api-key` / `Authorization: Bearer` / `?api_key=` query) (34 do not; the last port, `shadcn-mcp`, never answered an MCP request), `@softeria/ms-365-mcp-server` (presence-only Bearer on `/mcp`: any non-JWT string passes `initialize`/`tools/list`; Microsoft Graph rejects it with a 401 challenge on the first data call), `mcp-atlassian` (per-request Atlassian credential required on every `/mcp` request → `401` at the transport boundary; a dummy Bearer passes `initialize` + `tools/list`, validated by Atlassian on the first tool call; `ALLOW_GLOBAL_CRED_FALLBACK=true` opts out), `mcp-clickhouse` (HTTP refuses to start without an auth mode; with `CLICKHOUSE_MCP_AUTH_TOKEN` every `/mcp` call needs `Authorization: Bearer` → `401` + `WWW-Authenticate: Bearer` otherwise), `@zereight/mcp-gitlab` 3.5.3 (static bearer on every `/mcp` request → `401`; refuses to start with a server-side PAT and no `STREAMABLE_HTTP_AUTH_TOKEN`; `REMOTE_AUTHORIZATION=true` needs a per-request `Private-Token`/`JOB-TOKEN`/`Authorization`, `401` without one or with a rejected one), `@supabase/mcp-server-supabase` 0.23.0 (`Authorization: Bearer` on every request on every path -> `401`; a non-loopback `--bind-address` refuses to start without `--http-token`, which itself needs a server PAT; without `--http-token` the bearer is the caller's PAT passed through), `@drawio/mcp` 1.15.4 (its opt-in loopback live-editor bridge needs a per-start `?token=` on every API call, `403` without one; the stdio MCP side needs none) |

Two rows show the switch in the same package:

- `@letoribo/mcp-graphql-enhanced`: foreign Host/Origin → 403 on its default `127.0.0.1`
  bind; with `PORT` set it binds `0.0.0.0` and the guard is not enforced (it warns at start).
- `@playwright/mcp`, `firecrawl-mcp`, `@launchdarkly/mcp-server`: loopback defaults; foreign
  Host → 403 (playwright), allowlist env `FIRECRAWL_MCP_ALLOWED_HOSTS` (firecrawl), or a
  required `--auth-token` for non-loopback SSE (launchdarkly). `larksuiteoapi/lark-mcp` is
  loopback-only and still accepts a foreign Host/Origin (it is not a Python-SDK server).
- `dbt-mcp` 2.10.4 (PyPI, 21,215/week): opt-in `MCP_TRANSPORT=streamable-http` binds
  `127.0.0.1:8000` only (non-loopback: connection refused) with the SDK DNS-rebinding
  guard on: foreign `Origin` → 403, rebind `Host` → 421, no CORS header, no inbound auth.
- `mongodb-mcp-server` 3.6.0 (npm, 457,477/week): opt-in `--transport http` binds `127.0.0.1:3000` only (non-loopback: connection refused) and refuses `--httpHost 0.0.0.0` without `--dangerousHostBinding` (exit 1);
  it has no Host/Origin check (foreign `Origin` and rebind `Host` both get `200`), no CORS header, no inbound auth (`tools/list` 27 tools).
- `@azure/mcp` 4.0.0-beta.14 (npm, 185,061/week): opt-in `server start --transport http` listens on `127.0.0.1:5000` + `[::1]:5000` and answers `401` + `WWW-Authenticate: Bearer resource_metadata=...` without a Microsoft Entra token (fake Bearer → `401`; no Host/Origin check, `Access-Control-Allow-Origin: *` on responses carrying an `Origin`); the standard Kestrel env var `ASPNETCORE_URLS=http://0.0.0.0:5099` overrides the loopback bind without refusal and a non-loopback caller still gets `401`; `--dangerously-disable-http-incoming-auth` turns auth off (`initialize` `200`, `tools/list` 70 tools).
- `@cnbcool/mcp-server` 0.6.7 (npm, 463,516/week): the documented `cnb-mcp-stdio` bin is stdio; the second bin `cnb-mcp-streamable` calls `app.listen(3000)` with no host → `*:3000`, with no inbound credential (initialize + 40 tools), no Host/Origin check and no CORS header (`APP_PORT` changes only the port). With `API_TOKEN` in the environment (the README's stdio config), a request carrying no `Authorization` header is forwarded upstream with that token — the bind address is the whole policy again.
- `@trycompai/mcp-server` 0.7.25 (npm, 625/week): opt-in `mcp-server serve` listens on `127.0.0.1:2718` only (non-loopback: connection refused) with the SDK Host check on (rebind `Host` → `403 Invalid Host`) and a loopback-only Origin allowlist (foreign `Origin` → `403 Origin not allowed`, a loopback `Origin` echoed in `Access-Control-Allow-Origin`); `--host 0.0.0.0` binds all interfaces, keeps the Origin allowlist, turns on a mandatory `apikey` request header (`401` without it), turns the SDK Host check off (a warning is logged at start), and the CLI `--apikey` is only leant to loopback clients.
- `postgres-mcp` 0.4.0 (PyPI, 166,631/week): opt-in `--transport streamable-http` binds `127.0.0.1:8000` only (non-loopback: connection refused) with the SDK DNS-rebinding guard explicitly on: foreign `Origin` → `403 Invalid Origin header`, rebind `Host` → `421 Invalid Host header`, no CORS header, no inbound auth (`initialize` + `tools/list` 9 tools). Unlike a bare SDK default, `--streamable-http-host 0.0.0.0` moves the bind to all interfaces and both checks stay on — a non-loopback IP with its own `Host` → `421`, loopback names on any port → `200`; `--allowed-hosts` is how you add names.

- `mcp-grafana` 2.10.0 (PyPI, 190,978/week; a Go binary in the wheel): opt-in `-transport streamable-http`, default `-address localhost:8000`
  (loopback; non-loopback IP refused). Host allowlist = loopback variants of `-address` (rebind Host → `403 forbidden: host not allowed`), Origin allowlist empty by default
  (any `Origin` → `403 forbidden: origin not allowed`). `-address 0.0.0.0` binds all interfaces, keeps both allowlists (real LAN Host → 403; spoofed `Host: localhost` → 200;
  any Origin → 403) and logs an ERROR-level `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a startup error in a future release`.
  `-server-auth-token` makes every `/mcp` call require `Authorization: Bearer` (401 + `WWW-Authenticate: Bearer` otherwise); no CORS header, `OPTIONS /mcp` → 405 `Allow: POST`.
- `@modelcontextprotocol/server-everything` 2026.8.31 (npm, 300,865/week) used to be the default-wildcard case:
  the explicit `streamableHttp` and `sse` subcommands called `app.listen(PORT)` with no host → `*:3001`,
  no inbound credential, `Access-Control-Allow-Origin: *` on every response, foreign `Origin` and rebound `Host`
  both `200`. **2.5.1 (2026-12-25) fixed it**: default bind `127.0.0.1:3001` (`HOST` env widens it), SDK
  `localhostOriginValidation()` 403s a foreign or `null` `Origin` on `/mcp`, `/sse` and preflights (Host still
  not checked), CORS no longer `*`, optional `MCP_AUTH_TOKENS` bearer on every `/mcp` request.

## 4. If you ship an HTTP transport

1. Default to `127.0.0.1` and do not print a `0.0.0.0` command as the quick start.
2. If you accept `--host`, build `TransportSecuritySettings` explicitly whenever the value is
   not loopback, or refuse to start without `--allowed-hosts`. Do not read "no flag" as "the
   SDK default protects me".
3. Log the bound address and whether the Host/Origin guard is on, at startup.
4. If a proxy in front already checks `Host`, turn the check off explicitly and say so.