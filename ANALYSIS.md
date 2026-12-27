# 980 MCP servers, 29 findings, five patterns

中文版：[`ANALYSIS.zh-CN.md`](ANALYSIS.zh-CN.md)

**Snapshot: 2026-12-23.** This is a pattern write-up of the current [`LEDGER.md`](LEDGER.md)
after 20 probing rounds. It is not a ranking and not a score. Every row below links back to a
verdict, a raw JSON-RPC transcript and a one-command repro in this repository.

## The snapshot

| verdict | servers |
|---|---:|
| clean (probed) | 539 |
| **finding — medium** | **18** |
| **finding — low** | **11** |
| not a finding (by design) | 30 |
| untested (178 needs credentials · 182 won't start · 22 timeout) | 382 |
| does-not-exist row | 1 |
| **total rows / real servers** | **981 / 980** |

- Packages were taken from npm and PyPI by **real weekly downloads** (median 2,731; combined
  listed weekly downloads 46.6M; the top 10 packages account for 66% of that sum).
- The 29 findings sit on packages totalling **3.31M weekly downloads**. One package
  (`@modelcontextprotocol/server-pdf`, 2.7M/week) accounts for 82% of that reach.
- Machine-readable copies: [`data/ledger.csv`](data/ledger.csv) and
  [`data/ledger.json`](data/ledger.json); regenerate with `python3 export_ledger.py`.

## The 29 findings by pattern

| pattern | findings | severity | combined weekly downloads |
|---|---:|---|---:|
| 1. Unknown tool answered without a protocol error | 13 | 13 medium | 53,545 |
| 2. Network exposure on the default setup | 8 | 4 medium, 4 low | 3,217,409 |
| 3. Empty tool descriptions | 6 | 6 low (79 tools affected) | 21,668 |
| 4. Malformed input schema | 1 | 1 low (31 tools affected) | 3,906 |
| 5. A rejected Origin crashes the server (HTTP mode) | 1 | 1 medium | 12,398 |

### 1. Unknown tool answered as a normal result — 13 servers

MCP's Tools chapter puts *unknown tools* under **Protocol Errors**: a server should answer
`tools/call` for a name it did not advertise with a JSON-RPC error (its example uses `-32602`,
`"Unknown tool: …"`), not with a successful `result`. These 13 servers instead return
`{"jsonrpc":"2.0","id":…,"result":{"content":[{"type":"text","text":"…error text…"}]}}` with
**no `isError: true`** (or, in one case, with `isError` nested inside a non-standard
`toolResult` field). A client or an agent sees a completed call and no error flag; the only
signal is English text buried in a content block.

| server | weekly downloads | tools | what comes back for an unknown name |
|---|---:|---:|---|
| `mysql-mcp-server` (PyPI) | 36,011 | 3 | normal result, `isError: false` |
| `@roychri/mcp-server-asana` | 5,926 | 41 | result text `{"error":"Unknown tool…"}`, no `isError` (reported: asana#69) |
| `@edgescaleai/cube-mcp` | 4,764 | 52 | normal result, text `Unknown tool: …` |
| `notebooklm-mcp` | 2,705 | 20 | result `{success:false,error:"Unknown tool: …"}`, no `isError` |
| `terraform-mcp-server` | 1,382 | 10 | result text `{"status":"error","error":"Unknown tool: …"}` |
| `bitrix24-tasks-mcp-server` | 1,225 | 49 | result text `{"success":false,…}`, no `isError` |
| `@aiondadotcom/mcp-ssh` | 470 | 7 | result text `{"error":"Unknown tool: …"}` |
| `@popstas/planfix-mcp-server` | 296 | 22 | result with `structuredContent.error: "Handler not found for tool: …"` |
| `openapi-mcp-server` 2.1.0 | 260 | 2 | `{"content":[],"toolResult":{…,"isError":true}}` — error nested under non-standard `toolResult` |
| `@noves/noves-mcp-server` | 239 | 9 | result text `Error: Unknown tool: …` |
| `@push-based/angular-toolkit-mcp` | 93 | 14 | result whose `content` is double-wrapped: outer `isError: false`, inner `isError: true` (`Tool not found: …`) — no protocol error |
| `sonos-ts-mcp` | 91 | 60 | result text `Unknown tool: …`, no `isError` |
| `omerta-mcp` 1.6.0 | 83 | 10 | result text `{"error":"unknown_tool","name":…}` |

Where it comes from: a `default:` branch that formats an error string into a tool result
instead of throwing (e.g. `omerta-mcp/index.js:790`). The smallest repro is the same for all
of them: send `tools/call` with `name: "mcpsmelt_tool_that_does_not_exist"` and look for a
JSON-RPC `error` object.

Four of these thirteen publish no usable source repository (bitrix24-tasks-mcp-server,
`@edgescaleai/cube-mcp` (404), `@noves/noves-mcp-server`, `sonos-ts-mcp`), so there is no
upstream issue to open — the evidence is in `findings/<slug>.check.json`.

### 2. Network exposure on the default setup — 8 servers

This group matters disproportionately because its reach is 3.22M weekly downloads.

| server | weekly downloads | default behaviour |
|---|---:|---|
| `@modelcontextprotocol/server-pdf` | 2,703,943 | npm bin starts an HTTP server on **`0.0.0.0:3001`** with no auth and `Access-Control-Allow-Origin: *`; `initialize`, `tools/list`, `tools/call` answer without credentials. Reported with a loopback-by-default + token patch: ext-apps#912 / PR #913. |
| `@cnbcool/mcp-server` | 463,516 | the documented bin is stdio, but a second bin `cnb-mcp-streamable` (undocumented in the README) is an Express app that binds **`*:3000`** (all interfaces) with no inbound credential, no Host/Origin check and no CORS header: `initialize` → 200 and `tools/list` → 40 tools from any interface, `tools/call` is forwarded to the CNB API (401 there without a token). With `API_TOKEN` in the environment (what the README's stdio config sets), a request carrying no `Authorization` header is forwarded upstream with **that** token — verified with a local capture listener. Upstream lives on cnb.cool, not GitHub; not reported yet. |
| `@larksuiteoapi/lark-mcp` | 20,812 | HTTP mode (`-m streamable`) has no Host/Origin check and no inbound credential; loopback-bound but accepts DNS-rebinding requests. Reported: lark-openapi-mcp#115. |
| `nextcloud-mcp-server` (PyPI) | 14,337 | the MCP app binds `127.0.0.1:8000`, but the `run` command also opens a Prometheus metrics server on **`0.0.0.0:9090`** with no auth (19 KB, per-tool call counts). |
| `threejs-devtools-mcp` | 9,255 | stdio mode starts a devtools bridge with `httpServer.listen(port)` (no host → binds all interfaces) and no Host/Origin check or token. Reported: threejs-devtools-mcp#11. |
| `infy-mcp-playwright` | 121 | the npm bin is not a stdio MCP server at all: it runs an Express app on **`0.0.0.0:3000`** with no auth, and `POST /run-test` drives a real browser. Reported: Infy_mcp_playwright#2. |
| `mcp-server` (npm, HTTP-only) | 392 | `npx -y mcp-server` puts an Express app on **`0.0.0.0:4333`** with no auth, `Access-Control-Allow-Origin: *` and no Host check (foreign `Host` + `Origin` answered); `initialize` returns 200 without credentials, `tools/list` → -32601. Reported: sandy-mount/mcp-server#4. |
| `outline-mcp-server` | 5,033 | HTTP by default on `127.0.0.1:6060`; once `OUTLINE_API_KEY` is set, `/mcp` answers `initialize` with no inbound credential and accepts a foreign `Host` + `Origin` (no CORS header, so a browser cannot read the reply); without the env key the same request → 500 `API key required`. Not reported yet. |

### 3. Empty tool descriptions — 6 servers, 79 tools

`server.tool(name, schema, handler)` registered without the description argument leaves the
model with a name and a parameter schema, and nothing about when or why to call the tool.

| server | weekly downloads | tools with empty description |
|---|---:|---:|
| `@fanyangmeng/ghost-mcp` | 9,978 | all 42 |
| `@rsdoctor/mcp-server` | 6,406 | 1 of 15 (`get_duplicate_packages`) |
| `simple-loki-mcp` | 3,034 | all 3 |
| `wikipedia-mcp` | 949 | all 2 (reported: wikipedia-mcp#1) |
| `node-red-mcp-server` | 839 | all 20 |
| `@regle/mcp-server` | 462 | all 11 |

### 4. Malformed input schema — 1 server, 31 tools

`@lockon0927/playwright-mcp-with-chunk` (3,906/week): all 31 tools return
`inputSchema.type: null`; the spec requires `"object"`. It is a repackaged fork of
playwright-mcp.

### 5. A rejected Origin crashes the server (HTTP mode) — 1 server

`@ivotoby/openapi-mcp-server` 1.18.0 (12,398/week, 2 tools with a spec configured): the optional
`--transport http` mode listens on `127.0.0.1:3000` (loopback, opt-in), answers `initialize`
with no inbound credential and sends no CORS header — but any request that carries a
non-loopback `Origin` (a POST, or just an OPTIONS preflight) gets `403 Origin not allowed` and
then the process **exits with an uncaught `ERR_HTTP_HEADERS_SENT`**. In
`src/transport/StreamableHttpServerTransport.ts:312` the result of `this.validateOrigin(req, res)`
is discarded, so the handler falls through to `handlePostRequest()` / the 405 branch and calls
`writeHead` a second time. A foreign `Host` alone (no `Origin`) is answered `200`; a foreign
`Host` + `Origin` crashes the same way; `GET /health` answers any Origin. No data is exposed,
and the stdio mode probed clean (it needs a spec), but any web page on the user's machine can
kill a running HTTP-mode server with a single cross-origin request. One-line fix:
`if (!this.validateOrigin(req, res)) return`. Reported: ivo-toby/mcp-openapi-server#117, with
`findings/ivotoby-openapi-mcp-server.transport.txt` (9-row matrix) and `.guard.py`.

## The tool surface in numbers

Across the 1,001 probe transcripts in `findings/`, **541 servers answered `tools/list` with at
least one tool — 20,334 tools in total** ([`data/tool_surface.json`](data/tool_surface.json),
regenerate with `python3 tool_surface.py`; the transcripts store only a tool's `name` and
`description` there — schema and annotation facts come from the raw transcripts and are in the
next section).

- Median **15 tools** per server (p25 6, p75 37, p90 75, p99 311). The largest surfaces are
  **966** (`velaro-mcp-server`), 725 (`apick-mcp`), 620 (`elevenlabs-mcp-server`), 584
  (`spacefast-mcp`).
- **40 servers (7.4%) declare 100 or more tools and account for 9,721 of the 20,334 tools
  (47.8%)**; at the other end, 129 servers have 5 or fewer.
- Descriptions: **79 empty (0.4%)** — the same six servers as pattern 3 above. Non-empty
  descriptions have a median length of **196 characters** (p25 82, p75 399); 1,789 tools (8.8%)
  are under 40 characters and 7,072 (34.8%) under 120.
- 12 tool names are duplicated inside 3 servers.

Why it matters: every entry in `tools/list` is something the model has to read before it can
choose. A 900-tool surface is not automatically wrong (one-tool-per-API-endpoint servers can be
honest about it), but it is the first number to look at when an agent "ignores" a server — and a
duplicated tool name leaves the model guessing which one to pick.

## What servers declare: protocol, capabilities, and tool hints

From the `initialize` response and the full `tools/list` reply in the same 1,001 raw transcripts
([`data/capability_surface.json`](data/capability_surface.json), regenerate with
`python3 capability_surface.py`):

- **Protocol version:** 544 servers answered `initialize` — 506 (93.0%) negotiated `2025-06-18`,
  36 `2024-11-05`, 2 `2025-03-26`.
- **Capabilities:** `tools` 544 (100%), `resources` 205 (37.7%), `prompts` 154 (28.3%),
  `logging` 48 (8.8%), `completions` 32 (5.9%), `extensions` 31 (5.7% — `skills` 14, `ui` 14,
  `tasks` 6), `experimental` 17 (3.1%). **289 servers (53.1%) declare `tools` and nothing else.**
- **Tool annotations:** of the 20,334 tools, **12,482 (61.4%) carry at least one annotation**
  and 7,852 (38.6%) carry none. Per server: 282 of 541 (52.1%) annotate at least one tool and
  259 (47.9%) annotate none; 272 (50.3%) set `readOnlyHint: true` on at least one tool and
  51 (9.4%) set it on every tool.
- **Hints:** `readOnlyHint` is present on 11,778 tools (57.9%; true 32.3%, false 25.6%) and
  absent on 42.1%; `destructiveHint` present on 10,430 (51.3%; true 14.4%); `idempotentHint`
  present on 8,155 (40.1%); `openWorldHint` present on 10,264 (50.5%). There are 105 uses of
  non-standard annotation keys (`category` 79, `conditions` 6, `riskLevel` 3, …).
- **`inputSchema` shape:** all 20,334 tools ship one; 20,191 (99.3%) have non-empty
  `properties`, 143 (0.7%) have none; 31 are not `type: "object"` (the pattern-4 finding);
  7,273 (35.8%) set `additionalProperties: false`.

Why it matters: hints are voluntary, so a missing one is not a defect. But `destructiveHint` is
present on only half the tools, which means an agent host that gates confirmation on hints is
blind on the other half; and `readOnlyHint: true` on *every* tool holds for only 51 servers, so
"safe to auto-approve" can rarely be inferred from a whole server.

### Weighted by weekly downloads

Downloads are a per-package figure, so this asks which servers the weekly volume pulls in
([`data/annotation_weight.json`](data/annotation_weight.json), `python3 annotation_weight.py`;
504 of the 541 have a download number, totalling 27,205,576/week; of the 37 without one, 14
annotate at least one tool and 23 annotate none):

- 268 servers annotate at least one tool and account for **89.3%** of that volume; 236 servers
  annotate no tool and account for 10.7%. Median weekly downloads: 6,185 (annotating) vs 2,232
  (not).
- `readOnlyHint: true` on at least one tool: 258 servers, 88.4% of the volume; on every tool:
  48 servers, 3.1%.
- One server decides much of the total: `playwright-mcp` (13.6M/week, 50.1%). **Excluding it:**
  21.5% of the volume goes to servers with no annotation, 76.7% to servers with at least one
  `readOnlyHint: true` tool, 6.3% to servers marking every tool read-only.
- Tool-weighted (assuming a server's downloads spread evenly over its tools): **91.4%** of the
  weight is on annotated tools and **33.7%** on tools with `readOnlyHint: true` (84.8% / 38.1%
  excluding `playwright-mcp`).
- Largest never-annotated servers by weekly downloads: `@cnbcool/mcp-server` 463,516 (40 tools),
  `volcengine-kickart` 377,961 (12), `next-devtools-mcp` 257,099 (4), `agentation-mcp` 146,500
  (9), `launchdarkly-mcp` 128,874 (30).

### Do the names agree with the hints?

Cross-tabulating `readOnlyHint` against the first verb in each tool name
([`data/annotation_plausibility.json`](data/annotation_plausibility.json),
`python3 annotation_plausibility.py`; heuristic only, nothing was called):

- Of the 6,577 tools with `readOnlyHint: true`: 3,116 (47.4%) start with a read verb (`get`,
  `list`, `search`, …), 21 (0.3%) with a mutating verb (`create`, `set`, `apply`, …), 65 (1.0%)
  with an artifact-producing verb (`generate`, `render`, `draw`, …), and 3,375 (51.3%) with
  something that is not a recognisable English verb.
- The 21 mutating-verb names are mostly explained by their own descriptions as non-mutating:
  `login-status` shows sign-in state, `merge_queue_info` reads a queue, `deployPlan` is a
  dry-run, `apply_edits` returns an edited document, `alert_center_list` lists notifications.
  A name that starts with a write verb and a `readOnlyHint: true` is a prompt for a human to
  read the description — not a defect by itself.
- The other direction is rarer: 249 of 5,201 tools marked `readOnlyHint: false` (4.8%) have a
  read-verb name. The hint is thereby conservative, not wrong.
- Explicitly contradictory annotations do not occur in this sample: of the 6,577
  `readOnlyHint: true` tools, **0 also set `destructiveHint: true`** (4,798 set it false,
  1,779 omit it — and per the spec `destructiveHint` is meaningful only when `readOnlyHint` is
  false, so omission is not a contradiction).

Why it matters: `readOnlyHint` is a self-report. Half of the tools that claim read-only have
names that don't read as verbs at all, and the handful that read like writes are the ones a
host trusting the hint would auto-approve. Name and hint are both claims; neither is a check.

### What the input schemas say about their own parameters

The top-level `inputSchema` of the same 541 servers (20,334 tools;
[`data/schema_surface.json`](data/schema_surface.json), `python3 schema_surface.py`; declared
surface only, nothing was called):

- 20,303 schemas are `type: object`; 31 omit `type` entirely. 1,584 tools (7.8%) declare no
  parameters at all (and 143 have no `properties` key).
- 81,041 top-level parameters: 49,485 `string`, 7,143 `boolean`, 6,798 `number`, 5,131
  `integer`, 4,732 `array`, 3,581 `object`; 2,639 are written as `anyOf`/`oneOf` and 869 as
  `["string","null"]`. 7,507 (9.3%) declare a `default`, 6,815 (8.4%) an `enum`.
- **13,201 parameters (16.3%) have no description**, and another 7,896 (9.7%) have one
  shorter than 20 characters. That is 26.0% of all parameters whose meaning the caller has to
  infer from the name.
- `additionalProperties` is absent on 12,676 schemas (62.3%) versus `false` on 7,273 (35.8%);
  328 set it `true` and 57 pass a schema. Absent does not mean extra keys are accepted by the
  server's own validation — it means the schema does not say.
- `required` is absent on 4,816 tools and an empty list on another 513. 3,745 tools (20.0% of
  the 18,750 that declare parameters) declare parameters but mark every one optional, so `{}`
  is a valid call.
- The classic schema bug is absent: no tool lists a `required` name that is not in
  `properties` (0 of 15,005 tools with a non-empty `required`).
- The biggest schemas are single tools doing too much: `insert_sequence_step` (104 properties,
  sequenzy__mcp), `happywan_jobs_create` (80), `create_property` / `update_property` (78
  each); 142 tools (0.7%) exceed 25 top-level properties.

Why it matters: the schema is the contract the model actually reads before choosing arguments.
A quarter of the parameters are unnamed beyond their key, and almost two thirds of schemas
leave the open/closed question unanswered. None of this is a security verdict — a free-form
pass-through schema can be deliberate — but it is what a host has to work with when it checks
a call before sending it.

### How big a `tools/list` payload is

From the same 541 servers' saved replies ([`data/list_payload.json`](data/list_payload.json),
`python3 list_payload.py`; compact JSON bytes of the `tools` array, declared surface only):

- Median payload: **18.9 KB** per server (p25 4.8 KB, p75 59.5 KB, p90 146.0 KB, max 2.26 MB).
- 143 servers (26.4%) ship their whole tool list in <= 5 KB; 207 (38.3%) in <= 9.6 KB.
  At the other end, 82 servers (15.2%) exceed 100 KB and 5 exceed 1 MB.
- The median server declares 15 tools (p25 6, p75 37, p90 75, max 966).
- Of the 67,845 non-empty parameter descriptions, the median is 52 characters
  (p25 30, p75 91); 25,914 (38.2%) are 40 characters or shorter.

Why it matters: tool definitions are re-sent to the model on every request, so list size is a
recurring cost for hosts. It also puts description restorations in perspective: adding ~9.6 KB
of parameter descriptions to one server would more than double the whole list for 38% of the
servers in this sample. Payload bytes depend on the server's JSON encoder and on compact vs
pretty printing; this measures the saved replies, not a benchmark.

## When a server opens a port: 58 transport surfaces

Some MCP servers do not stop at stdio: they start an HTTP, SSE, WebSocket or metrics listener on the side. For the 58 servers where probing saw a port open, [`data/transport_surface.json`](data/transport_surface.json) (`python3 transport_surface.py`) records what was bound and what it accepted. The verdict is judged against what the server documents: a proxy that advertises `--host 0.0.0.0` is by_design, a loopback tool that answers a foreign `Host` header is a finding.

- 58 servers opened a port: **10 finding, 8 by_design, 31 clean, 8 needs_credentials, 1 timeout** (`shadcn-mcp` opens `*:3176` but that port answers 404 to JSON-RPC).
- **41 of 58 required no inbound credential.** Sixteen did: `firecrawl-mcp` and `@launchdarkly/mcp-server` (both loopback, both clean), `mcp-teams` (a stdio server whose loopback WebSocket bridge requires a pairing token — hello without it is closed with `bad token`) and `@aventurevc/mcp-server` (loopback; an API key is required before tools can be probed; foreign `Origin` → 403 — the guardrail sample) and `@upstash/context7-mcp` (its opt-in `--transport http` binds all interfaces and sends `Access-Control-Allow-Origin: *`, but a request with no credential gets `401` + `WWW-Authenticate: Bearer`; the gate is a presence check — any non-empty Bearer passes `initialize` and `tools/list` (2 tools), and the key is validated by the Context7 API on data calls); `netsapiens-mcp` (its opt-in `MCP_TRANSPORT=http` mode binds `0.0.0.0` with `Access-Control-Allow-Origin: *` and no Host/Origin check, but every `/mcp` method without a valid token gets `401` and a dummy Bearer is rejected as `Invalid access token`; only `/health` and the OAuth discovery document are unauthenticated); `@azure/mcp` 4.0.0-beta.14 (npm, 185,061/week) is opt-in too — `server start --transport http` binds `127.0.0.1:5000` + `[::1]:5000` and every request without a Microsoft Entra bearer token gets `401` + `WWW-Authenticate: Bearer resource_metadata=...` (a fake Bearer also gets `401`, and the standard Kestrel env var `ASPNETCORE_URLS=http://0.0.0.0:5099` moves the bind to all interfaces where a non-loopback caller still gets `401`; only the explicitly named `--dangerously-disable-http-incoming-auth` flag turns auth off, after which `initialize` → `200` and `tools/list` → 70 tools); `outline-mcp-server` answers with its env key and no inbound credential; the last one, `shadcn-mcp`, never answered an MCP request on its port, so it was not recorded either way. The newest finding, `@cnbcool/mcp-server` 0.6.7 (npm, 463,516/week), asks for no inbound credential either: its second bin `cnb-mcp-streamable` binds `*:3000`, answers `initialize` and 40 tools, and forwards each caller's bearer token (or its own `API_TOKEN` env when the caller sends none) to the CNB API. The newest clean sample, `@trycompai/mcp-server` 0.7.25 (npm, 625/week), also asks for none on its default bind: `mcp-server serve` listens on `127.0.0.1:2718` only (non-loopback: connection refused) and answers `initialize` and 491 tools without credentials; its `--host 0.0.0.0` mode (and `--disable-static-auth` on loopback) does require an `apikey` request header (`401` without it), a presence check that the CompAi API then validates (a dummy key → `401 Invalid or expired API key`). The newest clean sample, `postgres-mcp` 0.4.0 (PyPI, 166,631/week), also asks for none in its opt-in `--transport streamable-http` mode: it binds `127.0.0.1:8000` only (non-loopback: connection refused) and answers `initialize` and `tools/list` (9 tools) without a credential while data tools fail with an `isError` connection message when no Postgres is running; a foreign `Origin` → `403 Invalid Origin header`, a rebound `Host` → `421 Invalid Host header`, no `Access-Control-Allow-Origin`, and both checks still hold after `--streamable-http-host 0.0.0.0` (a non-loopback IP with its own `Host` → `421`; more names enter only through `--allowed-hosts`). The newest, `freee-mcp` 0.43.0 (npm, 37,750/week), asks for one as well: its deployment bin `freee-remote-mcp` binds all interfaces on `PORT` yet every `/mcp` request without an HS256 bearer JWT signed with the configured `JWT_SECRET` gets `401` + `WWW-Authenticate: Bearer resource_metadata=…` (non-HS256 tokens get `500` instead of `401` — freee/freee-mcp#559). The newest clean sample, `backlog-mcp-server` 0.26.1 (npm, 18,172/week), asks for none on its default bind: `--transport http` listens on `127.0.0.1:3333` only (non-loopback: connection refused), answers `initialize` and `tools/list` (69 tools, 0 empty descriptions) once any dummy `BACKLOG_DOMAIN`/`BACKLOG_API_KEY` is set, 403s a foreign `Origin` (`Invalid Origin: evil.example`) and a rebound `Host` (`Invalid Host: rebind.evil.example`, also on OPTIONS preflight), and keeps protocol errors right (`-32602` unknown tool, `400 -32700` parse error, `isError:true` on a tool failure). Its one gap: the opt-in `--http-host 0.0.0.0` path without `--http-allowed-hosts` only logs a startup warning, then accepts a foreign `Origin`, a rebound `Host` and the non-loopback IP with `200`. The newest clean sample, `google-mcp-suite` 3.1.0 (npm, 28,299/week), asks for none on its default bind: its `google-mcp-host` bin listens on `127.0.0.1:3401` plus a separate setup listener on `127.0.0.1:3402` (non-loopback: connection refused) and answers `/healthz` `204` to a loopback peer; a `--host 0.0.0.0` bind without a token refuses to start (`a non-loopback --host requires --token or GOOGLE_MCP_HOST_TOKEN`), and with a token every request needs `Authorization: Bearer` (`401` otherwise). A handshake was not reachable without a Google OAuth client. The newest, `@scavio/mcp-server` 0.147.1 (npm, 9,950/week), asks for one in its opt-in `TRANSPORT=http` mode: no key → `401` + `WWW-Authenticate`, then any non-empty key (`x-api-key`, `Authorization: Bearer` or `?api_key=` in the query string) passes `initialize` and `tools/list` (5 tools) while the Scavio API validates it on data calls; it binds `*:3000` with no Host/Origin check and no `Access-Control-Allow-Origin` on `/mcp`; and `mcp-atlassian` 0.25.0 (PyPI, 268,735/week) requires a per-request Atlassian credential header on every `/mcp` request (`Authorization: Bearer|Token|Basic` or `X-Atlassian-*-Token`; no credential → `401` at the transport boundary unless `ALLOW_GLOBAL_CRED_FALLBACK=true`), a dummy Bearer passes `initialize` + `tools/list` (98 tools) and Atlassian validates it on the first tool call; and `mcp-clickhouse` 0.10.0 (PyPI, 74,870/week) refuses to start HTTP at all without an auth mode (exit 1 `ValueError: Authentication is required for HTTP/SSE transports...`), and with `CLICKHOUSE_MCP_AUTH_TOKEN` every `/mcp` call needs `Authorization: Bearer` (no token → `401` + `WWW-Authenticate: Bearer`); and `awslabs-aws-api-mcp-server` 1.6.2 (PyPI, 98,078/week) asks for none once HTTP is on: the opt-in `AWS_API_MCP_TRANSPORT=streamable-http` mode refuses to start without `AUTH_TYPE=no-auth|oauth` (exit 1), the default bind is `127.0.0.1`, and `AUTH_TYPE=no-auth` answers `initialize` and `tools/list` (2 tools: `suggest_aws_commands`, `call_aws`) with no credential, while `AUTH_TYPE=oauth` needs `AUTH_ISSUER`/`AUTH_JWKS_URI` plus an audience and answers no-token → `401` + `WWW-Authenticate: Bearer`, bogus Bearer → `401 invalid_token`; and the newest, `comfyui-mcp` 1.3.0 (npm, 69,312/week), asks for none on its default loopback bind, refuses to start on a non-loopback host without a token (exit 1), and with `--token` (or `COMFYUI_MCP_HTTP_TOKEN`) answers `401` to every request without a matching Bearer / X-API-Key; and `@zereight/mcp-gitlab` 3.5.3 (npm, 271,298/week) refuses to start the HTTP lane with a server-side PAT unless `STREAMABLE_HTTP_AUTH_TOKEN` (or `REMOTE_AUTHORIZATION=true` / `GITLAB_MCP_OAUTH=true`) is set, and answers `401 Streamable HTTP authentication required` to every `/mcp` request that lacks the matching bearer (a wrong bearer too); its `REMOTE_AUTHORIZATION` mode needs no server credential and 401s a request with no `Private-Token`/`JOB-TOKEN`/`Authorization` header or with a token GitLab rejects (`GITLAB_ALLOW_UNAUTHENTICATED_TOOL_DISCOVERY=true` is the explicit opt-in that lets a bare `initialize` + `tools/list` through while `tools/call` still 401s). The newest, `@supabase/mcp-server-supabase` 0.23.0 (npm, 179,937/week), also asks for one on every request on every path, loopback included (`401 missing bearer token`): without `--http-token` that bearer is forwarded to Supabase as the caller's PAT (a dummy PAT still gets `initialize` and 37 tools because the catalog is local; data calls fail upstream), with `--http-token` a wrong token or the raw PAT gets `401 invalid bearer token` and the server calls the API with its own PAT, and a non-loopback `--bind-address` refuses to start without `--http-token` (which itself refuses without a server PAT); and `@drawio/mcp` 1.15.4 (npm, 78,082/week in the npm week ending 2026-12-26; GitHub `jgraph/drawio-mcp`, the official draw.io server), whose MCP transport stays stdio-only, asks for one on its opt-in live-editor bridge: `/events`, `/reply`, `/activity`, `/state` and `/ping` need a fresh 48-hex `?token=` per process start (compared timing-safe; `403` otherwise), while `GET /` serves a tokenless static page. The newest clean sample, `excel-mcp-server` 2.6.1 (PyPI, 41,531/week; the ledger already had it `clean` over stdio, 46 tools) also asks for none on its default bind: `excel-mcp-server streamable-http` is opt-in (default stdio; `sse` is rejected as an invalid choice), listens on `127.0.0.1:8017` only (non-loopback → connection refused) and answers `initialize` and `tools/list` (46 tools) without a credential while the SDK transport security rejects a rebound `Host` (421 Invalid Host header), a foreign `Origin` (403 Invalid Origin header, also on OPTIONS) and a `text/plain` body (400); a non-loopback `--host` (anything outside 127.0.0.1 / localhost / ::1, 127.0.0.2 included) refuses to start without `EXCEL_MCP_AUTH_TOKEN` (exit 1) or the explicit `--allow-unauthenticated`, and with `EXCEL_MCP_AUTH_TOKEN` a constant-time Bearer is required on every request (`401` + `WWW-Authenticate: Bearer` for missing/wrong/Basic/GET/OPTIONS, on loopback and LAN alike) — the Host/Origin guard then switches off and the header-only bearer is the guard; `--allow-unauthenticated` on `0.0.0.0` answers LAN callers with no credential and no Host/Origin check, as documented for use behind a proxy; 0 `Access-Control-*` headers anywhere. Evidence: `findings/excel-mcp-server.transport.txt`, `.guard.py`.
- The newest row, `notebooklm-mcp-cli` 0.21.3 (PyPI, 22,932/week; serverInfo `gemini-notebook-mcp`, not the npm `notebooklm-mcp`; the ledger already had it `clean` over stdio, 55 tools), is the refuse-the-bind shape: stdio is the default, `--transport http`/`sse` are opt-in and bind `127.0.0.1` with FastMCP 4.2.11's `Host`/`Origin` guard (rebind `Host` -> 421, foreign `Origin` -> 403, foreign preflight -> 403, no `Access-Control-*` header). A non-loopback `--host 0.0.0.0` exits 1 with `SECURITY ERROR: Refusing to bind to non-loopback address '0.0.0.0'. There is no built-in authentication — binding externally exposes your Google cookies to anyone on the network. To override, set: NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1` and opens no socket. With that env the server starts after a `UserWarning: SECURITY WARNING: ... There is no built-in authentication`, the FastMCP guard is off (rebind `Host` -> 200, foreign `Origin` -> 200, preflight -> 405), and `initialize` + `tools/list` (55 tools, incl. `save_auth_tokens`) answer with no credential; authentication is the operator machine's own stored Google session (`nlm login` / `NOTEBOOKLM_COOKIES`), so with no session `tools/call notebook_list` returns the application-level text `No authentication found` with `isError:false`. Clean, not reported — the default is default-deny and the override is loud. Evidence: `findings/notebooklm-mcp-cli.transport.txt`, `findings/notebooklm-mcp-cli.guard.py`.
- The row before it, `analytics-mcp` 1.1.1 (PyPI, 33,252/week; Google's Google Analytics MCP Server; the ledger already had it `clean` over stdio, 10 tools), is the SDK-guard-follows-bind shape: `--transport http` is opt-in, `--host` defaults to `127.0.0.1` (port 8000) and the MCP 2.x SDK auto-enables DNS-rebinding protection on loopback (rebind `Host` -> 421, foreign `Origin` -> 403, foreign preflight -> 403). An explicit `--host 0.0.0.0` turns that guard off (rebind `Host` -> 200, foreign `Origin` -> 200, no `Access-Control-*` headers, non-loopback IP reaches it) and `initialize` + `tools/list` (10 tools) answer with no credential, but every `tools/call` refuses outright without `Authorization: Bearer` (`Missing OAuth access token`), any bearer is forwarded to Google, and the multi-tenant path `--oauth` refuses to start without `GOOGLE_OAUTH_CLIENT_ID`/`SECRET`. Clean, not reported. Evidence: `findings/analytics-mcp.transport.txt`, `.guard.py`.
- The row before it, `freecad-mcp` 0.1.35 (PyPI, 23,126/week; ledger already `clean` over stdio), keeps every guard on its opt-in `--transport streamable-http` mode: it listens on `127.0.0.1:3581` by default (the `sse` mode on `127.0.0.1:3584`), answers `initialize` and `tools/list` (23 tools, incl. `execute_code`) with no credential on loopback, and turns a rebound `Host` into `421 Invalid Host header` and a foreign `Origin` into `403 Invalid Origin header` (same-origin `http://127.0.0.1:3581` -> 200). `--listen-host 0.0.0.0` without a token exits 2 at startup (`Refusing to listen on non-loopback address '0.0.0.0' without a token`) with no socket; with `--listen-token demo` it binds `0.0.0.0:3582`, answers `401` + `WWW-Authenticate: Bearer` to a missing or wrong bearer, and still 421s the LAN IP's `Host` until `--allowed-host <ip>:<port>` names it (then `Host` + `Origin http://<ip>:<port>` pass with the bearer, foreign `Origin` -> 403). `--allow-insecure-remote` on `0.0.0.0` starts tokenless with a WARNING and still 421s the LAN `Host`. No `Access-Control-Allow-Origin`. Clean, not reported. Evidence: `findings/freecad-mcp.transport.txt`, `.guard.py`.
- The newest row, `mcp-server-appwrite` 3.2.3 (PyPI, 49,725/week), is opt-in HTTP too (`--transport http`, default stdio): `--host` defaults to `0.0.0.0` (`--port` 8000), the startup log says `Appwrite MCP ready on 0.0.0.0:3580` with no warning, and neither `Host` nor `Origin` is checked (a rebound `Host` gets the same 401, a foreign-`Origin` preflight gets `204` + `Access-Control-Allow-Origin: *`); but every path without a real Appwrite OAuth bearer answers `401` + `WWW-Authenticate: Bearer resource_metadata=...` (the RFC 9728 and authorization-server documents are served 200 without a token), and `Access-Control-Allow-Origin: *` rides on every response including the 401 and preflight. There is no token flag, so tools were not enumerated. Recorded as clean, not reported; small wrinkle: the advertised resource is pinned to `http://localhost:8000/mcp` even when `--port` differs. Evidence: `findings/mcp-server-appwrite.transport.txt`, `.guard.py`.
- The newest finding, `opensearch-mcp-server-py` 0.12.0 (PyPI, 22,442/week; GitHub `opensearch-project/opensearch-mcp-server-py`), is **finding (low)**: `--transport stream` is opt-in and binds `127.0.0.1:9900` by default, but there is no inbound auth and no `Host`/`Origin` check on either bind — `Host: rebind.evil:3520` → 200, `Origin: http://evil.example` → 200, both → 200, and `GET /sse` answers any Host/Origin with an `event: endpoint` session id (the SDK guard is not wired in); `--host 0.0.0.0` (help: `expose on all interfaces`) starts with no warning and serves initialize + 9 tools + `tools/call` to the LAN IP (`/health` open, `GenericOpenSearchApiTool` among the tools); no `Access-Control-*` header and `text/plain` → 400 keep a plain cross-site read out. Reported as opensearch-project/opensearch-mcp-server-py#384; ledger verdict clean → finding (low). Evidence: `findings/opensearch-mcp-server.transport.txt`, `.guard.py`.
- The newest row, `workspace-mcp` 2.11.2 (PyPI, 39,115/week; the ledger already had it `clean` over stdio, 118 tools), is guard-first on both HTTP shapes: `--transport streamable-http` is opt-in and the legacy lane (no MCP-level auth) binds `127.0.0.1:3530` by default (`WORKSPACE_MCP_HOST` overrides; non-loopback → connection refused) — on that bind FastMCP 4.2.11's guard answers a rebound `Host` with `421 Misdirected Request` and the server's own middleware answers a foreign `Origin`, `Origin: null`, a same-origin rebound `Host`+`Origin`, and a foreign preflight with `403 Origin not allowed` (only loopback origins pass; `tools/list` → 118 tools, 0 empty descriptions; `tools/call` without a Google client errors `OAuth client credentials not found`). `WORKSPACE_MCP_HOST=0.0.0.0` still 403s every foreign/null/LAN-IP Origin and drops the Host check unless `WORKSPACE_MCP_ALLOWED_HOSTS` names the host (then others → `403 Host not allowed`; wildcards rejected at startup), and OAuth 2.1 (`MCP_ENABLE_OAUTH21=true` + `GOOGLE_OAUTH_CLIENT_ID`/`SECRET`, exit 1 without a client id) binds all interfaces by design behind a `401` + `WWW-Authenticate: Bearer` on every `/mcp` request. 0 `Access-Control-*` headers; only wrinkle, the startup notice about binding 127.0.0.1 is printed to a TTY only, so service logs show nothing. Evidence: `findings/workspace-mcp.transport.txt`, `.guard.py`.
- The newest row, `unifi-network-mcp` 0.64.1 (PyPI, 20,170/week; the ledger already had it `clean` over stdio, 1 tool in setup mode), keeps the SDK guard on both HTTP shapes: HTTP is opt-in (`UNIFI_MCP_HTTP_ENABLED=true`; stdio stays the primary transport, and `UNIFI_MCP_STDIO_ENABLED=false` was needed to keep the HTTP lane alive), default bind `127.0.0.1:3000` (`UNIFI_MCP_HOST`/`UNIFI_MCP_PORT`; non-loopback → connection refused). On the loopback bind a rebound `Host` → `421 Invalid Host header`, a foreign/`null` Origin and a same-origin rebound pair → `403 Invalid Origin header`, and a preflight with a foreign Origin → 403; the SDK `TransportSecuritySettings` is constructed explicitly (allowed_hosts default `localhost,127.0.0.1`; DNS rebinding protection on by default). `UNIFI_MCP_HOST=0.0.0.0` keeps the guard: the LAN IP's own Host and a rebound Host → 421 until `UNIFI_MCP_ALLOWED_HOSTS` names the IP (then LAN plain → 200), and the Origin allowlist stays loopback-only, so a LAN-IP Origin and a foreign Origin are still 403. The optional bearer (`UNIFI_MCP_HTTP_AUTH_TOKEN`) is fail-closed: min 32 printable ASCII, a short or empty token refuses startup, missing/wrong → 401, and a token does not switch off the Host/Origin gates. 0 `Access-Control-*` headers; without a controller credential the server runs in setup mode with one meta tool (`unifi_setup_status`). Recorded as clean, not reported. Evidence: `findings/unifi-network-mcp.transport.txt`, `.guard.py`.
- The newest row, `obsidian-mcp-server` 3.1.5 (npm, 9,289/week, built on `@cyanheads/mcp-ts-core` 0.8.18), asks for no inbound credential in its opt-in `MCP_TRANSPORT_TYPE=http` mode (`MCP_AUTH_MODE` unset → none; the ledger row stays `needs_credentials` because the stdio default exits 1 without `OBSIDIAN_API_KEY`): it binds `127.0.0.1:3404` in the probe (default `MCP_HTTP_HOST` `127.0.0.1`, `MCP_HTTP_PORT` 3010; non-loopback → connection refused) and answers `initialize` and `tools/list` (12 tools, 0 empty descriptions; the command-palette pair needs `OBSIDIAN_ENABLE_COMMANDS=true`, then 14). A foreign `Origin` → `403 Invalid origin. DNS rebinding protection.` (loopback Origins pass; still enforced on `MCP_HTTP_HOST=0.0.0.0`), but the `Host` header is never checked (rebound Host with no Origin → `200`), the default wildcard `Access-Control-Allow-Origin: *` rides on the 403s too, and `MCP_HTTP_HOST=0.0.0.0` with auth off only logs `Authentication is disabled; MCP endpoint is unprotected`; `MCP_AUTH_MODE=jwt` without `MCP_AUTH_SECRET_KEY` refuses to start (exit 1), `MCP_ALLOWED_ORIGINS='*'` disables the Origin guard with a warning. Evidence: `findings/obsidian-mcp-server.transport.txt`, `.guard.py`.
- The newest row, `nx-mcp` 0.25.5 (npm, 137,472/week, Nx's official MCP server), is `clean` on both transports: `--transport http` is opt-in, the default bind is `127.0.0.1:3405` plus `[::1]:3405` only (non-loopback → connection refused), and its own middleware allows only the loopback names in `Host` and `Origin` (rebind `Host` → `403 Invalid Host`, foreign `Origin` or `Origin: null` → `403 Invalid Origin`; `OPTIONS` with a foreign Origin → 403). No CORS headers are emitted anywhere (`0` hits for `Access-Control-Allow-Origin` on 200, 403 and OPTIONS). `--host 0.0.0.0` binds all interfaces with a startup warning that there is no authentication, drops the `Host` check (the bundle sets `allowedHostnames=undefined` for `0.0.0.0`/`::`; a rebound Host → `200`, the LAN IP with no Origin → `200`) and keeps the `Origin` allowlist loopback-only (a LAN-IP `Origin` → `403`); `--host <lan-ip>` keeps both allowlists as loopback plus that IP. No credential option exists. `tools/list` → 1 tool (`nx_docs`) in the default minimal mode, 2 with `--no-minimal`, because no Nx workspace is present. Evidence: `findings/nx-mcp.transport.txt`, `.guard.py`.
- The newest row, `@softeria/ms-365-mcp-server` 0.208.1 (npm, 110,250/week; GitHub `softeria/ms-365-mcp-server`), is an OAuth-gated server whose guard follows the bind. `--http [address]` is opt-in (stdio is the default) and the documented default for the argument is `all interfaces on port 3000`: `--http 3409` calls `app.listen(port)` with no host, logs `Server listening on all interfaces ([::]:3409)` with no warning, and answers the non-loopback IP. Every `/mcp` request without an `Authorization` header gets `401` + `WWW-Authenticate: Bearer resource_metadata=...`, but the middleware is a presence check: `Bearer bogus` passes `initialize` (Microsoft365MCP 0.208.1, protocol 2025-06-18) and `tools/list` (196 tools, 0 empty descriptions), and the first data call is refused by Microsoft Graph and wrapped into a `401` challenge (`The access token was rejected by Microsoft Graph`); a JWT with an expired `exp` gets `401` at the door. On the all-interface bind neither `Host` nor `Origin` is checked (rebound `Host` -> `200` on `/health`, a foreign `Origin` -> `200` with any bearer string, also from the LAN IP); `--http 127.0.0.1:3410` (an explicit loopback host, no public URL) adds the SDK `Host` allowlist and a loopback `Origin` allowlist (`403 Invalid Host` / `Invalid Origin`, `Origin: null` included, also on OPTIONS; non-loopback -> connection refused); `--http 0.0.0.0:3411` is the same as the default. CORS is a fixed `Access-Control-Allow-Origin: http://localhost:3000` (hard-coded default, `MS365_MCP_CORS_ORIGIN` overrides) on every response, never `*` and never the caller's Origin, and `OPTIONS /mcp` -> `200` before auth; `/health`, `/` and the OAuth discovery documents are unauthenticated, `/register` -> `400` (DCR off by default), `/authorize` -> `302` to `login.microsoftonline.com`. Recorded as clean (an OAuth server whose default bind is documented) with the loopback-only guard noted, not reported upstream. Evidence: `findings/ms-365-mcp-server.transport.txt`, `.guard.py`.
- `mcp-grafana` 2.10.0 (PyPI, 190,978/week; ledger `clean` on stdio without a Grafana URL; a Go binary inside the wheel) is the guard-first shape: `-transport streamable-http` is opt-in and the `-address` default is `localhost:8000`, so the HTTP bind is loopback (`127.0.0.1:3415` in the probe; the non-loopback IP is refused). Two of its Go middleware's defaults do the work: `-allowed-origins` is empty, so **any** request carrying an `Origin` header is refused (`http://evil.example`, `null` and even `http://localhost:3000` → `403 forbidden: origin not allowed`), and `-allowed-hosts` defaults to the loopback variants of `-address`, so a rebound `Host` → `403 forbidden: host not allowed`. On loopback with no token it answers `initialize` and `tools/list` (89 tools, 0 empty descriptions; unknown tool → JSON-RPC `-32602`) and logs a WARN that it is bound to a loopback address with no caller authentication. `-address 0.0.0.0:3416` binds all interfaces but logs an ERROR-level `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a startup error in a future release`, and the loopback-only Host allowlist answers a LAN client's real `Host` with 403 (a spoofed `Host: localhost:3416` → 200; any Origin → 403). `-server-auth-token s3cret` requires `Authorization: Bearer` on every `/mcp` call (missing or wrong → `401` + `WWW-Authenticate: Bearer`; `/healthz` stays 200 without a token); with `-allowed-hosts` naming the LAN IP the same token gate applies there (no token → 401, token → 200, token + foreign Origin → 403, token + rebound Host → 403). No `Access-Control-*` header anywhere; `OPTIONS /mcp` → `405` with `Allow: POST`. Recorded as clean, not reported. Evidence: `findings/mcp-grafana.transport.txt`, `.guard.py`.
- The newest row, `mcp-clickhouse` 0.10.0 (PyPI, 74,870/week; ledger `clean` on stdio without ClickHouse credentials, 3 tools) is the fail-closed shape: `CLICKHOUSE_MCP_SERVER_TRANSPORT=http` is opt-in (stdio is the default) and it will not start HTTP without an auth mode — no `CLICKHOUSE_MCP_AUTH_TOKEN`, no `FASTMCP_SERVER_AUTH`, no `CLICKHOUSE_MCP_AUTH_DISABLED=true` → exit 1 `ValueError: Authentication is required for HTTP/SSE transports. Configure exactly one of: ...`. The bind defaults to `127.0.0.1` (`CLICKHOUSE_MCP_BIND_PORT` 8000, so the non-loopback IP gets connection refused) and a wildcard `CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` refuses to start until `CLICKHOUSE_MCP_ALLOWED_HOSTS` names the public host (`ValueError: CLICKHOUSE_MCP_ALLOWED_HOSTS must contain the public host name or address when CLICKHOUSE_MCP_BIND_HOST is a wildcard address`). With `CLICKHOUSE_MCP_AUTH_TOKEN=s3cret`: no token → `401` + `WWW-Authenticate: Bearer`, wrong token → `401` `error="invalid_token"`, right token → `200` SSE `initialize` (mcp-clickhouse 0.10.0, protocol 2025-06-18) and `tools/list` 3 tools (`list_databases`, `list_tables`, `run_query`; 0 empty descriptions; unknown tool → JSON-RPC error object with `isError: true`). Its own `DNSRebindingProtectionMiddleware` is attached to every HTTP/SSE app, on by default: a rebound `Host` → `421 Invalid Host header`, and any request that carries an `Origin` → `403 Invalid Origin header` while `CLICKHOUSE_MCP_ALLOWED_ORIGINS` is empty (the default) — `http://evil.example`, `null` and `http://localhost:3000` alike, with or without a valid token; `GET /health` is exempt from the guard (and answers `503 ERROR. ClickHouse connection failed.` without a database). `CLICKHOUSE_MCP_AUTH_DISABLED=true` logs `WARNING: MCP SERVER AUTHENTICATION IS DISABLED ... DO NOT expose to networks.` and answers `initialize` without a token on loopback while keeping the guard. No `Access-Control-*` header on any response; `OPTIONS /mcp` with a foreign Origin → `403`. Evidence: `findings/mcp-clickhouse.transport.txt`, `.guard.py`.
- The newest row, `awslabs-aws-api-mcp-server` 1.6.2 (PyPI, 98,078/week; ledger `clean` on stdio, 2 tools), is clean on the defaults but carries a low-severity configuration bug, reported as **awslabs/mcp#5417**. `AWS_API_MCP_TRANSPORT=streamable-http` is opt-in and fails closed without `AUTH_TYPE` (exit 1 `TRANSPORT="streamable-http" requires the following environment variable to be set: AUTH_TYPE to no-auth or oauth`); `AUTH_TYPE=oauth` without `AUTH_ISSUER`/`AUTH_JWKS_URI` also exits 1; the default bind is `127.0.0.1` (`AWS_API_MCP_PORT` 8000; non-loopback → connection refused); `AUTH_TYPE=no-auth` answers `initialize` and `tools/list` (2 tools, 0 empty descriptions) without a credential; unknown tool → `isError:true`. Two guard layers: FastMCP's `HostOriginGuardMiddleware` runs on the loopback bind (rebound `Host` → `421 Misdirected Request`, foreign `Origin` / `null` → `403 Forbidden Origin`), and the package's own `HTTPHeaderValidationMiddleware` runs on every bind, but it strips the port from the header and rebuilds the `Origin` as `scheme://hostname` before comparing with the raw env strings: `AWS_API_MCP_ALLOWED_ORIGINS=http://localhost:3000` rejects its own `Origin: http://localhost:3000` (HTTP `200` + JSON-RPC `-32602 Invalid request parameters`; only `http://localhost` works, and then any port on that host passes), `ALLOWED_ORIGINS=localhost` never matches, and `AWS_API_MCP_ALLOWED_HOSTS=127.0.0.1,localhost,<LAN-IP>:3429` rejects `Host: <LAN-IP>:3429` while a bare IP entry works. On `AWS_API_MCP_HOST=0.0.0.0` the FastMCP guard is off (it defaults to loopback binds), every real `Host` (loopback, LAN IP, rebind) is rejected, a spoofed `Host: 0.0.0.0` is accepted (2 tools from the non-loopback IP, no credential), and there is no warning on startup; no `Access-Control-*` header anywhere. Evidence: `findings/aws-api-mcp-server.transport.txt`, `.guard.py`.
- The newest row, `mcp-server-motherduck` 1.1.1 (PyPI, 8,542/week; ledger `clean`, 4 tools; GitHub `motherduckdb/mcp-server-motherduck`), shows the FastMCP 4.x default: `--transport http` is opt-in and binds `127.0.0.1` in the probe (`--host` default `127.0.0.1`, `--port` 8000, env `MCP_HOST`/`MCP_PORT`; non-loopback → connection refused), and on that loopback bind the framework's Host/Origin guard answers a rebound `Host` with `421 Misdirected Request` and a foreign `Origin` / `null` with `403 Forbidden Origin`. The server calls `mcp.run(transport="http", host=host, port=port, ...)` without `host_origin_protection`, and FastMCP 4.2.11 only turns the guard on for loopback hosts (`fastmcp/server/mixins/transport.py::_resolve_host_origin_protection_for_run` returns `"auto"` for loopback, `False` otherwise): `--host 0.0.0.0` (or env `MCP_HOST=0.0.0.0` alone — the setting the Docker image ships, motherduckdb/mcp-server-motherduck#133) binds all interfaces with **no warning, no auth and no guard** — via the non-loopback IP a rebound `Host`, `Host: localhost`, foreign `Origin` and `Origin: null` all get `200 initialize` and 4 tools (`execute_query`, `list_databases`, `list_tables`, `list_columns`; 0 empty descriptions; unknown tool → `isError:true`), and `execute_query` runs SQL: `SELECT 42` → `rows [[42]]`, `CREATE TABLE` + `INSERT` + `SELECT` → `rows [[7]]` on `:memory: --read-write` (which the CLI requires for `:memory:`). `--stateless-http` keeps the loopback bind and both checks; no `Access-Control-*` header anywhere (OPTIONS → `403` on loopback, `405` on `0.0.0.0`). Recorded as clean, not reported (the upstream issue already covers the Docker default and we have commented there once). Evidence: `findings/mcp-server-motherduck.transport.txt`, `.guard.py`.
- The newest row, `comfyui-mcp` 1.3.0 (npm, 69,312/week; GitHub `artokun/comfyui-mcp`; the ledger already had it `clean` over stdio, 41 tools at 1.1.0), fails closed: `--http` (`--transport http` / env `MCP_TRANSPORT=http`) is opt-in, the default bind is `127.0.0.1` (`--host` default `127.0.0.1`, `--port` 9100, env `MCP_HOST`/`MCP_PORT`; non-loopback → connection refused) with 41 tools and 0 empty descriptions, and `--host 0.0.0.0` without a token refuses to start (exit 1 `Refusing to start: HTTP MCP transport bound on non-loopback host 0.0.0.0 WITHOUT an auth token`). Token mode (`--token s3cret` or env `COMFYUI_MCP_HTTP_TOKEN`) binds `0.0.0.0`, logs `HTTP MCP auth ENABLED`, and every method needs `Authorization: Bearer <token>` or `X-API-Key: <token>` (timingSafeEqual; no or wrong token → `401 Unauthorized: missing or invalid token`, over the LAN IP and on loopback alike). On the token-less loopback bind any request carrying an `Origin` header (even the same origin) → `403 Forbidden host or browser origin`, and `Host` must be `localhost`/`127.0.0.1`/`[::1]` + the actual port (rebind `Host` and `127.0.0.1:9100` → `403`); the deliberate trade-off, stated in the source, is that once a token is set the Origin/Host gate is skipped (a valid Bearer with `Origin: http://evil.example`, `Origin: null` or a rebound `Host` → `200`), and there are 0 `Access-Control-*` headers anywhere. `--allow-unauthenticated-non-loopback` is the explicit WARN-logged opt-in that serves 200 + 41 tools over the LAN with no credential while still rejecting any `Origin` (Host is not checked there). Recorded as clean; not reported. Evidence: `findings/comfyui-mcp.transport.txt`, `.guard.py`.
- The newest row, `@zereight/mcp-gitlab` 3.5.3 (npm, 271,298/week; GitHub `zereight/gitlab-mcp`; the ledger already had it `clean` over stdio, 40 tools at 3.4.2), is the credential-first shape: `STREAMABLE_HTTP=true` is opt-in (stdio is the default; `HOST` default `127.0.0.1`, `PORT` default 3002; `SSE=true` is the deprecated legacy lane and still refuses to start without `SSE_AUTH_TOKEN`), a server-side PAT without `STREAMABLE_HTTP_AUTH_TOKEN` exits 1 at validation, and with the static token every `/mcp` request without `Authorization: Bearer s3cret` gets `401 Streamable HTTP authentication required` (no auth and a wrong bearer alike). With the bearer, `initialize` (zereight-gitlab-mcp-server 3.5.3, protocol 2025-06-18) and `tools/list` return 40 tools, 0 with an empty description; an unknown tool comes back as a JSON-RPC `-32603` error. The `/mcp` middleware rejects a rebound `Host` (`403 Host header is not allowed`) and any non-loopback `Origin` or `Origin: null` (`403 Origin header is not allowed`), `OPTIONS` with a foreign Origin → 403, unknown session → 404, `/downloads/:type` without a token → 401, 0 `Access-Control-*` headers. `HOST=0.0.0.0` binds all interfaces with no warning and then rejects the LAN IP's real `Host` (403) until `MCP_ALLOWED_HOSTS` or `MCP_SERVER_URL` names it; with `MCP_ALLOWED_HOSTS` set, no token → 401, bearer → 200, a foreign `Origin` → 403 (no ACAO even then). `REMOTE_AUTHORIZATION=true` needs no server-side credential: no header → `401 Missing Private-Token, JOB-TOKEN, or Authorization header`, a dummy `Private-Token` → `401 Invalid GitLab authentication header`. Two loose ends: `/health`, `/metrics.json` and `/metrics` are registered outside the `/mcp` middleware, so on a `0.0.0.0` bind they answer `200` to anyone on the LAN (version, uptime, memory, session/request counters, config booleans — no secrets, no CORS header); and the README's "Remote Authorization Setup" docker example sets `HOST=0.0.0.0` without `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`, so a remote client following it gets `403 Host header is not allowed` — reported as zereight/gitlab-mcp#1301.
- The newest row, `@supabase/mcp-server-supabase` 0.23.0 (npm, 179,937/week; GitHub `supabase/mcp`; the ledger already had it `clean` over stdio, 28 tools at 0.22.0/0.23.0), is the local-dev-server shape: HTTP is opt-in (`--http`; `--port` default 3111, `--bind-address` default `127.0.0.1`; flags documented in CONTRIBUTING.md and `docs/decisions/0004-http-entry-is-a-local-server.md`), `--http` with `--project-ref` or `--read-only` exits 1 (those go in the URL, `/mcp?project_ref=...&read_only=true`; `read_only=bogus` -> 400), and a non-loopback `--bind-address` without `--http-token` exits 1 (`A non-loopback --bind-address requires --http-token.`). Every request on every path, loopback included, needs `Authorization: Bearer`: no header -> `401 missing bearer token` (POST, GET and OPTIONS alike). Without `--http-token` the bearer is forwarded to Supabase as the caller's PAT (stateless, no `mcp-session-id`; a dummy PAT gets `initialize` - supabase 0.23.0, protocol 2025-06-18 - and `tools/list` 37 tools, 0 empty descriptions, because the catalog is built locally); with `--http-token s3cret` plus `SUPABASE_ACCESS_TOKEN` a wrong token or the raw PAT -> `401 invalid bearer token`, and the server calls the API with its own PAT. `hostHeaderValidationResponse` runs first: `Host: evil.example:3470` -> `403 Invalid Host: evil.example` (with or without a bearer); `localhost`, `127.0.0.1`, `[::1]` and `--allowed-host` names pass. On `--bind-address 0.0.0.0` the LAN IP is refused (`403 Invalid Host`) until `--allowed-host <lan-ip>` is passed - and with a port (`--allowed-host <lan-ip>:3472`) it never matches, since the compare is hostname-only. There is no `Origin` check (`Origin: http://evil.example` / `null` -> 200 with a bearer) but 0 `Access-Control-*` headers and a bearer on every request (OPTIONS -> 401), so no browser page can send an authorized request; GET/DELETE -> 405; any path (`POST /foo`) is the MCP endpoint behind the same Host + bearer gates. Recorded as clean, not reported. Evidence: `findings/supabase-mcp-server.transport.txt`, `.guard.py`.
- The newest row, `@drawio/mcp` 1.15.4 (npm, 78,082/week; GitHub `jgraph/drawio-mcp`, the official draw.io server; the ledger already had it `clean` over stdio, 9 tools), is the stdio-plus-local-bridge shape: the MCP transport stays stdio (`initialize` → drawio-mcp 1.15.4, protocol 2025-06-18), and the only listening surface is opt-in — `DRAWIO_LIVE_EDITOR=on` adds a `get_editor_selection` tool (10 tools, 0 empty descriptions) and starts a local HTTP live-editor bridge for it. The host is hard-coded `127.0.0.1` (non-loopback IP → connection refused); the port is `DRAWIO_LIVE_EDITOR_PORT` (3480 in the probe) or a random free port when unset (36129 in the probe). `GET /` serves the static editor page (embeds `embed.diagrams.net` or `DRAWIO_BASE_URL`) with `Content-Security-Policy: default-src 'none'; …; frame-src https://embed.diagrams.net; frame-ancestors 'none'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and `Cache-Control: no-store`; the page HTML does not contain the token (the link the server logs and the tool result returns is `http://127.0.0.1:<port>/#token=<48 hex>`, a `randomBytes(24)` token fresh per start, which the page reads from its URL fragment). Every request must carry `Host: 127.0.0.1:<port>` or `localhost:<port>` — a rebind `Host`, the right name with a wrong port, or a bare `127.0.0.1` → `403 Forbidden`. The API (`/events` SSE, `/reply`, `/activity`, `/state`, `/ping`) needs `?token=` (timing-safe compare; no token, a wrong one, or the token in a header → `403 This link is no longer valid…`; `/ping` → `204`, `/events` → `200 text/event-stream`, unknown session → `404 {"error":"unknown session"}`, GET or non-JSON on POST-only paths → `405`, bad JSON → `400`), and 403s any `Origin` other than `http://127.0.0.1:<port>` / `http://localhost:<port>` (`http://localhost:3000`, `http://evil.example`, `null`) and any `Sec-Fetch-Site` other than `same-origin`. `GET /` with a foreign `Origin` → `200` (static page, no data); `OPTIONS` → `405` without an `Origin`, `403` with a foreign one; 0 `Access-Control-*` headers anywhere. An unusable `DRAWIO_BASE_URL` (`ftp://…`) logs `live editor off: …`, opens no socket and keeps stdio running (the tool says why); with the bridge off nothing listens and 9 tools are listed. Recorded as clean, not reported. Evidence: `findings/drawio-mcp.transport.txt`, `.guard.py`.
- `mcp-atlassian` 0.25.0 (PyPI, 268,735/week; ledger `clean` on stdio with dummy Atlassian env credentials), is the per-request-credential shape. HTTP is opt-in (`--transport streamable-http`), the CLI default `--host` is `0.0.0.0` (port 8000), and the host-less run binds `0.0.0.0:3412` with no warning — but `/mcp` refuses any request that carries no Atlassian credential: POST, GET and OPTIONS all get `401` `{"error": "Authentication required: no Atlassian credentials were provided."}` from its own middleware at the transport boundary, and the operator's env credentials are never used as a fallback unless `ALLOW_GLOBAL_CRED_FALLBACK=true` (a documented multi-user flag) is set. Credentials travel per request: `Authorization: Bearer|Token|Basic`, `X-Atlassian-*-Token`/`-Url` headers and `X-Atlassian-Cloud-Id`; `Authorization: Bearer dummy` passes `initialize` and `tools/list` (98 tools, 0 empty descriptions) because the token is only checked by Atlassian on the first tool call. On the `0.0.0.0` bind Host and Origin are not checked (`Host: rebind.evil.example` → `200`, `Origin: http://evil.example` or `null` → `200`, reachable via the non-loopback IP with a Bearer header) — FastMCP 3.4.17 only turns its guard on by default for loopback binds; `--host 127.0.0.1` (port 3413) then answers a rebound `Host` with `421 Misdirected Request` and a foreign `Origin` with `403 Forbidden Origin`. With `ALLOW_GLOBAL_CRED_FALLBACK=true` the package switches FastMCP to `auto` + a local-origin allowlist: no credential → `200` + 98 tools, `Origin: http://evil.example` / `null` → `403`, `Origin: http://localhost:3000` → `200`, and a same-origin `Origin: http://<non-loopback-ip>:3414` → `403`; on that bind a rebound `Host` is `421` on a loopback connection but `200` via the non-loopback IP. No `Access-Control-*` response header in any mode. Recorded as clean (the 401 gate holds without the flag; guard scope documented in the note); not reported. Evidence: `findings/mcp-atlassian.transport.txt`, `.guard.py`.
- A Host/Origin guard was observed on 30 servers (one of them, `@ivotoby/openapi-mcp-server`, rejects the Origin and then crashes; `tiny-http-mcp-server` 0.1.142 is loopback-only with a Host allowlist and an Origin allowlist that 403s every Origin not added, preflight included; `mcp-teams` 0.4.0 opens a loopback WebSocket bridge that answers any web `Origin` with `401` and any non-extension hello with `bad token`; the newest, `dbt-mcp` 2.10.4 (PyPI, 21,215/week), is loopback-only in its opt-in `MCP_TRANSPORT=streamable-http` mode and the SDK's DNS-rebinding protection answers a foreign `Origin` with `403` and a rebind `Host` with `421`; the newest, `@trycompai/mcp-server` 0.7.25 (npm, 625/week), 403s a foreign `Origin` on every bind and a rebind `Host` on its loopback bind (`Invalid Host`, SDK check), and once moved to `--host 0.0.0.0` it keeps the Origin guard and requires an `apikey` header but loses the Host check — the SDK logs a warning at start); the newest, `postgres-mcp` 0.4.0 (PyPI, 166,631/week), 403s a foreign `Origin` and 421s a rebound `Host` on `127.0.0.1:8000`, and both still hold after `--streamable-http-host 0.0.0.0` (non-loopback IP → `421`); the newest, `backlog-mcp-server` 0.26.1 (npm, 18,172/week), 403s both a foreign `Origin` and a rebound `Host` on its default loopback bind, and drops both once `--http-host 0.0.0.0` is passed without `--http-allowed-hosts`; the newest, `google-mcp-suite` 3.1.0 (npm, 28,299/week), 403s a foreign `Origin` and a rebound `Host` on its loopback `google-mcp-host` bind (also on the OPTIONS preflight), keeps the Origin check on a token-gated `0.0.0.0` bind while dropping the Host check there by design, and its setup listener adds its own Host check, a CSP and a same-origin form POST guard; the newest, `mcp-grafana` 2.10.0 (PyPI, 190,978/week), 403s both a rebound `Host` and any `Origin` header on its loopback bind (the default Origin allowlist is empty), 403s the LAN IP's own `Host` on a `0.0.0.0` bind unless `-allowed-hosts` names it, and turns on a required `Authorization: Bearer` on every `/mcp` call with `-server-auth-token`; `mcp-clickhouse` 0.10.0 (PyPI, 74,870/week) adds its own DNS-rebinding middleware to every HTTP/SSE app: a `Host` outside `CLICKHOUSE_MCP_ALLOWED_HOSTS` → `421 Invalid Host header`, and any request carrying an `Origin` → `403 Invalid Origin header` while `CLICKHOUSE_MCP_ALLOWED_ORIGINS` is empty (the default); `awslabs-aws-api-mcp-server` 1.6.2 (PyPI, 98,078/week) layers FastMCP's guard on its loopback bind (`421`/`403`) over its own `HTTPHeaderValidationMiddleware` on every bind (mismatch → HTTP `200` + JSON-RPC `-32602`), with the port-stripping allowlist bug reported as awslabs/mcp#5417; and the newest, `comfyui-mcp` 1.3.0 (npm, 69,312/week), 403s any `Origin` and any non-loopback `Host` on its token-less loopback bind, refuses a non-loopback bind without a token, and skips the gate only once a token is set; and the newest, `@supabase/mcp-server-supabase` 0.23.0 (npm, 179,937/week), runs `hostHeaderValidationResponse` before the auth gate on every path: a rebound `Host` -> `403 Invalid Host: <host>` (with or without the bearer), on loopback and on `0.0.0.0` alike (the LAN IP is 403 until `--allowed-host <lan-ip>` names it - hostname only, a value with a port never matches), and validates no `Origin` (`Origin: http://evil.example` or `null` passes with a bearer) - harmless here because every request needs a bearer and 0 `Access-Control-*` headers are sent; and the newest, `@drawio/mcp` 1.15.4 (npm, 78,082/week), hard-codes its opt-in live-editor bridge to `127.0.0.1` and on every request allows only `Host: 127.0.0.1:<port>` or `localhost:<port>` (a rebind `Host`, a wrong port or a bare hostname → `403 Forbidden`), and on its API (`/events`, `/reply`, `/activity`, `/state`, `/ping`) only `Origin: http://127.0.0.1:<port>` / `http://localhost:<port>` and only `Sec-Fetch-Site: same-origin` (`http://localhost:3000`, `http://evil.example`, `null`, `cross-site` → `403`). 27 had none (or it was not recorded); one more clean server, `mongodb-mcp-server` 3.6.0 (npm, 457,477/week), guards at the bind step instead of the header: opt-in `--transport http` listens on `127.0.0.1:3000` only and refuses `--httpHost 0.0.0.0` without `--dangerousHostBinding` (exit 1), but a foreign `Origin` and a rebind `Host` both get `200`. `@azure/mcp` 4.0.0-beta.14 (npm, 185,061/week) guards with auth instead of headers: no Host/Origin check (foreign `Origin` and rebound `Host` are answered by the token check, `401`, and the challenge echoes the caller's Host in `resource_metadata`), wildcard `Access-Control-Allow-Origin: *` on responses that carry an `Origin`, and a required bearer token on every request in its loopback default; and `@zereight/mcp-gitlab` 3.5.3 (npm, 271,298/week) runs its own `requireMcpHostAndOrigin` middleware on `/mcp`: a rebound `Host` → `403 Host header is not allowed`, a non-loopback `Origin` or `Origin: null` → `403 Origin header is not allowed` (loopback origins of any port pass, `OPTIONS` with a foreign Origin → 403, 0 CORS headers), on loopback and on `HOST=0.0.0.0` alike, where the LAN IP is only accepted once `MCP_ALLOWED_HOSTS` or `MCP_SERVER_URL` names it.
- Nine of the 10 transport findings have no Host/Origin guard, and together they carry **3.24M weekly downloads** — 2.70M of that is `@modelcontextprotocol/server-pdf`. The tenth transport finding (`@ivotoby/openapi-mcp-server`, 12,398/week) is a different failure: it has an Origin allowlist but no Host check, and the rejected Origin crashes the process.
- The row added before the newest is `clean` in the ledger but really **by design for a test server**: `@modelcontextprotocol/server-everything` 2026.8.31 (npm, 300,865/week), the official reference server. Stdio is the default; the explicit `streamableHttp` and `sse` subcommands call `app.listen(PORT)` with no host → `*:3001` (`PORT` overrides), answer `initialize` and `tools/list` (13 tools) with no credential, send `Access-Control-Allow-Origin: *` on every response (preflight 204, methods GET,POST,DELETE), and answer a foreign `Origin`, a rebound `Host` and a non-loopback IP with 200. The source comment reads `origin: "*", // use "*" with caution in production`. Evidence: `findings/server-everything.transport.txt`, `.guard.py`.
- One row, `kubernetes-mcp-server` v0.2.0 (npm wrapper, 59,559/week), is unlike the rest: a server **built to run in-cluster**, where listening on every interface is the point. HTTP mode is opt-in (`port` in the TOML config) and the default `bind_address` is `0.0.0.0` — a deliberate choice (issues #1276/#1280 added the field and the warning it now logs: `HTTP server is listening on all interfaces without TLS or authentication, consider setting bind_address to 127.0.0.1, enabling TLS, or enabling OAuth`). With that warning ignored, `initialize` and `tools/list` (20 tools) answer with no credential, `/healthz`, `/stats` and `/metrics` are open too, a foreign `Origin` → 200, and via the non-loopback IP even a rebound `Host` → 200; only a loopback accept gets the go-sdk Host check (`403 Forbidden: invalid Host header`). The protocol side is clean: unknown tool → `-32602`, tool errors → `isError:true`. Evidence: `findings/kubernetes-mcp-server.transport.txt`, `.guard.py`.
- The newest row is `freee-mcp` 0.43.0 (npm, 37,750/week), whose second bin `freee-remote-mcp` is a deployment server rather than a local bridge: it refuses to start without a 32+ character `JWT_SECRET`, freee OAuth client id/secret and a reachable Redis, then binds plain HTTP on all interfaces (`PORT` is the only address knob — no `HOST`), and demands a bearer JWT signed HS256 with `JWT_SECRET` on every `/mcp` request (no token → `401` + `WWW-Authenticate: Bearer resource_metadata=…`; RFC 9728 and authorization-server metadata → `200`; foreign `Origin`, rebound `Host` and the non-loopback IP all → `401`; preflight → `204` with no ACAO for a foreign origin). With a token signed using the dummy `JWT_SECRET`, `initialize` → `200` (serverInfo freee 0.43.0, protocol 2025-06-18) and `tools/list` → 15 tools; unknown tool → `-32602`. One blemish, reported as freee/freee-mcp#559: a token with `alg=none` or RS256 gets HTTP `500 server_error` instead of `401` (the residual of their earlier jose→401 mapping). Evidence: `findings/freee-mcp.transport.txt`, `.guard.py`.
- The newest row, `backlog-mcp-server` 0.26.1 (npm, 18,172/week), is the clean default: HTTP is opt-in (`--transport http`), binds `127.0.0.1:3333` only, and enforces Host + Origin validation via `@modelcontextprotocol/hono` (a foreign `Origin` or rebound `Host` → `403`; `127.0.0.1` Host and `http://localhost:3333` Origin accepted; OPTIONS preflight with a foreign Origin → `403`; no `Access-Control-Allow-Origin` on any response). The guard is keyed on `isLocalhostBind`, so the opt-in `--http-host 0.0.0.0` mode without `--http-allowed-hosts`/`--http-allowed-origins` only logs a warning and then answers a foreign `Origin`, a rebound `Host` and the non-loopback IP with `200` (tools/list 69 tools). Recorded as a positive example, not reported upstream. Evidence: `findings/backlog-mcp-server.transport.txt`, `.guard.py`.
- The newest row, `google-mcp-suite` 3.1.0 (npm, 28,299/week), is the strongest default in the audit: its `google-mcp-host` bin starts both listeners on `127.0.0.1` (`google-mcp-host --port 3401 --setup --setup-port 3402`; no accounts needed, but then every route answers `404 Not found: expected /<account>/<service>`), a `--host 0.0.0.0` bind without a token exits 1, and with `--token` a missing or wrong bearer is `401` while a good bearer plus a foreign `Origin` is still `403` (a rebound `Host` passes the router on 0.0.0.0 because the Host check is loopback-only by design). The setup listener 403s a foreign Host, 307-redirects `localhost` to `127.0.0.1`, sends `Content-Security-Policy: default-src 'none'` and `X-Frame-Options: DENY`, and 403s a form POST that lacks a same-origin `Origin`/`Sec-Fetch-Site`; there is no `Access-Control-Allow-Origin` anywhere. Without a Google OAuth client the roster entry answers `500 ENOENT client_secret.json` instead of a session, so `tools/list` was not probed. Recorded as a positive example, not reported upstream. Evidence: `findings/google-mcp-suite.transport.txt`, `.guard.py`.
- The newest row, `@scavio/mcp-server` 0.147.1 (npm, 9,950/week), is the hosted-gateway shape run self-hosted: stdio is the default and HTTP is opt-in (`TRANSPORT=http`, `PORT` only — no `HOST`), and the Hono listener binds `*:3000`. Without a key, `/mcp` answers `401` + `WWW-Authenticate: Bearer resource_metadata="https://mcp.scavio.dev/.well-known/oauth-protected-resource/mcp"`; with any non-empty key — `Authorization: Bearer`, `x-api-key`, or `?api_key=` in the query string — `initialize` returns `200` (scavio-mcp 0.147.1, protocol 2025-06-18) and `tools/list` 5 tools (0 empty descriptions), an unknown tool → `isError:true` with `-32602` in the text, and the key is checked by the Scavio API on data calls. There is no Host/Origin guard (a foreign `Origin`, a rebound `Host` and the non-loopback IP all get `200`) and no `Access-Control-Allow-Origin` on `/mcp` (OPTIONS → `404`); `GET /` and `/health` are unauthenticated `200`, and `POST /register` (in-memory, capped at 500) plus the OAuth discovery documents carry `Access-Control-Allow-Origin: *` while `GET /authorize` → `500 OAuth not configured`. Recorded as the same shape as `@upstash/context7-mcp`, not reported upstream. Evidence: `findings/scavio-mcp-server.transport.txt`, `.guard.py`.
- The by_design group is mostly gateways and adapters (`mcp-proxy` npm and PyPI, `mcpo`, `supergateway`, `markitdown-mcp`, `@llmindset/hf-mcp-server`, `agentation-mcp`, `@letoribo/mcp-graphql-enhanced`) that bind all interfaces on purpose. Two of them still deserve a second look: `mcpo` reflects any Origin with `Allow-Credentials: true`, and `@letoribo/mcp-graphql-enhanced` has a Host/Origin guard on loopback but drops it when `PORT` moves it to `0.0.0.0`.

Why it matters: the bind address is not the whole check. Two servers here bind only loopback and still answer a foreign `Host`; one gateway binds `*` but returns 403 for non-loopback. Check the guard, not just the address.

## The top 100 by downloads: one in five is untested

Ranking npm MCP servers by weekly downloads (`data/top-mcp-npm.csv`) and joining them to
the ledger (`data/ledger.csv`, script: `top_coverage.py`, output: `data/top_coverage.json`)
gives a blunt coverage number. The top 100 account for **21,308,037 weekly downloads**.
We probed **77 of them (77.0%)**, which is **80.3% of that traffic**; the remaining **23
servers — 4,192,407 weekly downloads (19.7%) — were never tested**. Not because they were
clean, but because the harness could not get at them: 7 would not start (3,602,289/week),
9 timed out (108,133), 6 need credentials (459,431), 1 is a library, not a server (22,554). A
single package, `@storybook/mcp` at 3,338,872/week, is 15.7% of top-100 traffic and sits in
the *won't start* bucket. Of the 77 probed: 73 clean, 2 by_design, and 2 findings —
`@modelcontextprotocol/server-pdf` (2,703,943/week) and `@roychri/mcp-server-asana`
(6,125/week). The honest reading: a clean ledger row is a statement about the 80% we could
launch, and the largest remaining gap is packaging/startup, not probe depth.

## The PyPI "MCP top list" is 96% SDK, not servers

The same join for PyPI (`data/top-mcp-pypi.csv`, 83 packages; script `pypi_coverage.py`,
output `data/pypi_coverage.json`, note `NOTES/pypi-top-list.md`) fails in a different way.
The 83 packages total **224,461,200 weekly downloads**, and four SDK / wire-type packages
account for **215,924,190 (96.2%)**: `mcp` 98,231,161, `mcp-types` 41,061,366, `fastmcp`
38,542,377, `fastmcp-slim` 38,078,605. These are import-time dependencies — a plain
`pip install` of someone's server pulls `mcp` in, so the download count is not a user count.
Probed standalone servers are 41 packages, 4,513,475/week (2.0%): 36 clean, 3 by_design,
2 findings (`mysql-mcp-server`, `nextcloud-mcp-server`). The 42 unprobed packages split into
SDK/types 5 (215,924,190), frameworks and libraries 14 (3,187,656), won't start 10 (316,065),
timeout 6 (270,532), need credentials 5 (200,314), and 2 packages (48,968) that turned out
not to be stdio MCP servers at all: `cisco-ai-mcp-scanner` is a scanner CLI (plus a local
FastAPI bound to 127.0.0.1:8000) and `fast-agent-mcp` is an agent-framework CLI whose
`serve` subcommand is opt-in and defaults to 127.0.0.1. In other words, only **0.35% of the
list's downloads** (21 packages, 786,911/week) is a probe-able server we have not tested
yet; strip the SDK and framework fan-out and 64 packages remain, about 2.4% of the list's
downloads. Probed this round: `mcp-for-blender` (1,877,574/week, 14 tools) and
`deep-agentic-core-mcp` (56 tools) came back clean.

Why it matters: if you pick MCP servers by PyPI download counts, you are ranking the SDK's
dependency fan-out, not server usage. The npm top 100 above is still the better ranking
source.

## What went upstream

Ten reports were filed in total, and the outcomes are part of the record:

- **Open, 0 replies** — 6 issues + 1 PR: ext-apps#912 (server-pdf exposure) with PR #913;
  mcp-server-asana#69 (unknown tool as result); lark-openapi-mcp#115 (DNS rebinding);
  threejs-devtools-mcp#11 (bridge on all interfaces); Infy_mcp_playwright#2 (open Express API);
  wikipedia-mcp#1 (empty descriptions).
- **Fixed by the maintainer, closed completed** — poe-code#805: `tiny-http-mcp-server@0.1.138`
  depended on a 404 alias; 0.1.141 re-tested clean.
- **Retracted by us** — mongodb-mcp-server#1794, contentful#675, chakra-ui/panda#4186:
  the install failure was a stale npm mirror on the probing machine, not the package. A public
  correction was left on each thread.

## Reproduce any row

```bash
python3 check.py --name <slug> --cmd "<the server's stdio command>"
# raw evidence lands in findings/<slug>.check.json and findings/<slug>.raw.jsonl
```

The ledger note for each finding names its `findings/<slug>.check.json`. `data/ledger.csv`
has one row per server (`server, ecosystem, weekly_downloads, tools, verdict, severity, note`).

## For maintainers: four fixes before shipping

1. Answer an unknown tool with a JSON-RPC error (`-32602`), never a `result`.
2. Default to `127.0.0.1` for any HTTP/SSE/bridge/metrics listener; require a token or Host
   allow-list before listening on anything else.
3. Give every tool a description sentence; give every `inputSchema` `"type": "object"`.
4. If an error must be returned inside a result, set `isError: true` at the top level.

## What this is not

A "clean" verdict only means the probes in [`probes.py`](probes.py) did not fire on that
package on that day — it is not a security certificate, and 384 packages could not be tested
at all (they are listed as untested, never as clean). Weekly downloads are a popularity proxy,
not a user count, and this snapshot will age. Raw transcripts, including the failures and the
retractions, stay in the repository so anyone can check the claims.
