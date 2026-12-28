# `@automattic/mcp-wordpress-remote` 0.5.6：MCP 代理纯 stdio，OAuth 回调服务只绑 `127.0.0.1`，并校验 `Host`、`Origin` 与 `state`（周 16,768）

**结论（Claim）。** `@automattic/mcp-wordpress-remote` 0.5.6 是 Automattic 出的 stdio↔HTTP 透传代理，面向 WordPress MCP 端点（npm；MIT；2026-12-21..27 周下载 16,768；仓库 `Automattic/mcp-wordpress-remote`，191 star、8 个 open issue、2026-12-26 有推送；2026-12-02 发布；单个打包 `dist/proxy.js`，解包 6.3 MB，10 个运行时依赖；`bin` `mcp-wordpress-remote` → `dist/proxy.js`；node >=18）。它的 MCP 一侧纯 stdio（本地 `StdioServerTransport`，远程 `StreamableHTTPClientTransport`）；它唯一会开的本地套接字是 OAuth 回调服务：默认绑 `127.0.0.1`（`OAUTH_HOST`）、用临时端口、只在一次授权尝试期间存在，并且会拒绝外来 `Host`、外来 `Origin` 和错误的 `state`。

**实测（2026-12-29，node v22.24.0，vm linux，隔离 `HOME=/tmp/c265/home`，清代理变量，cwd `/tmp/c265`）。**

| 运行 | 观察 |
|---|---|
| 静态：`dist/proxy.js`（86,637 行，打包文件） | 自写代码从第 82,046 行起；只有自己的 `StdioServerTransport`（86,169 行）和 `StreamableHTTPClientTransport`（82,854 行）；`app.listen(` 只出现一次（83,954 行，`this.app.listen(this.options.port, this.options.host, …)`），选端口用的 `net.createServer` 辅助函数是 `server.listen(preferredPort \|\| 0, host)`、默认 `host = "127.0.0.1"`（82,050–82,066 行）；`OAUTH_HOST: process.env.OAUTH_HOST \|\| "127.0.0.1"`（82,119 行） |
| A：`node dist/proxy.js`（默认，不开 OAuth，`WP_API_URL=http://127.0.0.1:1`） | 进程存活；该 pid 的 `ss -ltnpH` / `-tanpH` / `-lunpH` 均 **0 监听、0 TCP、0 UDP**；`initialize` 返回 `serverInfo` `WordPress MCP Remote Proxy` `0.5.6`、`capabilities.experimental.connectionFailed`，instructions 为 "Connection Failed"（远端不可达，符合预期） |
| B：在 `127.0.0.1:9777` 起假授权服务器 + `OAUTH_ENABLED=true`，再发 `initialize` | 代理请求 MCP 端点得 401 `WWW-Authenticate: Bearer resource_metadata=…`；随后依次取 `/.well-known/oauth-protected-resource`、`/.well-known/oauth-authorization-server`、做动态客户端注册（`POST /register`），然后出现**唯一**监听：`LISTEN 127.0.0.1:45273`（系统分配的临时端口，不是 `3335 + md5(url)%45816` 的默认确定性端口，因为注册的客户端回调地址写的是端口 0） |
| B，对 `127.0.0.1:45273` 的 HTTP 探针 | `GET /oauth/health`（`Host: 127.0.0.1:45273`）→ **200** `{"status":"ok","serverHash":"a3d2b38e…"}`；同一请求换 `Host: evil.example:45273` → **403** `Untrusted callback origin`；`Host: localhost:45273` → **403**（主机名必须与绑定主机完全一致）；`POST /oauth/callback` 带 `Origin: http://evil.example` → **403**；带正确 `Origin` 但 `state` 错 → **400** `Invalid callback state`；完全不带 `Origin` 且 `state` 错 → **400** `Invalid callback state`；`POST /oauth/tokens`（隐式令牌端点，默认授权码流程下关闭）→ **404** `Implicit token callback is disabled`；`GET /oauth/callback` → **200** HTML 页面 |

**判 clean (probed) 的理由。** MCP 传输是 stdio，MCP 客户端对话的对象不是套接字。唯一的本地 HTTP 监听是 OAuth 2.1 回环重定向接收器（`OAuthCallbackServer`，83,861–83,960 行）：

- **绑定**：`app.listen(port, host)`，默认 `host = CONFIG.OAUTH_HOST = "127.0.0.1"`；端口 0 → 系统分配临时端口（除非设了 `OAUTH_CALLBACK_PORT`）。
- **所有路由共用一道门**（第一个中间件，83,870 行）：`req.hostname === host` 且（若有 `Origin`）`Origin === http://<host>:<实际端口>`，否则 403 `Untrusted callback origin`。实测：外来 `Host` 403、`localhost` Host 403、外来 `Origin` 403。
- **授权码**：`POST /oauth/callback` 先校验 `state`（32 字节随机数，base64url）和可选 `iss`，再发出 code（83,946 行）；错 state → 400（已实测）。
- **生命周期**：服务在 `performAuthorization()` 里创建，打开浏览器前启动，一次尝试结束或超时后在 `finally` 里停掉（84,778–84,834 行），不是常驻。探针进程杀掉后端口消失，`ss -ltnpH` 回到 19。

**备注（非缺陷）。** ① `GET /oauth/health` 和 `GET /oauth/callback` 不校验 `state`——只返回 HTML 页面 / `{status, serverHash, timestamp}`，只在流程进行期间存在，且在前面那道 Host/Origin 中间件后面；无 `Origin` 的本地请求仍须带对的 `Host`。② `Origin` 只在存在时才校验（浏览器跨源 POST 必带），所以本地非浏览器、不带 `Origin` 的 POST 能过第一道门但会被 `state` 拦下（实测 400）。③ `state` 用 `!==` 比较不是常量时间——回环上的 256 位随机值。④ 旧式隐式流程（`OAUTH_FLOW_TYPE` ≠ `authorization_code` 或 `OAUTH_USE_PKCE=false`）会打开 `POST /oauth/tokens` 接收 bearer 令牌，同样受 Host/Origin 中间件 + `state` 保护；默认流程下该路径返回 404。⑤ 若把 `OAUTH_HOST` 设成非回环地址，`req.hostname === host` 仍要求 `Host` 头等于该字面值，因此本身不会变成开放绑定。⑥ 未测：真实 WordPress 站点与工具调用（需在线 WP MCP 端点加浏览器授权）。

**上游。** 判定 clean，不报。仓库没有 `SECURITY.md`。未提 issue。

**证据。** `findings/mcp-wordpress-remote.transport.txt`；探针脚本 `tmp/c265_probe.py`、`tmp/c265_probe4.py`（项目工作区）；`transport_surface.py` 条目 `@automattic/mcp-wordpress-remote`（clean，仅备注）。