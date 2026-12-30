# `@umami/mcp` 0.2.0：Umami Analytics 官方 MCP server——CLI 纯 stdio，23 个只读工具用用户自己的 key 调 Umami API，0 个监听 socket，无遥测——clean（577/周）

**结论。** `@umami/mcp` 0.2.0（bin `umami-mcp` → `bin/umami-mcp.js` → `dist/cli.js`，MIT，Umami Software, Inc.）是 Umami 官方的 Umami Analytics MCP server。发布的 CLI 只走 stdio（`@modelcontextprotocol/server/stdio` 2.6.0 的 `serveStdio` + `StdioServerTransport`），暴露 23 个只读工具，通过 `@umami/api-client` 用用户自己的 API key 调配置的 Umami HTTP API。包里还导出 `createUmamiMcpHttpHandler` 供嵌入 web 框架，但那只是库级 handler（不监听端口；宿主必须自己验 bearer 并传 `authInfo`，否则抛错）。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install --registry=https://registry.npmjs.org @umami/mcp@0.2.0` → 6 个包、25 MB，装在 `tmp/c361/proj`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c361/package/`） | 13 个文件、解包 768,092 B，shasum `f80d93bf…`，tarball sha256 `7464d94a…`；2 个版本（0.1.0、0.2.0），创建于 2026-09-10T07:08:24Z，`latest` 0.2.0 发布于 2026-09-10T07:40:45Z；MIT；Umami Software, Inc. `<hello@umami.is>`；bin `umami-mcp`；node `>=20`；依赖 `@modelcontextprotocol/server ^2.0.0`（2.6.0）、`@umami/api-client ^0.81.0`、`zod ^4.4.3`；**`package.json` 无 `repository` 字段**，GitHub `umami-software/mcp` 404，未找到官方仓库；api.npmjs.org 2026-12-23..29 = **577/周** |
| B | 静态 grep `dist/cli.js` / `dist/index.js` | 无 `.listen(`、`createServer`、`express`、`hono`；CLI 调 `serveUmamiStdio()` → `serveStdio()`（`@modelcontextprotocol/server/stdio`）+ `new StdioServerTransport()`；无 telemetry/analytics/segment/posthog/sentry 代码；`createUmamiMcpHttpHandler`（仅导出）包 `createMcpHandler`，缺 `ctx.authInfo` 时**抛错** `"MCP request is missing authInfo. Verify the bearer token before dispatch."` |
| C | 不带凭据启动 | 退出码 **1**，stderr `Missing credentials. Set UMAMI_API_TOKEN (self-hosted API key or login token) or UMAMI_API_KEY (Umami Cloud).`（`tmp/c361/nocreds.err`） |
| D | stdio 探针，本机 127.0.0.1 放假 Umami API，`UMAMI_API_URL=http://127.0.0.1:<port>/v1`，`UMAMI_API_TOKEN=umami_probe_key_123`（`tmp/c361/probe_stdio.py` → `tmp/c361/probe_out.txt`；UUID 那次 → `tmp/c361/probe_uuid_out.txt`） | `initialize` → 协议 2025-06-18，caps `{"tools":{"listChanged":true}}`，serverInfo `{"name":"umami","version":"0.1.0"}`；`tools/list` → **23 个工具**（`list_websites`、`get_website_daterange`、`get_website_stats`、`get_website_traffic`、`get_website_metrics`、`get_realtime`、`get_events`、`get_event_stats`、`get_event_series`、`get_event_properties`、`get_sessions`、`get_session_stats`、`get_session`、`get_annotations`、`list_segments`、`list_funnels`、`run_funnel`、`get_goals`、`run_journey`、`run_retention`、`run_attribution`、`get_revenue`、`get_performance`），**全部 `readOnlyHint: true`**；`tools/call list_websites` → GET `/v1/websites?page=1&pageSize=20&includeTeams=true`，带 `Authorization: Bearer umami_probe_key_123`，假数据同时以文本和 `structuredContent` 返回；`tools/call get_website_stats` 空参数 → `isError: true` 的 zod 校验文本；带 UUID + `startAt` → GET `/v1/websites/<uuid>/stats?startAt=…&endAt=…`；缺 `startAt` → `isError: true`；`tools/call no_such_tool` → **-32602** `Tool no_such_tool not found`；`resources/list` → -32601 |
| E | 监听面 | 运行期间 `ss -ltnpH` 20 行（基线 19 + 我们放假 API 的 python 127.0.0.1），**node 拥有 0 行**（`tmp/c361/ss_during.txt`） |
| F | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`；`SPY_LOG=tmp/c361/netspy.log`） | 恰好 1 个请求：`fetch 127.0.0.1 /v1/websites?page=1&pageSize=20&includeTeams=true`——只连配置的 API 地址，没有其他主机 |
| G | stderr 日志 | 每次工具调用一行 JSON：`{"event":"tool_call","tool":"get_website_stats","websiteId":"…","ok":true,"durationMs":39}`——工具名、websiteId、ok、耗时，失败时加 errorCode/status；**不含 token、不含 API key、不含响应数据** |

**来源。**

- `dist/cli.js` 尾部（`src/stdio.ts`、`src/cli.ts`）：`serveUmamiStdio()` 构造 `new UmamiClient(resolveClientOptions(process.env))`，再 `serveStdio(() => createUmamiMcpServer({client, logger: stderrLogger}))`；CLI 入口顶层 try/catch 把错误打到 stderr 并 `process.exit(1)`。
- `resolveClientOptions`：`UMAMI_API_URL`（完整 base）> `UMAMI_URL`（追加 `/api`），token 取 `UMAMI_API_TOKEN`（自建）或 `UMAMI_API_KEY`（Cloud）；两者至少有一个。
- `dist/index.js`（`src/http.ts`，仅导出）：`createUmamiMcpHttpHandler(options)` 返回 `createMcpHandler(async (ctx) => { if (!ctx.authInfo) throw …; const client = await options.createClient(authInfo, ctx); … }, {legacy:"stateless"})`——bearer 校验交给嵌入的宿主；本包自己不建也不绑任何 server。
- `registerTool`（`dist/cli.js:149-184`）：注解 `{...READ_ONLY, ...definition.annotations}`；通过 `context.logger`（stderr JSON）记 `tool_call` 事件。
- README 写明 Cloud 远程端点 `https://cloud.umami.is/mcp`、自建远程 `/mcp` 需 `MCP_ENABLED=1`，以及本地 stdio 配置（`npx -y @umami/mcp` 配 `UMAMI_URL` + `UMAMI_API_TOKEN` 或 `UMAMI_API_KEY`）。

**备注。**

- (1) clean，不是 finding：CLI 纯 stdio、0 个监听 socket、出站只到配置的 Umami API 且用用户自己的 key，23 个工具全部标注 `readOnlyHint: true`，参数经 zod 校验后才进 handler，未知工具返回 -32602，无遥测，日志不打印 token。
- (2) 观察项：(a) `dist/cli.js:1532` 的 `SERVER_VERSION = "0.1.0"`，而 npm 包是 0.2.0 → `serverInfo.version` 过时（外观问题，且没有仓库/渠道可报）；(b) `package.json` 无 `repository`，未找到官方 GitHub 仓库 → 无处可报；(c) `zod` v4 的 `uuid()` 会拒绝版本/变体位不符合 RFC 形状的 UUID（正常行为，不是 bug）。
- (3) 未上报：clean，且没有公开仓库或 SECURITY.md 可提交。
- (4) 未测：真实 Umami Cloud / 自建端点（无账号）；导出的 `createUmamiMcpHttpHandler` 在真实框架/鉴权宿主下的行为；Cloud 远程端点自身的传输面（托管服务，不在本地探针范围）。

**判定：clean (probed)。** Umami 官方 stdio MCP server：0 个监听 socket，出站只有一个主机（配置的 API），23 个只读工具，无遥测。

**证据。** `findings/umami-mcp.stdio.txt`；探针 `tmp/c361/probe_stdio.py` → `tmp/c361/probe_out.txt`、`tmp/c361/probe_uuid_out.txt`、`tmp/c361/nocreds.err`；间谍 `tmp/c361/netspy.cjs` → `tmp/c361/netspy.log`；`tmp/c361/ss_during.txt`；registry `tmp/c361_npm.json`；源码快照 `tmp/c361/package/`；安装目录 `tmp/c361/proj`。不在 `transport_surface.py` 中（无 socket）。
