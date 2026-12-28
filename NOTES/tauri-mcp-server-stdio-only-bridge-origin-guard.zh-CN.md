# `@hypothesi/tauri-mcp-server` 0.13.3：给 Tauri 应用用的纯 stdio MCP server——0 监听，只外连桥接 socket（244,072/周）

**结论。** `@hypothesi/tauri-mcp-server` 0.13.3（npm；MIT；**244,072 次下载**，2026-12-21..27，是本周我们探过的、此前不在账本里的 MCP server 包中下载量最高的；解包 329,388 B、60 个文件；`bin` `mcp-server-tauri` → `dist/index.js`；无 `engines` 字段；7 个运行时依赖：`ws`、`zod`、`execa`、`aria-api`、`html2canvas-pro`、`zod-to-json-schema`、`@modelcontextprotocol/sdk` 1.32.2；仓库 `hypothesi/mcp-server-tauri`，348 star、20 个 open issue、2026-12-10 有推送、无 SECURITY.md）是 Tauri v2 自动化方案里 MCP 那一半：用 stdio 说 MCP，然后**主动外连** Tauri 应用里的 MCP Bridge 插件，WebSocket 地址 `localhost:9223`。

**我们跑了什么（2026-12-29，vm linux，node v22.24.0，隔离 `HOME=/tmp/c269/home`，清掉代理变量，cwd `/tmp/c269`）。**

| 运行 | 观察到的 |
|---|---|
| 静态：`dist/`（60 个文件） | `node:http`、`node:net`、`createServer`、`.listen(`、`StreamableHTTP`、`SSEServerTransport`、`hostHeaderValidation` 命中 0；`dist/server.js` 创建 `createMcpServer()` 并接一个 `StdioServerTransport`；`dist/driver/plugin-client.js` 是 `new WebSocket(this._url)`（客户端，`ws` 8.23.0）；host = `MCP_BRIDGE_HOST` \|\| `TAURI_DEV_HOST` \|\| `localhost`，port = `MCP_BRIDGE_PORT` \|\| 9223 |
| A：`node dist/index.js`，stdio 管道，没有桥接在跑 | `initialize` → `serverInfo mcp-server-tauri 0.13.3`、protocol 2025-06-18、capabilities tools + prompts；`tools/list` → **19 个工具**（get_setup_instructions、list_devices、driver_session、webview_find_element/interact/screenshot/keyboard/wait_for/execute_js/dom_snapshot/select_element/get_pointed_element、read_logs、ipc_execute_command/monitor/get_captured/emit_event/get_backend_state、manage_window）；`ss -ltnpH` **启动前 19、存活时 19、结束 19**（新增 0 监听）；该 node pid 的 TCP 条目 0；`driver_session status` → `{"connected":false,…}`；关 stdin → rc 0 |
| B：假 WebSocket 桥（`ws`，`127.0.0.1:9223`）+ `driver_session {"action":"start"}` | server 以普通 WS 客户端连上；握手头只有 `host: localhost:9223`、`sec-websocket-key`、`sec-websocket-version: 13`、`connection: Upgrade`、`upgrade: websocket`、`sec-websocket-extensions`——**无 `Origin`、无 `Authorization`、无 `Cookie`**；随后发出 `{"command":"get_backend_state","args":{},"id":…}` 与 `{"command":"invoke_tauri","args":{"command":"plugin:mcp-bridge\|get_backend_state","args":{}},"id":…}`；存活时 `ss` 20 = 基线 19 + 假桥自己的监听；`stop` → "All sessions stopped"；rc 0；`ss` 回到 19 |

**为什么判 clean (probed)。** 这个 npm MCP server 从不监听：包内没有任何 HTTP/SSE 服务端代码，进程存活期间 `ss -ltnpH` 一直是 19，它唯一开的 socket 是连向 `localhost:9223` 的出站 WebSocket。19 个工具都是 Tauri 自动化调用，效果完全依赖正在运行、且开了桥接的应用。

**说明，不是 finding。**
- 同仓库的 Rust crate `tauri-plugin-mcp-bridge` 0.13.3 才是监听的一方：`src/config.rs` 默认 `bind_address: "0.0.0.0"`（注释写着 "all interfaces, for remote device support"）、`base_port: 9223`，最多向后扫 100 个端口。`src/websocket.rs` 对任何带 `Origin` 或 `Sec-WebSocket-Origin` 的握手一律回 HTTP 403（`validate_origin`，接在 `accept_hdr_async` 上；单测 `rejects_origin_before_command_dispatch`、`rejects_legacy_origin_header`）。0.13.3 的 CHANGELOG（2026-12-03）把这条列在 "Security"："so that web pages cannot control the app. Node and native MCP clients are not affected."
- 正是这条 Origin 拒绝让 MCP server 自己的连接能通（它不带 `Origin`），也堵住了网页 / DNS rebinding 这条路。剩下的是有意为之、写在文档里的取舍：桥接没有共享密钥，能访问到 `<host>:9223` 的非浏览器客户端（默认在局域网）都能驱动应用；`dist/constants.js` 的安装提示也告诉用户要只限本机就调用 `Builder::new().bind_address("127.0.0.1")`。这部分只读了源码，没有编译或运行 Rust crate，不作上报。
- 连上的应用不报插件版本时，MCP server 会提示 "Update tauri-plugin-mcp-bridge to 0.13 and rebuild the app"。

**上游。** 不上报：判定 clean (probed)，npm server 没有缺陷。仓库无 SECURITY.md。

**证据。** `findings/tauri-mcp-server.transport.txt`；探针脚本 `tmp/c269_probe.py`、假桥 `tmp/c269_fakebridge.mjs`；`transport_surface.py` 条目 `@hypothesi/tauri-mcp-server`（clean，仅说明）。