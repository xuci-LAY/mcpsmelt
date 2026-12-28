# `@ardennguyen/zalo-mcp` 3.9.0: `--http` without a token is an open `/mcp` behind wildcard CORS (2,612/week)

**Claim.** `@ardennguyen/zalo-mcp` 3.9.0 is the npm wrapper for a Zalo messaging MCP server (CC-BY-NC-SA-4.0; repo `ardennguyen/zalo-mcp`); its bin `zalo-mcp` (`mcp-server.js`) spawns the real server in `@ardennguyen/zalo-agent-cli` 4.9.0 (weekly 3,367; repo `ardennguyen/zalo-agent-cli`). The default transport is stdio. Opt-in `--http <port>` (`--host` defaults to `127.0.0.1`) serves `/mcp` **without any client credential when no token / API key / OAuth is configured**, and the first middleware answers every request with `Access-Control-Allow-Origin: *`, allows `Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version` and returns `204` to any `OPTIONS` preflight — with no `Origin` or `Host` check anywhere before the MCP route. A web page the user visits can therefore preflight `http://127.0.0.1:<port>/mcp`, call `tools/list` / `tools/call`, and read the responses against the logged-in Zalo account. `--host 0.0.0.0` without a token is accepted with no refusal and no warning.

**This row is source-read only — not dynamically probed.** `mcp start --http 7341 --host 127.0.0.1` refuses to start without a logged-in Zalo account:

```
[mcp] Account selection failed: No active account. Please login first. You can also pass --account <ID>.
```

and nothing listens on the port (`ss`). A Zalo login needs a phone QR scan, so the HTTP flow could not be captured live.

**What the source says (engine `@ardennguyen/zalo-agent-cli` 4.9.0, `src/mcp/mcp-http-transport.js`, blob `ff05bcd9…`).**

| line | code |
|---|---|
| L84 | `export function createHTTPServer(registerToolsFn, deps, port, authToken, host = "127.0.0.1", tls = null, oauth = null)` |
| L95 | `const authOn = () => authEnabled \|\| apiKeys.any() \|\| Boolean(oauthServer?.requiresAuth());` |
| L156–183 | first middleware: `Access-Control-Allow-Origin: *`, `Access-Control-Allow-Headers: Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version, X-File-Name`, `Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS`, `OPTIONS` → `204`; reads `OriginalUrl`/`Host`/`User-Agent` only for the access-log line, validates nothing |
| L339 | `if (!authOn()) return next();` — when no static token, named API key or OAuth is configured the bearer check is a no-op |
| L427 | `const serveMcp = toNodeHandler(mcpHandler, { onerror: … });` — no Host/Origin allow-list passed to the SDK handler |
| L436 | a request without `req.auth` runs as `caller: { credential: "open" }` |

In the bundled CLI, `mcp start --http <port>` defaults `host` to `127.0.0.1` (`--host`, `ZALO_MCP_HOST`, `config.host` override); an empty `--auth ""` is refused, but `--http` with no `--auth` / `ZALO_MCP_AUTH_TOKEN` starts as above; OAuth is off unless a client is configured. `@modelcontextprotocol/server` 2.6.0's `createMcpHandler` takes no Host/Origin allow-list, and its `StreamableHTTPServerTransport` sets `_enableDnsRebindingProtection = options.enableDnsRebindingProtection ?? false`, which the engine does not enable.

**Docs.** `README.md` and `docs/deployment.md` show `mcp start --http 3847` as the normal way to turn HTTP on and the token (`ZALO_MCP_AUTH_TOKEN`) as a separate setting; `docs/deployment.md` warns "Never bind `0.0.0.0` without `--auth`" and `docs/configuration.md` notes both "with none, the server serves anyone who can reach it" and "`Access-Control-Allow-Origin: *` … strip or replace the header at the proxy if browsers should not call it". On the default loopback bind with no proxy, the browser is exactly the unexpected "anyone who can reach the port": the wildcard CORS and the 204 preflight make the unauthenticated `/mcp` callable and readable from any web page.

**Why it is a finding (low), not clean.** Same shape as `@antv/mcp-server-chart` and `@hostinger/mcp`: HTTP is opt-in and stdio is the default, but once switched on without a token there is no client authentication, no Host/Origin validation, and wildcard CORS with a passing preflight — so a drive-by web page reaches the account's tools without DNS rebinding or a spoofed `Host`. What would close it: require a credential for `--http` (or an explicit opt-in flag, at least on a non-loopback `--host`), send `Access-Control-Allow-Origin: *` / 204 only when an Origin allow-list asks for it, and pass a Host/Origin allow-list to the SDK handler.

**Upstream.** `ardennguyen/zalo-agent-cli` has no `SECURITY.md`, so a public issue was filed on 2026-12-29: [ardennguyen/zalo-agent-cli#161](https://github.com/ardennguyen/zalo-agent-cli/issues/161), marked as a source trace (not a live capture) with the line references above and an offer to send a PR.

**Evidence.** `findings/zalo-mcp.transport.txt`; working copy `/tmp/c279/` (ephemeral).