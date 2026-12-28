# `@roarkanalytics/sdk-mcp` 7.0.0: `--transport http` without OAuth binds every interface, needs no bearer, and reflects any Origin (8,476/week)

**Claim.** `@roarkanalytics/sdk-mcp` 7.0.0 is Roark's official MCP server (npm; 8,476/week on 2026-12-21..27; Stainless-generated, Apache-2.0, repo `roarkhq/mcp-roark-analytics`, bin `mcp-server`). It is stdio-first (`--transport` defaults to `stdio`). The opt-in `--transport http --port 3000` mode serves Streamable HTTP (protocol 2025-06-18; 2 tools on the default code surface: `execute`, `search_docs`) and, when the OAuth environment variables are **not** set, it (1) binds every interface — `app.listen(port)` with no host argument, no `--host` flag, no warning; (2) accepts requests with no `Authorization` header (`initialize`/`tools/list` 200, `Host: evil.example` 200); (3) reflects any `Origin` (`cors({origin: true})` → `Access-Control-Allow-Origin: http://evil.example`). With the README's local setup (`ROARK_API_BEARER_TOKEN` in the environment), the process credential is then used for anonymous callers: a POST from the LAN IP with `Origin: http://evil.example` and no `Authorization` returned `search_docs` results. OAuth mode (`--oauth-issuer` + `--oauth-resource-base-url`) does enforce auth: no bearer → `401 Missing bearer token` with `WWW-Authenticate`.

**What we ran (2026-12-28, node 22.24.0, vm linux, isolated `HOME`, proxies unset, dummy credential only).**

| run | observed |
|---|---|
| `mcp-server --transport http --port 8855` | `ss`: `LISTEN *:8855` (wildcard, node); log: `MCP Server running on streamable HTTP on port 8855` — nothing about the bind |
| `initialize` (2025-06-18, no credential, `Host: 127.0.0.1:8855`) | `200`, serverInfo name `roarkanalytics_sdk_api`, title `Roark` |
| `tools/list` (no credential) | `200`, 2 tools: `execute` (runs a JS `run(sdk)` in local Deno), `search_docs` |
| `Host: evil.example` | `200` |
| `Origin: http://evil.example` | `200`, `Access-Control-Allow-Origin: http://evil.example`, `Vary: Origin` |
| `POST http://<LAN IP>:8855/mcp` initialize, no credential | `200` |
| `tools/call search_docs` no credential, no env token | `isError: true`, `client_init_failed` (no API token anywhere) |
| server started with `ROARK_API_BEARER_TOKEN=dummy-env-token-123`, `tools/call search_docs` from LAN IP, `Origin: http://evil.example`, no `Authorization` | `200`, results returned |
| same server, `tools/call execute` from LAN IP, no `Authorization` | `200`, passes client init and stops only at `Deno is required for code execution but was not found` (README tells users to install Deno) |
| `--oauth-issuer … --oauth-resource-base-url … --transport http` (` :8857`) | no bearer → `401 {"code":-32001,"message":"Missing bearer token"}` + `WWW-Authenticate: Bearer resource_metadata="…/.well-known/oauth-protected-resource/mcp"`; `Host: evil.example` → `401` |

**Where it comes from.** `src/http.ts`: `streamableHTTPApp()` does `app.use(cors({ origin: true, exposedHeaders: ['WWW-Authenticate','mcp-session-id'], allowedHeaders: [...] }))` (the comment says reflecting the origin is deliberate for a public resource server whose only credential is a per-request bearer); `launchStreamableHTTPServer()` calls `app.listen(port)` with no host; when `oauth` is unset `newServer()` runs `parseClientAuthHeaders(req, false)` (required=false → `{}` when no header), and the Roark SDK then falls back to `ROARK_API_BEARER_TOKEN` from the environment. `src/options.ts`: `--transport` default `stdio`, `--port` default `3000`, `--socket` for a Unix socket, no `--host`. README: "Launching the client with `--transport=http` launches the server as a remote server… Authorization **can** be provided via the `Authorization` header using the Bearer scheme", plus a config sample pointing at `http://localhost:3000` with an `Authorization` header.

**Verdict.** `finding (low)` — ledger row `@roarkanalytics/sdk-mcp` added, transport surface entry #78. HTTP is opt-in and the remote/OAuth path is guarded, so the exposure needs the operator to pick the legacy HTTP mode; but the legacy mode is also the one the README's local config sample uses, and it has no loopback option, no warning, no mandatory bearer, and origin reflection, which together hand the env credential to any LAN host or web page that guesses the port. Issue filed at `roarkhq/mcp-roark-analytics`; we did not send a PoC (only `search_docs` and an `execute` call that never ran).

**Evidence.** `findings/roark-sdk-mcp.transport.txt`; probe files under `/tmp/c253/` (ephemeral).