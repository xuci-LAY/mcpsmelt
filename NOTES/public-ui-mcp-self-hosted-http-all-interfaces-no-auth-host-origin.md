# `@public-ui/mcp` 5.0.0: the documented self-hosted HTTP server binds all interfaces with no auth and no Host/Origin check (and stdio mode writes two log lines to stdout) (3,534/week)

**Claim.** `@public-ui/mcp` 5.0.0 is the KoliBri MCP server (npm; EUPL-1.2; 169 versions since 2025-10-11, 5.0.0 published 2026-12-24; **3,534 downloads** in the week of 2026-12-22 to 12-28, 7,596 in the last month, queried 2026-12-30; 26 files, 4,242,201 B unpacked, tarball 1,042,870 B, sha256 `3a16ed0c…`; deps express 5.3.0, `@modelcontextprotocol/sdk` 1.32.2, zod, fuse.js; bins `kolibri-mcp` and `@public-ui/mcp` → `dist/cli.cjs`; repo public-ui/kolibri, 296 stars, develop branch, no SECURITY.md). The default `bin` is stdio only, but the package also ships `dist/mcp.mjs`/`dist/mcp.cjs`: a **documented** “Self-Hosted HTTP Server” (README: `node dist/mcp.mjs`, `PORT=8080 node dist/mcp.mjs`) that calls `app.listen(port)` with no host, so it listens on `*:3000`, answers `POST /mcp` with no credential, and accepts any `Host`/`Origin`. Its 6 tools are read-only lookups over the bundled sample/template index, so impact is low. Separately, stdio mode prints two non-JSON lines to stdout before the first JSON-RPC reply.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm tarball into `/tmp/c322/app`).**

| # | action | result |
|---|---|---|
| A | `PORT=7391 node node_modules/@public-ui/mcp/dist/mcp.mjs`, `ss -ltnpH` | `LISTEN *:7391` (no host argument; default `PORT` 3000); log says “running on http://localhost:7391/mcp”; no `HOST` variable exists |
| B | `POST /mcp` `initialize` (no auth) | **200**, `serverInfo {"name":"@public-ui/mcp","version":"5.0.0"}`, protocol `2025-06-18` |
| C | `POST /mcp` `tools/list` (no auth) | **200**, 6 tools: `search`, `fetch`, `search_templates`, `fetch_template`, `list_template_tags`, `list_template_types` (all read bundled JSON; no writes, no egress) |
| D | `POST /mcp` `initialize` + `Authorization: Bearer faketoken123` | 200, same result (header ignored) |
| E | `POST /mcp` `initialize` + `Host: evil.example` | 200, same result (no 421/403) |
| F | `POST /mcp` `initialize` + `Origin: https://evil.example` and `Origin: null` | 200, same result; no `Access-Control-Allow-*` response headers |
| G | `OPTIONS /mcp` + `Origin: https://evil.example`, `Access-Control-Request-Method: POST` | 200, `Allow: POST`, body `POST`, no CORS headers — a cross-origin `fetch` is blocked by the browser, but a rebound same-origin page (DNS rebinding) needs no preflight and `Host: evil.example` is accepted |
| H | `POST http://<lan-ip>:7391/mcp` `initialize` | **200**, same result |
| I | `GET /mcp` with `Accept: text/event-stream`; `GET /` | 404 `Cannot GET /mcp`; 404 `Cannot GET /` (only `POST /mcp` is routed) |
| J | `POST /mcp` body `{bad` | 400 Express default HTML page with `SyntaxError …` stack |
| K | stdio `node dist/cli.mjs`, raw stdout | `📚 Initializing template index...` and `✅ Template index loaded with 79 resources` lines precede the JSON-RPC reply |
| L | stdio via SDK `Client` + `StdioClientTransport` (sdk 1.32.2) | connects and `tools/list` → 6 tools, but the client fires `onerror: SyntaxError: Unexpected token '', "📚 Initial"… is not valid JSON` twice |

The HTTP server was killed afterwards (`ss -ltnpH` back to 19 baseline). Not tested: a real browser / DNS rebinding in a browser (reasoned from the accepted `Host` and same-origin POST needing no preflight), real MCP clients other than the SDK stdio client, Windows/macOS, development branch after 5.0.0.

**Where it comes from (develop 2026-12-30, `packages/tools/mcp`).**

- `src/mcp.ts` L560-566 — “run directly” guard matches `process.argv[1]` ending in `/mcp.ts`, `/mcp.cjs` or `/mcp.mjs`; that is what starts the HTTP server when `dist/mcp.mjs` is run.
- `src/mcp.ts` L571-572 — `const app = express(); app.use(express.json());` — no CORS middleware, no `Origin`/`Host` check.
- `src/mcp.ts` L574-587 — only route `app.post('/mcp', …)`; one `StreamableHTTPServerTransport` per request (`sessionIdGenerator: undefined`, `enableJsonResponse: true`).
- `src/mcp.ts` L589 — `const port = parseInt(process.env.PORT || '3000');`; L590-591 — `app.listen(port, () => {…})` with no host argument → `*:port`.
- `src/cli.ts` L21-22 — `bin` uses `StdioServerTransport`.
- `src/templates/index.ts` L44 and L51 — `console.log('📚 Initializing template index...')` / `console.log(\`✅ Template index loaded with …\`)` → stdout in stdio mode, while README says logs go to stderr.
- `README.md` → “Self-Hosted HTTP Server” documents `node dist/mcp.mjs` / `PORT=8080 node dist/mcp.mjs`; remote HTTP usage example points to the hosted Vercel endpoint (not tested, out of scope). No `SECURITY.md` in the repo.

**Notes.**

- (1) Verdict: finding (low). The HTTP listener is opt-in via a documented command, and the 6 tools only read bundled documentation (public KoliBri samples, specs, scenarios, docs, templates) with no writes, no secrets and no egress; but once started it listens on every interface, accepts any `Host`/`Origin`, has no credential and no way to set a bind address, so any LAN host can query it and a visited web page can reach it by DNS rebinding.
- (2) Secondary functional bug: stdio mode is not clean — two `console.log` lines go to stdout before the JSON-RPC replies; the SDK client logs two `SyntaxError` parse errors (handshake still succeeds in 1.32.2; stricter clients may not tolerate it).
- (3) Observations: malformed JSON returns the Express HTML error page with a stack; `PORT=abc` yields `NaN` silently; no `OPTIONS`/`DELETE`/`GET` handlers (no SSE stream); `StreamableHTTPServerTransport` is created per request so no session id is issued.
- (4) Upstream: issue public-ui/kolibri#12101 filed 2026-12-29T20:36:01Z (open, public; repo has no SECURITY.md). Suggested fix: bind `127.0.0.1` by default with opt-in `HOST`, validate `Host`/`Origin` on `/mcp`, optional `MCP_TOKEN`, and change the two `console.log` calls to `console.error`.

**Verdict: finding (low).** With the documented `node dist/mcp.mjs` self-hosted HTTP server, `@public-ui/mcp` 5.0.0 listens on `*:3000`, has no auth, no `Host`/`Origin` validation and no bind-address option; the 6 tools are read-only over bundled public docs, so impact is low; stdio mode also pollutes stdout with two log lines.

**Evidence.** `findings/public-ui-mcp.transport.txt`; probe `tmp/c322_probe.py`, output `tmp/c322_probe_A.txt`, stdio client test `tmp/c322_client_test.mjs`; source `tmp/c322_mcp.ts`, `tmp/c322_templates_index.ts`, `tmp/c322_tree.json`, `tmp/c322_repo.json`; package `/tmp/c322/v/pkg/package/`, installed copy `/tmp/c322/app/node_modules/@public-ui/mcp/`; issue `tmp/c322_issue_body.md`, `tmp/c322_issue_req.json`, `tmp/c322_issue_resp.json`.