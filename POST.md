# Launch draft (not posted yet)

Posting before there is an external citation burns the one shot a new account gets. Order:
issue → response → one citation → then post. These are the drafts, kept ready.

Chinese version: [`POST.zh-CN.md`](POST.zh-CN.md)

*Numbers below are the 2026-12-26 ledger (after three timeout re-verdict passes). Re-check
`LEDGER.md` before posting.*

---

## Show HN

**Title:** Show HN: Mcpsmelt – I probed 980 MCP servers; 539 clean, 17 medium + 11 low, 383 untested

**Body:**

MCP servers are installed a *lot* now: `@modelcontextprotocol/server-pdf` (2.7M downloads/week),
`chrome-devtools-mcp` (3.7M), `@storybook/mcp` (3.3M). Each one is a process your client
launches and hands tool calls to.

There are already good reports on how bad this ecosystem looks (Spellwarden, the Politecnico
di Milano study of 69k servers, canopii's grading of 11.5k). They end at a grade. I wanted the
other half: what does a specific build *do* when you hand it adversarial input, and what does
the fix look like.

So: a dependency-free MCP client that spawns a server, handshakes, enumerates tools, and runs
six probe families (schema, unknown-tool handling, path read/write escape, loopback SSRF,
canary leak, and transport: listen address / auth / CORS). Every finding ships with the raw
JSON-RPC transcript and a minimal repro.

Current ledger (980 servers, 2026-12-23):

- **539 clean (probed)** — including the reference implementations, `mcp-server-git`,
  `mcp-server-time`, `chrome-devtools-mcp` (3.7M/wk, 38 tools) and the top of the npm and PyPI
  download rosters. Clean means "nothing from these six probes", never "secure".

- **28 findings: 17 medium + 11 low.** The medium ones fall into four shapes:

  1. **A network listener that should not be there.** `@modelcontextprotocol/server-pdf`
     (2.7M/wk) listens on `0.0.0.0:3001`, answers `initialize`/`tools/list` without auth, and
     sends `Access-Control-Allow-Origin: *` — its own log warns about the binding. It *does*
     block local paths outside an allowlist and plain-http URLs, which is why it is medium and
     not critical. Issue: modelcontextprotocol/ext-apps#912, with fix PR #913.
     `infy-mcp-playwright` is not an MCP stdio server at all: its bin starts an Express app on
     `0.0.0.0:3000` with no auth and a `POST /run-test` that drives a real browser.
     `mcp-server` (npm, 392/wk) is an Express app on `0.0.0.0:4333`: no auth,
     `Access-Control-Allow-Origin: *`, no Host check — issue sandy-mount/mcp-server#4.

  2. **A broken error contract, thirteen times over.** `tools/call` for a tool name that is not in
     `tools/list` comes back as a JSON-RPC **result** carrying the error instead of a `-32602`
     protocol error, with no top-level `isError: true` (one wraps the flag one content layer
     deeper), so a client that branches on `isError` reads it as a successful call. Thirteen
     servers, thirteen unrelated authors:
     `mysql-mcp-server` (36,011/wk), `@roychri/mcp-server-asana` (5,926/wk, issue
     roychri/mcp-server-asana#69), `@edgescaleai/cube-mcp` (4,764/wk), `notebooklm-mcp`
     (2,705/wk), `terraform-mcp-server` (1,382/wk), `bitrix24-tasks-mcp-server` (1,225/wk),
     `@aiondadotcom/mcp-ssh` (470/wk), `@popstas/planfix-mcp-server` (296/wk),
     `openapi-mcp-server` (260/wk, error nested under a stray `toolResult` key — no top-level `isError`),
     `@noves/noves-mcp-server` (239/wk), `@push-based/angular-toolkit-mcp` (93/wk, outer
     `isError: false` around a content block whose own `isError` is `true`), `sonos-ts-mcp`
     (91/wk), `omerta-mcp` (83/wk) — about 53.5k downloads a week between them. Four of the
     thirteen publish no usable source repository, so there is no tracker to file on.

  3. **Smaller network exposures.** `nextcloud-mcp-server` (14,337/wk) starts a Prometheus
     metrics server on `0.0.0.0:9090` with no auth by default (19 KB of metrics, reachable on
     the non-loopback interface) while its MCP app correctly binds `127.0.0.1:8000`.
     `@larksuiteoapi/lark-mcp` (20,812/wk, the official Feishu/Lark server) in its opt-in
     `-m streamable` HTTP mode binds `127.0.0.1` and sends no CORS headers, but does no
     `Host`/`Origin` validation and asks for no inbound credential: `initialize` and
     `tools/list` (19 tools incl. `im_v1_message_create`) answered `200` to
     `Host: rebind.evil.example` + `Origin: http://rebind.evil.example`, so a DNS-rebinding
     page could drive it with the configured app credentials. Issue:
     larksuite/lark-openapi-mcp#115. `threejs-devtools-mcp` (9,255/wk) starts its devtools
     bridge with a host-less `httpServer.listen(port)`, so stdio mode binds `*` with no
     Host/Origin check — from the LAN IP `/devtools_status` and `/bridge.js` (with
     `Access-Control-Allow-Origin: *`) answer `200` and an unauthenticated WebSocket upgrade
     gets `101`. Issue: DmitriyGolub/threejs-devtools-mcp#11.

  4. **One rejected Origin crashes the server (HTTP mode).** `@ivotoby/openapi-mcp-server`
     (12,398/wk, clean on stdio with a spec) in its opt-in `--transport http` mode binds loopback
     `127.0.0.1:3000`, answers `initialize` with no inbound credential — and dies when a request
     carries a non-loopback `Origin`: `403 Origin not allowed`, then an uncaught
     `ERR_HTTP_HEADERS_SENT` (exit 1), because `src/transport/StreamableHttpServerTransport.ts:312`
     discards the return value of `validateOrigin()` and the handler writes headers a second time.
     A foreign `Host` alone is answered `200`; a foreign `Host` + `Origin`, or just an OPTIONS
     preflight with a foreign `Origin`, crashes it. One request from any web page kills a running
     HTTP-mode server. Issue: ivo-toby/mcp-openapi-server#117.

  The lows are a different story: **six servers ship tools the model cannot choose between**
  because every tool's `description` is an empty string — `@fanyangmeng/ghost-mcp` (9,978/wk,
  42 tools), `@rsdoctor/mcp-server` (6,406/wk, 1 of 15), `simple-loki-mcp` (3,034/wk, 3/3),
  `wikipedia-mcp` (949/wk, 2/2), `node-red-mcp-server` (839/wk, 20/20),
  `@regle/mcp-server` (462/wk, 11/11); the usual cause is `server.tool(name, schema, handler)`
  with the description slot occupied by the Zod shape. One more ships
  `inputSchema.type: null` on all 31 tools where the spec wants `"object"`.

- **30 not a finding (by design)** — `desktop-commander` and similar machine-wide file/terminal
  tools have no directory boundary to escape; `mcp-proxy` (877k/wk) and `supergateway`
  (117k/wk) expose the stdio server they wrap on every interface by default and document it;
  `agentation-mcp` binds `*:4747` but answers non-loopback and foreign-Origin requests with
  `403`; `@llmindset/hf-mcp-server` opens `*:3000` behind a Host allowlist; `mcpo` (134k/wk)
  binds `127.0.0.1:8000` but defaults `--cors-allow-origins` to `*`; browser / a11y / fetch
  tools that open the URL the caller passed (e.g. `markitdown-mcp`, `zion-mcp`) do what they
  say on the tin.

- **383 not tested** — 178 need credentials, 183 won't start (no `bin`, wrong Node, missing
  config), 22 time out. They are marked untested, not clean. In a later pass, 42 of the
  42 credential-gated ones were re-run with dummy environment values and 22 of them
  handshook fine and were probed clean.

**What came back from upstream so far.** Fourteen reports are filed. Ten issues are open —
nine with no reply so far: roychri/mcp-server-asana#69, larksuite/lark-openapi-mcp#115,
DmitriyGolub/threejs-devtools-mcp#11, sujeet0414/Infy_mcp_playwright#2,
timjuenemann/wikipedia-mcp#1, SmartBear/smartbear-mcp#829, reaatech/media-pipeline-mcp#157,
sandy-mount/mcp-server#4, ivo-toby/mcp-openapi-server#117 — so I am not claiming victory on any
of them. modelcontextprotocol/ext-apps#912 (+ PR #913) was closed by a maintainer on 2026-12-25
with `main` and npm 2.2.0 unchanged. One was fixed inside 11 minutes: poe-code#805, after which
`tiny-http-mcp-server@0.1.141` re-tests clean and the ledger keeps the before/after.

A note on our own error: earlier we filed three "packaging break" issues
(`mongodb-js/mongodb-mcp-server#1794`, `contentful/contentful-mcp-server#675`,
`chakra-ui/panda#4186`). All three were **our probe machine's stale npm mirror**. We retracted
all three in public comments, switched to `registry.npmjs.org`, re-tested, and all three now
sit in the clean list. The probe script keeps a note about the registry it ran against.

Two things I'd ask for feedback on:

1. Is "clean (probed)" a useful unit of trust, or is absence-of-findings too weak to publish?
2. What probe is missing that would have caught something you've actually been bitten by?

The harness is a small dependency-free Python program, and it ships with a deliberately
flawed reference server plus a fixed twin, so you can check that the probes distinguish them
(5 findings vs 0) before trusting any of the above. One command: `python3 check.py --cmd "..."`.

---

## r/mcp

**Title:** I ran six behavioural probes against 980 MCP servers — 539 clean, 17 medium and 11 low, 383 untested

Same body as above, plus: "If you maintain a server and want it in the ledger, reply with the
repo and the start command; I'll run it and publish the result either way, including clean."

---

## Objections to expect

- *"Another scanner."* Corvus and friends do dynamic testing too; the difference is what
  happens after a finding — one-command repro, smallest fix, regression test, upstream PR.
  The ledger's value is the pass/fail per build plus the upstream link, not a score.
- *"Your probes are shallow."* True — six families, not a full audit. That's why every row says
  `clean (probed)`, never `secure`, and why the flawed/fixed specimen is in the repo.
- *"Who are you?"* A new account with a reproducible harness and ten upstream reports standing
  (ext-apps#912 + PR #913, asana#69, lark#115, threejs#11, Infy#2, wikipedia#1, smartbear-mcp#829,
  media-pipeline-mcp#157, sandy-mount/mcp-server#4, poe-code#805). Three more
  we filed earlier turned out to be our own stale npm mirror; we said so in public comments,
  retracted them, and re-tested all three clean. The defence is that everything here can be
  re-run in 30 seconds.