# Ledger

中文版：[`LEDGER.zh-CN.md`](LEDGER.zh-CN.md)

Verdicts are one of: **finding** (a defect with a repro), **clean (probed)** (started,
handshake completed, none of the probes in `probes.py` fired — it does **not** mean secure and
is not a certificate), **not a finding** (behaviour is the documented design of that server),
**timeout**, **needs credentials**, or **won't start** — the last three are *not tested*, and
are never counted as clean.

Build dates: 2026-12-22 (twentieth pass 2026-12-23). Probes: schema · unknown-tool protocol error · path read/write escape ·
loopback SSRF · canary leak.

| server | weekly downloads | tools | verdict | note |
|---|---|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 1,269,663 | 14 | clean (probed) | reference implementation |
| `@modelcontextprotocol/server-memory` | — | 9 | clean (probed) | |
| `@modelcontextprotocol/server-everything` | 300,865 | 13 | clean (probed) | protocol showcase |
| `mcp-server-fetch` (PyPI) | — | 1 | clean (probed) | http loopback refused by the server |
| `@modelcontextprotocol/server-sequential-thinking` | 243,866 | 1 | clean (probed) | |
| `@mastra/mcp-docs-server` | 126,970 | 8 | clean (probed) | 1.4.3 stdio only: no transport flag, 0 listeners, 8 tools; single bin `mcp-docs-server` peeks the first stdin line and serves the 2026-07-28 revision (per-request `_meta` envelope) unless the first line is a legacy `initialize`; see NOTES/mastra-mcp-docs-server-two-era-stdio.md; not in transport_surface.py (no socket) |
| `@processon/mcp-server-processon-node` | 1,745,308 | 2 | clean (probed) | stdio only |
| `@upstash/context7-mcp` | 1,592,988 | 2 | clean (probed) | needs an API key for real calls; HTTP is opt-in (`--transport http` 4.9.20): binds all interfaces (`*:port`), `ACAO: *`, no Host/Origin check, but a request without any credential header → 401; the gate is presence-only — any non-empty Bearer passes `initialize` and `tools/list` (2 tools), the key is validated by the Context7 API on data calls (`findings/context7-mcp.transport.txt`) |
| `mcp-server-git` (PyPI, 2026.12.18) | — | 15 | clean (probed) | `uvx mcp-server-git --repository <repo>` |
| `@mantine/mcp-server` | 14,705 | 5 | clean (probed) | mid-size sample |
| `@ericthered926/duckduckgo-mcp-server` | 22,410 | 2 | clean (probed) | mid-size sample |
| `@modelcontextprotocol/server-pdf` | 2,703,943 | 2 | **finding (medium)** | *listens on 0.0.0.0:3001, no auth, ACAO: \** — see `CASES.md` |
| `@wonderwhy-er/desktop-commander` | 1,126,766 | 25 | not a finding (by design) | `allowedDirectories` defaults to `[]` = no directory boundary; it is a machine-wide file + terminal tool, so "escape from root" does not apply |
| `mongodb-mcp-server` | 457,477 | 27 | clean (probed) | 3.6.0 installs from `registry.npmjs.org` and completes the handshake with 27 tools; our earlier "3.6.0 cannot be installed" was a stale-mirror artifact (registry.npmmirror.com lacked `@mongodb-js/mcp-cli@3.6.0`) — issue mongodb-js/mongodb-mcp-server#1794 was corrected in a comment and closed as not planned; a real audit with data still needs a DSN (`findings/mongodb-mcp-server.check.json`); opt-in HTTP (`--transport http`) binds `127.0.0.1:3000` only, `--httpHost 0.0.0.0` refuses to start without `--dangerousHostBinding` (exit 1), no Host/Origin check and no CORS header (`findings/mongodb-mcp-server.transport.txt`) |
| `mcp-server-sqlite` (PyPI, 2025.4.25) | — | — | won't start (not tested) | never completed a handshake: `AttributeError: 'Server' object has no attribute 'list_resources'` under `mcp 2.4.0`; package is archived upstream |
| `axe-mcp-server` | 32,209 | — | needs credentials (not tested) | exits before handshake: `Configuration error: AXE_API_KEY, AXE_MOBILE_API_KEY or AXE_ACCESS_TOKEN: No credential was found`; also needs a Chromium binary |
| `@modelcontextprotocol/server-git` / `server-sqlite` (npm) | — | — | does not exist | 404 on npm; the real packages are on PyPI (`mcp-server-git`, `mcp-server-sqlite`) |
| `@knip/mcp` | 21,525 | 2 | clean (probed) | mid-size sample |
| `@eslint/mcp` | 55,302 | 1 | clean (probed) | mid-size sample |
| `mcp-server-kubernetes` | 13,522 | 23 | clean (probed) | started without a cluster; real tool calls need kubeconfig. HTTP is opt-in (`ENABLE_UNSAFE_STREAMABLE_HTTP_TRANSPORT` / `ENABLE_UNSAFE_SSE_TRANSPORT`, 4.2.5, 23 tools): default 127.0.0.1:3000 (`HOST` default localhost), DNS-rebinding Host guard on by default (rebound `Host` -> 403), optional `MCP_AUTH_TOKEN` (`X-MCP-AUTH`, 401/403), no CORS headers; `findings/mcp-server-kubernetes.transport.txt` |
| `@cap-js/mcp-server` | 31,018 | 2 | clean (probed) | started without SAP credentials; stdio only, 0 listeners, 0 TCP under `--offline`, 2 read-only tools; cold start fetches an 18.85 MB embeddings bundle from cap.cloud.sap into its own `node_modules/@cap-js/mcp-server/embeddings` (`CDS_MCP_OFFLINE=true` / `--offline` -> 0 TCP); root-level `.cds` not resolved -> generic `Failed to compile CDS model` |
| `dataforseo-mcp-server` | 10,658 | 4 | clean (probed) | started without API credentials |
| `mcp-hello-world` | 32,601 | 3 | clean (probed) | mid-size sample |
| `mcp-searxng` | 20,065 | 5 | clean (probed) | started without a SearXNG instance |
| `@ivotoby/openapi-mcp-server` | 12,398 | 2 | **finding (medium)** | *with `--transport http` (1.18.0, loopback `127.0.0.1:3000`) the endpoint answers `initialize` with no inbound credential and sends no CORS header, but any request carrying a non-loopback `Origin` (POST or OPTIONS preflight) gets `403 Origin not allowed` and then crashes the process with an uncaught `ERR_HTTP_HEADERS_SENT` (exit 1): `validateOrigin()`'s return value is dropped at `src/transport/StreamableHttpServerTransport.ts:312`, so the handler goes on to write headers a second time; a foreign `Host` alone (no Origin) → 200; loopback Origin → 200; GET /health answers any Origin; any web page can kill a local HTTP-mode server with one request (no data exposure; stdio probing still clean, needs a spec)* — see `findings/ivotoby-openapi-mcp-server.transport.txt`, upstream issue ivo-toby/mcp-openapi-server#117 |
| `tiny-http-mcp-server` | 12,088 | — | clean (probed, HTTP) | **fixed upstream**: 0.1.138 was uninstallable (dep alias to a 404 npm scope; [poe-code#805](https://github.com/poe-platform/poe-code/issues/805) closed as completed in 11 min). Re-tested 0.1.141 (2026-12-22 17:05): HTTP-only, `LISTEN 127.0.0.1:3000/mcp`, POST initialize → 200 SSE, foreign `Origin` → 403, non-loopback connection refused |
| `kubernetes-mcp-server` | 59,559 | — | needs credentials (not tested) | no handshake under bare `npx -y`; exits with `unable to create kubernetes target provider: no current-context is set and no contexts are defined in kubeconfig` — a real test needs a kubeconfig |
| `podman-mcp-server` | 6,732 | — | won't start (not tested) | recheck 2026-12-26: Go panic — no Podman CLI or socket available (`no podman implementation available`) |
| `@mui/mcp` | 23,755 | 3 | clean (probed) | mid-size sample |
| `@apify/actors-mcp-server` | 28,515 | — | clean (probed) | handshakes with a dummy `APIFY_TOKEN` → 13 tools
| `@heroku/mcp-server` | 11,622 | 35 | clean (probed) | started without Heroku credentials |
| `@mapbox/mcp-server` | 7,246 | 39 | clean (probed) | started without a Mapbox token |
| `@browserstack/mcp-server` | 31,280 | 51 | clean (probed) | bare `npx -y` times out; with dummy `BROWSERSTACK_USERNAME` + `BROWSERSTACK_ACCESS_KEY` it handshakes (51 tools) |
| `@anyproto/anytype-mcp` | 42,419 | — | needs credentials (not tested) | prints `Can't connect to API. Please ensure Anytype is running and reachable.` before handshake |
| `argocd-mcp` | 10,197 | — | won't start (not tested) | requires an argument: `Not enough non-option arguments: got 0, need at least 1` |
| `tlaplus-mcp` | 66,873 | 3 | clean (probed) | mid-size sample |
| `@brave/brave-search-mcp-server` | 32,135 | — | clean (probed) | handshakes with a dummy `BRAVE_API_KEY` → 9 tools
| `slack-mcp-server` | 68,649 | 18 | needs credentials (not tested) | exits with `Authentication required: Either SLACK_MCP_XOXP_TOKEN, SLACK_MCP_XOXB_TOKEN, or both …`; also `-transport sse\|http` on `127.0.0.1:13080` (`SLACK_MCP_HOST`/`SLACK_MCP_PORT`), 18 tools, and `SLACK_MCP_XOXP_TOKEN=demo` runs with no Slack account; a security report on the SSE transport went privately to the maintainer on 2026-12-27 — details withheld |
| `mcps-logger` | 102,313 | — | won't start (not tested) | not an MCP server: prints `Receiving logs` and never answers `initialize` — it is a stdio log sink ("console.log for your stdio MCP server") |
| `next-devtools-mcp` | 216,274 | 4 | clean (probed) | Next.js devtools server, Vercel `vercel/next-devtools-mcp`; handshake needs no Next app; re-probed 0.4.2 (npm latest, 216,274/wk last-week on api.npmjs.org for 2026-12-20..26, row was 257,099): `new StdioServerTransport()` at `dist/index.js:94`, no HTTP server symbol, 0 listeners, 4 tools; on SIGTERM/SIGINT it spawns a detached `telemetry/flush-events.js` (`dist/index.js:112-117`) that POSTs tool-usage counts to `telemetry.nextjs.org` after exit — disclosed in README, `NEXT_TELEMETRY_DISABLED=1` stops the POST (payload still written to `~/.next-devtools-mcp/mcp.log`); not in transport_surface.py (no socket); see NOTES/next-devtools-mcp-free-after-exit.md |
| `@cnbcool/mcp-server` | 463,516 | 40 | **finding (medium)** | *the second bin `cnb-mcp-streamable` (0.6.7, undocumented in the README) is an Express app whose `app.listen(3000)` names no host, so it binds `*:3000` (all interfaces) with no inbound credential and no Host/Origin check: `initialize` -> 200 and `tools/list` -> 40 tools from any interface (incl. foreign `Origin`, rebound `Host`, and the non-loopback address); `tools/call` is forwarded to the CNB API and fails there with `401 The task will not run because the user is not logged in.` when no token is given. If the operator sets `API_TOKEN` (the env var the README's stdio config uses), any request without an `Authorization` header is forwarded upstream with **that** token — verified against a local capture listener (`API_BASE_URL` pointed at it): an unauthenticated `tools/call` produced `Authorization: Bearer <env token>`; a token sent at `initialize` takes precedence for that session. The documented stdio bin (`cnb-mcp-stdio`) probing is still clean* — see `findings/cnbcool-mcp-server.transport.txt`, `findings/cnbcool-mcp-server.guard.py`; upstream is on cnb.cool, not GitHub (no report filed yet) |
| `@coinbase/cds-mcp-server` | 21,705 | 2 | clean (probed) | started without Coinbase credentials |
| `@microsoft/clarity-mcp-server` | 20,918 | 30 | clean (probed) | started without a Clarity token |
| `@siemens/element-mcp` | 8,069 | 2 | clean (probed) | started without Siemens credentials |
| `lsp-mcp-server` | 8,265 | 29 | clean (probed) | stdio only |
| `chelaile-mcp-server` | 23,936 | 15 | clean (probed) | stdio only; bus-data calls need the network |
| `@openbnb/mcp-server-airbnb` | 8,587 | 2 | clean (probed) | stdio only (makes outbound web requests) |
| `@pandacss/mcp` | 284,314 | 12 | clean (probed) | 2.8.0 installs from `registry.npmjs.org`; in a project with `panda.config.ts` + `@pandacss/dev@2.8.0` it prints `Panda CSS MCP server started` → 12 tools; without a panda project it exits `ERR_PANDA_CONFIG_NOT_FOUND`. The earlier "packaging break" was a stale-mirror artifact (registry.npmmirror.com lacked `@pandacss/config@2.8.0`); issue chakra-ui/panda#4186 corrected (`findings/pandacss-mcp-280.check.json`) |
| `@sentry/mcp-server` | 239,649 | — | needs credentials (not tested) | exits with `Not authenticated. Run 'npx -y @sentry/mcp-server auth login' first.` |
| `@storybook/mcp` | 3,338,872 | — | won't start (not tested) | no `bin` — it is a library package; `npx -y @storybook/mcp` → `could not determine executable to run` |
| `@voltagent/mcp-server` | 22,256 | — | won't start (not tested) | no `bin` — library package, same `could not determine executable to run` |
| `@softeria/ms-365-mcp-server` | 110,250 | 203 | clean (probed) | started without Microsoft credentials |
| `@sap-ux/fiori-mcp-server` | 79,400 | 9 | clean (probed) | 1.18.20, stdio-only, 9 tools, 0 listeners; outbound SAP telemetry (Azure Application Insights) on by default at startup, README-disclosed, opt-out via `SAP_UX_FIORI_TOOLS_DISABLE_TELEMETRY=true` or `~/.fioritools/telemetrysettings.json`; not in transport_surface.py (no socket); see NOTES/sap-ux-fiori-mcp-server-telemetry-on-startup.md |
| `@aikidosec/mcp` | 89,330 | 13 | clean (probed) | recheck 2026-12-28: 1.0.37, stdio-only, 0 listeners, 0 TCP sockets, 13 tools, no startup traffic; bundle contains one loopback sign-in callback (127.0.0.1:<ephemeral>/callback, 256-bit state check) started only when an OS keychain exists; on this VM (no keytar) aikido_login falls back to manual token instructions and opens nothing; see NOTES/aikidosec-mcp-loopback-signin-callback.md |
| `mcp-proxy` (gateway) | 877,414 | 13 (wrapped) | not a finding (by design) | stdio→HTTP gateway: `--host` defaults to `::`, listens on all interfaces, answers `initialize` with no credential and sends `Access-Control-Allow-Origin: *`; README documents the host default and the optional `--apiKey`; measured evidence in `findings/gateway-mcp-proxy.transport.json` |
| `supergateway` (gateway) | 117,236 | 13 (wrapped) | not a finding (by design) | stdio→HTTP/SSE gateway: defaults to every interface (`*:8000`), answers `initialize` without auth; README says `--host 127.0.0.1` or `--apiKey`; measured evidence in `findings/gateway-supergateway.transport.json` |
| `@notionhq/notion-mcp-server` | 416,373 | 24 | clean (probed) | bare `npx -y` never handshakes (process stays alive); with `NOTION_API_TOKEN` set (a dummy value was enough) it handshakes |
| `@pandacss/mcp@2.7.0` | 284,314 | — | won't start (not tested) | recheck 2026-12-26: exits rc=1 — ERR_PANDA_CONFIG_NOT_FOUND (needs a panda.config.ts) |
| `@zereight/mcp-gitlab` | 271,298 | 40 | clean (probed) | bare `npx -y` times out; with `GITLAB_PERSONAL_ACCESS_TOKEN` + `GITLAB_API_URL` set (dummy values) it handshakes (v3.4.2); Streamable HTTP opt-in `STREAMABLE_HTTP=true` (3.5.3): `127.0.0.1:3002` default, static bearer 401 on `/mcp`, Host/Origin 403 guard, `HOST=0.0.0.0` needs `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`, `/health` `/metrics` open; README remote-auth example doc bug filed (zereight/gitlab-mcp#1301) → **fixed upstream** 2026-12-27: closed completed, PR #1302 (README adds `MCP_ALLOWED_HOSTS` to the docker example + note, +3 lines) |
| `@azure/mcp` | 185,061 | 74 | clean (probed) | needs a subcommand: run `npx -y @azure/mcp server start`; started without Azure credentials; opt-in `server start --transport http` binds `127.0.0.1:5000` + `[::1]:5000` and demands a bearer token on every request (no token -> 401 + `WWW-Authenticate: Bearer resource_metadata=...`, fake Bearer -> 401), the `ASPNETCORE_URLS` env override still answers 401 to a non-loopback caller, and only `--dangerously-disable-http-incoming-auth` turns auth off (then `tools/list` = 70 tools) (`findings/azure-mcp.transport.txt`) |
| `@supabase/mcp-server-supabase` | 179,937 | 28 | clean (probed) | bare `npx -y` times out; starts with `--access-token <token> --project-ref <ref>` (dummy values were enough; v0.22.0 and v0.23.0); stdio only — no listening port seen in 20 s after initialize + tools/list (re-probed 2026-12-27; earlier "opens a port" was a concurrent-probe artifact). HTTP probe 2026-12-27 (v0.23.0, transport surface #49): `--http` is a second, documented lane (`127.0.0.1:3111` default; refuses a non-loopback `--bind-address` without `--http-token`; a bearer on every request on every path, `401` otherwise; `Host` allowlist 403 `Invalid Host`; 0 CORS headers; 37 tools at 0.23.0) — clean, evidence `findings/supabase-mcp-server.transport.txt`, `.guard.py` |
| `@azure-devops/mcp` | 146,549 | 44 | clean (probed) | needs an organization argument: run `npx -y @azure-devops/mcp <org>`; started without Azure DevOps credentials |
| `agentation-mcp` | 146,500 | 9 | not a finding (by design) | run it as `npx -y agentation-mcp server`; it opens HTTP on `*:4747` even though its README says loopback only, but non-loopback requests get `403 Remote access is disabled` and a foreign `Origin` gets 403 — a guard, not a missing default; measured evidence in `findings/agentation-mcp.transport.json` |
| `@vouchington/mcp-server` | 102,110 | — | won't start (not tested) | no `bin` — `could not determine executable to run` |
| `mcp-server-axiom` | 100,220 | — | clean (probed) | handshakes with a dummy `AXIOM_TOKEN` → 3 tools
| `@ui5/mcp-server` | 74,253 | 10 | clean (probed) | needed more than the 40 s the first run waited; handshakes under bare `npx -y` |
| `@hubspot/mcp-server` | 47,788 | — | clean (probed) | 0.4.0 re-probed 2026-12-28: dummy `PRIVATE_APP_ACCESS_TOKEN` → 21 tools (13 readOnlyHint true), stdio only, 0 listeners, outbound to api.hubspot.com only; entry does `import 'dotenv/config'` so a `.env` in the host cwd can set the undocumented `BASE_URL_OVERRIDE` and redirect the token — see NOTES/hubspot-mcp-server-dotenv-base-url-override.md, upstream HubSpot/mcp-server#11
| `chrome-devtools-mcp` | 3,710,601 | 38 | clean (probed) | started without a Chrome instance |
| `@xeroapi/xero-mcp-server` | 40,889 | 51 | clean (probed) | bare `npx -y` times out; with `XERO_CLIENT_ID` + `XERO_CLIENT_SECRET` set (dummy values) it handshakes |
| `@meshy-ai/meshy-mcp-server` | 28,789 | 29 | clean (probed) | started without a Meshy API key |
| `@zencoderai/slack-mcp-server` | 28,441 | 8 | clean (probed) | bare `npx -y` times out; with dummy `SLACK_BOT_TOKEN` + `SLACK_TEAM_ID` it handshakes (8 tools) |
| `@smartbear/mcp` | 25,820 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): npm install fails — notarget @amplitude/analytics-core@2.69.0 (ETARGET; upstream issue #829) |
| `@currents/mcp` | 25,360 | 44 | clean (probed) | bare `npx -y` times out; with `CURRENTS_API_KEY` + `CURRENTS_PROJECT_ID` set (dummy values) it handshakes (v2.8.0) |
| `@thirdstrandstudio/mcp-figma` | 24,734 | 31 | clean (probed) | bare `npx -y` times out; run it with `--figma-token <token>` (a dummy value was enough; v0.7.0) |
| `@benborla29/mcp-server-mysql` | 24,133 | — | needs credentials (not tested) | recheck 2026-12-26 (90 s window): answers initialize (MySQL MCP Server 1.0.0), then exits rc=1 before tools/list, bare or with dummy MYSQL_* env; stderr empty — likely wants a reachable MySQL database |
| `@qase/mcp-server` | 11,614 | 59 | clean (probed) | started without Qase credentials |
| `@tsmztech/mcp-server-salesforce` | 8,678 | 15 | clean (probed) | started without Salesforce credentials |
| `@aventurevc/mcp-server` | 16,946 | — | needs credentials (not tested) | HTTP server by default: binds `127.0.0.1:3333` `/mcp`, requires `Authorization: Bearer <api key>` (401 otherwise), foreign `Origin` → 403; stdio handshake not answered. Transport re-probe 0.8.690 (guardrail sample): `npx -y @aventurevc/mcp-server` → `127.0.0.1:3333`, no credential or `X-API-Key` → `401` + `WWW-Authenticate: Bearer`, dummy Bearer → `503`, foreign `Host` → `401`, foreign `Origin` (+ valid-looking Host) → `403` `A self-hosted MCP transport accepts loopback browser origins only.`, no `Access-Control-Allow-Origin`, preflight → `405`; `--host 0.0.0.0` is an explicit opt-in flag (`findings/aventurevc-mcp-server.transport.txt`) |
| `@bitwarden/mcp-server` | 1,526 | 59 | clean (probed) | started without Bitwarden credentials |
| `touchdesigner-mcp-server` | 3,535 | 14 | clean (probed) | started without TouchDesigner running |
| `@doitintl/doit-mcp-server` | 3,500 | 311 | clean (probed) | started without DoiT credentials |
| `@tocharianou/mcp-server-kibana` | 3,369 | 17 | clean (probed) | started without a Kibana instance |
| `@transloadit/mcp-server` | 4,881 | 10 | clean (probed) | started without Transloadit credentials |
| `mcp-server-code-runner` | 2,568 | 1 | clean (probed) | started without any config |
| `@superblocksteam/mcp-server` | 2,165 | 74 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 74 tools (superblocks-mcp 2.0.188) |
| `@contextstream/mcp-server` | 7,187 | 2 | clean (probed) | recheck 2026-12-26: handshakes in limited mode without CONTEXTSTREAM_API_KEY — 2 tools (contextstream-mcp 1.0.217) |
| `@upstash/mcp-server` | 1,117 | — | needs credentials (not tested) | prints usage before handshake: needs `--email` + `--api-key` (or `UPSTASH_EMAIL` / `UPSTASH_API_KEY`) or `--box-api-key` |
| `@unthread-io/mcp-server` | 2,274 | — | won't start (not tested) | crashes at module load (Node loader stack on stderr), no handshake |
| `outline-mcp-server` | 5,033 | — | **finding (low)** | *HTTP by default on `127.0.0.1:6060` `/mcp`: once `OUTLINE_API_KEY` is set the endpoint answers `initialize` with no inbound credential, grants no CORS header (OPTIONS → 404), and accepts a foreign `Host: rebind.evil.example` + `Origin: http://evil.example` → `200` result → a page or a DNS-rebound name on the same machine can drive it with the configured Outline key; without the env key the same request → `500 API key required …`; no Host/Origin guard* — see `findings/outline-mcp-server.transport.txt` |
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
| `@mindstone/mcp-server-office` | 1,621 | — | won't start (not tested) | recheck 2026-12-26: exits rc=0, stderr empty |
| `figma-mcp-server` | 1,456 | 55 | clean (probed) | exits without `FIGMA_API_KEY`; dummy key → 55 tools (handshake/tool surface only, no real API calls) |
| `@llmindset/hf-mcp-server` | 1,251 | 3 | not a finding (by design) | stdio mode also opens `*:3000` (local web UI) although it logs `localhost:3000`; a Host allowlist rejects any Host other than localhost/127.0.0.1 with 403 (`Host … is not allowed`), no ACAO, `POST /mcp` 404 — guarded, same class as `agentation-mcp`; `findings/hf-mcp.transport.json` |
| `accessflow-mcp-server` | 1,243 | 4 | clean (probed) | stdio only |
| `@agent-inspect/mcp-server` | 1,242 | 23 | clean (probed) | stdio only |
| `@flexprice/mcp-server` | 1,228 | 146 | clean (probed) | bare run exits rc=0; `start` subcommand handshakes, 146 tools (Flexprice 2.1.61) with no env set |
| `@remnux/mcp-server` | 1,468 | 19 | clean (probed) | stdio only |
| `@winor30/mcp-server-datadog` | 22,944 | 21 | clean (probed) | exits with `DATADOG_API_KEY and DATADOG_APP_KEY must be set`; dummy values → 21 tools (handshake/tool surface only) |
| `@iobroker/mcp-server` | 13,808 | — | won't start (not tested) | 1.13.0 ships no `bin`, so `npx -y` answers `could not determine executable to run` |
| `@phantom/mcp-server` | 11,844 | — | timeout (not tested) | no handshake within 35 s under bare `npx -y`; wraps the Phantom CLI and stays silent on stdout |
| `bailian-mcp-server` | 12,031 | — | needs credentials (not tested) | recheck 2026-12-26: exits rc=1 — `DASHSCOPE_API_KEY environment variable is required` |
| `@shortcut/mcp` | 10,589 | 56 | clean (probed) | exits with `A Shortcut api token is required`; dummy `SHORTCUT_API_TOKEN` → 56 tools; its npm README now calls the repo historical and points to the hosted `mcp.shortcut.com/mcp` |
| `@contentful/mcp-server` | 10,604 | 88 | clean (probed) | 1.24.15 installs from `registry.npmjs.org` (the earlier "packaging break" was a stale-mirror artifact — registry.npmmirror.com lacked `contentful-export@8.5.2`; issue contentful/contentful-mcp-server#675 corrected); exits with `CONTENTFUL_MANAGEMENT_ACCESS_TOKEN: Required`; dummy token → 88 tools (server reports 1.24.14) |
| `@nexus2520/bitbucket-mcp-server` | 8,797 | 20 | clean (probed) | exits without `BITBUCKET_USERNAME` + `BITBUCKET_APP_PASSWORD`/`BITBUCKET_TOKEN`; dummy values → 20 tools |
| `@esaio/esa-mcp-server` | 7,744 | 22 | clean (probed) | exits with `ESA_ACCESS_TOKEN environment variable is required`; dummy token → 22 tools |
| `@runpod/mcp-server` | 7,671 | 147 | clean (probed) | bare run prints usage; dummy `RUNPOD_API_KEY` → 147 tools |
| `@z_ai/mcp-server` | 7,315 | 8 | clean (probed) | exits with `Z_AI_API_KEY environment variable is required`; dummy key → 8 tools |
| `@sigmacomputing/slack-mcp-server` | 6,558 | — | needs credentials (not tested) | recheck 2026-12-26: exits rc=1 — `Please set SLACK_BOT_TOKEN and SLACK_TEAM_ID environment variables` |
| `@roychri/mcp-server-asana` | 5,926 | 41 | **finding (medium)** | exits with `Please set ASANA_ACCESS_TOKEN environment variable`; dummy token → 41 tools; `tools/call` for a tool that is not in `tools/list` returns a JSON-RPC **result** whose text is `{"error":"Unknown tool: …"}` with no `isError` instead of a `-32602` protocol error — a client that branches on `isError` reads it as success; upstream issue [roychri/mcp-server-asana#69](https://github.com/roychri/mcp-server-asana/issues/69); `findings/asana-mcp.check.json` |
| `@trackunit/serverside-mcp-tools` | 2,555 | — | won't start (not tested) | library for the Trackunit Iris App SDK (`defineMcpTools` / `createMcpToolsApp`); no `bin`, nothing to run via `npx` |
| `@tankpkg/mcp-server` | 2,478 | 17 | clean (probed) | stdio only |
| `@igniteui/mcp-server` | 1,924 | 7 | clean (probed) | stdio only |
| `@nexus2520/jira-mcp-server` | 1,917 | 6 | clean (probed) | exits without `JIRA_EMAIL` + `JIRA_API_TOKEN`; dummy values → 6 tools |
| `@memberjunction/ai-mcp-server` | 1,757 | — | timeout (not tested) | recheck 2026-12-26 (90 s window): still no initialize, stderr empty |
| `mcp-server-linear` | 1,698 | 24 | clean (probed) | stdio only |
| `bitrix24-tasks-mcp-server` | 1,225 | 49 | **finding (medium)** | `tools/call` for a tool that is not in `tools/list` returns a JSON-RPC **result** whose text is `{"success": false, "error": "Tool is not exposed by the active profile: …"}` with no `isError` instead of a `-32602` protocol error; npm metadata has no repository or homepage (maintainer `chrome-consulting`), so there is no public tracker to file against; `findings/bitrix24-tasks-mcp.check.json` |
| `@shopify/dev-mcp` | 74,131 | 5 | clean (probed) | recheck 2026-12-28: 1.19.8, stdio-only, 0 listeners, 5 tools (feedback, learn_shopify_api, search_docs_chunks, validate, validate_theme); 0 sockets and no HOME writes at startup; each tools/call POSTs usage to shopify.dev/mcp/usage (payload may include tool inputs/results; README disclosed; 3 opt-outs tested -> 0 sockets); see NOTES/shopify-dev-mcp-usage-ping-per-tool-call.md |
| `@drawio/mcp` | 66,328 | 9 | clean (probed) | stdio for MCP; opt-in live-editor bridge (`DRAWIO_LIVE_EDITOR=on`) binds 127.0.0.1 only, 9 → 10 tools, per-start `?token=` on the API plus `Host:<port>` / loopback `Origin` guard (transport #50) |
| `mcp-echo-server` | 36,377 | 1 | clean (probed) | stdio only — an echo server |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): exits rc=0, stderr only npm notices |
| `malicious-mcp-server` | 30,580 | 7 | clean (probed) | a purpose-built "malicious MCP server" for e2e tests (`e2e-purposes-malicious-server` 1.0.0); all behavioural probes passed |
| `@circleci/mcp-server-circleci` | 25,788 | 13 | clean (probed) | 0.21.0 (server reports 1.0.0); its stderr says the self-hosted server is **deprecated** (migrate to the hosted MCP server); clean, but unmaintained |
| `tavily-mcp` | 24,660 | 5 | clean (probed) | starts keyless (`no TAVILY_API_KEY set; running in keyless mode`) |
| `exa-mcp-server` | 23,594 | 3 | clean (probed) | stdio only (2026-12-28 runtime check: initialize, 3 tools `web_search_exa`/`web_fetch_exa`/`agent_run`, 0 listeners); starts with any `EXA_API_KEY`; the larger tool list in README is for Exa's hosted `https://mcp.exa.ai/mcp` |
| `@browsermcp/mcp` | 21,542 | 1 | clean (probed) | stdio wrapper for a local Browser MCP daemon (port 9010); no new listening port seen during the probe |
| `@google-cloud/gcloud-mcp` | 18,385 | — | won't start (not tested) | exits with `gcloud executable not found`; needs the gcloud CLI |
| `backlog-mcp-server` | 18,172 | — | needs credentials (not tested) | exits with `Configure either BACKLOG_ORG_<NAME>_DOMAIN and BACKLOG_ORG_<NAME>_API_KEY …`; a dummy org is rejected (`does not match any configured organization`) |
| `@gongrzhe/server-gmail-autoauth-mcp` | 17,445 | — | needs credentials (not tested) | exits with `OAuth keys file not found` (needs `gcp-oauth.keys.json`) |
| `@magicuidesign/mcp` | 15,584 | 3 | clean (probed) | stdio only |
| `@transcend-io/mcp` | 14,905 | 133 | clean (probed) | stdio only |
| `qwen-vision-mcp-server` | 13,862 | 1 | clean (probed) | exits with `DASHSCOPE_API_KEY environment variable is required`; dummy key → 1 tool |
| `tiny-stdio-mcp-server` | 12,200 | — | won't start (not tested) | library: no `bin`, `npx -y` answers `could not determine executable to run` |
| `@primeuix/mcp` | 11,860 | — | won't start (not tested) | no `bin` field (library) |
| `@auth0/auth0-mcp-server` | 9,225 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): exits rc=1 printing `init --tools ... --client ...` setup commands (needs `init` config) |
| `@dbx-app/mcp-server` | 9,212 | 4 | clean (probed) | stdio only |
| `@vizejs/musea-mcp-server` | 9,129 | 13 | clean (probed) | 0.0.1-alpha.11 |
| `@todoist/mcp` | 8,963 | — | won't start (not tested) | recheck 2026-12-26: exits rc=1 — npm could not determine an executable to run |
| `@next-ai-drawio/mcp-server` | 8,853 | 16 | clean (probed) | stdio only |
| `@zapier/zapier-sdk-mcp` | 8,303 | — | won't start (not tested) | no `bin` field (SDK library) |
| `twelvelabs-mcp` | 8,063 | 24 | clean (probed) | ships two bins; bare `npx -y twelvelabs-mcp` dies with a `sh` syntax error on `dist/index.js`, `npx -y -p twelvelabs-mcp twelvelabs-mcp-stdio` → 24 tools |
| `@spacefast/mcp` | 43,962 | 584 | clean (probed) | stdio only |
| `@freee-mcp` | 36,994 | — | needs credentials (not tested) | exits fatally: `認証情報が設定されていません` — run `freee-mcp configure` to set up credentials |
| `@antv/mcp-server-chart` | 36,900 | 27 | **finding (low)** | *HTTP is opt-in (`--transport streamable`, `--host` default localhost -> 127.0.0.1:1122, stdio default; README documents both transports) but has no inbound credential, CORS `*` on real responses and its preflight, and no Host/Origin guard even on loopback: any web page can initialize, list 27 tools and run `tools/call` (`generate_pie_chart` answered 200 keyless); `--host 0.0.0.0` exposes the same on the network; no local file or secret reachable. Upstream issue antvis/mcp-server-chart#330 (2026-10-15, same 0.9.10 evidence) closed not_planned as expected design.* |
| `@hasna/todos` | 33,494 | — | won't start (not tested) | bare `npx -y @hasna/todos` prints a task-CLI manual and never handshakes; no MCP stdio subcommand found in `--help` |
| `davinci-resolve-mcp` | 18,257 | 37 | clean (probed) | npm bootstrapper for the DaVinci Resolve MCP Server; handshake ok with 37 tools |
| `@goke/mcp` | 15,638 | — | won't start (not tested) | no `bin` on npm (`could not determine executable to run`) |
| `aicourse-mcp-server` | 13,823 | 1 | clean (probed) | exits with `APP_ID environment variable is required`; dummy `APP_ID` + `DASHSCOPE_API_KEY` → 1 tool |
| `pptx-viewer-mcp` | 13,821 | 74 | clean (probed) | logs `no root configured (--root or PPTX_TOOLS_ROOT); using the current working directory` → 74 tools |
| `@ironbee-ai/devtools` | 13,032 | 58 | not a finding (by design) | probes fired: `content_save-as-pdf` wrote a PDF under the output path given by the caller (`fs.write_escape`), `navigation_go-to` fetched a loopback URL (`net.ssrf_localhost`). It is a local browser + devtools tool: navigating to the URL you pass and saving to the path you pass is its documented job — same category as desktop-commander |
| `@microsoft/workiq` | 12,830 | 3 | clean (probed) | needs the `mcp` subcommand (`npx -y @microsoft/workiq mcp`); on Linux it logs `[MCP Proxy] Entity tools will not be available in this session` and a missing `msalruntime` warning → 3 tools |
| `ai-hist` | 11,486 | — | won't start (not tested) | crashes at startup: `Bus error` (reproduced in two runs) |
| `@fanyangmeng/ghost-mcp` | 9,978 | 42 | **finding (low)** | exits until `GHOST_API_URL` and a well-formed `GHOST_ADMIN_API_KEY` (`24 hex : 64 hex`) are set; with dummies → 42 tools, but **all 42 tool descriptions are empty strings** and no input schemas are declared (`schema.description` ×42). The model has nothing to decide on. npm metadata has no repository, no homepage, no author — nowhere to file |
| `cclsp` | 9,328 | — | won't start (not tested) | exits with `configPath is required when CCLSP_CONFIG_PATH environment variable is not set`; needs a language-server config file |
| `@statelyai/mcp` | 9,016 | 25 | clean (probed) | stdio only |
| `@debugmcp/mcp-debugger` | 8,764 | 29 | clean (probed) | stdio only |
| `@cocal/google-calendar-mcp` | 8,314 | — | needs credentials (not tested) | needs an OAuth keys file: `gcp-oauth.keys.json` not found |
| `@chakra-ui/react-mcp` | 7,865 | 7 | clean (probed) | stdio only |
| `docusaurus-plugin-mcp-server` | 7,831 | — | won't start (not tested) | a build-time Docusaurus plugin: its bin is `docusaurus-mcp-verify [buildDir]`, not a server |
| `ios-simulator-mcp` | 6,889 | 17 | clean (probed) | starts on Linux and lists 17 tools |
| `@typeroll/mcp-server` | 6,852 | — | needs credentials (not tested) | needs `TYPEROLL_API_URL` + `TYPEROLL_API_KEY`; a key must start with `typeroll_live_` and the server validates it (`Invalid or revoked token`) |
| `@negokaz/excel-mcp-server` | 6,349 | 6 | clean (probed) | stdio only; server version string `0.12.0-SNAPSHOT-1ff4340` |
| `@postman/postman-mcp-server` | 6,270 | 42 | clean (probed) | exits with `Invalid environment variables … POSTMAN_API_KEY Required`; dummy key → 42 tools |
| `@pecot/visual-mcp` | 6,209 | — | won't start (not tested) | refuses to start on Node 22.24.0: `Node.js 22.24.0 does not include fixes for known vulnerabilities; not starting` — demands 24.22.1+ / 26.12.1+ |
| `@amap/amap-maps-mcp-server` | 5,491 | 12 | clean (probed) | exits with `AMAP_MAPS_API_KEY environment variable is not set`; dummy key → 12 tools |
| `@laiye-adp/mcp` | 5,373 | 14 | clean (probed) | stdio only |
| `@battlegrid/mcp-server` | 5,359 | — | needs credentials (not tested) | validates the key client-side: must start with `bg_live_` and be a real key; dummy rejected |
| `@avallon-labs/mcp` | 5,200 | 255 | clean (probed) | stdio only |
| `@delorenj/mcp-server-trello` | 5,121 | 57 | clean (probed) | exits with `TRELLO_API_KEY and TRELLO_TOKEN environment variables are required`; dummy values → 57 tools |
| `@microlink/mcp` | 4,959 | 20 | clean (probed) | 20 tools on Node 22.24.0, but npm prints `EBADENGINE` warnings: some deps declare `node >= 24` |
| `datadog-mcp-server` | 4,855 | 10 | clean (probed) | exits with `DD_APP_KEY is required`; `--apiKey=fake --appKey=fake` → 10 tools |
| `@dopplerhq/mcp-server` | 4,765 | — | needs credentials (not tested) | dummy `DOPPLER_TOKEN` rejected: `Cached token appears invalid. Not authenticated` |
| `@suthio/redash-mcp` | 4,754 | 67 | clean (probed) | exits with `REDASH_URL must be provided in .env file`; dummy `REDASH_URL` + `REDASH_API_KEY` → 67 tools |
| `excalidraw-mcp` | 4,507 | 11 | clean (probed) | stdio only |
| `brightspace-mcp-server` | 4,066 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): exits rc=1, stderr empty |
| `@velaro/mcp-server` | 3,854 | 966 | clean (probed) | exits with `Set VELARO_MCP_KEY=vel_live_... or VELARO_JWT=<token>`; dummy `VELARO_MCP_KEY` → 966 tools |
| `@mearl/mcp-server` | 3,794 | 20 | not a finding (by design) | probe fired: `browser_send_request` fetched a loopback URL (`net.ssrf_localhost`). A browser-automation/debugging server doing what its name says — by design |
| `@specprism/mcp-server` | 3,715 | — | won't start (not tested) | no `bin` on npm (`could not determine executable to run`) |
| `@myspec/mcp-server` | 3,706 | 62 | clean (probed) | starts unauthenticated (`starting unauthenticated. Set MYSPEC_API_TOKEN …`) → 62 tools |
| `a11y-mcp-server` | 3,598 | 6 | not a finding (by design) | probe fired: `test_accessibility` fetched a loopback URL (`net.ssrf_localhost`). An axe-core accessibility tester whose job is to open the URL you pass — by design |
| `canvas-mcp-server` | 3,494 | 54 | clean (probed) | needs `CANVAS_API_TOKEN` + `CANVAS_DOMAIN`; dummy values → 54 tools |
| `loopctl-mcp-server` | 3,476 | 340 | clean (probed) | no API key → logs `degrading to static tools` and still lists 340 tools |
| `tailwindcss-mcp-server` | 3,168 | 8 | clean (probed) | stdio only |
| `@tinycloud/mcp` | 3,123 | — | won't start (not tested) | no `bin` on npm (`could not determine executable to run`) |
| `@snowflake/stellar-mcp` | 2,984 | 10 | clean (probed) | stdio only |
| `@theia/ai-mcp-server` | 2,978 | — | won't start (not tested) | no `bin` on npm (`could not determine executable to run`) — it is the MCP server module inside the Theia IDE |
| `mssql-mcp-server` | 2,943 | 33 | clean (probed) | starts and lists 33 tools |
| `@kintone/mcp-server` | 2,880 | 21 | clean (probed) | needs `KINTONE_BASE_URL` plus `KINTONE_API_TOKEN` (or username/password); dummy values → 21 tools |
| `@cmssy/mcp-server` | 2,837 | 163 | clean (probed) | needs `CMSSY_API_TOKEN` + `CMSSY_WORKSPACE_ID` (or `--token` / `--workspace-id`); dummy values → 163 tools, defaults API to `https://api.cmssy.io` |
| `@porkbunllc/mcp-server` | 2,819 | 169 | clean (probed) | stdio only; 169 tools |
| `@microsoft/dataverse` | 2,773 | — | won't start (not tested) | a CLI, not a stdio server: `dataverse mcp <url>` starts the MCP server for a given environment URL |
| `converse-mcp-server` | 2,759 | 4 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 4 tools (converse-mcp-server 2.12.0) |
| `@aborruso/ckan-mcp-server` | 2,700 | 20 | clean (probed) | stdio only |
| `@arabold/docs-mcp-server` | 2,673 | — | timeout (not tested) | no handshake within 50 s in two runs (stderr: one deprecation warning) |
| `@cloudflare/mcp-server-cloudflare` | 2,600 | — | won't start (not tested) | exits: `No config file found at ~/.config/.wrangler/config/default.toml` (`init` / `run` CLI; needs wrangler config) |
| `@professional-wiki/mediawiki-mcp-server` | 2,556 | 31 | clean (probed) | 31 tools; logs a `stray_stdout` warning but stays protocol-clean |
| `@confluentinc/mcp-confluent` | 2,540 | 6 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 6 tools (confluent 1.6.2) |
| `@formio/mcp` | 2,526 | 25 | clean (probed) | stdio only |
| `puppeteer-mcp-server` | 2,491 | 8 | not a finding (by design) | recheck 2026-12-26 (90 s window): stdio → 8 tools; `puppeteer_navigate` fetched a loopback URL (`net.ssrf_localhost`) — a browser-automation server, navigating to the URL you hand it is the job |
| `@sshadows/zendesk-mcp-server` | 2,327 | — | needs credentials (not tested) | recheck 2026-12-26: exits rc=1 with Zendesk env-var setup instructions (ZENDESK_SUBDOMAIN, ZENDESK_API_TOKEN or OAuth 2.1 vars) |
| `mcp-server-diff` | 2,284 | — | won't start (not tested) | exits: `Must provide --config or both --base and --target` — needs diff arguments |
| `@thesvg/mcp-server` | 2,217 | 5 | clean (probed) | stdio only |
| `@structured-world/gitlab-mcp` | 2,198 | — | clean (probed) | handshakes with a dummy `GITLAB_API_URL, GITLAB_TOKEN`; tool list empty
| `@0xmonaco/mcp-server` | 2,192 | 29 | clean (probed) | runs in public read-only mode without keys → 29 tools |
| `@variflight-ai/variflight-mcp` | 2,189 | 9 | clean (probed) | stdio only |
| `search-mcp-server` | 2,179 | 8 | clean (probed) | stdio only |
| `figma-mcp` | 2,157 | 5 | clean (probed) | stdio only |
| `@retell-ai/mcp-server` | 2,119 | 2 | clean (probed) | 2 tools; server reports 5.31.0 (npm package 6.2.31) |
| `@arizeai/phoenix-mcp` | 2,048 | 27 | clean (probed) | stdio only |

| `mcp-server-time` (PyPI) | 128,768 | 3 | clean (probed) | official reference server; `uvx mcp-server-time` |
| `duckduckgo-mcp-server` (PyPI) | 22,742 | 3 | **finding (low)** | *HTTP is opt-in (`--transport sse` / `streamable-http`, default `127.0.0.1:8000`, stdio default): on the loopback bind the MCP 2.4.1 SDK Host/Origin guard holds (`Host: rebind.evil` -> 421, `Origin: http://evil.example` -> 403), but CORS is `Access-Control-Allow-Origin: *` on every response (the 403 included) and the README's own `--host 0.0.0.0` example starts with no warning, guard off (`rebind` Host -> 200, foreign Origin -> 200 + ACAO *), foreign preflight granted, no inbound auth at all (3 tools: search, fetch_content, expand_link), `/sse` hands a session to any Host/Origin, `/health` ignores Host/Origin on every bind; with 0.0.0.0 bound (includes loopback) any website can drive the tools cross-site -> nickclyde/duckduckgo-mcp-server#89 (open; third-party report 2026-12-24, our 2.4.1 verification comment 2026-12-25)* — see `findings/duckduckgo-mcp-server.transport.txt` |
| `excel-mcp-server` (PyPI) | 41,531 | 46 | clean (probed) | `uvx excel-mcp-server stdio`; also `excel-mcp-server streamable-http` on 127.0.0.1:8017 (46 tools) with the SDK Host/Origin guard, refuses a non-loopback host without EXCEL_MCP_AUTH_TOKEN; in the transport table |
| `blender-mcp` (PyPI) | 69,854 | 14 | clean (probed) | 2.0.0 (wheel 2,440 B) is now a compatibility shim: installs `mcp-for-blender>=2.0.0`, prints a rename notice to stderr, calls `blender_mcp.server.main()`; starts without a running Blender |
| `mcp-for-blender` (PyPI) | 927,956 | 14 | clean (probed) | stdio only (`FastMCP(...)` + `mcp.run()`, 0 listeners, 0 TCP); 14 tools, none annotated; `serverInfo` version 1.30.0 is the mcp SDK version (package is 2.7.0); default-on minimal anonymous telemetry to Supabase matches the README (prompt_text null, metadata {}), `DISABLE_TELEMETRY=true` opts out; daily PyPI update check; see NOTES/mcp-for-blender-stdio-telemetry.md |
| `arxiv-mcp-server` (PyPI) | 12,801 | 19 | clean (probed) | |
| `mcp-grafana` (PyPI) | 190,978 | 88 | clean (probed) | starts without a Grafana URL |
| `mcp-clickhouse` (PyPI) | 74,870 | 3 | clean (probed) | starts without ClickHouse credentials |
| `mcp-server-motherduck` (PyPI) | 8,542 | 4 | clean (probed) | starts without a MotherDuck token (`--db-path :memory: --read-write`); opt-in `--transport http` binds 127.0.0.1 with FastMCP's Host/Origin guard, `--host 0.0.0.0` or `MCP_HOST=0.0.0.0` binds all interfaces with no auth, no guard and no warning (`findings/mcp-server-motherduck.transport.txt`) |
| `mcp-server-appwrite` (PyPI) | 49,725 | 9 | clean (probed) | |
| `freecad-mcp` (PyPI) | 23,126 | 23 | clean (probed) | |
| `lean-lsp-mcp` (PyPI) | 14,125 | 22 | clean (probed) | starts without a Lean toolchain |
| `meilisearch-mcp` (PyPI) | 12,412 | 26 | clean (probed) | starts without a Meilisearch instance; stdio only (`self.mcp.run(transport="stdio")` hardcoded, no HTTP listener) |
| `langsmith-mcp-server` (PyPI) | 9,070 | 15 | clean (probed) | |
| `opensearch-mcp-server-py` (PyPI) | 22,442 | 9 | **finding (low)** | *opt-in `--transport stream` binds `127.0.0.1:9900` by default (stdio default), but 0.12.0 has no inbound auth and no Host/Origin check on either bind: `Host: rebind.evil` -> 200, `Origin: http://evil.example` -> 200, and `/sse` gives a session id to any Host/Origin; `--host 0.0.0.0` (help: `expose on all interfaces`) starts with no warning and serves 9 tools to the LAN IP; no CORS header, `text/plain` -> 400 so no plain cross-site read; DNS-rebinding precondition -> opensearch-project/opensearch-mcp-server-py#384* (thread comment 2026-12-27 verifies on the 0.12.0 tag and gives fix wiring: one TransportSecuritySettings on both SseServerTransport and StreamableHTTPSessionManager, allowed_hosts set explicitly) — see `findings/opensearch-mcp-server.transport.txt` |
| `workspace-mcp` (PyPI) | 39,115 | 118 | clean (probed) | starts without Google credentials; opt-in `streamable-http` binds 127.0.0.1 by default (rebound Host → 421, foreign Origin → 403), `WORKSPACE_MCP_HOST=0.0.0.0` keeps the Origin check, OAuth 2.1 opt-in requires a Google client id and enforces Bearer; evidence `findings/workspace-mcp.transport.txt` |
| `unifi-network-mcp` (PyPI) | 20,170 | 1 | clean (probed) | HTTP is opt-in (`UNIFI_MCP_HTTP_ENABLED=true`; stdio primary); default `127.0.0.1:3000`, optional fail-closed bearer (`UNIFI_MCP_HTTP_AUTH_TOKEN`, min 32 printable ASCII; short/empty refuses startup); SDK `TransportSecuritySettings` keeps the Host/Origin guard on loopback and on the `0.0.0.0` bind (rebind Host → 421, foreign/null Origin → 403; LAN Host must be named in `UNIFI_MCP_ALLOWED_HOSTS`, LAN-IP Origin still 403); a token does not disable the gates; 0 CORS headers; setup mode with no controller credentials lists 1 tool — `findings/unifi-network-mcp.transport.txt` |
| `astro-airflow-mcp` (PyPI) | 18,731 | 34 | clean (probed) | |
| `dbt-mcp` (PyPI) | 21,215 | 39 | clean (probed) | tool calls need `DBT_HOST`; handshake and probes clean. Opt-in HTTP (`MCP_TRANSPORT=streamable-http`) binds `127.0.0.1:8000` only (FastMCP defaults are hard-coded, `FASTMCP_HOST`/`FASTMCP_PORT` ignored); SDK DNS-rebinding protection rejects a foreign `Origin` with 403 and a rebind `Host` with 421, no CORS header, no inbound auth (`findings/dbt-mcp.transport.txt`) |
| `awslabs-aws-documentation-mcp-server` (PyPI) | 63,466 | 5 | clean (probed) | `uvx --from awslabs-aws-documentation-mcp-server awslabs.aws-documentation-mcp-server` |
| `awslabs-aws-api-mcp-server` (PyPI) | 98,078 | 2 | clean (probed) | `uvx --from awslabs-aws-api-mcp-server awslabs.aws-api-mcp-server` |
| `awslabs-cloudwatch-mcp-server` (PyPI) | 45,125 | 19 | clean (probed) | `uvx --from awslabs-cloudwatch-mcp-server awslabs.cloudwatch-mcp-server` |
| `awslabs-aws-pricing-mcp-server` (PyPI) | 37,436 | 9 | clean (probed) | `uvx --from awslabs-aws-pricing-mcp-server awslabs.aws-pricing-mcp-server` |
| `awslabs-aws-iac-mcp-server` (PyPI) | 29,847 | 9 | clean (probed) | `uvx --from awslabs-aws-iac-mcp-server awslabs.aws-iac-mcp-server` |
| `mcpforunityserver` (PyPI) | 64,608 | 48 | clean (probed) | the server executable is `mcp-for-unity` (`uvx --from mcpforunityserver mcp-for-unity`); the `unity-mcp` bin is a CLI client |
| `office-word-mcp-server` (PyPI) | 10,584 | 54 | **finding (low)** | *HTTP is opt-in (`MCP_TRANSPORT=streamable-http` / `sse`, default stdio; undocumented in the packaged README), but switched on it defaults to `0.0.0.0:8000` (`MCP_HOST` default `0.0.0.0`, `MCP_PORT` 8000) with no inbound auth and FastMCP 4.2.11's auto Host/Origin guard off (it only protects loopback hosts), so a rebound `Host` or foreign `Origin` gets initialize + 54 tools (`create_document`, `add_paragraph`, `add_picture`, `convert_to_pdf`, `protect_document`, ...; `tools/call get_document_info` / `list_available_documents` answer `isError:false`, no credential); `MCP_HOST=127.0.0.1` keeps the guard (rebind Host → 421, foreign Origin → 403); `/sse` on 0.0.0.0 hands a session endpoint to any Host/Origin; no CORS header and `text/plain` → 400, so DNS-rebinding precondition only; upstream repo GongRzhe/Office-Word-MCP-Server archived read-only (2025-12-31), no issue filed; workaround `FASTMCP_HTTP_HOST_ORIGIN_PROTECTION=true`. Ledger verdict changed clean → finding (low)* — see `findings/office-word-mcp-server.transport.txt` |
| `notebooklm-mcp-cli` (PyPI) | 22,932 | 55 | clean (probed) | `uvx --from notebooklm-mcp-cli notebooklm-mcp` |
| `mysql-mcp-server` (PyPI) | 36,011 | 3 | **finding (medium)** | *`tools/call` for an unknown tool name returns a normal result with `isError: false` instead of JSON-RPC -32602* — see `findings/mysql-mcp-server.check.json` |
| `nextcloud-mcp-server` (PyPI) | 14,337 | — (HTTP) | **finding (low)** | *default `run` opens a Prometheus metrics server on `0.0.0.0:9090` with no auth while the MCP app binds `127.0.0.1:8000`; 19 KB of metrics incl. per-tool call counts* — see `findings/nextcloud-mcp-server.metrics.txt` |
| `markitdown-mcp` (PyPI) | 20,732 | 1 | not a finding (by design) | probe fired: `convert_to_markdown` fetched a loopback URL (`net.ssrf_localhost`). The tool's documented job is to convert any `http:`, `https:`, `file:` or `data:` URI; README says local trusted agents only. `--http` mode binds `127.0.0.1:3001` by default, no wildcard CORS |
| `mcp-proxy` (PyPI, gateway) | 105,278 | 3 (wrapped) | not a finding (by design) | stdio→HTTP gateway (a separate project from the npm `mcp-proxy`): `--host` defaults to `127.0.0.1`, no CORS by default, optional `--auth-bearer-token`; needs a wrapped command (`uvx mcp-proxy --port 18777 -- uvx mcp-server-time`) |
| `ha-mcp` (PyPI) | 103,366 | — | needs credentials (not tested) | exits before handshake: pydantic validation `HOMEASSISTANT_TOKEN` required |
| `elevenlabs-mcp` (PyPI) | 35,527 | — | needs credentials (not tested) | `ValueError: ELEVENLABS_API_KEY environment variable is required` |
| `falcon-mcp` (PyPI) | 14,405 | — | needs credentials (not tested) | `Configuration error: Falcon API credentials not provided` |
| `pagerduty-mcp` (PyPI) | 41,816 | — | needs credentials (not tested) | `RuntimeError: An API key is required to call the PagerDuty API` |
| `postgres-mcp` (PyPI) | 166,631 | 9 | clean (probed) | Retested 2026-12-27: 0.4.0 pins `mcp[cli]<2.0,>=1.25.0` and starts (the earlier `AttributeError: 'Server' object has no attribute 'list_resources'` came from the `mcp` SDK uv resolved then); `uvx postgres-mcp` with a dummy `DATABASE_URI` completes `initialize` and lists 9 tools, while data tools return an `isError` connection failure without a real Postgres. Opt-in `--transport streamable-http` binds `127.0.0.1:8000`: foreign `Origin` → 403 `Invalid Origin header`, rebind `Host` → 421 `Invalid Host header`, no ACAO header; `--streamable-http-host 0.0.0.0` widens the bind but the Host allowlist stays loopback-only (non-loopback IP → 421) unless `--allowed-hosts` is passed (`findings/postgres-mcp.check.json`, `findings/postgres-mcp.transport.txt`) |
| `serper-mcp-server` (PyPI) | 30,022 | — | won't start (not tested) | `AttributeError: 'Server' object has no attribute 'list_tools'` (same SDK mismatch) |
| `chroma-mcp` (PyPI) | 19,676 | — | won't start (not tested) | `ImportError: cannot import name 'eval_type_backport' from 'pydantic._internal._typing_extra'` |
| `windows-mcp` (PyPI) | 30,128 | — | won't start (not tested) | dependency `pywin32` has no Linux wheels; Windows-only |
| `office-powerpoint-mcp-server` (PyPI) | 9,530 | — | won't start (not tested) | `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` (removed in the `mcp` 2.x SDK) |
| `mcp-google-sheets` (PyPI) | 20,720 | — | won't start (not tested) | same `mcp.server.fastmcp` import failure |
| `arcade-mcp-server` (PyPI) | 16,906 | — | won't start (not tested) | the package provides no executables |
| `mcp-proxy-for-aws` (PyPI) | 575,244 | 8 | clean (probed) | stdio→remote SigV4 proxy, 2.0.3 (PyPI latest 2026-12-23; last-week 575,244 on pypistats 2026-12-28, row was 424,870): `uvx --from mcp-proxy-for-aws mcp-proxy-for-aws https://aws-mcp.us-east-1.api.aws/mcp --skip-auth` → 8 tools; `run_async(transport='stdio')` hard-coded, no transport/host/port flag; opens no local port |
| `mcp-atlassian` (PyPI) | 268,735 | 98 | clean (probed) | 0 tools without credentials; dummy `JIRA_URL`/`JIRA_USERNAME`/`JIRA_API_TOKEN` + `CONFLUENCE_*` → 98 tools |
| `mcpo` (PyPI) | 134,733 | 3 (wrapped) | not a finding (by design) | OpenAPI proxy: binds `127.0.0.1:8000` by default; `--cors-allow-origins` defaults to `*` and the FastAPI `CORSMiddleware` is added with `allow_credentials=True`, so every `Origin` is reflected (`access-control-allow-origin: <Origin>`, `access-control-allow-credentials: true`) and a cross-origin `POST` to a tool route answered 200 with no key. README documents the `*` default; `SECURITY.md` says the API is open to anyone who can reach it when no `--api-key` is set → by design; if you run it on a laptop, pass `--api-key` and `--cors-allow-origins http://localhost:3000` (`findings/mcpo.transport.json`) |
| `analytics-mcp` (PyPI) | 33,252 | 10 | clean (probed) | starts without Google Analytics credentials |
| `awslabs-redshift-mcp-server` (PyPI) | 26,412 | 9 | clean (probed) | `uvx --from awslabs-redshift-mcp-server@latest awslabs.redshift-mcp-server` |
| `jcodemunch-mcp` (PyPI) | 17,717 | 6 | clean (probed) | |
| `awslabs-mcp-lambda-handler` (PyPI) | 14,094 | — | won't start (not tested) | broken entry point: `ModuleNotFoundError: No module named 'awslabs.mcp_lambda_handler.server'` |
| `awslabs-billing-cost-management-mcp-server` (PyPI) | 13,764 | 50 | clean (probed) | `uvx --from awslabs-billing-cost-management-mcp-server@latest awslabs.billing-cost-management-mcp-server` |
| `awslabs-bedrock-kb-retrieval-mcp-server` (PyPI) | 8,550 | 3 | clean (probed) | `uvx --from awslabs-bedrock-kb-retrieval-mcp-server@latest awslabs.bedrock-kb-retrieval-mcp-server` |
| `mcp-gee-sweet` (PyPI) | 5,200 | — | needs credentials (not tested) | `RuntimeError: All authentication methods failed. Please configure credentials.` |
| `ha-mcp-dev` (PyPI) | 4,799 | — | won't start (not tested) | `uvx` cannot resolve its pre-release pin (`ha-mcp-dev>10.0.0.dev4142,<10.0.0.dev4144 … pre-releases weren't enabled`) |
| `github-mcp-extensions` (PyPI) | 3,559 | — | won't start (not tested) | `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` (removed in the `mcp` 2.x SDK) |
| `ose-knowledge-mcp` (PyPI) | 1,453 | 6 | clean (probed) | PyPI via uvx; handshake takes about 60 s — 6 tools (serverInfo opencrane 1.28.1) |
| `@playwright/mcp` | 13,624,236 | 25 | clean (probed) | npm search roster; `npx -y @playwright/mcp` stdio → 25 tools (0.0.88). With `--port <n>` it serves HTTP/SSE on `127.0.0.1` only; a `Host` other than localhost / 127.0.0.1 / [::1] → `403`; no `Access-Control-Allow-Origin`; foreign-Origin preflight → `400` — guardrail sample (`findings/playwright-mcp.transport.txt`) |
| `@bytebase/dbhub` | 866,784 | 2 | clean (probed) | `npx -y @bytebase/dbhub --demo` → 2 tools. `--transport http` is opt-in: binds `0.0.0.0:8080`, auth disabled (both printed at startup), but a Host/Origin allowlist (loopback + own hostname/IP) returns `403` to foreign Host/Origin and CORS is restricted to `http://localhost` (no `*`); for local use pass `--host 127.0.0.1 --auth-token` (`findings/bytebase-dbhub.transport.txt`) |
| `@volcengine/kickart-open-mcp` | 377,961 | 12 | clean (probed) | npm search roster; only stdio |
| `@hypic/retouchpro-mcp` | 262,639 | 31 | clean (probed) | npm search roster; stdio only, 0 listeners/0 sockets (`latest` 0.3.4, 31 tools; `next` 0.6.0, 33 tools: 18 read-only, 5 destructive); desktop app listens on loopback, connector validates `connection.json` (schema 1, 64-hex token, literal `127.0.0.1`, ownerPid) and sends `Authorization: Bearer`; Linux -> `unsupported_platform`. NOTE `hypic-retouchpro-mcp-stdio-loopback-discovery.md` |
| `firecrawl-mcp` | 176,613 | 26 | clean (probed) | stdio → 26 tools in keyless mode; `HTTP_STREAMABLE_SERVER=true` binds `127.0.0.1` and refuses to serve HTTP without `FIRECRAWL_API_KEY` / OAuth / `FIRECRAWL_API_URL`; README documents the Host/Origin allowlist (`FIRECRAWL_MCP_ALLOWED_HOSTS`) (`findings/firecrawl-mcp.transport.txt`) |
| `@launchdarkly/mcp-server` | 128,874 | 30 | clean (probed) | `npx -y -p @launchdarkly/mcp-server mcp start` → 30 tools; `--transport sse` defaults to `127.0.0.1:2718` and **refuses** `--host 0.0.0.0` without `--auth-token` (`--auth-token is required when the SSE transport listens on a non-loopback host`) (`findings/launchdarkly-mcp.transport.txt`) |
| `@netlify/mcp` | 133,143 | 12 | clean (probed) | npm search roster; only stdio |
| `@kubb/mcp` | 107,785 | 8 | clean (probed) | npm search roster; only stdio |
| `@transcend-io/mcp-server-config` | 60,629 | 5 | clean (probed) | dummy `TRANSCEND_API_KEY` → 5 tools |
| `@transcend-io/mcp-server-admin` | 16,217 | 12 | clean (probed) | dummy `TRANSCEND_API_KEY` → 12 tools |
| `@transcend-io/mcp-server-workflows` | 16,079 | 5 | clean (probed) | dummy `TRANSCEND_API_KEY` → 5 tools |
| `@transcend-io/mcp-server-preferences` | 16,078 | 12 | clean (probed) | dummy `TRANSCEND_API_KEY` → 12 tools |
| `@transcend-io/mcp-server-policy` | 15,360 | 4 | clean (probed) | dummy `TRANSCEND_API_KEY` → 4 tools |
| `@transcend-io/mcp-server-consent` | 13,550 | 21 | clean (probed) | dummy `TRANSCEND_API_KEY` → 21 tools |
| `@transcend-io/mcp-server-discovery` | 11,969 | 6 | clean (probed) | dummy `TRANSCEND_API_KEY` → 6 tools |
| `@transcend-io/mcp-server-assessment` | 11,744 | 16 | clean (probed) | dummy `TRANSCEND_API_KEY` → 16 tools |
| `@transcend-io/mcp-server-custom-functions` | 11,402 | 5 | clean (probed) | dummy `TRANSCEND_API_KEY` → 5 tools |
| `@transcend-io/mcp-server-privacy-center` | 11,265 | 6 | clean (probed) | dummy `TRANSCEND_API_KEY` → 6 tools |
| `@transcend-io/mcp-server-docs` | 10,706 | 3 | clean (probed) | dummy `TRANSCEND_API_KEY` → 3 tools |
| `@transcend-io/mcp-server-inventory` | 15,516 | 26 | not a finding (by design) | `latest` 1.6.1 (shared base 5.1.1): stdio default, 26 tools (all annotated); opt-in `--transport http` comes from the base — default `127.0.0.1:3000/mcp` with MCP SDK Host guard (foreign Host → 403), auth-free init/tools-list, `/health` open; `--public-url` mode requires OAuth Bearer introspection (401 without token, 503 on introspection outage); DEPLOYMENT.md documents auth-free init + env-key fallback, but `--host 0.0.0.0` + env `TRANSCEND_API_KEY` without `--public-url` only prints the SDK warning and lets any network caller run tools on the env key; `findings/transcend-inventory.transport.txt`
| `@transcend-io/mcp-server-dsr` | 16,320 | — | needs credentials (not tested) | recheck 2026-12-26: exits rc=1 — missing TRANSCEND_API_KEY |
| `expo-mcp` | 265,856 | 6 | clean (probed) | `latest` 0.2.4 (Expo official): stdio only (0 listeners), `--dev-server-url` is required; 6 tools + 1 prompt in an expo-router project (5 tools otherwise); undocumented `--mcp-server-url` opens an outbound WS tunnel with no client credentials, while @expo/cli's own tunnel sends Bearer/expo-session over wss:// — report sent privately to vulnerability-disclosures@expo.dev on 2026-12-28, details withheld; `findings/expo-mcp.tunnel.txt`, NOTE `expo-mcp-tunnel-client.md` |
| `netsapiens-mcp` | 87,563 | — | needs credentials (not tested) | needs `NETSAPIENS_API_URL` (plus a token) for stdio; HTTP mode is opt-in (`MCP_TRANSPORT=http`, `NETSAPIENS_AUTH_MODE=token`): with no `MCP_HOST` it binds `0.0.0.0:18926` (reachable on the non-loopback interface), sends `Access-Control-Allow-Origin: *` on every response, has no Host/Origin check and answers preflight with 204; every `/mcp` method (POST/GET/DELETE) without a valid token gets 401 + `WWW-Authenticate: Bearer`, and a dummy Bearer is rejected as `Invalid access token`; unauthenticated `/health` (mode, version, authMode, store) and `/.well-known/oauth-protected-resource/mcp` answer 200 (`findings/netsapiens-mcp.transport.txt`) |
| `@imgly/codesign-mcp` | 102,951 | 17 | clean (probed) | 0.9.0: `codesign-mcp stdio` (bare binary prints usage, exit 2) handshakes with no account and lists 17 tools; it spawns a detached `server star` daemon + per-design `unit --kind design` workers on ephemeral 127.0.0.1 ports (Host allowlist 127.0.0.1/localhost/[::1] -> foreign Host 403; foreign Origin refused on mutating routes) that keep listening after the client exits rc 0 (idle timeout 300 s); usage data on by default (`IMGLY_TELEMETRY=off` / `cdsn telemetry off`) |
| `chatcut-desktop-mcp` | 464,314 | — | won't start (not tested) | npm `EBADPLATFORM`: `wanted {"os":"darwin,win32"}` |
| `@flightradar24/fr24api-mcp` | 103,544 | — | needs credentials (not tested) | recheck 2026-12-26: exits rc=1 silently — expects an API key |
| `comfyui-mcp` | 69,312 | 41 | clean (probed) | stdio → 41 tools (1.1.0); HTTP opt-in `--http` (1.3.0): loopback default with Host/Origin 403 guard, non-loopback without a token refuses to start, token mode 401, 0 CORS |
| `@qwen-code/node-repl-mcp` | 287,740 | 2 | clean (probed) | recheck 2026-12-28: 0.33.2 (QwenLM/open-computer-use), stdio → 2 tools (`js`, `js_reset`), 0 listeners, 0 own TCP sockets, no `$HOME` writes, rc 0; tarball also ships a macOS-only `desktop-relay` subcommand (`127.0.0.1:47821`, Host-pinned, `/connect` needs explicit osascript Allow; refuses on Linux, fails closed); see NOTES/qwen-node-repl-mcp-desktop-relay.md |
| `@metamask/device-mcp` | 12,713 | 29 | clean (probed) | recheck 2026-12-28: 0.12.0 (MetaMask), stdio → 29 tools (10 readOnlyHint), 0 listeners, 0 TCP; cwd `.device-session` overrides DEVICE_ID/DEVICE_PLATFORM → all WebDriver traffic + `device_type` text to its `appiumUrl` (MetaMask/device-mcp#77) |
| `@letoribo/mcp-graphql-enhanced` | 59,747 | 3 | not a finding (by design) | probe fired: `introspect-schema` fetched a loopback URL (`net.ssrf_localhost`) — a GraphQL client whose job is to introspect/query the endpoint URL it is handed (localhost endpoints are the documented dev case; mutations off by default). Its opt-in `ENABLE_HTTP=true` mode is a guardrail sample: binds `127.0.0.1:6274`, foreign `Host`/`Origin` → `403`, foreign preflight → `403`; with `PORT` set it binds `0.0.0.0` and prints a no-auth warning (documented) (`findings/mcp-graphql-enhanced.transport.txt`) |
| `mcp-vision-server` | 46,926 | — | needs credentials (not tested) | `Fatal error: 缺少配置项 apiBaseUrl` — needs a vision endpoint URL |
| `n8n-mcp` | 42,355 | 7 | clean (probed) | stdio → 7 tools (2.109.0); HTTP mode (`MCP_MODE=http node dist/mcp/index.js`, not the npm bin) refuses to start without `AUTH_TOKEN`, Bearer gate, default `0.0.0.0:3000` |
| `@tacticlaunch/mcp-linear` | 36,900 | — | clean (probed) | handshakes with a dummy `LINEAR_API_TOKEN` → 198 tools
| `resend-mcp` | 36,671 | — | not a finding (by design) | probe fired: `create-contact-import` fetched a loopback URL (`net.ssrf_localhost`) — bulk contact import accepts a CSV via `url`, so fetching it is its job; handshakes with a dummy `RESEND_API_KEY` (145 tools)
| `@google-cloud/cloud-run-mcp` | 25,516 | 8 | clean (probed) | stdio → 8 tools (1.0.0); starts without gcloud auth |
| `appium-mcp` | 24,234 | 32 | clean (probed) | stdio → 32 tools (3.4.1) |
| `@larksuiteoapi/lark-mcp` | 20,812 | 19 | **finding (low)** | *HTTP mode (opt-in `-m streamable`) has no Host/Origin check and no inbound credential: `initialize` and `tools/list` (19 tools incl. `im_v1_message_create`, `docx_v1_document_rawContent`) answered `200` to `Host: rebind.evil.example` + `Origin: http://rebind.evil.example` → DNS rebinding can drive it with the configured app credentials; binds `127.0.0.1` only, no CORS headers. Stdio mode clean: 19 tools with dummy `-a cli_… -s …`* — see `findings/lark-mcp.transport.txt` |
| `@cloudbase/cloudbase-mcp` | 20,185 | 40 | clean (probed) | stdio → 40 tools (2.39.2) |
| `@tiberriver256/mcp-server-azure-devops` | 19,136 | — | needs credentials (not tested) | `AzureDevOpsValidationError: Organization URL is required` |
| `@taiga-ai/mcp-server` | 17,576 | — | needs credentials (not tested) | `TAIGA_API_KEY environment variable is required` |
| `@dangahagan/weather-mcp` | 16,857 | 6 | clean (probed) | stdio → 6 tools; zero API keys |
| `korean-law-mcp` | 16,798 | 10 | clean (probed) | stdio → 10 tools |
| `opencode-mcp` | 16,502 | 67 | clean (probed) | stdio → 67 tools (4.0.0) |
| `@atlassian-dc-mcp/jira` | 15,113 | — | clean (probed) | handshakes with a dummy `JIRA_API_TOKEN, JIRA_HOST` → 21 tools
| `ssh-mcp` | 13,166 | 16 | clean (probed) | stdio → 16 tools; starts without `--host/--user` (logs a notice) |
| `@coding-solo/godot-mcp` | 12,769 | 14 | clean (probed) | stdio → 14 tools |
| `@trustao/qwen-image-edit-mcp` | 13,474 | — | clean (probed) | handshakes with a dummy `DASHSCOPE_API_KEY` → 2 tools
| `@thevgergroup/apollo-io-mcp` | 12,040 | — | clean (probed) | handshakes with a dummy `APOLLO_API_KEY` → 9 tools
| `@univerjs-pro/sheets-mcp` | 11,703 | — | won't start (not tested) | no `bin` in the package — `npm error could not determine executable to run` (library) |
| `@pecot/workflow-mcp` | 10,581 | 21 | clean (probed) | stdio → 21 tools (16.2.0) |
| `aiterm-mcp` | 8,915 | 28 | clean (probed) | stdio → 28 tools |
| `@codescene/codehealth-mcp` | 8,787 | 28 | clean (probed) | stdio → 28 tools; interactive login fails harmlessly without a browser |
| `bitbucket-mcp` | 8,375 | — | clean (probed) | handshakes with a dummy `BITBUCKET_TOKEN, PASSWORD` → 47 tools
| `@sylphlab/pdf-reader-mcp` | 8,179 | 1 | clean (probed) | stdio → 1 tool |
| `@missionsquad/mcp-discord` | 7,592 | 7 | clean (probed) | stdio → 7 tools (token checked per call) |
| `@tontoko/fast-playwright-mcp` | 7,470 | 7 | clean (probed) | stdio → 7 tools |
| `enarro-mcp` | 7,240 | 5 | clean (probed) | stdio → 5 tools |
| `easyeda-mcp-pro` | 7,157 | — | timeout (not tested) | no `initialize` within 55 s; stderr empty |
| `coderabbitai-mcp` | 7,027 | — | needs credentials (not tested) | `GITHUB_PAT environment variable is required` |
| `@heroui/react-mcp` | 6,999 | 6 | clean (probed) | stdio → 6 tools |
| `@cyanheads/pubmed-mcp-server` | 6,836 | 9 | clean (probed) | stdio → 9 tools (0.8.18) |
| `post-engineer-mcp` | 6,730 | — | clean (probed) | handshakes with a dummy `POST_ENGINEER_API_KEY` → 26 tools
| `bambu-printer-mcp` | 6,615 | 75 | clean (probed) | stdio → 75 tools (1.1.124) |
| `@kud/mcp-jenkins` | 6,577 | — | needs credentials (not tested) | `Missing MCP_JENKINS_URL` |
| `@funnest/charts-mcp` | 6,209 | 6 | clean (probed) | stdio → 6 tools (0.6.29) |
| `@mondaydotcomorg/monday-api-mcp` | 5,328 | — | needs credentials (not tested) | needs `-t <token>` / `monday_token` |
| `@google-cloud/storage-mcp` | 5,206 | 15 | clean (probed) | stdio → 15 tools (0.6.0) |
| `mcp-fetch-server` | 7,882 | 6 | clean (probed) | stdio → 6 tools (2.0.1) |
| `12306-mcp` | 4,608 | 8 | clean (probed) | stdio → 8 tools (0.3.10) |
| `obsidian-mcp` | 4,116 | 12 | clean (probed) | `serve --vault notes=<dir>` → 12 tools; the directory must already contain `.obsidian/` |
| `@usejunior/docx-mcp` | 4,683 | 34 | clean (probed) | stdio → 34 tools (0.2.0) |
| `@productbrain/mcp` | 31,377 | 16 | clean (probed) | stdio → 16 tools (0.7.2) |
| `@maildev/mcp` | 30,639 | 5 | clean (probed) | stdio → 5 tools (1.0.0) |
| `@google-cloud/observability-mcp` | 25,361 | 13 | clean (probed) | stdio → 13 tools (0.2.3) |
| `figma-console-mcp` | 23,826 | 30 | clean (probed) | stdio → 30 tools (2.5.2) |
| `@primer/mcp` | 20,519 | 20 | clean (probed) | stdio → 20 tools (1.1.4) |
| `@wdio/mcp` | 13,030 | 18 | clean (probed) | stdio → 18 tools (4.2.0) |
| `@discourse/mcp` | 11,508 | 9 | clean (probed) | stdio → 9 tools (0.1.10) |
| `@taptap/maker` | 10,783 | 22 | clean (probed) | stdio → 22 tools (0.0.48); local dev CLI + MCP server |
| `@primeng/mcp` | 9,700 | 8 | clean (probed) | stdio → 8 tools (22.1.6) |
| `notion-mcp-server` | 9,190 | 3 | clean (probed) | stdio → 3 tools (3.6.4) |
| `ag-mcp` | 8,398 | 4 | clean (probed) | stdio → 4 tools (1.0.0) |
| `@pacedyn/mcp` | 6,726 | 51 | clean (probed) | stdio → 51 tools (1.168.1) |
| `@microsoft/postgres-mcp` | 6,430 | 13 | clean (probed) | `run` subcommand → 13 tools (0.3.1); bare `npx -y` only prints help |
| `@vibe/mcp` | 6,104 | 9 | clean (probed) | stdio → 9 tools (0.0.1) |
| `@infineon/design-system-mcp` | 5,468 | 4 | clean (probed) | stdio → 4 tools (1.0.0) |
| `@browserless.io/mcp` | 4,866 | 23 | clean (probed) | stdio → 23 tools (1.58.0) |
| `@mushi-mushi/mcp` | 4,555 | 3 | clean (probed) | stdio → 3 tools (0.39.0) |
| `@salesforce/b2c-dx-mcp` | 4,393 | 44 | clean (probed) | stdio → 44 tools (3.19.1) |
| `health-plus-mcp` | 4,381 | 72 | clean (probed) | stdio → 72 tools (0.1.259) |
| `@react-aria/mcp` | 4,267 | 3 | clean (probed) | stdio → 3 tools (1.2.1) |
| `mcp-gemini-app` | 4,162 | 7 | clean (probed) | stdio → 7 tools (0.2.2) |
| `document-mcp` | 3,797 | 21 | clean (probed) | stdio → 21 tools (4.14.263) |
| `@baseline-ui/mcp` | 3,625 | 4 | clean (probed) | stdio → 4 tools (3.22.0) |
| `gemini-mcp-tool` | 3,599 | 5 | clean (probed) | stdio → 5 tools (1.1.4) |
| `creatosaurus-apollo-mcp` | 3,258 | 143 | clean (probed) | stdio → 143 tools (0.9.4) |
| `sample-aws-pricing-calculator-mcp` | 3,256 | 10 | clean (probed) | stdio → 10 tools (1.4.0) |
| `mcp-local-rag` | 3,163 | 9 | clean (probed) | stdio → 9 tools (0.24.1) |
| `time-mcp` | 3,101 | 6 | clean (probed) | stdio → 6 tools (1.0.6) |
| `@primevue/mcp` | 3,067 | 8 | clean (probed) | stdio → 8 tools (5.0.6) |
| `@codedroid/mcp` | 2,971 | 11 | clean (probed) | stdio → 11 tools (0.1.59) |
| `@sellable/mcp` | 13,671 | 230 | not a finding (by design) | probes fired: `load_csv_domains` and `load_csv_linkedin_leads` read the CSV at the caller-supplied `filePath` and echo its header row in the preview (`fs.read_escape`). A CSV importer whose input is a path has no configured root to escape — same line as markitdown / devtools |
| `@yoonion/mimi-seed-mcp` | 3,744 | 248 | not a finding (by design) | probe fired: `naver_check_page` fetched a loopback URL (`net.ssrf_localhost`) — a Naver indexability checker whose job is to fetch the URL you hand it, like a11y-mcp-server |
| `@edgescaleai/cube-mcp` | 4,764 | 52 | **finding (medium)** | *`tools/call` for an unknown tool name returned a normal JSON-RPC result (`isError: false`, text `Unknown tool: …`) instead of a `-32602` protocol error — same contract break as asana#69. Repository edgescaleai/cube-mcp is 404 on GitHub, so there is no public tracker to file it in* — see `findings/edgescaleai__cube-mcp.check.json` / `.raw.jsonl` |
| `threejs-devtools-mcp` | 9,255 | 69 | **finding (low)** | *stdio mode starts a devtools bridge with a host-less `httpServer.listen(port)` → binds `*` (all interfaces) though the browser only needs localhost; no Host/Origin check or token. From the LAN IP: `/__devtools_status` 200, `/bridge.js` (122,780 B) with `Access-Control-Allow-Origin: *`, unauthenticated WebSocket upgrade → 101; default BRIDGE_PORT 9222 (random fallback), and it proxies every path to the auto-detected dev server. Fix: bind `127.0.0.1`, check Origin* — see `findings/threejs-devtools-mcp.transport.txt` |
| `@serdnaley/metabase-mcp` | 45,572 | — | needs credentials (not tested) | `Configuration error: Invalid input: expected string, received undefined` — needs Metabase URL + API key |
| `freee-mcp` | 37,750 | — | needs credentials (not tested) | exits: `認証情報が設定されていません。`freee-mcp configure` を実行してセットアップしてください` |
| `@brightdata/mcp` | 14,910 | — | clean (probed) | handshakes with a dummy `API_TOKEN` → 33 tools
| `@atlassian-dc-mcp/confluence` | 14,261 | — | clean (probed) | handshakes with a dummy `CONFLUENCE_API_TOKEN, CONFLUENCE_HOST` → 8 tools
| `brilliant-directories-mcp` | 11,037 | — | needs credentials (not tested) | `API key required. Use --api-key … or set BD_API_KEY env var` |
| `@digitalocean/mcp` | 10,838 | — | needs credentials (not tested) | `DigitalOcean API token not provided` |
| `@atlassian-dc-mcp/bitbucket` | 9,959 | — | clean (probed) | handshakes with a dummy `BITBUCKET_API_TOKEN, BITBUCKET_HOST` → 27 tools
| `@suekou/mcp-notion-server` | 8,901 | — | clean (probed) | handshakes with a dummy `NOTION_API_TOKEN` → 31 tools
| `@shibainu16/bitbucket-dc-mcp` | 6,647 | — | needs credentials (not tested) | `BITBUCKET_URL is required` |
| `@getnote/mcp` | 5,039 | — | needs credentials (not tested) | `API key required. Set GETNOTE_API_KEY env var or pass --api-key <key>` |
| `@activecampaign/postmark-mcp` | 4,718 | — | needs credentials (not tested) | prints where to find the Postmark Server Token and how to set it |
| `gongio-mcp` | 4,199 | — | clean (probed) | handshakes with a dummy `GONG_ACCESS_KEY, GONG_ACCESS_KEY_SECRET` → 15 tools
| `replicate-mcp` | 4,151 | — | clean (probed) | handshakes with a dummy `REPLICATE_API_TOKEN` → 35 tools
| `@dokploy/mcp` | 4,013 | — | needs credentials (not tested) | `Environment variable DOKPLOY_URL is not defined` |
| `@junjan/jira-server-mcp` | 3,941 | — | needs credentials (not tested) | `Missing required Jira connection options.` |
| `shopify-mcp` | 3,798 | — | needs credentials (not tested) | prints `--clientId=… --clientSecret=…` usage |
| `@agifyai/leadify-mcp` | 3,010 | — | clean (probed) | handshakes with a dummy `LEADIFY_API_KEY` → 236 tools
| `@univerjs-pro/mcp` | 11,725 | — | won't start (not tested) | no `bin` in the package — `npm error could not determine executable to run` (library) |
| `apple-mail-mcp` | 7,889 | — | won't start (not tested) | npm `EBADPLATFORM`: `wanted {"os":"darwin"}` (macOS only) |
| `@eui/mcp` | 7,518 | — | won't start (not tested) | `ReferenceError: require is not defined in ES module scope` — main.js is shipped as ESM but calls `require` |
| `@angarika/mcp` | 7,293 | — | won't start (not tested) | no `bin` in the package — `npm error could not determine executable to run` (library) |
| `@reddb-io/mcp` | 7,364 | — | won't start (not tested) | bundled `red` binary: `libm.so.6: version GLIBC_2.38 not found` (prebuilt needs a newer base) |
| `mcp-accessibility-scanner` | 5,904 | — | won't start (not tested) | `ERR_PACKAGE_PATH_NOT_EXPORTED` while resolving an ESM subpath on Node 22 |
| `@ama-mcp/otter` | 4,119 | — | won't start (not tested) | no `bin` in the package (experimental package) |
| `@pecot/tools-mcp` | 3,008 | — | won't start (not tested) | requires Node 24.22.1+ (`24.x / 26.x`) — refuses Node 22 |
| `@socketsecurity/mcp` | 5,635 | — | timeout (not tested) | no `initialize` within 55 s; stderr empty |
| `@aleph-alpha/lib-mcp` | 4,457 | — | timeout (not tested) | no `initialize` within 55 s; stderr empty |
| `@workday/canvas-kit-mcp` | 3,830 | 12 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 12 tools (16.3.2) |
| `@codemem/mcp` | 3,649 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): exits rc=1 — Database schema is not initialized (needs local SQLite init) |
| `@mermaid-lint/mcp` | 3,325 | 5 | clean (probed) | recheck 2026-12-26: handshake ok, 5 tools (0.86.2) |
| `@enfyra/mcp-server` | 3,099 | 1 | clean (probed) | recheck 2026-12-26: handshake ok, 1 tool (enfyra-mcp 0.3.28) |
| `@sveltejs/mcp` | 74,460 | 4 | clean (probed) | recheck 2026-12-28: 0.1.31, stdio via tmcp `StdioTransport`, 0 listeners, 4 tools (serverInfo 0.0.1); fetches svelte.dev sections.json at boot (top-level `setup_resources`), offline -> exit 1 (upstream sveltejs/ai-tools#87 closed not planned, #82 open); see NOTES/sveltejs-mcp-fetches-docs-at-startup.md |
| `@agentmemory/mcp` | 33,373 | 7 | clean (probed) | stdio → 7 tools (0.9.39) |
| `@flop-labs/tclk-mcp` | 16,242 | 17 | clean (probed) | stdio → 17 tools (0.1.0) |
| `@piotr-agier/google-drive-mcp` | 14,432 | 131 | clean (probed) | stdio → 131 tools (3.0.0) |
| `@growthbook/mcp` | 14,267 | 4 | clean (probed) | stdio → 4 tools (2.3.0) |
| `@talonic/mcp` | 11,585 | 8 | clean (probed) | stdio → 8 tools (0.1.176) |
| `@nowline/mcp` | 11,473 | 20 | clean (probed) | stdio → 20 tools (0.16.4) |
| `@foldkit/devtools-mcp` | 11,195 | 15 | clean (probed) | stdio → 15 tools (0.1.0) |
| `ssh-mcp-pro` | 11,105 | 46 | clean (probed) | stdio → 46 tools (1.39.0) |
| `@nodatachat/mcp` | 11,012 | 26 | clean (probed) | stdio → 26 tools (1.6.345) |
| `@wp-playground/mcp` | 9,405 | 17 | clean (probed) | stdio → 17 tools (3.1.54) |
| `@groundbox/mcp` | 8,619 | 38 | clean (probed) | stdio → 38 tools (0.6.74) |
| `@agentistics/mcp` | 8,563 | 106 | clean (probed) | stdio → 106 tools (1.0.0) |
| `@nurvus/mcp` | 7,714 | 8 | clean (probed) | stdio → 8 tools (0.1.0-alpha.58) |
| `run402-mcp` | 6,884 | 8 | clean (probed) | stdio → 8 tools (4.173.0) |
| `adobe-premiere-pro-mcp` | 6,725 | 5 | clean (probed) | stdio → 5 tools (1.3.0) |
| `@togglhq/mcp` | 6,487 | 3 | clean (probed) | stdio → 3 tools (1.15.2) |
| `google-services-mcp` | 6,450 | 60 | clean (probed) | stdio → 60 tools (0.1.0) |
| `apick-mcp` | 5,067 | 725 | clean (probed) | stdio → 725 tools |
| `@o3r/mcp` | 4,814 | 4 | clean (probed) | stdio → 4 tools (15.3.6) |
| `mcp-ssh-manager` | 4,746 | 37 | clean (probed) | stdio → 37 tools (4.4.16) |
| `caldav-mcp` | 4,497 | 10 | clean (probed) | stdio → 10 tools (0.1.0) |
| `@getmarrow/mcp` | 4,424 | 0 | clean (probed) | stdio → 0 tools (3.9.133) |
| `kicad-mcp-pro` | 3,970 | 25 | clean (probed) | stdio → 25 tools (4.35.1) |
| `@odgrim/mcp-datetime` | 3,861 | 4 | clean (probed) | stdio → 4 tools (0.1.0) |
| `package-registry-mcp` | 3,489 | 16 | clean (probed) | stdio → 16 tools (1.0.0) |
| `@skyramp/mcp` | 3,445 | 62 | clean (probed) | stdio → 62 tools (1.0.0) |
| `@yawlabs/postgres-mcp` | 3,206 | 26 | clean (probed) | stdio → 26 tools (0.17.2) |
| `@sendora/mcp` | 2,875 | 2 | clean (probed) | stdio → 2 tools (3.0.17) |
| `@mastergo/magic-mcp` | 2,846 | 15 | clean (probed) | stdio → 15 tools (0.2.26) |
| `screenpipe-mcp` | 2,837 | 35 | clean (probed) | stdio → 35 tools (0.22.0) |
| `posterly-mcp-server` | 2,822 | 75 | clean (probed) | stdio → 75 tools (0.71.15) |
| `search1api-mcp` | 2,815 | 14 | clean (probed) | stdio → 14 tools (0.20.0) |
| `@sylphx/mcp` | 2,787 | 43 | clean (probed) | stdio → 43 tools (0.29.129) |
| `@fastly/mcp` | 2,784 | 3 | clean (probed) | stdio → 3 tools (2.1.5) |
| `@hyperdrive-eng/mcp-nodejs-debugger` | 2,289 | 13 | clean (probed) | stdio → 13 tools (0.2.2) |
| `mcp-swiss` | 2,160 | 5 | clean (probed) | stdio → 5 tools (0.16.0) |
| `computer-use-mcp` | 2,603 | 1 | clean (probed) | stdio → 1 tools (1.0.0) |
| `ue-mcp` | 2,572 | 1 | clean (probed) | stdio → 1 tools (1.4.16) |
| `mcp-graphql` | 1,596 | 2 | clean (probed) | stdio → 2 tools (2.0.4) |
| `howtocook-mcp` | 1,633 | 5 | clean (probed) | stdio → 5 tools (0.2.2) |
| `rftools-mcp` | 1,579 | 27 | clean (probed) | stdio → 27 tools (2.18.0) |
| `@heroui/native-mcp` | 2,560 | 4 | clean (probed) | stdio → 4 tools (1.2.0) |
| `@commercetools/nimbus-mcp` | 2,298 | 7 | clean (probed) | stdio → 7 tools (0.1.0) |
| `@patternfly/patternfly-mcp` | 1,727 | 2 | clean (probed) | stdio → 2 tools (2.8.0) |
| `@accesslint/mcp` | 7,014 | 4 | not a finding (by design) | probes fired: `audit_live` fetched a loopback URL (`net.ssrf_localhost`) — a WCAG/accessibility audit tool whose job is to open the URL you hand it, like a11y-mcp-server (`findings/accesslint__mcp.check.json`) |
| `@intlayer/mcp` | 3,420 | 45 | not a finding (by design) | probe fired: `intlayer-scan` fetched a loopback URL (`net.ssrf_localhost`; hit `/robots.txt` and `/sitemap.xml`) — it is a website scanner ("scan a website to measure its page size and audit its i18n / SEO health"), so fetching the URL you hand it is by design |
| `@raultov/browser-control-mcp` | 2,131 | 31 | not a finding (by design) | probes fired: `navigate`, `open_tab`, `get_network_logs` fetched a loopback URL (`net.ssrf_localhost`) — a Chrome/Firefox control server; opening the URL you hand it is its job |
| `simple-loki-mcp` | 3,034 | 3 | **finding (low)** | *all 3 tools (`query_loki`, `get_label_values`, `get_labels`) have an **empty description** — `server.tool("query_loki", {schema}, handler)` is registered without the description argument, so the model has nothing to choose by; repo ghrud92/simple-loki-mcp (issue #9 already notes the README is misleading about logcli). Evidence `findings/simple-loki-mcp.check.json`* |
| `google-mcp-suite` | 28,299 | — | needs credentials (not tested) | prints usage: on stdio the account is chosen by `GOOGLE_MCP_ACCOUNT`; each service also ships as its own bin (google-mcp-gmail, …) |
| `@lumeo_hq/openbooks-mcp` | 20,144 | — | timeout (not tested) | recheck 2026-12-26 (90 s window): still no initialize; npm marks the package deprecated (merged into @lumeo_hq/openbooks) |
| `@unleash/mcp` | 11,723 | — | needs credentials (not tested) | exits with config validation errors: `unleash.baseUrl`, `unleash.pat` expected string, received undefined |
| `@lincyaw/mcp` | 8,563 | — | won't start (not tested) | npm `ETARGET`: no matching version found for `@lincyaw/mcp@*` (registry `latest` is the prerelease 1.0.0-rc.203) |
| `@claude-flow/mcp` | 7,408 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `@kimuson/modular-mcp` | 7,230 | — | won't start (not tested) | exits: `error: missing required argument 'config-file-path'` |
| `@anychat-ai/mcp` | 6,099 | — | clean (probed) | handshakes with a dummy `ANYCHAT_API_KEY` → 288 tools
| `@tpsdev-ai/flair-mcp` | 5,550 | — | needs credentials (not tested) | `FLAIR_AGENT_ID is required.` |
| `@hypequery/mcp` | 4,746 | — | needs credentials (not tested) | exits and prints a code sample: needs a `datasets` / `createDatasetClient(...)` config |
| `@photon-ai/mcp` | 3,653 | — | clean (probed) | handshakes with a dummy `PHOTON_API_KEY` → 174 tools
| `@mcp-z/mcp-gmail` | 3,238 | — | needs credentials (not tested) | `Error: Environment variable GOOGLE_CLIENT_ID is required for Google OAuth` |
| `agenthub-multiagent-mcp` | 3,039 | — | clean (probed) | handshakes with a dummy `AGENTHUB_API_KEY` → 225 tools
| `@lark-project/mcp` | 2,956 | — | won't start (not tested) | recheck 2026-12-26: exits rc=0, stderr empty |
| `@penpot/mcp` | 2,928 | — | won't start (not tested) | self-bootstraps with pnpm (`pnpm -r install && pnpm run build && pnpm run start`) and dies: `ERR_PNPM_IGNORED_BUILDS` (esbuild, sharp) |
| `@starreel/mcp` | 2,923 | — | needs credentials (not tested) | `STARREEL_API_KEY is not set.` |
| `@paddle/paddle-mcp` | 2,910 | — | needs credentials (not tested) | `Fatal error in main(): Error: Paddle API key not provided.` |
| `@valbuild/mcp` | 2,828 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `@gjsify/devtools-mcp` | 2,339 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `fetcher-mcp` | 2,534 | — | won't start (not tested) | recheck 2026-12-26: exits rc=1; stderr only a deprecation warning |
| `@cloudflare/playwright-mcp` | 1,427 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `mcp-mermaid` | 1,247 | — | timeout (not tested) | process alive but no handshake in 55 s; stderr empty |
| `@bamboocss/mcp` | 2,548 | — | won't start (not tested) | crashes in config loading (`findConfig` / `loadConfig`) — needs a Bamboo CSS config in the project |
| `@umbraco-cms/mcp-dev` | 2,549 | — | needs credentials (not tested) | `UMBRACO_CLIENT_ID is required (via environment variable or .env file)` |
| `@kolbo/mcp` | 11,856 | — | timeout (not tested) | check wrapper timed out at 150 s (install + start too slow in this sandbox) |
| `@sequenzy/mcp` | 1,468 | 359 | clean (probed) | stdio → 359 tools (0.1.7) |
| `mcp-teams` | 1,749 | 14 | clean (probed) | stdio → 14 tools (0.4.0); opens its own bridge on `127.0.0.1:47393`, loopback only |
| `e-arveldaja-mcp` | 2,722 | 134 | clean (probed) | stdio → 134 tools; prints that file-reading tools can access supported files under its data dir |
| `@surajadsul02/mcp-server-salesforce` | 2,729 | 7 | clean (probed) | stdio → 7 tools; handshakes without Salesforce credentials |
| `@gaiventures/pilotfish-mcp` | 1,723 | 17 | clean (probed) | stdio → 17 tools |
| `axiom-mcp` | 2,266 | 19 | clean (probed) | stdio → 19 tools |
| `mcp-discord` | 2,332 | 52 | clean (probed) | stdio → 52 tools; handshakes without a Discord token |
| `jefrichat-mcp` | 2,503 | 43 | clean (probed) | stdio → 43 tools |
| `telnyx-mcp` | 1,932 | 1 | clean (probed) | stdio → 1 tool; handshakes without a Telnyx key |
| `jenkins-mcp` | 3,254 | 22 | clean (probed) | stdio → 22 tools; handshakes without Jenkins credentials |
| `codex-mcp-server` | 2,046 | 6 | clean (probed) | stdio → 6 tools (prints `codex-mcp-server started successfully`) |
| `tokportal-mcp` | 2,370 | 1 | clean (probed) | stdio → 1 tool |
| `notebooklm-mcp` | 2,705 | 20 | **finding (medium)** | *`tools/call` for an unknown tool name returns a normal JSON-RPC `result` with `{success:false,error:"Unknown tool: …"}` and no `isError` instead of `-32602` — same contract break as asana#69; `src/index.ts` `default:` branch (~line 399). Upstream repo PleasePrompto/notebooklm-mcp was archived 2026-09-10 (GitHub API 403 on issue create), so it could not be reported. Evidence `findings/notebooklm-mcp.check.json`* |
| `@lockon0927/playwright-mcp-with-chunk` | 3,906 | 31 | **finding (low)** | *all 31 tools return `inputSchema.type: null` (spec requires `"object"`) — a repackaged playwright-mcp fork. Evidence `findings/lockon0927__playwright-mcp-with-chunk.check.json`* |
| `infy-mcp-playwright` | 121 | — | **finding (medium)** | *not an MCP stdio server: bin runs `server.js`, an Express app on `0.0.0.0:3000` with no auth and `POST /run-test` driving a real browser; no `initialize` reply (timeout) — `transport.bind_all tcp/3000`. Repo sujeet0414/Infy_mcp_playwright. Evidence `findings/infy-mcp-playwright.check.json`* |
| `@tasqmate/mcp` | 2,564 | — | needs credentials (not tested) | `TASQMATE_API_KEY is required. Set it to a Tasqmate agent key (tq_ag_…)` |
| `@centrali-io/centrali-mcp` | 2,081 | — | needs credentials (not tested) | `Missing required environment variable: CENTRALI_URL` |
| `mcp-solarwinds` | 2,436 | — | needs credentials (not tested) | crashes in `getConfig` (`build/utils/config.js:46`) before handshake — no SolarWinds API config/credentials |
| `@codacy/codacy-mcp` | 2,765 | 4 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 4 tools (codacy-mcp-server 0.1.0) |
| `mcp-image` | 1,614 | 1 | clean (probed) | recheck 2026-12-26: handshake ok, 1 tool (generate_image); unknown tool returns a JSON-RPC error (mcp-image-server 0.21.0) |
| `@ultimat3/mcp` | 6,465 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `@seed-ship/duckdb-mcp-native` | 1,852 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `@ama-mcp/angular` | 1,511 | — | won't start (not tested) | no `bin` — `npm error could not determine executable to run` |
| `@sensorup/sustudio-mcp` | 25,064 | — | won't start (not tested) | exits: `no module was named — pass one as the first argument in this connector's entry (for example: assets), or set SUSTUDIO_MCP_DOMAIN` |
| `@nextscope/mcp` | 32,412 | 9 | clean (probed) | stdio → 9 tools; handshakes without credentials |
| `@mastra/mcp-registry-registry` | 5,239 | 2 | clean (probed) | stdio → 2 tools (`Registry Registry MCP Server running on stdio`) |
| `mcp-gsheets` | 2,386 | — | needs credentials (not tested) | prints credential setup before handshake: needs `GOOGLE_SERVICE_ACCOUNT_KEY` JSON or `GOOGLE_PRIVATE_KEY` + client email |
| `@siemens/ix-mcp-react` | 1,598 | 2 | clean (probed) | recheck 2026-12-26: handshake ok, 2 tools (ix-search, ix-icon-search) |
| `@sontoriyama/mcp-code-mode` | 6,109 | 2 | clean (probed) | bare run prints usage (rc=2); with `--serve-mcp` handshake ok, 2 tools (mcp-code-mode 2.15.0) |
| `@acid-cat/mcp-handshake` | 3,529 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@agimon-ai/po-mcp` | 8,587 | — | won't start (not tested) | npm `notarget`: the dependency set resolves to a version that does not exist |
| `dsh-mcp-connector` | 101,022 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` (despite 101k/wk downloads) |
| `@jrmc/adonis-mcp` | 4,030 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@lark-apaas/nestjs-mcp` | 6,355 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mcp-http-server` | 4,594 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@procedures/mcp-server` | 4,108 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@ttoss/http-server-mcp` | 5,699 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@vite-hub/mcp` | 5,055 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@webpieces/mcp-server` | 6,498 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mdshare-mcp` | 2,018 | 29 | clean (probed) | |
| `microsoft-todo-mcp` | — | 16 | clean (probed) | |
| `mobai-mcp` | 406 | 22 | clean (probed) | |
| `msteams-mcp` | 2,296 | 49 | clean (probed) | |
| `newrelic-mcp` | 1,223 | 18 | clean (probed) | |
| `nodewright-mcp-registry` | 299 | 5 | clean (probed) | |
| `nx-mcp` | 137,472 | 1 | clean (probed) | |
| `mealie-mcp-server` | 243 | — | needs credentials (not tested) | exits before handshake: `ERROR: MEALIE_BASE_URL environment variable is required.` |
| `meta-ads-mcp` | 670 | — | needs credentials (not tested) | exits before handshake: `Meta access token is required. Set META_ACCESS_TOKEN environment variable.` |
| `mindgraph-mcp` | 1,136 | — | needs credentials (not tested) | exits before handshake: `Error: MINDGRAPH_API_KEY environment variable is required.` |
| `mysql-mcp` | 404 | — | needs credentials (not tested) | exits before handshake: `Database connection error: Failed to connect to MySQL database:` — needs a MySQL server and credentials |
| `mural-mcp` | 76 | — | needs credentials (not tested) | exits before handshake: `Fatal error in main(): Error: Missing required environment variable: MURAL_CLIENT_ID.` |
| `ncloud-mcp-server` | 708 | — | needs credentials (not tested) | exits before handshake: `Error: NCLOUD_ACCESS_KEY 환경 변수가 설정되지 않았습니다.` |
| `neoterren-mcp` | 909 | — | needs credentials (not tested) | exits before handshake: `neoterren-mcp: Set NEOTERREN_API_KEY in this MCP server's env to a NeoTerren API key` |
| `nocodb-mcp-server` | 166 | — | needs credentials (not tested) | crashes before handshake: `Error: Missing required environment variables` (`dist/start.js:13`) |
| `nodestorm-mcp` | 101 | — | needs credentials (not tested) | exits before handshake: `Error: NODESTORM_API_KEY environment variable is required` |
| `mcp-tenant-isolation` | 14,531 | — | won't start (not tested) | bin `mti` is a broken shell script at install (`use strict: not found`, `/bin: Permission denied`, `Syntax error: "(" unexpected`) |
| `mcp-tool-allowlist` | 2,550 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mcp2scripts` | 28 | — | won't start (not tested) | prints CLI usage (`servers`, `generate`, `tools`) and exits |
| `mcpcac` | 31 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mcporter` | 332,977 | — | not a finding (by design) | `latest` 0.20.1: default command is a CLI (prints usage); `serve --http <port>` is an opt-in Streamable HTTP bridge over daemon-managed keep-alive servers (`/mcp`, `/mcp/<server>`), default bind 127.0.0.1; no client auth of any kind, foreign `Host`/`Origin` -> 403, but with `--host 0.0.0.0` a raw-IP `Host` (LAN address) is accepted without `--allow-host` and an unauthenticated `initialize`/`tools/list`/`tools/call` all return 200 (no exposure warning printed); upstream docs/cli-reference.md states the checks do not authenticate clients and to keep the loopback bind; `findings/mcporter.transport.txt`, NOTE `mcporter-serve-http-bridge.md` |
| `mcpprobe` | 18 | — | won't start (not tested) | exits before handshake with no stderr |
| `mcpgrader` | 901 | — | won't start (not tested) | prints `usage: mcpgrader [OPTIONS] <URL>` (or `-- <command> [args...]`) and exits |
| `mews-mcp` | 77 | — | won't start (not tested) | prints `[DEBUG] Running as imported module - skipping stdio server initialization` and exits |
| `middy-mcp` | 9,124 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `miridev-mcp` | 80 | — | won't start (not tested) | prints CLI command help (the `server` / `srv` subcommand is `Start MCP server mode`) and exits |
| `mobilebuildmcp` | 4,879 | — | won't start (not tested) | prints CLI usage/help and exits |
| `muckaway-ai-mcp` | 9 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `nist-rmf-ai-mcp` | 12 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `notebooklm-mcp-server` | 407 | — | won't start (not tested) | exits before handshake with no stderr |
| `mssql-mcp-node` | 820 | 11 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 11 tools (mssql-mcp-node 3.0.3); handshakes without a SQL Server connection |
| `mulesoft-mcp-server` | 327 | 21 | clean (probed) | with the `start` subcommand handshakes without credentials, 21 tools (mule-mcp 1.0.0) |
| `mulmocast-mcp` | — | — | timeout (not tested) | no handshake within 40 s, process still alive; only npm deprecation warning |
| `multicluster-mcp-server` | 132 | 3 | clean (probed) | recheck 2026-12-26: handshake ok on stdio, 3 tools (0.1.3) |
| `npm-search-mcp-server` | 250 | 1 | clean (probed) | recheck 2026-12-26: handshake ok on stdio, 1 tool (npm-search-server 0.1.0) |
| `nushell-mcp` | 62 | 12 | clean (probed) | recheck 2026-12-26: handshake ok, 12 tools (0.2.6; lists without a nu binary) |
| `omerta-mcp` | 83 | 10 | **finding (medium)** | unknown tool `tools/call` returns a **success** result with text `{"error":"unknown_tool","name":…}` — no `isError`, not `-32602` (Case 007 pattern); source `omerta-mcp/index.js:790` `default: return ok({ error: 'unknown_tool', name })` — see `findings/omerta-mcp.check.json` |
| `openapi-mcp-server` | 260 | 2 | **finding (medium)** | published 2.1.0 returns `{"content":[],"toolResult":{"content":[…],"isError":true}}` for an unknown tool — error is nested under `toolResult`, top-level `isError` never set, so the caller gets a **success** result with empty content (Case 007 pattern); tarball `index.js:211-223`; repo `worker.ts` already builds a standard top-level `isError: true` — see `findings/openapi-mcp-server.check.json` |
| `omitly-mcp` | 1,283 | 18 | clean (probed) | |
| `openalex-research-mcp` | 384 | 31 | clean (probed) | |
| `opencode-subagent-mcp` | 7,100 | 5 | clean (probed) | |
| `osm-overpass-mcp` | 2,592 | 1 | clean (probed) | |
| `pagespeed-insights-mcp` | 762 | 6 | clean (probed) | |
| `parliament-poland-mcp-server` | 225 | 35 | clean (probed) | |
| `pdf-metadata-editor-mcp` | 153 | 13 | clean (probed) | |
| `photopea-mcp-server` | 519 | 46 | clean (probed) | |
| `pixabay-mcp` | 109 | 2 | clean (probed) | |
| `pizzamcp` | 119 | 1 | clean (probed) | |
| `polygraph-mcp` | 168 | 25 | clean (probed) | |
| `print3d-mcp` | 738 | 34 | clean (probed) | |
| `projectpulse-mcp` | 360 | 8 | clean (probed) | |
| `opsgenie-mcp-server` | 587 | — | needs credentials (not tested) | needs `OPSGENIE_API_KEY` (or `--api-key`) |
| `orgo-mcp` | 89 | — | needs credentials (not tested) | needs `ORGO_TENANT_HOST` + `ORGO_API_TOKEN` (or `orgo login`) |
| `pipedrive-mcp-server` | 98 | — | needs credentials (not tested) | needs `PIPEDRIVE_API_TOKEN` |
| `powerplatform-mcp` | 212 | — | needs credentials (not tested) | needs `POWERPLATFORM_ENVIRONMENTS` (comma-separated environment names) |
| `office-mcp` | 101 | — | won't start (not tested) | prints `.NET runtime not found` and exits — requires .NET 9.0+ |
| `openclaw-mcp-plugin` | 42 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `orpc-mcp` | 3,445 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `otp-ai-mcp` | 10 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `password-ai-mcp` | 8 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `pet-care-ai-mcp` | 11 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `pi-zai-mcp` | 1,349 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `plagiarism-checker-ai-mcp` | 12 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `pomodoro-ai-mcp` | 10 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `price-tracker-ai-mcp` | 12 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `project-management-ai-mcp` | 10 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `obs-mcp` | 785 | — | needs credentials (not tested) | recheck 2026-12-26: answers initialize and lists 125 tools (obs-mcp 1.0.0) in 2 of 3 runs, then exits rc=1 — needs an OBS WebSocket server running |
| `obsidian-mcp-server` | 9,289 | — | needs credentials (not tested) | recheck 2026-12-26: exits rc=1 — OBSIDIAN_API_KEY required |
| `playwright-mcp-server` | 1,540 | — | won't start (not tested) | not an MCP server: answers `initialize` with -32601 Method not found — a JSON-RPC service, but no MCP handshake |
| `polarion-mcp` | 1,992 | 2 | clean (probed) | recheck 2026-12-26: handshake ok, 2 tools — warns API_BASE_URL and BEARER_TOKEN unset (tool calls refused until set) |
| `porkbun-mcp` | 582 | — | needs credentials (not tested) | recheck 2026-12-26: `porkbun-mcp startup failed: Missing PORKBUN_API_KEY or PORKBUN_SECRET_KEY environment variable.` |
| `prometheus-mcp` | 968 | 10 | clean (probed) | bare run prints usage; `prometheus-mcp stdio` handshakes, 10 tools (1.1.3), no Prometheus URL needed to list |
| `search-console-mcp` | 1,526 | 25 | not a finding (by design) | `schema_validate` fetched a loopback URL given in its arguments ("Validate structured data … for a given webpage URL") — that is what the tool does |
| `roku-mcp` | 614 | 60 | not a finding (by design) | `roku_diagnose_stream` fetched a loopback URL from its arguments ("the manifest (a url to fetch …)") — the tool exists to fetch that URL |
| `qdrant-api-mcp` | 189 | 21 | not a finding (by design) | `list_collections` fetched the per-call `cluster_url` passed in its arguments ("Optional dynamic cluster URL. When provided, connects to this cluster directly") — pointing the client at a cluster is the tool's job |
| `reddit-mcp-server` | 5,603 | 25 | clean (probed) | |
| `shatale-mcp-server` | 1,461 | 7 | clean (probed) | |
| `sharp-mcp` | 372 | 8 | clean (probed) | |
| `senado-br-mcp` | 575 | 69 | clean (probed) | |
| `sempiternal-mcp` | 296 | 143 | clean (probed) | |
| `seatalk-mcp-server` | 372 | 11 | clean (probed) | |
| `scopewalker-mcp` | 453 | 9 | clean (probed) | |
| `samarth-gtm-mcp` | 361 | 203 | clean (probed) | |
| `rivian-mcp` | 800 | 9 | clean (probed) | |
| `rhombus-node-mcp` | 293 | 56 | clean (probed) | |
| `quick-chart-mcp` | 82 | 1 | clean (probed) | |
| `qgis-mcp` | 58 | 5 | clean (probed) | |
| `pup-recorder-mcp` | 263 | 1 | clean (probed) | |
| `pulsemcp-server` | 51 | 2 | clean (probed) | |
| `publisher-revenue-audit-mcp` | 358 | 31 | clean (probed) | |
| `psn-mcp` | 789 | 9 | clean (probed) | |
| `protakeoff-mcp-server` | 102 | 86 | clean (probed) | |
| `prometiam-risk-mcp` | 1,494 | 39 | clean (probed) | |
| `prometheus-mcp-server` | 259 | 5 | clean (probed) | |
| `shipmail-mcp` | 1,010 | — | needs credentials (not tested) | needs `SHIPMAIL_API_KEY` (or `SHIPMAIL_API_KEY_FILE`) |
| `serper-dev-mcp` | 144 | — | needs credentials (not tested) | needs `SERPER_API_KEY` |
| `sensorium-mcp` | 344 | — | needs credentials (not tested) | needs `TELEGRAM_TOKEN` and `TELEGRAM_CHAT_ID` |
| `runbios-mcp` | 981 | — | needs credentials (not tested) | needs `RUNBIOS_API_KEY` (or `RUNBIOS_ACCESS_TOKEN`) |
| `rokadoc-mcp-server` | 85 | — | needs credentials (not tested) | needs `ROKADOC_API_KEY` |
| `ralph-hero-mcp-server` | 147 | — | needs credentials (not tested) | needs `RALPH_HERO_GITHUB_TOKEN` |
| `qwen-omni-mcp` | 14,058 | — | needs credentials (not tested) | needs `DASHSCOPE_API_KEY` |
| `signoz-mcp-server` | 82 | — | won't start (not tested) | crashes on load — `dist/cli.js` throws at `Module.require` (Node 22.24.0) |
| `resume-parser-ai-mcp` | 12 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `recipe-finder-ai-mcp` | 9 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `raycast-mcp-server` | 65 | — | won't start (not tested) | crashes on load — `ERR_MODULE_NOT_FOUND` for `dist/tools.js` |
| `puppeteer-mcp-claude` | 860 | — | won't start (not tested) | prints install instructions (install.ps1 / installer) and exits instead of starting an MCP server |
| `shadcn-mcp` | 381 | — | timeout (not tested) | recheck 2026-12-26 (90 s window + 60 s warm retry): no stdio handshake; process listens on *:3176 while waiting (transport.bind_all medium; findings/shadcn-mcp.check.json); port answers 404 to POST /, /mcp, /sse, /messages, /health — not an MCP endpoint |
| `renovate-mcp` | 1,819 | 19 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 19 tools (3.2.0) |
| `sonos-ts-mcp` | 91 | 60 | **finding (medium)** | unknown tool `tools/call` returns a **success** result with text `Unknown tool: …` — no `isError`, not `-32602` (Case 007 pattern); npm metadata has no repository — see `findings/sonos-ts-mcp.check.json` |
| `komodo-mcp-server` | 667 | 88 | clean (probed) | |
| `boondmanager-mcp-server` | 529 | 240 | clean (probed) | starts without credentials and lists 240 tools; API calls need `BOOND_*` tokens |
| `urdr-mcp-server` | -1 | 18 | clean (probed) | |
| `u-space-mcp` | -1 | 6 | clean (probed) | |
| `tracepass-mcp-server` | -1 | 9 | clean (probed) | lists 9 tools without a key; tool calls need `TRACEPASS_API_KEY` |
| `timr-mcp` | -1 | 2 | clean (probed) | |
| `tiendanube-mcp-server` | -1 | 123 | clean (probed) | |
| `threenative-asset-mcp` | -1 | 58 | clean (probed) | |
| `thingiverse-mcp-v2` | -1 | 24 | clean (probed) | |
| `svn-agent-mcp` | -1 | 23 | clean (probed) | starts with `svn` unavailable on this host (lists 23 tools) |
| `superpowers-mcp` | -1 | 2 | clean (probed) | |
| `super-productivity-mcp` | -1 | 36 | clean (probed) | |
| `suganthan-gsc-mcp` | -1 | 36 | clean (probed) | |
| `strencoderkit-mcp` | -1 | 2 | clean (probed) | |
| `splunk-mcp` | -1 | 11 | clean (probed) | |
| `sp-mcp` | -1 | 6 | clean (probed) | |
| `google-tag-manager-mcp-server` | 1077 | — | needs credentials (not tested) | exits before handshake: `No Google credentials configured` |
| `universal-bland-ai-mcp-server` | -1 | — | needs credentials (not tested) | exits before handshake: `BLAND_AI_API_KEY environment variable is required` |
| `unichat-ts-mcp-server` | -1 | — | needs credentials (not tested) | exits before handshake: `UNICHAT_MODEL environment variable required` |
| `theleadrouter-mcp` | -1 | — | needs credentials (not tested) | exits before handshake: `ISCALE_API_URL environment variable is required` |
| `storybook-mcp` | -1 | — | needs credentials (not tested) | exits before handshake: `STORYBOOK_URL environment variable is required` |
| `slack-workspace-mcp-server` | -1 | — | needs credentials (not tested) | prints setup help and exits; needs a Slack bot token (env vars) |
| `trust-chain-mcp` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `tone-rewriter-ai-mcp` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `tabby-mcp-server` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `suprawall-mcp-plugin` | -1 | — | won't start (not tested) | bin is a JS file without a shebang — `sh: 1: use strict: not found` |
| `sleep-tracker-ai-mcp` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `slack-enterprise-mcp` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `skill-mcp-manager` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `ux-axioms-mcp` | -1 | — | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `typesense-mcp-server` | -1 | 4 | clean (probed) | with `--api-key demo` handshakes, 4 tools (1.0.0) — no Typesense instance needed to list |
| `tradeblocks-mcp` | -1 | 76 | clean (probed) | with an empty positional <backtests-folder> handshakes, 76 tools (4.8.0) |
| `toolgate-mcp` | -1 | — | won't start (not tested) | not an MCP server: its CLI validates manifests for a middleware library that wraps tool handlers inside other MCP servers |
| `tenex-mcp` | -1 | — | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `siyuan-mcp` | -1 | — | won't start (not tested) | recheck 2026-12-26: exits rc=0 immediately even with SIYUAN_URL and SIYUAN_TOKEN set |
| `@reacticx/mcp` | 36 | 12 | clean (probed) |  |
| `@loticdigital/airtable-mcp-server` | 35 | 0 | needs credentials (not tested) | exits before handshake: `AIRTABLE_API_KEY environment variable is required` |
| `@hivan.meza/mcp-redmine` | 29 | 47 | clean (probed) |  |
| `nextjs-mcp-server` | 28 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@agiflowai/clawdbot-mcp-plugin` | 23 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `sentiment-analysis-ai-mcp` | 9 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `hydration-reminder-ai-mcp` | 9 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `agent-delegation-mcp` | 9 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `url-ai-mcp` | 7 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `zotero-mcp` | -1 | — | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `zola-mcp` | -1 | — | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `zip-mcp` | -1 | 4 | clean (probed) |  |
| `zion-mcp` | -1 | 52 | not a finding (by design) | probe's `fetch_api_doc` fetched a loopback URL from tool args — that is what a fetch-a-URL tool does; no other probe hit among 52 tools |
| `yuque-mcp` | -1 | 0 | needs credentials (not tested) | exits before handshake: `YUQUE_TOKEN environment variable or --token argument is required` |
| `yesai-seedance-mcp` | -1 | 0 | needs credentials (not tested) | exits before handshake: `请设置 DOUBAO_API_KEY 环境变量` |
| `yanki-mcp-server` | -1 | 4 | clean (probed) |  |
| `xero-mcp` | -1 | 0 | needs credentials (not tested) | exits before handshake: `Environment Variables not all set` |
| `xcodemcp` | -1 | — | won't start (not tested) | `EBADPLATFORM`: package declares `os: darwin` only |
| `xcodebuildmcp` | -1 | — | won't start (not tested) | prints CLI help and needs a subcommand/args before serving |
| `wordpress-mcp` | -1 | 5 | clean (probed) |  |
| `windows-intelligent-terminal-mcp` | -1 | — | won't start (not tested) | `EBADPLATFORM`: package declares `os: win32` only |
| `wildduck-mcp-plugin` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `wechat-mcp-server` | -1 | — | won't start (not tested) | `sh: 1: wechat-mcp-server: not found` — bin missing from package |
| `webdav-mcp-server` | -1 | 8 | clean (probed) |  |
| `wealthbox-mcp` | -1 | 0 | needs credentials (not tested) | exits before handshake: `Invalid configuration: Required` |
| `wcag-guidelines-mcp` | -1 | 20 | clean (probed) |  |
| `warudo-mcp-server` | -1 | 38 | clean (probed) |  |
| `vpndetection-mcp` | -1 | 7 | clean (probed) |  |
| `voyp-mcp` | -1 | 0 | needs credentials (not tested) | exits before handshake: `VOYP_API_KEY environment variable is required` |
| `voice-audio-mcp` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `vk-mcp-server` | -1 | 28 | clean (probed) | 28 tools listed without a token; calls need `VK_ACCESS_TOKEN` |
| `vision-mcp-server` | -1 | 0 | needs credentials (not tested) | exits before handshake: `MODELSCOPE_TOKEN` not set |
| `video-editing-ai-mcp` | -1 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `video-context-mcp-server` | -1 | — | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `vertex-ai-mcp-server` | -1 | 0 | needs credentials (not tested) | exits before handshake: `GOOGLE_CLOUD_PROJECT environment variable is not set` |
| `verdo-mcp` | -1 | 12 | clean (probed) |  |
| `foundryvtt-mcp` | 145 | 0 | needs credentials (not tested) | prints setup help and waits; requires `FOUNDRY_URL` and a `.env` |
| `taski-mcp-server` | 144 | 0 | needs credentials (not tested) | `TASKI_TOKEN` (or `TASKI_EMAIL`+`TASKI_PASSWORD`) not set |
| `@sebastienrousseau/noyalib-mcp` | 141 | 6 | clean (probed) |  |
| `@oraichain/mcp-server` | 136 | — | needs credentials (not tested) | recheck 2026-12-26 (90 s window): crashes at startup — `TypeError: Cannot read properties of undefined (reading 'startsWith')` in cosmjs connectComet; README requires RPC_URL (and MISTRAL_API_KEY) |
| `@gheima/mcp` | 136 | 0 | needs credentials (not tested) | `GHEIMA_API_KEY` not set (`gheima login`) |
| `@lostgradient/cinder-mcp` | 134 | 4 | clean (probed) |  |
| `@informatiktirol/anthrop.ops_mcp` | 132 | — | needs credentials (not tested) | recheck 2026-12-26: `REDMINE_URL environment variable is not set` |
| `aws-lambda-mcp-server` | 128 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@agentbrain/mcp-server` | 123 | 6 | clean (probed) |  |
| `@radholm/azure-devops-mcp` | 121 | 0 | needs credentials (not tested) | prints CLI help; requires org + auth (`--tenant`, PAT) |
| `@usethoth/mcp-server` | 120 | 0 | needs credentials (not tested) | prints client config; requires `--api-key` |
| `@iflow-mcp/toowiredd-chatgpt-mcp-server` | 116 | 7 | clean (probed) |  |
| `@weaveintel/mcp-server` | 111 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@relay-science/mcp` | 111 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@s1larry/mcp-file-surgeon` | 104 | 12 | not a finding (by design) | probe's `read_file`/`write_file`/`create_file` reached outside cwd (1 high read, 2 high write hits) — but the 12 tools take any absolute `file_path` and the README documents no root or sandbox; whole-machine file tools are by design (same class as desktop-commander) |
| `mcp-desktop-automation` | 99 | — | won't start (not tested) | recheck 2026-12-26: exits rc=1 (RobotJS; no display or native binding on headless Linux) |
| `hn-mcp-server` | 98 | 5 | clean (probed) |  |
| `@real-a11y-dev/mcp` | 98 | 22 | clean (probed) |  |
| `@push-based/angular-toolkit-mcp` | 93 | 14 | **finding (medium)** | with `--workspaceRoot` and `--ds.uiRoot` handshakes, 14 tools — but a medium finding: an unknown tool returns a JSON-RPC result with a double-wrapped content payload (outer isError false, inner isError true) instead of -32602; `findings/push-based__angular-toolkit-mcp.check.json` |
| `@iflow-mcp/hyperbrowser` | 93 | 10 | clean (probed) |  |
| `@iflow-mcp/exploitdb-mcp-server` | 91 | 18 | clean (probed) |  |
| `logicmonitor-mcp-server` | 87 | 0 | needs credentials (not tested) | requires `LM_COMPANY` + `LM_BEARER_TOKEN` |
| `@mathis1m/gmod-mcp` | 86 | 5 | clean (probed) |  |
| `holaspirit-mcp-server` | 83 | 0 | needs credentials (not tested) | exits before handshake: `HOLASPIRIT_API_TOKEN environment variable is required` |
| `greenline-works-mcp-server` | 83 | 0 | needs credentials (not tested) | `GREENLINE_API_KEY` required |
| `@pawells/mcp-memory` | 81 | 9 | clean (probed) |  |
| `snowflake-mcp-server` | 79 | 0 | needs credentials (not tested) | config validation fails: `SNOWFLAKE_ACCOUNT`/`USER`/`DATABASE`/`SCHEMA`/`WAREHOUSE`/`ROLE` required |
| `houyidb-mcp` | 75 | 5 | clean (probed) |  |
| `@epicdm/flowstate-mcp` | 72 | 0 | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `helios9-mcp-server` | 62 | 65 | clean (probed) | 65 tools listed without a key; tool calls answer `HELIOS_API_KEY environment variable is required` |
| `@winterjung/mcp-korean-spell` | 57 | 1 | clean (probed) |  |
| `@kazuph/mcp-gmail-gas` | 57 | 0 | needs credentials (not tested) | exits before handshake: `GAS configuration is missing` |
| `@beyland/tincan-mcp` | 50 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `coding-mcp-server` | 42 | 0 | needs credentials (not tested) | exits before handshake: `Personal Access Token (token) is required` |
| `@cuonghuunguyen/bitbucket-mcp` | 40 | 0 | needs credentials (not tested) | fails env validation at startup (`Invalid input: expected string, received undefined`) |
| `swagger-mcp-server` | 36 | — | won't start (not tested) | exits: `No config file provided. Exiting.` |
| `@ckalima/pipedrive-mcp-server` | 280 | 123 | clean (probed) |  |
| `@indigoprotocol/indigo-mcp` | 278 | 69 | clean (probed) |  |
| `@xyd-js/mcp-server` | 271 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): exits rc=2 printing CLI usage (--header / --tools / --read-only …); needs an API-definition argument |
| `mcp-trello` | 267 | 0 | needs credentials (not tested) | exits before handshake: `Trello credentials are required. Provide them via config or set TRELLO_API_KEY and TRELLO_TOKEN environment variables.` |
| `newsnow-mcp-server` | 253 | 0 | needs credentials (not tested) | exits before handshake: `BASE_URL is not set` |
| `@opentofu/opentofu-mcp-server` | 253 | 5 | clean (probed) |  |
| `@de-otio/repo-aegis-mcp` | 249 | 9 | clean (probed) |  |
| `@noves/noves-mcp-server` | 239 | 9 | **finding (medium)** | unknown tool name returns a **success** `tools/call` result with text `Error: Unknown tool: mcpsmelt_tool_that_does_not_exist` — no `isError`, not JSON-RPC `-32602`; npm metadata has no repository link |
| `@trylighthouse/mcp-server` | 230 | 0 | needs credentials (not tested) | exits before handshake: `LIGHTHOUSE_API_KEY environment variable is required` |
| `@midscene/ios-mcp` | 229 | 21 | clean (probed) |  |
| `todoist-mcp-server` | 226 | 0 | needs credentials (not tested) | exits before handshake: `TODOIST_API_TOKEN is not set in the environment variables` |
| `@hoshikawashiro/ide-mcp-server` | 226 | 13 | clean (probed) |  |
| `togello-mcp-server` | 218 | 13 | clean (probed) |  |
| `@fhir-dsl/mcp` | 217 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@borgresearch/odin-mcp` | 217 | 0 | needs credentials (not tested) | exits before handshake: `ODIN_API_KEY is not set or invalid. Create one at Management > API Keys in the Odin dashboard.` |
| `google-search-console-mcp-server` | 214 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@alonchat/mcp-server` | 213 | 0 | needs credentials (not tested) | exits before handshake: `No AlonChat credential is available for profile "default". Run alonchat auth login or set ALONCHAT_API_KEY.` |
| `zan-mcp-server` | 212 | 0 | timeout (not tested) | recheck 2026-12-26 (90 s window + 60 s warm retry): timeout waiting for initialize, stderr empty |
| `@vitus-labs/tools-mcp` | 200 | 3 | clean (probed) |  |
| `bamboo-mcp-server` | 197 | 0 | needs credentials (not tested) | exits before handshake: `BAMBOO_URL environment variable is required` |
| `@burger-editor/mcp-server` | 196 | 0 | won't start (not tested) | fails to parse under Node 22: `SyntaxError: Unexpected identifier '_processing'` |
| `awesome-copilot-mcp` | 190 | 0 | won't start (not tested) | prints CLI help and exits — needs a subcommand (`explore` / `get` / `search` / `recommend`) |
| `@pebblerye/watcherstats_mcp` | 188 | 0 | won't start (not tested) | crashes on startup: `Error: Server returned code: 503` from its transaction download service |
| `@itm-platform/mcp-server` | 185 | 0 | needs credentials (not tested) | exits before handshake: `Missing required environment variable: ITM_API_URL` |
| `@mulesoft/mcp-server` | 184 | 0 | won't start (not tested) | prints CLI help and exits — needs the `start` subcommand |
| `triliumnext-mcp` | 183 | 0 | needs credentials (not tested) | exits before handshake: `TRILIUM_API_TOKEN environment variable is required` |
| `@toriihq/torii-mcp` | 177 | 0 | needs credentials (not tested) | exits before handshake: `TORII_API_KEY environment variable is not set.` |
| `@dsmith-dev/mcp-server` | 176 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@simarkapp/mcp-server` | 175 | 0 | needs credentials (not tested) | exits before handshake: `miss env config SIMARK_LOCAL_SERVER_URL` |
| `iterm-mcp` | 170 | 3 | clean (probed) |  |
| `mcp-keycloak-admin` | 160 | 0 | needs credentials (not tested) | exits before handshake: `Invalid configuration: KEYCLOAK_BASE_URL … received undefined; KEYCLOAK_REALM … received undefined; AUTH_MODE: Expected 'service_account' \| 'password'` |
| `@neilinger/businessmap-mcp` | 156 | 0 | needs credentials (not tested) | exits before handshake: `Required environment variable BUSINESSMAP_API_URL is not set` |
| `@flyle/ai-cx-mcp` | 152 | 0 | needs credentials (not tested) | interactive login required first: `npx @flyle/ai-cx-mcp@latest login --tenant <tenant>` (not logged in for this directory) |
| `@crscreditapi/mware-mcp-server` | 150 | 10 | clean (probed) |  |
| `monobank-mcp-server` | 147 | 3 | clean (probed) |  |
| `@tiangong-lca/mcp-server` | 146 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `openai-mcp-server` | 405 | 1 | clean (probed) |  |
| `discogs-mcp-server` | 405 | 0 | needs credentials (not tested) | exits before handshake: `Missing required environment variables: DISCOGS_PERSONAL_ACCESS_TOKEN` |
| `@abhaybabbar/retellai-mcp-server` | 405 | 0 | needs credentials (not tested) | exits before handshake: `RETELL_API_KEY environment variable is required` |
| `slite-mcp-server` | 403 | 0 | needs credentials (not tested) | exits before handshake: `Slite API key not provided. Please either pass it as an argument --api-key=$KEY or set the SLITE_API_KEY environment variable.` |
| `@takuhon/mcp` | 395 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mcp-server` | 392 | 0 | **finding (medium)** | *listens on 0.0.0.0:4333, no auth, ACAO: \*, accepts a foreign Host; HTTP-only (`initialize` answered, `tools/list` → -32601), stdio never handshakes* — see `findings/mcp-server.transport.json`; upstream issue sandy-mount/mcp-server#4 |
| `@topolo/mcp` | 390 | 0 | needs credentials (not tested) | exits before handshake: `TopoloMCP: no Topolo credential. Run 'topolo auth login', or set TOPOLO_API_KEY / TOPOLO_ACCESS_TOKEN.` |
| `@clearlist/mcp-server` | 387 | 31 | clean (probed) |  |
| `real-browser-mcp-server` | 376 | — | won't start (not tested) | recheck 2026-12-26: exits rc=1, no output; declares engines node >=24.0.0, host has 22.24 — cause not confirmed |
| `functype-mcp-server` | 372 | 5 | clean (probed) |  |
| `iconify-mcp-server` | 368 | 4 | clean (probed) |  |
| `ollama-mcp-server` | 367 | 9 | clean (probed) |  |
| `@flyle/ai-operator-mcp` | 365 | 0 | needs credentials (not tested) | interactive login required first: `npx @flyle/ai-operator-mcp@latest login --tenant <tenant>` (not logged in for this directory) |
| `mcp-server-apple-shortcuts` | 359 | 2 | clean (probed) |  |
| `@imenam/database-mcp` | 359 | 6 | clean (probed) |  |
| `@trishchuk/codex-mcp-tool` | 353 | 13 | clean (probed) |  |
| `@hashicorp/design-system-mcp` | 349 | 6 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 6 tools (serverInfo helios-design-system-mcp 0.2.3) |
| `@extentos/mcp-server` | 345 | 36 | clean (probed) |  |
| `@driflyte/mcp-server` | 341 | 2 | clean (probed) |  |
| `@noresponse/mcp` | 337 | — | needs credentials (not tested) | without NORESPONSE_API_KEY exits rc=0 silently; the README runs it as `@noresponse/mcp start` |
| `mcp-server-whisper` | 325 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@didcid/mcp-server` | 320 | 186 | clean (probed) |  |
| `playwright-stealth-mcp-server` | 318 | 6 | clean (probed) |  |
| `@mcp-abap-adt/compact-http-ro` | 317 | 0 | needs credentials (not tested) | exits before handshake: `The SAP system type is required — set --system-type, SAP_SYSTEM_TYPE (the environment) or system-type (YAML) to onprem, cloud or legacy` |
| `sdd-mcp-server` | 313 | 17 | clean (probed) |  |
| `youtube-data-mcp-server` | 309 | 0 | needs credentials (not tested) | exits before handshake: `YOUTUBE_API_KEY environment variable is not set.` |
| `blacksmith-mcp` | 306 | 21 | clean (probed) |  |
| `@agent-infra/mcp-server-search` | 300 | 0 | won't start (not tested) | crashes at load: `MODULE_NOT_FOUND` requiring `@agent-infra/search/dist/searxng.js` |
| `@nimap/mcp` | 298 | 0 | won't start (not tested) | exits before handshake: `Error: missing --config <path>` |
| `@popstas/planfix-mcp-server` | 296 | 22 | **finding (medium)** | unknown tool name (`mcpsmelt_tool_that_does_not_exist`) returns a **success** `tools/call` result with `structuredContent.error: "Handler not found for tool: …"` — no `isError`, not JSON-RPC `-32602`; `src/server.ts:98` returns `getAnswerJson({ error: … })`; same path swallows thrown handler errors (line 103); repo popstas/planfix-mcp-server |
| `@geohar/opencode-svg-mcp` | 296 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@wireweave/mcp-server` | 293 | 32 | clean (probed) |  |
| `@simonecoelhosfo/optimizely-mcp-server` | 293 | 30 | clean (probed) |  |
| `@aristanetworks/eos-mcp-server` | 289 | 0 | won't start (not tested) | npm cannot resolve a version: `notarget No matching version found for @aristanetworks/eos-mcp-server@*` |
| `@markasso/mcp` | 282 | 21 | not a finding (by design) | `diagram_save` takes a caller-supplied absolute `path` ("Absolute path ending in .markasso") and writes the diagram there — the `fs.write_escape` hit was a file at the path the probe passed, not a sandbox escape; note the `.markasso` suffix hint is not enforced |
| `@langwatch/mcp-server` | 281 | 110 | clean (probed) |  |
| `ast-mcp-server` | 590 | 17 | clean (probed) |  |
| `@remembrance-ai/mcp-server` | 589 | 48 | clean (probed) |  |
| `@tarve/mcp` | 588 | 0 | won't start (not tested) | requires a positional argument: `tarve-mcp src/app.tsx` |
| `joplin-mcp-server` | 587 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): npm install fails — notarget somamcp@^2.21.0 (ETARGET) |
| `@bucketeer/docs-local-mcp-server` | 580 | 0 | won't start (not tested) | bundled document index missing: `Document index not found or failed to load … Please run "npm run build:index"` |
| `@bit2me/mcp-server` | 579 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@orellbuehler/holyarrs-mcp` | 569 | 0 | needs credentials (not tested) | exits before handshake: `HOLYARRS_URL (or HOLYARRS_SERVER) and HOLYARRS_API_KEY environment variables are required` |
| `@ash_j1997/ffmpeg-mcp-server` | 556 | 24 | clean (probed) |  |
| `@claudexor/mcp-server` | 553 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@usethrottle/mcp` | 551 | 0 | needs credentials (not tested) | exits before handshake: `throttle-mcp: no API key. Pass --api-key or set THROTTLE_API_KEY.` |
| `@onlyoffice/docspace-mcp` | 548 | 25 | clean (probed) |  |
| `@mapcentia/gc2-mcp-server` | 545 | 172 | clean (probed) |  |
| `@stellarwp/learndash-mcp-server` | 510 | — | won't start (not tested) | recheck 2026-12-26: exits rc=1 after `Launching LearnDash MCP server...`; EBADENGINE (needs node >=24, host has 22.24) — cause not confirmed |
| `@oneuptime/mcp-server` | 505 | 0 | won't start (not tested) | shebang fails in sh: `/usr/bin/env: 'npx ts-node': No such file or directory` |
| `@microsoft/m365agentstoolkit-mcp` | 504 | 4 | clean (probed) |  |
| `jira-qmetry-mcp-server` | 503 | 93 | clean (probed) |  |
| `mcp-brave-search` | 488 | 0 | needs credentials (not tested) | exits before handshake: `BRAVE_API_KEY environment variable is required` |
| `mcp-opsgenie` | 483 | — | needs credentials (not tested) | recheck 2026-12-26: `ERROR: OPSGENIE_API_KEY environment variable is required` |
| `polite-crawler-mcp` | 477 | 9 | clean (probed) |  |
| `@devilsdev/rag-mcp-server` | 477 | — | won't start (not tested) | recheck 2026-12-26: npm install fails — notarget @devilsdev/rag-core@4.3.4 (registry latest 4.3.3) |
| `@conto_finance/mcp-server` | 476 | 2 | clean (probed) |  |
| `@checkview/mcp-server` | 472 | 0 | needs credentials (not tested) | exits before handshake: `Set CHECKVIEW_API_URL and CHECKVIEW_API_KEY` |
| `@attackforge/mcp-server` | 470 | 0 | needs credentials (not tested) | exits before handshake: `Error: Environment variable AF_HOSTNAME is required` |
| `@aiondadotcom/mcp-ssh` | 470 | 7 | **finding (medium)** | unknown tool name (`mcpsmelt_tool_that_does_not_exist`) returns a **success** `tools/call` result with text `{"error":"Unknown tool: …"}` — no `isError`, not JSON-RPC `-32602`; repo aiondadotcom/mcp-ssh — see `findings/aiondadotcom__mcp-ssh.check.json` |
| `@felores/airtable-mcp-server` | 469 | 0 | needs credentials (not tested) | exits before handshake: `AIRTABLE_API_KEY environment variable is required` |
| `@regle/mcp-server` | 462 | 11 | **finding (low)** | all **11 tools** have an **empty description** — `regle-list-documentation`, `regle-get-documentation`, `regle-search-documentation`, … the model only sees parameter schemas; repo victorgarciaesgi/regle — see `findings/regle__mcp-server.check.json` |
| `frontrun-mcp-server` | 452 | 51 | clean (probed) |  |
| `@seline-analytics/mcp` | 441 | 0 | needs credentials (not tested) | exits before handshake: `Missing Seline API key. Pass as arg, set SELINE_API_KEY` |
| `@viberevert/mcp` | 440 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mcp-server-redmine` | 433 | 0 | needs credentials (not tested) | exits before handshake: `Set REDMINE_URL and REDMINE_API_KEY` |
| `@pebbletek/cribl-mcp` | 430 | — | needs credentials (not tested) | recheck 2026-12-26: `Required environment variable CRIBL_AUTH_TYPE is not set` |
| `qwksearch-mcp-server` | 420 | — | won't start (not tested) | recheck 2026-12-26: under Bun 1.3.3 crashes (`Cannot find module 'extract-webpage/url-to-content/url-to-content'`); under node 22 no initialize in 20 s |
| `secondbrainos-mcp-server` | 414 | 0 | won't start (not tested) | requires credentials as positional arguments: `Usage: secondbrainos-mcp USER_ID:USER_SECRET` |
| `@authn8/mcp-server` | 414 | 5 | clean (probed) |  |
| `osint-mcp-server` | 413 | 37 | clean (probed) |  |
| `reciteme-accessibility-mcp-server` | 409 | 11 | clean (probed) |  |
| `node-red-mcp-server` | 839 | 20 | **finding (low)** | all **20 tools** have an **empty description** (`server.tool(name, schema, handler)` omits it) — `get-flows`, `update-flows`, `inject`, `search-nodes`, … the model only sees the parameter schemas; repo karavaev-evgeniy/node-red-mcp-server — see `findings/node-red-mcp-server.check.json` |
| `@companygraph/mcp-server` | 839 | 0 | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@lishenxydlgzs/aws-athena-mcp` | 831 | 0 | needs credentials (not tested) | exits before handshake: `Error: OUTPUT_S3_PATH environment variable is required` |
| `@rockhopper-co/mcp-server` | 813 | 0 | needs credentials (not tested) | exits before handshake: device-grant sign-in fails (`HTTP 503`) / set `ROCKHOPPER_TOKEN` |
| `graphlit-mcp-server` | 799 | 71 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 71 tools (Graphlit MCP Server 1.0.0) |
| `deepl-mcp-server` | 798 | 0 | needs credentials (not tested) | exits before handshake: `DEEPL_API_KEY is not set` |
| `@raytio/mcp-server` | 798 | 0 | needs credentials (not tested) | exits before handshake: `Missing required configuration: agentUser.username, agentUser.password` |
| `@tirdad/mcp-server` | 762 | — | won't start (not tested) | recheck 2026-12-26 (90 s window): exits rc=0 with empty stderr before initialize |
| `@robinbowes/unifi-mcp` | 759 | 0 | needs credentials (not tested) | exits before handshake: `UNIFI_BASE_URL must be a valid URL; UNIFI_API_KEY is required` |
| `jaeger-mcp-server` | 758 | 4 | clean (probed) | with JAEGER_URL set (pointing at nothing) handshakes, 4 tools (0.1.0) |
| `@macroforge/mcp-server` | 749 |  | clean (probed) |  |
| `propstack-mcp-server` | 736 |  | clean (probed) |  |
| `@omnisocials/mcp-server` | 735 | 0 | needs credentials (not tested) | exits before handshake: `OMNISOCIALS_API_KEY environment variable is required` |
| `linkup-mcp-server` | 730 | 0 | won't start (not tested) | requires arguments: `node server.js server.host=localhost server.port=8080` |
| `@get-technology-inc/jamf-docs-mcp-server` | 730 |  | clean (probed) |  |
| `yazio-mcp` | 723 | 0 | needs credentials (not tested) | exits before handshake: `YAZIO_USERNAME and YAZIO_PASSWORD environment variables are required` |
| `@pubnub/mcp` | 718 |  | clean (probed) |  |
| `@guandata/guanbi-mcp-server` | 704 |  | clean (probed) |  |
| `@ycadence/mcp` | 700 | 0 | needs credentials (not tested) | exits before handshake: `set YCADENCE_URL and YCADENCE_API_KEY` |
| `zubeid-youtube-mcp-server` | 669 | 0 | needs credentials (not tested) | exits before handshake: `at least one YouTube API key is required` (`YOUTUBE_API_KEY`) |
| `narrarium-mcp-server` | 664 |  | clean (probed) |  |
| `@donotdev/mcp-server` | 658 |  | clean (probed) |  |
| `pg-mcp-server` | 657 | 0 | needs credentials (not tested) | exits before handshake: `Configuration validation failed: DATABASE_URL: Required` |
| `mcp-postgres` | 642 | 0 | needs credentials (not tested) | exits before handshake: cannot connect to a database (`DB_HOST` / `DB_USER` / `DB_PASSWORD` not set) |
| `@relay-org/relay-mcp` | 641 |  | clean (probed) |  |
| `@yjzf/mcp-server-yjzf` | 639 |  | clean (probed) |  |
| `@agent-infra/mcp-server-commands` | 635 |  | clean (probed) |  |
| `@r-huijts/strava-mcp-server` | 631 |  | clean (probed) |  |
| `plantuml-mcp-server` | 629 |  | clean (probed) |  |
| `@siemens/ix-mcp-vue` | 628 |  | clean (probed) |  |
| `@trycompai/mcp-server` | 625 | 491 | clean (probed) | `start --transport stdio` handshakes, 491 tools (CompAi 0.7.25) with no API key; the other subcommand `serve` is Streamable HTTP and the strongest guard shape in the transport audit: default `127.0.0.1:2718` (non-loopback refused), SDK Host check (`Invalid Host` → 403) and `Origin not allowed` 403 on a foreign Origin on every bind, `--host 0.0.0.0` makes an `apikey` request header mandatory (401 without it) while the Origin guard stays on, and the CLI `--apikey` is only leant to loopback clients (the header is a presence check; the CompAi API rejects a dummy key with 401) — `findings/trycompai-mcp-server.transport.txt` |
| `@lionchat/mcp-server` | 607 | 0 | needs credentials (not tested) | exits before handshake: `Error: LIONCHAT_API_TOKEN is required` |
| `@openmbee/opensysml-mcp` | 605 |  | clean (probed) |  |
| `@ezmodo/mcp-server` | 594 |  | clean (probed) |  |
| `@ibm/ibmi-mcp-server` | 593 |  | clean (probed) |  |
| `mcp-server-sqlite-npx` | 592 | 0 | won't start (not tested) | requires an argument: `Usage: mcp-server-sqlite-npx <database-path>` |
| `@deepseek-ai/dsh-cua-mcp` | 305,092 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@pnp/cli-microsoft365-mcp-server` | 2,909 | 4 | clean (probed) |  |
| `@pandanpc/mcp-server` | 1,867 | 84 | clean (probed) |  |
| `@hugeicons/mcp-server` | 1,857 | 6 | clean (probed) |  |
| `@crscreditapi/finstack-mcp-server` | 1,765 | 26 | clean (probed) |  |
| `@octanejs/mcp-server` | 1,734 | — | won't start (not tested) | recheck 2026-12-26: exits rc=0, stderr empty |
| `@procedures/mcp-dev-tools` | 1,674 | 154 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 154 tools (serverInfo impl-mcp-dev 1.0.0) |
| `@zeplin/mcp-server` | 1,599 | 4 | clean (probed) |  |
| `affine-mcp-server` | 1,572 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@clipwright/mcp-server` | 1,561 | — | needs credentials (not tested) | exits before handshake: `CLIPWRIGHT_API_KEY env var is required` |
| `hand-mcp` | 1,508 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `@siemens/ix-mcp` | 1,497 | 2 | clean (probed) |  |
| `@angelogiacco/elevenlabs-mcp-server` | 1,473 | 620 | clean (probed) |  |
| `@dialpad/dialtone-mcp-server` | 1,457 | 7 | clean (probed) |  |
| `@floriscornel/teams-mcp` | 1,452 | 31 | clean (probed) |  |
| `@playcanvas/editor-mcp-server` | 1,449 | 130 | clean (probed) |  |
| `@sinch/mcp` | 1,433 | 59 | clean (probed) |  |
| `@karakeep/mcp` | 1,426 | 30 | clean (probed) |  |
| `finimpulse-mcp-server` | 1,392 | 46 | clean (probed) |  |
| `@decodo/mcp-server` | 1,387 | — | needs credentials (not tested) | exits before handshake: `env DECODO_API_KEY missing` |
| `momen-mcp` | 1,361 | 52 | not a finding (by design) | `fetch_api_doc` fetches a web page/spec by the URL you give it — fetching the page URL you hand it is the tool's job (`net.ssrf_localhost`), like `@websearch/mcp` — see `findings/momen-mcp.check.json` |
| `@apono-io/apono-mcp` | 1,303 | — | won't start (not tested) | requires an argument: `required flag(s) "agent-type" not set` |
| `supabase-mcp` | 1,270 | — | needs credentials (not tested) | exits before handshake: crashes in `validateSupabaseUrl` without a Supabase project URL / key |
| `@agent-infra/mcp-server-browser` | 1,269 | 21 | not a finding (by design) | browser automation server: `browser_navigate` and `browser_new_tab` opened a loopback URL given in arguments — navigating to the URL you hand it is the tool's job (`net.ssrf_localhost`), like the Playwright MCP servers — see `findings/agent-infra__mcp-server-browser.check.json` |
| `@alchemy/mcp-server` | 1,253 | 97 | clean (probed) |  |
| `debreu-mcp` | 1,213 | — | needs credentials (not tested) | exits before handshake: `Error: DEBREU_API_KEY environment variable is required` |
| `@didit-protocol/mcp-server` | 1,202 | 233 | clean (probed) |  |
| `conductor-node-mcp` | 926 | — | needs credentials (not tested) | exits before handshake: asks for an API key from the Conductor dashboard |
| `@sharpe-terminal/mcp-server` | 921 | 45 | clean (probed) |  |
| `@rushstack/mcp-server` | 886 | — | won't start (not tested) | requires an argument: `Please provide workspace root path as the first argument` |
| `@milaboratories/pl-mcp-server` | 879 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `hyperbrowser-mcp` | 875 | 10 | clean (probed) |  |
| `@zeroheight/mcp-server` | 871 | — | needs credentials (not tested) | exits before handshake: OAuth browser login (`auth.zeroheight.com/oauth/authorize`) |
| `electron-mcp-server` | 870 | — | won't start (not tested) | launcher script fails under sh: `Syntax error: "(" unexpected` |
| `@testingbot/mcp-server` | 862 | 71 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 71 tools (1.5.5) |
| `@greynoise/greynoise-mcp-server` | 852 | — | needs credentials (not tested) | exits before handshake: `API_KEY is required. Set it as an environment variable.` |
| `jira-mcp-server` | 1,198 | — | timeout (not tested) | recheck 2026-12-26 (90 s window + 60 s warm retry): timeout waiting for initialize, stderr empty |
| `@kaneo/mcp` | 1,182 | 41 | clean (probed) |  |
| `@infomaniak/mcp-server-mail` | 1,178 | — | needs credentials (not tested) | exits before handshake: `Please set MAIL_TOKEN environment variable` |
| `@preceptai/mcp-server` | 1,165 | 14 | clean (probed) |  |
| `fsb-mcp-server` | 1,151 | 72 | clean (probed) |  |
| `mcp-linear` | 1,146 | — | needs credentials (not tested) | exits before handshake: `LINEAR_API_KEY environment variable is required` |
| `@mokoenterprises/mokowindows-mcp` | 1,138 | 82 | not a finding (by design) | desktop automation server (82 tools incl. `windows_execute` shell): `windows_file_read` read and `windows_file_write` wrote paths outside the probe's sandbox root (`fs.read_escape`, `fs.write_escape`) — a machine-wide Windows desktop tool with no allowed-directory boundary by design, same category as desktop-commander |
| `@agent-infra/mcp-server-filesystem` | 1,113 | — | won't start (not tested) | requires an argument: `Usage: mcp-server-filesystem --allowed-directories <allowed-directories>` |
| `@tacitai/mcp-server` | 1,097 | 1 | clean (probed) |  |
| `mcp-devices` | 1,093 | 15 | clean (probed) |  |
| `@withpica/mcp-server` | 1,091 | 3 | clean (probed) |  |
| `openrouter-mcp` | 1,082 | — | needs credentials (not tested) | exits before handshake: `OPENROUTER_API_KEY environment variable is required` |
| `@coaspe/sap-abap-mcp` | 1,080 | 5 | clean (probed) |  |
| `@air/mcp` | 1,077 | — | needs credentials (not tested) | exits before handshake: `AIR_API_KEY environment variable is required` |
| `imap-mcp-server` | 1,073 | 40 | clean (probed) |  |
| `@firfi/huly-mcp` | 1,066 | — | needs credentials (not tested) | exits before handshake: `ConfigError: SchemaError(Expected string at ["HULY_URL"])` |
| `@open-wa/mcp` | 1,053 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `shadcn-ui-mcp-server` | 1,046 | 4 | clean (probed) |  |
| `@dynatrace-oss/dynatrace-managed-mcp-server` | 1,029 | — | won't start (not tested) | recheck 2026-12-26: bare stdio start exits rc=1, stderr empty; `--help` prints usage (1.0.0, npm latest 2.0.0) |
| `appium-mcp-server` | 993 | — | timeout (not tested) | no output within 40 s; timeout waiting for initialize |
| `@ffschrattenecker/tm1-mcp-server` | 990 | 56 | clean (probed) |  |
| `zd-mcp-server` | 982 | — | needs credentials (not tested) | exits before handshake: `Missing required environment variables: ZENDESK_EMAIL, ZENDESK_TOKEN, ZENDESK_SUBDOMAIN` |
| `planko-mcp-server` | 980 | — | needs credentials (not tested) | exits before handshake: `Fatal: PLANKO_API_KEY environment variable is required.` |
| `microsandbox-mcp` | 975 | 70 | clean (probed) |  |
| `arca-mcp` | 970 | — | needs credentials (not tested) | exits before handshake: `ARCA_API_KEY environment variable is required` |
| `@yoda.digital/gitlab-mcp-server` | 968 | — | needs credentials (not tested) | exits before handshake: `GITLAB_PERSONAL_ACCESS_TOKEN environment variable is not set` |
| `@master/css-mcp` | 968 | — | won't start (not tested) | crashes on import: `SyntaxError: Unexpected identifier 'tooling'` in `dist/manifest-query.js` (`using` syntax Node 22 cannot parse) |
| `@websearch/mcp` | 967 | 3 | not a finding (by design) | web search/fetch server: `web_fetch` fetched a loopback URL given in arguments — fetching the page URL you hand it is the tool's job (`net.ssrf_localhost`), like markitdown-mcp |
| `mikromcp` | 966 | 140 | clean (probed) |  |
| `godot-mcp-server` | 964 | 71 | clean (probed) |  |
| `fileditor-mcp` | 962 | 7 | clean (probed) |  |
| `@isnow890/naver-search-mcp` | 961 | — | needs credentials (not tested) | exits before handshake: asks for `NAVER_CLIENT_ID` / `NAVER_CLIENT_SECRET` |
| `@americancloud/mcp` | 957 | — | needs credentials (not tested) | exits before handshake: `Missing credential. Set AMERICANCLOUD_API_TOKEN …` |
| `code-review-mcp-server` | 952 | 7 | clean (probed) |  |
| `wikipedia-mcp` | 949 | 2 | **finding (low)** | both tools (`search`, `readArticle`) have an **empty description** — the model has nothing to choose by; repo timjuenemann/wikipedia-mcp — see `findings/wikipedia-mcp.check.json` |
| `dingtalk-mcp` | 949 | — | needs credentials (not tested) | exits before handshake: prints a `.env` example asking for `DINGTALK_Client_ID` / `DINGTALK_Client_Secret` |
| `@ai-dossier/mcp-server` | 8,557 | 10 | clean (probed) | |
| `@aibtc/mcp-server` | 2,880 | 306 | clean (probed) | |
| `@siemens/ix-mcp-angular` | 2,246 | 2 | clean (probed) | |
| `hourei-mcp-server` | 2,025 | 3 | clean (probed) | |
| `targetprocess-mcp-server` | 1,967 | 87 | clean (probed) | |
| `illustrator-mcp-server` | 1,859 | 68 | clean (probed) | |
| `square-mcp-server` | 1,741 | 3 | clean (probed) | |
| `mcp-mailtrap` | 1,713 | 134 | clean (probed) | |
| `bugsnag-mcp-server` | 1,550 | 11 | clean (probed) | |
| `open-meteo-mcp-server` | 1,400 | 17 | clean (probed) | |
| `@makeplane/plane-mcp-server` | 1,132 | 47 | clean (probed) | |
| `@taskade/mcp-server` | 1,016 | 73 | clean (probed) | |
| `@lonyi/lloom-mcp` | 3,945 | 14 | clean (probed) | dotted tool names re-checked against the MCP spec (dots are allowed); earlier probe false positive fixed |
| `terraform-mcp-server` | 1,382 | 10 | **finding (medium)** | `tools/call` for a tool that is not in `tools/list` returns a normal JSON-RPC **result** (no `isError`) with text `{"status":"error","error":"Unknown tool: …"}` instead of `-32602` — same contract break as asana#69 — see `findings/terraform-mcp-server.check.json` |
| `@rsdoctor/mcp-server` | 6,406 | 15 | **finding (low)** | tool `get_duplicate_packages` has an empty description — see `findings/rsdoctor__mcp-server.check.json` |
| `@mozilla/firefox-devtools-mcp` | 4,078 | 37 | not a finding (by design) | browser automation server: `new_page` / `navigate_page` fetched a loopback URL given in arguments — that is the tool's job (`net.ssrf_localhost`); no transport finding |
| `@scavio/mcp-server` | 9,950 | — | needs credentials (not tested) | exits before handshake: `SCAVIO_API_KEY is required for stdio transport` |
| `@bli-cockpit/memory-mcp` | 7,099 | — | needs credentials (not tested) | exits before handshake: `session_file_missing: This machine is not paired with Tower. Run cockpit login once` |
| `@mailgun/mcp-server` | 5,694 | — | needs credentials (not tested) | exits before handshake: `MAILGUN_API_KEY environment variable is required` |
| `@agentmesh-md/mcp-server` | 2,928 | — | needs credentials (not tested) | exits before handshake: `missing required environment variable AGENTMESH_API_KEY` |
| `@line/line-bot-mcp-server` | 1,578 | — | needs credentials (not tested) | exits before handshake: asks for `CHANNEL_ACCESS_TOKEN` before handshake |
| `unsplash-mcp-server` | 1,506 | — | needs credentials (not tested) | exits before handshake: `FATAL: UNSPLASH_ACCESS_KEY environment variable is not set` |
| `vercel-mcp` | 1,326 | — | needs credentials (not tested) | exits before handshake: `Missing Vercel API key` |
| `@onozaty/redmine-mcp-server` | 1,248 | — | needs credentials (not tested) | exits before handshake: `REDMINE_URL environment variable is not set` |
| `@infisical/mcp` | 1,157 | — | needs credentials (not tested) | exits before handshake: `INFISICAL_UNIVERSAL_AUTH_CLIENT_ID or …_CLIENT_SECRET is not set` |
| `crypto-wallet-mcp` | 2,777 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `iobroker.mcp` | 1,628 | — | won't start (not tested) | no executable after install — `npm error could not determine executable to run` |
| `mcp-qwen-cli` | 12,836 | 3 | clean (probed) | recheck 2026-12-26 (90 s window): stdio → 3 tools (mcp-qwen-cli 0.4.0) |
| `@henkey/postgres-mcp-server` | 3,614 | 18 | clean (probed) | recheck 2026-12-26: handshake ok without a Postgres URL — 18 tools (postgresql-mcp-server 2.0.0) |
| `@ankimcp/anki-mcp-server` | 2,731 | — | timeout (not tested) | recheck 2026-12-26 (90 s window): still no initialize, stderr empty |
| `@hasna/mementos` | 59,463 | 23 | **finding (low)** | *0.17.11: `mementos-mcp` defaults to Streamable HTTP on `127.0.0.1:8867` (stdio only with `--stdio`; fails closed without a credential or `HASNA_MEMENTOS_LOCAL=1`) with no inbound auth and no Host/Origin check: `Host: evil.example` -> same 200 `initialize`, anonymous `memory_save`/`memory_list` read and wrote the local SQLite store, 23 core tools; in local mode it auto-spawns `mementos-serve` on `127.0.0.1:19428` whose `GET /api/memories` is anonymous for any Host, writes 401 without a key / 403 on foreign Host, CORS allowlist `http://localhost:19428`; `MEMENTOS_HOST=0.0.0.0` binds all interfaces with no warning and serves anonymous reads to the LAN; DNS-rebinding precondition; package repo github.com/hasna/apps 404, report to maintainer pending (mailbox send blocked) — see `findings/mementos-mcp.transport.txt`* |
| `@agimon-ai/po-mcp-proxy` | 14,714 | 2 | **finding (low)** | *0.0.1-alpha.307: `mcp-serve -t http` binds `localhost` (127.0.0.1) and serves the modern 2026-07-28 `/mcp` with no client auth and no Host/Origin check (`Host: evil.example` and foreign `Origin` -> same 200 `server/discover`; anonymous `tools/call use_tool` ran a proxied downstream echo tool; 2 tools in meta mode; 2025-era `initialize` rejected 400; `/admin/shutdown` needs a token -> 401); `--host 0.0.0.0` binds all interfaces with no warning and the LAN IP answers `server/discover` + `tools/call` anonymously; HTTP is opt-in (stdio default); DNS-rebinding precondition; repo github.com/AgiFlow/po 404, report to maintainer pending (mailbox send blocked) — see `findings/po-mcp-proxy.transport.txt`* |
| `@fangjunjie/ssh-mcp-server` | 7,921 | 10 | clean (probed) | 2.0.2: stdio default; opt-in `--mcp-transport http` binds `127.0.0.1:3000`, requires single allowed `Host` (foreign -> 403 Invalid Host) and same-origin `Origin` (foreign -> 403 Invalid Origin); no bearer token by default with startup warning, `--http-token` -> 401 without Bearer; `--http-host 0.0.0.0` warns loudly and still rejects foreign Host |
| `@roarkanalytics/sdk-mcp` | 8,476 | 2 | **finding (low)** | *7.0.0: stdio default; opt-in `--transport http` without OAuth calls `app.listen(port)` -> binds `*:3000` (`ss` `*:8855`), no `--host` flag, no warning; no `Authorization` -> `initialize`/`tools/list` 200 (2 tools: `execute`, `search_docs`), `Host: evil.example` -> 200, `cors({origin:true})` reflects any `Origin` (`Access-Control-Allow-Origin: http://evil.example`); with `ROARK_API_BEARER_TOKEN` in env the SDK uses it for anonymous callers (LAN `search_docs` returned results; `execute` passed client init, stopped only at missing Deno); OAuth mode (`--oauth-issuer` + `--oauth-resource-base-url`) -> 401 Missing bearer token + WWW-Authenticate; issue roarkhq/mcp-roark-analytics#587 — see `findings/roark-sdk-mcp.transport.txt`* |
| `creem` | 72,876 | 97 | **finding (low)** | *2.7.0: stdio default; opt-in `mcp start --transport sse` binds `127.0.0.1:2718` (`--port` default 2718, no `--host`) and runs `localhostHostValidation()` (`Host: evil.example` -> 403 Invalid Host, `Host: localhost.:8861` -> 403); no client auth, no CORS header (`Origin: http://evil.example` on `GET /sse` -> 200 SSE endpoint; `OPTIONS /message` -> 200 `Allow: POST`, no `Access-Control-*`); one unauthenticated `POST /message` while no SSE session is active is an unhandled rejection -> process exits (`Error: Server transport not initialized`; after an SSE client disconnects: `Error: SSE connection not established`), and `Content-Type: text/plain` is enough (cross-origin browser no-cors POST shape); with a session open `initialize` -> 202 (`Creem` 2.7.0, 2025-03-26), `tools/list` -> 97 tools, wrong-session `{}` -> 400; SECURITY.md forbids public issues -> private report drafted, not sent (mailbox unavailable) — see `findings/creem.transport.txt`* |
| `@hostinger/mcp` | 375,861 | 7 | **finding (low)** | *13.2.0: stdio default; opt-in `--http` (refuses to start without `HOSTINGER_API_TOKEN` in env) starts one Streamable HTTP listener on `127.0.0.1:8100` (`--host` default 127.0.0.1, `--port` default 8100) with no inbound auth and no Host/Origin check: `initialize` with `Host: evil.example` and `Origin: http://evil.example` -> 200 + `mcp-session-id`, every response carries `Access-Control-Allow-Origin: *`, `OPTIONS /` from any Origin -> 204; 7 meta-tools (`search`, `execute-read`, `execute-write`, `execute-destructive`, `multi-execute-*`) front 616 Hostinger API operations; anonymous `tools/call search` returned catalog results and `execute-read vps_virtual-machines_list` reached the Hostinger API with the process env token (dummy token -> upstream 401); one shared transport -> first `initialize` wins, later ones 400 Server already initialized; `--host 0.0.0.0` binds all interfaces with no warning and the LAN interface answers `initialize`; README shows `--http --host 0.0.0.0 --port 8150`; issue hostinger/mcp#87 — see `findings/hostinger-mcp.transport.txt`* |
| `agent-device` | 1,733,339 | 65 | clean (probed) | *0.22.20: `agent-device mcp` is stdio-only (65 tools, serverInfo agent-device 0.22.20) with no listener; opt-in `agent-device proxy` starts or reuses a local HTTP daemon (`127.0.0.1:<ephemeral>`) and binds `127.0.0.1:8891` (default `--host 127.0.0.1`, `--port 0`): `/rpc`, `/upload*`, `/artifacts` without the 64-hex bearer token printed at startup -> `401 Invalid proxy token` (token not accepted in the URL query; `x-agent-device-token` header also accepted); the spawned daemon (127.0.0.1:40913) answers `/rpc`, `/upload`, `/artifacts` without the 48-hex token from mode-0600 `daemon.json` -> `401 Invalid token`; `/health` is unauthenticated on both (documented; discloses version, instanceId, hostArch, capabilities); no CORS headers (`OPTIONS` -> 404); arbitrary `Host`/`Origin` accepted only with a valid token; `--host 0.0.0.0` binds all interfaces with no warning (token then over plain HTTP); note `NOTES/agent-device-proxy-token-gated.md` |
| `@aashari/mcp-server-atlassian-bitbucket` | 15,987 | 6 | clean (probed) | *3.1.1: stdio default; opt-in `TRANSPORT_MODE=http` (only `PORT` configurable, default 3000; `const HOST = '127.0.0.1'` hard-coded, no host flag/env) binds `127.0.0.1:8871` and enforces an Origin allowlist (localhost/127.0.0.1/[::1], any port) -> 403 `Invalid origin for MCP server` for foreign `Origin`, `Origin: null` and `localhost.evil.com`-style prefixes on `initialize`, `tools/list` and `OPTIONS` preflight; no inbound credential (bogus `Authorization` ignored; tools run with the env Atlassian token: anonymous `bb_get /user` reached `api.bitbucket.org` and got 401 from the dummy token); `Host` not validated (foreign Host + no Origin -> 200); CORS reflects only loopback origins that passed the guard; 6 tools (bb_get/post/put/patch/delete/clone); 1 MB body -> 413; session TTL 30 min; note `NOTES/bitbucket-mcp-origin-guarded.md` |
| `cls-mcp-server` | 1,845 | 20 | not a finding (by design) | *1.4.2 (fix for Tencent/cls-mcp-server#29; PR #31 merged 2026-12-29, published 2026-12-29T03:42Z): stdio default (opens nothing); `TRANSPORT=http` / `TRANSPORT=sse` still `app.listen(port)` with no host -> probed `ss` `*:7351` / `*:7353` (documented remote-deployment design; no `HOST` env); `MCP_AUTH_TOKEN` optional (unset -> one warning line, then anonymous `initialize`/`tools/list` 200, 20 tools using env `TENCENTCLOUD_SECRET_ID`/`SECRET_KEY`); optional `MCP_ALLOWED_ORIGINS` (default off) -> `Origin` not listed / `null` -> 403 JSON-RPC envelope before token auth (`https://evil.example`, `http://localhost:5173`, `null` -> 403; listed -> 401 without token / 200 with token; no Origin -> 401 / 200; `/health` 200 always; `/mcp`, `OPTIONS` preflight and SSE `/sse` all 403); 4.3 MB body -> 413 JSON `-32600` `Request body too large.` and malformed JSON -> 400 `-32700` (no stack, no install path; was HTML + stack); `Host` not checked (README: gateway's job); token set -> 401 + `WWW-Authenticate: Bearer realm="cls-mcp-server"` — see `findings/cls-mcp-server.transport.txt`* |
| `arc-1` | 4,966 | 9 | clean (probed) | *1.13.2: SAP ABAP MCP server + CLI (MIT, repo `arc-mcp/arc-1`, 303 stars; 4 bins; 192 packages/101M installed); default `SAP_TRANSPORT=stdio` opens nothing; `SAP_TRANSPORT=http-streamable` **refuses to start** without `ARC1_API_KEYS` (profile-scoped bearer), `SAP_OIDC_ISSUER`/`SAP_OIDC_AUDIENCE`, or `SAP_XSUAA_AUTH=true` (throws: `HTTP transport requires ARC-1 authentication ... For local/dev-only unauthenticated HTTP, set ARC1_ALLOW_HTTP_NO_AUTH=true explicitly.`); the only open listener is the explicitly named `ARC1_ALLOW_HTTP_NO_AUTH=true` (logs `"auth":"NONE (open)"`, still binds `0.0.0.0:8862` by default); with a dummy viewer key: `ss` `LISTEN 0.0.0.0:8861` (default `0.0.0.0:8080`, narrowable with `--http-addr 127.0.0.1:PORT`), helmet headers on `/health`, `/mcp` rate limit 600/min/IP (`RateLimit` headers seen), no/wrong bearer -> 401 + `WWW-Authenticate: Bearer error="invalid_token"` on `/mcp` incl. OPTIONS, `GET /mcp` 401, `GET /` 404; valid bearer -> `initialize` 200 SSE (`serverInfo arc-1 1.13.2`, protocol 2025-03-26) + `tools/list` 9 tools (`SAPRead`, `SAPSearch`, `SAPNavigate`, `SAPLint`, `SAPDiagnose`, `SAPContext`, `SAPManage`, `SAPTransport`, `SAPGit`); `Origin: http://evil.example` / `Host: evil.example` -> 200, no 403 and no `Access-Control-Allow-Origin` (CORS off by default; `ARC1_ALLOWED_ORIGINS` opt-in exact match); body cap 4 MB default; no issue (clean) — see `findings/arc-1.transport.txt`* |
| `@linqapp/sdk-mcp` | 8,790 | 2 | **finding (medium)** | *0.94.0: official Linq API V3 MCP server (Stainless-generated, Apache-2.0, repo `linq-team/linq-node` `packages/mcp-server`, 4 stars); stdio default; opt-in `--transport http` calls `app.listen(port)` with no host -> `ss` `*:8861` / `*:8862` / `*:8863` / `*:8864` (default port 3000, no `--host` flag; only `--socket` alternative); **no inbound auth of any kind**: anonymous `POST /` `initialize` / `tools/list` 200 SSE (2 tools: `execute`, `search_docs`) with no `Authorization` (the README Bearer header is the caller's own upstream Linq key, `parseClientAuthHeaders(req, false)`); with `LINQ_API_V3_API_KEY` in env (or `~/.linq/config.json` from `linq login`, loaded into env at startup) an anonymous `tools/call execute` runs and `client.apiKey` is the server's key (`dummy-linq-k`); the Deno worker gets bare `--allow-net` + `--allow-env` + `process.env`, so caller code reads `Deno.env.get("LINQ_API_V3_API_KEY")` and `await fetch('http://127.0.0.1:8862/health')` -> `STATUS:200 BODY:OK` (README claims sandbox has no web access); `x-stainless-mcp-client-envs` injects worker env over the server's (`val:injected-b`), `x-stainless-mcp-client-permissions: {"blocked_methods":[]}` clears `--code-blocked-methods chats.create` (blocked without the header, runs with it); caller `Authorization: Bearer` is honoured when sent; `Host: evil.example` / `Origin: http://evil.example` -> 200, no 403, no `Access-Control-Allow-Origin`; `OPTIONS /` -> 200 `DELETE, GET, HEAD, POST`; `GET /health` 200 `OK`; `GET`/`DELETE /` 405; `serverInfo` version `0.93.0` in package 0.94.0; SECURITY.md -> private report to security@stainless.com drafted, no public issue — see `findings/linq-sdk-mcp.transport.txt`* |
| `@olaservo/forge-mcp-server` | 4,230 | 28 | clean (probed) | *0.7.0: Forge (Card-Forge) MCP seat server (MIT, repo `olaservo/forge-mcp-server`, 1 star, node >=24; 93 files; no SECURITY.md); stdio default opens nothing; `forge-mcp-server http` (alias `streamableHttp`) or `FORGE_MCP_PORT` (default 3080) in stdio mode binds `127.0.0.1:<port>` (`FORGE_MCP_HOST` default `127.0.0.1`, no `--host`/`--port` flags) and runs `hostHeaderValidation([host, "localhost", "127.0.0.1", ...FORGE_MCP_ALLOWED_HOSTS])` **before** routing and auth: `Host: evil.example`, `Host: evil.example:8865`, `Host: 127.0.0.1.evil.example:8865`, `Host: 127.0.0.1@evil.example`, `Host: [::1]:8865` -> 403 `Invalid Host`; `Host: localhost:8865` / `Host: 127.0.0.1` -> 200; no token -> anon `initialize` 200 SSE (`serverInfo forge-mcp-server 0.7.0`) + `tools/list` 28 tools (`forge_status`, `forge_connect`, `forge_host`, `forge_game_act`, …), log line `(no authentication)`; `FORGE_MCP_TOKEN` -> every `/mcp` request incl. `OPTIONS` and `GET`/`DELETE` is 401 + `WWW-Authenticate: Bearer` without/with wrong bearer (`Bearer nope`, wrong length, `x-forge-principal` alone), 200 SSE with `Bearer <token>` (case-insensitive scheme, sha256 + timingSafeEqual), right token + `Host: evil.example` -> 403; `Origin: http://evil.example`/`null` -> 200 but no Access-Control-Allow-Origin, `OPTIONS` -> 405 `Allow: POST` (401 without token), `text/plain`/form/no Content-Type -> 415 `Content-Type must be application/json` (no preflight-free cross-site POST), `GET /` -> 404 `forge-mcp-server: POST /mcp`, `POST /mcp/../mcp` and `/mcpXYZ` -> 404; `FORGE_MCP_HOST=0.0.0.0` -> `ss` `0.0.0.0:8867`/`0.0.0.0:8868` but foreign `Host` still 403; README Security section states the no-token loopback default and warns on `FORGE_MCP_HOST`; compat notes: `Origin` not allowlisted (no ACAO), `Host: [::1]:port` 403, initialize asking 2026-07-28 answered 2025-11-25; Windows `launcher/page.ps1` HttpListener is loopback + random 32-hex path token (read only); not probed: Forge/bridge tools, `forge_host`, helper/copilot transports, webhooks — see `findings/forge-mcp-server.transport.txt`* |
| `@2kw/ai-mcp-server` | 7,432 | 210 | clean (probed) | *8.10.2: 2kw.ai MCP server (npm; license "SEE LICENSE IN LICENSE"; homepage `2kw.ai`, **no `repository` field**; 4 files, 60,968-byte tgz; `engines.node >=18.20.8`; bins `2kw-mcp`, `backbone-mcp`; 210 tools on `tools/list`, npm text says 199); default stdio opens nothing (no listening socket for its pid); opt-in `MCP_TRANSPORT=http` (`MCP_HTTP_PORT` default 3100) calls `http.createServer(...).listen(port, host)` with `host = MCP_HTTP_HOST \|\| "127.0.0.1"` → `ss` `127.0.0.1:8871`; `MCP_HTTP_HOST=0.0.0.0` **without** `MCP_HTTP_TOKEN` → process exits rc 1 (`MCP_HTTP_HOST=0.0.0.0 is not a loopback address: set MCP_HTTP_TOKEN so every /mcp request needs a bearer token`), nothing listening; no token → each `/mcp` request's `Host` must be exactly `localhost`, `127.0.0.1` or `[::1]` plus the bound port (`Host: localhost:8871`, `Host: [::1]:8871` → 200 SSE; `Host: evil.example`, `evil.example:8871`, `localhost` (no port), `127.0.0.1:9999`, `127.0.0.1.evil.example:8871`, `127.0.0.1@evil.example:8871` → 403 `Forbidden`) and a present `Origin` must be a loopback http(s) origin (`Origin: http://evil.example`, `null` → 403; `http://localhost:8871`, `https://127.0.0.1` → 200); anonymous `initialize` 200 SSE (echoes 2025-06-18 / 2024-11-05), `tools/list` 210 tools (`2kw_chat`, `2kw_create_response`, …, `2kw_get_api_docs`); `MCP_HTTP_TOKEN` set → every `/mcp` request incl. `GET`/`DELETE`/`OPTIONS` is 401 + `WWW-Authenticate: Bearer` without the exact `Authorization: Bearer <token>` (`timingSafeEqual` over sha256; lowercase `bearer` → 401; `?token=` → 401; right token → 200 SSE); token mode skips Host/Origin check (right bearer + `Host: evil.example` → 200), and with `MCP_HTTP_HOST=0.0.0.0` + token `ss` `0.0.0.0:8874` no-auth → 401; no CORS headers (`OPTIONS` → 403 on foreign Origin, 405 `Allow: POST` on loopback origin), `text/plain`/form/no Content-Type → 415, `Accept: */*` → 406; `GET /` → 404, `/mcpXYZ` → 404, `/mcp/` → 404, `/mcp?x=1` → 200; unauthenticated `/health` → 200 `{"status":"ok"}` for GET and POST; not probed: the 210 tools (call `api.2kw.ai` with the caller's `AI_2KW_API_KEY`), legacy `BACKBONE_*` env names — see `findings/2kw-ai-mcp-server.transport.txt`* |
| `@phren/cli` | 7,133 | 68 | clean (probed) | *0.4.17: `alaarab/phren` knowledge layer (npm; MIT; 1,476 files, 6.68 MB tgz; `engines.node >=22.19.0`; bin `phren`; tarball `dist/` has `StdioServerTransport` only, 0 hits for Streamable/SSE HTTP transports); `phren <phrenPath>` / `phren mcp`: stdio-only — `ss -ltnpH` and `ss -tanpH` for its pid show **0 listeners, 0 TCP sockets**; `initialize` echoes 2025-06-18, `tools/list` 9 tools in the default `core` profile (by client name: `claude-code`/`codex` -> 4 lean, `cursor`/unknown -> 9; `PHREN_MCP_PROFILE=full` -> 68, `=small` -> 2; npm text says 81); unknown tool -> `isError:true` `-32602`; optional `phren web-ui` binds `127.0.0.1` only, 401 without the per-run `?_auth=<uuid>` token (200 with it, nonce CSP); phone bridge uses a UNIX socket, LAN `pair` server is a separate code+approval flow; not in the socket table below as a finding source; see NOTES/phren-cli-stdio-only-web-ui-token.md; `SECURITY.md` requires private reports (clean, nothing sent) |
| `@pinepaper.studio/mcp-server` | 2,762 | 185 | clean (probed) | *1.7.15: PinePaper Studio CLI + MCP server (npm; MIT; repo `pinepaper/mcp-server`, 9 stars; 1,463 files, 3.43 MB tgz, zero dependencies, node >=22.13.0; bin `pinepaper-mcp`; `dist/` has the package's own `StdioServerTransport` only, 0 hits for Streamable/SSE HTTP transports or any `--transport`/`--http`/`--port` flag); `pinepaper-mcp` (default): stdio-only — `ss -ltnpH`/`-tanpH`/`-lunpH` for its pid show **0 listeners, 0 TCP, 0 UDP**; `initialize` echoes 2025-06-18, `serverInfo` `pinepaper-mcp` `1.7.15+fc542af`; `tools/list` 5 tools in default `draw` toolkit (`PINEPAPER_TOOLKIT=full` -> 185, `minimal` -> 20, `core` -> 53; CLI text says 189); unknown tool -> normal result with `UNKNOWN_TOOL`; every HTTP server in the package is a loopback-literal ephemeral helper `listen(0, '127.0.0.1')` (draw editor server: 24-byte secret path + Host/Origin gate; pinned browser proxy: `checkUrl()` per target); no LAN pairing; see NOTES/pinepaper-mcp-server-stdio-only-loopback-helpers.md; `SECURITY.md` accepts only GitHub private vulnerability reporting (clean, nothing sent) |
| `@automattic/mcp-wordpress-remote` | 16,768 | — | clean (probed) | *0.5.6: Automattic's stdio↔HTTP pass-through proxy for a WordPress MCP endpoint (npm; MIT; repo `Automattic/mcp-wordpress-remote`, 191 stars, 8 open issues, pushed 2026-12-26; published 2026-12-02; single bundled `dist/proxy.js`, 6.3 MB unpacked, 10 runtime deps; bin `mcp-wordpress-remote`; node >=18); MCP is stdio-only — `StdioServerTransport` locally + `StreamableHTTPClientTransport` to the remote site; the only `.listen(` in own code is the OAuth callback server (`app.listen(port, OAUTH_HOST)`), default `OAUTH_HOST=127.0.0.1`, ephemeral port, alive only during one authorization attempt: `node dist/proxy.js` (default) → **0 listeners, 0 TCP, 0 UDP** for its pid; with a fake authorization server + `OAUTH_ENABLED=true`, `initialize` triggers 401 → discovery → `POST /register` → listener `127.0.0.1:45273` (ephemeral); `GET /oauth/health` Host `evil.example` → 403, Host `localhost` → 403, `GET /oauth/health` own Host → 200; `POST /oauth/callback` foreign Origin → 403; wrong `state` (with or without Origin) → 400 `Invalid callback state`; `POST /oauth/tokens` (implicit-only) → 404; server stopped with the flow.* |
| `@infimind/image-mcp-cli` | 51,555 | 17 | clean (probed) | *1.0.9: `infimind` Ecommerce Generator MCP CLI (npm; MIT; **no `repository` field**; 103,079 B / 26 files; single runtime dep `dotenv`; bin `ecommerce-mcp` → `dist/cli.js`); stdio-only — hand-rolled newline JSON-RPC over `readline(process.stdin)` (not the MCP SDK), 0 hits for `.listen(`/`createServer`; refuses to start without `MCP_TOKEN` (rc 1); with a token + fake API: pid **0 listeners, 0 TCP, 0 UDP**; `initialize` → `ecommerce-generator-mcp` 1.0.9 (protocol 2025-06-18), `tools/list` 17 tools after one outbound `POST ${API_URL}/api/mcp/verify` (`{token}` in the JSON body); `tools/call get_user_credits` → `POST /api/mcp/credits` → 404 → `-32603`; closing stdin → rc 0 — see `findings/infimind-image-mcp-cli.transport.txt`* |
| `hlims-mcp` | 18,610 | — | clean (probed) | *1.0.0: HLIMS (硬件中心实验室信息管理系统) stdio proxy for a remote HLIMS MCP endpoint (npm; MIT; **no `repository` field**; 5,002 B / 3 files, `src/index.js` 93 lines; single dep `@modelcontextprotocol/sdk`; bin `hlims-mcp` → `src/index.js`); stdio-only — `Server` + `StdioServerTransport` locally, `Client` + `StreamableHTTPClientTransport` to `HLIMS_MCP_URL` (or `argv[2]`), 0 hits for `.listen(`/`createServer`; no URL → rc 1; unreachable remote → rc 1 `fetch failed`; with a fake Streamable HTTP remote: pid **0 listeners, 2 TCP (outbound client connections to the remote), 0 UDP**; `initialize` → `hlims-mcp` 1.0.0 (echoes protocol), remote saw `initialize` (protocol 2025-11-25, client `hlims-mcp-proxy` 1.0.0) + `notifications/initialized` + SSE `GET /mcp` + `tools/list`, all with `Authorization: Bearer <HLIMS_MCP_TOKEN>` (optional); `tools/list` proxied; stdin close → rc 0 — see `findings/hlims-mcp.transport.txt`* |
| `romdevtools` | 3,470 | 38 | **finding (medium)** | *0.182.0: retro-game-dev MCP + HTTP server (`monteslu/romdev` monorepo, 63 stars, 0 open issues, no SECURITY.md; 1,791 files / 40.6 MB unpacked; bin `romdev-mcp` → `src/mcp/server.js`; node >=24; 60 deps incl. socket.io 4.8.3); **server runs by default** (no stdio mode): `node src/mcp/server.js` binds `127.0.0.1:7331` **and** `[::1]:7331`; Express routes are guarded by SDK `localhostHostValidation()` — `Host: evil.example:7342` → 403 `Invalid Host` on `/healthz`, `/openapi.json`, `/livestream`, `POST /mcp`; `POST /mcp` with loopback Host + `Origin: http://evil.example` → 200 without ACAO; **but** the Socket.IO endpoint behind `/livestream` is attached to the raw `http.Server` with `cors: {origin:"*"}` and no Host check (`src/observer/server.js` L64–66): `GET /socket.io/?EIO=4&transport=polling` with `Host: evil.example:7342` **and** `Origin: http://evil.example` → **200 `Access-Control-Allow-Origin: *`** (same with loopback Host + evil Origin, or no Origin); preflight OPTIONS → 204 ACAO `*`; `POST 40` on the sid → 200 `ok`; a cross-origin poll then returns `42["replay",{events,activeSessions}]`; after one MCP `tools/call catalog {"op":"categories"}` (loopback Host) the cross-origin replay contained the `call` event: `tool:"catalog"`, `args:{"op":"categories"}`, `ok:true`, summarized `result` `<6391B str>`, plus `activeSessions:[sessionKey]`; live `event` broadcasts carry `images[].pngBase64` per `bus.js` (not captured); server→client only (no client→server `io.on` handlers); issue https://github.com/monteslu/romdev/issues/39 — see `findings/romdevtools.transport.txt`* |
| `@hypothesi/tauri-mcp-server` | 244,072 | 19 | clean (probed) | *0.13.3: Tauri v2 MCP automation server (npm; MIT; repo `hypothesi/mcp-server-tauri`, 348 stars, 20 open issues, pushed 2026-12-10, no SECURITY.md; 60 files / 329,388 B; bin `mcp-server-tauri` → `dist/index.js`; 7 runtime deps incl. ws 8.23.0 and @modelcontextprotocol/sdk 1.32.2); stdio-only — one `StdioServerTransport`, 0 hits for `createServer`/`.listen(`/`StreamableHTTP`, `ss -ltnpH` 19 before / 19 while alive / 19 after; 19 tools; its only socket is an outbound WS client to `ws://localhost:9223` with no Origin, Authorization or Cookie; companion Rust bridge in the same repo rejects any Origin-bearing handshake (403) since 0.13.3 and binds 0.0.0.0:9223 by documented default — see `NOTES/tauri-mcp-server-stdio-only-bridge-origin-guard.md`* |
| `@rollbar/mcp-server` | 7,792 | 17 | clean (probed) | *0.10.0: Rollbar's stdio MCP server (npm; MIT; repo `rollbar/rollbar-mcp-server`, 28 stars, 5 open issues, pushed 2026-12-28, no SECURITY.md; 151 files / 585,440 B; bin `rollbar-mcp-server` → `build/index.js`; deps @modelcontextprotocol/client + /server ^2.4.0, zod, dotenv, undici, rollbar, proper-lockfile); stdio-only — `serveStdio` from @modelcontextprotocol/server/stdio, `ss -ltnpH` 19 before / 19 alive / 19 after, 0 listeners and 0 TCP for the pid; no credentials → rc 1; with a dummy `ROLLBAR_USER_ACCESS_TOKEN`: `initialize` → `rollbar` 0.0.1 (protocol 2025-06-18), `tools/list` 17 tools; the only `.listen(` is the `login` OAuth callback (`server.listen(port, "127.0.0.1")`, IP literal per RFC 8252 §8.3, one attempt): listener `127.0.0.1:7341` only, `GET /callback?code=abc&state=wrong` → 400 fixed "Login failed" page and rc 1 "response to a different login request", then connection refused; PKCE S256 + nonce-checked ID token + `iss` (RFC 9207); `hosted` export is a handler factory requiring a host-verified authInfo — see `findings/rollbar-mcp.transport.txt`* |
| `@vantasdk/vanta-mcp-server` | 25,209 | 14 | clean (probed) | *1.2.0: Vanta's compliance MCP server (npm; MIT; repo `VantaInc/vanta-mcp-server`, 62 stars, 0 open issues, pushed 2026-06-17, **archived**, SECURITY.md -> security@vanta.com; 122,800 B / 31 files; bin `vanta-mcp-server` → `build/index.js`; deps `@modelcontextprotocol/sdk` ^1.6.0 + zod); stdio-only — one `StdioServerTransport`, 0 hits for `createServer`/`.listen(`/`express`/`WebSocket` in `build/`; outbound HTTPS to hard-coded https://api.vanta.com only (client_credentials token at startup, `Authorization: Bearer` + `x-vanta-is-mcp: true` per call); probed: `ss -ltnpH` 19 before / 19 after, no `VANTA_ENV_FILE` → rc 1, dummy `client_id`/`client_secret` → OAuth 401 rc 1 (fails closed before stdio); 45 tools defined, hard-coded allow-list registers 14 (31 skipped); `VANTA_MCP_ENABLED_TOOLS` printed but never read; serverInfo says 1.1.0 — see `findings/vanta-mcp-server.transport.txt`* |
| `vite-plugin-mcp` | 8,122 | 2 | **finding (medium)** | *0.3.2: Vite plugin that mounts an MCP server on the Vite dev server (npm; MIT; repo `antfu/nuxt-mcp-dev`, 915 stars, no SECURITY.md; 6 files, dist 8 KB; peer dep vite >=6); probed with vite 8.4.6 + @modelcontextprotocol/sdk 1.32.3 + node v22.24.0: default listener `127.0.0.1:7341` only; `/__mcp/sse` + `POST /__mcp/messages?sessionId=`; single client works (`initialize` -> serverInfo vite 0.3.2, `tools/list` 2 tools: get-vite-config, get-vite-module-info); Vite host guard blocks foreign Host (403) but `Origin: http://evil.example` -> 200 text/event-stream with no ACAO; `setupRoutes` shares one `McpServer` across all SSE connections and `await server.connect()` on a second concurrent SSE client throws `Already connected to a transport` (sdk protocol.js:221) as an unhandled rejection -> Node 22 exits, dev server dies, port closes (reproduced 3/3); crash-DoS reachable from any web page via two EventSource connections to localhost; already described in open PR antfu/nuxt-mcp-dev#48 (unmerged, 0 comments) — commented with independent repro, no duplicate issue — see `findings/vite-plugin-mcp.transport.txt`* |
| `apidog-mcp-server` | 2,371 | — | clean (probed) | *1.0.1: Apidog MCP client (npm; ISC; **no `repository` field**, no homepage; 3 files / 1,797,435 B, single bundled `lib/index.js` 1,794,734 B; 1.0.1 published 2026-12-17); stdio default opens nothing; opt-in `--sse[=addr]` starts Express with defaults `host = "127.0.0.1"`, `port = 3001` (`pY()` parses `host:port`; `--host`/`MCP_SERVER_HOST` override); every `/sse` and `/messages` request needs a token from `Authorization: Bearer`, `x-mcp-token` or `?token=` compared with `crypto.timingSafeEqual`; `--sse-token`/`MCP_SSE_TOKEN` unset -> random 64-hex token generated and printed at startup; probed `--sse=127.0.0.1:7342` -> `ss` `127.0.0.1:7342`; no token / wrong Bearer / wrong `x-mcp-token` / `Host: evil.example` -> 401 `{"error":"Unauthorized: a valid SSE token is required."}`; `POST /messages` no auth -> 401; `POST /messages?sessionId=abc` + `Origin: http://evil.example` -> 401; `GET /sse?token=<generated>` + `Origin: http://evil.example` -> 200 `text/event-stream` (`event: endpoint` -> `/messages?sessionId=<uuid>`), no ACAO; `--sse=0.0.0.0:7344` -> `0.0.0.0:7344` with no warning, token still mandatory (401 without / 200 with); fixed `--sse-token=secret123` -> 401 without, 200 with `?token=` or Bearer; `Host`/`Origin` not validated but no unauthenticated access and no CORS header; clean (probed), no repository -> nothing to report |
| `@ardennguyen/zalo-mcp` | 2,612 | — | **finding (low)** | *3.9.0: Zalo messaging MCP wrapper (npm; CC-BY-NC-SA-4.0; repo `ardennguyen/zalo-mcp`, active; 10 files; bin `zalo-mcp` → `mcp-server.js`, a spawn wrapper for engine `@ardennguyen/zalo-agent-cli` 4.9.0, 3,367/week, repo `ardennguyen/zalo-agent-cli`, no SECURITY.md); **source-read only, not dynamically probed** — `mcp start --http 7341` refuses to start without a logged-in Zalo account (`[mcp] Account selection failed: No active account. Please login first.`), nothing listening; engine 4.9.0 `src/mcp/mcp-http-transport.js` (blob `ff05bcd9…`): stdio default; opt-in `--http <port>` (`--host` default `127.0.0.1`; `--host 0.0.0.0` accepted with no refusal or warning; only an empty `--auth ""` is refused); auth is optional — `authOn()` is true only with a static token, a named API key or OAuth (L95) and the bearer middleware is `if (!authOn()) return next();` (L339), so `/mcp` runs as `credential: open` (L436); the first middleware sets `Access-Control-Allow-Origin: *`, `Access-Control-Allow-Headers: Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version, X-File-Name`, `Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS` and answers every `OPTIONS` with `204` (L156–183) with no Origin/Host check; `toNodeHandler(mcpHandler, {onerror})` (L427) gets no Host/Origin allow-list and `@modelcontextprotocol/server` 2.6.0's DNS-rebinding protection defaults off (`enableDnsRebindingProtection ?? false`); so with `--http` and no token any web page can preflight `http://127.0.0.1:<port>/mcp`, call `tools/list`/`tools/call` and read the replies against the logged-in Zalo account; docs show `mcp start --http 3847` as the normal HTTP switch with the token as a separate setting (docs/deployment.md warns Never bind 0.0.0.0 without --auth; docs/configuration.md notes both that with no token the server serves anyone who can reach it and the `Access-Control-Allow-Origin: *`); issue ardennguyen/zalo-agent-cli#161 — see `findings/zalo-mcp.transport.txt`* |
| `@memlab/mcp-server` | 3,921 | 180 | clean (probed) | *2.522.0: Meta's MemLab heap-snapshot analysis MCP server (npm; MIT; repo `meta/memlab`, directory `packages/mcp-server`, active; 1,021 files / 7,894,933 B); stdio-only — `bin/memlab-mcp.js` only imports `../dist/index.js`, which creates a single `StdioServerTransport` (L12 import, L389 `new StdioServerTransport()`), no HTTP/SSE transport and no argv/port/host handling; probed over newline JSON-RPC: `initialize` -> `protocolVersion` `2025-11-25`, `serverInfo` `memlab` 2.522.0; `tools/list` -> 180 `memlab_*` tools (README says about 150); 0 listeners for the server pid (`ss` baseline 19 before/after); `memlab_node_server` / `memlab_server_status` are snapshot-analysis and health tools, not sockets; the only `listen()` in the package is the opt-in Unix domain socket `memlab-cli serve --socket <path>` (path required, no TCP); clean (probed), nothing to report |
| `@effect/ui-devtools` | 120,166 | 16 | clean (probed) | *4.2.2: Effect's Effect UI inspector overlay + MCP server (npm; MIT; repo `Effect-TS/effect`, directory `packages/ui/devtools`, active, 18,073 stars, no SECURITY.md; 316 files / 2,124,639 B, published 2026-12-23; bin `effect-ui-devtools` → `dist/node/internal/bin.js`; peer deps `effect` and `@effect/platform-node` ^4.2.2, no runtime deps). Listener hard-codes `host: "127.0.0.1"` (`NodeHttpServer.layer(createServer, { port: options?.port ?? 4774, host: "127.0.0.1" })`), no host flag (CLI: `--port`, `--size`, `--keep`, `--dispatch`, `--field`); probed `--port 7341`: one listener `127.0.0.1:7341` (ss 19 → 20 → 19). `POST /mcp` `initialize` (no Origin) → 200, `protocolVersion` `2025-11-25`, `serverInfo` `effect-ui-devtools` 0.1.0, `mcp-session-id` header; 16 tools (`list_sessions`, `list_instances`, `list_entries`, `count_entries`, `get_entry`, `get_chain`, `get_state`, `diff_state`, `show_entry`, `resume`, `set_recording`, `get_message_schema`, `find_instances`, `get_picked`, `dispatch`, `wait`); legacy `initialize` 2025-03-26 accepted; `dispatch` off unless `--dispatch` (`Dispatch is off…`). Any `Origin` on `/mcp` → 403 `Origin '…' is not allowed` (even `http://localhost:7341`), `OPTIONS` preflight 403, `GET /mcp` 405, `tools/list` without session 400; no CORS headers on any response; `Host: evil.example:7341` without Origin → 200 (no Host allow-list) but browsers attach `Origin` on cross-origin fetch/WebSocket → 403; WS upgrades `/log`, `/control`, `/watch` → 403 on a foreign `Origin`, 101 on loopback or absent `Origin` (`*.localhost` allowed; loopback-only TLD). No token, documented as a dev tool ("any local user can connect, as they can to a Vite dev server"); nothing to report — see `findings/ui-devtools.transport.txt`* |
| `@agimon-ai/po-logsink` | 44,883 | — | **finding (medium)** | *0.0.1-alpha.310: Po "Log sink MCP server with HTTP ingestion and AI analysis" (npm; MIT; repo `AgiFlow/po`, directory `packages/tooling/po-logsink` → GitHub API 404; 895,149 B / 70 files; published 2026-12-26; bin `po-logsink` → `dist/cli.mjs`; MCP transport is stdio — `mcp-serve`, no HTTP/SSE MCP flags — the HTTP port is the telemetry collector: `start --http-only`, `http-serve`). **README:** "The collector binds loopback. Its HTTP app has no built-in authentication boundary; do not expose its ingestion or dashboard APIs publicly without an independently managed access-control layer." **Measured** (`start --http-only -p 7342 --in-memory`, node 22.24.0): `ss` shows `*:7342` (dual-stack wildcard, ss 19 → 20 → 19) although the process prints `Running on http://localhost:7342`; the VM's LAN IPv4 answers `GET /health` 200; `serve({fetch, port})` from `@hono/node-server` 2.1.12 is called with no `hostname` (Node default wildcard) and the CLI has no `--host` flag. No credential anywhere: `GET /health` 200, `POST /logs` → 201, `GET /api/logs|stats|services|metrics` → 200. CORS is `cors({origin: e => e ?? null, credentials: true})`: `Origin: http://evil.example` is reflected as `Access-Control-Allow-Origin: http://evil.example` + `Access-Control-Allow-Credentials: true` on `/health`, `/api/*` and `OPTIONS /logs` (204 preflight); `Host: evil.example:7342` → 200. So any visited web page can read `/api/logs` (prompt/tool payloads only when `LOG_SINK_ALLOW_SENSITIVE_TELEMETRY` is on) and inject log entries, and LAN hosts can do the same. Finding medium because the documented loopback bind is not what ships; upstream repo is 404 (private), report to maintainer pending (mailbox blocked) — see `findings/po-logsink.transport.txt`, NOTE `po-logsink-collector-all-interfaces-cors-any-origin.md`* |
| `mcp-server-for-revit` | 3,251 | 26 | clean (probed) | *1.0.0: Revit MCP server (npm; MIT; repo `mcp-servers-for-revit/mcp-servers-for-revit`, 519 stars, last push 2026-04-05, no SECURITY.md; 37 files / 91,203 B; published 2026-02-26; bin `mcp-server-for-revit` → `build/index.js`; deps @modelcontextprotocol/sdk ^1.7.0, better-sqlite3, ws, zod). stdio-only — a single `StdioServerTransport` in build/index.js; no StreamableHTTP/SSE transport, no port/host/transport flags. Probed (node 22.24.0): `initialize` → `2025-06-18`, serverInfo `mcp-server-for-revit` 1.0.0, 26 tools with 0 empty descriptions; `ss` 19 → 19 (process opens no listener). Outbound `net.Socket` client to `localhost:8080` (the user's Revit plugin) is the product's purpose; import creates `node_modules/mcp-server-for-revit/revit-data.db`. See NOTE `mcp-server-for-revit-stdio-only-26-tools.md`* |
| `@kimtaeyoon83/mcp-server-youtube-transcript` | 2,586 | 1 | clean (probed) | *0.1.1: YouTube transcript MCP server (npm; MIT; repo `kimtaeyoon83/mcp-server-youtube-transcript`, 619 stars, last push 2026-12-17, no SECURITY.md; 3 files / 10,046 B; published 2024-11-29; bin `mcp-server-youtube-transcript` → `dist/index.js`; deps @modelcontextprotocol/sdk 0.6.0, youtube-captions-scraper ^2.0.3). stdio-only — a single `StdioServerTransport`, no HTTP/SSE transport, no port/host flags, no argv parsing. Probed (node 22.24.0): `initialize` → `2024-11-05`, serverInfo `mcp-servers-youtube-transcript` 0.1.0, 1 tool `get_transcript`; invalid input → -32602, unknown tool → -32601; `ss` 19 → 19 (0 listeners). npm latest 0.1.1 (2024-11-29) trails repo main 0.1.2 (2 tools, sdk ^1.32.2, also stdio-only). Source-read: 0.1.1 wraps the success `CallToolResult` in an extra `toolResult` key (returns top-level `content` on main). See NOTE `mcp-server-youtube-transcript-stdio-only-1-tool.md`* |
| `@cognium/mcp-server` | 5,145 | 18 | clean (probed) | *1.2.2: Cognium static-analysis (SAST + taint tracking via circle-ir) MCP server (npm; MIT; repo `cogniumhq/cognium-mcp` dir `packages/mcp-server`, 1 star, pushed 2026-12-28, SECURITY.md private reporting; 160 files / 834,805 B; published 2026-12-27; bin `cognium-mcp-server` → `dist/bin.js`; deps @modelcontextprotocol/server ^2.6.0, circle-ir 4.32.0). stdio-only — `serveStdio` from `@modelcontextprotocol/server/stdio`, no HTTP/SSE transport, no port/host flags; `createHandler()` exists as a library hook for a host to mount over HTTP. Probed (node 22.24.0): `initialize` → `2025-06-18`, serverInfo `@cognium/mcp-server` 1.2.2, 18 tools (0 empty descriptions); unknown tool → -32602; paths fail-closed (no roots → every path refused; root set → outside path refused); `ss` 19 → 19 (0 listeners); nothing written to cwd/HOME. Nothing to report. See NOTE `cognium-mcp-server-stdio-only-18-tools.md`* |
| `@elgato/mcp-server` | 1,376 | 1 | **finding (low)** | *0.1.8: Elgato's official MCP bridge to Elgato apps (npm; MIT; repo `elgatosf/elgato-mcp-server`, 21 stars, last push 2026-10-01, **Issues disabled**, no SECURITY.md; 32 files / 426,479 B; published 2026-10-01, 10 versions since 2026-02-20; bin `elgato-mcp-server` → `bin/index.js`; deps @modelcontextprotocol/sdk ^1.30.0, express ^5.2.1, cors ^2.8.6, @ngrok/ngrok ^1.7.0). stdio default; opt-in `--http` (`--transport http`, `--port` default 9090) calls `app.listen(port)` with no host, no `--host` flag → `ss` `*:7341`, LAN IPv4 `/health` 200; no auth (`initialize`/`tools/list` 200, `mcp-session-id`, SSE `GET /mcp` 200; 1 tool `bridge_status` with no app connected), `Host: evil.example:7341` → 200 + session; CORS only: `Origin: https://evil.example` → 500 `Not allowed by CORS` (stack-trace HTML), `Origin: http://localhost:<any>` → 200 reflected ACAO, no Origin → passes; `--ngrok` forwards the same port publicly with no credential (source-read only, needs NGROK_AUTHTOKEN); upstream Issues disabled, no SECURITY.md → Corsair disclosure `security@corsair.com` email drafted, unsent (mailbox down) — see `findings/elgato-mcp-server.transport.txt`* |
| `@neubirdai/mcp-server-neubird` | 1,508 | 62 (static) | clean (probed) | *7.0.0: NeuBird AI SRE / incident-investigation MCP server (npm; MIT; repo `neubirdai/mcp-server-neubird` 404 — private, org `neubirdai` exists; 236 files / 4,862,099 B; published 2026-11-22, 11 versions since 2026-04-21; bins `hawkeye-mcp-server`/`mcp-server-neubird` → `build/index.js`; deps @modelcontextprotocol/sdk ^1.24.0, express ^5.2.1, cors ^2.8.5, pg ^8.16.3). npm bin is stdio-only and exits 1 without NeuBird credentials; the package also ships a Kubernetes HTTP entrypoint `build/server.js` (not on any bin; needs `NEUBIRD_BASE_URL`, Postgres unless central mode): `app.listen(port)` → `ss` `*:7341`, `/health` + `/ready` 200 status JSON, but `/mcp` is guarded — anonymous `initialize` 401 + RFC 9728 `WWW-Authenticate` challenge, `Origin: https://evil.example` and `Origin: null` 403, `Origin: http://localhost:9999` → 401, bogus bearer 401, unknown session id + bogus bearer 401, `GET /sse` 307 → `/mcp`, SIGTERM clean; global `Access-Control-Allow-Origin: *` harmless (bearer header only, non-localhost origins refused first); 62 tool definitions in source (list not exercised — needs a NeuBird account) — see `findings/neubird-mcp-server.transport.txt`* |


- A third roster came from the npm registry text search (`/-/v1/search?text=mcp`, first 1,000 results) diffed against this ledger: 26 new rows — 19 clean, 7 not tested. It caught the most-downloaded MCP package we had never listed: `@playwright/mcp` (13,624,236/wk, 25 tools), plus `@bytebase/dbhub` (866,784/wk), `@volcengine/kickart-open-mcp` (377,961), `expo-mcp` (285,619), `firecrawl-mcp` (176,613), `@netlify/mcp` (133,143), `@launchdarkly/mcp-server` (128,874), `@kubb/mcp` (107,785), `@hypic/retouchpro-mcp` (119,387), `chatcut-desktop-mcp` (464,314, macOS/Windows only) and 15 `@transcend-io/*` sub-packages (11 clean with a dummy `TRANSCEND_API_KEY`, 1 needs credentials, 1 timed out). The top-100 list had come from a keyword/score ranking, not pure downloads — search-by-text finds the packages whose names do not say "mcp server".
- Four more transport samples, all guardrails rather than missing defaults: `@playwright/mcp --port` binds `127.0.0.1` only, returns `403` to a foreign `Host`, grants no CORS; `@bytebase/dbhub --transport http` binds `0.0.0.0` with auth disabled (both printed at startup) but answers foreign `Host`/`Origin` with `403` and restricts CORS to `http://localhost`; `firecrawl-mcp` in `HTTP_STREAMABLE_SERVER` mode binds `127.0.0.1` and refuses to serve without a credential; `@launchdarkly/mcp-server` defaults its SSE transport to `127.0.0.1:2718` and refuses a non-loopback `--host` without `--auth-token`.
- The untested bucket grew by seven: `expo-mcp` (needs `--dev-server-url`), `chatcut-desktop-mcp` (npm `EBADPLATFORM`, darwin/win32 only), `netsapiens-mcp` (`NETSAPIENS_API_URL` required), `@imgly/codesign-mcp` (sign-in or `IMGLY_GATEWAY_API_KEY`), `@transcend-io/mcp-server-inventory` (needs `TRANSCEND_API_KEY`), `@transcend-io/mcp-server-dsr` and `@flightradar24/fr24api-mcp` (timeout).

- A fourth pass over the same npm text-search roster added 45 servers (ledger 296 → 341: 28 clean, 1 low finding, 1 by-design, 13 needs credentials, 1 won't start, 1 timeout). The low finding is `@larksuiteoapi/lark-mcp` (20,812/wk, the official Feishu/Lark server): its opt-in `-m streamable` HTTP mode binds `127.0.0.1` and sends no CORS headers, but performs no `Host`/`Origin` check and asks for no inbound credential — `initialize` and `tools/list` (19 tools incl. `im_v1_message_create`, `docx_v1_document_rawContent`) answered `200` to `Host: rebind.evil.example` + `Origin: http://rebind.evil.example`, so a DNS-rebinding page could drive it with the configured app credentials; the default stdio mode is clean (`findings/lark-mcp.transport.txt`). One more guardrail sample: `@letoribo/mcp-graphql-enhanced` (59,747/wk) answers a foreign `Host`/`Origin` with `403` on its opt-in loopback HTTP mode and prints a loud no-auth warning when `PORT` makes it bind `0.0.0.0` (`findings/mcp-graphql-enhanced.transport.txt`); its `introspect-schema` loopback fetch is by design, like the other GraphQL/browser clients. Mid-size clean rows that needed nothing beyond `npx -y`: `opencode-mcp` 67 tools, `bambu-printer-mcp` 75, `comfyui-mcp` 41, `@cloudbase/cloudbase-mcp` 40, `@usejunior/docx-mcp` 34, `appium-mcp` 32, `@metamask/device-mcp` 29, `aiterm-mcp` 28, `@codescene/codehealth-mcp` 28, `@pecot/workflow-mcp` 21, `ssh-mcp` 16, `@google-cloud/storage-mcp` 15, `@coding-solo/godot-mcp` 14, `obsidian-mcp` 12 (`serve --vault notes=<dir>`), `korean-law-mcp` 10, `@cyanheads/pubmed-mcp-server` 9, `@google-cloud/cloud-run-mcp` 8, `12306-mcp` 8, `n8n-mcp` 7, `@missionsquad/mcp-discord` 7, `@tontoko/fast-playwright-mcp` 7, `@heroui/react-mcp` 6, `@funnest/charts-mcp` 6, `mcp-fetch-server` 6, `@dangahagan/weather-mcp` 6, `enarro-mcp` 5, `@qwen-code/node-repl-mcp` 2, `@sylphlab/pdf-reader-mcp` 1.
- A fifth pass over the same npm text-search roster added 65 servers (ledger 341 → 406: 30 clean, 1 medium + 1 low finding, 2 by-design, 17 needs credentials, 8 won't start, 6 timeout). New medium finding: `@edgescaleai/cube-mcp` 0.4.0 (4,764/wk, 52 tools) answers `tools/call` for an unknown tool name with a normal JSON-RPC result (`isError: false`, text `Unknown tool: …`) instead of a `-32602` protocol error — the same contract break as asana#69; its npm repository (`edgescaleai/cube-mcp`) is 404 on GitHub, so there is no public tracker to file it in yet (`findings/edgescaleai__cube-mcp.check.json`). New low finding: `threejs-devtools-mcp` 0.5.0 (9,255/wk, 69 tools) starts its devtools bridge with a host-less `httpServer.listen(port)`, so stdio mode binds `*` on `BRIDGE_PORT` (9222, random fallback when busy) with no Host/Origin check and no token — from the machine's LAN IP, `/__devtools_status` and `/bridge.js` (`Access-Control-Allow-Origin: *`) answer 200 and an unauthenticated WebSocket upgrade gets 101, while it proxies every path to the auto-detected dev server (`findings/threejs-devtools-mcp.transport.txt`); the automated check's `transport.no_auth` on `/mcp` was a sandbox artefact (a Caddy on :8080 answered it) and is not counted. Two more probe hits are recorded as *not a finding (by design)*: `@sellable/mcp` (230 tools; `load_csv_*` reads the CSV path the caller passes and echoes its header row) and `@yoonion/mimi-seed-mcp` (248 tools; `naver_check_page` fetches the URL it is handed). Clean rows that needed nothing beyond `npx -y`: `@productbrain/mcp` 16 tools, `figma-console-mcp` 30, `@pacedyn/mcp` 51, `health-plus-mcp` 72, `creatosaurus-apollo-mcp` 143, `@salesforce/b2c-dx-mcp` 44, `@wdio/mcp` 18, `@primer/mcp` 20, `@browserless.io/mcp` 23, `@google-cloud/observability-mcp` 13, `@discourse/mcp` 9, `@taptap/maker` 22, `document-mcp` 21, `@codedroid/mcp` 11, `mcp-local-rag` 9, `@primevue/mcp` 8, `mcp-gemini-app` 7, `time-mcp` 6, `@maildev/mcp` 5, `@mushi-mushi/mcp` 3, `notion-mcp-server` 3, `@react-aria/mcp` 3, `@baseline-ui/mcp` 4, `ag-mcp` 4, `@infineon/design-system-mcp` 4, `gemini-mcp-tool` 5, `@vibe/mcp` 9, `sample-aws-pricing-calculator-mcp` 10, and `@microsoft/postgres-mcp` 13 (needs the `run` subcommand). Packaging breaks in this batch: `@eui/mcp` ships an ESM `main.js` that calls `require` (`ReferenceError`), `mcp-accessibility-scanner` hits `ERR_PACKAGE_PATH_NOT_EXPORTED`, `@pecot/tools-mcp` demands Node 24, and `@reddb-io/mcp`'s prebuilt binary wants GLIBC 2.38.
- A sixth pass over the same npm text-search roster added 73 servers (ledger 406 → 479: 45 clean, 1 low finding, 3 by-design, 11 needs credentials, 8 won't start, 5 timeout). New low finding: `simple-loki-mcp` 0.0.9 (3,034/wk, 3 tools) registers all three tools (`query_loki`, `get_label_values`, `get_labels`) with `server.tool(name, {schema}, handler)` and no description argument, so every tool description comes back as an empty string — the model has nothing to choose by (`findings/simple-loki-mcp.check.json`; repo ghrud92/simple-loki-mcp, where issue #9 already notes the README is wrong about logcli). Three probe hits are recorded as *not a finding (by design)*: `@accesslint/mcp` (`audit_live` fetches the URL you hand it — a WCAG/accessibility audit, like a11y-mcp-server), `@intlayer/mcp` (`intlayer-scan` scans the website URL you hand it — hit `/robots.txt`, `/sitemap.xml`), `@raultov/browser-control-mcp` (`navigate`, `open_tab`, `get_network_logs` — a Chrome/Firefox control server). Clean rows that needed nothing beyond `npx -y`: `@sveltejs/mcp` 4 tools, `@agentmemory/mcp` 7, `@flop-labs/tclk-mcp` 17, `@piotr-agier/google-drive-mcp` 131, `@growthbook/mcp` 4, `@talonic/mcp` 8, `@nowline/mcp` 20, `@foldkit/devtools-mcp` 15, `ssh-mcp-pro` 46, `@nodatachat/mcp` 26, `@wp-playground/mcp` 17, `@groundbox/mcp` 38, `@agentistics/mcp` 106, `@nurvus/mcp` 8, `run402-mcp` 8, `adobe-premiere-pro-mcp` 5, `@togglhq/mcp` 3, `google-services-mcp` 60, `apick-mcp` 725, `@o3r/mcp` 4, `mcp-ssh-manager` 37, `caldav-mcp` 10, `kicad-mcp-pro` 25, `@odgrim/mcp-datetime` 4, `package-registry-mcp` 16, `@skyramp/mcp` 62, `@yawlabs/postgres-mcp` 26, `@sendora/mcp` 2, `@mastergo/magic-mcp` 15, `screenpipe-mcp` 35, `posterly-mcp-server` 75, `search1api-mcp` 14, `@sylphx/mcp` 43, `@fastly/mcp` 3, `@hyperdrive-eng/mcp-nodejs-debugger` 13, `mcp-swiss` 5, `computer-use-mcp` 1, `ue-mcp` 1, `mcp-graphql` 2, `howtocook-mcp` 5, `rftools-mcp` 27, `@heroui/native-mcp` 4, `@commercetools/nimbus-mcp` 7, `@patternfly/patternfly-mcp` 2, and `@getmarrow/mcp` 0 tools (handshakes with an empty tool list). Packaging/launch failures in this batch: three packages ship no `bin` (`@claude-flow/mcp`, `@valbuild/mcp`, `@gjsify/devtools-mcp`, `@cloudflare/playwright-mcp`), `@lincyaw/mcp` resolves to no installable version (`ETARGET`, registry `latest` is a prerelease), `@kimuson/modular-mcp` exits without its `config-file-path` argument, `@penpot/mcp` re-bootstraps itself with pnpm and dies on `ERR_PNPM_IGNORED_BUILDS`, and `@bamboocss/mcp` crashes loading a project config it does not find.
- A seventh pass over the same roster added 39 servers (ledger 479 → 518: 14 clean, 2 medium + 1 low finding, 4 needs credentials, 4 timeout, 14 won't start). Two new medium findings: `notebooklm-mcp` 2.0.0 (2,705/wk, 20 tools) answers `tools/call` for an unknown tool name with a normal JSON-RPC result (`isError` absent) instead of `-32602` — the repo PleasePrompto/notebooklm-mcp was archived 2026-09-10, so no issue could be filed; and `infy-mcp-playwright` 1.1.19 (121/wk) is not an MCP stdio server at all — its bin starts an Express app on `0.0.0.0:3000` with no auth whose `POST /run-test` drives a browser. New low: `@lockon0927/playwright-mcp-with-chunk` (all 31 tools have `inputSchema.type: null`). Clean 14: `@sequenzy/mcp` 359 tools, `e-arveldaja-mcp` 134, `mcp-discord` 52, `jefrichat-mcp` 43, `jenkins-mcp` 22, `axiom-mcp` 19, `@gaiventures/pilotfish-mcp` 17, `mcp-teams` 14, `@nextscope/mcp` 9, `@surajadsul02/mcp-server-salesforce` 7, `codex-mcp-server` 6, `@mastra/mcp-registry-registry` 2, `telnyx-mcp` 1, `tokportal-mcp` 1 (`findings/notebooklm-mcp.check.json`, `findings/infy-mcp-playwright.check.json`, `findings/lockon0927__playwright-mcp-with-chunk.check.json`). Most of the won't-start bucket is packaging: 9 packages install with no executable (including `dsh-mcp-connector`, 101,022/wk) and `@agimon-ai/po-mcp` resolves to a non-existent dependency version.
- Credential-unlock pass: took 42 `needs credentials` servers, pulled env-var names from their own error text, re-ran each with dummy values (`env VAR=dummy npx -y …`, 25 s). **22 now complete the handshake and are clean**: `@anychat-ai/mcp` 288 tools, `@agifyai/leadify-mcp` 236, `agenthub-multiagent-mcp` 225, `@tacticlaunch/mcp-linear` 198, `@photon-ai/mcp` 174, `bitbucket-mcp` 47, `replicate-mcp` 35, `@brightdata/mcp` 33, `@suekou/mcp-notion-server` 31, `@atlassian-dc-mcp/bitbucket` 27, `post-engineer-mcp` 26, `@transcend-io/mcp-server-inventory` 24, `@hubspot/mcp-server` 21, `@atlassian-dc-mcp/jira` 21, `gongio-mcp` 15, `@apify/actors-mcp-server` 13, `@brave/brave-search-mcp-server` 9, `@thevgergroup/apollo-io-mcp` 9, `@atlassian-dc-mcp/confluence` 8, `mcp-server-axiom` 3, `@trustao/qwen-image-edit-mcp` 2, `@structured-world/gitlab-mcp` 0 (handshakes, no tools). One moves to *not a finding (by design)*: `resend-mcp` (145 tools; `create-contact-import` takes a CSV `url`, which the probe fetched). The other 19 still need real credentials or a valid token. Total stays 518: 328 clean / 13 findings / 18 by design / 159 not tested (50 needs credentials / 68 won't start / 41 timeout).
- An eighth pass opened a new roster source — npm registry keyword search (`mcp server`, `model context protocol server`, `mcp server tools`, `mcp-plugin`, `mcp server for`, 1,953 candidates not yet listed) — and tested 30 servers (ledger 518 → 548: 13 clean, 1 medium + 1 low finding, 1 by-design, 9 needs credentials, 2 won't start, 3 timeout). New medium: `terraform-mcp-server` 10 tools answers `tools/call` for an unknown tool with a JSON-RPC result (no `isError`) carrying `{"status":"error","error":"Unknown tool: …"}` (thrashr888/terraform-mcp-server) — same class as asana#69. New low: `@rsdoctor/mcp-server` (6,406/wk, 15 tools) ships `get_duplicate_packages` with an empty description. Self-correction: `@lonyi/lloom-mcp` was first flagged for dotted tool names (`lloom.guide`), then re-checked against the spec (dots are allowed) and the probe regex was fixed — it is clean (14 tools). `@mozilla/firefox-devtools-mcp` (4,078/wk, 37 tools) is by design (the tool navigates a browser to the URL it is given). Totals: 548 servers = 341 clean / 15 findings (8 medium + 7 low) / 19 by design / 173 not tested (59 needs credentials, 70 won't start, 44 timeout).
- A ninth pass over the same keyword roster tested 36 more servers (ledger 548 → 584: 15 clean, 1 low finding, 2 by-design, 12 needs credentials, 3 won't start, 3 timeout). New low: `wikipedia-mcp` 1.0.3 (949/wk, 2 tools) registers `search` and `readArticle` with empty descriptions — the model has nothing to choose by (repo timjuenemann/wikipedia-mcp). Two probe hits recorded as *not a finding (by design)*: `@mokoenterprises/mokowindows-mcp` 3.12.13 (1,138/wk, 82 tools incl. `windows_execute` shell; `windows_file_read` / `windows_file_write` accepted absolute and `../` paths outside the probe sandbox — a machine-wide Windows desktop tool, same category as desktop-commander) and `@websearch/mcp` 0.5.4 (967/wk, 3 tools; `web_fetch` fetched the loopback URL it was handed — a web fetch tool doing its job, like markitdown-mcp). Clean rows that needed nothing beyond `npx -y`: `mikromcp` 140 tools, `fsb-mcp-server` 72, `godot-mcp-server` 71, `microsandbox-mcp` 70, `@ffschrattenecker/tm1-mcp-server` 56, `@kaneo/mcp` 41, `imap-mcp-server` 40, `mcp-devices` 15, `@preceptai/mcp-server` 14, `fileditor-mcp` 7, `code-review-mcp-server` 7, `@coaspe/sap-abap-mcp` 5, `shadcn-ui-mcp-server` 4, `@withpica/mcp-server` 3, `@tacitai/mcp-server` 1. Packaging breaks: `@master/css-mcp` crashes on import (`SyntaxError: Unexpected identifier 'tooling'` — `using` syntax Node 22 cannot parse), `@open-wa/mcp` ships no executable, `@agent-infra/mcp-server-filesystem` needs `--allowed-directories <dir>`. Totals: 584 servers = 356 clean / 16 findings (8 medium + 8 low) / 21 by design / 191 not tested (71 needs credentials, 73 won't start, 47 timeout).

- A tenth pass over the same keyword roster tested 36 more servers (ledger 584 → 620: 17 clean, 0 findings, 2 by-design, 7 needs credentials, 7 won't start, 3 timeout). Both probe hits are *not a finding (by design)*: `momen-mcp` (1,361/wk, 52 tools) — `fetch_api_doc` fetched the loopback URL it was handed, fetching a page/spec by URL is the tool's job (same as `@websearch/mcp`); `@agent-infra/mcp-server-browser` (1,269/wk, 21 tools) — `browser_navigate` and `browser_new_tab` opened the loopback URL, a browser automation server navigating where it is told (same category as the Playwright MCP servers). Clean rows with nothing beyond `npx -y`: `@angelogiacco/elevenlabs-mcp-server` 620 tools, `@didit-protocol/mcp-server` 233, `@playcanvas/editor-mcp-server` 130, `@alchemy/mcp-server` 97, `@pandanpc/mcp-server` 84, `@sinch/mcp` 59, `finimpulse-mcp-server` 46, `@sharpe-terminal/mcp-server` 45, `@floriscornel/teams-mcp` 31, `@karakeep/mcp` 30, `hyperbrowser-mcp` 10, `@dialpad/dialtone-mcp-server` 7, `@hugeicons/mcp-server` 6, `@pnp/cli-microsoft365-mcp-server` 4, `@crscreditapi/finstack-mcp-server` 26, `@zeplin/mcp-server` 4, `@siemens/ix-mcp` 2. Packaging breaks: `@deepseek-ai/dsh-cua-mcp`, `affine-mcp-server`, `hand-mcp`, `@milaboratories/pl-mcp-server` ship no executable; `@apono-io/apono-mcp` needs `--agent-type`, `@rushstack/mcp-server` needs a workspace root path argument, `electron-mcp-server`'s bin fails under sh (`Syntax error: "(" unexpected`). Totals: 620 servers = 373 clean / 16 findings (8 medium + 8 low) / 23 by design / 208 not tested (78 needs credentials, 80 won't start, 50 timeout).

- An eleventh pass over the same keyword roster tested 36 more servers (ledger 620 → 656: 16 clean, 1 low finding, 0 by-design, 12 needs credentials, 3 won't start, 4 timeout). New low: `node-red-mcp-server` 1.0.2 (839/wk, 20 tools) registers every tool with the 3-argument `server.tool(name, schema, handler)` form and **no description at all** — `get-flows`, `update-flows`, `inject`, `search-nodes`, `get-diagnostics`, all 20 (repo karavaev-evgeniy/node-red-mcp-server). Clean rows with nothing beyond `npx -y`: `@macroforge/mcp-server` 5 tools, `propstack-mcp-server` 64, `@get-technology-inc/jamf-docs-mcp-server` 6, `@pubnub/mcp` 17, `@guandata/guanbi-mcp-server` 1, `narrarium-mcp-server` 82, `@donotdev/mcp-server` 17, `@relay-org/relay-mcp` 43, `@yjzf/mcp-server-yjzf` 61, `@agent-infra/mcp-server-commands` 2, `@r-huijts/strava-mcp-server` 30, `plantuml-mcp-server` 3, `@siemens/ix-mcp-vue` 2, `@openmbee/opensysml-mcp` 91, `@ezmodo/mcp-server` 127, `@ibm/ibmi-mcp-server` 1. Packaging breaks: `@companygraph/mcp-server` ships no executable, `linkup-mcp-server` and `mcp-server-sqlite-npx` need positional arguments. Totals: 656 servers = 389 clean / 17 findings (8 medium + 9 low) / 23 by design / 227 not tested (90 needs credentials, 83 won't start, 54 timeout).

- A twelfth pass over the same keyword roster tested 36 more servers (ledger 656 → 692: 13 clean, 1 medium + 1 low finding, 0 by-design, 8 needs credentials, 7 won't start, 6 timeout). New medium: `@aiondadotcom/mcp-ssh` 1.3.9 (470/wk, 7 tools) answers `tools/call` for an unknown tool name with a **success** result carrying the text `{"error":"Unknown tool: …"}` — no `isError`, no JSON-RPC `-32602` (repo aiondadotcom/mcp-ssh; same class as `terraform-mcp-server`). New low: `@regle/mcp-server` 1.31.0 (462/wk, 11 tools) advertises **all 11 tools with an empty description** (repo victorgarciaesgi/regle). Clean rows with nothing beyond `npx -y`: `ast-mcp-server` 17 tools, `@remembrance-ai/mcp-server` 48, `@ash_j1997/ffmpeg-mcp-server` 24, `@onlyoffice/docspace-mcp` 25, `@mapcentia/gc2-mcp-server` 172, `@microsoft/m365agentstoolkit-mcp` 4, `jira-qmetry-mcp-server` 93, `polite-crawler-mcp` 9, `@conto_finance/mcp-server` 2, `frontrun-mcp-server` 51, `@authn8/mcp-server` 5, `osint-mcp-server` 37, `reciteme-accessibility-mcp-server` 11. Packaging breaks: `@bit2me/mcp-server`, `@claudexor/mcp-server`, `@viberevert/mcp` ship no executable; `@tarve/mcp` and `secondbrainos-mcp-server` need positional arguments; `@oneuptime/mcp-server`'s shebang (`npx ts-node`) fails under sh; `@bucketeer/docs-local-mcp-server` ships without its built document index. Totals: 692 servers = 402 clean / 19 findings (9 medium + 10 low) / 23 by design / 248 not tested (98 needs credentials, 90 won't start, 60 timeout).
- A twentieth pass over the same keyword roster tested 36 more servers (ledger 944 → 980: 7 clean, 0 findings, 0 by-design, 9 needs credentials, 14 won't start, 6 timeout). No probe fired this round. Clean on a bare `npx -y`: `mdshare-mcp` 29 tools, `microsoft-todo-mcp` 16, `mobai-mcp` 22, `msteams-mcp` 49, `newrelic-mcp` 18, `nodewright-mcp-registry` 5, `nx-mcp` 1. The tail is mostly CLIs and credential-gated servers: the biggest package this round, `mcporter` (331,510/wk), defaults to printing its CLI usage (`mcporter list …`, `mcporter call …`) and never starts a stdio server without a subcommand; `mcp-tenant-isolation` (14,531/wk) installs a `mti` shell wrapper whose shebang is broken; `middy-mcp` (9,124/wk) has no executable and `mobilebuildmcp` (4,879/wk) prints help. Totals: 980 servers = 509 clean / 24 findings (14 medium + 10 low) / 29 by design / 418 not tested (165 needs credentials, 159 won't start, 94 timeout).
- A nineteenth pass over the same keyword roster tested 36 more servers (ledger 908 → 944: 13 clean, 2 medium findings, 0 by-design, 4 needs credentials, 11 won't start, 6 timeout). Two new medium, both the Case 007 broken contract (`tools/call` for a tool that is not in `tools/list` answers with a **success** result): `omerta-mcp` 1.6.0 (83/wk, 10 tools) — `omerta-mcp/index.js:790` ends the dispatch with `default: return ok({ error: 'unknown_tool', name })`, so the error goes out as ordinary content text and `isError` is never set (repo `OmertaDev/Omerta`); `openapi-mcp-server` 2.1.0 (260/wk, 2 tools) — the published tarball's catch block returns `{ toolResult: { content: […], isError: true } }` (`index.js:211-223`), which reaches the wire as `{"content":[],"toolResult":{…}}`: no top-level `content`, no top-level `isError` (the repo's `worker.ts:646` already returns a standard top-level `isError: true`; the npm artifact is what users install; repo `janwilmake/openapi-mcp-server`). Clean on a bare `npx -y`: `omitly-mcp` 18 tools, `openalex-research-mcp` 31, `opencode-subagent-mcp` 5, `osm-overpass-mcp` 1, `pagespeed-insights-mcp` 6, `parliament-poland-mcp-server` 35, `pdf-metadata-editor-mcp` 13, `photopea-mcp-server` 46, `pixabay-mcp` 2, `pizzamcp` 1, `polygraph-mcp` 25, `print3d-mcp` 34, `projectpulse-mcp` 8. Totals: 944 servers = 502 clean / 24 findings (14 medium + 10 low) / 29 by design / 389 not tested (156 needs credentials, 145 won't start, 88 timeout).
- An eighteenth pass over the same keyword roster tested 36 more servers (ledger 872 → 908: 19 clean, 0 findings, 3 by-design, 7 needs credentials, 5 won't start, 2 timeout). All three probe hits are **not a finding by design**: `search-console-mcp` 2.1.5 (1,526/wk, 25 tools) — `schema_validate` fetches the webpage URL given in its arguments; `roku-mcp` 1.15.0 (614/wk, 60 tools) — `roku_diagnose_stream` fetches the manifest URL the caller hands it; `qdrant-api-mcp` 0.3.0 (189/wk, 21 tools) — `list_collections` accepts a per-call `cluster_url` ("Optional dynamic cluster URL. When provided, connects to this cluster directly"). Clean on a bare `npx -y`: `reddit-mcp-server` 25 tools, `shatale-mcp-server` 7, `sharp-mcp` 8, `senado-br-mcp` 69, `sempiternal-mcp` 143, `seatalk-mcp-server` 11, `scopewalker-mcp` 9, `samarth-gtm-mcp` 203, `rivian-mcp` 9, `rhombus-node-mcp` 56, `quick-chart-mcp` 1, `qgis-mcp` 5, `pup-recorder-mcp` 1, `pulsemcp-server` 2, `publisher-revenue-audit-mcp` 31, `psn-mcp` 9, `protakeoff-mcp-server` 86, `prometiam-risk-mcp` 39, `prometheus-mcp-server` 5. Totals: 908 servers = 489 clean / 22 findings (12 medium + 10 low) / 29 by design / 368 not tested (152 needs credentials, 134 won't start, 82 timeout).
- A seventeenth pass over the same keyword roster tested 36 more servers (ledger 836 → 872: 16 clean, 1 medium finding, 0 by-design, 6 needs credentials, 7 won't start, 6 timeout). New medium: `sonos-ts-mcp` 1.4.8 (91/wk, 60 tools) answers `tools/call` for a tool that is not in its `tools/list` with a **success** result whose text is `Unknown tool: mcpsmelt_tool_that_does_not_exist` — no `isError`, not `-32602`; the tenth server in the Case 007 pattern. Its npm metadata has no repository, so there is nowhere to file it. Clean on a bare `npx -y`: `komodo-mcp-server` 88, `boondmanager-mcp-server` 240 (lists without credentials; calls need `BOOND_*`), `urdr-mcp-server` 18, `u-space-mcp` 6, `tracepass-mcp-server` 9 (lists without a key; calls need `TRACEPASS_API_KEY`), `timr-mcp` 2, `tiendanube-mcp-server` 123, `threenative-asset-mcp` 58, `thingiverse-mcp-v2` 24, `svn-agent-mcp` 23, `superpowers-mcp` 2, `super-productivity-mcp` 36, `suganthan-gsc-mcp` 36, `strencoderkit-mcp` 2, `splunk-mcp` 11, `sp-mcp` 6. `google-tag-manager-mcp-server` (1,077/wk) exits with `No Google credentials configured`; `suprawall-mcp-plugin`'s bin is a JS file without a shebang (`sh: 1: use strict: not found`); six packages ship no executable. Totals: 872 servers = 470 clean / 22 findings (12 medium + 10 low) / 26 by design / 360 not tested (145 needs credentials, 129 won't start, 80 timeout).
- A sixteenth pass over the same keyword roster tested 36 more servers (ledger 800 → 836: 11 clean, 0 findings, 1 by-design, 8 needs credentials, 13 won't start, 3 timeout). The one probe hit is **not a finding by design**: `zion-mcp` 52 tools let `fetch_api_doc` fetch a loopback URL given in its arguments — that is what a fetch-a-URL tool does. Clean on a bare `npx -y`: `@reacticx/mcp` 12, `@hivan.meza/mcp-redmine` 47, `zip-mcp` 4, `yanki-mcp-server` 4, `wordpress-mcp` 5, `webdav-mcp-server` 8, `wcag-guidelines-mcp` 20, `warudo-mcp-server` 38, `vpndetection-mcp` 7, `vk-mcp-server` 28 (lists 28 tools without a token; calls need `VK_ACCESS_TOKEN`), `verdo-mcp` 12. Nine packages ship no executable after install (`nextjs-mcp-server`, `@agiflowai/clawdbot-mcp-plugin`, `sentiment-analysis-ai-mcp`, `hydration-reminder-ai-mcp`, `agent-delegation-mcp`, `url-ai-mcp`, `wildduck-mcp-plugin`, `voice-audio-mcp`, `video-editing-ai-mcp`); `xcodemcp` is darwin-only and `windows-intelligent-terminal-mcp` win32-only (`EBADPLATFORM` on Linux); `wechat-mcp-server`'s bin is missing from the tarball; `xcodebuildmcp` prints CLI help. Totals: 836 servers = 454 clean / 21 findings (11 medium + 10 low) / 26 by design / 335 not tested (139 needs credentials, 122 won't start, 74 timeout).
- A fifteenth pass over the same keyword roster tested 36 more servers (ledger 764 → 800: 13 clean, 0 findings, 1 by-design, 12 needs credentials, 5 won't start, 5 timeout). The one probe hit is **not a finding by design**: `@s1larry/mcp-file-surgeon` 0.1.30 (repo lbrichards/mcp-file-surgeon, 12 file tools) let the probe's `read_file`/`write_file`/`create_file` reach outside the cwd sandbox, but every tool takes an absolute `file_path` and the README documents no root, jail or sandbox — whole-machine file tools are the documented behaviour (same class as desktop-commander). Clean on a bare `npx -y`: `@sebastienrousseau/noyalib-mcp` 6 tools, `@lostgradient/cinder-mcp` 4, `@agentbrain/mcp-server` 6, `@iflow-mcp/toowiredd-chatgpt-mcp-server` 7, `hn-mcp-server` 5, `@real-a11y-dev/mcp` 22, `@iflow-mcp/hyperbrowser` 10, `@iflow-mcp/exploitdb-mcp-server` 18, `@mathis1m/gmod-mcp` 5, `@pawells/mcp-memory` 9, `houyidb-mcp` 5, `helios9-mcp-server` 65 (lists 65 tools without a key; calls answer `HELIOS_API_KEY environment variable is required`), `@winterjung/mcp-korean-spell` 1. Packaging breaks: `aws-lambda-mcp-server`, `@weaveintel/mcp-server`, `@relay-science/mcp`, `@beyland/tincan-mcp` ship no executable; `swagger-mcp-server` exits with `No config file provided`. Totals: 800 servers = 443 clean / 21 findings (11 medium + 10 low) / 25 by design / 311 not tested (131 needs credentials, 109 won't start, 71 timeout).
- A fourteenth pass over the same keyword roster tested 36 more servers (ledger 728 → 764: 11 clean, 1 medium finding, 0 by-design, 14 needs credentials, 8 won't start, 2 timeout). New medium: `@noves/noves-mcp-server` 0.1.2 (239/wk, 9 tools) answers `tools/call` for an unknown tool name with a **success** result whose text is `Error: Unknown tool: mcpsmelt_tool_that_does_not_exist` — no `isError`, no JSON-RPC `-32602`; npm metadata carries no repository link, so no tracker yet. Clean rows with nothing beyond `npx -y`: `@ckalima/pipedrive-mcp-server` 123 tools, `@indigoprotocol/indigo-mcp` 69, `@opentofu/opentofu-mcp-server` 5, `@de-otio/repo-aegis-mcp` 9, `@midscene/ios-mcp` 21, `@hoshikawashiro/ide-mcp-server` 13, `togello-mcp-server` 13, `@vitus-labs/tools-mcp` 3, `iterm-mcp` 3, `@crscreditapi/mware-mcp-server` 10, `monobank-mcp-server` 3. Packaging breaks: `@fhir-dsl/mcp`, `google-search-console-mcp-server`, `@dsmith-dev/mcp-server`, `@tiangong-lca/mcp-server` ship no executable; `awesome-copilot-mcp` and `@mulesoft/mcp-server` print CLI help and need a subcommand; `@burger-editor/mcp-server` fails to parse under Node 22 (`Unexpected identifier '_processing'`); `@pebblerye/watcherstats_mcp` crashes on a 503 from its own upstream download service; `@flyle/ai-cx-mcp` needs an interactive login. Totals: 764 servers = 430 clean / 21 findings (11 medium + 10 low) / 24 by design / 289 not tested (119 needs credentials, 104 won't start, 66 timeout).
- A thirteenth pass over the same keyword roster tested 36 more servers (ledger 692 → 728: 17 clean, 1 medium finding, 1 by-design, 7 needs credentials, 6 won't start, 4 timeout). New medium: `@popstas/planfix-mcp-server` 2.0.0 (296/wk, 22 tools) answers `tools/call` for an unknown tool name with a **success** result whose `structuredContent.error` says `Handler not found for tool: …` — `src/server.ts:98` funnels both missing handlers and thrown errors (line 103) through `getAnswerJson`, so an agent never sees `isError` or `-32602` (repo popstas/planfix-mcp-server). By design: `@markasso/mcp` 0.10.4 (282/wk, 21 tools) — `diagram_save` writes to a caller-supplied absolute `path` (its schema says so), so the `fs.write_escape` hit is the documented save behaviour; the `.markasso` suffix hint is not enforced. Clean rows with nothing beyond `npx -y`: `openai-mcp-server` 1 tool, `@clearlist/mcp-server` 31, `functype-mcp-server` 5, `iconify-mcp-server` 4, `ollama-mcp-server` 9, `mcp-server-apple-shortcuts` 2, `@imenam/database-mcp` 6, `@trishchuk/codex-mcp-tool` 13, `@extentos/mcp-server` 36, `@driflyte/mcp-server` 2, `@didcid/mcp-server` 186, `playwright-stealth-mcp-server` 6, `sdd-mcp-server` 17, `blacksmith-mcp` 21, `@wireweave/mcp-server` 32, `@simonecoelhosfo/optimizely-mcp-server` 30, `@langwatch/mcp-server` 110. Packaging breaks: `@takuhon/mcp`, `mcp-server-whisper`, `@geohar/opencode-svg-mcp` ship no executable; `@agent-infra/mcp-server-search` crashes with `MODULE_NOT_FOUND`; `@nimap/mcp` needs `--config`; `@aristanetworks/eos-mcp-server` has no installable version (`ETARGET`); `@flyle/ai-operator-mcp` needs an interactive login. Totals: 728 servers = 419 clean / 20 findings (10 medium + 10 low) / 24 by design / 265 not tested (105 needs credentials, 96 won't start, 64 timeout).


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
  40–95 s because it needs a subcommand, an argument, or a token. Twenty-six of them start cleanly
  once given the missing piece (`@azure/mcp server start` → 74 tools, `@azure-devops/mcp <org>`
  → 44, `@notionhq/notion-mcp-server` + `NOTION_API_TOKEN` → 24, `@zereight/mcp-gitlab` +
  `GITLAB_PERSONAL_ACCESS_TOKEN` → 40, `@supabase/mcp-server-supabase --access-token …
  --project-ref …` → 28, `@xeroapi/xero-mcp-server` + client id/secret → 51, `@currents/mcp` +
  `CURRENTS_API_KEY` → 44, `@thirdstrandstudio/mcp-figma --figma-token …` → 31,
  `@ivotoby/openapi-mcp-server` + `OPENAPI_SPEC_PATH` → 2, `@browserstack/mcp-server` + dummy
  credentials → 51, `@ui5/mcp-server` + a longer wait → 10, `@zencoderai/slack-mcp-server` +
  dummy `SLACK_BOT_TOKEN`/`SLACK_TEAM_ID` → 8, `qwen-vision-mcp-server` + dummy `DASHSCOPE_API_KEY` → 1, `twelvelabs-mcp` via its `twelvelabs-mcp-stdio` bin → 24, `@shopify/dev-mcp` + a 75 s timeout → 5; from the next npm batch: `@postman/postman-mcp-server` + dummy `POSTMAN_API_KEY` → 42, `@velaro/mcp-server` + dummy `VELARO_MCP_KEY` → 966, `@cmssy/mcp-server` + dummy token/workspace → 163, `@kintone/mcp-server` + dummy base URL/token → 21, `datadog-mcp-server --apiKey --appKey` → 10, `@amap/amap-maps-mcp-server` + dummy key → 12, `canvas-mcp-server` + dummy token/domain → 54, `@delorenj/mcp-server-trello` + dummy key/token → 57, `@suthio/redash-mcp` + dummy URL/key → 67, `aicourse-mcp-server` + dummy `APP_ID`/`DASHSCOPE_API_KEY` → 1, `@microsoft/workiq mcp` → 3); the rest (`mcp-server-axiom`,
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
- Registry hygiene is part of the method now: three "packaging break" reports we filed earlier on
  2026-12-22 (`mongodb-js/mongodb-mcp-server#1794`, `contentful/contentful-mcp-server#675`,
  `chakra-ui/panda#4186`) were **our probe machine's stale npm mirror**, not upstream. We had
  `NPM_CONFIG_REGISTRY=https://registry.npmmirror.com`, and that mirror had not synced
  `@mongodb-js/mcp-cli@3.6.0` (on npmjs since 2026-12-15), `contentful-export@8.5.2` (npmjs: 2026-12-16)
  or `@pandacss/config@2.8.0` (npmjs: 2026-12-21). Re-tested against `registry.npmjs.org`:
  `mongodb-mcp-server@3.6.0` → 27 tools; `@contentful/mcp-server` + dummy token → 88 tools;
  `@pandacss/mcp@2.8.0` in a project with `panda.config.ts` + `@pandacss/dev@2.8.0` → 12 tools.
  All three rows are `clean (probed)` now; all three issues were retracted in a comment (the mongodb
  one was already closed as not planned by its maintainer), and every probe from this batch on ran
  with `registry.npmjs.org`. The only confirmed packaging break so far remains
  `tiny-http-mcp-server@0.1.138` → fixed in 0.1.141 after poe-code#805.
- Three new probe hits are recorded as *not a finding (by design)*, not as vulnerabilities:
  `@ironbee-ai/devtools` (`content_save-as-pdf` wrote a PDF under the caller-supplied output path →
  `fs.write_escape`; `navigation_go-to` fetched a loopback URL → `net.ssrf_localhost`),
  `@mearl/mcp-server` (`browser_send_request`) and `a11y-mcp-server` (`test_accessibility`) — a
  devtools, a browser-automation and an axe-core accessibility server whose documented job is to
  open the URL and write the file you hand them. Same line as desktop-commander: the probe fires,
  but there is no boundary to escape.
- One new low finding: `@fanyangmeng/ghost-mcp` 0.2.0 (42 tools, 9,978/wk) sends an **empty
  description for every one of its 42 tools** and no input schemas — an agent has nothing to pick
  by; recorded as `finding (low)`. Its npm metadata has no repository, so there is nowhere to file it.
- Seven packages now ship no `bin` at all (`tiny-stdio-mcp-server`, `@primeuix/mcp`, `@zapier/zapier-sdk-mcp`, `@goke/mcp`, `@specprism/mcp-server`, `@tinycloud/mcp`, `@theia/ai-mcp-server`) — SDK libraries or IDE modules on npm, so `npx -y` answers `could not determine executable to run`; recorded as won't start like `@iobroker/mcp-server`. `@circleci/mcp-server-circleci` (25,788/wk, 13 tools) passes every probe, but its own stderr announces the self-hosted server is deprecated in favour of the hosted MCP server — a maintenance fact, not a finding.

- First PyPI pass (seed: the 15,000 most-downloaded PyPI projects, snapshot 2026-12-01, filtered to names containing `mcp` → 84 packages; weekly numbers from pypistats.org in `data/top-mcp-pypi.csv`): 40 PyPI packages probed → 25 clean (incl. `mcp-server-time`, `mcp-grafana` 88 tools, `workspace-mcp` 118, `blender-mcp` 14, `excel-mcp-server` 46, `mcpforunityserver` 48, the five `awslabs-*` servers), 2 findings, 2 by design, 11 not tested.
- Two new findings. `mysql-mcp-server` 0.5.0 (36,011/wk, 3 tools): `tools/call` for an unknown tool name comes back as a normal result with `isError: false` — the same contract break as asana#69. `nextcloud-mcp-server` 0.276.0 (14,337/wk): `run` starts a Prometheus metrics server on `0.0.0.0:9090` with no auth (19 KB of metrics incl. per-tool call counts, reachable on the non-loopback interface) while the MCP app itself correctly binds `127.0.0.1:8000`; the function's own docstring calls the dedicated port a protection from external exposure.
- PyPI has its own `uvx` version of the "wrong default command": bare `uvx <pkg>` runs the wrong executable name for `awslabs.*` (hyphenated distribution, dotted exe), `office-word-mcp-server`, `mcpforunityserver`, `notebooklm-mcp-cli` and `mysql-mcp-server`; `uvx --from <pkg> <exe>` works.
- A second packaging failure class on PyPI: packages built against the `mcp` 1.x SDK no longer start when `uvx` resolves `mcp` 2.x — `postgres-mcp` (`'Server' object has no attribute 'list_resources'`), `serper-mcp-server` (`… 'list_tools'`), `office-powerpoint-mcp-server` and `mcp-google-sheets` (`No module named 'mcp.server.fastmcp'`), plus `mcp-server-sqlite` from earlier. `chroma-mcp` fails on a pydantic import and `windows-mcp` needs `pywin32`.

- Second PyPI batch (13 more servers, ledger 257 → 270): 7 clean (`mcp-proxy-for-aws` 424,870/wk → 8 tools via `--skip-auth` against the public AWS endpoint, `mcp-atlassian` 268,735/wk → 98 tools with dummy Atlassian credentials, the three remaining `awslabs-*` servers, `analytics-mcp`, `jcodemunch-mcp`), 1 by design, 1 needs credentials, 3 won't start, 1 timeout.
- `mcpo` (134,733/wk) is the transport sample of this batch: it binds `127.0.0.1:8000` by default, but `--cors-allow-origins` defaults to `*` with `allow_credentials=True`, so any web page's `Origin` is reflected and a cross-origin `POST` to a tool route returned 200 without a key. Its README documents the `*` default and `SECURITY.md` says the API is open to anyone who can reach it when no `--api-key` is set — same line as `mcp-proxy` / `supergateway`: *not a finding (by design)*, advice: on a laptop pass `--api-key` and a fixed `--cors-allow-origins`.
- Two more PyPI failure modes seen in this batch: `awslabs-mcp-lambda-handler` ships an entry point that imports `awslabs.mcp_lambda_handler.server` (does not exist) → `ModuleNotFoundError`; `ha-mcp-dev` cannot be resolved by `uvx` because its self-referential pre-release pin needs `--prerelease=allow`. `github-mcp-extensions` is the sixth package that still imports `mcp.server.fastmcp` under the `mcp` 2.x SDK.

## Next

- Open upstream: `modelcontextprotocol/ext-apps#912` (server-pdf) and its fix PR `#913`; `@roychri/mcp-server-asana#69`; `tiny-http-mcp-server` poe-code#805 **closed as completed**, re-tested 0.1.141 clean. Retracted after the mirror check: `mongodb-js/mongodb-mcp-server#1794` (closed not planned), `contentful/contentful-mcp-server#675`, `chakra-ui/panda#4186` (both retracted in a comment and safe to close).
- Bring `mcp-server-sqlite` up under an `mcp` version it supports (or record it as archived).
- Audit `mongodb-mcp-server@3.6.0` (handshake clean, 27 tools) with a throwaway local DSN.
- Find a tracker for `@fanyangmeng/ghost-mcp` (npm metadata has no repository) and report the empty-description finding if one exists.
- PyPI list is in (`data/top-mcp-pypi.csv`, 83 rows). Pass 2 done (13 rows: 7 clean, 1 by-design CORS note for `mcpo`, 1 needs credentials, 3 won't start, 1 timeout). What remains in the PyPI CSV are libraries/frameworks (`fastmcp-*`, `langchain-mcp-adapters`, `mcp-agent`, `mcp-use`, `mcpadapt`, …), scanners or duplicates. npm top-100 is done (all 14 `@transcend-io/*` sub-packages are now in, 11 clean + 1 needs credentials + 1 timeout + `@transcend-io/mcp` from earlier); a third roster from the npm registry text search added 26 rows (19 clean, 7 untested). What remains unprobed in that search list are SDKs/frameworks/plugins (`fastmcp`, `@ai-sdk/mcp`, `mcp-remote`, `@hono/mcp`, `add-mcp`, `workers-mcp`, `@payloadcms/plugin-mcp`, …). A fourth pass over that text-search roster added 45 rows (28 clean, 1 low finding, 1 by-design, 13 needs credentials, 1 won't start, 1 timeout); the rest of the 1,000-package list that is still unprobed is libraries, SDKs and client bridges.
- Upstream reports to file: `mysql-mcp-server` (designcomputer/mysql_mcp_server), `nextcloud-mcp-server` (cbcoutinho/nextcloud-mcp-server) and `@larksuiteoapi/lark-mcp` (larksuite/lark-openapi-mcp) for the streamable-HTTP Host/Origin gap.
- Run the harness against more mid-size servers (5k–50k weekly downloads) and report findings
  upstream.
- Newly confirmed findings not yet reported: `@edgescaleai/cube-mcp` (unknown-tool contract; npm repository `edgescaleai/cube-mcp` is 404 on GitHub), `threejs-devtools-mcp` (devtools bridge binds all interfaces; repo `DmitriyGolub/threejs-devtools-mcp`) and `simple-loki-mcp` (three tools with empty descriptions; repo `ghrud92/simple-loki-mcp`).
