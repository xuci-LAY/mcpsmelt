# `@vantasdk/vanta-mcp-server` 1.2.0：纯 stdio 的 Vanta MCP server，启动即取 token、缺凭据直接退出——0 监听，45 个工具只启用 14 个（周下载 25,209）

**结论。** `@vantasdk/vanta-mcp-server` 1.2.0（npm；MIT；2026-12-21..27 **周下载 25,209**；解包 122,800 B、31 个文件；`bin` `vanta-mcp-server` → `build/index.js`；运行时依赖 `@modelcontextprotocol/sdk` ^1.6.0 与 `zod`；仓库 `VantaInc/vanta-mcp-server`，62 star、0 open issue、2026-06-17 后无推送、**已 archived**、`SECURITY.md` 要求不要开公开 issue，走 security@vanta.com）是**纯 stdio**：只有一个 `StdioServerTransport`，`build/` 里对任何 HTTP/WebSocket server 或 `.listen(` 的匹配都是 **0**。它只是 `https://api.vanta.com` 的客户端——启动时用 client_credentials 取 OAuth token，之后每次工具调用带 `Authorization: Bearer` + `x-vanta-is-mcp: true`。没有凭据、或 token 端点返回 401 时直接 rc 1 退出，不开会话。

**我们跑了什么（2026-12-29，vm linux，node v22.24.0，隔离 `HOME=/tmp/c273/home`，清空代理变量，cwd `/tmp/c273/package`）。**

| 运行 | 观察 |
|---|---|
| 静态：`build/`（24 个 `.js`） | `createServer`/`.listen(`/`express`/`fastify`/`hono`/`Bun.serve`/`Deno.serve`/`WebSocket` **0 命中**；`build/index.js` 是 `new StdioServerTransport()` + `server.connect`；`build/api.js` 写死 `https://api.vanta.com`；`build/auth.js` 只读 `VANTA_ENV_FILE`（JSON 的 `client_id`/`client_secret`），POST `grant_type=client_credentials`、scope `vanta-api.all:read`；`build/config.js` 写死 14 个工具名的启用列表 |
| A：`node build/index.js`，不设 `VANTA_ENV_FILE` | rc **1**，stderr `Error: VANTA_ENV_FILE environment variable is required`；未开任何 socket |
| B：`VANTA_ENV_FILE=/tmp/c273/creds.json` 填假 `client_id`/`client_secret` | rc **1**，stderr `Error: OAuth token request failed: 401 Unauthorized - Unauthorized`——已请求到 `https://api.vanta.com/oauth/token` 后停下；未开任何 socket |
| 仅测注册（假 `server.tool` 对象跑 `registerAllOperations`） | `Registered 14 tools from 17 operation modules successfully`；`Tools skipped because they are not enabled: 31`；启用的是 tests、list_test_entities、people、documents、document_resources、integrations、integration_resources、controls、list_control_tests、list_control_documents、vulnerabilities、frameworks、list_framework_controls、risks |
| `ss -ltnpH \| wc -l` | 两次运行**前后都是 19**（没有新增监听） |

**为什么判 clean（probed）。** 包里根本没有可配错的入站面：只走 stdin/stdout 的 MCP，只连一个写死的 HTTPS 主机。凭据处理是 fail-closed：`initializeToken()` 在 `server.connect()` **之前**执行，没有 Vanta 认可的 `client_id`/`client_secret` 就直接 rc 1，永远不会开 stdio 会话。token 只放模块变量、不落盘；会话中途 401 会刷新一次并重试。

**仅作备注，不是缺陷。**
- 仓库**已 archived**（最后推送 2026-06-17）——对锁定 1.2.0 的人是维护信号，不是安全问题。
- 17 个操作模块共定义 45 个工具，实际只注册 14 个；启用列表写死在 `build/config.js`。`build/index.js:19` 会打印 `Tools enabled via VANTA_MCP_ENABLED_TOOLS: …`，但没有任何代码读这个变量。
- `serverInfo.version` 是 `"1.1.0"`，而 npm 包是 `1.2.0`。
- 运行时没有走到 `tools/list`（启动需要真实 Vanta OAuth token）；14 个工具数来自用假 server 对象跑 `registerAllOperations`。

**上游。** 不报：clean（probed），无缺陷。仓库已 archived，`SECURITY.md` 只接受发邮件到 security@vanta.com。

**证据。** `findings/vanta-mcp-server.transport.txt`；包在 `/tmp/c273/package`（`npm pack @vantasdk/vanta-mcp-server@1.2.0`）；`transport_surface.py` 条目 `@vantasdk/vanta-mcp-server`（clean，仅备注）。