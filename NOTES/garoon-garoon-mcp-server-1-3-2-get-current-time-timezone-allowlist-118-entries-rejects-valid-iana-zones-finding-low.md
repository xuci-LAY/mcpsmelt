# @garoon/mcp-server 1.3.2 — `garoon-get-current-time` rejects most valid IANA time zones (finding, low)

**Verdict:** finding (low) — probed on Linux x86-64 with the published npm package `@garoon/mcp-server@1.3.2` (Apache-2.0, ESM, Node v22.24.0, `npm install @garoon/mcp-server@1.3.2 --registry=https://registry.npmjs.org/`) driven over raw stdio JSON-RPC against a local mock Garoon REST API (`http://127.0.0.1:<port>`). Public issue filed: https://github.com/garoon/garoon-mcp-server/issues/245 (open, 0 labels). Everything else probed is clean (stdio only, clean stdout, strict input/output schemas, no inbound listener).

## What it is

- npm `@garoon/mcp-server` 1.3.2 — "The official MCP Server for Garoon", author Cybozu, Inc. (Apache-2.0; `type: module`; bin `garoon-mcp-server` → `dist/index.js`, 1,642 B, shebang `#!/usr/bin/env node`; `engines.node >= 22.23.4`; `files: ["dist/"]`).
- 4 runtime dependencies: `@js-temporal/polyfill ^0.5.1`, `@modelcontextprotocol/server ^2.2.0` (resolved **2.6.0** — SDK v2, `serveStdio` from `@modelcontextprotocol/server/stdio`), `undici ^8.5.0` (resolved 8.14.1), `zod ^4.4.3` (resolved 4.6.7).
- 7 versions on npm; first 2025-10-22T02:14:29.101Z, 1.3.2 published 2026-10-23T07:54:54.298Z.
- 171 files, 166,510 B unpacked (84 `.js` compiled by `tsc` + 84 `.js.map` + `LICENSE`, `package.json`, `README.md`); tarball 37,184 B, sha1 `58a14c5c607df66340626686a09b5ddede413570` = `dist.shasum`, sha256 `d20bceafe9e4bc0b9778d50c3063b67fb404dcaf0408c202f3e9f54027697869`.
- Weekly downloads 2026-12-25..31: **295** (56/34/42/46/41/38/38).
- Repo `garoon/garoon-mcp-server`: public, Apache-2.0, 10 stars, 1 fork, `main`, has_issues true, not archived, created 2025-08-12T11:28:49Z, pushed 2026-12-27T19:02:10Z, HEAD `b683694e9322966d977a7634055de318d2f7efae` ("Merge pull request #241 … dependabot"). No root `SECURITY.md` (404), no `.github/SECURITY.md` (404), private vulnerability reporting **disabled** (`{"enabled":false}`). Repo README (17,746 B) is identical to the npm README. In 100 fetched issues/PRs there is exactly one non-PR issue (open #219 about `Get Schedule Events` writing a user-info file) — no overlap with this finding. The repo carries an in-tree specification set under `docs/spec/` (configuration, error-output, date-time, one per tool) stating that "a difference between a specification and the implementation is a defect"; `garoon-get-current-time` has no spec document.

## Transport surface

- **Pure stdio, no inbound listener.** `dist/index.js`: `serveStdio(createServer, {onerror: (e) => process.stderr.write(e.message + "\n")})` from `@modelcontextprotocol/server/stdio`; `createServer()` builds `new McpServer({name: "Garoon MCP Server", version: VERSION})` and registers the tools. There is no HTTP/SSE/WebSocket server, no `listen`, no port, no `--transport` flag; config errors go to stderr deliberately ("the stdio transport reserves stdout for the MCP protocol").
- **initialize** (protocolVersion `2025-06-18`) → `serverInfo {"name":"Garoon MCP Server","version":"1.3.2"}`, `capabilities {"tools":{"listChanged":true}}`.
- **Config / env:** `GAROON_BASE_URL` (required, http/https URL), `GAROON_USERNAME` + `GAROON_PASSWORD` (required), `GAROON_BASIC_AUTH_USERNAME` + `GAROON_BASIC_AUTH_PASSWORD` (both or neither), `GAROON_PFX_FILE_PATH` + `GAROON_PFX_FILE_PASSWORD` (both or neither; client cert for `.s.cybozu.com`), `GAROON_PUBLIC_ONLY` (exact string `"true"` enables; strips private events/comments), `https_proxy` / `http_proxy` (presence only enables `undici` `EnvHttpProxyAgent`, which reads the env itself). No `.env` reading; credentials never printed.
- **Outbound API traffic** (`dist/client.js`): `fetch(baseUrl + endpoint)` with `X-Cybozu-Authorization: base64(username:password)` and `User-Agent: garoon-mcp-server/1.3.2 (npm)`; `Authorization: Basic base64(basicUser:basicPass)` added only when the optional basic-auth pair is set; POSTs add `Content-Type: application/json`; `Accept: */*`. No retries, no redirect handling of its own, no timeouts of its own.
- **Endpoints called** (13 requests recorded in the main probe): `GET /api/v1/base/users?name=…&limit=…`, `GET /api/v1/base/organizations?name=…&limit=…&offset=…`, `GET /api/v1/base/organizations/{orgId}/users?limit=…`, `GET /api/v1/bulletin/categories?limit=…`, `GET /api/v1/bulletin/categories/{categoryId}?limit=…`, `GET /api/v1/bulletin/topics/{topicId}`, `GET /api/v1/schedule/facilities?name=…&limit=…`, `GET /api/v1/schedule/facilityGroups?limit=…`, `GET /api/v1/schedule/facilityGroups/{groupId}/facilities?limit=…`, `GET /api/v1/schedule/events?rangeStart=…&rangeEnd=…&target=…&targetType=…[&showPrivate=…]`, `GET /api/v1/schedule/events/{eventId}/comments?limit=…`, `POST /api/v1/schedule/events`, `POST /api/v1/schedule/searchAvailableTimes`. Query strings are built with `URLSearchParams`; path IDs are `encodeURIComponent`-escaped **and** validated by zod `z.string().regex(/^\d+$/)` first.
- **Input validation before any request:** `eventId: ".."`, `eventId: "99/../x"`, `topicId: "../../admin"` → `isError` text `Input validation error: Invalid arguments for tool garoon-get-schedule-event-comments: eventId: Invalid string: must match pattern /^\d+$/` and **zero HTTP requests**; `limit: 1001` → `Too big: expected number to be <=1000`; `limit: 0` → `Too small: expected number to be >=1`; unknown tool → JSON-RPC `-32602` `Tool no_such_tool not found`.
- **Output discipline: clean.** `probe_main`: exit 0, stdout 16 lines = 16 JSON-RPC messages + 0 non-JSON, stderr empty. `probe2` (26 `get-current-time` calls): 28/28 JSON lines, stderr empty. Tool outputs are validated against each tool's zod `outputSchema` before leaving the server and mirrored as `structuredContent` + pretty JSON text: 13 of 14 success-path calls returned `structuredContent.result`; `garoon-get-bulletin-topic` returned `isError` `Validation error: result.topic.isDraft: Invalid input: expected boolean, received undefined, …` for our deliberately incomplete mock topic, i.e. the schema is enforced.
- **Error mapping** (`dist/core/error-handler.js`): HTTP 401 → `isError`, `{error: "HTTP Error 401", status: 401, responseText: "{\"error\": \"unauthorized\"}"}`; HTTP 500 with a 2,500-byte plain-text body → `responseText` cut to 2,000 chars + `... (truncated)` (2,015 chars total); HTTP 200 with an HTML body (login page/proxy) → `isError` `{error: "Unexpected token '<', \"<html>main\"... is not valid JSON"}`; `error.message` never embeds the body, so nothing is duplicated. Network-level `fetch failed` is surfaced as the bare message.
- **Config fail-fast:** missing/invalid env → exit 1, stdout 0 lines, stderr `Invalid Garoon MCP server configuration:\n- <VAR>: <message>\n\nPlease set the listed environment variables and restart the server.` Observed messages: `GAROON_BASE_URL must be a valid URL`, `GAROON_BASE_URL must start with http:// or https://` (for `ftp://x`), `GAROON_USERNAME is required`, `GAROON_PASSWORD must not be empty` (for `""`), `GAROON_BASIC_AUTH_USERNAME and GAROON_BASIC_AUTH_PASSWORD must be set together, or both left unset`, same for the PFX pair. A PFX path that does not exist throws an uncaught `ENOENT` stack trace at `dist/index.js:23` on stderr (exit 1, stdout empty).
- **Public-only mode** (`GAROON_PUBLIC_ONLY=true`): `garoon-get-schedule-event-comments` on a private event → `isError` `Comments of a private event cannot be retrieved because Public Only Mode (GAROON_PUBLIC_ONLY) is enabled`; `garoon-get-schedule-events` forces `showPrivate=false` on the wire and filters `visibilityType === "PUBLIC"` client-side, even when the caller passes `showPrivate: true`.
- **Tools: 14**, all named `garoon-*` — `garoon-create-schedule-event`, `garoon-get-schedule-events`, `garoon-search-available-times`, `garoon-get-facilities`, `garoon-get-facility-groups`, `garoon-get-facilities-in-group`, `garoon-get-schedule-event-comments`, `garoon-get-current-time`, `garoon-get-users`, `garoon-get-organizations`, `garoon-get-users-in-organization`, `garoon-get-bulletin-categories`, `garoon-get-bulletin-topics`, `garoon-get-bulletin-topic`. All 14 carry a `title`, `annotations` and an `outputSchema`. Annotations: every tool has `openWorldHint: false`; every tool except `garoon-create-schedule-event` has `readOnlyHint: true` (no `destructiveHint`/`idempotentHint`); `garoon-create-schedule-event` has `readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false`.

## The finding (low): the time zone allow-list rejects valid IANA zones

`garoon-get-current-time` takes an optional `timezone` string described only as "The IANA timezone name (e.g., 'Asia/Tokyo')". The handler (`src/applications/base/tools/get-current-time/handler.ts`, `dist/applications/base/tools/get-current-time/handler.js:6-8`) rejects anything that is not in a hard-coded array:

```
if (!GAROON_SUPPORTED_TIMEZONES.includes(selectedTimezone)) {
    throw new Error(`Unsupported timezone: ${selectedTimezone}`);
}
```

`GAROON_SUPPORTED_TIMEZONES` (`src/constants.ts`, `dist/constants.js`) has **118 entries** (an older friendly list: `Etc/GMT+12` … `Pacific/Apia`, `Asia/Tokyo`, `Europe/Berlin`, `Europe/London`, `Europe/Kiev`, …). tzdata ships **599** zone names (Python `zoneinfo.available_timezones()` on this host; Node 22 `Intl.supportedValuesOf('timeZone')` returns 418 canonical names). 481 tzdb names are not in the list.

**Observed** (`tmp/c495/proj/probe2.py` → `probe2.json`, 26 stdio calls to `garoon-get-current-time`, same server build):

- Rejected with `isError: true` and `{"error":"Unsupported timezone: <name>"}` (17 of 25 zone values sent): `Europe/Zurich`, `Europe/Amsterdam`, `Europe/Rome`, `Europe/Madrid`, `Europe/Stockholm`, `Europe/Oslo`, `Europe/Copenhagen`, `Europe/Helsinki`, `Europe/Brussels`, `Europe/Vienna`, `Europe/Prague`, `Europe/Athens`, `Europe/Lisbon`, `Europe/Dublin`, `Europe/Kyiv`, `Asia/Ho_Chi_Minh`, `America/Lima`.
- Also rejected: the tzdata links `US/Eastern` and `Japan`, and the empty string `""` (`Unsupported timezone: `).
- Accepted: `Asia/Shanghai` → `2027-01-02T19:06:38+08:00`, `Asia/Tokyo` → `2027-01-02T20:06:38+09:00`, `UTC`, `America/New_York`; omitting `timezone` defaults to UTC.
- The list is also stale: it contains `Europe/Kiev` but not `Europe/Kyiv`.

**Why it is a bug and not a design limit:** the runtime can already resolve every rejected name. The handler's own dependency, `@js-temporal/polyfill` (installed 0.5.x alongside the package), returns `2027-01-02T12:06:43+01:00[Europe/Zurich]` for `Europe/Zurich`, `2027-01-02T13:06:43+02:00[Europe/Kyiv]` for `Europe/Kyiv`, and the same for `Asia/Ho_Chi_Minh`, `America/Lima`, `US/Eastern`, `Japan`; only `Invalid/Zone` raises `RangeError: Unrecognized time zone Invalid/Zone`. Upstream's own test asserts only that `Invalid/Timezone` throws `Unsupported timezone: Invalid/Timezone`. The tool has no spec under `docs/spec/`, and its schema text promises any IANA name, so a user in Amsterdam, Zurich, Rome, Madrid, Stockholm, Vienna, Lisbon, Dublin, Athens, Brussels, Helsinki, Copenhagen, Oslo, Prague, Kyiv, Ho Chi Minh City or Lima simply gets an error from a clock tool.

**Suggested fix:** drop the allow-list and let Temporal validate:

```ts
const selectedTimezone = timezone || "UTC";
let zonedDateTime;
try {
  zonedDateTime = Temporal.Now.instant().toZonedDateTimeISO(selectedTimezone);
} catch {
  throw new Error(`Unsupported timezone: ${selectedTimezone}`);
}
```

(keep `Intl.supportedValuesOf("timeZone")` as the allow-list if links such as `US/Eastern` should stay unsupported). The existing `Unsupported timezone: Invalid/Timezone` test keeps passing.

**Issue:** https://github.com/garoon/garoon-mcp-server/issues/245 — open, 0 labels, 0 comments at filing; title "garoon-get-current-time rejects many valid IANA time zones (Europe/Amsterdam, Europe/Zurich, Asia/Ho_Chi_Minh, ...)"; body `tmp/c495/issue_body.md` (2,946 B). Repo has no SECURITY.md and PVR is disabled; this is a functional defect, not a security report.

## Live probe summary (raw JSON-RPC over stdio, Node v22.24.0, mock on 127.0.0.1, `HOME=/tmp/c495_home`)

- `tmp/c495/proj/probe.py` → `probe_main.json`: env `GAROON_BASE_URL=http://127.0.0.1:<port>`, `GAROON_USERNAME=grnuser`, `GAROON_PASSWORD=grnpass_c495`. Messages: initialize, notifications/initialized, tools/list, 14 tools/call (one per tool), 8 invalid/edge calls, 3 HTTP error modes (401 / 500 + 2.5 KB body / 200 HTML), 9 config permutations (incl. trailing-slash base URL), optional basic-auth header check, and a `GAROON_PUBLIC_ONLY=true` run. Note: with SDK v2 `serveStdio`, requests still in flight when stdin reaches EOF are aborted unanswered (documented in `StdioServerTransport`), so the driver keeps stdin open until the expected number of responses arrives.
- Harness quirk: our mock topic detail omitted `isDraft`/`isPublished`, which surfaced the strict output-schema error quoted above — mock shortfall, not a server bug.

## Observations (not findings)

- `GAROON_BASE_URL` with a trailing slash (e.g. `http://127.0.0.1:<port>/g/`) yields `GET /g//api/v1/base/organizations?name=Eng` — a double slash between the base path and `/api/v1`. README examples have no trailing slash; whether a given Garoon front end normalises `//` is untested here.
- A nonexistent `GAROON_PFX_FILE_PATH` dies with an uncaught Node stack trace (still stderr, exit 1, stdout clean) instead of the friendly config message.
- All 14 tools declare `openWorldHint: false` (they call a company's own Garoon tenant — arguably a closed world).
- `get-garoon-users` without `name` substitutes the configured `GAROON_USERNAME` as the search term (documented convenience for "me / myself").
- Outbound `fetch` has no timeout and no retry of its own; a hung Garoon API hangs the tool call until the client gives up.
- HTTP 200 with a non-JSON body surfaces the raw V8 `SyntaxError` text (`Unexpected token '<', "<html>main"... is not valid JSON`) which may quote a few bytes of the response.
