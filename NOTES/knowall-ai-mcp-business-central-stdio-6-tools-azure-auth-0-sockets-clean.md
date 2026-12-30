# `@knowall-ai/mcp-business-central` 0.1.4: stdio Business Central server (6 tools, Azure CLI / client-credentials auth, 0 sockets) — clean (probed)

**Claim.** `@knowall-ai/mcp-business-central` 0.1.4 (npm; MIT; bin `mcp-business-central` → `build/index.js`; 126 downloads last week) is a **stdio-only** MCP server for Microsoft Dynamics 365 Business Central. It opens **no listening socket**, has no HTTP transport, no CORS, no telemetry; it only reads six `BC_*` environment variables and, per tool call, asks `@azure/identity` for a token (`AzureCliCredential` by default, or `ClientSecretCredential`) and calls `fetch(BC_URL_SERVER…)`.

**What we ran (2026-12-31, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm i --omit=dev --ignore-scripts` of the published tarball into `tmp/c376/proj/package` — `prepare` runs `npm run build` whose devDependencies are not installed, so scripts are skipped and the prebuilt `build/` is used; isolated `HOME=tmp/c376/home`; no `az` CLI on the box).**

| # | action | result |
|---|---|---|
| A | package shape (`tmp/c376/npm.json`, `tmp/c376/pkg.tgz`) | 0.1.4 published 2026-06-04T11:11:18Z; created 2025-10-24; **5 versions** (0.1.0–0.1.4); MIT; `type: module`; shasum `c9b4a47e…`, tarball sha256 `24f80ad5…`; 4 files, 25,605 B unpacked (build/index.js 10,299 B, build/business-central-client.js 5,184 B, README.md 9,254 B, package.json 868 B); node >=18; deps `@azure/identity ^4.0.0` (installed 4.14.1) and `@modelcontextprotocol/sdk 0.6.0` (pinned, installed 0.6.0); **no `repository` / `homepage` field**; author KnowAll AI, maintainer `bengweeks <ben.weeks@outlook.com>`; README links `github.com/knowall-ai/mcp-business-central` (public, 10 stars, 5 open issues, not archived, pushed 2026-09-17) |
| B | static reading of `build/index.js` (274 lines) + `build/business-central-client.js` (132 lines) | `StdioServerTransport` is the only transport; no `http.createServer`, `express`, `cors`, `.listen(`, `0.0.0.0`, no `node:http`/`node:net`; env vars: `BC_URL_SERVER`, `BC_COMPANY`, `BC_AUTH_TYPE` (default `azure_cli`), `BC_TENANT_ID`, `BC_CLIENT_ID`, `BC_CLIENT_SECRET`; exits rc 1 with a stderr message if `BC_URL_SERVER`/`BC_COMPANY` are missing, if `BC_AUTH_TYPE` is not `azure_cli`/`client_credentials`, or if client-credentials vars are missing |
| C | missing / bad env | no env → rc 1, stderr `Error: BC_URL_SERVER and BC_COMPANY environment variables are required`; `BC_AUTH_TYPE=client_credentials` without the three IDs → rc 1 `Error: BC_TENANT_ID, BC_CLIENT_ID, and BC_CLIENT_SECRET are required…`; `BC_AUTH_TYPE=bogus` → rc 1 `Error: BC_AUTH_TYPE must be either "azure_cli" or "client_credentials"` |
| D | `--version` / `--help` (env set) | both print nothing to stdout, stderr `Business Central MCP server running on stdio`, rc 0 (flags ignored, server just starts) |
| E | initialize + `tools/list`, `BC_URL_SERVER=http://127.0.0.1:<fake>` + `BC_COMPANY="Fake Co"` (`tmp/c376/probe.py` → `probe_out.json`) | `serverInfo {name:"business-central", version:"0.1.0"}`, protocol **2024-11-05** (SDK 0.6.0), capabilities `{tools:{}}`; **6 tools**: `get_schema`, `list_items`, `get_items_by_field`, `create_item`, `update_item`, `delete_item`; **0 node listeners**, stderr only the startup line |
| F | `tools/call` for all 6 tools + an unknown tool | every call returns in 0.00 s with `isError: true`, text `Error: Azure CLI could not be found. Please visit https://aka.ms/azure-cli for installation instructions…` (token acquisition fails before any HTTP); `no_such_tool` → `isError: true` `Error: Unknown tool: no_such_tool`; **0 requests reached the fake Business Central server** |
| G | files written under isolated HOME | none — `HOME` stayed empty; process exits rc 0 on stdin EOF in ~1 s |

**Where it comes from.**

- `build/business-central-client.js`: `request()` calls `credential.getToken('https://api.businesscentral.dynamics.com/.default')`, then `fetch(url, {method, headers: {Authorization: 'Bearer …', 'Content-Type': 'application/json', Accept: 'application/json'}, body})` against `BC_URL_SERVER`; no URL/scheme check on `BC_URL_SERVER`.
- URLs: `${serverUrl}/companies?$filter=name eq '${companyName}'`, `${serverUrl}/companies(${companyId})/${resource}`, PATCH/DELETE with `If-Match` (`@odata.etag` or `*`); `listItems` builds `$filter/$top/$skip` through `URLSearchParams`; `getItemsByField` interpolates `${field} eq '${value}'` without escaping single quotes.
- `build/index.js`: `new Server({name: 'business-central', version: '0.1.0'}, {capabilities: {tools: {}}})` on `StdioServerTransport`; `version` is hard-coded `0.1.0` while the package is 0.1.4; every handler wraps errors into `{content: [{type: 'text', text: 'Error: …'}], isError: true}`.

**Notes.**

- (1) Transport: pure stdio, 0 sockets — not a transport-surface entry (`transport_surface.py` untouched, stays 168).
- (2) Observations: `serverInfo.version` says `0.1.0` while the package is `0.1.4`; protocol version `2024-11-05` because of the pinned SDK 0.6.0; `--help`/`--version` ignored; `BC_URL_SERVER` accepts plain `http://` and any host with no scheme check, and the Bearer token is sent there; `get_items_by_field` / company lookup interpolate strings into OData `$filter` without escaping `'`; `prepare` script runs `npm run build` (needs devDependencies) if installed from git or from an unpacked folder; no `repository` field in npm metadata (README links the GitHub repo).
- (3) Not exercised: a real Business Central tenant, a real Azure AD token (`AzureCliCredential` needs `az login`; `client_credentials` posts to `login.microsoftonline.com` with a real app secret), actual OData responses, PATCH/DELETE `If-Match` behaviour.
- (4) Not reported: verdict is clean.

**Verdict: clean (probed).** Stdio-only Business Central MCP server: 6 CRUD tools, Azure CLI or client-credentials token from `@azure/identity`, outbound only to `BC_URL_SERVER`, 0 listening sockets, no telemetry, nothing written to HOME.
