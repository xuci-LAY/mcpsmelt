# `@paperclipai/mcp-server` 2026.1221.0：纯 stdio 的 Paperclip MCP 封装，缺 API 地址或密钥直接拒绝启动（67,024/周）

**结论。** `@paperclipai/mcp-server`（Paperclip 的 MCP server；bin `paperclip-mcp-server` → `dist/stdio.js`）是套在 Paperclip REST API 外面的薄 stdio 封装。只有一种传输：基于 `StdioServerTransport` 的 MCP stdio（stdin/stdout），发布包里没有任何 HTTP、SSE、socket 或监听端口代码。启动时必须同时有 `PAPERCLIP_API_URL` 和 `PAPERCLIP_API_KEY`，缺一即报 `Missing PAPERCLIP_API_URL` / `Missing PAPERCLIP_API_KEY` 并以退出码 1 结束。API 密钥只以 `Authorization: Bearer <key>` 发给配置的 API 基址（自动补 `/api`）。两个运行时连接工具（`connections_search`、`connection_request`）在缺对应环境变量时直接拒绝执行。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 无 env / 只有 URL / 只有 key 启动 `node dist/stdio.js` | stderr 报 `Failed to start Paperclip MCP server: Error: Missing PAPERCLIP_API_URL`（或 `…PAPERCLIP_API_KEY`），退出 1，stdout 无输出 |
| B | stdio，`PAPERCLIP_API_URL=http://127.0.0.1:7999`、`PAPERCLIP_API_KEY=fake-paperclip-key`、`PAPERCLIP_COMPANY_ID=1111…`、`PAPERCLIP_AGENT_ID=2222…`、`PAPERCLIP_RUN_ID=run-abc-123`（mock 上游在 127.0.0.1:7999） | `initialize` 正常（`serverInfo paperclip 0.1.0`，协议 2025-06-18，capabilities `tools`）；`tools/list` 44 个工具，0 个带 annotations，0 个带 outputSchema；`ss -ltnpH` 无该进程的监听端口 |
| C | `tools/call paperclipMe {}` | mock 日志 `GET /api/agents/me` 带 `Authorization: Bearer fake-paperclip-key`；结果文本为格式化 JSON，无 `isError` |
| D | `tools/call paperclipListIssues {}` / `paperclipGetIssue {"issueId":"PAP-1"}` | mock 回 401；结果文本 `{"error":"GET /companies/1111…/issues failed with 401: Invalid API key","status":401,"method":"GET","path":"…","body":{"error":"Invalid API key"}}`，无 `isError`，进程不崩 |
| E | 未设运行时 env 时调 `connections_search {"query":"slack"}` | 结果文本 `{"error":"Connection intent tools are available only inside an active Paperclip heartbeat run"}`，无出站请求 |
| F | `no_such_tool {}` / `paperclipGetIssue {}`（缺参数） | `isError: true`，`MCP error -32602: Tool no_such_tool not found` / `-32602 Input validation error: … expected string, received undefined at issueId` |
| G | `paperclipApiRequest {"method":"POST","path":"../admin","jsonBody":"{}"}` | 进程内拒绝：结果文本 `{"error":"path must start with / and be relative to /api, and must not contain '..'"}`，无出站请求 |
| H | 带 run env 调 `paperclipApiRequest {"method":"POST","path":"/issues","jsonBody":"{…}"}` | mock 日志 `POST /api/issues` 带 `Authorization: Bearer fake-paperclip-key`、`X-Paperclip-Run-Id: run-abc-123`、`Content-Type: application/json`；401 以结果文本返回，无 `isError` |
| I | 第二次运行，URL 带尾斜杠，不设 company/agent/run env | `paperclipListIssues` → `{"error":"companyId is required because PAPERCLIP_COMPANY_ID is not set"}`；`paperclipCheckoutIssue` → `{"error":"agentId is required because PAPERCLIP_AGENT_ID is not set"}`；`paperclipMe` 仍正常；关 stdin 退出 0，stderr 为空 |
| J | `paperclipApiRequest {"method":"GET","path":"/%2e%2e/admin"}` | mock 日志 `GET /admin` 带 Bearer：WHATWG URL 会把百分号编码的点段归一化，字面 `..` 检查被绕过，请求落到同一配置主机上 `/api` 的上一层；`//x/y` → `GET /x/y` 同主机（不改主机） |

`npm install --omit=dev --legacy-peer-deps`：`@modelcontextprotocol/sdk` 1.32.3、`@paperclipai/shared` 2026.1221.0（1,973 文件，15 MB）、`zod` 4.x —— node_modules 顶层 96 项，53,124,327 B。

**出处。**

- `dist/index.js`：只 import `McpServer` 与 `StdioServerTransport`，`runServer()` 执行 `server.connect(new StdioServerTransport())`；`serverInfo` 版本写死 `"0.1.0"`（包版本是 `2026.1221.0`）。
- `dist/config.js`：`readConfigFromEnv` 要求非空的 `PAPERCLIP_API_URL` 与 `PAPERCLIP_API_KEY`，否则抛错；可选 `PAPERCLIP_COMPANY_ID`、`PAPERCLIP_AGENT_ID`、`PAPERCLIP_RUN_ID`；`normalizeApiUrl` 去尾斜杠并补 `/api`。
- `dist/client.js`：`requestJson` 用 `new URL(path.slice(1), apiUrl + "/")` 拼 URL，带 `Authorization: Bearer <apiKey>` 与 `Accept: application/json`，非 GET/HEAD 加 `X-Paperclip-Run-Id`；非 2xx 抛 `PaperclipApiError`；`buildErrorMessage` 只拼 `body.error`。
- `dist/format.js`：成功与错误都返回纯 `content: [{type:"text", …}]`，`formatErrorResponse` 从不设 `isError: true`。
- `dist/tools.js`：44 个 `makeTool(...)`；`callRuntimeConnectionTool` 向 `PAPERCLIP_RUNTIME_TOOLS_CONNECTIONS_SEARCH_URL` / `…CONNECTION_REQUEST_URL` 发 POST，用 `PAPERCLIP_RUNTIME_TOOLS_TOKEN`，缺任一即报错。
- 全包 grep `StreamableHTTPServerTransport|SSEServerTransport|createMcpHandler|.listen(|0.0.0.0|allowedOrigins|allowedHosts|cors|express` 在运行期代码无命中；只有 `StdioServerTransport`（index.js）与两处 `fetch(`（client.js:76、tools.js:31）。
- `dist/tools.test.js`（15,265 B）被打进 tarball，内含假 `apiKey: "token-123"`，运行期不 import。

**备注。**

- 44 个工具完全没有 `annotations`（无 `readOnlyHint` / `destructiveHint`），而 `paperclipApiRequest` 可发任意方法、另有约 16 个写工具——依赖 hint 把关写操作的客户端拿不到信号。
- API 错误与参数校验错误都以普通结果文本返回，不带 `isError: true`；未知工具与缺参数则是 `-32602` 加 `isError: true`。仅作协议观察。
- `paperclipApiRequest` 只拦字面 `..`，`/%2e%2e/<path>` 会被 WHATWG URL 解析成 `<origin>/<path>`（J 行）——同一配置主机、同一 Bearer，不改主机；记为输入校验观察，不是传输面暴露。
- tarball 里夹带 `dist/tools.test.js`、`.d.ts` 和 `.map`（31 个文件，解包 98,640 B）——打包观感问题。
- `PAPERCLIP_API_URL` 允许 `http://`（README 示例本身就是 `http://localhost:3100`）；只有运营者主动指向非 TLS 主机时才明文。
- 上游 `paperclipai/paperclip`（MIT，125,152 star、20,857 fork、6,742 open issue，2026-12-29 推送；`SECURITY.md` 要求走 GitHub 私下漏洞报告、不要公开 issue）——无缺陷可报。

**判定。** clean (probed)。

**证据。** `findings/paperclipai-mcp-server.transport.txt`；探针 `tmp/c309_mock_upstream.py`、`tmp/c309_stdio_probe.py`，输出 `tmp/c309_probe_out.txt`，mock 请求日志 `/tmp/c309/mock_upstream.log`（存档 `tmp/c309_mock_upstream.log`）与 `/tmp/c309/mock_upstream2.log`（存档 `tmp/c309_mock_upstream2.log`）。