# `@rolino/mcp` 0.26.0 (`rolino-mcp`): Rolino's local MCP adapter — stdio only, 170 tools, hosted Streamable HTTP is Rolino's cloud not this package — clean, no socket (637/week)

**Claim.** `@rolino/mcp` 0.26.0 is the local half of Rolino's MCP offering: `bin.js` only calls `startStdioServer` (`StdioServerTransport` from `@modelcontextprotocol/server/stdio`); the hosted Streamable HTTP route lives on `https://getrolino.com` and is not shipped here. The bundle has no `.listen(`, no `createServer`, no hono import. OAuth tokens are read from `~/.config/rolino/oauth-tokens.json` (0600) or `ROLINO_TOKEN`; missing token fails closed.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install @rolino/mcp@0.26.0 --registry=https://registry.npmjs.org` into `/tmp/c350/app`, 5 top-level packages, 26 MB; fresh HOME/XDG, no `ROLINO_TOKEN`).**

| # | action | result |
|---|---|---|
| A | static grep of `dist/*.js`, `dist/*.cjs` (360,735 B chunk) | `.listen(` 0, `createServer` 0, `http.createServer` 0, `express` 0, `hono` import 0, `StreamableHTTPServerTransport` 0; `StdioServerTransport` 1; `@hono/node-server` appears only as text inside embedded package.json metadata (declared dep, never imported) |
| B | `@rolino/local-auth` 0.26.0 (173 lines) | token store `$ROLINO_CONFIG_DIR` or `${XDG_CONFIG_HOME:-~/.config}/rolino/oauth-tokens.json`, written 0600 via temp+rename; issuer `{host}/api/auth`, client `rolino-cli`, resource `{host}/api/v1`; refresh `POST {issuer}/oauth2/token`; no listener, no callback server in this package |
| C | stdio probe (`tmp/c350/probe_out.txt`, `tmp/c350/probe2_out.txt`) | initialize → serverInfo `rolino` 0.26.0, protocol 2025-06-18, caps resources+tools, instructions ~700 chars; `notifications/tools/list_changed` after init; `tools/list` → **170 tools**; `tools/call no_such_tool` → JSON-RPC error -32602 `Tool no_such_tool not found`; `whoami` → `isError:true` `AUTH_REQUIRED`; `resources/list` → `ui://rolino/…` MCP-App HTML cards |
| D | listening surface | server pid owns **0** `ss -ltnpH` lines while idle and after all calls; VM-wide 19 → 19; stderr empty |

**Where it comes from.**

- `dist/bin.js` (551 B): `main()` → `resolveMcpConfiguration(process.env)` → `startStdioServer({baseUrl, token, timeoutMs})`; any throw prints a fixed stderr line (no stack, no secrets) and sets `exitCode 1`.
- `chunk-B3YCVDTM.js`: `resolveMcpConfiguration` = `ROLINO_URL ?? "https://getrolino.com"` + `env.ROLINO_TOKEN ?? createOAuthAccessTokenProvider({baseUrl, env})` + `ROLINO_TIMEOUT`; `startStdioServer` = `createRolinoMcpServer(options)` → `new StdioServerTransport()` → `server.connect(transport)`.
- UI cards (`reviewCardHtml`, `calendarCardHtml`, `registerMediaImportUi`): nonce'd script with `event.origin === appOrigin` and `url.origin === origin` checks; CSP `frameDomains`/`resourceDomains`; origin must be `https:` or `http://localhost|127.0.0.1`.
- README: "Rolino supports hosted Streamable HTTP with client-owned OAuth and local STDIO with the shared CLI OAuth session … This package supplies the local STDIO process"; headless users may install only `@rolino/mcp` with a scoped `ROLINO_TOKEN`.

**Notes.**

- (1) Clean, not a finding: no inbound port exists in this package; the only outbound target is `ROLINO_URL` (default `https://getrolino.com`) with an OAuth bearer; no Host/Origin/CORS surface of its own.
- (2) Observations: `@hono/node-server` 2.1.11 is a declared dependency but never imported in the bundle (unused dep); declared repo `deifos/rolino` returns 404 to the public (private) so there is no public tracker or SECURITY.md to report to; 170 tools / 2.8 MB unpacked (mostly embedded HTML UI); 33 versions since 2026-08-06; engines node ^22.23.4 || ^24.22.1 || >=26.12.1.
- (3) Not exercised: any authenticated tool call (no Rolino account/token); the hosted Streamable HTTP route (Rolino's server, not this package); npx cold start.

**Verdict: clean (probed).** Stdio-only, 0 listening sockets, no callback server, 0600 token file, missing token fails closed with `AUTH_REQUIRED`, unknown tool returns JSON-RPC -32602.

**Evidence.** `findings/rolino-mcp.stdio.txt`; probes `tmp/c350/probe_out.txt`, `tmp/c350/probe2_out.txt`, scripts `tmp/c350/probe.py`, `tmp/c350/probe2.py`; registry `tmp/c350_npm.json`, `tmp/c350_npm_localauth.json`; source snapshot `tmp/c350/src/package/`, `tmp/c350/la/package/`. Not in `transport_surface.py` (no socket).
