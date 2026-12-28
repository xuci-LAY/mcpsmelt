# `@hasna/mementos` 0.17.11: `mementos-mcp` defaults to an HTTP listener on `127.0.0.1:8867` with no inbound credential and no Host/Origin check (59,463/week)

**Claim.** `@hasna/mementos` 0.17.11 (npm; 59,463/week on 2026-12-21..27, 153,235 last-month) ships three bins: `mementos`, `mementos-mcp`, `mementos-serve`. `mementos-mcp` is Streamable HTTP by default (`--stdio` / `MCP_STDIO=1` only on request) and binds `127.0.0.1:8867`. It answers `initialize` and `tools/list` (23 tools in the default `core` profile) to any caller; a request with `Host: evil.example` gets the same `200` answer, and an anonymous `tools/call memory_save` + `memory_list` read back the row it wrote to the local SQLite store. With `HASNA_MEMENTOS_LOCAL=1` it also spawns `mementos-serve` as a child on `127.0.0.1:19428`; that REST server returns every memory on `GET /api/memories` without a key (any `Host` header), refuses writes without a configured key (`401`) and refuses a non-`localhost:19428` Host on writes (`403`).

**What we ran (2026-12-28, bun 1.3.3, vm linux, isolated `HOME`).** No credential and no `HASNA_MEMENTOS_LOCAL` → `mementos-mcp` prints a fail-closed message, exit 1. With `HASNA_MEMENTOS_LOCAL=1 MCP_HTTP_PORT=8867`:

| run | observed |
|---|---|
| `ss -ltnpH` | `127.0.0.1:8867` (mementos-mcp) and `127.0.0.1:19428` (mementos-serve child, auto-spawned) |
| `POST /mcp` `initialize` | `200`, protocol 2025-06-18, serverInfo `mementos` 0.17.11, 23 core tools |
| same with `Host: evil.example` | `200`, identical result; no Origin check; `OPTIONS /mcp` → 405 from the SDK |
| `tools/call memory_save` (no auth) | saved `assay_probe_250`, id `6eebe7f4`; `memory_list` read it back |
| `GET http://127.0.0.1:19428/api/memories` (no auth) | `200`, row returned; also with `Host: evil.example` |
| `POST /api/memories` (no key) | `403` non-allowed Host / `401` "No API key is configured; state-changing requests are refused." from `localhost:19428` |
| `MEMENTOS_HOST=0.0.0.0 PORT=19499` mementos-serve | binds `0.0.0.0:19499` with no warning; LAN-IP `GET /api/memories` → `200` with the stored memory; writes `403` |

**Where it comes from.** `dist/mcp/index.js` `startMcpHttpServer`: `const host = options?.host ?? "127.0.0.1"`, plain `createServer` routing only `GET /health` and `/mcp`; `main()` passes `port` only (no `--host` flag). `dist/server/index.js`: `checkOriginOrHost` only runs for state-changing methods, `checkApiKey` refuses writes when no key is configured, CORS allowlist defaults to `http://localhost:19428`, and `MEMENTOS_HOST` overrides the bind address.

**Verdict.** `finding (low)` — ledger row `@hasna/mementos` added. The default bind is loopback and local mode is an explicit opt-in, so this is a DNS-rebinding precondition: the HTTP endpoint accepts any `Host`/`Origin` and needs no token, so a web page that rebinds its hostname to `127.0.0.1` can call the tool surface and read or write the local memory store. `MEMENTOS_HOST=0.0.0.0` then exposes anonymous reads of the same store to the LAN. Upstream: `repository` in package.json points to `github.com/hasna/apps`, which returns 404; a short report to the npm maintainer (andrei@hasna.com) is drafted but not sent yet — the project Outlook mailbox is temporarily blocked from sending (403 on sendMail, verification pending).

**Evidence.** `findings/mementos-mcp.transport.txt`; probe logs under `/tmp/c250/` (`mcp.err`, `srv.err`).