# `@effect/ui-devtools` 4.2.2：Effect UI DevTools 的 MCP server 只绑 `127.0.0.1`，且任何带 `Origin` 的请求一律拒绝（120,166/周）

**结论。** `@effect/ui-devtools` 4.2.2（npm；MIT；2026-12-21 至 12-27 一周 **120,166 次下载**，查询于 2026-12-29；仓库 `Effect-TS/effect` 的 `packages/ui/devtools` 目录，活跃）会为运行中的 Effect UI 应用启动检查器浮层和一个 MCP server。监听器只接受端口、把 `host` 硬编码为 `"127.0.0.1"`，CLI 也没有 `--host` 参数。实测（端口 7341）：该进程只有一个监听 `127.0.0.1:7341`；`POST /mcp` 能完成 `initialize` 并列出 16 个工具；任何带 `Origin` 头的请求都被拒绝——`Origin: http://evil.example` 和 `Origin: http://localhost:7341` 都回 `403`，所有响应都不带 CORS 头；三条 WebSocket 路由（`/log`、`/control`、`/watch`）对外来 `Origin` 回 `403`。没有令牌：源码写明任何本机用户都能连，和 Vite dev server 一样。判 clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，已清代理，`HOME=/tmp/c282/home`）。**

| 检查 | 结果 |
|---|---|
| 静态监听（`src/node/DevToolsServer.ts` L147-151） | `NodeHttpServer.layer(createServer, { port: options?.port ?? defaultPort, host: "127.0.0.1" })`，`defaultPort = 4774`；选项只有 `port`、`size`、`keep`、`dispatch`、`fields`，无 host 选项；CLI 参数：`--port`、`--size`、`--keep`、`--dispatch`、`--field` |
| 静态文档注释（同文件 L154-162） | “只监听回环，且没有改到别处的选项；`/mcp` 拒绝带 `Origin` 头的请求，WebSocket 路由只接受回环来源……没有令牌：任何本机用户都能连，和 Vite dev server 一样。” |
| 静态路由（`src/internal/server.ts` L80-102） | WebSocket `upgrade` 辅助函数：`allowed(origin)` 在无 `Origin` 时为真，否则 URL hostname 须属于 `{localhost, 127.0.0.1, [::1], ::1}` 或以 `.localhost` 结尾；否则 `403` |
| 运行中 `ss -ltnpH`（`--port 7341`） | 仅一个监听 `127.0.0.1:7341`，属该 server pid；基线 19 → 20 → 杀掉后 19 |
| `GET /` | 200 `text/html`，597,431 B 的检查器页面 |
| `POST /mcp` `initialize`（无 `Origin`） | 200 `application/json`：`protocolVersion` `2025-11-25`，`serverInfo` `effect-ui-devtools` `0.1.0`，能力 `logging`、`tools.listChanged`、`completions`；响应头 `mcp-session-id`；旧版 `initialize` `2025-03-26` 也回 200 |
| `tools/list` | 16 个工具：`list_sessions`、`list_instances`、`list_entries`、`count_entries`、`get_entry`、`get_chain`、`get_state`、`diff_state`、`show_entry`、`resume`、`set_recording`、`get_message_schema`、`find_instances`、`get_picked`、`dispatch`、`wait` |
| `tools/call list_sessions` | 200，`[]`（没有应用连上）；`dispatch` → `Dispatch is off. Start the server with dispatch: true in the Vite plugin, or --dispatch.` |
| `POST /mcp` 带 `Origin: http://evil.example` | **403** `{"error":{"code":-32600,"message":"Origin 'http://evil.example' is not allowed"}}` |
| `POST /mcp` 带 `Origin: http://localhost:7341` | **403** `Origin 'http://localhost:7341' is not allowed`（构造上从严：任何 `Origin` 都拒） |
| `OPTIONS /mcp`（`Origin: http://evil.example`） | 403，同一错误；所有观察到的响应都没有 `Access-Control-Allow-Origin` / `-Credentials` |
| `POST /mcp` 带 `Host: evil.example:7341`（无 `Origin`） | 200——没有 Host 白名单；但浏览器跨源 POST 必带 `Origin`，所以堵住 DNS 重绑定路径的正是 Origin 检查 |
| `GET /mcp` / `DELETE /mcp` / 无会话 `tools/list` | 405 / 405 / 400 `MCP-Session-Id header is required` |
| WebSocket 升级带 `Origin: http://evil.example` | `/log` 403、`/control` 403、`/watch` 403 |
| WebSocket 升级带 `Origin: http://127.0.0.1:7341` 或无 `Origin` | `/log` 101、`/watch` 101；`Origin: http://evil.localhost` → 101（被 `.localhost` 后缀规则放行；按规范 `.localhost` 只解析到回环） |

**备注。**
- `dispatch`（向应用发消息）默认关闭，要 `--dispatch`；不加该参数时工具仍会列出，但调用返回 `Dispatch is off…`。
- 全包没有令牌；它是只在开发期用的检查器，源码也这么写。与 Vite dev server 同一口径：不算 finding。
- mcpsmelt 口径的 clean (probed)：`probes.py` 没有检查被触发；不等于安全认证。

**证据。** `findings/ui-devtools.transport.txt`；解包 `/tmp/c282/uidt/package`，安装 `/tmp/c282/uidt/inst`；探针脚本与输出 `tmp/c282_probe.py`、`tmp/c282_probe_out.txt`、`tmp/c282_probe2_out.txt`、`tmp/c282_probe3_out.txt`、`tmp/c282_probe4_out.txt`。