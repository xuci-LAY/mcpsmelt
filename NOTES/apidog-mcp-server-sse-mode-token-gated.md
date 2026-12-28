# `apidog-mcp-server` 1.0.1: opt-in SSE mode is loopback by default and token-gated (2,371/week)

**Claim.** `apidog-mcp-server` 1.0.1 (npm; ISC; **2,371 downloads** in the last week, queried 2026-12-29; no `repository` field; single bundled `lib/index.js` 1.79 MB) is the Apidog MCP client. By default it uses stdio and opens nothing. Its opt-in `--sse[=addr]` mode starts an Express server whose defaults are `127.0.0.1:3001`. Every request needs a token read from `Authorization: Bearer`, `x-mcp-token` or `?token=` and compared with `crypto.timingSafeEqual`; when `--sse-token`/`MCP_SSE_TOKEN` is unset the process generates a random 64-hex token and prints it. Without it `/sse` and `/messages` both answer 401. `Host` and `Origin` are not validated, no CORS header is returned, and `--sse=0.0.0.0:<port>` binds all interfaces without a warning, but the token gate still applies. Clean (probed).

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `APIDOG_ACCESS_TOKEN=dummy --project-id=1`).**

| run | observed |
|---|---|
| static `lib/index.js` | stdio default (`StdioServerTransport`); `--sse` starts Express with `host = "127.0.0.1"`, `port = 3001` defaults, `pY()` parses `host:port`; token from `--sse-token`/`MCP_SSE_TOKEN` else `randomBytes(32)` hex printed; `GET /sse` token-gated, `POST /messages` requires valid token or known `sessionId`; no Host/Origin check, no CORS |
| `--sse=127.0.0.1:7342` | `ss` `127.0.0.1:7342`; stdout prints generated 64-hex token. `GET /sse` no token / wrong Bearer / wrong `x-mcp-token` / `Host: evil.example` -> **401** `{"error":"Unauthorized: a valid SSE token is required."}`; `POST /messages` no auth -> 401; `POST /messages?sessionId=abc` + `Origin: http://evil.example` -> 401 |
| token + foreign Origin | `GET /sse?token=<generated>` + `Origin: http://evil.example` -> **200** `text/event-stream`, `event: endpoint` / `data: /messages?sessionId=<uuid>`, **no `Access-Control-Allow-Origin`** |
| `--sse=0.0.0.0:7344` | `ss` `0.0.0.0:7344` (no warning); token generated; `POST /messages` no auth -> 401; `GET /sse?token=<generated>` -> 200 |
| `--sse=127.0.0.1:7345 --sse-token=secret123` | no generated token line; `GET /sse` -> 401; `?token=secret123` -> 200; `Authorization: Bearer secret123` -> 200 |

**Notes.**
- `Host`/`Origin` are not validated, but unauthenticated requests get only 401 and no CORS header is sent, so a browser page cannot read responses or open an SSE stream without the token.
- `--sse=0.0.0.0:<port>` exposes the port on all interfaces without a warning; the token remains mandatory. Token in the query string is accepted and could end up in logs.
- The package has no `repository` field, so there is no upstream issue tracker to report to; no defect was found to report anyway.

**Evidence.** `findings/apidog-mcp-server.transport.txt`; package unpacked under `/tmp/c277/apidog-mcp-server_1.0.1/package`.