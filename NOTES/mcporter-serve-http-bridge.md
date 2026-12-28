# `mcporter serve --http --host 0.0.0.0` is a no-auth bridge: any LAN client can call every pooled tool; the docs say so, the startup line does not (332,977/week)

**Claim.** `mcporter` 0.20.1 (npm; 332,977/week on 2026-12-21..27, 1,523,729 last-month) is a CLI/daemon that keeps MCP servers alive and, with `mcporter serve --http <port>`, re-exposes them as one Streamable HTTP MCP bridge on `/mcp` (all pooled servers, tools named `server__tool`) and `/mcp/<server>` (bare). The default command is still a CLI that prints usage; stdio is the default `serve` mode. `--http` binds `127.0.0.1` by default; `--host 0.0.0.0` binds every interface. There is **no client authentication of any kind** — no token, no bearer, no session id — and the only gate is a `Host`/`Origin` check.

**What we ran (2026-12-28, node 22.24.0, vm linux, isolated `HOME` and `MCPORTER_DAEMON_DIR`, fake keep-alive stdio server with one `echo` tool).**

| run | observed |
|---|---|
| `mcporter serve --http 47830 --host 0.0.0.0` | stdout `MCPorter serve HTTP bridge http://0.0.0.0:47830/mcp`; no exposure/auth warning; `ss`: `LISTEN 0.0.0.0:47830` |
| `initialize` with `Host: 127.0.0.1:47830` (no auth header) | 200, `serverInfo mcporter-serve 0.20.1`, protocol 2025-06-18, no `mcp-session-id` (stateless) |
| `initialize`, `tools/list`, `tools/call fake__echo` sent to `http://<lan ip>:47830/mcp` with `Host: <lan ip>:47830`, no `--allow-host` | all 200; call returns `ECHO:hello-from-lan-ip` |
| `Host: evil.example` | 403 `Refused Host 'evil.example'. To allow it, use --allow-host evil.example` |
| `Host: 127.0.0.1:47830`, `Origin: http://evil.example` | 403 `Refused Origin 'http://evil.example'...` |
| `mcporter serve --http 47831` (default) | `ss`: `LISTEN 127.0.0.1:47831`; `initialize` 200 |

**Where it comes from.** `dist/serve.js`: `DEFAULT_SERVE_HTTP_HOST='127.0.0.1'`; `bridgeRequestUrl()` treats `localhost`, any IPv4 literal and any bracketed IPv6 literal as always-allowed `Host` (`direct`), plus the bind name on its port and any `--allow-host`; a present `Origin` must match the request origin or `--allow-host`. No credential check exists in `serve.js`. Upstream `docs/cli-reference.md` L110-142 documents the flags and the "Forwarded ports and host names" rules, including: *"The bridge accepts localhost and IPv4 or bracketed IPv6 addresses on any port"* and *"These checks do not authenticate clients. Keep the loopback bind unless you control access to the listener."* `README.md` does not list `serve` in its command table.

**Verdict.** `not a finding (by design)` — HTTP is opt-in, default bind is loopback, foreign `Host`/`Origin` get 403, and the docs explicitly disclaim authentication. `transport_surface.py` entry added as `by_design` (72 -> 73).

**The pit to avoid.** If you widen the bind (`--host 0.0.0.0`, a container port mapping or a tunnel), the startup line still just prints the URL: the Host rule lets raw-IP clients (including the LAN address) straight through without `--allow-host`, and any client that can reach the port can list and call every tool of every pooled server. Put the bridge behind an authenticating proxy, or keep it on `127.0.0.1`.

**Evidence.** `findings/mcporter.transport.txt`; probe files under `/tmp/c248/` (`fake.js`, `proj/config/mcporter.json`, `serve_out.txt`, `serve_err.txt`).
