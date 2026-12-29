# `@mozilla/firefox-mcp` 0.11.2: a stdio-only Firefox browser-automation MCP server whose geckodriver and Firefox children stay on 127.0.0.1; the only probe hit is a loopback URL the agent asks the browser to open (3,403/week)

**Claim.** `@mozilla/firefox-mcp` 0.11.2 is Mozilla's MCP server for browsing and debugging with Firefox (npm; MIT OR Apache-2.0; 5 versions since 2026-11-18, 0.11.2 published 2026-12-04; tarball sha256 `1610f703…`, 15 files, 1,198,066 B unpacked; bin `firefox-mcp` → `dist/index.js`; repo mozilla/firefox-mcp, 717 stars; SECURITY.md routes reports to Bugzilla). It speaks MCP over stdio only — no HTTP/SSE/Streamable HTTP mode, no `--port` or `--host` flag. The children it spawns (geckodriver 0.37.1 and Firefox 162.0.2) listen on `127.0.0.1` only, and Firefox is started with `--remote-allow-hosts localhost`.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm tarball into `/tmp/c320/app`).**

| # | action | result |
|---|---|---|
| A | `node dist/index.js` (defaults; env cleared) | log "Firefox MCP server running on stdio"; `initialize` → `protocolVersion 2025-03-26`, `serverInfo` `@mozilla/firefox-mcp` 0.11.2; `tools/list` → **37 tools**, 35 annotated (`readOnlyHint`), 2 unannotated (`clear_downloads`, `set_download_behavior`); `ss` stays at 19 listeners before and after |
| B | `--connect-existing --marionette-port 7395`, `tools/call new_page` | `isError: true` — "No Marionette listener on 127.0.0.1:7395 (connect ECONNREFUSED 127.0.0.1:7395)…"; no listener opened |
| C | `tools/call get_firefox_info` (default mode) | Selenium Manager launches the browser: `geckodriver --port=46471 --websocket-port=44415`, then `firefox --marionette --remote-debugging-port 44415 --remote-allow-hosts localhost -no-remote -profile /tmp/rust_mozprofile…` |
| D | `ss` / reachability while Firefox is up | `127.0.0.1:46471` geckodriver, `127.0.0.1:44415` firefox-bin BiDi, `127.0.0.1:39739` firefox-bin Marionette; LAN IP `169.254.114.126:46471` → connection refused; a sub-second `*:<port>` node socket appears only while selenium picks the free port; cleanup leaves 19 listeners |
| E | `--headless`, `tools/call new_page {"url":"http://127.0.0.1:7395/c320-canary"}` with a local HTTP server on 127.0.0.1:7395 | response "new page [1] → http://127.0.0.1:7395/c320-canary"; the HTTP server recorded `GET /c320-canary` and `GET /favicon.ico` — probe fired: `net.ssrf_localhost`; `list_pages` shows the about:blank page and the canary page |

**Where it comes from.**

- `dist/index.js:26218`: `new StdioServerTransport()` is the only MCP transport in the 1.12 MB tsup bundle — no `http.createServer`, no `StreamableHTTPServerTransport` / `SSEServerTransport` / `WebSocketServer` / `.listen()` anywhere in `dist/index.js`.
- `dist/index.js:30426-30590`: yargs options cover Firefox launch (`--firefox-path`, `--headless`, `--viewport`, `--profile`, `--firefox-arg`, `--pref`, `--env`, `--log-file`), connection (`--connect-existing`, `--marionette-port` default 2828), presets/tools (`--tool-preset` default `basic`, `--tools`, `--enable-script`, `--enable-privileged-context`, `--unrestricted-save-paths`), Android; there is no transport/port/host option.
- `dist/index.js:22282,22302,22308,22421-22436`: Marionette probing connects to `127.0.0.1:<port>` only (`netConnect({ host: "127.0.0.1", port })`).
- README: stdio client configs for Claude/Codex, `firefox --marionette --remote-debugging-port` for `--connect-existing`; SECURITY.md documents prompt injection, tool presets and `evaluate_script` living in the default `basic` preset.

**Notes.**

- (1) By design: the only fired probe is `new_page` fetching a loopback URL — that is a browser automation server doing its job, the same class as the ledger's existing `@mozilla/firefox-devtools-mcp` row (37 tools, not a finding). No transport finding: the MCP server opens no port, and the WebDriver/BiDi/Marionette endpoints of its child processes are loopback-only.
- (2) Observations, not findings: 2 of 37 tools carry no annotations (`clear_downloads`, `set_download_behavior`); `evaluate_script` is enabled in the default `basic` preset (documented); a sub-second `*:<port>` socket from selenium's free-port probe exists during launch; the package also ships `scripts/demo-server.js`, a manual demo fixture (not a bin) that calls `server.listen(3456)` without a host and serves a static page — it is not the MCP server and is not wired into it.
- (3) SECURITY.md asks for Bugzilla reports; nothing to report, no issue filed.
- (4) Not exercised: full browsing tool set, `--connect-existing` against a real Firefox, Android/ADB mode, extension install, privileged modules, Windows/macOS, Node 20–22, upstream `main` after 0.11.2 (cd3bc802, 2026-12-14).

**Verdict: not a finding (by design).** stdio-only MCP server (no `--transport`/`--port`/`--host`); the geckodriver and Firefox children it launches bind `127.0.0.1` only with `--remote-allow-hosts localhost`; the one probe hit is a loopback URL opened by the browser tool itself.

**Evidence.** `findings/firefox-mcp.transport.txt`; probes `tmp/c320_probe.py`, `tmp/c320_probe_tool.py`, `tmp/c320_probe_gecko.py`, `tmp/c320_probe_loopback.py`; outputs `tmp/c320_probe_A.txt`, `tmp/c320_probe_B1.txt`, `tmp/c320_probe_B2.txt`, `tmp/c320_probe_C.txt`, `tmp/c320_probe_D.txt`; package `/tmp/c320/v/pkg/package/`; installed copy `/tmp/c320/app/node_modules/@mozilla/firefox-mcp/`.