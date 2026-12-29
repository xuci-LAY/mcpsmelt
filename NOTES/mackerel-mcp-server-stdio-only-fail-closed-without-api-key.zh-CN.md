# `@mackerel/mcp-server` 0.11.3：纯 stdio、零监听端口、缺 API key 直接拒绝启动（2,294/周）

**结论。** `@mackerel/mcp-server`（Mackerel 官方 MCP server，由 Hatena 旗下 `mackerelio-labs` 维护）是纯 stdio 服务：发布的 `build/index.js` 只导入 `@modelcontextprotocol/sdk/server/mcp.js` 与 `server/stdio.js`，不打开任何 TCP 端口；缺 `MACKEREL_APIKEY` 时在启动传输层之前就以退出码 1 退出。用假 key 时它能通过 stdio 正常应答 `initialize` 与 `tools/list`（17 个工具），并把上游 401 作为 `isError` 工具结果回传而不崩溃。没有 HTTP 传输面，也就没有可攻击的监听面。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 不设 `MACKEREL_APIKEY` 运行 `node build/index.js` | stderr `Fatal error in main(): Error: MACKEREL_APIKEY environment variable is not set.`，退出码 1，未启动传输层 |
| B | 带 `MACKEREL_APIKEY=dummy-key-for-probe` 运行，发 `initialize` | `serverInfo @mackerel/mcp-server 0.0.1`，协议 2025-06-18，`tools.listChanged: true`；stderr 仅一行 `Mackerel MCP Server running on stdio` |
| C | `tools/list` | 17 个工具；16 个带 `annotations.readOnlyHint: true`，`update_dashboard` 不带 |
| D | 对服务进程 pid 查 `ss -ltnpH` | 0 个监听套接字（只有 stdout 通道） |
| E | 用假 key 调 `tools/call list_services {}` | `isError: true`，`Error occurred: Mackerel API error: 401 …Authentication failed`，进程不退出 |
| F | 调不存在的工具 `no_such_tool` | `isError: true`，`MCP error -32602: Tool no_such_tool not found` |
| G | 关闭 stdin | 退出码 0；`ss` 回到基线 19 |

`npm install --omit=dev --legacy-peer-deps`：`@modelcontextprotocol/sdk` 1.32.3、`zod` 4.6.7。

**出处。**

- `build/index.js` L2：`import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js"` —— 整份 52,965 B 产物里没有 `StreamableHTTPServerTransport`、`SSEServerTransport`、`http`/`.listen(`/CORS 代码。
- `build/index.js` L131：入口 IIFE 先读 `process.env.MACKEREL_APIKEY`，为空即抛 `MACKEREL_APIKEY environment variable is not set.`；之后才 `new StdioServerTransport()` + `server.connect(...)`。
- 同一产物：API 客户端把 `baseUrl` 写死为 `https://api.mackerelio.com`，用 `X-Api-Key` 头；没有覆盖 base URL 的环境变量。
- `package.json`：`bin.mcp-server` → `build/index.js`，`type: module`，依赖仅 `@modelcontextprotocol/sdk ^1.17.2` + `zod ^4.6.7`，Apache-2.0。
- README 给出的用法是 `npx -y @mackerel/mcp-server` 或 `docker run -i -e MACKEREL_APIKEY ghcr.io/mackerelio-labs/mcp-server`，两者都是 stdio。

**备注。**

- 17 个工具覆盖告警、看板、主机、指标、监控项、trace、APM HTTP/DB 统计与日志检索；`update_dashboard`（`PUT /api/v0/dashboards/:id`）是唯一写工具，也是唯一不带 `readOnlyHint` 的。
- `serverInfo.version` 写死为 `0.0.1`，npm 包是 `0.11.3`（观感问题，非安全问题）。
- 用假 key 时错误文本只是上游 Mackerel 的报错信息，不回显 key 本身。
- 未测：真实 Mackerel API key（成功路径、`update_dashboard` 写操作）、Docker 镜像、真实 MCP 客户端、Windows/macOS。
- 上游 `mackerelio-labs/mcp-server`（Apache-2.0，9 star，无 SECURITY.md，从未有 issue）——无缺陷可报。

**判定。** clean (probed)。

**证据。** `findings/mackerel-mcp-server.transport.txt`；探针 `tmp/c306_probe.py`、`tmp/c306_probe_out.txt`。
