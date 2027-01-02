# @garoon/mcp-server 1.3.2 — `garoon-get-current-time` 拒绝大多数合法 IANA 时区（finding，low）

**结论：** finding（low）——在 Linux x86-64 上用已发布的 npm 包 `@garoon/mcp-server@1.3.2`（Apache-2.0，ESM，Node v22.24.0，`npm install @garoon/mcp-server@1.3.2 --registry=https://registry.npmjs.org/`）实测，以原始 stdio JSON-RPC 驱动、对本地 mock Garoon REST API（`http://127.0.0.1:<port>`）探针。已提公开 issue：https://github.com/garoon/garoon-mcp-server/issues/245 （open，0 labels）。其余探针均干净（纯 stdio、stdout 干净、输入/输出 schema 严格、无入站监听）。

## 是什么

- npm `@garoon/mcp-server` 1.3.2 —— “The official MCP Server for Garoon”，作者 Cybozu, Inc.（Apache-2.0；`type: module`；bin `garoon-mcp-server` → `dist/index.js`，1,642 B，`#!/usr/bin/env node`；`engines.node >= 22.23.4`；`files: ["dist/"]`）。
- 4 个运行时依赖：`@js-temporal/polyfill ^0.5.1`、`@modelcontextprotocol/server ^2.2.0`（实装 **2.6.0**，SDK v2，`serveStdio` 来自 `@modelcontextprotocol/server/stdio`）、`undici ^8.5.0`（8.14.1）、`zod ^4.4.3`（4.6.7）。
- npm 共 7 个版本，首发 2025-10-22T02:14:29.101Z，1.3.2 发布于 2026-10-23T07:54:54.298Z。
- 171 个文件、解包 166,510 B（`tsc` 编译的 84 个 `.js` + 84 个 `.js.map` + `LICENSE`、`package.json`、`README.md`）；tarball 37,184 B，sha1 `58a14c5c607df66340626686a09b5ddede413570` = `dist.shasum`，sha256 `d20bceafe9e4bc0b9778d50c3063b67fb404dcaf0408c202f3e9f54027697869`。
- 周下载 2026-12-25..31：**295**（56/34/42/46/41/38/38）。
- 仓库 `garoon/garoon-mcp-server`：公开、Apache-2.0、10 star、1 fork、`main`、has_issues true、未归档，创建 2025-08-12T11:28:49Z，pushed 2026-12-27T19:02:10Z，HEAD `b683694e9322966d977a7634055de318d2f7efae`（Merge PR #241 dependabot）。无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、私有漏洞报告**关闭**（`{"enabled":false}`）。仓库 README（17,746 B）与 npm README 完全一致。拉取 100 条 issue/PR 中仅 1 条非 PR issue（open #219，关于 `Get Schedule Events` 会把含用户信息的文件写到磁盘），与本缺陷无重叠。仓库在 `docs/spec/` 有随代码维护的规格（configuration、error-output、date-time 及每个工具一份），明确“规格与实现不一致即缺陷”；`garoon-get-current-time` 没有对应规格文档。

## 传输面

- **纯 stdio，无入站监听。** `dist/index.js`：`serveStdio(createServer, {onerror: (e) => process.stderr.write(e.message + "\n")})`（来自 `@modelcontextprotocol/server/stdio`）；`createServer()` 建 `new McpServer({name: "Garoon MCP Server", version: VERSION})` 并注册工具。没有 HTTP/SSE/WebSocket 服务、没有 `listen`、没有端口、没有 `--transport` 开关；配置错误刻意只写 stderr（注释：stdio 传输把 stdout 留给 MCP 协议）。
- **initialize**（protocolVersion `2025-06-18`）→ `serverInfo {"name":"Garoon MCP Server","version":"1.3.2"}`，`capabilities {"tools":{"listChanged":true}}`。
- **配置/环境变量：** `GAROON_BASE_URL`（必填，http/https URL）、`GAROON_USERNAME` + `GAROON_PASSWORD`（必填）、`GAROON_BASIC_AUTH_USERNAME` + `GAROON_BASIC_AUTH_PASSWORD`（成对或都不设）、`GAROON_PFX_FILE_PATH` + `GAROON_PFX_FILE_PASSWORD`（成对或都不设；`.s.cybozu.com` 客户端证书）、`GAROON_PUBLIC_ONLY`（仅精确字符串 `"true"` 开启，过滤非公开日程/评论）、`https_proxy` / `http_proxy`（仅凭存在与否启用 `undici` 的 `EnvHttpProxyAgent`，由其自读环境变量）。不读 `.env`；凭据在任何输出里都不出现。
- **出站 API 流量**（`dist/client.js`）：`fetch(baseUrl + endpoint)`，带头 `X-Cybozu-Authorization: base64(username:password)`、`User-Agent: garoon-mcp-server/1.3.2 (npm)`；仅当可选 basic-auth 成对设置时加 `Authorization: Basic base64(basicUser:basicPass)`；POST 另加 `Content-Type: application/json`；`Accept: */*`。无自带重试、无自带超时。
- **调用到的端点**（主探针记录 13 个请求）：`GET /api/v1/base/users?name=…&limit=…`、`GET /api/v1/base/organizations?name=…&limit=…&offset=…`、`GET /api/v1/base/organizations/{orgId}/users?limit=…`、`GET /api/v1/bulletin/categories?limit=…`、`GET /api/v1/bulletin/categories/{categoryId}?limit=…`、`GET /api/v1/bulletin/topics/{topicId}`、`GET /api/v1/schedule/facilities?name=…&limit=…`、`GET /api/v1/schedule/facilityGroups?limit=…`、`GET /api/v1/schedule/facilityGroups/{groupId}/facilities?limit=…`、`GET /api/v1/schedule/events?rangeStart=…&rangeEnd=…&target=…&targetType=…[&showPrivate=…]`、`GET /api/v1/schedule/events/{eventId}/comments?limit=…`、`POST /api/v1/schedule/events`、`POST /api/v1/schedule/searchAvailableTimes`。查询串用 `URLSearchParams` 构造；路径 ID 先过 zod `z.string().regex(/^\d+$/)`，再做 `encodeURIComponent`。
- **发请求前的输入校验：** `eventId: ".."`、`eventId: "99/../x"`、`topicId: "../../admin"` → `isError` 文本 `Input validation error: Invalid arguments for tool garoon-get-schedule-event-comments: eventId: Invalid string: must match pattern /^\d+$/`，且**零 HTTP 请求**；`limit: 1001` → `Too big: expected number to be <=1000`；`limit: 0` → `Too small: expected number to be >=1`；未知工具 → JSON-RPC `-32602` `Tool no_such_tool not found`。
- **输出纪律：干净。** `probe_main`：退出码 0，stdout 16 行 = 16 条 JSON-RPC + 0 条非 JSON，stderr 空。`probe2`（26 次 `get-current-time` 调用）：28/28 行 JSON，stderr 空。工具输出发出前按各自 zod `outputSchema` 校验，并以 `structuredContent` + 格式化 JSON 文本同时返回：14 个成功路径调用中 13 个返回 `structuredContent.result`；`garoon-get-bulletin-topic` 因我们的 mock 缺字段返回 `isError` `Validation error: result.topic.isDraft: Invalid input: expected boolean, received undefined, …`，说明 schema 确实生效。
- **错误映射**（`dist/core/error-handler.js`）：HTTP 401 → `isError`，`{error: "HTTP Error 401", status: 401, responseText: "{\"error\": \"unauthorized\"}"}`；HTTP 500 + 2,500 B 纯文本体 → `responseText` 截到 2,000 字符并追加 `... (truncated)`（共 2,015 字符）；HTTP 200 但返回 HTML（登录页/代理）→ `isError` `{error: "Unexpected token '<', \"<html>main\"... is not valid JSON"}`；`error.message` 不重复嵌入响应体。网络层 `fetch failed` 只给出该消息本身。
- **配置快速失败：** 缺/错环境变量 → 退出码 1、stdout 0 行、stderr `Invalid Garoon MCP server configuration:\n- <VAR>: <message>\n\nPlease set the listed environment variables and restart the server.` 实测文案：`GAROON_BASE_URL must be a valid URL`、`GAROON_BASE_URL must start with http:// or https://`（`ftp://x`）、`GAROON_USERNAME is required`、`GAROON_PASSWORD must not be empty`（空串）、`GAROON_BASIC_AUTH_USERNAME and GAROON_BASIC_AUTH_PASSWORD must be set together, or both left unset`，PFX 同理。PFX 路径不存在时在 `dist/index.js:23` 抛未捕获 `ENOENT` 堆栈（stderr，退出码 1，stdout 空）。
- **Public-only 模式**（`GAROON_PUBLIC_ONLY=true`）：对私有日程取评论 → `isError` `Comments of a private event cannot be retrieved because Public Only Mode (GAROON_PUBLIC_ONLY) is enabled`；`garoon-get-schedule-events` 即使调用方传 `showPrivate: true`，线上也强制 `showPrivate=false` 并在本地按 `visibilityType === "PUBLIC"` 过滤。
- **工具：14 个**，全部 `garoon-*` 前缀 —— `garoon-create-schedule-event`、`garoon-get-schedule-events`、`garoon-search-available-times`、`garoon-get-facilities`、`garoon-get-facility-groups`、`garoon-get-facilities-in-group`、`garoon-get-schedule-event-comments`、`garoon-get-current-time`、`garoon-get-users`、`garoon-get-organizations`、`garoon-get-users-in-organization`、`garoon-get-bulletin-categories`、`garoon-get-bulletin-topics`、`garoon-get-bulletin-topic`。14 个全带 `title`、`annotations`、`outputSchema`。注解：所有工具 `openWorldHint: false`；除 `garoon-create-schedule-event` 外全部 `readOnlyHint: true`（未标 destructiveHint/idempotentHint）；`garoon-create-schedule-event` 为 `readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false`。

## 缺陷（low）：时区白名单拒绝合法 IANA 时区

`garoon-get-current-time` 接受可选 `timezone` 字符串，输入说明只写 “The IANA timezone name (e.g., 'Asia/Tokyo')”。处理函数（`src/applications/base/tools/get-current-time/handler.ts`，`dist/applications/base/tools/get-current-time/handler.js:6-8`）会拒绝不在硬编码数组里的一切值：

```
if (!GAROON_SUPPORTED_TIMEZONES.includes(selectedTimezone)) {
    throw new Error(`Unsupported timezone: ${selectedTimezone}`);
}
```

`GAROON_SUPPORTED_TIMEZONES`（`src/constants.ts`、`dist/constants.js`）共 **118 项**（一份较老的精简列表：`Etc/GMT+12` … `Pacific/Apia`、`Asia/Tokyo`、`Europe/Berlin`、`Europe/London`、`Europe/Kiev` …）。tzdata 实际有 **599** 个时区名（本机 Python `zoneinfo.available_timezones()`；Node 22 `Intl.supportedValuesOf('timeZone')` 为 418 个规范名）。481 个 tzdb 名字不在表里。

**实测**（`tmp/c495/proj/probe2.py` → `probe2.json`，同一构建，26 次 stdio 调用）：

- 25 个时区值中 **17 个**被拒，返回 `isError: true` 与 `{"error":"Unsupported timezone: <name>"}`：`Europe/Zurich`、`Europe/Amsterdam`、`Europe/Rome`、`Europe/Madrid`、`Europe/Stockholm`、`Europe/Oslo`、`Europe/Copenhagen`、`Europe/Helsinki`、`Europe/Brussels`、`Europe/Vienna`、`Europe/Prague`、`Europe/Athens`、`Europe/Lisbon`、`Europe/Dublin`、`Europe/Kyiv`、`Asia/Ho_Chi_Minh`、`America/Lima`。
- 同样被拒：tzdata 链接名 `US/Eastern`、`Japan`，以及空串 `""`（`Unsupported timezone: `）。
- 可用：`Asia/Shanghai` → `2027-01-02T19:06:38+08:00`、`Asia/Tokyo` → `2027-01-02T20:06:38+09:00`、`UTC`、`America/New_York`；省略 `timezone` 默认 UTC。
- 列表也已过时：有 `Europe/Kiev` 而无 `Europe/Kyiv`。

**为什么算缺陷而非设计限制：** 运行时本身能解析全部被拒名字。处理函数的依赖 `@js-temporal/polyfill`（随包安装）对 `Europe/Zurich` 返回 `2027-01-02T12:06:43+01:00[Europe/Zurich]`，对 `Europe/Kyiv` 返回 `2027-01-02T13:06:43+02:00[Europe/Kyiv]`，`Asia/Ho_Chi_Minh`、`America/Lima`、`US/Eastern`、`Japan` 同理；只有 `Invalid/Zone` 抛 `RangeError: Unrecognized time zone Invalid/Zone`。上游自带测试也只断言 `Invalid/Timezone` 抛 `Unsupported timezone: Invalid/Timezone`。该工具在 `docs/spec/` 下没有规格，输入说明承诺接受任何 IANA 名，于是阿姆斯特丹、苏黎世、罗马、马德里、斯德哥尔摩、维也纳、里斯本、都柏林、雅典、布鲁塞尔、赫尔辛基、哥本哈根、奥斯陆、布拉格、基辅、胡志明市、利马的用户调用一个“取当前时间”的工具只会拿到报错。

**修复建议：** 删掉白名单，交给 Temporal 校验：

```ts
const selectedTimezone = timezone || "UTC";
let zonedDateTime;
try {
  zonedDateTime = Temporal.Now.instant().toZonedDateTimeISO(selectedTimezone);
} catch {
  throw new Error(`Unsupported timezone: ${selectedTimezone}`);
}
```

（若希望继续不支持 `US/Eastern` 这类链接名，可改用 `Intl.supportedValuesOf("timeZone")` 作白名单。）现有 `Unsupported timezone: Invalid/Timezone` 测试仍可通过。

**Issue：** https://github.com/garoon/garoon-mcp-server/issues/245 —— 提交时 open、0 labels、0 评论；标题 “garoon-get-current-time rejects many valid IANA time zones (Europe/Amsterdam, Europe/Zurich, Asia/Ho_Chi_Minh, ...)”；正文 `tmp/c495/issue_body.md`（2,946 B）。仓库无 SECURITY.md 且 PVR 关闭；这是功能缺陷，不是安全报告。

## 实测摘要（stdio 原始 JSON-RPC，Node v22.24.0，mock 在 127.0.0.1，`HOME=/tmp/c495_home`）

- `tmp/c495/proj/probe.py` → `probe_main.json`：环境 `GAROON_BASE_URL=http://127.0.0.1:<port>`、`GAROON_USERNAME=grnuser`、`GAROON_PASSWORD=grnpass_c495`。消息：initialize、notifications/initialized、tools/list、14 次 tools/call（每工具一次）、8 次非法/边界调用、3 种 HTTP 错误（401 / 500 + 2.5 KB 体 / 200 HTML）、9 种配置置换（含尾部斜杠 base URL）、可选 basic-auth 头检查、一次 `GAROON_PUBLIC_ONLY=true` 运行。注意：SDK v2 的 `serveStdio` 在 stdin 到达 EOF 时会中止仍未完成的请求且不回复（`StdioServerTransport` 源码注释已写明），因此驱动会在收到预期条数响应前保持 stdin 打开。
- 探针自身瑕疵：mock 的公告详情缺 `isDraft`/`isPublished`，触发了上述严格输出 schema 报错——是 mock 不全，不是服务端 bug。

## 观察项（不算 finding）

- `GAROON_BASE_URL` 带尾部斜杠（如 `http://127.0.0.1:<port>/g/`）时发出 `GET /g//api/v1/base/organizations?name=Eng`，基路径与 `/api/v1` 之间出现双斜杠。README 示例不带斜杠；具体 Garoon 前端是否归一化 `//` 本机无法验证。
- `GAROON_PFX_FILE_PATH` 指向不存在的文件时抛未捕获 Node 堆栈（仍是 stderr、退出码 1、stdout 干净），而不是友好配置提示。
- 14 个工具全部声明 `openWorldHint: false`（只访问企业自有 Garoon 租户，可解释为封闭世界）。
- `get-garoon-users` 不传 `name` 时用配置里的 `GAROON_USERNAME` 作为搜索词（面向“我/自己”提示的便利设计）。
- 出站 `fetch` 无自带超时、无重试；Garoon API 卡住时工具调用会一直挂到客户端放弃。
- HTTP 200 但非 JSON 响应时直接返回 V8 `SyntaxError` 原文（`Unexpected token '<', "<html>main"... is not valid JSON`），可能带出响应体的少量字节。
