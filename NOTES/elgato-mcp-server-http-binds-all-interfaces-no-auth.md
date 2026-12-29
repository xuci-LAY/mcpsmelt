# `@elgato/mcp-server` 0.1.8: `--http` binds every interface with no auth and no Host check, and `--ngrok` publishes it without a token (1,376/week)

**Claim.** `@elgato/mcp-server` 0.1.8 is Elgato's official MCP bridge to Elgato apps (npm; 1,376/week on 2026-12-21..27; MIT, author Elgato; repo `elgatosf/elgato-mcp-server`, 21 stars, 0 open issues, **GitHub Issues disabled**, no `SECURITY.md`, last push 2026-10-01; 32 files / 426,479 B; bin `elgato-mcp-server`; deps `@modelcontextprotocol/sdk ^1.30.0`, `express ^5.2.1`, `cors ^2.8.6`, `@ngrok/ngrok ^1.7.0`). The server is stdio-first. Its opt-in `--http` mode (`--transport http`, `--port` default 9090) serves Streamable HTTP and, in our probe, (1) bound the wildcard address — `app.listen(port)` with no host argument, no `--host` flag and no warning, `ss` showed `*:7341`; (2) accepted a full anonymous session with no `Authorization` header (`initialize`/`tools/list` 200, SSE `GET /mcp` 200); (3) did not validate the `Host` header (`Host: evil.example:7341` → 200 + new session id); (4) only filters browser origins: `Origin: https://evil.example` → 500 `Not allowed by CORS`, but `Origin: http://localhost:<any port>` and `http://127.0.0.1:<any port>` are allowed and requests without `Origin` pass. The optional `--ngrok` flag forwards the same port publicly and adds no credential of its own (source read only; needs `NGROK_AUTHTOKEN`).

**What we ran (2026-12-29, node 22.24.0, vm linux, isolated `HOME`/cwd, proxies unset, no Stream Deck app running).**

| run | observed |
|---|---|
| `node bin/index.js --http --port 7341 --verbose` | log `HTTP server listening on port 7341` (nothing about the bind address); `ss`: `LISTEN *:7341` (listeners 19 → 20 → 19 after SIGTERM) |
| `GET /health` (loopback, no Origin) | `200 {"status":"ok","AppConnected":false}` |
| `GET /health` via the VM's non-loopback IPv4 | `200`, same body |
| `POST /mcp` `initialize` (2025-06-18, no `Authorization`, no `Origin`) | `200`, `mcp-session-id`, serverInfo `Elgato MCP Server` 0.1.8, protocolVersion `2025-06-18` |
| `notifications/initialized`, then `tools/list` (session header) | `202`, then `200` SSE — 1 tool: `bridge_status` (app tools appear only when an Elgato app is connected over IPC; not observable here) |
| `initialize` with `Host: evil.example:7341`, no Origin | `200` + new `mcp-session-id` |
| `initialize` with `Origin: https://evil.example` | `500` HTML `Error: Not allowed by CORS` (Express default error handler; includes a stack trace with the install path) |
| `initialize` with `Origin: http://localhost:9999` | `200`, `Access-Control-Allow-Origin: http://localhost:9999` |
| `OPTIONS /mcp` preflight (`Origin: https://evil.example` / `http://localhost:3000`) | `500` no CORS headers / `204` with ACAO + `Allow-Headers: content-type, mcp-session-id` |
| `GET /mcp` with session id + `Accept: text/event-stream` | `200 text/event-stream` |
| `SIGTERM` | port 7341 closed, `/tmp/elgato-mcp-streamdeck-ready.sock` removed, sessions closed |

**Where it comes from.** npm `bin/transports/http.js`; upstream `main` `src/transports/http.ts` (327 lines, blob `247fe317e621`) has the same logic. `startHttpTransport()` calls `app.listen(port, ...)` with no host argument (upstream L282); `parseCliArgs()` knows only `--transport`, `--http`, `--port`, `--ngrok`, `--help`, `--verbose`; `isOriginAllowed()` allows hostname `localhost`/`127.0.0.1` on any port plus the ngrok URL pushed into `allowedOrigins` when `--ngrok` is set; `corsOptions.origin` rejects other origins with `new Error("Not allowed by CORS")`; no route or middleware checks `Authorization`, a token, or `Host`. `--ngrok` calls `ngrok.forward({ addr: port, authtoken_from_env: true })`. README presents "HTTP (for web clients)" / "remote access" and says "This server runs entirely on your machine ... does not transmit personal data to external services"; it documents no bind address, no auth, and no exposure warning. Nothing was written to cwd or `HOME`.

**Verdict.** `finding (low)` — ledger row `@elgato/mcp-server` added, transport surface entry #106. HTTP is opt-in and stdio is the default, and CORS does block non-localhost browser origins, so this is not a zero-click issue; but once `--http` is on, there is no loopback option, no credential, no Host check, and the listener is reachable from any host that can route to the machine, which contradicts the "runs entirely on your machine" framing. `--ngrok` on top of that publishes the same unauthenticated endpoint. Upstream has **Issues disabled**, no `SECURITY.md` and no public email, so the report goes to Corsair's vulnerability disclosure channel (`security@corsair.com`, https://www.corsair.com/us/en/s/security ); the email is drafted and waiting for the project mailbox to be usable (see `autopilot/STATE.md`).

**Evidence.** `findings/elgato-mcp-server.transport.txt`; probe files under `/tmp/c287/` (ephemeral).
