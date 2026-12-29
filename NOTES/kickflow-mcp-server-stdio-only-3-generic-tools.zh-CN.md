# `@kickflow/mcp-server` 1.5.12：纯 stdio 二进制、3 个通用 API 工具、无令牌即退出、0 个监听端口（992/周）

**结论。** `@kickflow/mcp-server` 1.5.12（npm；MIT；2026-12-21 至 12-27 一周 **992 次下载**，2026-12-29 查询；仓库 `kickflow/kickflow-mcp-server`，4 star，4 个 open issue，最后推送 2026-12-29，无 SECURITY.md，Issues 开启）是 Kickflow 官方对接 Kickflow API 的 MCP server（界面文案为日文）。发布的二进制（`dist/index.mjs`，15.7 MB 的 rolldown 打包文件，仍从 `node_modules` 导入 `@modelcontextprotocol/sdk`）只走 stdio：`new StdioServerTransport()` 是唯一的传输，没有 HTTP/SSE 模式，也没有 `--transport`/`--port`/主机参数。实测运行期间未开任何监听端口，未提供令牌时拒绝启动（退出码 1），`initialize` 返回 `2025-06-18`，列出 3 个工具，`call_api` 的出站请求抵达本地 mock 且带 `Authorization: Bearer <token>`。Clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，代理已 unset，`HOME=/tmp/c293/home`，cwd `/tmp/c293/wd`，mock 上游在 127.0.0.1:7398）。**

| 检查 | 观察 |
|---|---|
| 包 | 解包 5 个文件 / 75,393,708 B（tarball 4,811,996 B，其中 `dist/index.mjs.map` 占 59.6 MB）；2026-12-24T02:18:48Z 发布（首个 2025-05-02，共 48 个版本）；`bin` `@kickflow/mcp-server` → `dist/index.mjs`；engines node >=22.18.0；依赖 `@modelcontextprotocol/sdk 1.32.2`、`axios 1.22.0`、`zod 4.6.7`（解析版本一致）；npm 带 provenance 证明（SLSA） |
| 静态传输（`dist/index.mjs`，184,632 行） | `import { StdioServerTransport }`（第 2 行）与 `const transport = new StdioServerTransport()`（第 184623 行）是唯一的传输代码；无 `StreamableHTTPServerTransport`/`SSEServerTransport`、无 `.listen(`、无 `http.createServer`/`express`/`hono`/`fastify`、无 `cors`/`allowedOrigins`/`allowedHosts`、无 `0.0.0.0`、无 `--transport`/`--port` 参数；第 184561 行的 `createServer()` 只是包一层 `McpServer` 并注册 3 个工具；无 `writeFile`/`mkdir`/`homedir` 调用 |
| 令牌处理 | 命令行 `--kickflow-access-token=<token>` 优先于环境变量 `KICKFLOW_ACCESS_TOKEN`；无令牌 → 退出码 1，stderr 打日文错误，stdout 为空；出站地址 `KICKFLOW_API_BASE_URL`（默认 `https://api.kickflow.com`），令牌头名 `KICKFLOW_ACCESS_TOKEN_HEADER`（默认 `Authorization`），额外头 `KICKFLOW_API_HEADERS`（JSON 对象） |
| 无令牌 | `node dist/index.mjs` → 退出码 1，stderr `エラー: Kickflow アクセストークンが必要です ...`（fail-closed）；`--help` → 退出码 0，stdout 15 行用法 |
| 运行中 `ss -ltnpH` | 该进程不持有任何监听套接字（基线 19 个 + 127.0.0.1:7398 的 mock = 20，运行前后均为 20） |
| `initialize`（stdio，换行 JSON-RPC，env 令牌） | `protocolVersion` `2025-06-18`；`serverInfo` `kickflow` `1.5.12` |
| `tools/list` | **3** 个工具：`discover_apis`（无参数）、`get_api_info(operationId)`、`call_api(operationId, pathParams, queryParams, requestBody)`；描述为日文，长度 81 / 78 / 131 字符；**均无 annotations**（3 个工具都没有 `readOnlyHint`/`destructiveHint`） |
| `tools/call discover_apis` | 纯本地、不出网：2,523 字符，96 个 operation（首行 `listCategories: カテゴリの一覧を取得`） |
| `tools/call get_api_info listCategories` | 纯本地：744 字符 JSON Schema（queryParams `page`、`perPage` 等） |
| `tools/call call_api listCategories` | `127.0.0.1:7398` 的 mock 收到 `GET /v1/categories?page=1&perPage=25`，带 `Authorization: Bearer kf-PROBE-TOKEN-123`（env 令牌）与 `Content-Type: application/json`；mock 返回的 JSON 作为工具文本返回，`isError` 未置位 |
| 命令行令牌 | 不设 env 令牌、用 `--kickflow-access-token=kf-CLI-ARG-456`：`initialize` 正常，`call_api` → mock 见 `Authorization: Bearer kf-CLI-ARG-456` |
| 未知 `operationId` | 正常工具文本 `不明なoperationId: noSuchOperationXYZ / discover_apisツールで利用可能なAPIを確認してください。`（`isError` 未置位） |
| 文件系统 / 退出 | cwd 与 `HOME` 均未写文件；stderr 1 行（`Kickflow MCP Server running on stdio`）；SIGTERM → 被信号终止，未留下套接字 |

**备注。**
- 包里不发布任何 HTTP/SSE 传输，因此没有监听地址、入站鉴权、Host/Origin 校验或 CORS 可审；没有需要上报上游的问题（仓库也无 SECURITY.md，本就无可报）。
- 只有出站：进程经 HTTPS 用运营者令牌访问 `KICKFLOW_API_BASE_URL`。`KICKFLOW_API_HEADERS` 允许运营者附加任意请求头，但令牌头在其后设置。
- 仓库 `main`（`src/index.ts`，75 行）与 npm 1.5.12 一致：同样的 `StdioServerTransport`、同样的令牌检查；近期提交都是 lock 文件维护（最后推送 2026-12-29T04:27:10Z，`chore(deps): lock file maintenance (#545)`）。
- 非传输面观察（不算 finding）：3 个工具均未声明 annotations，且 `call_api` 是通用透传、凭运营者令牌可触达写操作；令牌也可用 `--kickflow-access-token=` 传入，会出现在进程列表里。对已被 MCP 宿主信任的本地 stdio 客户端来说都属常规。
- 未实测：真实 Kickflow API（`https://api.kickflow.com`）、真实令牌，以及经 `call_api` 的写操作（mock 只应答了 GET）。
- Clean (probed) 是 mcpsmelt 口径：`probes.py` 没有检查项触发；不代表安全认证。

**证据。** `findings/kickflow-mcp-server.transport.txt`；tarball 解包与 `npm install --omit=dev --legacy-peer-deps` 在 `/tmp/c293/package`；探针脚本 `/home/user/Doubao/chats/38461482884207106/tmp/c293_probe.py` 与 `/tmp/c293/probe2.py`，输出 `/tmp/c293/probe_out.txt` 与 `/tmp/c293/probe2_out.txt`（`tmp/` 下有副本）；mock `/tmp/c293/mock_upstream.py`，请求日志 `/tmp/c293/mock.log`（副本 `tmp/c293_mock.log`）。
