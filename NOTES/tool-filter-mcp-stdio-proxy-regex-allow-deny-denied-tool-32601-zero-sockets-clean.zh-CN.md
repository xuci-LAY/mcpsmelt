# `@respawn-app/tool-filter-mcp` 0.5.0：纯 stdio 的 MCP 工具过滤代理——allow/deny 正则在 `tools/list` 与 `tools/call` 两头生效（被拒工具返回 -32601），0 个监听 socket，自身 0 出站流量——clean（1,552/周）

**结论。** `@respawn-app/tool-filter-mcp` 0.5.0（bin `tool-filter-mcp` → `dist/index.js`，MIT，Respawn LLC）是一个 stdio MCP 代理：挡在上游 MCP server 前面（`--upstream <url>` 走 HTTP/SSE，或 `--upstream-stdio -- <cmd>` 走 stdio），只把通过 `--allow` / `--deny` 正则的工具暴露给客户端。代理自己永远只说 `StdioServerTransport`（`dist/server.js`）：没有 `.listen(`、没有 `createServer`、没有入站 HTTP。唯一的 HTTP 客户端代码（`dist/client.js`）只连向用户自己给的上游 URL。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install --registry=https://registry.npmjs.org @respawn-app/tool-filter-mcp@0.5.0` → 96 个包、30 MB，装在 `tmp/c360/proj`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c360/package/`） | 67 个文件、解包 92,581 B，shasum `6be95746…`，tarball 22,916 B sha256 `37595891…`；9 个版本（创建于 2025-10-01），`latest` = 0.5.0（2026-11-01T23:55:45Z）；MIT；bin `tool-filter-mcp`；node `^22.12.0 \|\| ^24.0.0 \|\| >=26.0.0`；依赖 `safe-regex2@5.1.2`、`@modelcontextprotocol/sdk@1.32.2`；api.npmjs.org 2026-12-23..29 = **1,552/周** |
| B | 静态 grep `dist/**/*.js` | `.listen(` 0、`createServer` 0、`express` 0、`hono` 0；`StreamableHTTPClientTransport` 只出现在**客户端**侧（`dist/client.js:3,139`），用来连 `--upstream`；代理只用 `StdioServerTransport`（`dist/server.js`）；无 telemetry/analytics/segment/sentry 代码；唯一字面 URL 是 `--help` 示例（`dist/cli-args.js:79`） |
| C | 过滤语义（`dist/filter.js`、`dist/server.js`、`dist/proxy.js`） | `applyFilters` 用 `safe-regex2` 校验过的模式构造 `RegexFilter`（防 ReDoS）；deny 优先于 allow；`tools/list` 只返回缓存里允许的列表；`tools/call` 在碰上游**之前**先查 `proxy.isToolAllowed(name)`，不通过就抛 JSON-RPC `-32601 Tool not found: <name>` |
| D | stdio 探针 + 模拟上游（`tmp/c360/up.mjs`，4 个工具：`read_file`、`get_file_text`、`dangerous_delete`、`search_code`；代理参数 `--upstream-stdio --deny "dangerous_.*,.*_file$" --allow "^read_file$,^dangerous_delete$,^search_code$" -- node up.mjs`；`tmp/c360/probe_stdio.py` → `tmp/c360/probe_out.txt`） | `initialize` → 协议 2025-06-18，caps `{tools:{}}`，serverInfo `{"name":"tool-filter-mcp","version":"0.5.0"}`；`tools/list` → **只有 1 个工具 `["search_code"]`**（`read_file`、`dangerous_delete` 被 deny 压过 allow，`get_file_text` 被 `.*_file$` 拒掉）；`tools/call read_file` → **-32601** `Tool not found: read_file`；`tools/call dangerous_delete` → **-32601**；`tools/call get_file_text` → **-32601**；`tools/call search_code` → `{"content":[{"type":"text","text":"CALLED search_code"}],"isError":false}`；`resources/list` → -32601 `Method not found`；stderr：`Proxy ready. Filtered 1 tools from upstream.` |
| E | 监听面 | 运行期间 `ss -ltnpH` 共 19 行，**node 拥有 0 行**（`tmp/c360/ss_during.txt`）；全机 19 → 19 |
| F | 出站间谍（`NODE_OPTIONS=--require tmp/c360/netspy.cjs`，同时钩 `http/https.request` 与全局 `fetch`；`SPY_LOG=tmp/c360/netspy.log`） | 日志为空：代理自身发出 **0 个网络请求**（stdio 模式，上游在本机） |
| G | 退出 | SIGTERM → stderr 打 `Shutting down...`，代理与模拟上游子进程都退出（之后 `pgrep -a node` 为空） |
| H | 仓库检查（`tmp/c360_repo.json`） | `respawn-llc/tool-filter-mcp`：公开、未归档、MIT、36 star、has_issues = true、最后推送 2026-11-01；仓库根目录无 SECURITY.md → 无可报（clean） |

**来源。**

- `dist/index.js`：解析命令行，按模式创建上游客户端（`--upstream` → `createUpstreamClient`，`--upstream-stdio` → `createStdioUpstreamClient`），跑 `ProxyOrchestrator.startup()`（连接 → `tools/list` → `applyFilters`），然后 `createMCPServer(proxy)` 走 `new StdioServerTransport()`。
- `dist/server.js`：`Server` 的 `capabilities: {tools:{}}`；`ListToolsRequestSchema` 返回 `proxy.getCachedTools()` 映射后的 name/description/inputSchema；`CallToolRequestSchema` 在 `!proxy.isToolAllowed(name)` 时**先于**转发抛 `{code:-32601, message:"Tool not found: <name>"}`。
- `dist/client.js`：`SSEClientTransport` + `StreamableHTTPClientTransport` 只作为**客户端**去连 `--upstream`（按路径后缀 `/sse` 或 `/mcp` 选传输方式，遇 405 回退）；`--header` 值支持 `$VAR` / `${VAR}` 展开（`dist/utils/header-parser.js`），只发往上游 URL；header 值从不入日志（只在 `Custom headers: ...` 里列 header 名）。
- `dist/utils/regex-validator.js`：用 `safe-regex2` 校验模式；非法或不安全的模式直接中止启动。
- README 写明 stdio 输出、allow/deny 的优先级，以及被拒工具会从 `tools/list` 消失且无法调用。

**备注。**

- (1) clean，不是 finding：纯 stdio、0 个入站 socket、除配置的上游外无任何出站流量，被拒工具既隐藏又返回 -32601，无遥测。
- (2) 观察项：(a) 外观小 bug——`dist/cli-args.js:73` 在**已经**传了 `--upstream-stdio` 时仍打印 `Warning: Positional arguments are only applicable with --upstream-stdio and will be ignored`（条件少了 `!upstreamStdio`）；只污染 stderr，无功能影响，记为备注，未提 issue；(b) server 只声明 `tools` capability——即使上游有 resources，`resources/list` 也返回 -32601；(c) stdio 模式下子进程拿到的是 SDK 的默认安全环境变量（`getDefaultEnvironment`）与 `--env` 键值合并后的结果（`sdk/dist/esm/client/stdio.js:66-69`）。
- (3) 未上报：没有可报缺陷。
- (4) 未测：`--upstream <url>` 的 HTTP/SSE 模式连真实 HTTP 上游、`--list-tools` 各种输出格式、带真实密钥的 `--env`。

**判定：clean (probed)。** 纯 stdio 代理，allow/deny 正则在列出与调用两头都强制生效，0 个监听 socket，无遥测。

**证据。** `findings/tool-filter-mcp.stdio.txt`；探针 `tmp/c360/probe_stdio.py` → `tmp/c360/probe_out.txt`，模拟上游 `tmp/c360/up.mjs`，间谍 `tmp/c360/netspy.cjs` → `tmp/c360/netspy.log`（空）、`tmp/c360/ss_during.txt`；registry `tmp/c360_npm.json`；仓库 `tmp/c360_repo.json`；源码快照 `tmp/c360/package/`；安装目录 `tmp/c360/proj`。不在 `transport_surface.py` 中（无 socket）。
