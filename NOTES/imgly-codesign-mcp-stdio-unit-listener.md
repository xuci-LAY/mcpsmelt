# `@imgly/codesign-mcp stdio` needs no account, but leaves a detached CoDesign daemon and its loopback engine-unit ports running after your MCP client exits (102,951/week)

**Claim.** `@imgly/codesign-mcp` 0.9.0 (npm, IMG.LY; 102,951/week on 2026-12-21..27, 367,893 last-month) is a stdio MCP server (`codesign-mcp stdio`) that handshakes with no login and lists 17 tools. Bare `codesign-mcp` only prints usage (exit 2) — the earlier `needs credentials` row was that. While a session runs, the client process spawns a detached `main.js server star` daemon and one `unit --kind design` worker per design; each worker opens two OS-assigned **loopback** HTTP ports. After the stdio client closes stdin and exits rc 0, the daemon (reparented to pid 1) and the unit keep those ports open.

**What we ran (2026-12-28, node 22.24.0, vm linux, isolated `HOME`, npm install 289 packages, tarball 11,185,205 B).** Telemetry env off for the probe (`IMGLY_TELEMETRY=off IMGLY_ERROR_REPORTING=off IMGLY_PLUGIN_TELEMETRY=off`), proxy vars stripped.

| run | observed |
|---|---|
| `codesign-mcp stdio` → `initialize` | protocol 2025-06-18, serverInfo `codesign` 0.9.0, no account/token |
| `tools/list` | 17 tools: edit, preview, import, open, export, designs, scorecard, rename, checklist, view, asset_search, asset_add, asset_generate, diagnostics, login, logout, read_skill_resource |
| `ss -ltnpH` during session | two `127.0.0.1:<ephemeral>` listeners owned by the design `unit` (e.g. 43053, 45017), parent `server star` |
| client stdin closed, rc 0 | daemon `server star` (ppid 1) + `unit --kind design` still running, still listening on 127.0.0.1:36227 and 127.0.0.1:33495 |
| `Host: evil.example` on a unit port | 403 `forbidden` (host-guard.js allowlist 127.0.0.1 / localhost / [::1]) |
| `http://<non-loopback-ip>:<port>/` | connection refused (bound 127.0.0.1 only) |

**Where it comes from.** `@imgly/codesign-server/dist/services/viewer/listener.js`: `opts.host ?? '127.0.0.1'`, `app.use(hostGuard)`, `app.listen(opts.port ?? 0, host)`. `host-guard.js` allows only loopback Hosts and rejects a foreign Origin on mutating routes (`originGuard` on `POST /api/login/start`, `POST /api/design/:id/export/mp4`). README: `IMGLY_ENGINE_IDLE_TIMEOUT` default 300 s, `IMGLY_MAX_ENGINES` default 4.

**Verdict.** `clean (probed)` — ledger row `@imgly/codesign-mcp` updated from `needs credentials (not tested)` (85,980 → 102,951 downloads, tools `—` → 17). The only listeners are loopback-only view-editor/engine-unit ports behind a Host allowlist; nothing is bound off-loopback. Ledger is not told the size of the residue: the detached daemon outlives the client until the idle timeout, so a host that launches many MCP clients briefly accumulates `server star` + unit processes.

**The pit to avoid.** If you script `codesign-mcp stdio` (CI, one-shot agents), the MCP client exiting is not the end: a reparented `server star` daemon and its design unit keep running with loopback HTTP ports until `IMGLY_ENGINE_IDLE_TIMEOUT` (300 s). Also note usage data is on by default (one event per tool call); opt out with `IMGLY_TELEMETRY=off` or `cdsn telemetry off`.

**Evidence.** `findings/codesign-mcp.stdio.txt`; probe script and logs under `/tmp/c249c/` (`stdio_probe.py`, `probe1.txt`).
