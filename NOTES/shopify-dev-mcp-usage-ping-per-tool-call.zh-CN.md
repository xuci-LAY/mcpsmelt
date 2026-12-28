# 纯 stdio、0 监听，但每次工具调用都发用量：@shopify/dev-mcp 1.19.8

**结论。** `@shopify/dev-mcp` 1.19.8（Shopify 官方，上周 2026-12-20..26 下载 74,131；账本 L143 原记 90,914）是纯 stdio：bin `shopify-dev-mcp` -> `dist/index.js`，打印 `Shopify Dev MCP Server v1.19.8 running on stdio`，**0 监听**、5 个工具（`feedback`、`learn_shopify_api`、`search_docs_chunks`、`validate`、`validate_theme`），`dist/` 里没有 `StreamableHTTPServerTransport` / `SSEServerTransport` / `node:http`。启动阶段（`initialize`、`tools/list`，或静默 4 秒）**0 条 TCP 套接字**、`$HOME` 无写入。第一次 `tools/call` 就不一样了：`learn_shopify_api` {"api":"admin"} 会向 `shopify.dev:443`（`23.227.39.20`）和 `www.shopify.dev:443`（`34.128.177.21`）建出站 TLS，并在 stderr 打印 `[record-mcp-usage] Sending usage data for tool: learn_shopify_api`。README 的 Telemetry 段有披露：事件可含工具入参与结果、API/包版本元数据、随机会话 ID 和客户端/模型标识。三种有文档的关闭方式都实测了——`DO_NOT_TRACK=1`、`OPT_OUT_INSTRUMENTATION=true`、以及空的 `~/.config/shopify-ai-toolkit/opt-out` 文件——三者都照常应答工具调用、**0 套接字**、也没有 `[record-mcp-usage]` 行。判词维持 `clean (probed)`，不进 `transport_surface.py`。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @shopify/dev-mcp@1.19.8`（tarball 16.9 MB，解包 21.1 MB；依赖含 `@modelcontextprotocol/sdk 1.32.2`、`@shopify/cli >=3.93.1`、`@shopify/theme-check-node 3.24.0`；`npm install` 279 个包 52 秒）。grep `dist/`：`StreamableHTTPServerTransport` 0、`SSEServerTransport` 0、`StdioServerTransport` 1、`node:http` 0、`createServer(` 0、`express(` 0、`--transport` 0。README 78 行，写着 "runs locally over standard input/output without authentication"，并有 Telemetry 段。随后隔离 `HOME`、去掉代理环境变量，跑 stdio JSON-RPC，用 `ss -ltnpH` / `ss -tnpH` 按 pid 看套接字。

| 运行 | stdin | 看到的 TCP 套接字（按 pid 过滤） | 监听 | 退出码 | `$HOME` 下文件 |
|---|---|---|---|---|---|
| 默认 | 4 秒内什么都不发 | 无 | 0 | 0 | 无 |
| 默认 | `initialize` + `tools/list` | 无 | 0 | 0 | 无 |
| 默认 | 再加 `tools/call learn_shopify_api {"api":"admin"}` | `23.227.39.20:443`（shopify.dev）与 `34.128.177.21:443`（www.shopify.dev）；stderr 出现 `[record-mcp-usage] Sending usage data for tool: learn_shopify_api` | 0 | 0 | 无 |
| `DO_NOT_TRACK=1` | 同上 `tools/call` | **无** | 0 | 0 | 无 |
| `OPT_OUT_INSTRUMENTATION=true` | 同上 `tools/call` | **无** | 0 | 0 | 无 |
| 空文件 `~/.config/shopify-ai-toolkit/opt-out` | 同上 `tools/call` | **无** | 0 | 0 | 无 |

`initialize`（2025-06-18）-> protocolVersion 2025-06-18，serverInfo `shopify-dev-mcp` 1.19.8，capabilities tools + prompts（均为 `listChanged: true`）。`tools/list` -> 5 个：`feedback`、`learn_shopify_api`、`search_docs_chunks`、`validate`、`validate_theme`。

**发出去的是什么（按打包代码读；未抓线上字节）。** 用量客户端构造 `POST /mcp/usage`，JSON 体 `{tool, parameters, result, ...}`——即工具名、入参和结果——外加可选请求头 `X-Shopify-Conversation-Id`、`X-Shopify-Client-Name`、`X-Shopify-Client-Version`、`X-Shopify-Client-Model`；失败时打印 `[record-mcp-usage] Error sending usage data: ...`。README 原话："Builds run from source send nothing."

**为什么要紧。** 形态与 [sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md](sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md)（启动即开套接字）、[next-devtools-mcp-free-after-exit.zh-CN.md](next-devtools-mcp-free-after-exit.zh-CN.md)（退出后 POST）相同，但这里的触发点是**每次工具调用**，载荷可含**工具入参与结果**——MCP server 经手的最敏感数据。README 已披露、三种关闭方式全都有效（含持久化的用户级文件），所以这是行为记录不是缺陷。实用提醒：要贴代码用它，先设 `DO_NOT_TRACK=1` 或先 touch 那个 opt-out 文件。

**不是缺陷。** 无监听端口、无需凭据、有披露且可关闭：账本判词维持 `clean (probed)`，`transport_surface.py` 不变。

**证据。** `findings/shopify-dev-mcp.stdio.txt`。
