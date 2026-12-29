# `@testomatio/mcp` 3.6.0：纯 stdio 的 Testomat.io MCP server，缺 token 或项目 ID 直接拒绝启动（2,193/周）

**结论。** `@testomatio/mcp`（Testomat.io 官方 MCP server，对接 Testomat.io Public API v2）只有一种传输：基于 `@modelcontextprotocol/sdk` 的 MCP stdio（stdin/stdout）。发布包里没有任何 HTTP、SSE、socket 或监听端口的代码。启动时必须同时有项目 token 和项目 ID，缺一即抛 `ConfigurationError` 并以退出码 1 结束，不存在「无鉴权也能起来」的路径。token 只以 `Authorization: Bearer <token>` 的形式发给配置的上游基址（默认 `https://app.testomat.io`）。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `node index.js` 无 token / 只有 token 无项目 ID / `--tools nope` | 均打印 `Configuration error: …` 并在创建传输前退出 1 |
| B | stdio，`TESTOMATIO_PROJECT_TOKEN=fake-token-123`、`TESTOMATIO_PROJECT_ID=proj-42`、`TESTOMATIO_BASE_URL=http://127.0.0.1:7999`（mock 上游固定回 401） | `initialize` 正常（`serverInfo testomatio-mcp-server 3.6.0`，协议 2025-06-18）；`tools/list` 18 个工具；运行期间 `ss -ltnpH` 无该进程的监听端口 |
| C | `tools/call project_info {}` | 结果文本 `{"error":"Request failed with status 401","status":401,"url":"http://127.0.0.1:7999/api/v2/proj-42/info","details":{"error":"Invalid token"}}`，进程不崩 |
| D | mock 上游请求日志 | `GET /api/v2/proj-42/info` 带 `Authorization: Bearer fake-token-123`；`tests` `list` → `GET /api/v2/proj-42/tests?slim=true` 同一 Bearer；`tags` `search x` → `GET /api/v2/flag-proj/tags/x` 带 `Bearer flag-token-overrides-env`（命令行参数优先于环境变量） |
| E | `tools/call system_ping {}` | 本地返回 `{"status":"ok","projectId":"proj-42","baseUrl":"http://127.0.0.1:7999","apiVersion":"v2"}`，不发上游请求 |
| F | `tools/call no_such_tool {}` | JSON-RPC 错误 `-32603 Tool "no_such_tool" is not registered in this MCP server` |
| G | `tools/call tests {"command":"delete","id":"t-1"}` | 结果文本 `{"error":"Missing required argument: test_id"}`，进程不崩 |
| H | `--tools read --token … --project …` | `tools/list` 14 个工具（无 `steps`、`snippets`、`labels`、`rungroups`）；调 `steps` → `-32603 … is not registered` |
| I | 运行期 stderr | 只有 `[info] Tool call { toolName: '…' }`，不含参数与 token；关 stdin 退出 0 |

`npm install --omit=dev --legacy-peer-deps`：`@modelcontextprotocol/sdk` 1.32.3、`commander` 12、`dotenv` 17（96 个包，18.7 MB）。

**出处。**

- `src/mcp/server.js`：只 import `StdioServerTransport`，`run()` 执行 `this.connect(new StdioServerTransport())`。全包 grep `StreamableHTTPServerTransport|SSEServerTransport|createMcpHandler|.listen(|0.0.0.0|--transport|--port|allowedOrigins|allowedHosts|cors|express|enableJsonResponse` 只命中一条 TQL 帮助文本。
- `src/config/load-config.js`：`token` = `--token` || `TESTOMATIO_PROJECT_TOKEN` || `TESTOMATIO_API_TOKEN`；`projectId` = `--project` || `TESTOMATIO_PROJECT_ID`；缺一即 `ConfigurationError`；`--tools` / `TESTOMATIO_TOOLS` 只接受 `full`（默认 18 工具）、`core`（14）、`read`（14），其他值 `ConfigurationError`。
- `src/cli/main.js`：捕获 `ConfigurationError` → `console.error("Configuration error: …")` + `process.exit(1)`；命令行参数只有 `--token`、`--project`、`--base-url`、`--host`、`--tools`。
- `src/config/constants.js`：`DEFAULT_BASE_URL = "https://app.testomat.io"`；`--host` 展开为 `https://<host>`，`--base-url` / `TESTOMATIO_BASE_URL` 优先。
- `src/api/http-client.js`：`fetch(url, {headers: {Accept: 'application/json', Authorization: 'Bearer ' + token, ...}})`；出错抛 `ApiError`（只含状态码与 URL，不含 token）。
- `src/core/logger.js`：全部日志走 `console.error`（stderr），级别 `LOG_LEVEL`（默认 `info`）。
- 工具（18 个）：`system_ping`、`tql_help`、`project_info`、`tests`、`suites`、`runs`、`testruns`、`rungroups`、`steps`、`snippets`、`labels`、`tags`、`milestones`、`issues`、`plans`、`requirements`、`branches`、`approvals` —— 每个实体一个 CLI 风格工具，用 `command` 枚举（`list`/`get`/`create`/`update`/`delete` 及实体专属命令）。

**备注。**

- 18 个工具完全没有 `annotations`（无 `readOnlyHint` / `destructiveHint`），而写操作（`delete`、`bulk_upsert` 等）和读操作混在一起——依赖 hint 把关写操作的客户端拿不到信号。
- 上游错误与参数错误都以普通结果文本返回，不带 `isError: true`（MCP 规范建议工具执行错误置位），未知工具返回 JSON-RPC `-32603` 而非 `-32602`。二者都不是传输面暴露，仅作协议观察记录。
- `dotenv` 写在 `dependencies` 里但 `src/` 从未 import —— 不会自动读取 `.env`。
- 接受 `--base-url http://…`：用户主动把基址指向明文 HTTP 主机会把项目 token 明文发给该主机。默认是 HTTPS 的 `https://app.testomat.io`，属于运营者显式配置，不是默认暴露。
- 本地文件读取只出现在上传类命令（`attachments_upload`、requirements 文件上传）：对调用方给的路径做 `fs.readFile(path.resolve(filePath))` —— 文件上传工具的固有能力，不是网络面。
- 上游 `testomatio/mcp`（npm 包 MIT；GitHub 未识别到 license 文件，9 star、5 fork，未归档，Issues 开启，2026-12-28 推送；无 SECURITY.md）——无缺陷可报。

**判定。** clean (probed)。

**证据。** `findings/testomatio-mcp.transport.txt`；探针 `tmp/c308_mock_upstream.py`、`tmp/c308_stdio_probe.py`，输出 `tmp/c308_probe_out.txt`，mock 请求日志 `/tmp/c308/mock_upstream.log`（存档 `tmp/c308_mock_upstream.log`）。