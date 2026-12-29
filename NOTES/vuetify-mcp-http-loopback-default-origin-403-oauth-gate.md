# `@vuetify/mcp` 0.12.3: the opt-in HTTP MCP server stays on loopback by default, answers 403 to any foreign Origin, and gates `/one` tools behind an OAuth bearer check (4,886/week)

**Claim.** `@vuetify/mcp` 0.12.3 is Vuetify's MCP server (npm; MIT; 29 versions since 2025-05-08, 0.12.3 published 2026-12-29; tarball sha256 `ea6814c1…`, 97 files, 613,373 B unpacked; bin `mcp` → `bin/cli.js`; repo vuetifyjs/mcp, 116 stars, no SECURITY.md). It is stdio by default and only opens a port with `--transport http`, where it defaults to `localhost` (port 3000, path `/mcp`), rejects any non-allowlisted `Origin` with 403 before routing, echoes CORS only for allowed origins, and requires a bearer on `/one` for `initialize`, `tools/list` and Vuetify One tool calls.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm tarball into `/tmp/c319/app`).**

| # | action | result |
|---|---|---|
| A | `dist/index.js --transport http --port 7391` (defaults: host `localhost`, path `/mcp`) | log "MCP Server listening on http://localhost:7391/mcp (public) and /one (OAuth)"; `ss` → `127.0.0.1:7391` only; LAN address → connection refused |
| B | `POST /mcp` `initialize` with different `Origin` | no Origin → 200 SSE `initialize` result (`protocolVersion 2025-03-26`); `http://localhost:5173`, `http://127.0.0.1:9999` → 200 with matching `Access-Control-Allow-Origin` + `Vary: Origin`; `http://evil.example`, `null`, `http://sub.localhost:5173`, `https://mcp.vuetifyjs.com.evil.example` → **403** `Forbidden`, no ACAO; `https://claude.ai`, `https://cursor.com`, `https://mcp.vuetifyjs.com` → 200 echo (documented client origins) |
| C | preflight / routing | `OPTIONS /mcp` localhost Origin → 204 echo + `Allow-Methods GET, POST, OPTIONS`; evil Origin → 403; `Host: evil.example` (no Origin) → 200 (no Host check); `GET /` → 200 info JSON; `GET /health` → 200; `GET /mcp` → 405 stateless; `GET /nope` → 404; malformed JSON → 400 plain `Bad Request - Invalid JSON` |
| D | `/one` OAuth gate (no token) | `initialize` → **401** + `WWW-Authenticate: Bearer resource_metadata="https://mcp.vuetifyjs.com/.well-known/oauth-protected-resource/one"`; `tools/list` → 401; `tools/call get_all_bins` (One tool) → 401; `tools/call get_feature_guides` (public tool) → 200 (same as on `/mcp`) |
| E | `/one` with `Authorization: Bearer bogus-token-c319` | `initialize` / `tools/list` → 200 (38 tools, all annotated); `tools/call get_all_bins` → 200 with `{"text":"Invalid Token","isError":true}` — the token is not trusted locally, the upstream API rejects it |
| F | public `/mcp` | `tools/list` → 28 tools, all with annotations; `tools/call get_feature_guides` → 200; `tools/call get_all_bins` → `Tool get_all_bins not found`; `.well-known` docs for `/one` → 200 JSON, with evil Origin → 403; `/one/authorize` → 302 to `https://api.vuetifyjs.com/oauth/authorize` |
| G | `--transport=http --port=7392 --host=0.0.0.0` | `ss` → `0.0.0.0:7392`; LAN `initialize` (no Origin) → 200; LAN with `Origin: http://evil.example` → **403**; allowed origins still echoed only for themselves |
| H | cleanup | both instances killed; `ss -ltnpH` back to 19 |

**Where it comes from.**

- `dist/index.js:18-20,59`: defaults `transport=stdio`, `port=3000`, `host='localhost'`, `path='/mcp'`; HTTP only when `--transport http`.
- `dist/transports/http.js:52` `httpServer.listen(port, host)`; `:154` origin check before every route; `:160-168` OPTIONS echo only for allowed origins; `:251-260` `/one` 401 with `WWW-Authenticate`; `:311-330` `requiresBearerItem` = `initialize` | `tools/list` | One tool call; `:349-356` token from `X-Vuetify-Api-Key` or `Authorization: Bearer`.
- `dist/transports/origin.js:1-40`: allowed = `EXTRA_ORIGINS` (claude.ai, claude.com, cursor.com) ∪ http/https on `localhost|127.0.0.1|::1|[::1]` ∪ the `MCP_SERVER_URL` origin (default `https://mcp.vuetifyjs.com`).
- README: hosted `/mcp` needs no login; `/one` uses Vuetify One OAuth; `--host=0.0.0.0` appears in the self-host example.

**Notes.**

- (1) Rated clean: default bind is loopback (LAN refused), the Origin guard is a hard 403 before any route (including `null`, subdomains and suffix tricks), CORS never emits `*` or echoes a foreign origin, and the `/one` gate fails closed with 401 + OAuth resource metadata.
- (2) Observations, not findings: no `Host` header validation (`Host: evil.example` → 200) — browser cross-origin is still blocked by the Origin check; `/one` lets public tools run without a token (they are unauthenticated on `/mcp` anyway); `Authorization: Bearer <anything>` passes the local gate and is only rejected by the upstream API on call; `--host 0.0.0.0` exposes the public docs tools with no auth (self-hosted choice, same tools as hosted `/mcp`); rate limiter keys on `X-Forwarded-For` but is not wired up by the CLI.
- (3) Same npm scope has a subcommand wrapper: `bin/cli.js` forwards unknown subcommands to `npx @vuetify/mcp-cli@^1` (not probed).
- (4) Not exercised: real browser, real Vuetify One OAuth flow against `api.vuetifyjs.com`, stdio mode, `--path` custom paths, `MCP_SERVER_URL` override, Windows/macOS, Node 18–22, upstream `master` after 0.12.3.

**Verdict: clean (probed).** `--transport http` binds `localhost` by default, refuses foreign/`null` Origins with 403 and only reflects allowed ones, keeps the public `/mcp` surface read-mostly docs tools with annotations, and puts a 401 + OAuth resource metadata gate in front of `initialize`, `tools/list` and One tool calls on `/one`.

**Evidence.** `findings/vuetify-mcp.transport.txt`; probe `tmp/c319_probe.py`, outputs `tmp/c319_probe_A.txt`, `tmp/c319_probe_B.txt`; run logs `/tmp/c319/run/{A,B}.log`; package `/tmp/c319/v/pkg/package/`; installed copy `/tmp/c319/app/node_modules/@vuetify/mcp/`.