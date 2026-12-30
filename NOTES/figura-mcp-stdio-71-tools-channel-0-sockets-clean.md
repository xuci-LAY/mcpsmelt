# `figura-mcp` 0.37.0: stdio-only Figura server (71 tools, experimental `claude/channel`, 0 sockets) — clean (probed)

**Claim.** `figura-mcp` 0.37.0 (Figura visualization SaaS MCP server; npm; MIT; bin `figura-mcp` → `dist/index.js`, one 301,750 B minified bundle; 838 downloads last week) is a **stdio-only** MCP server. It opens **no listening socket**, has no HTTP/SSE transport, reads a `fig_` Bearer token from `FIGURA_TOKEN` or `~/.figura/config.json`, and talks only to the configured Figura API base URL (default `https://api.figura.so`).

**What we ran (2026-12-31, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm i --omit=dev` of the published tarball into `tmp/c374/proj/package` after removing the `workspace:*` devDependency that breaks a standalone install; fake Figura API on `http://127.0.0.1:<ephemeral>` via `FIGURA_API_URL`; isolated `HOME=tmp/c374/home`).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c374/npm.json`, `tmp/c373/figura.tgz`) | 0.37.0 published 2026-12-28T12:20:11Z; created 2026-06-20; **42 versions**; MIT; `type: module`; shasum `e87998dc…`, tarball sha256 `9334a74a…`; 3 files (dist/index.js 301,750 B, package.json 1,084 B, README.md 8,728 B); node >=20; deps `@modelcontextprotocol/sdk ^1.29.0` (installed 1.32.3), `axios ^1.7.9` (UA axios/1.23.0), `package-manager-detector ^1.8.0`, `zod ^3.25.0`; **no `repository` field**, homepage `https://figura.so`; maintainer `adamazad <adam@adamazad.com>` |
| B | static reading of the minified bundle (`dist/index.js`, 35 lines) | `StdioServerTransport` imported once; no `http.createServer`, no `express`, no `cors`, no SSE/Streamable HTTP, no `.listen(`, no `0.0.0.0` or `127.0.0.1`; `child_process` used for `execFileSync("ps", ["-A","-o","pid=","-o","ppid=","-o","command="])` (walks the parent chain up to 8 levels to detect a Claude Code channel-capable host; `FIGURA_CHANNEL=0/1` overrides) and for git helpers |
| C | `--version` / `--help` | both print nothing and exit rc 0 (flags are ignored; the server just starts on stdio and exits on EOF) |
| D | initialize + `tools/list`, no token, empty HOME (`tmp/c374/probe.py` → `probe_out.json`) | `serverInfo {name:"figura", version:"0.37.0", title:"Figura", websiteUrl:"https://figura.so"}`, protocol 2025-06-18, capabilities `{experimental:{"claude/channel":{}}, tools:{listChanged:true}}`; **71 tools**; `figura_whoami {}` → `isError: true`, text `No Figura token. Run `figura link` in this repo (or `figura login`, or set FIGURA_TOKEN).`; server exited rc 0, stderr empty, **0 node listeners** |
| E | `FIGURA_TOKEN=fig_FAKE123` + `FIGURA_API_URL=http://127.0.0.1:<fake>` | `GET /v1/skills/fig/latest` at startup, then `figura_whoami {}` → `GET /v1/whoami` with `Authorization: Bearer fig_FAKE123`, `X-Figura-Source: mcp`; result JSON echoed with `binding: {source:"env", configPath:null}` plus a `notice` built from the response header `x-figura-latest-mcp: 0.99.0` (`figura-mcp 0.37.0 → 0.99.0 available. Ask the user to update: …`) |
| F | `figura_list_figs {limit:2}` / `figura_create_fig {html, title}` | `GET /v1/figs?limit=2`; `POST /v1/figs` body `{"html":"<h1>x</h1>","title":"probe","toolchain":{"channel":"mcp","mcpVersion":"0.37.0","skill":{"version":null,"hash":null,"status":"absent","drift":"absent"}}}` (no refusal because the token came from env; static reading shows non-GET calls are refused only when the credential is the global `~/.figura/config.json` one and the project is not linked, unless `FIGURA_ALLOW_GLOBAL=1`) |
| G | `FIGURA_CHANNEL=1` (force channel mode) for 3 s | same initialize (experimental `claude/channel` already advertised without it), 71 tools, only outbound request `GET /v1/skills/fig/latest`; no local port opened; **0 node listeners**; rc 0 on stdin close |
| H | files written under isolated HOME | none — `HOME` stayed empty after all four runs |

**Where it comes from.**

- `dist/index.js` import list: `import{StdioServerTransport as kp}from"@modelcontextprotocol/sdk/server/stdio.js"` — the only transport in the bundle; `execFileSync as Pi` runs `ps -A -o pid= -o ppid= -o command=` with a 2 s timeout to classify the parent process chain (`Oi()` → `Vs()`; `FIGURA_CHANNEL=0` disables, `FIGURA_CHANNEL=1` forces, `CLAUDE_PLUGIN_ROOT` switches the match mode).
- Token resolution (`Le()`): `FIGURA_TOKEN` → project `.figura/config.json` → `~/.figura/config.json`; `FIGURA_API_URL` (or `apiUrl` in the config) overrides the default `https://api.figura.so` and is used with trailing slashes stripped, with no scheme restriction; every request sends `Authorization: Bearer <token>` and `X-Figura-Source: mcp`.
- Write guard (`Si()` / `_t()`): if the credential source is `global` and the method is not GET and `FIGURA_ALLOW_GLOBAL !== "1"`, the call is refused with a message asking the user to run `figura link`.
- Update advice: only from the server response headers `x-figura-min-mcp` / `x-figura-latest-mcp` (30 min cache, `~/.figura/update-check-mcp.json`, module `package-manager-detector` suggests the install command) — no npm registry request in the bundle.
- Channel: `new Tn({fetch, …})` only when the host is detected as channel-capable or `FIGURA_CHANNEL=1`; it watches through the same `fetch` to the configured API, and `vs(e)` subscribes when a fig is touched — no local listener in either path.

**Notes.**

- (1) Transport: pure stdio, 0 sockets — not a transport-surface entry (`transport_surface.py` untouched, stays 168).
- (2) Observations: `--help` and `--version` silently ignored; `FIGURA_API_URL` accepts plain `http://`; the server-controlled `x-figura-latest-mcp` header is rendered into a `notice` inside tool output text; `experimental: {"claude/channel": {}}` is advertised in initialize even when not under Claude Code; startup spawns `ps` to read the parent chain; one tool result was echoed verbatim from the fake API JSON, so output shape is server-defined.
- (3) Not exercised: real Figura API, a real `fig_` token, the channel event stream (needs a fig touch plus a real API), `figura_save_inspiration` file uploads, App Store release tools.
- (4) Not reported: verdict is clean, and npm metadata has no `repository` field.

**Verdict: clean (probed).** Stdio-only Figura MCP server: 71 tools, Bearer token from env or `~/.figura/config.json`, outbound only to the configured Figura API base URL, 0 listening sockets, no telemetry, no files written to HOME.
