# `vite-plugin-mcp` 0.3.2：每个 dev server 只建一个 McpServer——第二个并发 SSE 客户端会直接杀掉 Vite 进程（8,122/周）

**结论。** `vite-plugin-mcp` 0.3.2（npm；MIT；2026-12-21..27 **8,122 次下载**；仓库 `antfu/nuxt-mcp-dev`，915 star，无 `SECURITY.md`，monorepo 包）在 Vite dev server 上挂载 `/__mcp/sse` + `/__mcp/messages`。`setupRoutes` 在 `configureServer` 里只建**一个** `McpServer`，每来一个 SSE 请求就 `await server.connect(transport)`。当第一个 SSE 客户端仍保持连接时再连**第二个** SSE 客户端，async 中间件里会抛出 `Error: Already connected to a transport`；Node 22 对未处理 rejection 直接退出进程，整个 Vite dev server 随之死亡。Vite 的 `hostValidationMiddleware` 会拦掉外来 `Host`（403），默认只监听回环 `127.0.0.1`，但**不校验 `Origin`**——开发者跑着 `vite dev` 时访问的任何网页，都能用两个 `EventSource` 连 `http://localhost:<port>/__mcp/sse` 做到这一点。插件暴露两个只读工具（`get-vite-config`、`get-vite-module-info`），响应不带 CORS 头，跨源读不到数据，能被利用的是崩溃本身。

**实测（2026-12-29，vm linux，node v22.24.0，vite 8.4.6，@modelcontextprotocol/sdk 1.32.3，已清代理，cwd `/tmp/c275/app`）。**

| 测试 | 结果 |
|---|---|
| 静态 `dist/index.mjs` | 每个 Vite server 一个 `McpServer`；`/__mcp/sse` 处理器 new `SSEServerTransport` 后 `await server.connect(transport)`（dist/index.mjs:20）；`/__mcp/messages` 只收 POST 且需 `?sessionId=`；插件自身无 Host/Origin/鉴权检查 |
| 默认监听 | 仅 `127.0.0.1:7341`；控制台打印 "MCP: Mcp server is running at http://localhost:7341/__mcp/sse" |
| 外来 Host | `Host: evil.example:7341`、`Host: evil.example` → **403** "Blocked request. This host is not allowed."（Vite `hostValidationMiddleware`）；IP 字面量 `Host: 192.168.1.5:7341` → 200 |
| 外来 Origin | `GET /__mcp/sse` 带 `Origin: http://evil.example` → **200** `text/event-stream`，`Vary: Origin`，**无 `Access-Control-Allow-Origin`** |
| 单客户端 | `GET /__mcp/sse` → `event: endpoint` / `data: /__mcp/messages?sessionId=<uuid>`；`initialize` → 202，SSE 返回 `serverInfo {name:"vite", version:"0.3.2"}`；`tools/list` → **2** 个工具 `get-vite-config`、`get-vite-module-info`；无 `sessionId` 的 POST → 400 |
| 第二个并发 SSE | curl `-m 2` → `Empty reply from server`（http 000）；server 进程**退出**（`protocol.js:221` `Error: Already connected to a transport...`，栈帧 `vite-plugin-mcp/dist/index.mjs:20:18`）；7341 无监听。新起 server 复现 3/3 |

**为什么判 finding (medium)。** 用两个普通 SSE 连接就能打崩本地 Vite dev server；`Origin` 不校验、Vite 的 Host 守卫只看 `Host`（来自 `localhost` 的 EventSource 天然满足），开发者浏览的任何网页一行 `new EventSource(localURL)` 即可触发。未观察到数据泄露：工具只读，且响应不带 ACAO，跨源读响应会被浏览器拦。属于 `@ivotoby/openapi-mcp-server` 外来 Origin 崩溃那类（medium）。该缺陷已被上游 open PR `antfu/nuxt-mcp-dev#48`（2026-07-27，未合并，0 评论）描述，其方案是每个 SSE 连接新建一个 `McpServer`；我们不重复提 issue。

**备注。**
- Vite 8 `hostValidationMiddleware` 有效：外来 Host → 403，DNS rebinding 被挡；崩溃向量来自已能访问 `localhost` 的浏览器跨源连接。
- 插件在存在对应文件时会自动改写 `.cursor/mcp.json`、`.vscode/mcp.json`、`~/.codeium/windsurf/mcp_config.json`、`.mcp.json`（`updateConfig` 默认 `"auto"`）。

**上游。** 未新提 issue（与 PR #48 重复）。已在 PR #48 留言：https://github.com/antfu/nuxt-mcp-dev/pull/48#issuecomment-8164454491 。

**证据。** `findings/vite-plugin-mcp.transport.txt`；探针工程 `/tmp/c275/app`；日志 `/tmp/c275/vite3.log`。