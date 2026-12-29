# `anki-mcp-http` 0.28.1：HTTP 模式护栏齐全——只绑回环、Host 白名单、Origin/Referer 校验（461/周）

**结论。** `anki-mcp-http` 默认以 NestJS 起 MCP Streamable HTTP 服务，监听 `127.0.0.1:3000`。它没有 token 鉴权，但每个 HTTP 请求进 MCP 控制器之前都要过两道全局守卫：`Host` 必须是回环（或在 `ALLOWED_HOSTS` 里），带 `Origin`/`Referer` 的必须命中 `ALLOWED_ORIGINS`（默认 `http(s)://localhost:*`、`http(s)://127.0.0.1:*`）。仅凭有 `--host` 选项或“回环 HTTP MCP 不要 token”去猜会猜错：外来 `Host` 和外来 `Origin` 都是 403，而且被要求绑 `0.0.0.0` 时默认回环白名单照样生效。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 请求 | 结果 |
|---|---|---|
| A | `POST /` initialize，`Host: 127.0.0.1:7391`，无 `Origin` | 200 `application/json`，`serverInfo anki-mcp-server 0.28.1`，协议 2025-06-18 |
| B | 同上 + `Host: evil.example:7391` | 403 `{"message":"Forbidden resource","error":"Forbidden","statusCode":403}` |
| C | 同上 + `Origin: http://evil.example` | 403 |
| D/E | `Origin: http://localhost:3000` / `http://127.0.0.1:7391` | 200 |
| F/G | `OPTIONS /`（带 `Origin` 与 `Access-Control-Request-Method: POST`） | 404 `Cannot OPTIONS /`，完全没有 CORS 头 |
| H | `GET /` | 405 `Method not allowed in stateless mode` |
| I | `POST /` `tools/list`（回环 `Host`，无 `Origin`） | 200，53 个工具（`sync`、`get_due_cards`、`get_cards`、`present_card`、`rate_card`、`forgetCards` 等） |
| J/K | `tools/list` 带 `Origin: http://evil.example` + `Referer` / 只带 `Referer: http://evil.example/x` | 403 / 403 |
| L/M | `Host: localhost:7391` / `Host: [::1]:7391` | 200 |
| N | 第二个实例 `HOST=0.0.0.0 PORT=7392`：`ss` `0.0.0.0:7392` + WARN `ALLOWED_HOSTS is not set`；`Host: <局域网IP>:7392` → 403；`Host: evil.example:7392` → 403；`Host: 127.0.0.1:7392` → 200 | 外绑时护栏仍生效 |

服务日志：`Rejected request from unauthorized origin: …` 3 条，`Rejected request with disallowed Host header: "…"` 2 条。

**出处。**

- `bin/ankimcp.js` L20-36：不带参数 → `dist/main-http.js`（HTTP）；`--stdio` → stdio；`--tunnel/--login/--logout` → tunnel。
- `dist/config/config.schema.js` L7-12、L32-33、L44：默认 `host "127.0.0.1"`、`port 3000`、`ALLOWED_ORIGINS` 为任意端口的回环地址。
- `dist/app.module.js` L121-128（`forHttp`）：`APP_GUARD` 先 `OriginValidationGuard` 再 `HostValidationGuard`。
- `dist/http/guards/host-validation.guard.js` L30、L37-48：回环集 `localhost/127.0.0.1/::1` + `ALLOWED_HOSTS`；缺 `Host` 直接拒绝。
- `dist/http/guards/origin-validation.guard.js` L27-40：既无 `Origin` 又无 `Referer` → 放行；否则 `Origin`（或 `Referer` 的 origin）必须命中；通配 `*` 编译为 `[^./:]+`（单段）。
- `dist/main-http.js` L36-46：`shouldWarnLoopbackOnly` 打 WARN，然后 `app.listen(port, host)`；`--ngrok` 只是把同一个带护栏的端口套隧道。
- `dist/http/mcp-http.factory.js` L14-19：`@rekog/mcp-nest` 的 `StreamableHttpTransport` 经一个 Nest 控制器挂在 `POST /`。

**备注。**

- HTTP 监听没有 token/API key——访问控制只有回环 + 两道守卫。无 `Origin`/`Referer` 的请求（curl、原生客户端）按设计放行；浏览器跨源 POST 必带 `Origin`，正是守卫要拦的。
- `--host 0.0.0.0` 允许，但不会因此开门：局域网主机名未加入 `ALLOWED_HOSTS` 一律 403（WARN 会提示运维）。
- `--tunnel` 模式（`AppModule.forTunnel`，无守卫）是经 device-flow 登录后向厂商默认 `wss://tunnel.ankimcp.ai` 发起的出站 WebSocket 中继；需要账号，未测。
- 未测：`tools/call`（需运行中的 Anki + AnkiConnect）、`--ngrok`、`--stdio`、真实浏览器（用原始 HTTP 头重放）、Windows/macOS。
- 上游 `ankimcp/anki-mcp-server`（MIT，633 star）有 SECURITY.md，要求只走私密渠道；本次无缺陷可报。

**判定。** clean (probed)。

**证据。** `findings/anki-mcp-http.transport.txt`；探针 `tmp/c305_probe.py`、`tmp/c305_probe_out.txt`、`tmp/c305_http2.log`。