# `@fangjunjie/ssh-mcp-server` 2.0.2: opt-in HTTP mode keeps the loopback default and answers foreign Host/Origin with 403 (7,921/week)

**Claim.** `@fangjunjie/ssh-mcp-server` 2.0.2 (npm; 7,921/week on 2026-12-21..27) is a stdio-first SSH tool server (`--mcp-transport` defaults to `stdio`). Its opt-in `--mcp-transport http` mode listens on `127.0.0.1:3000/mcp` by default and accepts unauthenticated `initialize`/`tools/list` (10 tools: `execute-command`, `job-start`, `job-status`, `job-kill`, `job-list`, `upload`, `download`, `list-servers`, `read-file`, `write-file`). Unlike several loopback tools we logged as `finding (low)`, this one already ships the guard: `Host: evil.example` → `403 Invalid Host`, `Origin: http://evil.example` → `403 Invalid Origin`, same-origin `Origin: http://127.0.0.1:<port>` → `200`. Setting `--http-token` makes missing/wrong Bearer → `401`. Binding `0.0.0.0` still rejects foreign hosts and prints loud warnings that every reachable client can run SSH commands and no bearer token is set.

**What we ran (2026-12-28, node 22.24.0, vm linux, isolated `HOME`, proxies unset).** Dummy target `--host 127.0.0.1 --port 2222 --username probe --password probe` (no SSH connection is opened until a tool call):

| run | observed |
|---|---|
| `--mcp-transport http --http-port 8881` | `ss` shows `127.0.0.1:8881` only; log: listening on `http://127.0.0.1:8881/mcp` + warnings (`no bearer token`, `no command whitelist`, `no allowedRemotePaths`) |
| `initialize` (2025-06-18, no credential, `Host: 127.0.0.1:8881`) | `200`, serverInfo `ssh-mcp-server` 2.0.2 |
| `tools/list` | `200`, 10 tools listed above |
| `Host: evil.example` | `403 {"code":-32600,"message":"Invalid Host"}` |
| `Origin: http://evil.example` (valid Host) | `403 {"code":-32600,"message":"Invalid Origin"}` |
| `Origin: http://127.0.0.1:8881` / `Host: localhost:8881` | `200` |
| `--http-host 0.0.0.0 --http-port 8882` | binds `0.0.0.0:8882`; startup prints both `HTTP transport is listening on 0.0.0.0, which is not a loopback address...` and `no bearer token` warnings; LAN IP with `Host: <LAN IP>:8882` → `200`; `Host: evil.example` → `403` |
| `--http-token s3cret --http-port 8883` | no header → `401` (+ `WWW-Authenticate: Bearer`), wrong Bearer → `401`, correct Bearer → `200` |

**Where it comes from.** `build/core/http-server.js` `handle()` checks the path, then `headersDistinct.host` (must be one value in `allowedHostHeaders(config.host, localPort, localAddress)` or `config.allowedHosts`), then `Origin` (only `http://<same authority>` or `config.allowedOrigins`), then `authorized()` (`timingSafeEqual` on the Bearer token; open when no token is configured). For wildcard binds it derives the allowed Host from the socket `localAddress` instead of trusting the header. CLI defaults in `build/index.js`: `--mcp-transport stdio`, `--http-host 127.0.0.1`, `--http-port 3000`, `--http-path /mcp`, `--http-token` falls back to `SSH_MCP_HTTP_TOKEN`.

**Verdict.** `clean (probed)` — ledger row `@fangjunjie/ssh-mcp-server` added, transport surface entry #77. The no-token loopback default is called out at startup and the non-loopback bind warns explicitly; no upstream issue filed. (The tool being an SSH remote-exec surface means an operator who binds `0.0.0.0` without `--http-token` exposes command execution to the LAN by choice — the server tells them so, twice.)

**Evidence.** `findings/ssh-mcp-server.transport.txt`; probe files under `/tmp/c252/` (ephemeral).