# `@infimind/image-mcp-cli` 1.0.9：纯 stdio 的 MCP CLI，不开端口，启动前必须给 `MCP_TOKEN`（周 51,555）

**结论（Claim）。** `@infimind/image-mcp-cli` 1.0.9（npm；MIT；2026-12-21..27 周下载 51,555；解包 103,079 B、26 个文件、6 个 JS 文件共 1,522 行；唯一运行时依赖 `dotenv`；`bin` `ecommerce-mcp` → `dist/cli.js`；2026-07-24 发布；**npm 上没有 `repository` 字段**；描述 "MCP (Model Context Protocol) CLI for Ecommerce Generator"）是一个纯 stdio 的 MCP 客户端 CLI，对接一个 “Ecommerce Generator” HTTP API。它自己不监听任何套接字：没有 `MCP_TOKEN` 直接拒启，且除 `initialize` 外的每个 JSON-RPC 方法都要经 `POST ${API_URL}/api/mcp/verify` 校验。

**实测（2026-12-29，node v22.24.0，vm linux，隔离 `HOME=/tmp/c266/home`，清代理变量，cwd `/tmp/c266`）。**

| 运行 | 观察 |
|---|---|
| 静态：`dist/*.js`（auth.js 54、cli.js 18、index.js 76、protocol.js 110、tools.js 1,245、utils/logger.js 19 行） | 无 HTTP 服务：`.listen(` / `createServer` 0 命中；stdio 是 `readline` 挂在 `process.stdin`（index.js 第 32 行），手写按行 JSON-RPC（不是 MCP SDK）；对外 `fetch("${apiUrl}/api/mcp/verify", {method:"POST", body: JSON.stringify({token: context.mcpToken})})`（auth.js 第 15 行）；`API_URL` 默认 `http://localhost:3000`（index.js 第 28 行） |
| A：不给 `MCP_TOKEN` 跑 `node dist/cli.js` | 退出 **rc 1**；stderr `[MCP] 错误: 环境变量 MCP_TOKEN 未设置` … `Missing MCP_TOKEN environment variable`；无监听 |
| B：`MCP_TOKEN=probe-token-xyz API_URL=http://127.0.0.1:9778`（9778 上假 API 对 `POST /api/mcp/verify` 回 `{"code":0,"data":{"id":4242}}`） | 进程存活；该 pid 的 `ss -ltnpH` / `-tanpH` / `-lunpH` 均 **0 监听、0 TCP、0 UDP**；`initialize` → `{"protocolVersion":"2025-06-18","serverInfo":{"name":"ecommerce-generator-mcp","version":"1.0.9"},"capabilities":{"tools":{}}}`；`tools/list` → 17 个工具（`get_user_credits`、`get_user_products`、`get_user_tasks`、`create_smart_refine_task`、`create_detail_page_task`、`create_image_expand_task` 等），期间一次 `POST /api/mcp/verify`，body `{"token":"probe-token-xyz"}`；`tools/call get_user_credits` → 假 API 收到 `POST /api/mcp/credits` → 404 → JSON-RPC 错误 `-32603` `Tool execution failed: API call failed: 404 Not Found`；随后仍是 **0 监听、0 TCP、0 UDP**；关 stdin → rc 0；`ss -ltnpH` 回到 19 |

**判 clean (probed) 的理由。** 没有入站传输面：MCP 一侧只有 stdin/stdout，进程全程不拥有任何监听套接字，没有 `MCP_TOKEN` 甚至不启动。令牌校验是调厂商 API（`POST /api/mcp/verify`，令牌放 JSON body），所以无效令牌只是鉴权失败，不带来本地访问面。

**备注（非缺陷）。** ① npm 包名（`image-mcp-cli`）与 bin（`ecommerce-mcp`）、serverInfo（`ecommerce-generator-mcp`）不一致；包没有 `repository` 字段，就算有问题也没有上游 issue 渠道（判定 clean，未报）。② 非标准 MCP SDK 实现——手写按行 JSON-RPC，只实现 `initialize`、`tools/list`、`tools/call`；`notifications/initialized` 被忽略。③ `initialize` 不需要令牌；`tools/list` 与 `tools/call` 需要。④ 客户端把令牌放在明文 POST body 里发往 `API_URL`（默认 `http://localhost:3000`，HTTP 无 TLS）——这是去往用户自己 API 的出站方向，不是入站暴露。⑤ 未测：对真实 Ecommerce Generator API 的工具调用（需真实令牌与端点）、`tools.js` 里的本地图片路径处理（`readFileSync`、签名校验）。

**上游。** 判定 clean，不报；无 `repository` 字段，也摸不到 SECURITY.md。

**证据。** `findings/infimind-image-mcp-cli.transport.txt`；探针脚本 `tmp/c266_probe.py`；`transport_surface.py` 条目 `@infimind/image-mcp-cli`（clean，仅备注）。