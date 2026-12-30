# `@trackezz/mcp` 0.1.1：面向用户自建 TrackEzz API 的 stdio 客户端，10 个工具、10 个 prompt，PAT 读自环境变量，出站只到配置的 base URL——0 个监听 socket——clean（17/周）

**结论。** `@trackezz/mcp` 0.1.1（bin `trackezz-mcp` → `dist/index.js`，另有 `trackezz-install-cursor-commands` → `dist/install-commands.js`；MIT，20 个文件、解包 28,687 B）是一个纯 stdio 的 MCP server，把工作区/issue 操作（10 个工具、10 个 prompt）转发到 `TRACKEZZ_API_URL` 指向的 TrackEzz 实例，带 `Authorization: Bearer $TRACKEZZ_API_TOKEN`（`tezz_pat_…` 个人访问令牌）。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，代理已清；在 `tmp/c366/proj` 里 `npm install --registry=https://registry.npmjs.org`，SDK 解析为 1.32.3，zod 4.6.7）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c366_npm.json`、`tmp/c366/package/`） | 20 个文件、解包 28,687 B，shasum `2cb76184…`，tarball sha256 `388188d3…`；2 个版本（`0.1.0` 2026-06-24T09:52:50Z、`0.1.1` 2026-06-26T10:32:34Z）；MIT；维护者 `sunnymodi`；仓库 `sunnymodi29/trackezz-project-management-app` 公开、未归档、`has_issues = true`、无 SECURITY.md；依赖 `@modelcontextprotocol/sdk` ^1.25.0、`zod` ^4.4.3；api.npmjs.org 2026-12-23..29 = **17/周**（2/1/4/0/2/1/7） |
| B | 通读源码（`dist/index.js` 204 行、`dist/client.js` 59、`dist/prompts.js` 160、`dist/install-commands.js` 25；README 151 行） | `index.js` 只引入 `McpServer` + `StdioServerTransport`；`client.js` 只对 `${baseUrl}${path}` 发 `fetch`，带 bearer 头；`.listen(`、`createServer`、`express`、`hono`、telemetry/analytics/sentry/posthog 及其他主机命中均为 0；无硬编码 URL，base URL 来自环境变量；`TRACKEZZ_API_URL` / `TRACKEZZ_API_TOKEN` 必填，缺则 stderr + exit 1；serverInfo `trackezz` 0.1.1 与包一致；10 个工具、10 个 prompt |
| C | 不设环境变量 / 只设 URL 启动（`tmp/c366/probe_stdio.py`） | exit 1 `Missing required environment variable: TRACKEZZ_API_URL` / `… TRACKEZZ_API_TOKEN`；未开任何 socket |
| D | 对着本地假 HTTP API（`127.0.0.1:<port>`，base URL 带尾 `/`；`tmp/c366/probe_out.txt`）的 stdio 探针 | `initialize` → 协议 2025-06-18，caps `{tools:{listChanged:true}, prompts:{listChanged:true}}`，serverInfo `trackezz` 0.1.1；`tools/list` → **10 个工具**；`prompts/list` → **10 个 prompt**；10 个工具全部调用：GET `/api/v1/projects`、`/api/v1/bootstrap`、`/api/v1/issues/i-1`，`/api/ai/*` POST 与 issue POST/PATCH 均成功，`projectKey` `A/B C` 被编码为 `A%2FB%20C`；`create_issue` 补默认值（`type:"task"`、`priority:"medium"`）；`update_issue` PATCH 只发 `{status:"done"}`；`prompts/get tezz-issues` 返回带项目 key 的 prompt 文本 |
| E | 错误路径 | API 403 `{"error":"forbidden"}` → `isError:true` 文本 `forbidden`；非 JSON 500 → `isError:true` `HTTP 500`；缺 `projectKey` → `isError:true` `MCP error -32602: Input validation error…`；未知工具 `no_such_tool` → `isError:true` `MCP error -32602: Tool no_such_tool not found` |
| F | 监听面（探针期间 `ss -ltnpH` → `tmp/c366/ss_during.txt`） | 20 行 = VM 基线 19 行 + 探针自己的假 HTTP server；**MCP server 拥有 0 个 socket** |
| G | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`，日志 `tmp/c366/netspy.log`） | 共 **12 次 `fetch`**，全部到 `127.0.0.1:<port>`（仅配置的 base URL），payload 只是工具参数；无遥测主机，令牌只出现在 `Authorization` 头 |

**来源。**

- `dist/index.js` `main()`：`requireEnv("TRACKEZZ_API_URL")`、`requireEnv("TRACKEZZ_API_TOKEN")` → `new TrackEzzClient(baseUrl, token)` → `runStdioMcpServer(client)` → `new StdioServerTransport()`；`McpServer({name:"trackezz", version:"0.1.1"})`。
- `dist/index.js` 工具：`list_projects` GET `/api/v1/projects`；`get_workspace` GET `/api/v1/bootstrap`；`list_issues` GET `/api/v1/projects/{encodeURIComponent(projectKey)}/issues`；`get_issue` GET `/api/v1/issues/{id}`；`create_issue` POST `/api/v1/projects/{key}/issues`；`update_issue` PATCH `/api/v1/issues/{id}`；`triage_issue` POST `/api/ai/triage`；`find_similar_issues` POST `/api/ai/similar-issues`；`summarize_issue_comments` / `draft_issue_comment_reply` POST `/api/ai/issue-comments`（带 `mode`）。
- `dist/client.js` `TrackEzzClient`：`url(path)` 去掉 base 末尾一个 `/` 再拼接；`headers()` 发 `Authorization: Bearer <token>`、`Accept` 与 `Content-Type: application/json`；`parse()` 期望 `{data: …}`，非 2xx 抛 `TrackEzzApiError(json.error ?? "HTTP <status>")`，抛出的错误以 MCP `isError: true` 结果返回。
- `dist/install-commands.js`：独立 CLI bin，把 `cursor-commands/tezz-*.md`（10 个文件）以 `force: true` 复制到 `~/.cursor/commands`（加 `--project` 则 `./.cursor/commands`）；不随 MCP server 运行。
- `dist/prompts.js`：10 个静态 prompt 模板（`tezz-*`），指示模型调用工具，无网络。

**备注。**

- (1) clean，不是 finding：纯 stdio 客户端——0 个监听 socket，无 HTTP 面，无遥测；所有请求只发往用户配置的 `TRACKEZZ_API_URL`，PAT 只放在 `Authorization` 头；未知工具与错误入参返回 `MCP error -32602` 且 `isError: true`。
- (2) 观察项：(a) `TRACKEZZ_API_URL` 接受任意 `http://` 或 `https://` 字符串，若远程用明文 HTTP 会明文发送 PAT（用户自选，localhost 开发属正常）；(b) README 的安装步骤里提到只有仓库里才有的 `npm run db:migrate`，仅用 npm 的用户执行不了；「Publish to npm」开发者文档也发在了公开 README 里；(c) 第二个 bin `trackezz-install-cursor-commands` 会以 `force: true` 覆盖 `~/.cursor/commands` 下同名 `tezz-*.md`（名字即此意，属预期）；(d) API 契约（`{data}` 信封、`error` 字段）是服务端定义的，这里只对假 API 实测。
- (3) 未上报：clean，无内容可报（仓库 `sunnymodi29/trackezz-project-management-app` 公开、开 issue、无 SECURITY.md）。
- (4) 未测：真实 TrackEzz 实例与真实 PAT；`trackezz-install-cursor-commands`。

**判定：clean (probed)。** 纯 stdio 的 TrackEzz API 客户端：10 个工具 + 10 个 prompt，PAT 来自环境变量，请求只发往配置的 base URL，未知工具 → `-32602` / `isError: true`，0 个监听 socket，无遥测。

**证据。** `findings/trackezz-mcp.stdio.txt`；探针 `tmp/c366/probe_stdio.py` → `tmp/c366/probe_out.txt`；间谍 `tmp/c366/netspy.log`；`tmp/c366/ss_during.txt`；registry `tmp/c366_npm.json`；仓库元数据 `tmp/c366_repo.json`；源码快照 `tmp/c366/package/`。不在 `transport_surface.py` 中（无 socket）。
