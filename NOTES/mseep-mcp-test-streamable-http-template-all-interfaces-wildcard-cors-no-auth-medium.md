# `@mseep/mcp-test` 1.0.0: Streamable HTTP MCP template listens on all interfaces with `Access-Control-Allow-Origin: *` and auth off by default (15/week)

**Claim.** `@mseep/mcp-test` 1.0.0 (npm; ISC; **15 downloads** in the week of 2026-12-21 to 12-27, `tmp/c329/scan.json`; maintainer `skydeckai`, npm publisher `mseep`; no repository or homepage in npm metadata) is a "Streamable HTTP Server Template" for MCP. Its bin `mcp-streamable-server` starts an Express app with `app.listen(PORT)` — no host argument, so Node binds the IPv6/IPv4 wildcard `*:8123` (override `PORT` or `--port=`). Every response, including the `OPTIONS` preflight, carries `Access-Control-Allow-Origin: *` (override `CORS_ORIGIN`). Authentication exists only as an opt-in: `MCP_AUTH_REQUIRED === 'true'` gates `POST /mcp`; by default `validateApiKey` returns `true`. No `Host` or `Origin` header is ever read. Result: any web page a user visits can call `initialize`, `tools/list` and `tools/call` on the local server cross-origin and read the replies, and any LAN host can call it directly.

**What we ran (2026-12-30, vm linux x86_64, node v24.24.0, proxies unset, `HOME=/tmp/c345/home`; `npm i @mseep/mcp-test@1.0.0 --ignore-scripts` into `/tmp/c345/app`, 100 packages).**

| check | observed |
|---|---|
| package | 1.0.0, published 2026-06-22T06:39:38Z (only version); ISC; 7 entries, 60,659 B unpacked, shasum `30d8f7a2571845e4e0774159cee5be284cd4a730`; bin `mcp-streamable-server -> build/index.js`; deps `@modelcontextprotocol/sdk ^1.11.4`, `dotenv ^16.4.5`, `express ^5.1.0`; 15/week |
| static | `build/index.js` L38-60 `validateApiKey`: `const authRequired = process.env.MCP_AUTH_REQUIRED === 'true'; if (!authRequired) return true;` L98-112 CORS middleware: `res.header('Access-Control-Allow-Origin', process.env.CORS_ORIGIN || '*')`, `Allow-Methods: GET, POST, OPTIONS`, `Allow-Headers: Content-Type, mcp-session-id, Authorization`, `OPTIONS -> 200`; L134 `app.listen(PORT, ...)`; no `Host` / `Origin` read anywhere |
| listen | `ss` 19 -> 20; `LISTEN *:38451` (wildcard, dual-stack); stdout `MCP Streamable HTTP Server listening on port 38451`, stderr empty |
| `GET /` with `Host: evil.example:38451` | 200, `Access-Control-Allow-Origin: *`, status JSON |
| `OPTIONS /mcp` with `Origin: http://evil.example` | 200, `ACAO: *`, `Allow-Headers: Content-Type, mcp-session-id, Authorization` |
| `POST /mcp` initialize, `Origin: http://evil.example`, no credential | 200, `ACAO: *`, protocol 2024-11-05, `serverInfo mcp-server 1.0.0` |
| `POST /mcp` tools/list, `Origin: http://evil.example`, no credential | 200, `ACAO: *`, 2 tools: `get-alerts` (state), `get-forecast` (latitude, longitude) |
| non-loopback interface | `GET /` over the VM eth0 IP -> 200 |
| `MCP_AUTH_REQUIRED=true` (restart) | `POST /mcp` without Authorization -> 401; `GET /` (skipped by the middleware) -> 200 |
| cleanup | SIGTERM; `ss` back to 19 |

**Where it comes from.** npm 1.0.0 tarball `build/index.js` L38-60 (`validateApiKey` / `authMiddleware`), L92-97 (request logger that prints `req.headers`, Authorization included, to stdout), L98-112 (CORS), L134-136 (`app.listen(PORT)`). `build/server.js` L6-7: tools fetch `WEATHER_API_BASE_URL` (default `https://api.weather.gov`).

**Notes.** (1) Verdict is structural: the exposed tools are the template's two demo weather lookups (`get-alerts`, `get-forecast`), so what leaks is small — but the template ships the pattern "wildcard bind + wildcard CORS + auth opt-in, off", and with `WEATHER_API_BASE_URL` pointed elsewhere by the operator the endpoint is an unauthenticated, cross-origin-triggerable `fetch()` primitive. (2) `OPTIONS` answers 200 before the auth check, and `GET /` bypasses auth by design. (3) Observation: every request logs all headers (including `Authorization`) to stdout. (4) npm metadata has no repository or homepage; maintainer `skydeckai`, publisher `mseep` (mirror scope); there is no public tracker, so no issue was filed. (5) Not exercised: `tools/call` against the live NWS API, the Cloudflare Workers entry (`worker.js`, which hard-codes the same `ACAO: *` with no auth), `MCP_SESSION_HEADER_NAME`, streaming GET behavior.

**Verdict: finding (medium)** for `@mseep/mcp-test` 1.0.0 — Streamable HTTP template binds all interfaces, answers cross-origin with `ACAO: *` and has no authentication unless `MCP_AUTH_REQUIRED=true`. No report: no repository in npm metadata.

**Evidence.** `findings/mseep-mcp-test.transport.txt`; `tmp/c345/probe1.sh` -> `probe1_out.txt`; static `tmp/c345/mseep/package/`; npm metadata `tmp/c345/npm.json`; scan `tmp/c329/scan.json`.
