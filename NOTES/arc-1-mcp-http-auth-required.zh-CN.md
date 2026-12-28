# `arc-1` 1.13.2（SAP ABAP）：不开鉴权就拒绝启动 HTTP；唯一开放监听的口子是显式 `ARC1_ALLOW_HTTP_NO_AUTH=true`（周下载 4,966）

**结论。** `arc-1` 1.13.2 是面向 SAP ABAP 的 MCP 服务与 CLI（npm；2026-12-21..27 周下载 4,966；MIT；仓库 `arc-mcp/arc-1`，303 star、22 条 open issue，未 archived；4 个 bin，入口 `bin/arc1.js` 等；安装 192 包 / 101M）。默认传输是 stdio。设 `SAP_TRANSPORT=http-streamable` 后，**没有** `ARC1_API_KEYS`（按 profile 分权的 Bearer key）、`SAP_OIDC_ISSUER`/`SAP_OIDC_AUDIENCE` 或 `SAP_XSUAA_AUTH=true` 会直接抛错退出；想开无鉴权监听只能显式设 `ARC1_ALLOW_HTTP_NO_AUTH=true`（启动报错原文写明是 "local/dev-only unauthenticated HTTP"，启动日志打 `"auth":"NONE (open)"`）。带（假）viewer API key 时绑 `0.0.0.0:8861`（默认 `0.0.0.0:8080`，可用 `--http-addr 127.0.0.1:PORT` 收窄），带 helmet 响应头，`/mcp` 限流 600 次/分/IP（实测到 `RateLimit` 头），无 key 或错 key 访问 `/mcp`（含 OPTIONS 预检）一律 **401 + `WWW-Authenticate: Bearer error="invalid_token"`**；带正确 key 的 `initialize`/`tools/list` 返回 200，共 9 个按 profile 过滤的工具。CORS 默认关闭（`ARC1_ALLOWED_ORIGINS` 显式开启才做精确匹配 + credentials），未见到任何 `Access-Control-Allow-Origin` 头。`Host: evil.example` 与 `Origin: http://evil.example` 不被 403（返回 200）——它靠强制鉴权 + 默认无 CORS，而非 Host/Origin 校验。判定：**clean (probed)**，附加固建议。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME=/tmp/c259/home`，清代理变量，无 SAP 凭据，假 viewer key）。**

| 测试 | 观察 |
|---|---|
| 静态：`dist/server/config.js` L1107-1110 | `hasHttpAuth = apiKeys.length \|\| oidcIssuer \|\| xsuaaAuth`；`http-streamable && !hasHttpAuth && !allowHttpNoAuth` → throw |
| `SAP_TRANSPORT=http-streamable` 无鉴权 | 未监听即退出：`HTTP transport requires ARC-1 authentication. Set ARC1_API_KEYS, … For local/dev-only unauthenticated HTTP, set ARC1_ALLOW_HTTP_NO_AUTH=true explicitly.` |
| `ARC1_API_KEYS="<key>:viewer" ARC1_PORT=8861` | `ss`：`LISTEN 0.0.0.0:8861`；日志 `"addr":"0.0.0.0:8861"`、`"auth":"API keys (1 keys)"`；`Auth rate limiting {"perMinute":20,"mcpPerMinute":600,...,"/mcp"}` |
| `GET /health` | 200 `{"status":"ok","version":"1.13.2",...}` + helmet 头（CSP、HSTS、X-Frame-Options、X-Content-Type-Options） |
| `POST /mcp` `initialize` 不带 `Authorization` | 401 `WWW-Authenticate: Bearer error="invalid_token", error_description="Missing Authorization header"`；`RateLimit: limit=600, remaining=599` |
| `POST /mcp` `initialize` 带错 key | 401 `Token validation failed: not a valid XSUAA, OIDC, or API key token` |
| `OPTIONS /mcp`（Origin evil）无 key / `GET /mcp` 无 key | 均 401；`GET /` → 404 JSON 提示 |
| 带正确 key `POST /mcp` | 200 `text/event-stream`，`serverInfo {"name":"arc-1","version":"1.13.2"}`，协议 2025-03-26；`tools/list` → **9 个工具**（`SAPRead`、`SAPSearch`、`SAPNavigate`、`SAPLint`、`SAPDiagnose`、`SAPContext`、`SAPManage`、`SAPTransport`、`SAPGit`） |
| 正确 key + `Origin: http://evil.example` / `Host: evil.example` | 200、9 个工具、**无** `Access-Control-Allow-Origin`；不 403 |
| `ARC1_ALLOW_HTTP_NO_AUTH=true ARC1_PORT=8862` | 能起；日志 `"addr":"0.0.0.0:8862"`、`"auth":"NONE (open)"`；匿名 `initialize`/`tools/list` → 200、9 工具；`Host: evil.example`/`Origin: evil` → 200 且无 ACAO；`OPTIONS` → 405 |

**来源。** `dist/server/config.js`：默认 `httpAddr '0.0.0.0:8080'`（`--http-addr` / `ARC1_HTTP_ADDR`；`--port`/`ARC1_PORT` 只改端口保留 host），`transport` 默认 `stdio`，上述鉴权守卫，`allow-http-no-auth` 默认 false。`dist/server/http.js` 953 行：`applySecurityMiddleware()` = 无条件 `helmet()` + 可选客户端 IP 白名单 + 显式开启的精确 Origin `cors({credentials:true, methods:GET/POST/DELETE/OPTIONS, allowedHeaders:[Content-Type, Authorization, mcp-session-id, mcp-protocol-version, last-event-id]})`；`express.json({limit: ARC1_MAX_HTTP_REQUEST_BYTES})`（默认 4,194,304，上限 16,777,216）；`express-rate-limit` 挂 `/mcp` 派生 `max(authRateLimit*30, 600)` = 600/分/IP（OAuth 端点 20/分）；每个 `/mcp` POST 新建无状态 `StreamableHTTPServerTransport({ sessionIdGenerator: undefined })`（未启用 `enableDnsRebindingProtection`）；`const bindHost = host || '0.0.0.0'; app.listen(port, bindHost)`。另读：`dist/adt/oauth.js` 回环回调 `server.listen(port, '127.0.0.1')`；`dist/adt/abapgit.js` 拒绝 localhost/私网/链路本地 Git 远端；XSUAA OAuth 除回环外要求公网 HTTPS；`ARC1_UI=web` 要求 admin key/OIDC/XSUAA。README「Security & Admin Controls」写明 helmet 默认开、CORS 显式开启、客户端 IP 白名单、分层限流；「Authentication」列 API key / OIDC / OAuth / XSUAA / 每用户 SAP 身份。

**为什么是 clean (probed) 而不是 finding。** 对照账本已有的 low：`@roarkanalytics/sdk-mcp`、`@hostinger/mcp`、`cls-mcp-server` 都是拨一下 transport 开关就起一个无鉴权 HTTP 监听。这里只开 HTTP 开关不够——没有凭据进程直接抛错退出；逃逸口是第二个自解释的显式开关（`ARC1_ALLOW_HTTP_NO_AUTH=true`，报错原文称 "local/dev-only"），且启动日志会打 `"auth":"NONE (open)"`。默认鉴权形态下每条 `/mcp` 路由含预检都 401 + `WWW-Authenticate`，限流（600/分/IP）与 helmet 默认开，CORS 不开就无任何 ACAO，请求体上限 4 MB。这更接近 `@fangjunjie/ssh-mcp-server` / `agent-device`（clean，有护栏），而不是那些开放监听的 finding。

**加固建议（不是 finding）。** ① 默认绑 `0.0.0.0:8080`，启动日志写 `"addr":"0.0.0.0:8861"` 但没有警告；可用 `--http-addr 127.0.0.1:PORT` 收窄；显式无鉴权模式同样默认绑全网卡。② `Host` 与 `Origin` 从不 403（SDK 的 DNS 重绑定保护未开）：跨源读取只被“没有 CORS 头”挡住，带合法 key 的非浏览器调用方可任意设置 Host。在强制鉴权前提下属纵深防御缺项，不是敞开门。③ `ARC1_ALLOW_HTTP_NO_AUTH` 只出现在启动报错里，README 未提。④ 未实测：OIDC/XSUAA/OAuth 流程、客户端 IP 白名单（仅 BTP CF）、管理 UI、`tools/call` 出站、限流耗尽。

**上游。** 无需上报。仓库有 `SECURITY.md` 与 issue 模板；结论 clean。

**证据。** `findings/arc-1.transport.txt`；探针文件在 `/tmp/c259/`（临时）。