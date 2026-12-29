# `@chatwork/mcp-server` 1.0.0：HTTP 模式先查 Host 再要逐请求 Bearer 令牌（2,347/周）

**结论。** `@chatwork/mcp-server`（Chatwork 官方 MCP server，kubell 株式会社）默认 stdio，不开任何端口。可选的 HTTP 模式（`--transport http` / `MCP_TRANSPORT=http`）只服务 `POST /mcp`，默认绑 `127.0.0.1:3000`，在路由和鉴权**之前**先用 `localhost,127.0.0.1,[::1]` 校验 `Host` 头（带 Bearer 时 `Host: evil.example:7391` 仍 403），并要求每个请求带 `Authorization: Bearer <Chatwork API token>`，不回退到服务器自身的 `CHATWORK_API_TOKEN` 环境变量。用 `HOST=0.0.0.0` 绑全网卡时默认白名单仍是回环，LAN Host 仍 403，除非显式设置 `--allowed-hosts` / `MCP_ALLOWED_HOSTS`。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 默认 `node dist/index.js`（stdio），不设 `CHATWORK_API_TOKEN` | `initialize` 正常，`tools/list` 31 个工具（13 个 `readOnlyHint: true`）；`tools/call get_me` → `isError: true`，文本 `CHATWORK_API_TOKEN is not set`，进程不退出 |
| B | stdio 带 `CHATWORK_API_TOKEN=dummy-token` 调 `get_me` | `isError: true`，`Error: status code 401` + `https://api.chatwork.com/v2/me` 返回 `{"errors":["Invalid API Token"]}`；关 stdin 退出 0 |
| C | `--transport http --port 7391` | `ss` 只监听 `127.0.0.1:7391`；stderr `listening on http://127.0.0.1:7391/mcp` 与 `allowed Host names: localhost, 127.0.0.1, [::1]` |
| D | `POST /mcp` 不带 Authorization | 401 `Unauthorized: Bearer token required`，`WWW-Authenticate: Bearer realm="chatwork-mcp-server"` |
| E | `Host: evil.example:7391`（带/不带 Bearer），`POST /mcp` 与 `GET /` | 403 `Invalid Host: evil.example`——Host 检查早于路径与鉴权 |
| F | 回环 Host + `Authorization: Bearer dummy-token` + `Accept: application/json, text/event-stream` | `initialize` 200（`serverInfo Chatwork 1.0.0`，协议 2025-06-18）；`tools/list` 200，31 个工具，13 个 `readOnlyHint: true` |
| G | `Origin: http://evil.example` + Bearer | 200，响应无 `Access-Control-Allow-Origin`；`OPTIONS /mcp` 预检 → 401，无 CORS 头 |
| H | `Authorization: Bearer `（空）/ `Authorization: Basic abc` | 401 |
| I | 用假 Bearer 调 `tools/call list_rooms {}` | 200 JSON-RPC，`isError: true`，`Error: status code 401` + `{"errors":["Invalid API Token"]}`（令牌按请求使用且不回显） |
| J | 调不存在的工具 `no_such_tool` | JSON-RPC 错误 `-32602 Tool no_such_tool not found` |
| K | 第二实例 `HOST=0.0.0.0 PORT=7392` 并设 `CHATWORK_API_TOKEN=should-not-be-used` | `ss` 监听 `0.0.0.0:7392`；LAN Host `169.254.113.172:7392` → 403；回环 Host 带 Bearer → 200；回环 Host 不带 Bearer → 401 |

`npm install --omit=dev --legacy-peer-deps`：`@modelcontextprotocol/server` 2.6.0、`@modelcontextprotocol/node` 2.1.3、`zod` 4.6.7。

**出处。**

- `dist/index.js`（单文件 798,140 B esbuild 产物）：`--transport` / `MCP_TRANSPORT` 默认 `stdio`；`http` 分支调用 `g0({port: e.port ?? process.env.PORT ?? "3000", host: e.host ?? process.env.HOST ?? "127.0.0.1", allowedHosts})`，`allowedHosts` 来自 `--allowed-hosts` / `MCP_ALLOWED_HOSTS`，默认 `["localhost","127.0.0.1","[::1]"]`。
- `g0`：用 Host 校验器包装 `http.createServer`（`ew(host, allowed)` 只比对主机名，不匹配即回 403 JSON），通过后才进处理器；处理器对非 `/mcp` 路径回 404，再用 `Bj(req)` 取 `Bearer ` 后的非空令牌（否则 401），然后在 `AsyncLocalStorage.run(token, …)` 里驱动 MCP 传输。
- `Pe()` 优先读该 AsyncLocalStorage 存储，只有 stdio 才回退 `process.env.CHATWORK_API_TOKEN`；因此 HTTP 模式绝不会使用服务器自己的环境变量令牌（README：「API トークンは環境変数ではなくリクエストヘッダで渡します」）。
- 产物无 `cors` / `Access-Control-Allow-Origin` 代码；`AllowedOrigins` 只出现在打包进来的 `@modelcontextprotocol/server` 库中，应用本身从未配置。
- 31 个工具：`get_me`、`get_my_status`、`list_my_tasks`、`list_contacts`、`list_rooms`、`create_room`、`get_room`、`update_room`、`delete_or_leave_room`、`list_room_members`、`update_room_members`、`list_room_messages`、`post_room_message`、`read_room_messages`、`unread_room_message`、`get_room_message`、`update_room_message`、`delete_room_message`、`list_room_tasks`、`create_room_task`、`get_room_task`、`update_room_task_status`、`list_room_files`、`get_room_file`、`list_room_link`、`create_room_link`、`update_room_link`、`delete_room_link`、`list_incoming_requests`、`accept_incoming_request`、`reject_incoming_request`；上游基址 `https://api.chatwork.com/v2`。

**备注。**

- 不校验 Origin 也没有 CORS 头：浏览器页面要带 `Authorization: Bearer` 必须先预检，而预检拿到 401 且无 CORS 头，所以缺 Origin 校验不构成暴露；接口也不用 cookie 之类的环境凭据。
- `--allowed-hosts` 只比对主机名并会剥掉端口且在启动时警告（`localhost:3000` → `localhost`）；IPv6 要写方括号（`[::1]`）。
- HTTP 模式下的 Bearer 令牌就是调用方自己的 Chatwork API token，多人共享部署时服务器根本不需要保存 key。
- 未测：真实 Chatwork API token（成功路径、`post_room_message` / `delete_room_message` 等写工具）、真实 MCP 客户端、Docker、Windows/macOS、`--allowed-hosts` 额外主机名。
- 上游 `chatwork/chatwork-mcp-server`（MIT，54 star，14 fork，无 SECURITY.md，Issues 开启）——无缺陷可报。

**判定。** clean (probed)。

**证据。** `findings/chatwork-mcp-server.transport.txt`；探针 `tmp/c307/probe.py`（存档 `tmp/c307_probe.py`）、`tmp/c307/stdio_probe.py`（`tmp/c307_stdio_probe.py`），输出 `tmp/c307_probe_out.txt`、`tmp/c307_stdio_out.txt`。