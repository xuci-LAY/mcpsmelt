# `@iterable/mcp` 1.9.2: Iterable's official stdio MCP server — 31 read-only tools by default, plaintext API keys in `~/.iterable-mcp/keys.json` (0600, documented), 0 listening sockets, no telemetry — clean (3,924/week)

**Claim.** `@iterable/mcp` 1.9.2 (bin `iterable-mcp` → `dist/index.js`) is Iterable's official MCP server for the Iterable REST API. It runs over `StdioServerTransport` only: no file in `dist/` contains `.listen(`, `createServer`, `StreamableHTTP`, `SSEServerTransport`, `express`, `hono` or CORS code. The only outbound target observed is the Iterable API base URL (`ITERABLE_BASE_URL`, default `https://api.iterable.com`).

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install --registry=https://registry.npmjs.org @iterable/mcp@1.9.2` → 179 packages, 78 MB; `HOME=tmp/c358/home` so key files stayed inside the workspace; env `ITERABLE_API_KEY=0123…cdef` (32-hex dummy), `ITERABLE_BASE_URL=http://127.0.0.1:9` (closed port)).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c357/it/package/`) | 152 files, 401,553 B unpacked, shasum `12ae704f…`, tarball 93,273 B sha256 `eabb4ef2…`; 27 versions (created 2025-11-05), `latest` = 1.9.2 (2026-12-11T21:01:35Z); MIT; author Greg Methvin; node >=20; deps include `@iterable/api`, `@modelcontextprotocol/sdk`, `ora`, `boxen`, `chalk`, `figlet`, `inquirer`, `commander`, `@primno/dpapi`; api.npmjs.org 2026-12-23..29 = **3,924/week** |
| B | static grep of `dist/**/*.js` | `.listen(` 0, `createServer` 0, `StreamableHTTP` 0, `SSEServerTransport` 0, `express` 0, `hono` 0, CORS 0; `StdioServerTransport` only (`dist/server.js`); telemetry/analytics/segment/sentry/posthog 0 in both `@iterable/mcp` and `@iterable/api`; the only absolute URL in `@iterable/api/dist` is `https://api.iterable.com`; `--auto-update` in `setup` only writes `@iterable/mcp@latest` into the client's npx config (`dist/install.js:79`), it does not pull code at runtime |
| C | startup gate | no key anywhere → stderr `error: Failed to start MCP server Error: No API key found. Please run 'iterable-mcp setup' or set ITERABLE_API_KEY environment variable.`, stdout 0 B, **exit code 0** (`tmp/c358/noenv_err.txt`, 177 B) |
| D | key store (`tmp/c358/home/.iterable-mcp/keys.json`) | created by the run, **mode 0600**, dir 0700; plaintext on Linux, Keychain on macOS, DPAPI on Windows — all three documented in README; keys are validated as 32-char lowercase hex (a short dummy key is rejected with `API key must be a 32-character lowercase hexadecimal string` and falls back to the env var) |
| E | stdio probe (`tmp/c358/probe_stdio.py` → `tmp/c358/probe_out.txt`) | `initialize` → protocol 2025-06-18, caps `tools`, `prompts`, serverInfo `{"name":"iterable-mcp","version":"1.9.2"}`; `tools/list` → **31 tools**, 19,403 B JSON — all read-only (campaigns, catalogs, experiments, journeys, lists, channels, snippets, templates, user fields, webhooks); `no_such_tool` → JSON-RPC error **-32601** `Unknown tool: no_such_tool`; `resources/list` → -32601; `get_campaigns` against the closed port → -32603 `Iterable network error: … No response received from Iterable API` |
| F | listening surface | `ss -ltnpH` while running: 19 lines total, **0 owned by node** (`tmp/c358/ss_during.txt`); VM-wide 19 → 19 |
| G | outbound spy (`NODE_OPTIONS=--require tmp/c358/netspy.cjs`, hooks `http/https.request` + global `fetch`; `tmp/c358/probe_tel.py` → `tmp/c358/probe_tel_out.txt`, `tmp/c358/netspy.log`) | initialize + `tools/list` + `get_campaigns` + 12 s idle: exactly **1 request**, `GET http://127.0.0.1:9/api/campaigns?page=1&pageSize=10` — the configured base URL. No other host, no telemetry |
| H | repo check (`tmp/c357_gh_Iterable_mcp-server.json`) | `Iterable/mcp-server`: public, MIT, 15 stars, issues enabled (5 open), pushed 2026-12-11 → nothing to report (clean) |

**Where it comes from.**

- `dist/index.js` (42 lines): `keys` → `keys-cli.js`, `setup` / `--help` → `install.js`, otherwise `new IterableMcpServer().run()`.
- `dist/server.js` (177 lines): `new Server({name:"iterable-mcp", version: packageJson.version})`; unknown tool throws `McpError(ErrorCode.MethodNotFound, "Unknown tool: …")`; connect on `new StdioServerTransport()`; request interceptor adds `Iterable-MCP-Client`, `Iterable-MCP-Session-Id`, `Iterable-MCP-Tool` and an `Iterable-MCP/<version> … (node=…; os=…; client=…)` User-Agent **to Iterable API requests only**; logs URLs through `sanitizeUrlForLogs` (masks emails and long opaque IDs) and never logs headers.
- `dist/config.js` (74 lines): `ITERABLE_BASE_URL` default `https://api.iterable.com`; active key from key manager or `ITERABLE_API_KEY`; `ITERABLE_USER_PII` / `ITERABLE_ENABLE_WRITES` / `ITERABLE_ENABLE_SENDS` only enabled when the string is `"true"`; key metadata can pin these flags per key.
- `dist/key-manager.js` (986 lines): Linux/other → plaintext JSON at `~/.iterable-mcp/keys.json`, mode 0600, dir 0700; macOS → Keychain via `security` (execFile, no shell); Windows → DPAPI via `@primno/dpapi`; lock file `keys.lock`; backup file mode 0600; custom base URLs accepted, with an `iterable.com` suffix check used for warnings.
- `dist/tool-filter.js` (162 lines): removes write/send/PII tools unless the flags are on — with the defaults the 31 listed tools are all read-only; prompts are generated from read-only tools only.
- `dist/install.js` (559 lines): `setup` writes MCP client config via `execFile` (no shell); `--auto-update` merely appends `@latest` to the `npx` package name (`dist/install.js:79`).
- README documents the key storage model (macOS Keychain, Windows DPAPI, Linux plaintext file 0600), the default read-only mode and the `--advanced` opt-in.

**Notes.**

- (1) Clean, not a finding: stdio-only, 0 inbound sockets, only outbound call goes to the configured Iterable API URL, unknown tool is a -32601 error, no telemetry in server or SDK, key storage documented (0600 on Linux is the documented, weakest case).
- (2) Observations: missing key logs to stderr and exits **0** (silent failure for clients that only check the exit code); Linux key file is plaintext (documented); 78 MB install for a REST client; the request interceptor sends OS platform + client name in the User-Agent, to the configured API only.
- (3) No report filed: nothing to report.
- (4) Not exercised: real Iterable API calls (no account/key), write/send/PII tools (need `--advanced` flags), the interactive `setup` / `keys add` wizards, macOS Keychain and Windows DPAPI paths.

**Verdict: clean (probed).** Official stdio-only server, 31 read-only tools, 0 listening sockets, no telemetry, documented 0600 key file.

**Evidence.** `findings/iterable-mcp.stdio.txt`; probes `tmp/c358/probe_stdio.py` → `tmp/c358/probe_out.txt`, `tmp/c358/probe_tel.py` → `tmp/c358/probe_tel_out.txt`, `tmp/c358/netspy.cjs` → `tmp/c358/netspy.log`; registry metadata `tmp/c357_npm__iterable_mcp.json`; repo `tmp/c357_gh_Iterable_mcp-server.json`; package snapshot `tmp/c357/it/package/`; install `tmp/c358/proj`. Not in `transport_surface.py` (no socket).
