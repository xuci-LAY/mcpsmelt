# `@agimon-ai/po-mcp-proxy` 0.0.1-alpha.307: opt-in HTTP listener on `localhost` has no client auth and no Host/Origin check (14,714/week)

**Claim.** `@agimon-ai/po-mcp-proxy` 0.0.1-alpha.307 (npm `latest`; 14,714/week on 2026-12-21..27, 41,679 last-month) is an MCP proxy that aggregates downstream stdio/HTTP servers behind one endpoint. Its default listener is stdio; `mcp-serve --type http` starts a Node HTTP server on `localhost:<port>` (127.0.0.1). `/mcp` answers the modern `2026-07-28` protocol (`server/discover`, `tools/list`, `tools/call`) to any caller with no `Authorization` header. A request carrying `Host: evil.example` or `Origin: http://evil.example` gets the same `200` result, and an anonymous `tools/call use_tool` executed a proxied downstream tool (`echo`). `--host 0.0.0.0` binds every interface with no warning, and the LAN IP then answers `server/discover` and `tools/call` anonymously. The `/admin/shutdown` route is token-protected (`401` without it).

**What we ran (2026-12-28, node 22.24.0, vm linux, isolated `HOME`).** Config with one local stdio fixture (`echo`), `po-mcp-proxy mcp-serve -t http -p 8871 -c ./mcp-config.yaml`:

| run | observed |
|---|---|
| `ss -ltnpH` | `127.0.0.1:8871` (`localhost` default); `/health` 200 with `protocolVersion: 2026-07-28` |
| 2025-era `initialize` (protocol 2025-06-18) | `400 -32022 Unsupported protocol version: 2025-06-18`, `supported: ["2026-07-28"]` (SDK `legacy: 'reject'`) |
| `server/discover` (modern `_meta` envelope + `MCP-Protocol-Version`/`Mcp-Method` headers, no auth) | `200`, serverInfo `@agimon-ai/po-mcp-proxy` 0.1.0, `tools`/`resources`/`prompts`, instructions list proxied servers `fake (echo)` |
| same with `Host: evil.example` or `Origin: http://evil.example` | `200`, identical body; no CORS headers on `OPTIONS /mcp` (405) or `/health` |
| `tools/list` | 2 tools (`describe_tools`, `use_tool`) in meta mode |
| `tools/call use_tool` → `echo` (no auth) | `200`, `"echo:hello from assay"` |
| `POST /admin/shutdown` (no token) | `401 Unauthorized shutdown request: invalid or missing shutdown token` |
| `-t http --host 0.0.0.0 -p 8872` | binds `0.0.0.0:8872` with no warning; LAN-IP `/health` 200, `server/discover` 200, `tools/call` → `"echo:lan-anon"` |

**Where it comes from.** `src/transports/http.ts` `start()` calls `server.listen(port, host)` with a bare `http.createServer` that routes `/mcp` straight to `handleMcpRequest` → `createMcpHandler(factory, { legacy: 'reject' })`; only `GET /health` and the token-checked `POST /admin/shutdown` sit on the Hono app. `src/commands/mcp-serve.ts` sets `DEFAULT_HOST = 'localhost'`, overridable by `--host`, `MCP_HOST` or a config file. There are 0 `origin` references in `src/`; README's "Authentication boundaries" section covers only downstream URL servers and says nothing about authenticating callers of the proxy's own listener. The SDK's own docs say `createMcpHandler` is "deliberately validation-free" and tell installers to put Host/Origin validation in front of it — this package does not.

**Verdict.** `finding (low)` — ledger row `@agimon-ai/po-mcp-proxy` added. HTTP is opt-in and the default bind is loopback, so this is a DNS-rebinding precondition: a rebinding page reaches an unauthenticated `/mcp` that accepts any `Host`/`Origin` and can call every proxied downstream tool. `--host 0.0.0.0` turns that into LAN-wide anonymous use of the same tool surface. Pit: `po-mcp-proxy stop --host 0.0.0.0 --port <p>` reports the runtime unreachable ("Removed stale runtime record") and leaves the process running. Upstream: package.json `repository`/`bugs` point to `github.com/AgiFlow/po`, which returns 404 on API and web; a short report to the npm maintainer (agiflow-ai, agiflow.ai@gmail.com) is drafted in `tmp/c251_po_mcp_proxy_mail_draft.txt` but not sent — the project Outlook mailbox is temporarily blocked from sending (403 on sendMail, verification pending).

**Evidence.** `findings/po-mcp-proxy.transport.txt`; probe files under `/tmp/c251/` (`srv.log`, `srv2.log`, `ws/mcp-config.yaml`, `fake.mjs`).