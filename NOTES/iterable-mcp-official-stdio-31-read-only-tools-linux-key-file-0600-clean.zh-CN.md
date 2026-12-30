# `@iterable/mcp` 1.9.2：Iterable 官方 stdio MCP server——默认 31 个只读工具，API key 明文存 `~/.iterable-mcp/keys.json`（0600，已在 README 写明），0 个监听 socket，无遥测——clean（3,924/周）

**结论。** `@iterable/mcp` 1.9.2（bin `iterable-mcp` → `dist/index.js`）是 Iterable 官方的 Iterable REST API MCP server。它只走 `StdioServerTransport`：`dist/` 中没有任何文件含 `.listen(`、`createServer`、`StreamableHTTP`、`SSEServerTransport`、`express`、`hono` 或 CORS 代码。实测唯一的出站目标是 Iterable API 基址（`ITERABLE_BASE_URL`，默认 `https://api.iterable.com`）。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install --registry=https://registry.npmjs.org @iterable/mcp@1.9.2` → 179 个包、78 MB；`HOME=tmp/c358/home` 让 key 文件留在工作区内；环境 `ITERABLE_API_KEY=0123…cdef`（32 位十六进制假 key）、`ITERABLE_BASE_URL=http://127.0.0.1:9`（关闭端口））。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c357/it/package/`） | 152 个文件、解包 401,553 B，shasum `12ae704f…`，tarball 93,273 B sha256 `eabb4ef2…`；27 个版本（创建于 2025-11-05），`latest` = 1.9.2（2026-12-11T21:01:35Z）；MIT；作者 Greg Methvin；node >=20；依赖含 `@iterable/api`、`@modelcontextprotocol/sdk`、`ora`、`boxen`、`chalk`、`figlet`、`inquirer`、`commander`、`@primno/dpapi`；api.npmjs.org 2026-12-23..29 = **3,924/周** |
| B | 静态 grep `dist/**/*.js` | `.listen(` 0、`createServer` 0、`StreamableHTTP` 0、`SSEServerTransport` 0、`express` 0、`hono` 0、CORS 0；只有 `StdioServerTransport`（`dist/server.js`）；`@iterable/mcp` 与 `@iterable/api` 均无 telemetry/analytics/segment/sentry/posthog 代码；`@iterable/api/dist` 里唯一绝对 URL 是 `https://api.iterable.com`；`setup` 里的 `--auto-update` 只是把 `@iterable/mcp@latest` 写进客户端的 npx 配置（`dist/install.js:79`），运行时不拉代码 |
| C | 启动门槛 | 没有任何 key → stderr `error: Failed to start MCP server Error: No API key found. Please run 'iterable-mcp setup' or set ITERABLE_API_KEY environment variable.`，stdout 0 B，**退出码 0**（`tmp/c358/noenv_err.txt`，177 B） |
| D | key 存储（`tmp/c358/home/.iterable-mcp/keys.json`） | 运行时创建，**权限 0600**，目录 0700；Linux 明文、macOS Keychain、Windows DPAPI——三种都在 README 写明；key 校验为 32 位小写十六进制（短假 key 会被拒 `API key must be a 32-character lowercase hexadecimal string` 并回退到环境变量） |
| E | stdio 探针（`tmp/c358/probe_stdio.py` → `tmp/c358/probe_out.txt`） | `initialize` → 协议 2025-06-18，caps `tools`、`prompts`，serverInfo `{"name":"iterable-mcp","version":"1.9.2"}`；`tools/list` → **31 个工具**、19,403 B JSON——全部只读（campaigns、catalogs、experiments、journeys、lists、channels、snippets、templates、user fields、webhooks）；`no_such_tool` → JSON-RPC 错误 **-32601** `Unknown tool: no_such_tool`；`resources/list` → -32601；关闭端口上调 `get_campaigns` → -32603 `Iterable network error: … No response received from Iterable API` |
| F | 监听面 | 运行期间 `ss -ltnpH` 共 19 行，**node 拥有 0 行**（`tmp/c358/ss_during.txt`）；全机 19 → 19 |
| G | 出站间谍（`NODE_OPTIONS=--require tmp/c358/netspy.cjs`，同时钩 `http/https.request` 与全局 `fetch`；`tmp/c358/probe_tel.py` → `tmp/c358/probe_tel_out.txt`、`tmp/c358/netspy.log`） | initialize + `tools/list` + `get_campaigns` + 空闲 12 秒内：只有 **1 个请求** `GET http://127.0.0.1:9/api/campaigns?page=1&pageSize=10`——即配置的基址。无其他主机，无遥测 |
| H | 仓库检查（`tmp/c357_gh_Iterable_mcp-server.json`） | `Iterable/mcp-server`：公开、MIT、15 star、issues 开启（5 open）、最后推送 2026-12-11 → 无可报（clean） |

**来源。**

- `dist/index.js`（42 行）：`keys` → `keys-cli.js`，`setup` / `--help` → `install.js`，其余走 `new IterableMcpServer().run()`。
- `dist/server.js`（177 行）：`new Server({name:"iterable-mcp", version: packageJson.version})`；未知工具抛 `McpError(ErrorCode.MethodNotFound, "Unknown tool: …")`；连接 `new StdioServerTransport()`；请求拦截器只给 **Iterable API 请求**加 `Iterable-MCP-Client`、`Iterable-MCP-Session-Id`、`Iterable-MCP-Tool` 和 `Iterable-MCP/<version> … (node=…; os=…; client=…)` User-Agent；日志里的 URL 过 `sanitizeUrlForLogs`（遮蔽邮箱与过长的 ID），从不记录 header。
- `dist/config.js`（74 行）：`ITERABLE_BASE_URL` 默认 `https://api.iterable.com`；活动 key 来自 key manager 或 `ITERABLE_API_KEY`；`ITERABLE_USER_PII` / `ITERABLE_ENABLE_WRITES` / `ITERABLE_ENABLE_SENDS` 只有字符串为 `"true"` 才开启；key 元数据可按 key 固定这些开关。
- `dist/key-manager.js`（986 行）：Linux/其他 → `~/.iterable-mcp/keys.json` 明文 JSON，权限 0600、目录 0700；macOS → 通过 `security` 用 Keychain（execFile，不走 shell）；Windows → `@primno/dpapi` 的 DPAPI；锁文件 `keys.lock`；备份文件权限 0600；接受自定义 base URL，并用 `iterable.com` 后缀判断来给出警告。
- `dist/tool-filter.js`（162 行）：未开启开关时移除写/发送/PII 工具——默认配置下就是上面 31 个只读工具；prompts 也只从只读工具生成。
- `dist/install.js`（559 行）：`setup` 用 `execFile`（不走 shell）写 MCP 客户端配置；`--auto-update` 只是给 `npx` 包名加 `@latest`（`dist/install.js:79`）。
- README 写明 key 存储模型（macOS Keychain、Windows DPAPI、Linux 明文文件 0600）、默认只读模式与 `--advanced` 显式开启。

**备注。**

- (1) clean，不是 finding：纯 stdio、0 个入站 socket，唯一出站调用发往配置的 Iterable API 基址，未知工具返回 -32601 错误，server 与 SDK 均无遥测，key 存储已在文档写明（Linux 的 0600 是文档写明的较弱情形）。
- (2) 观察项：缺 key 时只往 stderr 打日志并**以 0 退出**（只看退出码的客户端会静默失败）；Linux key 文件明文（已文档化）；一个 REST 客户端装出 78 MB；请求拦截器在 User-Agent 里带 OS 平台与客户端名，但只发往配置的 API。
- (3) 未上报：没有可报缺陷。
- (4) 未测：真实 Iterable API 调用（无账号/key）、写/发送/PII 工具（需 `--advanced`）、交互式 `setup` / `keys add` 向导、macOS Keychain 与 Windows DPAPI 路径。

**判定：clean (probed)。** 官方纯 stdio server，31 个只读工具，0 个监听 socket，无遥测，文档写明 key 文件权限 0600。

**证据。** `findings/iterable-mcp.stdio.txt`；探针 `tmp/c358/probe_stdio.py` → `tmp/c358/probe_out.txt`、`tmp/c358/probe_tel.py` → `tmp/c358/probe_tel_out.txt`、`tmp/c358/netspy.cjs` → `tmp/c358/netspy.log`；registry `tmp/c357_npm__iterable_mcp.json`；仓库 `tmp/c357_gh_Iterable_mcp-server.json`；源码快照 `tmp/c357/it/package/`；安装目录 `tmp/c358/proj`。不在 `transport_surface.py` 中（无 socket）。
