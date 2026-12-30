# `@tickernelz/wardmote-mcp-server` 2026.1230.3：Wardmote REST API 之上的纯 stdio MCP 客户端——core 68 个 / full 491 个工具，0 个监听 socket，HTTP 端点 `/api/mcp/wardmote` 只存在于私有服务端仓库——clean（7,901/周）

**结论。** `@tickernelz/wardmote-mcp-server` 2026.1230.3（bin `wardmote-mcp-server` → `dist/stdio.js`）是套在远程 Wardmote REST API 外的薄 stdio MCP 包装：`dist/index.js` 只导入 `StdioServerTransport`，`dist/client.js` 只对 `WARDMOTE_API_URL` 调 `fetch()`，`dist/` 中非测试文件不含 `.listen(`、`createServer`、`StreamableHTTP`、`SSEServerTransport`，也不导入 `hono`。README 里写明了服务端托管的 `POST /api/mcp/wardmote` 端点（Bearer + `X-Wardmote-Run-Id`），但那份代码在 `tickernelz/wardmote` 服务端仓库里（GitHub API 返回 404，私有或不存在），不在 npm 包内。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm i @tickernelz/wardmote-mcp-server@2026.1230.3 --registry=https://registry.npmjs.org` 装进 `/tmp/c355`，`node_modules` 顶层 96 项，0 个漏洞；环境 `PATH`、`HOME=/tmp/c355`、`WARDMOTE_API_URL=http://127.0.0.1:9`（关闭端口）、`WARDMOTE_API_KEY=probe-key`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c355/src/package/`） | 54 个文件、解包 1,515,682 B，shasum `17a696ef…`，tarball sha256 `3db68a54…`；共 162 个版本（创建于 2026-11-08，**近 7 天发了 27 个**），最新 2026-12-30T12:13:47Z；MIT；node >=24.11.0；依赖 `zod ^4.4.3`、`@modelcontextprotocol/sdk ^1.31.0`、`@tickernelz/wardmote-shared 2026.1230.3`；无 install/postinstall 脚本；`dist/` 里还发布了 11 个 `*.test.js` |
| B | 静态 grep `dist/*.js`（排除测试） | `hono` 0、`.listen(` 0、`createServer` 0、`Bun.serve` 0、`StreamableHTTP` 0、`SSEServerTransport` 0；`StdioServerTransport` 1（`dist/index.js`）；扫描时的 `hono` 命中来自 `@modelcontextprotocol/sdk` 1.32.3 拉进来的 `hono` 4.13.28 + `@hono/node-server` 2.2.0 |
| C | stdio 探针，默认工具集（`tmp/c355/probe_stdio.py`，输出 `tmp/c355/probe_out.txt`） | `initialize` → 协议 2025-06-18，caps `tools.listChanged`，serverInfo `{"name":"wardmote","version":"0.1.0"}`（写死的，不是包版本），instructions 为共享工具说明；`tools/list` → **68 个工具**、52,116 B JSON；`tools/call no_such_tool` → `isError: true`，文本 `MCP error -32602: Tool no_such_tool not found`；API 端口关闭时 `wardmoteMe` → `isError: true` `{"error":"fetch failed"}`；未设 `WARDMOTE_COMPANY_ID` 调 `wardmoteListIssues` → `isError: true` `companyId is required…`；`resources/list` → -32601 |
| D | 监听面 | 运行期间 `ss -ltnpH` 共 19 行，**node 拥有 0 行**；全机 19 → 19；stderr 为空；退出码 0 |
| E | `WARDMOTE_MCP_TOOLSETS=full` | `tools/list` → **491 个工具**、238,374 B JSON；同样的 initialize/serverInfo 与同样的 `isError` 路径；0 个监听 socket |
| F | README（随 tarball 发布；registry 上的 README 为空） | 自称 REST API 的薄 MCP 包装；`POST /api/mcp/wardmote` 服务端托管端点：无状态 streamable HTTP、`Authorization: Bearer <run agent key>` + `X-Wardmote-Run-Id`、仅接受 agent 角色（board → 403、缺凭据 → 401）、GET/DELETE 405、companyId/agentId 取自认证后的 agent；README 写 core 61 个工具 / ~33 KB——实测 68 个 / 52,116 B |
| G | GitHub 仓库检查 | `GET /repos/tickernelz/wardmote` → **404**；拿不到 SECURITY.md、树或 issues → 按规则（仓库 404）不上报；该 HTTP 端点也无法做源码审阅 |

**来源。**

- `dist/index.js`（1,765 B，压缩）：`new McpServer({name:"wardmote",version:"0.1.0"},{instructions: sharedToolNotes().join(" ")})`；`connect(new StdioServerTransport)`；启动时 `resolveManagementAuthority()` 调 `GET /agents/me`，任何错误都被吞掉并回退到 `WARDMOTE_AGENT_ROLE`（`ceo`/`board` 属管理角色）。
- `dist/config.js`：`readConfigFromEnv()` 在缺 `WARDMOTE_API_URL`/`WARDMOTE_API_KEY` 时抛错；`normalizeApiUrl` 去尾斜杠并补 `/api`；工具集解析（默认 `core`，`full` 为超集，已弃用的 `all`/`extended` 映射到 `full` 并在 stderr 警告一次，可选 `openwa`）。
- `dist/client.js`：`requestJson(method, path, {body})` → `fetch(apiUrl + path, {Authorization: Bearer <WARDMOTE_API_KEY>, Accept: application/json, 有 body 时带 Content-Type, 写方法带 X-Wardmote-Run-Id})`；非 2xx → 带 `status/method/path/body` 的 `WardmoteApiError`；没有别的网络目标。
- `dist/tools.js`、`dist/generated-tools.js`、`dist/catalog.js`、`dist/tool-overrides.js`、`dist/generated/api-tools.json`：手写工具 + 从服务端 OpenAPI 注册表生成的工具（README 称 agent 441 个、公司权限 716 个）；`wardmoteApiRequest` 限 `/api` 路径。
- `package.json`：bin `wardmote-mcp-server` → `dist/stdio.js`（148 B：`runServer().catch(...)`，失败退出码 1）；scripts 只有 test/build/clean/typecheck。

**备注。**

- (1) clean，不是 finding：已发布产物是纯 stdio，无入站 socket、无 HTTP 服务代码、不落盘凭据（key 来自环境变量，只作为 `Authorization` 发往 `WARDMOTE_API_URL`）；未知工具 → `isError: true` 且带 -32602 文本；参数错误与 API 错误同样 `isError: true`。
- (2) 观察项：`serverInfo.version` 写死 `0.1.0`；README 的工具数/体积（61 个、~33 KB）落后于实测（68 个、52,116 B）；`dist/` 里夹带 11 个测试文件；约 7 周发了 162 个版本；README 的 `POST /api/mcp/wardmote` 在私有服务端仓库（404）无法审阅。
- (3) 未上报：已发布包没有可报缺陷（clean），仓库 `tickernelz/wardmote` 404，HTTP 端点不在已发布产物中。
- (4) 未测：真实 Wardmote API 调用（无账号/key）、服务端托管端点、`openwa` 工具集、board 权限路径。

**判定：clean (probed)。** 纯 stdio 的 REST 客户端，core 68 / full 491 个工具，0 个监听 socket，无入站面，未知工具返回 `isError: true` -32602。

**证据。** `findings/wardmote-mcp-server.stdio.txt`；探针 `tmp/c355/probe_stdio.py`、`tmp/c355/probe_out.txt`；registry `tmp/c355_npm.json`；仓库 `tmp/c355_gh_repo.json`（404）；源码快照 `tmp/c355/src/package/`；安装目录 `/tmp/c355`。不在 `transport_surface.py` 中（无 socket）。
