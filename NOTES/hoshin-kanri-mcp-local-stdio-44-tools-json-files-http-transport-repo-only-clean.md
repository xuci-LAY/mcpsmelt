# `hoshin-kanri-mcp` 4.10.0: Hoshin Kanri X-Matrix server, local JSON mode — stdio only, 44 tools, HTTP transport not shipped — clean, no socket (129/week)

**Claim.** `hoshin-kanri-mcp` 4.10.0 (bin `hoshin-kanri-mcp` → `index-local.js`) is the local half of the Hoshin Kanri MCP offering: `serveStdio` from `@modelcontextprotocol/server/stdio`, 44 tools and 9 prompts over plain JSON files in `HOSHIN_DATA_DIR` (default `~/hoshin-data`). The production Streamable HTTP transport (`index-streamable-http.js`, port 3101 behind nginx) is in the GitHub repo but not in the npm package. The package has no `.listen(`, no `createServer`, no `node:http`/`net` import and no `fetch(` in the local entrypoint.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install hoshin-kanri-mcp@4.10.0 --registry=https://registry.npmjs.org` into `/tmp/c351/app`, 7 packages, 26 MB; fresh HOME, `HOSHIN_DATA_DIR` unset).**

| # | action | result |
|---|---|---|
| A | static grep of `index-local.js` + `lib/*.js` | `.listen(` 0, `createServer` 0, `http.createServer` 0, `express` 0, `hono` 0, `StreamableHTTP`/`SSEServerTransport` 0, `node:http`/`node:net`/`node:dgram` 0, `child_process` 0, `fetch(` 0 in the local entrypoint; `serveStdio` 1; `@resvg/resvg-js` loaded lazily for PNG export with pixel/page caps |
| B | stdio probe (`tmp/c351/probe_out.txt`) | initialize → serverInfo `hoshin-kanri-local` 4.10.0, protocol 2025-06-18, caps tools+resources+prompts; `tools/list` → **44 tools**; `prompts/list` → 9 prompts; `resources/list` → `hoshin://agenda` + `ui://hoshin/matrix`; `tools/call no_such_tool` → `isError: true` `Unknown tool: no_such_tool`; `whoami` → local mode, dataDir `~/hoshin-data`; `list_matrices` → 0 matrices |
| C | listening surface | server pid owns **0** `ss -ltnpH` lines while idle and after all calls; VM-wide 19 → 19; stdout carries only JSON-RPC, banner on stderr |
| D | repo-only HTTP transport (source read, not installed) | `app.listen(PORT)` no host (3101 behind nginx); Origin allowlist + loopback else 403, ACAO echoes Origin; Bearer mandatory on `/mcp` (401 + WWW-Authenticate); body 256 KB, batch ≤ 20, session caps per principal/org/total; no Host check; `/health` and `/mcp/info` open |

**Where it comes from.**

- `index-local.js` (45,910 B): `const dataDir = process.env.HOSHIN_DATA_DIR || path.join(homedir(), 'hoshin-data')`; `serveStdio` over `@modelcontextprotocol/server`; `report_missing_capability` calls `localCapabilityReport(args)` only — nothing leaves the machine; unknown tool → `{ error: 'Unknown tool: …' }` returned as `isError: true`.
- `lib/origin.js`, `lib/safe-endpoint.js`, `lib/listen-limits.js` are shipped but never imported by `index-local.js`; they are shared with the repository's `mcp-server/index-streamable-http.js` (51,997 B), which README says is "not part of the npm package".
- `package.json` `scripts.start`/`dev` point at `index-streamable-http.js`, absent from the tarball (`files` lists `index-local.js`, `lib/`, `README.md`, `LICENSE`); the bin and `start:local` work.
- Server creates `~/hoshin-data/{config.json, cadences.json, ideas.json, themes.json, matrices/}` as plain 0644 JSON; no credentials stored.
- Repo `wellknownmcp/hoshin-kanri`: public, MIT, 0 stars, created 2026-07-30, pushed 2026-12-21, has_issues true, SECURITY.md (security@hoshin.app; in scope: both transports, `lib/`, `https://hoshin.app/mcp`, share pages; asks for no load/DoS tests).

**Notes.**

- (1) Clean, not a finding: the npm artifact is stdio-only with no inbound socket, no outbound fetch from the local entrypoint, no child processes; unknown tool comes back `isError: true`; no credentials to leak.
- (2) Observations: three transport-guard modules ship unused by the local entrypoint; `npm start` fails in the installed package because the HTTP file is deliberately not published; the repo-only HTTP server binds all interfaces (behind nginx) and has no Host check but enforces Origin allowlist and mandatory Bearer; 4 npm versions since 2026-07-07.
- (3) No report filed: nothing to report against the published package; the repo SECURITY.md asks for e-mail, not issues, for anything exploitable, and the source review of the unpublished HTTP server found its advertised guardrails in place.
- (4) Not exercised: PNG export via `@resvg/resvg-js`; write tools; the hosted endpoint `https://hoshin.app/mcp`; the repo-only HTTP transport (not installed).

**Verdict: clean (probed).** Stdio-only local JSON mode, 44 tools / 9 prompts, 0 listening sockets, no outbound calls, unknown tool → `isError: true`.

**Evidence.** `findings/hoshin-kanri-mcp.stdio.txt`; probe `tmp/c351/probe.py`, `tmp/c351/probe_out.txt`; registry `tmp/c351_npm.json`; repo `tmp/c351_gh_repo.json`, `tmp/c351_tree.json`, `tmp/c351/repo/index-streamable-http.js`; source snapshot `tmp/c351/src/package/`. Not in `transport_surface.py` (no socket).
