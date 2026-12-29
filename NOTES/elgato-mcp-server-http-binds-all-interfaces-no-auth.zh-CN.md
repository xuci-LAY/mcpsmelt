# `@elgato/mcp-server` 0.1.8：`--http` 绑全网卡且无鉴权、不校验 Host，`--ngrok` 还会无令牌公开它（1,376/周）

**结论。** `@elgato/mcp-server` 0.1.8 是 Elgato 官方的 Elgato 应用 MCP 桥（npm；2026-12-21 至 12-27 周下载 1,376 次；MIT，作者 Elgato；仓库 `elgatosf/elgato-mcp-server`，21 star、0 open issue、**GitHub Issues 已关闭**、无 `SECURITY.md`、最后推送 2026-10-01；32 文件 / 426,479 B；bin `elgato-mcp-server`；依赖 `@modelcontextprotocol/sdk ^1.30.0`、`express ^5.2.1`、`cors ^2.8.6`、`@ngrok/ngrok ^1.7.0`）。该服务以 stdio 为默认。显式开启 `--http`（`--transport http`，`--port` 默认 9090）后提供 Streamable HTTP，本次探测发现：(1) 绑定通配地址 —— `app.listen(port)` 不带 host 参数，没有 `--host` 选项，启动日志无提示，`ss` 显示 `*:7341`；(2) 不需 `Authorization` 就能建立完整匿名会话（`initialize`/`tools/list` 200，SSE `GET /mcp` 200）；(3) 不校验 `Host` 头（`Host: evil.example:7341` → 200 + 新 session id）；(4) 只过滤浏览器 Origin：`Origin: https://evil.example` → 500 `Not allowed by CORS`，但 `Origin: http://localhost:<任意端口>` 与 `http://127.0.0.1:<任意端口>` 放行，且不带 `Origin` 的请求直接通过。可选的 `--ngrok` 会把同一端口公开转发，自身不增加任何凭据（仅读源码；需要 `NGROK_AUTHTOKEN`）。

**我们跑过什么（2026-12-29，node 22.24.0，VM linux，隔离 `HOME`/cwd，清空代理变量，未运行 Stream Deck 应用）。**

| 运行 | 观察 |
|---|---|
| `node bin/index.js --http --port 7341 --verbose` | 日志 `HTTP server listening on port 7341`（未提绑定地址）；`ss`：`LISTEN *:7341`（监听数 19 → 20 → SIGTERM 后 19） |
| `GET /health`（回环，无 Origin） | `200 {"status":"ok","AppConnected":false}` |
| 经 VM 非回环 IPv4 `GET /health` | `200`，同样响应体 |
| `POST /mcp` `initialize`（2025-06-18，无 `Authorization`、无 `Origin`） | `200`，`mcp-session-id`，serverInfo `Elgato MCP Server` 0.1.8，protocolVersion `2025-06-18` |
| `notifications/initialized` 后 `tools/list`（带 session 头） | `202`，随后 `200` SSE —— 1 个工具：`bridge_status`（应用工具要等 Elgato 应用经 IPC 连上才出现，此处无法观察） |
| `initialize` 带 `Host: evil.example:7341`，无 Origin | `200` + 新 `mcp-session-id` |
| `initialize` 带 `Origin: https://evil.example` | `500` HTML `Error: Not allowed by CORS`（Express 默认错误页，堆栈含安装路径） |
| `initialize` 带 `Origin: http://localhost:9999` | `200`，`Access-Control-Allow-Origin: http://localhost:9999` |
| `OPTIONS /mcp` 预检（`Origin: https://evil.example` / `http://localhost:3000`） | `500` 无 CORS 头 / `204` 带 ACAO 与 `Allow-Headers: content-type, mcp-session-id` |
| `GET /mcp` 带 session id + `Accept: text/event-stream` | `200 text/event-stream` |
| `SIGTERM` | 7341 端口关闭，`/tmp/elgato-mcp-streamdeck-ready.sock` 删除，会话关闭 |

**来源。** npm `bin/transports/http.js`；上游 `main` 的 `src/transports/http.ts`（327 行，blob `247fe317e621`）逻辑相同。`startHttpTransport()` 调用 `app.listen(port, ...)` 不带 host（上游 L282）；`parseCliArgs()` 只有 `--transport`、`--http`、`--port`、`--ngrok`、`--help`、`--verbose`；`isOriginAllowed()` 允许任意端口的 `localhost`/`127.0.0.1` 以及 `--ngrok` 时塞进 `allowedOrigins` 的 ngrok URL；`corsOptions.origin` 对其它来源抛 `new Error("Not allowed by CORS")`；没有任何路由或中间件检查 `Authorization`、令牌或 `Host`。`--ngrok` 调用 `ngrok.forward({ addr: port, authtoken_from_env: true })`。README 把 HTTP 描述为 "for web clients" / "remote access"，并写着 "This server runs entirely on your machine ... does not transmit personal data to external services"；未写绑定地址、鉴权或暴露警告。cwd 与 `HOME` 未落盘。

**判定。** `finding (low)` —— 账本新增 `@elgato/mcp-server` 行，传输面第 106 条。HTTP 是显式开启、默认 stdio，且 CORS 确实拦截了非本机浏览器的 Origin，所以不是零点击问题；但一旦开启 `--http`，既没有回环选项，也没有任何凭据和 Host 校验，任何能路由到本机的主机都能连上，与「完全跑在你本机」的说法相悖；`--ngrok` 更是把同一个无鉴权端点直接公开。上游 **Issues 已关闭**、无 `SECURITY.md`、无公开邮箱，因此报告走 Corsair 漏洞披露渠道（`security@corsair.com`，https://www.corsair.com/us/en/s/security ）；邮件已写好，等项目邮箱可用后发送（见 `autopilot/STATE.md`）。

**证据。** `findings/elgato-mcp-server.transport.txt`；探针文件在 `/tmp/c287/`（临时）。