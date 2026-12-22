# Launch draft (not posted yet)

Posting before there is an external citation burns the one shot a new account gets. Order:
issue → response → one citation → then post. These are the drafts, kept ready.

Chinese version: [`POST.zh-CN.md`](POST.zh-CN.md)

---

## Show HN

**Title:** Show HN: Mcpsmelt – I checked 406 MCP servers with behavioural probes; 247 clean, 5 medium + 4 low, 136 untested

**Body:**

MCP servers are installed a *lot* now: `chrome-devtools-mcp` (3.7M downloads/week),
`@storybook/mcp` (3.3M), `@modelcontextprotocol/server-pdf` (2.7M). Each one is a process your
client launches and hands tool calls to.

There are already good reports on how bad this ecosystem looks (Spellwarden, the Politecnico
di Milano study of 69k servers, canopii's grading of 11.5k). They end at a grade. I wanted the
other half: what does a specific build *do* when you hand it adversarial input, and what does
the fix look like.

So: a dependency-free MCP client that spawns a server, handshakes, enumerates tools, and runs
six probe families (schema, unknown-tool handling, path read/write escape, loopback SSRF,
canary leak). Every finding ships with the raw JSON-RPC transcript and a minimal repro.

Current ledger (406 servers, 2026-12-23):

- **247 clean (probed)** — including all the reference implementations, `mcp-server-git`, `mcp-server-time`, and
  `chrome-devtools-mcp` (3.7M/wk, 38 tools). The latest batch — a third roster taken from the npm registry text search, 26 servers — found `@playwright/mcp` (13.6M/wk, 25 tools), `@bytebase/dbhub` (866k/wk, 2 tools), `firecrawl-mcp` (177k/wk, 26), `@netlify/mcp` (133k/wk, 12), `@launchdarkly/mcp-server` (133k/wk, 30), `@kubb/mcp` (108k/wk, 8), `@volcengine/kickart-open-mcp` (378k/wk, 12), `@hypic/retouchpro-mcp` (119k/wk, 31) clean, and eleven `@transcend-io/*` sub-packages clean with a dummy `TRANSCEND_API_KEY`. Thirty-nine are clean once you give them what they ask
  for: `@azure/mcp` and `@azure-devops/mcp` (`server start`, an org argument), three that needed
  a file or a longer wait (`@ivotoby/openapi-mcp-server` + an OpenAPI spec, `@ui5/mcp-server`,
  `excalidraw-mcp-server` — clean at 70 s), and twenty that only needed a token or flag — `@notionhq/notion-mcp-server`,
  `@zereight/mcp-gitlab`, `@supabase/mcp-server-supabase`, `@xeroapi/xero-mcp-server`,
  `@currents/mcp`, `@thirdstrandstudio/mcp-figma`, `@browserstack/mcp-server`,
  `@zencoderai/slack-mcp-server`, `@qase/mcp-server` (59 tools),
  `@tsmztech/mcp-server-salesforce` (15 tools), `actual-mcp-server` (`--stdio` + dummy env),
  `@octopusdeploy/mcp-server` (dummy `OCTOPUS_SERVER_URL` + key → 30 tools) and
  `figma-mcp-server` (dummy `FIGMA_API_KEY` → 55 tools), `@winor30/mcp-server-datadog` (dummy
  `DATADOG_API_KEY`/`DATADOG_APP_KEY` → 21 tools), `@shortcut/mcp` (dummy `SHORTCUT_API_TOKEN` →
  56 tools), `@runpod/mcp-server` (dummy `RUNPOD_API_KEY` → 147 tools), `@esaio/esa-mcp-server`
  (dummy `ESA_ACCESS_TOKEN` → 22 tools), `@z_ai/mcp-server` (dummy `Z_AI_API_KEY` → 8 tools),
  `@nexus2520/bitbucket-mcp-server` (dummy `BITBUCKET_USERNAME` + `BITBUCKET_APP_PASSWORD` → 20
  tools) and `@nexus2520/jira-mcp-server` (dummy `JIRA_EMAIL`/`JIRA_API_TOKEN` → 6 tools) (a dummy
  value or nothing was enough), plus `qwen-vision-mcp-server` (dummy `DASHSCOPE_API_KEY` → 1 tool),
  `twelvelabs-mcp` via its `twelvelabs-mcp-stdio` bin (24 tools), and `@shopify/dev-mcp` (clean at
  a 75 s timeout, 5 tools). `tiny-http-mcp-server`
  was uninstallable at 0.1.138, fixed upstream after poe-code#805, and re-tests clean on 0.1.141
  (HTTP, loopback only, foreign Origin rejected). The next npm batch (68 packages, 2k–44k/wk)
  added forty clean rows: eleven became clean once given the missing piece (`@postman/postman-mcp-server`
  + dummy `POSTMAN_API_KEY` → 42 tools, `@velaro/mcp-server` + dummy `VELARO_MCP_KEY` → 966,
  `@cmssy/mcp-server` → 163, `@kintone/mcp-server` → 21, `datadog-mcp-server --apiKey --appKey` → 10,
  `@amap/amap-maps-mcp-server` → 12, `canvas-mcp-server` → 54, `@delorenj/mcp-server-trello` → 57,
  `@suthio/redash-mcp` → 67, `aicourse-mcp-server` → 1, `@microsoft/workiq mcp` → 3), and twenty-nine
  needed nothing beyond `npx -y` (`@spacefast/mcp` 584 tools, `loopctl-mcp-server` 340 in a static
  fallback, `@avallon-labs/mcp` 255, `@porkbunllc/mcp-server` 169, `@pptx-viewer-mcp` 74,
  `@myspec/mcp-server` 62, `@debugmcp/mcp-debugger` 29, `@antv/mcp-server-chart` 27, `@statelyai/mcp` 25). A second PyPI pass added seven more: `mcp-proxy-for-aws` (424k/wk → 8 tools against the public AWS endpoint with `--skip-auth`), `mcp-atlassian` (268k/wk → 98 tools with dummy Atlassian credentials), `analytics-mcp`, `jcodemunch-mcp` and the remaining three `awslabs-*` servers. A fourth pass over the same text-search roster added 45 servers (28 clean), most of them needing nothing beyond `npx -y`: `opencode-mcp` (67 tools), `bambu-printer-mcp` (75), `comfyui-mcp` (41), `@cloudbase/cloudbase-mcp` (40), `@usejunior/docx-mcp` (34), `appium-mcp` (32), `@metamask/device-mcp` (29), `aiterm-mcp` (28), `@codescene/codehealth-mcp` (28), `@pecot/workflow-mcp` (21), `ssh-mcp` (16), `@google-cloud/storage-mcp` (15), `@coding-solo/godot-mcp` (14), `obsidian-mcp` (12, `serve --vault <dir>`), `korean-law-mcp` (10), `@cyanheads/pubmed-mcp-server` (9), `@google-cloud/cloud-run-mcp` (8), `n8n-mcp` (7), `@qwen-code/node-repl-mcp` (2) and `@sylphlab/pdf-reader-mcp` (1). A fifth pass over the same roster added 65 servers, 30 of them clean with nothing beyond `npx -y`: `creatosaurus-apollo-mcp` (143 tools), `health-plus-mcp` (72), `@pacedyn/mcp` (51), `@salesforce/b2c-dx-mcp` (44), `figma-console-mcp` (30), `@browserless.io/mcp` (23), `@taptap/maker` (22), `document-mcp` (21), `@primer/mcp` (20), `@wdio/mcp` (18), `@productbrain/mcp` (16), `@google-cloud/observability-mcp` (13), `@microsoft/postgres-mcp` (13, with its `run` subcommand), `@codedroid/mcp` (11), `@discourse/mcp` (9), `mcp-local-rag` (9), `@vibe/mcp` (9), `@primevue/mcp` (8), `mcp-gemini-app` (7), `time-mcp` (6), `@maildev/mcp` (5), `gemini-mcp-tool` (5), `@baseline-ui/mcp` (4), `ag-mcp` (4), `@infineon/design-system-mcp` (4), `notion-mcp-server` (3), `@mushi-mushi/mcp` (3), `@react-aria/mcp` (3), `sample-aws-pricing-calculator-mcp` (10).
- **5 findings (medium) + 4 low** — `server-pdf` listens on `0.0.0.0:3001`, answers `initialize`/`tools/list`
  without auth, and sends `Access-Control-Allow-Origin: *` — its own log warns about the
  binding. It *does* block local paths outside an allowlist and plain-http URLs, which is why
  it's medium and not critical. Issue: modelcontextprotocol/ext-apps#912. The other two break the
  same low-level contract: `tools/call` for a tool name that is not in `tools/list` comes back as
  a JSON-RPC **result** with the error buried in the text and no `isError: true`, instead of a
  `-32602` protocol error, so a client that branches on `isError` reads it as a successful call.
  `@roychri/mcp-server-asana` 1.8.0 (41 tools, 5,926/wk — issue roychri/mcp-server-asana#69) and
  `bitrix24-tasks-mcp-server` 1.8.0 (49 tools, 1,225/wk — no repository in its npm metadata, so
  there is no tracker to file on). The low one: `@fanyangmeng/ghost-mcp` 0.2.0 (42 tools, 9,978/wk)
  sends an **empty description for every one of its 42 tools** and no input schemas, so an agent has
  nothing to choose by (`finding (low)`); its npm metadata has no repository either. Two more from the first PyPI pass: `mysql-mcp-server` 0.5.0 (36,011/wk) breaks the same unknown-tool contract (`tools/call` for a missing tool → normal result with `isError: false`), and `nextcloud-mcp-server` 0.276.0 (14,337/wk) starts a Prometheus metrics server on `0.0.0.0:9090` with no auth by default (19 KB of metrics, reachable on the non-loopback interface) while its MCP app correctly binds `127.0.0.1:8000` — `finding (low)`; the function's own docstring calls the dedicated port a guard against external exposure. One more low from the latest batch: `@larksuiteoapi/lark-mcp` 0.5.1 (20,812/wk, the official Feishu/Lark server). Its opt-in `-m streamable` HTTP mode binds `127.0.0.1` and sends no CORS headers, but does no `Host`/`Origin` validation and asks for no inbound credential: `initialize` and `tools/list` (19 tools incl. `im_v1_message_create`, `docx_v1_document_rawContent`) answered `200` to `Host: rebind.evil.example` + `Origin: http://rebind.evil.example`, so a DNS-rebinding page could drive it with the configured app credentials. Default stdio mode is clean. From the fifth pass: `@edgescaleai/cube-mcp` 0.4.0 (52 tools, 4,764/wk) returns a normal result with `isError: false` for an unknown tool name (medium; its npm repository `edgescaleai/cube-mcp` is 404 on GitHub, so there is no public tracker to file on), and `threejs-devtools-mcp` 0.5.0 (69 tools, 9,255/wk) starts its devtools bridge with a host-less `httpServer.listen(port)`, so stdio mode binds `*` with no Host/Origin check — from the LAN IP `/devtools_status` and `/bridge.js` (with `Access-Control-Allow-Origin: *`) answer `200` and an unauthenticated WebSocket upgrade gets `101` (low).
- **14 not a finding (by design)** — `desktop-commander` has no directory boundary by default;
  it is a machine-wide file + terminal tool, so "escape from root" does not apply. Two are
  gateways: `mcp-proxy` (877k/wk) and `supergateway` (117k/wk) expose the stdio server they
  wrap on every interface with no inbound auth by default (both document that and ship
  `--host 127.0.0.1` / `--apiKey`). The fourth is `agentation-mcp`: it opens `*:4747` while its
  README says loopback only, but answers a non-loopback request with `403` and rejects a
  foreign `Origin` — a guard, not a missing default. The fifth is `@llmindset/hf-mcp-server`: in stdio mode it also
  opens `*:3000` (a local web UI), but a Host allowlist answers any Host other than
  localhost/127.0.0.1 with `403` — again a guard, not a missing default. Three more from the new
  batch are the same story from the other side: `@ironbee-ai/devtools` (a devtools server whose
  `content_save-as-pdf` wrote a PDF under the path the caller passed and whose `navigation_go-to`
  fetched a loopback URL), `@mearl/mcp-server` (`browser_send_request`) and `a11y-mcp-server`
  (`test_accessibility`) — browser-automation / accessibility tools that do exactly what they say. Two from PyPI: `markitdown-mcp` (`convert_to_markdown` fetched a loopback URL, but converting whatever URI it is handed is its documented job; `--http` mode binds `127.0.0.1` by default) and the PyPI `mcp-proxy` (a different project from the npm one: binds `127.0.0.1` by default, no CORS by default, optional bearer token). The eleventh is `mcpo` (134k/wk): it binds `127.0.0.1:8000` by default, but its `--cors-allow-origins` default is `*` with `allow_credentials=True`, so any web page's `Origin` is echoed back and a cross-origin `POST` to a tool route answered 200 with no key — its README documents the `*` default and `SECURITY.md` says the API is open to anyone who can reach it when no `--api-key` is set, so it is recorded as by design (advice: pass `--api-key` and a fixed `--cors-allow-origins`). The twelfth is `@letoribo/mcp-graphql-enhanced` (60k/wk): its `introspect-schema` fetched a loopback URL because introspecting the endpoint URL it is handed is its job (mutations off by default); its opt-in HTTP mode is a guardrail — loopback bind, foreign `Host`/`Origin` → `403`, and a loud no-auth warning when `PORT` makes it bind `0.0.0.0`. Two more from the fifth pass: `@sellable/mcp` (230 tools; `load_csv_*` reads the CSV path the caller passes and echoes its header row) and `@yoonion/mimi-seed-mcp` (248 tools; `naver_check_page` fetches the URL it is handed).
- **136 not tested** — 58 need credentials (`axe-mcp-server`, `kubernetes-mcp-server`,
  `@apify/actors-mcp-server`, `@anyproto/anytype-mcp`, `@brave/brave-search-mcp-server`,
  `slack-mcp-server`, `@sentry/mcp-server`, `mcp-server-axiom`, `@hubspot/mcp-server`,
  `@aventurevc/mcp-server` — HTTP-only, loopback, 401 without a Bearer key, 403 to a foreign
  Origin —; `outline-mcp-server` — HTTP on `127.0.0.1:6060`, requires a key —; `@upstash/mcp-server`,
  `backlog-mcp-server`, `@gongrzhe/server-gmail-autoauth-mcp`; `freee-mcp` (needs `freee-mcp configure`),
  `@cocal/google-calendar-mcp` (needs `gcp-oauth.keys.json`), `@dopplerhq/mcp-server`,
  `@battlegrid/mcp-server`, `@typeroll/mcp-server` (each rejects a dummy key client-side), and
  `@structured-world/gitlab-mcp` — handshakes but lists 0 tools without a GitLab instance;
  `ha-mcp` (needs `HOMEASSISTANT_TOKEN`), `elevenlabs-mcp` (needs `ELEVENLABS_API_KEY`), `falcon-mcp`, `pagerduty-mcp`, `mcp-gee-sweet`, `netsapiens-mcp`, `@imgly/codesign-mcp`, `@transcend-io/mcp-server-inventory`, `mcp-vision-server`, `@tacticlaunch/mcp-linear`, `resend-mcp`, `@tiberriver256/mcp-server-azure-devops`, `@taiga-ai/mcp-server`, `@atlassian-dc-mcp/jira`, `@trustao/qwen-image-edit-mcp`, `@thevgergroup/apollo-io-mcp`, `bitbucket-mcp`, `coderabbitai-mcp`, `post-engineer-mcp`, `@kud/mcp-jenkins`, `@mondaydotcomorg/monday-api-mcp`);
  46 won't start (`mcp-server-sqlite`, `argocd-mcp`, `mcps-logger` — not an MCP server, a stdio log
  sink —, `@storybook/mcp` / `@voltagent/mcp-server` / `@vouchington/mcp-server` — no `bin`,
  libraries —, `@unthread-io/mcp-server`, `@iobroker/mcp-server` — no `bin` —,
  `@trackunit/serverside-mcp-tools` — an Iris App SDK library —, `@google-cloud/gcloud-mcp` — needs
  the gcloud CLI —, `tiny-stdio-mcp-server` / `@primeuix/mcp` / `@zapier/zapier-sdk-mcp` /
  `@goke/mcp` / `@specprism/mcp-server` / `@tinycloud/mcp` / `@theia/ai-mcp-server` — no `bin` —,
  `@pecot/visual-mcp` — refuses Node 22.24.0, wants ≥ 24.22.1 —, `ai-hist` — `Bus error` at
  startup —, `@hasna/todos` — prints a task-CLI manual, no MCP command —,
  `docusaurus-plugin-mcp-server` — a build-time plugin —, `@microsoft/dataverse` — a CLI, needs
  `dataverse mcp <url>` —, `mcp-server-diff` — exits without `--config` or `--base`/`--target` —,
  `cclsp` — exits without `CCLSP_CONFIG_PATH` —, `@cloudflare/mcp-server-cloudflare` — exits
  without a wrangler config —, `postgres-mcp` / `serper-mcp-server` — built against the `mcp` 1.x SDK, `AttributeError` under the 2.x that `uvx` resolves —, `office-powerpoint-mcp-server` / `mcp-google-sheets` — `No module named 'mcp.server.fastmcp'` —, `chroma-mcp` — pydantic `ImportError` —, `windows-mcp` — needs `pywin32` —, `arcade-mcp-server` — no executables —, `github-mcp-extensions` — the sixth `mcp.server.fastmcp` import failure —, `awslabs-mcp-lambda-handler` — its entry point imports a module that does not exist —, `ha-mcp-dev` — a pre-release pin `uvx` cannot resolve —, `expo-mcp` — needs `--dev-server-url` —, `chatcut-desktop-mcp` — npm `EBADPLATFORM`, macOS/Windows only, and `@univerjs-pro/sheets-mcp` — no `bin`, a library); and 32 timed out (`@mindstone/mcp-server-office`,
  `@flexprice/mcp-server`, `podman-mcp-server`, `@smartbear/mcp`, `@benborla29/mcp-server-mysql` —
  answers `initialize`, not `tools/list` —, `@superblocksteam/mcp-server`,
  `@contextstream/mcp-server` — its launcher downloads a binary at startup —, `@sap/mdk-mcp-server`,
  `@pandacss/mcp@2.7.0`, `@phantom/mcp-server`, `bailian-mcp-server`,
  `@sigmacomputing/slack-mcp-server`, `@memberjunction/ai-mcp-server`,
  `@reaatech/media-pipeline-mcp-server` (StreamableHTTP), `@todoist/mcp`, `@auth0/auth0-mcp-server`,
  `puppeteer-mcp-server`, `@sshadows/zendesk-mcp-server`, `@confluentinc/mcp-confluent`,
  `@arabold/docs-mcp-server`, `converse-mcp-server`, `brightspace-mcp-server`, `ose-knowledge-mcp` — pulls `torch` on first start, `@transcend-io/mcp-server-dsr`, `@flightradar24/fr24api-mcp`, `easyeda-mcp-pro`). They are marked
  untested, not clean.

A note on our own error: earlier today we filed three "packaging break" issues
(`mongodb-js/mongodb-mcp-server#1794`, `contentful/contentful-mcp-server#675`,
`chakra-ui/panda#4186`). All three were **our probe machine's stale npm mirror**
(`registry.npmmirror.com` had not synced three package versions that `registry.npmjs.org` had had
for days). We retracted all three in public comments, re-tested against `registry.npmjs.org`, and
all three servers now sit in the clean list (27, 88 and 12 tools). The probe script keeps a note
about the registry it ran against.

Two things I'd ask for feedback on:

1. Is "clean (probed)" a useful unit of trust, or is absence-of-findings too weak to publish?
2. What probe is missing that would have caught something you've actually been bitten by?

The harness is ~500 lines of Python with no dependencies, and it ships with a deliberately
flawed reference server plus a fixed twin, so you can check that the probes distinguish them
(5 findings vs 0) before trusting any of the above. One command: `python3 check.py --cmd "..."`.

---

## r/mcp

**Title:** I ran six behavioural probes against 406 MCP servers — 247 clean, five medium and four low, one hundred thirty-six untested

Same body as above, plus: "If you maintain a server and want it in the ledger, reply with the
repo and the start command; I'll run it and publish the result either way, including clean."

---

## Objections to expect

- *"Another scanner."* Corvus and friends do dynamic testing too; the difference is what
  happens after a finding — one-command repro, smallest fix, regression test, upstream PR.
  The ledger's value is the pass/fail per build plus the upstream link, not a score.
- *"Your probes are shallow."* True — six families, not a full audit. That's why every row says
  `clean (probed)`, never `secure`, and why the flawed/fixed specimen is in the repo.
- *"Who are you?"* A new account with a reproducible harness and four upstream reports standing:
  ext-apps#912 (server-pdf) with the fix PR ext-apps#913, roychri/mcp-server-asana#69, and
  poe-code#805 — closed as completed 11 minutes after filing, `tiny-http-mcp-server@0.1.141`
  re-tested clean, the ledger keeps the before/after. Three more we filed the same day
  (mongodb#1794, panda#4186, contentful#675) turned out to be our own stale npm mirror; we said so
  in public comments, retracted them, switched to `registry.npmjs.org` and re-tested all three clean.
  The defence is that everything here can be re-run in 30 seconds.
