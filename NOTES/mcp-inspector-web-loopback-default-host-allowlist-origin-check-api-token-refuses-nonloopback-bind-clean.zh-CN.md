# `@modelcontextprotocol/inspector` 2.21.0（`mcp-inspector --web`）：默认回环、UI 与 sandbox 监听器强制 `Host` 白名单、API 有 `Origin` 校验与每轮随机令牌、非回环绑定拒启（clean，已实测）

**结论。** `@modelcontextprotocol/inspector` 2.21.0（官方 MCP Inspector v2，单包发布；npm；2024-11-19T19:27:34Z 起 92 个版本，2.21.0 发布于 2026-12-26T07:10:59Z；45 个文件，解包 7,588,014 B；tarball 2,183,461 B，shasum `4d15f74e…`，tarball sha256 `bfd2ed66…`；`bin` `inspector`/`mcp-inspector` → `clients/launcher/build/index.js`，`mcpdo` → `clients/mcpdo/build/mcp-bin.js`；22 个运行时依赖；周下载 737,612；仓库 `modelcontextprotocol/inspector` 公开、未归档、11,602 星、`has_issues: true`、根目录有 `SECURITY.md`）。`mcp-inspector --web` 只绑 `127.0.0.1`，`HOST=0.0.0.0` 除非 `DANGEROUSLY_BIND_ALL_INTERFACES=true` 否则拒启，UI 与 sandbox 两个监听器都套 `Host` 白名单（外部 `Host` → 403），`/api/*` 对外部 `Origin` 回 403，且 API 要求 `x-mcp-remote-auth` 头带每轮随机 64 位十六进制令牌。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，取消代理；tarball 解到 `tmp/c385/src/package/` 后复制到 `tmp/c386/insp/package/`；`npm install --omit=dev --ignore-scripts` 走 registry.npmjs.org，`node_modules` 113 项；隔离 `HOME=tmp/c386/home`）**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c385/npm.json`、`tmp/c386/dl.json`） | 2.21.0 为最新（2026-12-26T07:10:59.870Z），2024-11-19T19:27:34.382Z 起 92 个版本；45 个文件，解包 7,588,014 B；shasum `4d15f74e46da60f2516ace2064e4ed96800d5b69`，tarball sha256 `bfd2ed66…`；engines node `^22.23.4 \|\| ^24.22.1 \|\| >=26.12.1`；22 个依赖；周下载 2026-12-23..29 = 737,612（106412/119420/135951/85547/67636/117618/105028；12-30 显示 0） |
| B | 仓库（`tmp/c386/gh_repo.json`、`tmp/c386/SECURITY.md`） | `modelcontextprotocol/inspector` 公开、未归档、11,602 星、1,627 fork、16 个 open issue、最后推送 2026-12-31T03:28:01Z、`has_issues: true`；根目录有 `SECURITY.md`（2.x 为活跃支持线，1.x 仅安全修复至 2027-01-01） |
| C | 静态（`clients/web/build/index.js`） | L1032 `DEFAULT_BIND_HOST = "127.0.0.1"`，`resolveBindHostname` 在 `HOST` 为全网卡且未设 `DANGEROUSLY_BIND_ALL_INTERFACES` 时抛错；L1043 `ALLOWED_HOSTS_ENV = "MCP_INSPECTOR_ALLOWED_HOSTS"`，`createHostAllowList`（127.x / localhost / IPv4 与 IPv6 字面量 / 配置的主机 / `.后缀` 通配），`hostAllowListMiddleware` → 403 `Forbidden: Host … is not allowed`；L6959 `app.use("*", createOriginMiddleware(allowedOrigins))`，紧接 L6963 `if (!dangerouslyOmitAuth) app.use("*", createAuthMiddleware(authToken))`；L6808 `authToken = options.authToken \|\| MCP_INSPECTOR_API_TOKEN \|\| MCP_PROXY_AUTH_TOKEN \|\| randomBytes(32).toString("hex")`；L1168 sandbox 端口默认 `SERVER_PORT ?? 6275` |
| D | `node clients/launcher/build/index.js --web`，`CLIENT_PORT=39881`（`tmp/c386/probe.py` → `tmp/c386/probe_out.txt`） | 横幅：`http://127.0.0.1:39881?MCP_INSPECTOR_API_TOKEN=<64 位十六进制>`，sandbox `http://127.0.0.1:6275/sandbox`，webhook 接收器 `http://127.0.0.1:39881/webhooks/events`；`ss` → `LISTEN 127.0.0.1:39881`、`127.0.0.1:6275`、`127.0.0.1:6278`（三个端口同属该进程）；`GET /` → 200（HTML 带令牌），`Host: evil.test:39881` 的 `GET /` → 403，`Origin: https://evil.test` 的 `OPTIONS /api/` → 403 `Invalid origin. Request blocked to prevent DNS rebinding attacks.`；sandbox 端口 6275 带 `Host: evil.test:6275` → 403 `Forbidden: Host "evil.test:6275" is not allowed … sandbox`；SIGTERM 后 `ss` 19 |
| E | API 的令牌与 Origin（`tmp/c386/probe2.py` → `tmp/c386/probe2_out.txt`，`CLIENT_PORT=39882`） | 无鉴权 `GET /api/servers` → 401 `Authentication required. Use the x-mcp-remote-auth header with Bearer token.`；带 `Authorization: Bearer <token>` → 401（用错头）；带 `Authorization: Bearer 000…` → 401；带正确令牌**且** `Origin: https://evil.test`（GET 或 POST）→ 403 `Invalid origin…`；同源无鉴权 `POST /api/servers` → 401 且带回 `access-control-allow-origin: http://127.0.0.1:39882`（只对允许的 Origin 回显）；端口 6278、6275 的 `/` 均 404（未见可绕过鉴权的面）；SIGTERM 后 `ss` 19 |
| F | `HOST=0.0.0.0` 与带鉴权的 API（`tmp/c386/probe3.py` → `tmp/c386/probe3_out.txt`） | `HOST=0.0.0.0` → rc 1 `Error: Refusing to bind HOST="0.0.0.0": this exposes the MCP Inspector to your entire network … set DANGEROUSLY_BIND_ALL_INTERFACES=true`；`CLIENT_PORT=39884` 下：带 `x-mcp-remote-auth: Bearer <token>` 的 `GET /api/servers` → 200 JSON，列出默认 `mcpServers`（`filesystem-server-default`、`everything-server-default` 等）；`POST /api/servers` `{}` → 400 `Invalid id: must be non-empty…`（鉴权通过后才到 schema 校验）；带令牌不带 `Origin` 的同 GET → 200；端口 6278/6275 的 `/api/servers` 无论带不带令牌都 404，6275 对外部 `Host` 回 403；SIGTERM 后 `ss` 19 |

**出处。**

- `clients/web/build/index.js` L1032–1041：`DEFAULT_BIND_HOST = "127.0.0.1"`，`resolveBindHostname()` 在未设 `DANGEROUSLY_BIND_ALL_INTERFACES` 时抛出 `Refusing to bind HOST="0.0.0.0" …`。
- `clients/web/build/index.js` L1043–1125：`createHostAllowList` + `hostAllowListMiddleware`（未知 `Host` 回 403）；列表接受 `127.x`、`localhost`、任意 IPv4 字面量、`[IPv6]` 字面量、`MCP_INSPECTOR_ALLOWED_HOSTS` 与 `ALLOWED_ORIGINS` 里的来源。
- `clients/web/build/index.js` L6958–6963：对 `*` 先 `createOriginMiddleware(allowedOrigins)` 再 `createAuthMiddleware(authToken)`。
- `clients/web/build/index.js` L1846–1863：横幅与 `nonLoopbackBindWarning`（"The auth token guards against cross-origin browser requests; it is not access control. GET / hands the token to anyone who can load this page…"）。

**说明。**

- (1) clean（已实测）：默认回环 + 没有显式开关就拒绑 `0.0.0.0`，UI 与 sandbox 监听器都有 `Host` 白名单（路由前 403），API 有 `Origin` 白名单（外部 `Origin` 的 GET 与 POST 都 403），API 要求每轮随机 64 位十六进制令牌走 `x-mcp-remote-auth`（否则 401），无通配 `Access-Control-Allow-Origin`（只对允许的 `Origin` 回显），预检不放行（外部 `OPTIONS` → 403）。属 352/349/385 先例。
- (2) 按设计令牌会打进横幅并嵌在 `GET /` 返回的页面里；项目自己说明它防的是跨源浏览器请求而非本机访问控制，绑到非回环地址时会告警。跨源 `GET /` 仍回 200 HTML，但不发任何 `Access-Control-*` 响应头，外部页面读不到；令牌用 `Authorization: Bearer` 不认（只认 `x-mcp-remote-auth`）。
- (3) 观察项：sandbox 监听器用固定默认端口 6275（`SERVER_PORT`），与临时 UI 端口并列；第三个监听器 6278 试过的路径全是 404；`createHostAllowList` 放行任意 IPv4/IPv6 字面量 `Host`，对 DNS 重绑定攻击者无用（重绑定用的是域名）；全新容器里系统钥匙串不可用，密钥退回到 `$HOME/.mcp-inspector/secrets.json`（0600，可用 `MCP_INSPECTOR_SECRET_STORE` 覆盖）。
- (4) 未实测：`--cli`、`--tui` 模式；`mcpdo`；`DANGEROUSLY_BIND_ALL_INTERFACES=true` 配 `ALLOWED_ORIGINS` / `MCP_INSPECTOR_ALLOWED_HOSTS`；Inspector 内的 OAuth 流程；webhook 接收器端点；真实浏览器 DNS 重绑定尝试；经 API 拉起 stdio 服务器。

**判定：clean (probed)。** 未提 issue。
