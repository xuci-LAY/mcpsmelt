# `accurlex-mcp-server` 0.5.0: config-generator CLI for a hosted remote Streamable HTTP endpoint — not a local MCP server, 0 sockets, 0 network — clean

**Claim.** `accurlex-mcp-server` 0.5.0 (MIT, 9 files, 19,353 B unpacked, bin `accurlex-mcp-server` → `src/index.js`, 42/week) is named `mcp-server`, but the published package is a **config generator only**: it prints an `mcpServers` JSON (or Codex TOML) snippet pointing at the hosted endpoint `https://accurlex.com/mcp/stream` with `Authorization: Bearer <key>`, or lists 5 tool names from a bundled `schemas/tools.json`. It does not speak MCP over stdio and opens no socket.

**What we ran (2026-12-31, VM linux x86_64, node v24.24.0, proxies unset).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c367_npm.json`, `tmp/c367/package/`) | 9 files: `src/index.js` (109 lines), `schemas/tools.json`, `docs/client-configs.md`, `examples/{curl.sh,example.mjs,example.py}`, `README.md` (133 lines), `LICENSE`, `package.json`; 19,353 B unpacked; shasum `dbc142e7…`, tarball sha256 `8443bcd7…`; MIT; maintainer `mrpunchleonardo`; 8 versions `0.1.0` (2026-03-12T09:03:46Z) … `0.5.0` (2026-08-05T17:49:04Z); repository `MrPunchLeonardo/accurlex-mcp-server` public, not archived, `has_issues = true`, no SECURITY.md (404); **0 dependencies**; api.npmjs.org 2026-12-23..29 = **42/week** (2/7/2/0/17/3/11) |
| B | full source read (`src/index.js` 109 lines) | only `fs`, `path`, `../package.json`, `../schemas/tools.json`; `http`/`https`/`net`/`fetch` 0 hits, `.listen(`/`createServer` 0 hits; parses argv only (`--key/-k`, `--url/-u`, `--format/-f`, `--list-tools`, `--version/-v`, `--help/-h`); `printJson` uses `JSON.stringify`; `printToml` concatenates strings; `main()` runs once and exits |
| C | run without args (`probe_out_default.txt`) | prints `{"mcpServers":{"accurlex":{"type":"http","url":"https://accurlex.com/mcp/stream","headers":{"Authorization":"Bearer ak_live_YOUR_API_KEY"}}}}`, exit 0 |
| D | `--key ak_live_TESTKEY123` / `--format toml --key …` / `--list-tools` / `--version` (`probe_out_*.txt`) | JSON and TOML snippets carry the given key; `--list-tools` prints **5 tools** (`accurlex_legal_qa`, `accurlex_law_search`, `accurlex_contract_review`, `accurlex_document_draft`, `accurlex_account_usage`) with required fields; `--version` → `0.5.0` |
| E | edge inputs | `--key` with no value → placeholder key; `--format xml` falls back to JSON; `--key 'a"b'` → JSON properly escaped via `JSON.stringify`; **TOML output is unescaped concatenation** — a key containing `"` or a newline (or a `--url` containing `"`) is written verbatim and can break out of the string / inject extra TOML lines into the printed snippet |
| F | stdio MCP check | piping an `initialize` JSON-RPC line to the bin returns the same config snippet — the package is **not** a stdio MCP server |
| G | listening surface (`ss -ltnpH` during runs → `tmp/c367/ss_during.txt`) | 19 lines = VM baseline; **0 sockets** from the package (process exits immediately) |
| H | outbound spy (`NODE_OPTIONS=--require tmp/c361/netspy.cjs`, hooks `http/https.request` + global `fetch`) | `tmp/c367/netspy.log` **not created → 0 outbound requests**; stderr 0 B |

**Where it comes from.**

- `src/index.js` `DEFAULT_URL = 'https://accurlex.com/mcp/stream'`, `PLACEHOLDER_KEY = 'ak_live_YOUR_API_KEY'`; `printJson` / `printToml` build the snippet; `printTools` reads `schemas/tools.json` (5 tools: `accurlex_legal_qa{question}`, `accurlex_law_search{prompt}`, `accurlex_contract_review{contract_text,standpoint}`, `accurlex_document_draft{document_type,facts}`, `accurlex_account_usage{}`).
- The actual MCP surface is the **remote** endpoint (`Streamable HTTP`, stateless, single JSON-RPC message per POST, bearer key); the package ships curl/JS/Python call examples and a client-config doc for it.
- `printToml` lines 79-85: `'  url = "' + args.url + '"'` and `'Bearer ' + key + '"'` with no escaping; `parseArgs` silently ignores unknown flags and falls back to defaults on empty values.

**Notes.**

- (1) Clean, not a finding: the package listens on nothing and talks to nothing — no HTTP transport surface, no token transmission, no telemetry. The remote endpoint's own listener/auth is the vendor's hosted service (server-side), not something this package exposes locally, and it is documented as bearer-authenticated.
- (2) Observations: (a) the name `mcp-server` is a misnomer — it is a config printer, worth knowing when inventorying "MCP servers" by name; (b) TOML snippet is built by raw string concatenation, so a key/URL containing `"` or a newline produces malformed or injected TOML in the printed config (attacker would have to control the user's own key or `--url` argument — self-inflicted only, printed to stdout, not persisted); (c) `--key` on the command line puts the key into shell history / `ps` output (common to CLI flags; the README does say to prefer client secret stores); (d) the packaged `examples/example.mjs` and `example.py` do make outbound calls, but only to `ENDPOINT` (default `https://accurlex.com/mcp/stream`) when run manually.
- (3) Not reported: clean, nothing to file (repo `MrPunchLeonardo/accurlex-mcp-server` public with issues enabled and no SECURITY.md).
- (4) Not exercised: the hosted endpoint `https://accurlex.com/mcp/stream` itself (no API key; out of scope — local package only); `examples/*` were read, not run.

**Verdict: clean (probed).** Config-generator CLI named `mcp-server`: 0 listening sockets, 0 outbound requests, 5 tool schemas listed from a bundled JSON; the TOML printer does not escape user-supplied key/url (observation only).

**Evidence.** `findings/accurlex-mcp-server.cli.txt`; run outputs `tmp/c367/probe_out_default.txt`, `tmp/c367/probe_out_toml.txt`, `tmp/c367/probe_out_tools.txt`; `tmp/c367/ss_during.txt` (no `netspy.log` → 0 requests); registry `tmp/c367_npm.json`, `tmp/c367_dl.json`; repo meta `tmp/c367_accurlex-mcp-server.json`; package snapshot `tmp/c367/package/`. Not in `transport_surface.py` (no socket).
