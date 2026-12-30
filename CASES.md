# Case 001 — `@modelcontextprotocol/server-pdf` (npm, ~2.7M downloads/week)

中文版：[`CASES.zh-CN.md`](CASES.zh-CN.md)

**Verdict: medium.** Not a vulnerability in the usual sense — a default that turns a local
helper into a network service, with the package's own log warning about it.

**Upstream:** https://github.com/modelcontextprotocol/ext-apps/issues/912

**Build tested:** 2.2.0, `npx -y @modelcontextprotocol/server-pdf`, no arguments, Linux.

## Reproduce in one command

```bash
python3 probe_transport.py --cmd "npx -y @modelcontextprotocol/server-pdf"
```

Output on this machine (2 vCPU / 3 GiB), 2026-12-22 02:38 CST:

```json
{"port": 3001, "addr": "*", "findings": [
  {"id": "transport.bind_all", "severity": "medium"},
  {"id": "transport.no_auth", "severity": "medium",
   "evidence": "event: message\ndata: {\"result\":{...\"serverInfo\":{\"name\":\"PDF Server\",\"version\":\"2.0.0\"}}}"},
  {"id": "transport.cors_wildcard", "severity": "medium"}
]}
```

All three hold at once, with no credential of any kind. The command starts the server itself,
finds the port by diffing `ss -ltnH`, and reaps the process group — no manual steps, so anyone
who clones the repo reproduces the same bytes. That is the difference between evidence and a
claim.

## Observed

```
[pdf-server] Ready (1 URL(s) configured)
Warning: Server is binding to 0.0.0.0 without DNS rebinding protection.
```

```
$ ss -ltn | grep 3001
LISTEN 0 511 *:3001 *:*
```

Unauthenticated `initialize` and `tools/list` both succeed, and the response carries
`Access-Control-Allow-Origin: *`:

```
$ curl -s -X POST http://127.0.0.1:3001/mcp -H 'content-type: application/json' \
    -H 'accept: application/json, text/event-stream' \
    -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'

event: message
data: {"result":{"tools":[{"name":"list_pdfs",...},{"name":"read_pdf_bytes",
       "description":"Read a range of bytes from a PDF ...","inputSchema":{...
       "url":{"type":"string","description":"PDF URL or local file path"}...}}]}}
```

## What held up (say this part too)

Two controls are in place, and they are the reason this is not a file-disclosure story:

- Local paths outside an allowlist are refused: `Local file not in allowed list: /tmp/proof.pdf`
  (`Allowed directories:` was empty by default).
- Plain `http://` URLs are refused: `Only HTTPS URLs are allowed`, which blocks the usual
  `169.254.169.254` metadata trick.

## What remains

Anything that can reach port 3001 — another container on the same bridge network, a colleague
on the same LAN, or a page in a browser talking to `localhost` given the wildcard CORS — can
call the tools with no credential. If an operator has configured an allowlist (the normal use
for "read my PDFs"), those documents are readable by whoever reaches the port.

## The fix we would send

1. Default the listener to `127.0.0.1`; make `0.0.0.0` an explicit `--host` choice.
2. If it listens broadly, require a bearer token and refuse to start without one.
3. Narrow `Access-Control-Allow-Origin` to the app origins in use.

Issue opened upstream with this reproduction; PR offered. Nothing was pointed at anyone
else's infrastructure — every check ran against a local process on this machine.

---

# Case 002 — `@edgescaleai/cube-mcp` (npm, 4,764 downloads/week)

**Verdict: medium.** `tools/call` for a tool that is not in `tools/list` returns a normal
JSON-RPC `result` with `isError: false` and the error buried in text, instead of a `-32602`
protocol error. Same contract break as `@roychri/mcp-server-asana` #69 and `mysql-mcp-server`.

**Upstream:** npm metadata points at `github.com/edgescaleai/cube-mcp`, which is 404 — no
public tracker to file on (recorded here so it can be handed over if a repo appears).

**Build tested:** 0.4.0 package (serverInfo `cube-agent` 1.30.0, 52 tools), `npx -y @edgescaleai/cube-mcp`, Linux.

```bash
python3 check.py --name @edgescaleai/cube-mcp --cmd "npx -y @edgescaleai/cube-mcp"
```

Transcript (`findings/cube-mcp.unknown-tool.txt`):

```
send → {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"mcpsmelt_tool_that_does_not_exist","arguments":{}}}
recv ← {"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"Unknown tool: mcpsmelt_tool_that_does_not_exist"}],"isError":false}}
```

Fix: raise the SDK's unknown-tool error (JSON-RPC `-32602`) instead of catching it and wrapping
it in a text result.

---

# Case 003 — `threejs-devtools-mcp` (npm, 9,255 downloads/week)

**Verdict: low.** The stdio binary starts a devtools bridge with a host-less
`httpServer.listen(port)`, so Node binds all interfaces while the browser only needs localhost.
No Host/Origin check and no token: from the LAN IP, `/__devtools_status` and `/bridge.js`
(`Access-Control-Allow-Origin: *`) answer `200`, and an unauthenticated WebSocket upgrade gets
`101`. Every path is proxied to the auto-detected dev server.

**Upstream:** https://github.com/DmitriyGolub/threejs-devtools-mcp/issues/11 (filed 2026-12-23).

**Build tested:** 0.5.0, stdio bin (`npx -y threejs-devtools-mcp`), Linux.

```bash
BRIDGE_PORT=19422 npx -y threejs-devtools-mcp &
ss -ltn | grep 19422                     # LISTEN *:19422
curl -s http://<LAN-IP>:19422/__devtools_status
curl -sI http://<LAN-IP>:19422/bridge.js # Access-Control-Allow-Origin: *
```

Full transcript: `findings/threejs-devtools-mcp.transport.txt`. Note: the automated check also
flagged `/mcp` as unauthenticated; that was a sandbox artefact (the bridge proxied `/mcp` to an
unrelated local Caddy on :8080) and is **not** part of this finding.

Fix: `httpServer.listen(port, '127.0.0.1')` and reject WebSocket upgrades whose Origin/Host is
not the loopback URL.


---

# Case 004 — `simple-loki-mcp` (npm, 3,034 downloads/week)

**Verdict: low.** All three tools (`query_loki`, `get_label_values`, `get_labels`) are
returned with an **empty description** (`"description": ""`). The source registers them as
`server.tool("query_loki", {schema}, handler)` — the SDK overload without the description
argument — so an agent has nothing to pick by. Same class as `@fanyangmeng/ghost-mcp`.

**Upstream:** https://github.com/ghrud92/simple-loki-mcp (issue not filed yet).
**Build tested:** 0.0.9, stdio (`npx -y simple-loki-mcp`), Linux.
**Evidence:** `findings/simple-loki-mcp.check.json`, `findings/simple-loki-mcp.descriptions.txt`.

Fix: pass a description as the second argument to `server.tool(name, description, schema, handler)`
for each of the three tools.


---

# Case 005 — `notebooklm-mcp` (npm, 2,705 downloads/week)

**Verdict: medium.** `tools/call` for a tool name that is not in `tools/list` comes back as a
normal JSON-RPC `result` whose text is `{"success": false, "error": "Unknown tool: …"}` — no
`isError: true`, no `-32602`. Clients that branch on `isError` read it as a successful call. Same
contract break as `roychri/mcp-server-asana#69`. (`notebooklm-mcp-cli` on PyPI is a different
package.)

**Upstream:** https://github.com/PleasePrompto/notebooklm-mcp — **archived 2026-09-10**, GitHub
returns `403 Repository was archived` on issue create; no upstream channel. Source
`src/index.ts` `default:` branch (~line 399) returns the JSON body directly.
**Build tested:** 2.0.0, stdio (`npx -y notebooklm-mcp`), 20 tools, Linux.
**Evidence:** `findings/notebooklm-mcp.check.json`.

Fix (for a fork): throw `new McpError(ErrorCode.InvalidParams, "Unknown tool: " + name)` from the
`default:` branch, or at minimum set `isError: true` on the returned content.

---

# Case 006 — `infy-mcp-playwright` (npm, 121 downloads/week)

**Verdict: medium.** Advertised as an MCP Playwright server, but `bin/cli.js` only does
`require('../server.js')`, which starts an Express app on `0.0.0.0:3000` (`app.listen(PORT)`),
with no auth and no Host/Origin check. `POST /run-test` drives a real browser (`click`, `fill`,
`press`, `screenshot`, …). Launched the way an MCP client launches stdio servers, it never
answers `initialize` and exposes the API to the LAN meanwhile.

**Upstream:** https://github.com/sujeet0414/Infy_mcp_playwright/issues/2 (filed 2026-12-23).
**Build tested:** 1.1.19, `npx -y infy-mcp-playwright`, Linux.
**Evidence:** `findings/infy-mcp-playwright.check.json` (`transport.bind_all tcp/3000`, `alive_at_end: true`).

Fix: either ship a real stdio MCP entrypoint, or bind `127.0.0.1` and require a token on `/run-test`.

[End of file.]

---

# Case 007 — Thirteen servers, one broken contract: an unknown tool name is answered as a *successful* `tools/call`

**Verdict: medium (pattern, 13 servers, ~53.5k downloads/week combined).** Ask these servers to call a
tool that is not in their own `tools/list`, and they do not return a JSON-RPC error (`-32602`) and
do not set `isError: true`. They return a plain `result` whose text or structured payload happens
to say "Unknown tool" / "not found". Per the MCP spec, a tool execution error is reported as a
result with `isError: true`; a malformed request such as an unknown tool name is a protocol error.
An agent that branches on `isError` — which is what the spec tells it to do — reads these as
successful calls and moves on.

This is one bug with thirteen unrelated authors, which is why it is a case and not ten separate notes.
First filed as `roychri/mcp-server-asana#69`; the rest were found by the same one-request probe
(`tools/call` with `{"name": "mcpsmelt_tool_that_does_not_exist", "arguments": {}}`).

| server (npm unless noted) | dl/week | upstream | what comes back in `result.content[0].text` |
|---|---:|---|---|
| `mysql-mcp-server` (PyPI) | 36,011 | designcomputer/mysql_mcp_server | `Error calling tool mcpsmelt_tool_that_does_not_exist` |
| `@roychri/mcp-server-asana` | 5,926 | roychri/mcp-server-asana#69 | `{"error":"Unknown tool: …"}` |
| `@edgescaleai/cube-mcp` | 4,764 | repo 404 | `Unknown tool: …` |
| `notebooklm-mcp` | 2,705 | PleasePrompto/notebooklm-mcp (archived) | `{"success": false, "error": "Unknown tool: …"}` |
| `terraform-mcp-server` | 1,382 | thrashr888/terraform-mcp-server | `{"status":"error","error":"Unknown tool: …"}` |
| `bitrix24-tasks-mcp-server` | 1,225 | no repository in npm metadata | `{"success": false, "error": "Tool is not exposed by the active profile: …"}` |
| `@aiondadotcom/mcp-ssh` | 470 | aiondadotcom/mcp-ssh | `{"error":"Unknown tool: …"}` |
| `@popstas/planfix-mcp-server` | 296 | popstas/planfix-mcp-server | `{"error": "Handler not found for tool: …"}` (`structuredContent.error`; also swallows thrown handler errors) |
| `openapi-mcp-server` | 260 | janwilmake/openapi-mcp-server | `result.content` is `[]`; the error sits in a non-standard sibling `result.toolResult` (`Error: Unknown tool: …`, `isError: true` nested one level too deep), top-level `isError` absent |
| `@noves/noves-mcp-server` | 239 | no repository in npm metadata | `Error: Unknown tool: …` |
| `@push-based/angular-toolkit-mcp` | 93 | push-based/angular-toolkit-mcp | result `content` is double-wrapped: outer `isError: false`, inner content block `isError: true` (`Tool not found: …`) |
| `sonos-ts-mcp` | 91 | Tommertom/sonos-ts-mcp | `Unknown tool: …` |
| `omerta-mcp` | 83 | OmertaDev/Omerta (`omerta-mcp/index.js:790`) | `{"error": "unknown_tool", "name": "…"}` |

**Evidence:** `findings/{mysql-mcp-server,roychri__mcp-server-asana,edgescaleai__cube-mcp,notebooklm-mcp,terraform-mcp-server,bitrix24-tasks-mcp,aiondadotcom__mcp-ssh,popstas__planfix-mcp-server,openapi-mcp-server,noves__noves-mcp-server,sonos-ts-mcp,omerta-mcp,push-based__angular-toolkit-mcp}.check.json`
(each contains `proto.unknown_tool`, severity `medium`).

Why it matters more than a cosmetic status code: an LLM driving tools has no reliable way to tell
"the call worked and the answer is a sentence about an unknown tool" from "the call failed". Look
at `notebooklm-mcp` and `bitrix24`: the payload is literally `{"success": false}`. The server knew
it failed and encoded that as a successful JSON-RPC response. Retry logic, error handling and
audit logs all see green. And `planfix-mcp-server` shows the second half of the same mistake —
`src/server.ts:94-105` routes both "handler not found" and a thrown exception through the same
`getAnswerJson({error})`, so a crashing handler also reports success.

Two servers (`cube-mcp`, `noves-mcp-server`) and `bitrix24-tasks-mcp-server` publish no repository
link, so there is nowhere to file it. That is a finding in itself: three of thirteen have no upstream
channel at all. (`openapi-mcp-server` is a special case: its published 2.1.0 tarball, `index.js:211-223`,
returns `{ toolResult: { content: […], isError: true } }` from the catch block, so the wire result
is `{"content":[],"toolResult":{…}}`. The repo's `worker.ts:646` already builds a standard
top-level `isError: true`; users install the npm artifact.) (`sonos-ts-mcp` also leaves the link out of its npm metadata, but the repo was
found on GitHub: Tommertom/sonos-ts-mcp.)

## The fix we would send

In the tool dispatch switch, make the default branch a protocol error, not a return value:

```ts
throw new McpError(ErrorCode.InvalidParams, `Unknown tool: ${name}`);
```

and make sure the `try/catch` around a handler rethrows `McpError` instead of wrapping it in a
success object. For a server that wants to stay lenient, the minimum is `isError: true` on the
result — but `-32602` is the right answer for "you asked for a tool that does not exist".

# Case 008 — Six servers ship tools the model cannot choose between: empty `description` on every tool

**Verdict: low (pattern, 6 servers, 79 tools flagged, ~21.7k downloads/week combined).** Every one
of these servers answers `tools/list` with `description: ""` for some or all of its tools. A
description is the only thing an LLM has to decide *when* to call a tool; a schema tells it how.
With the string missing, the model sees `search`, `update-flows` or `get_duplicate_packages` as a
name and a parameter list and has to guess from the name alone — across a large tool list those
tools are effectively invisible, and wrong picks look like model error, not a server bug.

All six are the same slip in the TypeScript SDK: the 3-argument `server.tool(name, schema, handler)`
overload puts the description in the **second** argument, and the second argument here is the Zod
raw shape. The 4-argument overload — or `server.registerTool(name, { description, inputSchema }, handler)`
— is the one that carries it. It is easy to miss because the server still works; the protocol
just carries an empty string.

| server | dl/week | tools with empty description | upstream |
|---|---:|---:|---|
| `@fanyangmeng/ghost-mcp` | 9,978 | 42 / 42 (also no `inputSchema` properties) | no repository in npm metadata |
| `@rsdoctor/mcp-server` | 6,406 | 1 / 15 (`get_duplicate_packages`) | web-infra-dev/rsdoctor |
| `simple-loki-mcp` | 3,034 | 3 / 3 (`query_loki`, `get_label_values`, `get_labels`) | ghrud92/simple-loki-mcp |
| `wikipedia-mcp` | 949 | 2 / 2 (`search`, `readArticle`) | timjuenemann/wikipedia-mcp — issue #1 filed 2026-12-23 |
| `node-red-mcp-server` | 839 | 20 / 20 (`get-flows`, `update-flows`, `inject`, `search-nodes`, …) | karavaev-evgeniy/node-red-mcp-server — draft issue written |
| `@regle/mcp-server` | 462 | 11 / 11 (`regle-*`) | victorgarciaesgi/regle — draft issue written |

**Evidence:** `findings/{ghost-mcp,rsdoctor__mcp-server,simple-loki-mcp,wikipedia-mcp,node-red-mcp-server,regle__mcp-server}.check.json`
(each carries `schema.description`, severity `low`; per-tool counts in the `findings` array).

Two things stand out beyond the count. First the blast radius is uneven: `rsdoctor` has one of its
fifteen tools affected while `node-red-mcp-server` and `@regle/mcp-server` register *every* tool
through the 3-argument form — it is a single coding habit, copied across the file. Second, the
heaviest one, `ghost-mcp` (9,978/wk, 42 tools), also sends no input-schema properties, so its
tools have neither a description to pick them by nor parameters the client can validate; and its
npm metadata has no repository, so there is nowhere to file it. Four of the six have a public
tracker: one issue is filed (`wikipedia-mcp#1`), two more have drafts ready, and `rsdoctor` is a
maintainer-side fix in the SDK usage of a single tool.

## The fix we would send

Give every tool a sentence in the second slot, or switch to the object form:

```ts
server.registerTool(
  "search",
  { description: "Search Wikipedia and return matching articles", inputSchema: { query: z.string() } },
  async ({ query }) => { ... }
);
```

If you are stuck on the legacy overload, the description is the second argument *before* the
schema: `server.tool("search", "Search Wikipedia and return matching articles", { query: z.string() }, handler)`.
A description is not documentation for humans here — it is the routing signal the client shows
the model.

# Case 009 — `@ardennguyen/zalo-agent-cli` (npm, ~3.4k downloads/week): one issue, fixed in the release the same day

中文版：[`CASES.zh-CN.md`](CASES.zh-CN.md)

**Verdict: low → fixed upstream in 4.10.2.** The opt-in HTTP transport (`mcp start --http <port>`) with no token sent `Access-Control-Allow-Origin: *` on every response, answered every preflight `204` and read neither `Host` nor `Origin`. Graded low rather than medium because the transport is opt-in (stdio is the default) and the server refuses to start without a logged-in Zalo account, so the call was made from source, not from a live socket.

**Upstream:** https://github.com/ardennguyen/zalo-agent-cli/issues/161 — opened 2026-12-29 07:15 UTC; maintainer confirmed and invited a PR 2026-12-30 07:23 UTC; fixed by PR #166 ("an HTTP server with no token serves its own machine only", `Fixes #161`), merged 07:56 UTC and released as 4.10.2 at 08:56 UTC. Verification comment: https://github.com/ardennguyen/zalo-agent-cli/issues/161#issuecomment-8215816088

## What was wrong

- `src/mcp/mcp-http-transport.js`: the first middleware set `Access-Control-Allow-Origin: *` and `Allow-Headers: ..., Authorization, ...` and answered `OPTIONS` with `204` — before auth and for any origin.
- `authOn()` is true only with `--auth <token>`, a named API key or OAuth; otherwise `/mcp` ran with no credential.
- `toNodeHandler(...)` was given no Host/Origin allow-list, and the SDK's DNS-rebinding protection defaults to off.

## What the fix does (4.10.2)

- New `src/mcp/open-access.js`: `whyNotLocal(req)` returns `peer` / `forwarded` / `host` / `origin` / `null`. With no credential set, the HTTP layer answers `403 local_only` before any route, preflight included, re-evaluated on every request (an API key added or removed at runtime switches the branch).
- `Access-Control-Allow-Origin` is echoed only for a local `Origin` (`isLocalOrigin`) with `Vary: Origin`; never `*` in the no-credential branch. With a token nothing changed.
- `ZALO_MCP_LOCAL_PEERS=gateway` for a server that itself runs in a container or VM.

## Checked against the npm release (2026-12-30)

Pulled `@ardennguyen/zalo-agent-cli@4.10.2` (shasum `0950c501cd2f55cdd70e1a6708ca5fa63f34ec2a`) and ran `whyNotLocal` / `isLocalOrigin` on synthetic requests:

| Request (loopback peer unless noted) | `whyNotLocal` |
|---|---|
| loopback Host, no Origin | `null` (allowed) |
| `Origin: http://evil.example` | `origin` |
| `Host: evil.example:38471` + matching Origin | `host` |
| `Host: evil.example:38471`, no Origin | `host` |
| `X-Forwarded-For: 1.2.3.4` | `forwarded` |
| `Sec-Fetch-Site: cross-site` | `origin` |
| peer `10.1.2.3` | `peer` |
| `Origin: http://localhost:3000`, loopback Host | `null`, `isLocalOrigin` true |

Still gated: `mcp start --http` needs a logged-in Zalo account, so no live socket was opened in our environment; the check is the shipped module's own logic plus the repo's `tests/unit/open-access.test.js`.

## What remains

- The credential branch is unchanged: with a token, `Access-Control-Allow-Origin: *` is still sent; the bearer check is what protects it.
- `mcp start --http --host 0.0.0.0` still binds all interfaces; with no credential only this machine's callers are served, and the docs say to set a token for LAN use.

# Case 010 — `@profullstack/autoinfluencer` (npm, ~100 downloads/week): one issue, fixed on main the same day

中文版：[`CASES.zh-CN.md`](CASES.zh-CN.md)

**Verdict: medium → fixed upstream on main (0.3.2, not yet on npm at the time of writing).** `autoinfluencer serve` (default `127.0.0.1:8787`, `local: true`) sent `Access-Control-Allow-Origin: *` on every response, answered every preflight with `204` before any routing, and passed no `authenticate` hook — no auth, no `Host`/`Origin` check. Any web page could read or overwrite the saved persona, queue posts and trigger `publish_due {"confirm": true}`.

**Upstream:** https://github.com/profullstack/autoinfluencer/issues/17 — opened 2026-12-30 12:37 UTC, closed as completed 14:52 UTC by the maintainer with commit `a9f7c93060` ("fix(serve): keep web pages out of the unauthenticated local server (#17) (#18)", version bumped to 0.3.2). Verification comment: https://github.com/profullstack/autoinfluencer/issues/17#issuecomment-8225085787

## What was wrong (0.3.1)

- `src/server.js`: `createHandler` always called `cors(res, opts.cors)` (default `*`), returned `204` for every `OPTIONS` before routing, and never looked at `Host`, `Origin` or `Sec-Fetch-Site`.
- `serve()` had no `allowedHosts`; `bin/autoinfluencer.js serve` passed only `{ port, host, local: true }`, with no warning that it is unauthenticated.

## What the fix does (`a9f7c93060`)

- `guarded = (opts.local ?? !opts.tools) && !opts.authenticate`: a local server without an `authenticate` hook refuses before routing with `403` and sends no CORS header.
- `refuse()`: a `Host` that is not `localhost`, an IP literal or an entry in `allowedHosts` → `403 host not allowed`; a present `Origin` must equal `scheme://<Host>` or the explicit `cors` origin; otherwise a present `Sec-Fetch-Site` must be `same-origin` or `none`.
- `serve()` adds the bind `host` to `allowedHosts`; `--allow-host name[,…]` accepts a tunnel name; `serve` prints `warning: no authentication: ...`.

## Checked against main `a9f7c93060` (2026-12-30)

Ran `node --test test/server.test.js` (4/4 pass, including two new guard tests) and an independent probe against `autoinfluencer serve --port 18790` from the commit tarball (default `127.0.0.1`, isolated `HOME`, seeded `persona.json`):

| Request | Before (0.3.1) | After (`a9f7c93060`) |
|---|---|---|
| `GET /api/persona_get` `Origin: https://evil.example` | 200 + `ACAO: *` + persona | 403 `cross-origin request refused`, no CORS header |
| `Origin: null` / `Origin: http://localhost:1` | 200 + `ACAO: *` | 403, no CORS header |
| `OPTIONS /api/persona_get` `Origin: evil` | 204 + `ACAO: *` | 403, no CORS header |
| `Sec-Fetch-Site: cross-site` / `same-site` | 200 | 403 |
| `Host: evil.example`, `127.0.0.1.evil.example:18790`, `evil.example@127.0.0.1` | 200 | 403 `host not allowed` |
| `POST /api/queue_add`, `/api/persona_save`, `/api/publish_due {"confirm":true}` from evil Origin | executed | 403, persona.json unchanged |
| `POST /mcp` initialize / tools/call from evil Origin | executed | 403 |
| Same-origin `Origin: http://127.0.0.1:18790`, `Host: localhost:18790`, non-browser (no Origin/Sec-Fetch-Site) | 200 | 200, no CORS header |
| stderr on start | none | `warning: no authentication: ...` |

Evidence: `tmp/c359/probe.py`, `tmp/c359/probe_out.txt`, `tmp/c359_fix_commit.json`.

## What remains

- npm `latest` was still 0.3.1 at 23:06 UTC+8; the release commit is on main and the check is from source.
- `--host 0.0.0.0` is still an explicit opt-in that binds all interfaces with no auth (now warned); IP-literal `Host` is accepted by design for non-browser tools, and web pages still get 403 (checked with `Origin: https://evil.example` against the LAN address).

[End of file.]
