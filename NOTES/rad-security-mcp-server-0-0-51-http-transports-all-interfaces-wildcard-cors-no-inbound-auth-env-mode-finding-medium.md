# @rad-security/mcp-server 0.0.51 — HTTP transports bind all interfaces with wildcard CORS and no inbound auth in the default env mode (finding medium)

**Verdict:** finding (medium) — probed on Node 22.24.0 (Linux). Upstream `rad-security/mcp-server` has no `SECURITY.md`, GitHub PVR is off and issues are open (0 open; 1 test issue + 49 PRs ever), so this was filed as a public issue: https://github.com/rad-security/mcp-server/issues/61

## What it is

- npm `@rad-security/mcp-server` 0.0.51 — "RAD Security MCP Server for AI-powered security insights": Kubernetes / cloud security tooling for a RAD Security account (containers, clusters, images, findings, runtime, audit, workflows, knowledge base, RADQL, dashboards, integrations). MIT; author RAD Security; ESM (`type: module`); bin `mcp-server` → `dist/index.js`; engines node >=20; deps `@modelcontextprotocol/sdk` 1.32.2, `cors` 2.8.5, `express` 4.22.3, `pino` ^9.6.0, `pino-pretty` ^13.0.0, `zod` 4.6.7. 78 versions since 2025-04-02T13:26:21Z; 0.0.51 published 2026-12-21T10:09:45Z; 63 files, 353,175 B unpacked (dist/index.js 75,394 B, dist/client.js 12,504 B, 15 operations modules); tarball 67,570 B, sha1 `4cbf9c8e82a39a2a274382c242b565bde6b37d8c` = `dist.shasum`, sha256 `37f489d8efd8610985d5a2bcecb2c89b1e22c6b2d81c9d0bc24a6af579181ecf`. Weekly downloads 2026-12-25..31 = **425** (35/29/191/78/55/14/23).
- Repo `rad-security/mcp-server`: public, 7 stars, 5 forks, `main`, MIT, has_issues true, not archived, created 2025-03-07T15:26:55Z, pushed 2026-12-21T10:07:57Z, tree 43 entries (38 blobs: `src/` mirrors `dist/`, `test/api-path.test.mjs`, `test/tenant-scope.test.mjs`, Dockerfile, start.sh, 3 workflows). No `SECURITY.md` (root or `.github/`), PVR disabled. 50 items returned by `issues?state=all`: 49 are closed PRs (security hardening incl. #56 path-segment encoding, #57 dependency upgrade, #59/#60 CVE cleanup, #41 per-request auth, #44 per-request toolkit scoping) and 1 is a closed test issue (#14); 0 open issues, 0 open PRs.

## Transport surface

- **Default stdio**: low-level SDK `Server('RAD Security MCP Server', '0.0.51')` over `StdioServerTransport`; pino logs go to fd 2 (`repo: logger.js pino.destination(2)`), stdout carries only JSON-RPC.
- **Opt-in HTTP** via `TRANSPORT_TYPE=sse|streamable` (default `stdio`; any other value exits 1). `PORT` default 3000. Logs URL as `http://localhost:<port>/…` but `app.listen(port)` has **no host argument** → Node binds the wildcard `*:PORT`.
- **Inbound auth** via `MCP_AUTH_MODE=env|header` (default `env`). `header` is only accepted with `streamable` (header + sse exits 1). `env` = every request uses the process-env `RAD_SECURITY_*` credentials, no client authentication (`clientForRequest()` returns `RadSecurityClient.fromEnv()` regardless of headers).
- **`streamable`**: `express.json()`, `cors({origin:"*", methods:[GET,POST,OPTIONS,HEAD,DELETE], allowedHeaders:[Content-Type, Authorization, mcp-session-id, mcp-protocol-version, X-Rad-Toolkits, X-Rad-Exclude-Toolkits, X-Rad-Readonly], exposedHeaders:[mcp-session-id]})`; `POST /mcp` stateless (`sessionIdGenerator: undefined`), `GET`/`DELETE /mcp` → 405, `GET /healthz` → 200 without auth. Credential errors → 401 + `WWW-Authenticate: Bearer error="invalid_token", error_description="…"` (only reached in `header` mode).
- **`sse`** (deprecated in code): `cors({origin:"*", methods:[GET,POST,OPTIONS,HEAD], allowedHeaders:[Content-Type]})`, `GET /sse` → `SSEServerTransport('/messages', res)`, `POST /messages?sessionId=`, `HEAD /sse`, `HEAD /messages`, `GET /healthz`; env credentials only.
- No `Host`/`Origin` validation anywhere; there is no `HOST` env or flag to restrict the bind address.
- **54 tools, 54/54 annotated** (all have `annotations.title`): 42 `readOnlyHint: true`, 12 `readOnlyHint: false` (`ignore_cve`, `unignore_cve`, `update_security_finding_status`, `mark_inbox_item_as_false_positive`, `run_workflow`, `create_custom_workflow`, `update_custom_workflow`, `add_workflow_schedule`, `update_workflow_schedule`, `delete_workflow_schedule`, `create_dashboard`, `update_dashboard`), `destructiveHint: true` on 3 (`unignore_cve`, `run_workflow`, `delete_workflow_schedule`). No resources, no prompts (`-32601 Method not found`). `list_accounts` only enabled for tenant-scoped clients (otherwise `{"error":"Tool \"list_accounts\" is not enabled for this session"}`).
- Outbound: `RAD_SECURITY_API_URL` (default `https://api.rad.security`) + `/authentication/authenticate` (access key → token) and REST paths built with `apiPath` tagged template (every interpolated value `encodeURIComponent`-encoded) and `assertSafeEndpoint` backstop (rejects `?`, `#`, `\`, `..`); query via `URLSearchParams`. No fs, no `child_process`.
- Live probes: `tmp/c471/proj/probe471.mjs` → `tmp/c471/probe_stdio.json`; HTTP probes `tmp/c471/http_probe.py` → `tmp/c471/http_probe.json`; end-to-end with a fake RAD API `tmp/c471/e2e_probe.py` → `tmp/c471/e2e_probe.json`.

## Finding (medium) — HTTP transports: wildcard bind + `Access-Control-Allow-Origin: *` + unauthenticated env mode

Static (`dist/index.js` L1260-1265, L1299 for sse; L1306-1327, L1391 for streamable; L1205-1210 `clientForRequest`, L1220 default `env`):

```js
app.use(cors({ origin: "*", methods: [...], allowedHeaders: [..., "Authorization", ...] }));
...
const port = process.env.PORT || 3000;
app.listen(port, () => { logger.info({ transport: "streamable", url: `http://localhost:${port}/mcp` }, "server_ready"); });
```

Observed on Node 22.24.0 with dummy `RAD_SECURITY_*` credentials and a fake API on `RAD_SECURITY_API_URL`:

| check | observed |
|---|---|
| listen (`TRANSPORT_TYPE=streamable PORT=38471`, `sse PORT=38473`) | `LISTEN 0 511 *:38471 *:* users:(("node",…))` — wildcard dual-stack, same for sse |
| `GET /healthz` no auth | 200, `Access-Control-Allow-Origin: *` |
| `OPTIONS /mcp` `Origin: https://evil.example`, ACRH `content-type,authorization,mcp-protocol-version` | 204, `ACAO: *`, `Allow-Headers: Content-Type,Authorization,mcp-session-id,mcp-protocol-version,X-Rad-Toolkits,X-Rad-Exclude-Toolkits,X-Rad-Readonly` |
| `POST /mcp` `tools/list`, `Origin: https://evil.example`, **no credential**, env mode | 200 `text/event-stream`, `ACAO: *`, full 54-tool list |
| `POST /mcp` `tools/call list_clusters`, `Origin: https://evil.example`, **no credential** | 200, `ACAO: *`; the server authenticated to the API as the operator (fake API saw `POST /authentication/authenticate {"access_key_id":"probe_access_key","secret_key":"probe_secret_key"}` then `GET /accounts/probeacct/clusters?page_size=50&page=1` with `Authorization: Bearer ory_st_probe_session_token`) and returned the API body to the caller |
| `MCP_AUTH_MODE=header` (streamable) POST without `Authorization` | 401, `WWW-Authenticate: Bearer error="invalid_token", error_description="Missing Authorization header"` (but `ACAO: *` still on the 401 and the preflight) |
| `MCP_AUTH_MODE=header`, `Authorization: Bearer abc` | 401 with credential-shape error message |
| `sse`: `OPTIONS /sse` evil origin; `HEAD /sse` | 204 `ACAO: *` `Allow-Headers: Content-Type`; 200 `ACAO: *` |

Why it matters despite the README note: the README does say `MCP_AUTH_MODE=env` is "**unauthenticated at the HTTP layer**, so it must not be reachable from untrusted networks" — but the code gives an operator no way to meet that condition with the defaults. It binds all interfaces (no `HOST` option), the README's Docker example `-p 3000:3000` publishes on all host interfaces, and `ACAO: *` on every response means any web page the operator's browser visits can POST to a loopback `http://localhost:3000/mcp` cross-origin and read the results. Anyone on the LAN, or a drive-by page, can then list and call all 54 tools with the operator's RAD Security credentials — including the 12 write tools, and reading findings, container inventories, cluster data and knowledge-base documents. The `X-Rad-Readonly: false` request header can be sent by the caller as well.

Suggested fix: bind `127.0.0.1` by default (`const host = process.env.HOST || "127.0.0.1"; app.listen(port, host, …)`) and set `HOST=0.0.0.0` where a container needs it, or use the SDK's `createMcpExpressApp({host, allowedHosts})` helper which defaults to `127.0.0.1` and enables DNS-rebinding host checks; do not send CORS headers unless an explicit origin allowlist is configured; fail closed / warn loudly when `TRANSPORT_TYPE` is HTTP and `MCP_AUTH_MODE` is unset instead of silently using `env`.

## Observations (not filed)

- Unknown tool name returns a **success** tool result (`isError` absent) with text `{"error":"Tool \"does-not-exist\" is not enabled for this session"}` — not `isError: true`, not `-32602`.
- `list_clusters {limit: "notanumber"}` passed the handler (inputSchema is descriptive; the handler went straight to the token/API call) — argument type validation is not enforced server-side.
- pino logs each invocation at info level to stderr including the tool `arguments` object (e.g. `"tool":"list_clusters","arguments":{}`); tool arguments are not redacted (credentials come from env, not arguments).
- `serverInfo` name is `RAD Security MCP Server` 0.0.51; `t.title` is inside `annotations.title` (54/54 present).
- Session token from `RAD_SECURITY_SESSION_TOKEN` is sent as `Cookie: ory_kratos_session=…` unless it starts with `ory_st_` (then `Authorization: Bearer`).
- `src/index.ts` on upstream `main` was not copied; line references are to the published `dist/index.js` (source map `dist/index.js.map` shipped).
- Not covered: real Rad Security API (no account), hosted endpoint `https://api.rad.security/mcp/`, Kubernetes deployment, Node 20/24, Windows/macOS, SSE full message flow.

## Method notes

- `npm install @rad-security/mcp-server@0.0.51 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts` (43 MB tree), Node 22.24.0, npm 10.9.9, fake `HOME=/tmp/c471_fakehome`.
- `tmp/c471/http_probe.py` spawns the server in each mode on 127.0.0.1 ports 38471–38473 with `RAD_SECURITY_API_URL=http://127.0.0.1:9` (closed) so no real API traffic; logs `tmp/c471/http_{mode}_{port}.err`.
- `tmp/c471/e2e_probe.py` runs a fake API on 127.0.0.1:38479 recording method/path/auth/body, then one unauthenticated `tools/call` from `Origin: https://evil.example`.
- Cleanup: all three servers terminated; `ss -ltnpH | wc -l` back to 19.
