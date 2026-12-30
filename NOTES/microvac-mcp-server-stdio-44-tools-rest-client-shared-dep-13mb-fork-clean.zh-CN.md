# `@microvac/mcp-server` 0.1.1：Paperclip API 之上的纯 stdio REST 包装——44 个工具，0 个监听 socket，`/api` 逃生口路径校验严格，别名共享依赖 13 MB——clean（5,084/周）

**结论。** `@microvac/mcp-server` 0.1.1（bin `paperclip-mcp-server` → `dist/stdio.js`）是套在 Paperclip REST API 外的薄 stdio MCP 包装（由 Paperclip 的 fork 仓库 `microvac-ai/microvac` 发布）。`dist/index.js` 只导入 `StdioServerTransport` 并执行 `server.connect(new StdioServerTransport())`；`dist/` 中没有任何文件含 `.listen(`、`createServer`、`StreamableHTTP`、`SSEServerTransport`、`express`、`hono` 或 CORS 代码。唯一的出站目标是用户配置的 `PAPERCLIP_API_URL`（以及 Paperclip 注入时使用的 run 级 `PAPERCLIP_RUNTIME_TOOLS_*` 端点）。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；把 tarball 里的 package.json + dist 拷到 `tmp/c357/proj`，`npm install --omit=dev --ignore-scripts --registry=https://registry.npmjs.org` → 100 个包；环境 `PAPERCLIP_API_URL=http://127.0.0.1:9`（关闭端口）、`PAPERCLIP_API_KEY=probe-key`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c357/mv/package/`） | 31 个文件、解包 98,591 B，shasum `cacb65fb…`，tarball 18,798 B sha256 `95f6b6ef…`；共 177 个版本（创建于 2026-12-02；23 个发在 2026-12-23..29；177 个里 155 个是 0.2.0-rc.*）；`latest` = 0.1.1（2026-12-04T09:04:36Z），`beta` = 0.2.0-rc.155（2026-12-29）；MIT；维护者 `monnierant`；node >=24.11.0；依赖 `zod ^4.6.6`、`@paperclipai/shared` → 别名 `npm:@microvac/shared@0.1.1`、`@modelcontextprotocol/sdk ^1.31.0`；无 install 脚本；`dist/tools.test.js`（339 行 vitest）随包发布；api.npmjs.org 2026-12-23..29 = **5,084/周** |
| B | 静态 grep `dist/*.js` | `.listen(` 0、`createServer` 0、`StreamableHTTP` 0、`SSEServerTransport` 0、`express` 0、`hono` 0、CORS 0；只有两处网络调用：`dist/client.js:76` 对 `PAPERCLIP_API_URL` 的 `fetch()` 和 `dist/tools.js:31` 对 `PAPERCLIP_RUNTIME_TOOLS_*` 端点的 `fetch()`；无 telemetry/analytics/segment/sentry 代码 |
| C | 启动门槛 | 无环境变量 → 退出码 1 `Missing PAPERCLIP_API_URL`（`tmp/c357/noenv_err.txt`）；有 URL 无 key → 退出码 1 `Missing PAPERCLIP_API_KEY`（`tmp/c357/nokey_err.txt`） |
| D | stdio 探针（`tmp/c357/probe_stdio.py` → `tmp/c357/probe_out.txt`） | `initialize` → 协议 2025-06-18，caps `tools.listChanged`，serverInfo `{"name":"paperclip","version":"0.1.0"}`（写死的；包版本 0.1.1）；`tools/list` → **44 个工具**、72,418 B JSON；`no_such_tool` → `isError: true`，文本 `MCP error -32602: Tool no_such_tool not found`；`resources/list` → -32601；关闭端口上调 `paperclipMe` → 文本 `{"error":"fetch failed"}`（未设 isError）；heartbeat 之外调 `connections_search` → 文本 `Connection intent tools are available only inside an active Paperclip heartbeat run` |
| E | 逃生口 `paperclipApiRequest` | 路径 `/api/../secret` 与 `http://evil.example/x` 都在发请求前被拒：`path must start with / and be relative to /api, and must not contain '..'`（`dist/tools.js:358-366`） |
| F | 监听面 | 运行期间 `ss -ltnpH` 共 19 行，**node 拥有 0 行**；全机 19 → 19；stderr 为空 |
| G | 出站间谍（`NODE_OPTIONS=--require tmp/c357/netspy.cjs`，同时钩 `http/https.request` 与全局 `fetch`；`tmp/c357/probe_tel.py` → `tmp/c357/probe_tel_out.txt`、`tmp/c357/netspy.log`） | initialize + `paperclipMe` + `connections_search` + 空闲 12 秒内：只有 **1 个请求** `GET http://127.0.0.1:9/api/agents/me`——即配置的 API URL。无其他主机，无遥测 |
| H | 仓库检查（`tmp/c357_gh_microvac-ai_microvac.json`） | `microvac-ai/microvac`：公开、MIT、Paperclip 的 fork、创建于 2026-12-01、1 star、最后推送 2026-12-29、**has_issues = false** → 无公开 issue 跟踪；本来也无缺陷（finding：无） |

**来源。**

- `dist/index.js`（26 行）：`new McpServer({name:"paperclip", version:"0.1.0"})`，工具用 `server.tool(name, description, schema.shape, execute)` 注册；`runServer()` → `new StdioServerTransport()`；`serverInfo.version` 写死 `0.1.0`。
- `dist/config.js`（27 行）：`readConfigFromEnv()` 要求 `PAPERCLIP_API_URL` + `PAPERCLIP_API_KEY`，缺失即抛错；缺 `/api` 时自动补上；可选 `PAPERCLIP_COMPANY_ID`、`PAPERCLIP_AGENT_ID`、`PAPERCLIP_RUN_ID`。
- `dist/client.js`（93 行）：`requestJson()` 发送 `Authorization: Bearer <apiKey>`、`Accept: application/json`、有 body 时 `Content-Type`、配置了则在写方法上带 `X-Paperclip-Run-Id`；非 2xx → `PaperclipApiError`。
- `dist/tools.js`（367 行）：44 个工具——`connections_search`、`connection_request`（run 级）、`paperclipMe`、`paperclipInboxLite`，agents/skills/issues/comments/approvals/documents+revisions/projects/goals/workspace runtime services/heartbeat context 的 list/get 工具，加写工具（创建/更新 issue、checkout/release、加评论、建议任务、提问、请求确认、upsert/restore 文档、控制 workspace 服务、创建/关联/取消关联 approval、approval 决策、加 approval 评论）以及 `paperclipApiRequest` 逃生口——路径不以 `/` 开头或含 `..` 一律拒绝。
- `@paperclipai/shared`（= `@microvac/shared` 0.1.1）：磁盘占 13 MB，带与该 MCP 无关的产品模块（`analytics-consent.js` 同意地区逻辑、配置 schema、telemetry client 模块等），但 `tools.js` 只从其 index 导入 schema 常量，`sideEffects: false`，出站间谍确认导入时无任何网络。
- README：自称 Paperclip REST API 的薄包装；列出环境变量；用法一行写 `npx -y @paperclipai/mcp-server`（上游 scope——`@paperclipai/mcp-server` 属 `paperclipai/paperclip`，版本 2026.1221.0）；未提遥测/分析，实测也没有。

**备注。**

- (1) clean，不是 finding：纯 stdio、0 个入站 socket、无 HTTP 服务代码，唯一出站调用发往用户配置的 API URL；未知工具 → `isError: true` 且带 -32602 文本；`paperclipApiRequest` 在任何 fetch 前拒绝 `..` 与绝对 URL；凭据只留在环境变量并仅作为 `Authorization` 发给配置的 API。
- (2) 观察项：`serverInfo.version` 写死 `0.1.0` vs 包版本 `0.1.1`；README 的 `npx -y @paperclipai/mcp-server` 指向的是上游包而非本包；`dist/tools.test.js`（339 行）随 tarball 发布；版本节奏——4 周 177 个版本，其中 155 个是 `0.2.0-rc.*` 预发布，`latest` 仍是 2026-12-04 的 0.1.1 而 `beta` 已到 0.2.0-rc.155；为一个 schema 常量拉进 13 MB 的别名共享依赖。
- (3) 未上报：已发布产物没有可报缺陷；仓库 `microvac-ai/microvac` 关闭了 issues。
- (4) 未测：真实 Paperclip API 调用（无账号/key）、run 级 runtime 工具（需 heartbeat）、写工具。

**判定：clean (probed)。** 纯 stdio 的 REST 客户端，44 个工具，0 个监听 socket，逃生口路径校验严格，无遥测。

**证据。** `findings/microvac-mcp-server.stdio.txt`；探针 `tmp/c357/probe_stdio.py` → `tmp/c357/probe_out.txt`、`tmp/c357/probe_tel.py` → `tmp/c357/probe_tel_out.txt`、`tmp/c357/netspy.cjs` → `tmp/c357/netspy.log`；registry `tmp/c357_npm__microvac_mcp-server.json`；仓库 `tmp/c357_gh_microvac-ai_microvac.json`；源码快照 `tmp/c357/mv/package/`；安装目录 `tmp/c357/proj`。不在 `transport_surface.py` 中（无 socket）。
