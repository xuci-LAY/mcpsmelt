# `odoox-mcp-connector` 1.0.1: stdio-to-SSE passthrough bridge for a remote Odoo MCP server — 0 listening sockets, one outbound host (the `--url` you pass), messages relayed verbatim — clean (29/week)

**Claim.** `odoox-mcp-connector` 1.0.1 (bin `odoox-mcp-connector` → `index.js`, MIT, 3 files, no repository) is a ~2.9 KB ESM launcher that lets Claude Desktop talk to a remote MCP server exposed over legacy HTTP+SSE. It creates an SDK `SSEClientTransport` for the user-supplied `--url` and an SDK `StdioServerTransport` for Claude, and wires the two together as a raw pass-through proxy (no `Client`, no `Server`, no tool logic of its own).

**What we ran (2026-12-31, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install --registry=https://registry.npmjs.org tmp/c362/pkg.tgz` → 99 packages, 29 MB in `tmp/c362/proj`, `@modelcontextprotocol/sdk` resolved to 1.32.3 for `^1.0.1`).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c362_npm.json`, `tmp/c362/package/`) | 3 files, 4,468 B unpacked, shasum `f95385a0…`, tarball sha256 `b36cc208…`; 2 versions (1.0.0 2026-08-04T21:59:08Z, 1.0.1 2026-08-04T22:37:04Z); MIT; author field empty, maintainer `recognate <recognate.hub@gmail.com>`; **no `repository`, no `homepage`**; GitHub search for `odoox-mcp-connector` / `odoox mcp odoo` → 0 repos; bin `odoox-mcp-connector`; `type: module`; dep `@modelcontextprotocol/sdk ^1.0.1`; api.npmjs.org 2026-12-23..29 = **29/week** (4/0/2/6/10/4/3) |
| B | full source read (`index.js`, 2,861 B, 84 lines) | only imports `SSEClientTransport` (client/sse.js) and `StdioServerTransport` (server/stdio.js); no `.listen(`, `createServer`, `http`, `express`, `hono`, `fetch`, `process.env`, file writes; parses `--url <SSE_ENDPOINT_URL>` from `process.argv`; logs `new URL(sseUrl).origin` only (never the query string); registers `unhandledRejection` handler; no telemetry/analytics code |
| C | argument handling | no args → exit **1**, stderr `Usage: npx odoox-mcp-connector --url <SSE_ENDPOINT_URL>`; `--url "not a url"` → exit **1**, stderr `[Connector] Fatal error: Invalid URL` (in `main().catch`, no stack trace) |
| D | stdio→SSE probe with a fake remote SSE MCP server (`tmp/c362/proj/fake_sse_server.mjs`, SDK `SSEServerTransport` on 127.0.0.1, tools `odoo_search`; connector run as `node index.js --url "http://127.0.0.1:<port>/sse?token=probe_jwt_123"`; `tmp/c362/probe_stdio.py` → `tmp/c362/probe_out.txt`) | connector stderr: `Connecting to http://127.0.0.1:45611...` / `SSE connection established.` / `Ready. Proxying messages...`; stdin `initialize` → response from fake server relayed on stdout verbatim (protocol 2025-06-18, serverInfo `fake-odoox 9.9.9`); `tools/list` → `odoo_search`; `tools/call odoo_search` → `fake-result`; remote saw `GET /sse?token=…` then 4 × `POST /messages?sessionId=…` (`content-type: application/json`), **no `Origin` header and no `Authorization` header** from the connector |
| E | listening surface | `ss -ltnpH` while both running: 20 lines (19 baseline + our own fake SSE server on 127.0.0.1:45611), **0 owned by the connector** (`tmp/c362/ss_during.txt`) |
| F | outbound spy (`NODE_OPTIONS=--require tmp/c361/netspy.cjs`, hooks `http/https.request` + global `fetch`; `SPY_LOG=tmp/c362/netspy.log`) | 5 × `fetch` to `127.0.0.1` only: `GET /sse?token=probe_jwt_123`, then `POST /messages?sessionId=…` for initialize, notifications/initialized, tools/list, tools/call — **no other host** |

**Where it comes from.**

- `index.js` lines 1–30: `SSEClientTransport(new URL(sseUrl))` + `new StdioServerTransport()`; `--url` must be the last-but-one argument; the token in the README example is carried as a URL query parameter (`…/sse?token=YOUR_JWT_TOKEN`), there is no header/credential option.
- `index.js` lines 32–60: `serverTransport.onmessage = async (m) => clientTransport.send(m)` and the reverse — a raw JSON-RPC relay with no inspection, filtering or rewriting; any error closes both transports and `process.exit(0)`.
- `index.js` lines 62–80: close/error handlers log to stderr and shut down; `await clientTransport.start()` is wrapped in try/catch → exit 1 if the SSE endpoint is unreachable.
- README: Claude Desktop `claude_desktop_config.json` snippet (`command: npx`, `args: ["-y","odoox-mcp-connector","--url","https://…/sse?token=…"]`) plus a two-line "How It Works" section; no security section.

**Notes.**

- (1) Clean, not a finding: the package has no server side at all — 0 listening sockets, exactly one outbound destination (the `--url` the user configures), no telemetry, no env vars read, no files written, and only the origin is printed to stderr so the token in the query string is not echoed locally.
- (2) Transport-surface observations (client side, for the upstream server's operator rather than a bug in this package): (a) the connector sends **no `Origin` header** and only `Host: <host:port>` (Node fetch), so it behaves like any non-browser HTTP client — the remote SSE server still has to do its own Host/Origin/auth checks; (b) the README's only auth story is a token in the query string, which will land in server/proxy access logs — an `--header` option would be nicer, but this is a design suggestion, not a vulnerability; (c) the single dependency is `@modelcontextprotocol/sdk ^1.0.1`, which resolves unpinned to 1.32.3 today.
- (3) No report filed: clean; `package.json` has no repository, no homepage, and no GitHub repo could be located (`odoox-mcp-connector` and `odoox mcp odoo` searches return 0).
- (4) Not exercised: a real remote Odoo MCP SSE server (none provided), Claude Desktop itself, and behaviour beyond SSE (the connector speaks only legacy HTTP+SSE, not Streamable HTTP).

**Verdict: clean (probed).** Tiny stdio↔SSE pass-through bridge: 0 listening sockets, one outbound host (the `--url` given), no telemetry, only the origin logged.

**Evidence.** `findings/odoox-mcp-connector.stdio.txt`; probes `tmp/c362/probe_stdio.py` → `tmp/c362/probe_out.txt`, fake SSE server `tmp/c362/proj/fake_sse_server.mjs`; spy `tmp/c361/netspy.cjs` → `tmp/c362/netspy.log`; `tmp/c362/ss_during.txt`; registry `tmp/c362_npm.json`; package snapshot `tmp/c362/package/`; install `tmp/c362/proj`. Not in `transport_surface.py` (no socket).
