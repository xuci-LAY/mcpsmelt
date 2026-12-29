# `anki-mcp-http` 0.28.1: HTTP mode keeps the guards on — loopback bind, Host allowlist, Origin/Referer check (461/week)

**Claim.** `anki-mcp-http` runs an MCP Streamable HTTP server in NestJS by default on `127.0.0.1:3000`. It is not authenticated, but every HTTP request passes two global guards before the MCP controller: the `Host` header must be loopback (or listed in `ALLOWED_HOSTS`), and any `Origin`/`Referer` must match `ALLOWED_ORIGINS` (default `http(s)://localhost:*`, `http(s)://127.0.0.1:*`). Guessing from the `--host` option or from "loopback HTTP MCP without a token" would be wrong here: foreign `Host` and foreign `Origin` both get 403, and the default loopback allowlist still holds when the server is told to bind `0.0.0.0`.

**What we ran (2026-12-29, VM linux x86_64, node v24.24.0).**

| # | request | result |
|---|---|---|
| A | `POST /` initialize, `Host: 127.0.0.1:7391`, no `Origin` | 200 `application/json`, `serverInfo anki-mcp-server 0.28.1`, protocol 2025-06-18 |
| B | same + `Host: evil.example:7391` | 403 `{"message":"Forbidden resource","error":"Forbidden","statusCode":403}` |
| C | same + `Origin: http://evil.example` | 403 |
| D/E | `Origin: http://localhost:3000` / `http://127.0.0.1:7391` | 200 |
| F/G | `OPTIONS /` (with `Origin` + `Access-Control-Request-Method: POST`) | 404 `Cannot OPTIONS /`, no CORS headers at all |
| H | `GET /` | 405 `Method not allowed in stateless mode` |
| I | `POST /` `tools/list` (loopback `Host`, no `Origin`) | 200, 53 tools (`sync`, `get_due_cards`, `get_cards`, `present_card`, `rate_card`, `forgetCards`, …) |
| J/K | `tools/list` with `Origin: http://evil.example` + `Referer: …` / `Referer: http://evil.example/x` only | 403 / 403 |
| L/M | `Host: localhost:7391` / `Host: [::1]:7391` | 200 |
| N | second instance `HOST=0.0.0.0 PORT=7392`: `ss` `0.0.0.0:7392` + WARN `ALLOWED_HOSTS is not set`; `Host: <LAN-IP>:7392` → 403; `Host: evil.example:7392` → 403; `Host: 127.0.0.1:7392` → 200 | guard holds on all interfaces |

Server log lines: 3 × `Rejected request from unauthorized origin: …`, 2 × `Rejected request with disallowed Host header: "…"`.

**Where it comes from.**

- `bin/ankimcp.js` L20-36: no flag → `dist/main-http.js` (HTTP); `--stdio` → stdio; `--tunnel/--login/--logout` → tunnel.
- `dist/config/config.schema.js` L7-12, L32-33, L44: default `host "127.0.0.1"`, `port 3000`, `ALLOWED_ORIGINS` = loopback with any port.
- `dist/app.module.js` L121-128 (`forHttp`): `APP_GUARD` `OriginValidationGuard` then `HostValidationGuard`.
- `dist/http/guards/host-validation.guard.js` L30, L37-48: loopback set `localhost/127.0.0.1/::1` + `ALLOWED_HOSTS`; missing `Host` → rejected.
- `dist/http/guards/origin-validation.guard.js` L27-40: no `Origin` and no `Referer` → allowed; otherwise `Origin` (or `Referer` origin) must match; wildcard `*` compiles to `[^./:]+` (one label).
- `dist/main-http.js` L36-46: `shouldWarnLoopbackOnly` warning, then `app.listen(port, host)`; `--ngrok` only wraps the same guarded port.
- `dist/http/mcp-http.factory.js` L14-19: `@rekog/mcp-nest` `StreamableHttpTransport` mounted through one Nest controller on `POST /`.

**Notes.**

- No token or API key on the HTTP listener — access control is loopback + guards only. Requests without `Origin`/`Referer` (curl, native clients) are allowed by design; browsers send `Origin` on cross-origin POST, which is what the guard rejects.
- `--host 0.0.0.0` is allowed but does not open the door: LAN hostnames are rejected unless added to `ALLOWED_HOSTS` (WARN tells the operator).
- `--tunnel` mode (`AppModule.forTunnel`, no guards) is an outbound WebSocket relay to the vendor default `wss://tunnel.ankimcp.ai` after device-flow login; not exercised (needs an account).
- Not exercised: `tools/call` (needs a running Anki + AnkiConnect), `--ngrok`, `--stdio`, real browser (raw HTTP headers replayed), Windows/macOS.
- Upstream `ankimcp/anki-mcp-server` (MIT, 633 stars) has a SECURITY.md that asks for private reports only; nothing to report here.

**Verdict.** clean (probed).

**Evidence.** `findings/anki-mcp-http.transport.txt`; probes `tmp/c305_probe.py`, `tmp/c305_probe_out.txt`, `tmp/c305_http2.log`.