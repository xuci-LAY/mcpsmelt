# @offorte/mcp-server 4.1.0 — stdio-by-default Offorte proposal server with an opt-in Streamable HTTP mode that is locked down by default (clean, probed)

**Verdict:** clean (probed) — probed on Node v24.24.0 (Linux) from the unpacked npm tarball against a logging mock Offorte API. No defect found. Default transport is stdio and refuses to start without credentials; the opt-in HTTP mode (`TRANSPORT_TYPE=httpStream`) binds `localhost` (127.0.0.1) by default, requires either per-request `Authorization: Bearer ofk_…` + `X-Offorte-Account` or a single-account env key, refuses browser origins other than loopback on localhost or in single-account mode, validates `Host` on localhost, never echoes non-loopback CORS origins, caps the body at 1 MiB and rejects batches. Outbound requests pin the API host to https (http only for loopback), refuse redirects, and validate every path segment.

## What it is

- npm `@offorte/mcp-server` 4.1.0 — "Offorte MCP Server": create, send and track proposals (33 tools). MIT; ESM; bin `offorte-mcp-server` → `dist/server.js`; main `dist/server.js`; engines node >=24; deps `zod` 4.6.7, `hono` 4.13.19, `axios` 1.22.0, `outdent` 0.8.0, `@hono/node-server` 2.1.8, `@modelcontextprotocol/hono` 2.0.2, `@modelcontextprotocol/server` 2.4.0. 16 versions since 2025-05-24T04:34:10Z; 4.1.0 published 2026-12-24T10:36:06Z; 11 files, 278,330 B unpacked (`dist/server.js` 10,072 B, `dist/library.js` 478 B, `dist/chunk-LVS6QQPT.js` 70,953 B, README 21,142 B); tarball 64,949 B, sha1 `5c1dad18…` = dist.shasum, sha256 `82f4bacd…`.
- Weekly downloads 2026-12-25..31 = **385** (76/54/59/50/62/66/18).
- Repo `offorte/offorte-mcp-server`: public, MIT, 5 stars, 5 forks, `main`, has_issues true, not archived, created 2025-05-14T15:04:01Z, pushed 2026-12-24T10:30:21Z, 110 tree entries including `test/contract/*.test.ts` and a `mock-api.ts`; no `SECURITY.md` (root and `.github/` 404), PVR disabled; 19 issues/PRs, all closed pull requests (latest #18 stricter input + API size limits, #16 tool labels + small protections, #14/#15 stop reading `.env` and check the API host), 0 open issues.

## Transport surface

- **Default is stdio.** `TRANSPORT_TYPE` defaults to `stdio`; `sse` is deprecated, prints a warning and becomes `httpStream` (the `/sse` endpoint is gone). stdio mode exits 1 unless both `OFFORTE_ACCOUNT_NAME` and `OFFORTE_API_KEY` are set; setting exactly one exits 1.
- **HTTP opt-in** (`TRANSPORT_TYPE=httpStream`): one route, `POST /mcp`, stateless (`@modelcontextprotocol/server` `createMcpHandler`), plus unauthenticated `GET /health` ("✓ Ok"), `GET /ping` ("pong"), `GET /ready` (`{"status":"ready"}`, 503 while draining). `GET`/`DELETE /mcp` → 405 with `Allow: POST`.
- **Listening socket**: `HOST` defaults to `localhost` → observed `LISTEN 127.0.0.1:9434` only (`[::1]:9434` refused); `PORT` default 3000. `0.0.0.0` is documented for containers.
- **Inbound auth**: per-request mode (no env creds) requires `Authorization: Bearer ofk_<key>` (regex `^Bearer\s+(ofk_\S+)$`) **and** `X-Offorte-Account` matching letters/digits/hyphens; otherwise 401 with `WWW-Authenticate: Bearer`. Single-account mode (env creds) refuses any `Authorization` or `X-Offorte-Account` header with 400 ("This server runs in single-account mode. Remove the … header."). Auth is checked before the body is read.
- **Host / Origin / CORS**: `localhostOriginValidation` runs when the host is loopback or in single-account mode; `hostHeaderValidation` runs on loopback (localhost names + `ALLOWED_HOSTS`). `hono/cors` echoes the `Origin` only for loopback origins; exposes `Mcp-Session-Id`, `WWW-Authenticate`; allows `Authorization`, `Mcp-Session-Id`, `Mcp-Protocol-Version`, `X-Offorte-Account` etc. `/mcp` responses carry `Cache-Control: no-store`.
- **Limits**: request body capped at 1,048,576 B → 413; JSON array batch → 400; header/request/answer timeouts 10 s / 60 s / 120 s; 100 connections; `maxToolInputElements` 20,000.
- **Outbound** (`chunk-LVS6QQPT.js`): `OFFORTE_API_HOST` must be https (http only for localhost/127.0.0.1/[::1]) with no userinfo, default `https://gateway.offorte.com/api/v2/`; account name validated by regex; path built from the account prefix, then rejects schemes (`//…`, `x:`), dot segments (also `%2e`) and any URL not starting with the account prefix; `pathSegment` rejects `/`, `\` and `.`/`..` in raw and decoded form then `encodeURIComponent`; `Authorization: Bearer` only, `maxRedirects: 0`, 10 MB answer cap, 5 MB body cap, 30 s timeout, `User-Agent: offorte-mcp-server/<version>`.

## Tools and probes (live, Node v24.24.0)

- stdio without creds: exit 1, stdout 0 B, stderr one line "Invalid environment variables: stdio mode needs OFFORTE_ACCOUNT_NAME and OFFORTE_API_KEY.". stdio with creds: stdout exactly 2 JSON-RPC lines (initialize, tools/list), stderr 0 B; 33 tools; a tool call before `get_initial_context` returns isError "Initial context has not been set.".
- HTTP per-request mode (`HOST=127.0.0.1 PORT=9431`, `OFFORTE_API_HOST=http://localhost:9412/api` mock): no auth → 401 + `WWW-Authenticate: Bearer`; token only or `X-Offorte-Account: bad/name` → 401; `Origin: http://evil.example` → 403 "Invalid Origin: evil.example"; `Host: evil.example` → 403 "Invalid Host: evil.example"; `Origin: http://localhost:5173` → 200 SSE, `access-control-allow-origin: http://localhost:5173`; `OPTIONS` with evil Origin → 403; missing `Accept: application/json, text/event-stream` → 406; batch → 400; 1.1 MB body → 413; `GET /mcp` → 405.
- `tools/list` → **33 tools, 33/33 annotated** (18 `readOnlyHint: true`, 9 `destructiveHint: true`, 6 neither; titles + `outputSchema`).
- `tools/call` with mock: `get_account_users` → mock logged `GET /api/acme-co/account/users`, `Authorization: Bearer ofk_testkey123`, UA `offorte-mcp-server/0.0.0`; `get_proposal_details {proposal_id:12}` → `GET /api/acme-co/proposals/12/details/`; `search_proposals {"search":"a/b?c=../d&e"}` → `GET /api/acme-co/proposals/open/?query=a%2Fb%3Fc%3D..%2Fd%26e` (encoded); `delete_proposal 5` → `DELETE /api/acme-co/proposals/5/`; `send_proposal 5` → `POST /api/acme-co/proposals/5/send/`; `contact_id: "7/../../x"` → validation error (must match `/^\d+$/`), numeric `contact_id` → validation error.

## Non-loopback modes

- `HOST=0.0.0.0`, per-request credentials, no `ALLOWED_HOSTS` (port 9432): 401 without auth; `Origin: http://evil.example` → 200 and `Host: evil.example` → 200. This is documented in the README ("On another address, the server checks Host only when ALLOWED_HOSTS is set"; Origin is enforced on localhost or in single-account mode), CORS still never echoes a non-loopback origin, and a per-request `ofk_` key is still required — so it is by design, not filed.
- `HOST=0.0.0.0`, single-account env key (port 9433): initialize without auth → 200; any `Authorization` header → 400; `Origin: http://evil.example` → 403; a tool call sent `Authorization: Bearer ofk_envkey` from env.

## Observations (not filed)

- README explicitly warns that in single-account mode "Anyone who can reach the port acts as this account, so do not expose the port".
- `/health`, `/ping`, `/ready` are unauthenticated (no data beyond status).
- `serverInfo.version` is `0.0.0` when `npm_package_version` is not set (running `dist/server.js` directly instead of via npm).
- A client-requested `protocolVersion` of `2025-03-26` is accepted and echoed (lenient negotiation; README names 2026-07-28 and 2025-11-25).
- Unknown extra tool arguments are silently stripped by zod.

## Method notes

- Unpacked tarball installed with `npm install --omit=dev --registry=https://registry.npmjs.org/` under Node v24.24.0 (engines node >=24) → 26 MB `node_modules`; server started with `env -i` and a fake HOME.
- Mock Offorte API (`tmp/c478/proj/mock_api.py`) on 127.0.0.1:9412 logs method, path, `Authorization`, `X-Offorte-Account`, UA and body.
- No real Offorte account or API key was used; no live gateway calls were made.
