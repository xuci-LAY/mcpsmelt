# `@olaservo/forge-mcp-server` 0.7.0（Forge）：显式开启的 HTTP 只绑 127.0.0.1，外来 `Host` 直接 403，设了令牌后连 `OPTIONS` 都要 Bearer——绑 `0.0.0.0` 也一样（周 4,230）

**结论。** `@olaservo/forge-mcp-server` 0.7.0 是 Forge（Card-Forge）的 MCP 座位服务（npm；2026-12-21..27 周下载 4,230；MIT；仓库 `olaservo/forge-mcp-server`，1 star，未 archived，pushed 2026-12-27T20:20:18Z，无 `SECURITY.md`；`engines.node >=24`）。默认传输是 stdio，不开任何端口。显式 HTTP（`forge-mcp-server http` / `streamableHttp`，或 stdio 模式下设 `FORGE_MCP_PORT`）监听 `127.0.0.1:<FORGE_MCP_PORT|3080>`——`FORGE_MCP_HOST` 默认 `127.0.0.1`——并在路由和鉴权**之前**跑 `hostHeaderValidation([host, "localhost", "127.0.0.1", ...FORGE_MCP_ALLOWED_HOSTS])`：`Host: evil.example`、`Host: evil.example:8865`、`Host: 127.0.0.1.evil.example:8865`、`Host: 127.0.0.1@evil.example` 全部 403 `Invalid Host`。设了 `FORGE_MCP_TOKEN` 后，每个 `/mcp` 请求（含 `OPTIONS`）都要 `Authorization: Bearer <token>`（sha256 + `timingSafeEqual` 常量时间比较），否则 401 + `WWW-Authenticate: Bearer`；只带 `x-forge-principal` 会被忽略。完全不发 CORS 头，`OPTIONS` 405，非 JSON 请求体 415，所以跨站页面既不能发免预检的"简单"POST，预检也过不去。即使 `FORGE_MCP_HOST=0.0.0.0` 且不设令牌，也只有白名单主机名能过 Host 守卫。28 个工具（`forge_status`、`forge_connect`、`forge_host` 等）。判定：**clean (probed)**；README 的 Security 段落写明了无令牌时的回环默认姿态，并警告不要把 `FORGE_MCP_HOST` 暴露出去。未提 issue。

**实测（2026-12-28，node v24.24.0，vm linux，隔离 `HOME=/tmp/c261/home`，清代理，无 Forge/bridge）。**

| 运行 | 观察 |
|---|---|
| 静态：`dist/transports/streamableHttp.js` | `listenHttp({…, port: Number(process.env.FORGE_MCP_PORT ?? 3080) })`；`http` 与 `streamableHttp` 是同一模块（`index.js`） |
| 静态：`dist/transports/http.js` | `host = FORGE_MCP_HOST ?? "127.0.0.1"`；`guard = hostHeaderValidation([host,"localhost","127.0.0.1",...FORGE_MCP_ALLOWED_HOSTS])`；处理顺序：`if (!guard(req,res)) return` → 路由正则 `/^\/mcp\/?(\?|$)/` 否则 404 → `authenticate(req)` 为 `false` 则 401 `WWW-Authenticate: Bearer`；只有 `FORGE_MCP_TOKEN` 和 `FORGE_MCP_PROXY_TOKEN` 都没设时才允许匿名；`http.listen(port, host)`；EADDRINUSE 回退路径强制 `token ??= registryToken` |
| 静态：`dist/transports/stdio.js` | stdio 不设 `FORGE_MCP_PORT` 就不开端口；设了则起同一套带守卫的 `listenHttp`（`fallbackToFreePort`） |
| A：`http`，端口 8865，无令牌 | `ss` `127.0.0.1:8865`；日志 `(no authentication)`；匿名 `initialize` 200 SSE（`serverInfo forge-mcp-server 0.7.0`），`tools/list` 200——**28 个工具**；`Origin: http://evil.example` → 200 无 ACAO；`Origin: null` → 200 无 ACAO；`Host: evil.example` / `evil.example:8865` / `127.0.0.1.evil.example:8865` / `127.0.0.1@evil.example` / `[::1]:8865` → 403 `Invalid Host`；`Host: localhost:8865` 与 `Host: 127.0.0.1` → 200 |
| A：跨站"简单"POST 形状 | `Content-Type: text/plain`、`application/x-www-form-urlencoded`、或不带 → 415 `Content-Type must be application/json`；`OPTIONS /mcp`（Origin evil，ACRM POST）→ 405，`Allow: POST`，无 ACAO |
| A：路由 | `GET /mcp` 405、`DELETE /mcp` 405、`GET /` 404、`POST /mcp?x=1` 200、`POST /mcp/` 200、`POST /mcp/../mcp` 404、`POST /mcpXYZ` 404 |
| B：端口 8866，`FORGE_MCP_TOKEN=secret-token-1234` | `ss` `127.0.0.1:8866`；无头 → 401 `WWW-Authenticate: Bearer`；`Bearer nope` → 401；`Bearer x` → 401；`bearer secret-token-1234` → 200；`Bearer secret-token-1234` → 200；正确令牌 + `Host: evil.example` → 403；只带 `x-forge-principal: admin` → 401；不带令牌的 `OPTIONS` → 401 |
| C：端口 8867，`FORGE_MCP_HOST=0.0.0.0`，无令牌 | `ss` `0.0.0.0:8867`；`Host: localhost:8867` → 200；`Host: evil.example` → 403 |
| D：端口 8868，`0.0.0.0` + 令牌 | `ss` `0.0.0.0:8868`；带正确令牌但 `Host: evil.example` → 403；不带令牌 `OPTIONS` → 401 |

**为什么算 clean。** 默认只绑回环；Host 白名单在路由与鉴权之前生效（DNS 重绑定被挡，绑 `0.0.0.0` 也不会对任意 Host 名敞开）；令牌模式连预检都拦，用常量时间比较；无 CORS 头且只收 JSON，浏览器路径被关死。`Origin` 不做白名单，但没有 ACAO 且预检会被 405/401，外来页面读不到也发不进。README 明确写了无令牌回环默认，并交代了工具本身的能力（`forge_host` 会开一个全网卡无密码的 Forge 主机；牌组目录读写；`FORGE_DECKS_READONLY`、`FORGE_HOSTING`、`FORGE_SKILLS_DIR` 开关）。

**加固/兼容备注（非缺陷）。** ① `Origin` 从不校验（无 CORS 头时无碍，显式对外来 Origin 403 是纵深防御）。② `Host: [::1]:<port>` 会 403——默认白名单没有 IPv6 回环。③ `initialize` 请求 `2026-07-28`（README 自称的协议版本）时服务端回 `2025-11-25`。④ Windows 启动器页面（`launcher/page.ps1`，PowerShell `HttpListener`）是回环 + 随机 32 位十六进制路径令牌，无 Host/Origin 校验（只读代码，未运行）。⑤ 未测：Forge/bridge 工具、`forge_host`、helper/copilot 传输、webhook 投递、EADDRINUSE 回退（仅静态）。

**上游。** 无 `SECURITY.md`；结论 clean，未提 issue。`olaservo/forge-mcp-server` 仓库里没有同类用户报告。

**证据。** `findings/forge-mcp-server.transport.txt`；探针脚本在 `/tmp/c261/`（临时）。