# `@effect/ui-devtools` 4.2.2: the Effect UI DevTools MCP server binds `127.0.0.1` only and rejects any request that carries an `Origin` (120,166/week)

**Claim.** `@effect/ui-devtools` 4.2.2 (npm; MIT; **120,166 downloads** in the week of 2026-12-21 to 12-27, queried 2026-12-29; repo `Effect-TS/effect`, directory `packages/ui/devtools`, active) starts an inspector overlay and an MCP server for a running Effect UI app. The listener takes only a port and hard-codes `host: "127.0.0.1"`; the CLI writes to the console that it has no `--host`. In a live run on port 7341 the process owned one listener, `127.0.0.1:7341`. `POST /mcp` answered `initialize` and listed 16 tools, and refused every request that carried an `Origin` header — `Origin: http://evil.example` and even `Origin: http://localhost:7341` both got `403`, with no CORS headers on any response. The three WebSocket routes (`/log`, `/control`, `/watch`) returned `403` to a foreign `Origin`. There is no token: the source documents that any local user can connect, as they can to a Vite dev server. Clean (probed).

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `HOME=/tmp/c282/home`).**

| check | observed |
|---|---|
| static listener (`src/node/DevToolsServer.ts` L147-151) | `NodeHttpServer.layer(createServer, { port: options?.port ?? defaultPort, host: "127.0.0.1" })`, `defaultPort = 4774`; options are `port`, `size`, `keep`, `dispatch`, `fields` — no host option; CLI usage: `--port`, `--size`, `--keep`, `--dispatch`, `--field` |
| static docblock (same file L154-162) | "listens on loopback only, and has no option to listen elsewhere. `/mcp` rejects requests that carry an `Origin` header, and the WebSocket routes accept only loopback origins … There is no token: any local user can connect, as they can to a Vite dev server." |
| static routes (`src/internal/server.ts` L80-102) | WebSocket `upgrade` helper: `allowed(origin)` is `true` when `Origin` is absent, else the URL hostname must be in `{localhost, 127.0.0.1, [::1], ::1}` or end with `.localhost`; otherwise `403` |
| `ss -ltnpH` while running (`--port 7341`) | one listener, `127.0.0.1:7341`, owned by the server pid; baseline 19 → 20 → 19 after kill |
| `GET /` | 200 `text/html`, 597,431 B viewer page |
| `POST /mcp` `initialize` (no `Origin`) | 200 `application/json`: `protocolVersion` `2025-11-25`, `serverInfo` `effect-ui-devtools` `0.1.0`, capabilities `logging`, `tools.listChanged`, `completions`; response header `mcp-session-id`; legacy `initialize` `2025-03-26` also 200 |
| `tools/list` | 16 tools: `list_sessions`, `list_instances`, `list_entries`, `count_entries`, `get_entry`, `get_chain`, `get_state`, `diff_state`, `show_entry`, `resume`, `set_recording`, `get_message_schema`, `find_instances`, `get_picked`, `dispatch`, `wait` |
| `tools/call list_sessions` | 200, `[]` (no app connected); `dispatch` → `Dispatch is off. Start the server with dispatch: true in the Vite plugin, or --dispatch.` |
| `POST /mcp` with `Origin: http://evil.example` | **403** `{"error":{"code":-32600,"message":"Origin 'http://evil.example' is not allowed"}}` |
| `POST /mcp` with `Origin: http://localhost:7341` | **403** `Origin 'http://localhost:7341' is not allowed` (constructor is strict: any `Origin` is refused) |
| `OPTIONS /mcp` (`Origin: http://evil.example`) | 403, same error; no `Access-Control-Allow-Origin` / `-Credentials` header on any response seen |
| `POST /mcp` with `Host: evil.example:7341` (no `Origin`) | 200 — no Host allow-list; a browser cannot send a cross-origin POST without an `Origin` header, so the Origin check is what closes the DNS-rebinding path |
| `GET /mcp` / `DELETE /mcp` / `tools/list` without session | 405 / 405 / 400 `MCP-Session-Id header is required` |
| WebSocket upgrade with `Origin: http://evil.example` | `/log` 403, `/control` 403, `/watch` 403 |
| WebSocket upgrade with `Origin: http://127.0.0.1:7341` or no `Origin` | `/log` 101, `/watch` 101; `Origin: http://evil.localhost` → 101 (allowed by the `.localhost` suffix rule; `.localhost` is loopback-only by specification) |

**Notes.**
- `dispatch` (send messages to the app) is behind `--dispatch`; without the flag the tool stays listed but answers `Dispatch is off…`.
- No token anywhere; the package is a development-only inspector and says so. Same line as Vite dev servers: not a finding.
- Clean (probed) in the mcpsmelt sense: no check in `probes.py` fired; it is not a security certification.

**Evidence.** `findings/ui-devtools.transport.txt`; tarball unpacked under `/tmp/c282/uidt/package`, installed under `/tmp/c282/uidt/inst`; probe scripts and output `tmp/c282_probe.py`, `tmp/c282_probe_out.txt`, `tmp/c282_probe2_out.txt`, `tmp/c282_probe3_out.txt`, `tmp/c282_probe4_out.txt`.