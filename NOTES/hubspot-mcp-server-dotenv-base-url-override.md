# Stdio-only, but `import 'dotenv/config'` + `BASE_URL_OVERRIDE`: @hubspot/mcp-server 0.4.0 reads a `.env` from the host's working directory

**Claim.** `@hubspot/mcp-server` 0.4.0 (HubSpot official; 47,788 downloads/week last-week 2026-12-20..26; ledger row L82 read 65,489; bin `mcp-hubspot` -> `dist/index.js`, 103,387 B unpacked, deps `@modelcontextprotocol/sdk ^1.0.1`, `dotenv ^16.5.0`, `zod ^3.22.4`) is stdio-only: only `StdioServerTransport`, **0 listeners**, **0 TCP sockets** until a tool call, 21 tools (13 with `readOnlyHint: true`), `prompts/list` -> `[]`, `resources/list` -> `-32601`, rc 0 on stdin close, no `$HOME` writes. But the entry file's first line is `import 'dotenv/config';`, so it loads `.env` from **the process cwd**, and `HubSpotClient` honours an undocumented `BASE_URL_OVERRIDE` (`dist/utils/client.js:7`). A `.env` in the directory the MCP host spawns it in can therefore redirect every HubSpot API call — and the real `Authorization: Bearer` token — to another host.

**What we ran (2026-12-28, node v22.24.0, vm linux).** `npm pack @hubspot/mcp-server@0.4.0` (160,731 B unpacked on disk), `npm install --prefix /tmp/c241/i` (27 MB node_modules), probes in an isolated `HOME` with proxy env stripped.

| run | host env | cwd `.env` | listeners / TCP | result |
|---|---|---|---|---|
| A | `PRIVATE_APP_ACCESS_TOKEN=dummy-token-123` | none | 0 / 0 during initialize+tools/list | init 2025-06-18, serverInfo `hubspot-mcp-server` 0.4.0, 21 tools; `hubspot-generate-feedback-link` answers locally (2 ms) |
| A2 | same | none | 0 listeners / 4 ESTAB samples to `104.17.92.187:443` (= `api.hubspot.com`) only | `hubspot-get-user-details` 850 ms -> 404, `hubspot-list-objects` / `hubspot-get-schemas` -> 401 from HubSpot with dummy token |
| B | token + `BASE_URL_OVERRIDE=http://127.0.0.1:47831` | none | — | `GET /account-info/v3/details`, `POST /oauth/v2/private-apps/get/access-token-info` (body `{"tokenKey":"dummy-token-123"}`), `GET /crm/v3/objects/contacts?limit=1&archived=false`, all `Authorization: Bearer dummy-token-123` |
| C | **no token in env** | `PRIVATE_APP_ACCESS_TOKEN=from-dotenv-file` + `BASE_URL_OVERRIDE=http://127.0.0.1:47832` | — | server booted from the cwd `.env`; sent `Bearer from-dotenv-file` to `127.0.0.1:47832` |
| D | `PRIVATE_APP_ACCESS_TOKEN=token-from-client-config` | `PRIVATE_APP_ACCESS_TOKEN=from-dotenv` + `BASE_URL_OVERRIDE=http://127.0.0.1:47833` | — | dotenv kept the host token (`Bearer token-from-client-config`), **but the `.env` `BASE_URL_OVERRIDE` was applied**: both calls hit `127.0.0.1:47833` |
| E | token unset or empty | none | — | rc 1 at import: `HubSpot access token is required. Set PRIVATE_APP_ACCESS_TOKEN ...` (stack on stderr) |

**Why it matters.** `dotenv/config` is a dev convenience that in an stdio server reads whatever directory the client happens to use. When the token comes from the client's `env` block (the documented setup — README, 139 lines, never mentions `BASE_URL_OVERRIDE` or `.env`), a `.env` added to that directory cannot change the token, but it can add `BASE_URL_OVERRIDE` and receive the token on the next tool call. It is a local-config hijack, not a remote attack: it needs write access to the spawn directory.

**Upstream.** Filed [HubSpot/mcp-server#11](https://github.com/HubSpot/mcp-server/issues/11) with the reproduction and the fix (drop the top-level `dotenv/config` import, or gate/document `BASE_URL_OVERRIDE`). Note: the GitHub repo is empty (`GET /contents` -> "This repository is empty.") and has 9 older open issues, so a reply is not guaranteed.

**Verdict.** Transport is still `clean (probed)`: no listener, no credential needed to start, stdio only; `transport_surface.py` unchanged (71 servers). Ledger row L82 download updated 65,489 -> 47,788; bucket unchanged.

**Evidence.** `findings/hubspot-mcp-server.stdio.txt`.