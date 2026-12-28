# `@phren/cli` 0.4.17: stdio-only MCP (no socket at all), and its optional web UI is loopback + per-run token (7,133/week)

**Claim.** `@phren/cli` 0.4.17 is the "knowledge layer for AI agents" CLI + MCP server from `alaarab/phren` (npm; MIT; 7,133 downloads in 2026-12-21..27; tarball 6.68 MB / 1,476 files; `engines.node >=22.19.0`; bin `phren`). Its MCP server (`phren <phrenPath>` or `phren mcp`) speaks stdio only: while running it owns no listening socket and no TCP socket. The optional `phren web-ui` binds `127.0.0.1` and answers 401 to every request that does not carry the per-run `?_auth=<uuid>` token printed in its log. Verdict: **clean (probed)** — no issue (and `SECURITY.md` asks for private reports to security@alaarab.com anyway).

**What we ran (2026-12-28, node v22.24.0, vm linux, isolated `HOME=/tmp/c263/home`, `PHREN_PATH=/tmp/c263/phren`, proxies unset, cwd `/tmp/c263`; `init --preset manual --mode shared -y` first, which only writes inside the isolated HOME).**

| run | observed |
|---|---|
| static: whole `dist/` | `StdioServerTransport` in `main.js`, `mcp/plugin-mode.js`, `computers/mcp.js`, `short-lived/main.js`; **0** hits for `StreamableHTTPServerTransport`/`SSEServerTransport`; `ui/server.js` `listen(port, "127.0.0.1")`; phone bridge `listen(socketPath())` is a UNIX socket; `pair.js` `listen(port)` is the separate LAN pairing flow (code + approval on the computer) |
| A: `node dist/index.js /tmp/c263/phren` | alive after 3 s; `ss -ltnpH` and `ss -tanpH` for its pid: **0** listeners, **0** TCP sockets; stderr `phren-mcp running (...) · profile core · 9 tools`; `initialize` echoes 2025-06-18, `serverInfo` `phren-mcp` 0.4.17; `tools/list` 9 tools (`search_knowledge`, `get_memory_detail`, `get_project_summary`, `add_finding`, `revise_finding`, `list_issues`, `get_issue`, `session`, `phren_admin`); unknown tool → `isError:true`, `-32602` |
| B: profile by client name | `claude-code` / `codex` → 4 tools (lean); `cursor` / `copilot-cli` / unknown → 9 (core); `PHREN_MCP_PROFILE=full` → **68**, `=small` → 2; npm text claims 81 implementation tools |
| C: `web-ui --port 8891 --no-open` | `ss` → `127.0.0.1:8891` only; log prints `?_auth=<uuid>`; `GET /`, `/api/graph`, `/api/health` without token → 401; `GET /health` → 404; `GET /?_auth=<uuid>` → 200 with `Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-…'`; unauthenticated `POST /api/graph` → 404 |

**Why clean (probed).** There is no MCP transport socket: the server is stdio-only by construction, so nothing is reachable from the LAN or from a browser. The one listener the package does open in normal use (`web-ui`) is hard-coded to `127.0.0.1` and gated by a per-run UUID token with a nonce-based CSP on the authenticated page. `SECURITY.md` forbids public issues and names security@alaarab.com.

**Notes, not findings.** ① `pair`'s LAN HTTP server binds all interfaces by design (a phone must reach it); source shows a pairing code that never authorizes a key on its own, an approval step on the computer, and a wrong-code lockout. ② Tool count is profile-dependent (4 / 9 / 68 by client name and `PHREN_MCP_PROFILE`); README's "81" was not reached. ③ Not probed: the 68 tools' behaviour, web-ui mutations/CSRF with a valid session.

**Upstream.** No report: verdict clean. `SECURITY.md` requires private email (security@alaarab.com); mailbox unavailable, nothing to send. No issue opened.

**Evidence.** `findings/phren-cli.transport.txt`; probe scripts `/tmp/c263/probe.py`, `/tmp/c263/probe2.py`, `/tmp/c263/probe3.py` (ephemeral); `transport_surface.py` entry `@phren/cli` (clean, note only).