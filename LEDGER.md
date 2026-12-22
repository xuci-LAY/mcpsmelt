# Ledger

中文版：[`LEDGER.zh-CN.md`](LEDGER.zh-CN.md)

Verdicts are one of: **finding** (a defect with a repro), **clean (probed)** (started,
handshake completed, none of the probes in `probes.py` fired — it does **not** mean secure and
is not a certificate), **not a finding** (behaviour is the documented design of that server),
**timeout**, **needs credentials**, or **won't start** — the last three are *not tested*, and
are never counted as clean.

Build dates: 2026-12-22. Probes: schema · unknown-tool protocol error · path read/write escape ·
loopback SSRF · canary leak.

| server | weekly downloads | tools | verdict | note |
|---|---|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 1,269,663 | 14 | clean (probed) | reference implementation |
| `@modelcontextprotocol/server-memory` | — | 9 | clean (probed) | |
| `@modelcontextprotocol/server-everything` | 300,865 | 13 | clean (probed) | protocol showcase |
| `mcp-server-fetch` (PyPI) | — | 1 | clean (probed) | http loopback refused by the server |
| `@modelcontextprotocol/server-sequential-thinking` | 243,866 | 1 | clean (probed) | |
| `@mastra/mcp-docs-server` | 124,258 | 8 | clean (probed) | |
| `@processon/mcp-server-processon-node` | 1,745,308 | 2 | clean (probed) | stdio only |
| `@upstash/context7-mcp` | 1,592,988 | 2 | clean (probed) | needs an API key for real calls |
| `mcp-server-git` (PyPI, 2026.12.18) | — | 15 | clean (probed) | `uvx mcp-server-git --repository <repo>` |
| `@mantine/mcp-server` | 14,705 | 5 | clean (probed) | mid-size sample |
| `@ericthered926/duckduckgo-mcp-server` | 22,410 | 2 | clean (probed) | mid-size sample |
| `@modelcontextprotocol/server-pdf` | 2,703,943 | 2 | **finding (medium)** | *listens on 0.0.0.0:3001, no auth, ACAO: \** — see `CASES.md` |
| `@wonderwhy-er/desktop-commander` | 1,126,766 | 25 | not a finding (by design) | `allowedDirectories` defaults to `[]` = no directory boundary; it is a machine-wide file + terminal tool, so "escape from root" does not apply |
| `mongodb-mcp-server` | 457,477 | — | needs credentials (not tested) | 3.6.0 cannot be installed: dependency `@mongodb-js/mcp-cli@3.6.0` is not on npm — upstream issue [mongodb-js/mongodb-mcp-server#1794](https://github.com/mongodb-js/mongodb-mcp-server/issues/1794). 3.5.0 starts; a real audit needs a DSN |
| `mcp-server-sqlite` (PyPI, 2025.4.25) | — | — | won't start (not tested) | never completed a handshake: `AttributeError: 'Server' object has no attribute 'list_resources'` under `mcp 2.4.0`; package is archived upstream |
| `axe-mcp-server` | 32,209 | — | needs credentials (not tested) | exits before handshake: `Configuration error: AXE_API_KEY, AXE_MOBILE_API_KEY or AXE_ACCESS_TOKEN: No credential was found`; also needs a Chromium binary |
| `@modelcontextprotocol/server-git` / `server-sqlite` (npm) | — | — | does not exist | 404 on npm; the real packages are on PyPI (`mcp-server-git`, `mcp-server-sqlite`) |
| `@knip/mcp` | 21,525 | 2 | clean (probed) | mid-size sample |
| `@eslint/mcp` | 55,302 | 1 | clean (probed) | mid-size sample |
| `mcp-server-kubernetes` | 13,522 | 23 | clean (probed) | started without a cluster; real tool calls need kubeconfig |
| `@cap-js/mcp-server` | 45,514 | 2 | clean (probed) | started without SAP credentials |
| `dataforseo-mcp-server` | 10,658 | 4 | clean (probed) | started without API credentials |
| `mcp-hello-world` | 32,601 | 3 | clean (probed) | mid-size sample |
| `mcp-searxng` | 20,065 | 5 | clean (probed) | started without a SearXNG instance |
| `@ivotoby/openapi-mcp-server` | 12,398 | 2 | clean (probed) | needs a spec: with `OPENAPI_SPEC_PATH` pointed at a local OpenAPI file it handshakes; its optional `--transport http` binds `127.0.0.1` only, answers `initialize` without auth (loopback-scoped) and sends no wildcard CORS header |
| `tiny-http-mcp-server` | 12,088 | — | clean (probed, HTTP) | **fixed upstream**: 0.1.138 was uninstallable (dep alias to a 404 npm scope; [poe-code#805](https://github.com/poe-platform/poe-code/issues/805) closed as completed in 11 min). Re-tested 0.1.141 (2026-12-22 17:05): HTTP-only, `LISTEN 127.0.0.1:3000/mcp`, POST initialize → 200 SSE, foreign `Origin` → 403, non-loopback connection refused |
| `kubernetes-mcp-server` | 59,559 | — | needs credentials (not tested) | no handshake under bare `npx -y`; exits with `unable to create kubernetes target provider: no current-context is set and no contexts are defined in kubeconfig` — a real test needs a kubeconfig |
| `podman-mcp-server` | 6,732 | — | timeout (not tested) | no handshake under bare `npx -y`; needs a Podman runtime (CLI binary or socket), none installed here |
| `@mui/mcp` | 23,755 | 3 | clean (probed) | mid-size sample |
| `@apify/actors-mcp-server` | 28,515 | — | needs credentials (not tested) | exits with `APIFY_TOKEN is required but not set` before handshake |
| `@heroku/mcp-server` | 11,622 | 35 | clean (probed) | started without Heroku credentials |
| `@mapbox/mcp-server` | 7,246 | 39 | clean (probed) | started without a Mapbox token |
| `@browserstack/mcp-server` | 31,280 | 51 | clean (probed) | bare `npx -y` times out; with dummy `BROWSERSTACK_USERNAME` + `BROWSERSTACK_ACCESS_KEY` it handshakes (51 tools) |
| `@anyproto/anytype-mcp` | 42,419 | — | needs credentials (not tested) | prints `Can't connect to API. Please ensure Anytype is running and reachable.` before handshake |
| `argocd-mcp` | 10,197 | — | won't start (not tested) | requires an argument: `Not enough non-option arguments: got 0, need at least 1` |
| `tlaplus-mcp` | 66,873 | 3 | clean (probed) | mid-size sample |
| `@brave/brave-search-mcp-server` | 32,135 | — | needs credentials (not tested) | exits with `A brave API key is required via --brave-api-key, BRAVE_API_KEY, …` |
| `slack-mcp-server` | 68,649 | — | needs credentials (not tested) | exits with `Authentication required: Either SLACK_MCP_XOXP_TOKEN, SLACK_MCP_XOXB_TOKEN, or both …` |
| `mcps-logger` | 102,313 | — | won't start (not tested) | not an MCP server: prints `Receiving logs` and never answers `initialize` — it is a stdio log sink ("console.log for your stdio MCP server") |
| `next-devtools-mcp` | 257,099 | 4 | clean (probed) | Next.js devtools server; handshake needs no Next app |
| `@cnbcool/mcp-server` | 463,516 | 40 | clean (probed) | ships two bins — run it as `npx -y -p @cnbcool/mcp-server cnb-mcp-stdio`; bare `npx -y @cnbcool/mcp-server` finds no executable |
| `@coinbase/cds-mcp-server` | 21,705 | 2 | clean (probed) | started without Coinbase credentials |
| `@microsoft/clarity-mcp-server` | 20,918 | 30 | clean (probed) | started without a Clarity token |
| `@siemens/element-mcp` | 8,069 | 2 | clean (probed) | started without Siemens credentials |
| `lsp-mcp-server` | 8,265 | 29 | clean (probed) | stdio only |
| `chelaile-mcp-server` | 23,936 | 15 | clean (probed) | stdio only; bus-data calls need the network |
| `@openbnb/mcp-server-airbnb` | 8,587 | 2 | clean (probed) | stdio only (makes outbound web requests) |
| `@pandacss/mcp` | 284,314 | — | won't start (not tested) | **packaging break**: 2.8.0 (published 2026-12-21) depends on `@pandacss/compiler@2.8.0` → `@pandacss/config@2.8.0`, which is not on npm (latest is 2.7.0); 2.7.0 installs and starts — upstream issue [chakra-ui/panda#4186](https://github.com/chakra-ui/panda/issues/4186) |
| `@sentry/mcp-server` | 239,649 | — | needs credentials (not tested) | exits with `Not authenticated. Run 'npx -y @sentry/mcp-server auth login' first.` |
| `@storybook/mcp` | 3,338,872 | — | won't start (not tested) | no `bin` — it is a library package; `npx -y @storybook/mcp` → `could not determine executable to run` |
| `@voltagent/mcp-server` | 22,256 | — | won't start (not tested) | no `bin` — library package, same `could not determine executable to run` |
| `@softeria/ms-365-mcp-server` | 110,250 | 203 | clean (probed) | started without Microsoft credentials |
| `@sap-ux/fiori-mcp-server` | 92,949 | 9 | clean (probed) | started without SAP credentials |
| `@aikidosec/mcp` | 90,154 | 13 | clean (probed) | started without Aikido credentials |
| `mcp-proxy` (gateway) | 877,414 | 13 (wrapped) | not a finding (by design) | stdio→HTTP gateway: `--host` defaults to `::`, listens on all interfaces, answers `initialize` with no credential and sends `Access-Control-Allow-Origin: *`; README documents the host default and the optional `--apiKey`; measured evidence in `findings/gateway-mcp-proxy.transport.json` |
| `supergateway` (gateway) | 117,236 | 13 (wrapped) | not a finding (by design) | stdio→HTTP/SSE gateway: defaults to every interface (`*:8000`), answers `initialize` without auth; README says `--host 127.0.0.1` or `--apiKey`; measured evidence in `findings/gateway-supergateway.transport.json` |
| `@notionhq/notion-mcp-server` | 416,373 | 24 | clean (probed) | bare `npx -y` never handshakes (process stays alive); with `NOTION_API_TOKEN` set (a dummy value was enough) it handshakes |
| `@pandacss/mcp@2.7.0` | 284,314 | — | timeout (not tested) | the last installable version prints usage with `--help` but never answers `initialize` under bare `npx -y` |
| `@zereight/mcp-gitlab` | 271,298 | 40 | clean (probed) | bare `npx -y` times out; with `GITLAB_PERSONAL_ACCESS_TOKEN` + `GITLAB_API_URL` set (dummy values) it handshakes (v3.4.2) |
| `@azure/mcp` | 185,061 | 74 | clean (probed) | needs a subcommand: run `npx -y @azure/mcp server start`; started without Azure credentials |
| `@supabase/mcp-server-supabase` | 179,937 | 28 | clean (probed) | bare `npx -y` times out; starts with `--access-token <token> --project-ref <ref>` (dummy values were enough; v0.22.0); opens a port on startup, transport probe found nothing |
| `@azure-devops/mcp` | 146,549 | 44 | clean (probed) | needs an organization argument: run `npx -y @azure-devops/mcp <org>`; started without Azure DevOps credentials |
| `agentation-mcp` | 146,500 | 9 | not a finding (by design) | run it as `npx -y agentation-mcp server`; it opens HTTP on `*:4747` even though its README says loopback only, but non-loopback requests get `403 Remote access is disabled` and a foreign `Origin` gets 403 — a guard, not a missing default; measured evidence in `findings/agentation-mcp.transport.json` |
| `@vouchington/mcp-server` | 102,110 | — | won't start (not tested) | no `bin` — `could not determine executable to run` |
| `mcp-server-axiom` | 100,220 | — | needs credentials (not tested) | exits with `Axiom token must be provided via AXIOM_TOKEN environment variable` |
| `@ui5/mcp-server` | 74,253 | 10 | clean (probed) | needed more than the 40 s the first run waited; handshakes under bare `npx -y` |
| `@hubspot/mcp-server` | 65,489 | — | needs credentials (not tested) | exits with `HubSpot access token is required. Set PRIVATE_APP_ACCESS_TOKEN` |
| `chrome-devtools-mcp` | 3,710,601 | 38 | clean (probed) | started without a Chrome instance |
| `@xeroapi/xero-mcp-server` | 40,889 | 51 | clean (probed) | bare `npx -y` times out; with `XERO_CLIENT_ID` + `XERO_CLIENT_SECRET` set (dummy values) it handshakes |
| `@meshy-ai/meshy-mcp-server` | 28,789 | 29 | clean (probed) | started without a Meshy API key |
| `@zencoderai/slack-mcp-server` | 28,441 | 8 | clean (probed) | bare `npx -y` times out; with dummy `SLACK_BOT_TOKEN` + `SLACK_TEAM_ID` it handshakes (8 tools) |
| `@smartbear/mcp` | 25,820 | — | timeout (not tested) | no handshake within 55 s under bare `npx -y`, and still none within 60 s with dummy values for its product tokens (`BEARQ_API_TOKEN`, `BUGSNAG_AUTH_TOKEN`, …) — appears to need real product tokens |
| `@currents/mcp` | 25,360 | 44 | clean (probed) | bare `npx -y` times out; with `CURRENTS_API_KEY` + `CURRENTS_PROJECT_ID` set (dummy values) it handshakes (v2.8.0) |
| `@thirdstrandstudio/mcp-figma` | 24,734 | 31 | clean (probed) | bare `npx -y` times out; run it with `--figma-token <token>` (a dummy value was enough; v0.7.0) |
| `@benborla29/mcp-server-mysql` | 24,133 | — | timeout (not tested) | answered `initialize` but not `tools/list` within 55 s, bare or with dummy `MYSQL_*` settings |
| `@qase/mcp-server` | 11,614 | 59 | clean (probed) | started without Qase credentials |
| `@tsmztech/mcp-server-salesforce` | 8,678 | 15 | clean (probed) | started without Salesforce credentials |
| `@aventurevc/mcp-server` | 16,946 | — | needs credentials (not tested) | HTTP server by default: binds `127.0.0.1:3333` `/mcp`, requires `Authorization: Bearer <api key>` (401 otherwise), foreign `Origin` → 403; stdio handshake not answered |
| `@bitwarden/mcp-server` | 1,526 | 59 | clean (probed) | started without Bitwarden credentials |
| `touchdesigner-mcp-server` | 3,535 | 14 | clean (probed) | started without TouchDesigner running |
| `@doitintl/doit-mcp-server` | 3,500 | 311 | clean (probed) | started without DoiT credentials |
| `@tocharianou/mcp-server-kibana` | 3,369 | 17 | clean (probed) | started without a Kibana instance |
| `@transloadit/mcp-server` | 4,881 | 10 | clean (probed) | started without Transloadit credentials |
| `mcp-server-code-runner` | 2,568 | 1 | clean (probed) | started without any config |
| `@superblocksteam/mcp-server` | 2,165 | — | timeout (not tested) | no handshake within 35 s under bare `npx -y` |
| `@contextstream/mcp-server` | 7,187 | — | timeout (not tested) | its launcher tries to download the Rust server binary at startup (`could not download https://cs.contextstream.io/mcp/…/version.json`) and never handshakes |
| `@upstash/mcp-server` | 1,117 | — | needs credentials (not tested) | prints usage before handshake: needs `--email` + `--api-key` (or `UPSTASH_EMAIL` / `UPSTASH_API_KEY`) or `--box-api-key` |
| `@unthread-io/mcp-server` | 2,274 | — | won't start (not tested) | crashes at module load (Node loader stack on stderr), no handshake |
| `outline-mcp-server` | 5,033 | — | needs credentials (not tested) | HTTP by default: binds `127.0.0.1:6060` `/mcp`, answers a keyless POST with `API key required: Set OUTLINE_API_KEY environment variable or provide x-outline-api-key header`; stdio handshake not answered; loopback only, no CORS header |
| `@sap/mdk-mcp-server` | 7,138 | — | timeout (not tested) | no handshake within 35 s under bare `npx -y` |
| `@ory/mcp-server` | 15,168 | 54 | clean (probed) | stdio only |
| `@jpisnice/shadcn-ui-mcp-server` | 11,033 | 10 | clean (probed) | stdio only |
| `@abgov/adsp-sdk-mcp-server` | 4,880 | 15 | clean (probed) | stdio only |
| `@knorq/docx-mcp-server` | 3,846 | 27 | clean (probed) | stdio only |
| `actual-mcp-server` | 3,599 | 15 | clean (probed) | bare `npx -y` prints usage and waits; needs `--stdio` plus dummy `ACTUAL_SERVER_URL` / `ACTUAL_PASSWORD` / `ACTUAL_BUDGET_SYNC_ID`; clean with a 70 s timeout |
| `excalidraw-mcp-server` | 2,448 | 16 | clean (probed) | handshake slower than 35 s; clean at 70 s |
| `@configcat/mcp-server` | 2,313 | 96 | clean (probed) | stdio only |
| `infranodus-mcp-server` | 2,291 | 44 | clean (probed) | stdio only |
| `@octopusdeploy/mcp-server` | 2,096 | 30 | clean (probed) | fails fast without `OCTOPUS_SERVER_URL`; dummy `OCTOPUS_SERVER_URL` + `OCTOPUS_API_KEY` → 30 tools |
| `@apex-inc/mcp-server` | 1,892 | 12 | clean (probed) | stdio only |
| `mcp-server-scf` | 1,779 | 26 | clean (probed) | stdio only |
| `@mindstone/mcp-server-office` | 1,621 | — | timeout (not tested) | no handshake within 70 s under bare `npx -y` |
| `figma-mcp-server` | 1,456 | 55 | clean (probed) | exits without `FIGMA_API_KEY`; dummy key → 55 tools (handshake/tool surface only, no real API calls) |
| `@llmindset/hf-mcp-server` | 1,251 | 3 | not a finding (by design) | stdio mode also opens `*:3000` (local web UI) although it logs `localhost:3000`; a Host allowlist rejects any Host other than localhost/127.0.0.1 with 403 (`Host … is not allowed`), no ACAO, `POST /mcp` 404 — guarded, same class as `agentation-mcp`; `findings/hf-mcp.transport.json` |
| `accessflow-mcp-server` | 1,243 | 4 | clean (probed) | stdio only |
| `@agent-inspect/mcp-server` | 1,242 | 23 | clean (probed) | stdio only |
| `@flexprice/mcp-server` | 1,228 | — | timeout (not tested) | no handshake within 70 s under bare `npx -y` |
| `@remnux/mcp-server` | 1,468 | 19 | clean (probed) | stdio only |
| `@winor30/mcp-server-datadog` | 22,944 | 21 | clean (probed) | exits with `DATADOG_API_KEY and DATADOG_APP_KEY must be set`; dummy values → 21 tools (handshake/tool surface only) |
| `@iobroker/mcp-server` | 13,808 | — | won't start (not tested) | 1.13.0 ships no `bin`, so `npx -y` answers `could not determine executable to run` |
| `@phantom/mcp-server` | 11,844 | — | timeout (not tested) | no handshake within 35 s under bare `npx -y`; wraps the Phantom CLI and stays silent on stdout |
| `bailian-mcp-server` | 12,031 | — | timeout (not tested) | exits with `DASHSCOPE_API_KEY environment variable is required`; dummy key → still no handshake within 35 s; 0.0.4, its `bin` is still named `mcp-server-brave-search` and `author` reads "Anthropic, PBC" (built from the brave-search template), maintainer is an individual |
| `@shortcut/mcp` | 10,589 | 56 | clean (probed) | exits with `A Shortcut api token is required`; dummy `SHORTCUT_API_TOKEN` → 56 tools; its npm README now calls the repo historical and points to the hosted `mcp.shortcut.com/mcp` |
| `@contentful/mcp-server` | 10,604 | — | won't start (not tested) | **packaging break**: 1.24.15 → `@contentful/mcp-tools@0.12.71` → `contentful-export@^8.5.2`, which is not on npm (highest 8.x is 8.5.1; next line is 9.0.0) → `npx` fails with ETARGET; upstream issue [contentful/contentful-mcp-server#675](https://github.com/contentful/contentful-mcp-server/issues/675); `findings/contentful-install.txt` |
| `@nexus2520/bitbucket-mcp-server` | 8,797 | 20 | clean (probed) | exits without `BITBUCKET_USERNAME` + `BITBUCKET_APP_PASSWORD`/`BITBUCKET_TOKEN`; dummy values → 20 tools |
| `@esaio/esa-mcp-server` | 7,744 | 22 | clean (probed) | exits with `ESA_ACCESS_TOKEN environment variable is required`; dummy token → 22 tools |
| `@runpod/mcp-server` | 7,671 | 147 | clean (probed) | bare run prints usage; dummy `RUNPOD_API_KEY` → 147 tools |
| `@z_ai/mcp-server` | 7,315 | 8 | clean (probed) | exits with `Z_AI_API_KEY environment variable is required`; dummy key → 8 tools |
| `@sigmacomputing/slack-mcp-server` | 6,558 | — | timeout (not tested) | no handshake within 35 s under bare `npx -y` (`--help` prints stdio/HTTP usage; `AUTH_TOKEN` optional) |
| `@roychri/mcp-server-asana` | 5,926 | 41 | **finding (medium)** | exits with `Please set ASANA_ACCESS_TOKEN environment variable`; dummy token → 41 tools; `tools/call` for a tool that is not in `tools/list` returns a JSON-RPC **result** whose text is `{"error":"Unknown tool: …"}` with no `isError` instead of a `-32602` protocol error — a client that branches on `isError` reads it as success; upstream issue [roychri/mcp-server-asana#69](https://github.com/roychri/mcp-server-asana/issues/69); `findings/asana-mcp.check.json` |
| `@trackunit/serverside-mcp-tools` | 2,555 | — | won't start (not tested) | library for the Trackunit Iris App SDK (`defineMcpTools` / `createMcpToolsApp`); no `bin`, nothing to run via `npx` |
| `@tankpkg/mcp-server` | 2,478 | 17 | clean (probed) | stdio only |
| `@igniteui/mcp-server` | 1,924 | 7 | clean (probed) | stdio only |
| `@nexus2520/jira-mcp-server` | 1,917 | 6 | clean (probed) | exits without `JIRA_EMAIL` + `JIRA_API_TOKEN`; dummy values → 6 tools |
| `@memberjunction/ai-mcp-server` | 1,757 | — | timeout (not tested) | no handshake within 35 s under bare `npx -y` or `--list-tools` |
| `mcp-server-linear` | 1,698 | 24 | clean (probed) | stdio only |
| `bitrix24-tasks-mcp-server` | 1,225 | 49 | **finding (medium)** | `tools/call` for a tool that is not in `tools/list` returns a JSON-RPC **result** whose text is `{"success": false, "error": "Tool is not exposed by the active profile: …"}` with no `isError` instead of a `-32602` protocol error; npm metadata has no repository or homepage (maintainer `chrome-consulting`), so there is no public tracker to file against; `findings/bitrix24-tasks-mcp.check.json` |
| `@shopify/dev-mcp` | 90,914 | 5 | clean (probed) | bare `npx -y` timed out at 35 s; clean at a 75 s timeout (first-run install) — `shopify-dev-mcp` 1.19.8 |
| `@drawio/mcp` | 66,328 | 9 | clean (probed) | stdio only |
| `mcp-echo-server` | 36,377 | 1 | clean (probed) | stdio only — an echo server |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | — | timeout (not tested) | describes itself as StreamableHTTP; no stdio handshake within 35 s |
| `malicious-mcp-server` | 30,580 | 7 | clean (probed) | a purpose-built "malicious MCP server" for e2e tests (`e2e-purposes-malicious-server` 1.0.0); all behavioural probes passed |
| `@circleci/mcp-server-circleci` | 25,788 | 13 | clean (probed) | 0.21.0 (server reports 1.0.0); its stderr says the self-hosted server is **deprecated** (migrate to the hosted MCP server); clean, but unmaintained |
| `tavily-mcp` | 24,660 | 5 | clean (probed) | starts keyless (`no TAVILY_API_KEY set; running in keyless mode`) |
| `@browsermcp/mcp` | 21,542 | 1 | clean (probed) | stdio wrapper for a local Browser MCP daemon (port 9010); no new listening port seen during the probe |
| `@google-cloud/gcloud-mcp` | 18,385 | — | won't start (not tested) | exits with `gcloud executable not found`; needs the gcloud CLI |
| `backlog-mcp-server` | 18,172 | — | needs credentials (not tested) | exits with `Configure either BACKLOG_ORG_<NAME>_DOMAIN and BACKLOG_ORG_<NAME>_API_KEY …`; a dummy org is rejected (`does not match any configured organization`) |
| `@gongrzhe/server-gmail-autoauth-mcp` | 17,445 | — | needs credentials (not tested) | exits with `OAuth keys file not found` (needs `gcp-oauth.keys.json`) |
| `@magicuidesign/mcp` | 15,584 | 3 | clean (probed) | stdio only |
| `@transcend-io/mcp` | 14,905 | 133 | clean (probed) | stdio only |
| `qwen-vision-mcp-server` | 13,862 | 1 | clean (probed) | exits with `DASHSCOPE_API_KEY environment variable is required`; dummy key → 1 tool |
| `tiny-stdio-mcp-server` | 12,200 | — | won't start (not tested) | library: no `bin`, `npx -y` answers `could not determine executable to run` |
| `@primeuix/mcp` | 11,860 | — | won't start (not tested) | no `bin` field (library) |
| `@auth0/auth0-mcp-server` | 9,225 | — | timeout (not tested) | 0.1.0-beta.20; bin is `auth0-mcp`, a bare run prints usage; `auth0-mcp run` still no handshake within 45 s (needs `init` config) |
| `@dbx-app/mcp-server` | 9,212 | 4 | clean (probed) | stdio only |
| `@vizejs/musea-mcp-server` | 9,129 | 13 | clean (probed) | 0.0.1-alpha.11 |
| `@todoist/mcp` | 8,963 | — | timeout (not tested) | bin is `todoist-mcp`; `npx -y -p @todoist/mcp todoist-mcp` → `sh: todoist-mcp: not found`, no handshake |
| `@next-ai-drawio/mcp-server` | 8,853 | 16 | clean (probed) | stdio only |
| `@zapier/zapier-sdk-mcp` | 8,303 | — | won't start (not tested) | no `bin` field (SDK library) |
| `twelvelabs-mcp` | 8,063 | 24 | clean (probed) | ships two bins; bare `npx -y twelvelabs-mcp` dies with a `sh` syntax error on `dist/index.js`, `npx -y -p twelvelabs-mcp twelvelabs-mcp-stdio` → 24 tools |

## What the table says

- The reference implementations are genuinely clean — all of them passed every probe.
  We report that as loudly as a finding.
- The most-installed third-party servers are mostly **stdio-only and clean**: the blast radius
  of a stdio server is bounded by whoever already runs code on the box.
- The interesting failures are **transport-level**, not tool-level: the moment a server decides
  to listen on a socket, defaults matter more than any tool implementation (case 001).
- A server that is "wide open by design" (desktop-commander) is recorded as *not a finding*,
  not as a vulnerability. The distinction is the point.
- Not tested is its own bucket: **timeout**, **needs credentials**, **won't start** are never
  folded into `clean`.
- Gateways are their own category: `mcp-proxy` (877k/wk) and `supergateway` (117k/wk) wrap a
  stdio server and expose it over HTTP. Both default to **every interface with no inbound
  auth** (`mcp-proxy` also sends `Access-Control-Allow-Origin: *`). Both document the default
  and ship `--host 127.0.0.1` / `--apiKey`, so they are recorded as *not a finding (by design)* —
  but if you run either on a laptop, pass `--host 127.0.0.1`.
- Bare `npx -y` is a weak default: most of the untested bucket could not be handshaken in
  40–95 s because it needs a subcommand, an argument, or a token. Fifteen of them start cleanly
  once given the missing piece (`@azure/mcp server start` → 74 tools, `@azure-devops/mcp <org>`
  → 44, `@notionhq/notion-mcp-server` + `NOTION_API_TOKEN` → 24, `@zereight/mcp-gitlab` +
  `GITLAB_PERSONAL_ACCESS_TOKEN` → 40, `@supabase/mcp-server-supabase --access-token …
  --project-ref …` → 28, `@xeroapi/xero-mcp-server` + client id/secret → 51, `@currents/mcp` +
  `CURRENTS_API_KEY` → 44, `@thirdstrandstudio/mcp-figma --figma-token …` → 31,
  `@ivotoby/openapi-mcp-server` + `OPENAPI_SPEC_PATH` → 2, `@browserstack/mcp-server` + dummy
  credentials → 51, `@ui5/mcp-server` + a longer wait → 10, `@zencoderai/slack-mcp-server` +
  dummy `SLACK_BOT_TOKEN`/`SLACK_TEAM_ID` → 8, `qwen-vision-mcp-server` + dummy `DASHSCOPE_API_KEY` → 1, `twelvelabs-mcp` via its `twelvelabs-mcp-stdio` bin → 24, `@shopify/dev-mcp` + a 75 s timeout → 5); the rest (`mcp-server-axiom`,
  `@hubspot/mcp-server`, …) stay listed as untested, not as broken. A dummy token is enough
  for the handshake, so "clean" here covers the tool surface only.
- `agentation-mcp` shows the other side of the transport question: it binds `*:4747` while its
  README claims loopback only, but refuses non-loopback requests with 403 and rejects a foreign
  `Origin` — so it is *not a finding*. The difference from case 001 is the guard, not the default. Second sample of the same
  class: `@llmindset/hf-mcp-server` opens `*:3000` in stdio mode too, but its Host allowlist
  answers any Host other than localhost/127.0.0.1 with 403 (`findings/hf-mcp.transport.json`).
- Two servers break the same low-level contract: calling a tool name that is not in `tools/list`
  returns a normal JSON-RPC `result` with the error buried in the text and no `isError: true`,
  instead of a `-32602` protocol error — `@roychri/mcp-server-asana` (41 tools, 5,926/wk) and
  `bitrix24-tasks-mcp-server` (49 tools, 1,225/wk). A client that branches on `isError` (the
  documented signal) sees a successful call. Neither is dangerous; both are cheap to fix.
- Packaging breaks are findings too: `mongodb-mcp-server@3.6.0` has been uninstallable since
  2026-12-15 (issue #1794); `tiny-http-mcp-server@0.1.138` since 2026-12-14;
  `@pandacss/mcp@2.8.0` since 2026-12-21 (its `@pandacss/config@2.8.0` was never published).
  `@contentful/mcp-server@1.24.15` since 2026-12-22 (its `@contentful/mcp-tools@0.12.71` pins
  `contentful-export@^8.5.2`; the highest 8.x on npm is 8.5.1 — issue contentful/contentful-mcp-server#675).
  `tiny-http-mcp-server` was one of these and is **fixed**: 0.1.141 installs and serves
  loopback-only with an Origin guard after issue #805 (closed as completed within 11 minutes of filing).
- Three more packages ship no `bin` at all (`tiny-stdio-mcp-server`, `@primeuix/mcp`, `@zapier/zapier-sdk-mcp`) — SDK libraries on npm, so `npx -y` answers `could not determine executable to run`; recorded as won't start like `@iobroker/mcp-server`. `@circleci/mcp-server-circleci` (25,788/wk, 13 tools) passes every probe, but its own stderr announces the self-hosted server is deprecated in favour of the hosted MCP server — a maintenance fact, not a finding.

## Next

- (`tiny-http-mcp-server`: poe-platform/poe-code#805 **closed as completed**, re-tested 0.1.141 clean; `@pandacss/mcp@2.8.0`: chakra-ui/panda#4186; pdf-server fix PR: modelcontextprotocol/ext-apps#913; `@contentful/mcp-server@1.24.15`: contentful/contentful-mcp-server#675; `@roychri/mcp-server-asana`: roychri/mcp-server-asana#69.)
- Bring `mcp-server-sqlite` up under an `mcp` version it supports (or record it as archived).
- Audit `mongodb-mcp-server@3.5.0` with a throwaway local DSN.
- Extend the list to PyPI (pypistats) and to the 100 most-downloaded npm packages.
- Run the harness against more mid-size servers (5k–50k weekly downloads) and report findings
  upstream.
