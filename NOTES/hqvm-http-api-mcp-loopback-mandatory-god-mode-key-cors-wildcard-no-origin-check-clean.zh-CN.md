# `@profullstack/hqvm` 0.1.7：`hqvm serve` 默认只绑回环（127.0.0.1:7780），所有 /api/v1 路由、POST /mcp 和 VNC websocket 都强制要 God Mode key；CORS 通配是为托管 PWA 故意放开，除 key 外不校验 Origin/Host—— clean（291/周）

**结论依据.** `@profullstack/hqvm` 0.1.7 是 QEMU 虚拟机管理器，带 CLI、TUI、stdio MCP 和 `hqvm serve` 一个 HTTP 进程：JSON API（`/api/v1`）、PWA、noVNC websocket 桥和 `/mcp` 上的无状态 Streamable HTTP MCP 端点（npm；MIT；2026-12-15 起 9 个版本，0.1.7 于 2026-12-27 发布；54 个文件、解包 362,824 B，shasum `57115a8e…`；bin `hqvm` → `dist/cli.js`，Node ≥ 20；依赖 hono ^4.6.14、@hono/node-server ^1.13.7、@modelcontextprotocol/sdk ^1.12.0、ws ^8.18.0、zod ^3.24.1、@novnc/novnc 1.7.0、@profullstack/hqtui/css/charts；仓库 profullstack/hqvm 公开、MIT、2 star、0 open issue、无 SECURITY.md，`.github` 只有 workflows）。`hqvm serve` 默认 `127.0.0.1:7780`；48 位十六进制 key 来自 `HQVM_KEY` 或 `~/.config/hqvm/key`（0600），用 `timingSafeEqual` 比较，每条 `/api/v1/*` 路由、`POST /mcp` 和 VNC websocket 升级都要它（或 60 秒一次性 ticket）。`/api/*` 与 `/mcp` 发 `Access-Control-Allow-Origin: *`，除 `/api/auth/coinpay/start` 外没有任何 Host/Origin 校验；在 key 强制的前提下，无 key 可达的只有 `GET /api/health` 与 `GET /api/auth/status`。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；registry tarball 装到 `/tmp/c337/app`，`--ignore-scripts`；`HQVM_KEY=<测试 key> node dist/cli.js serve -p 39780 -H 127.0.0.1`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 启动 `serve -p 39780 -H 127.0.0.1` | 横幅 `hqvm 0.1.6 listening on http://127.0.0.1:39780`（PWA/API/MCP 三行都打印 key）；`ss` → **只有 `127.0.0.1:39780`** |
| B | `GET /api/health`（无 key，带/不带 `Origin: http://evil.example`） | **200** `{"ok":true,"name":"hqvm","version":"0.1.6"}`，`Access-Control-Allow-Origin: *` |
| C | `GET /api/v1/vms` 无 key / `bearer <key>` / 错 key / `<key>x` / `?key=wrong` / `?key=` | 一律 **401**，ACAO `*` |
| D | `GET /api/v1/vms?key=<key>` | **200** `[]`（接受查询串里的 key） |
| E | `GET /api/v1/vms` Bearer key + `Origin: http://evil.example`（以及 + `Host: evil.example`） | **200** `[]`、ACAO `*` —— Origin/Host 不校验 |
| F | `OPTIONS /api/v1/vms` Origin evil（`DELETE`、`authorization,content-type`） | **204**，ACAO `*`，allow-methods `GET,POST,PATCH,DELETE,OPTIONS`，allow-headers `authorization,content-type` |
| G | `POST /api/v1/rpc {"op":"host"}` 无 key / 带 key；`GET /api/v1/host`、`/api/v1/ops` | 无 key **401**；带 key **200**（`{"result":{hostname,kvm:false,accel:"tcg",…}}`、ops 列表） |
| H | `GET /api/auth/status` Origin evil | **200** `{"coinpay":{"available":true,"owner":null},"w3bs":null}` + ACAO `*`（无 key） |
| I | `GET /api/auth/coinpay/start`（Host `127.0.0.1:39780`）/ `Host: evil.example` | **302** 到 `https://coinpayportal.com/api/oauth/authorize?...redirect_uri=http%3A%2F%2F127.0.0.1%3A39780%2Fcallback...code_challenge_method=S256` / **400** 仅回环提示 |
| J | `GET /callback` 无 state、`?state=abc&code=x` | **302** 到 `/#signin_error=…expired…` |
| K | `OPTIONS /mcp` Origin evil | **204**，ACAO `*`，allow-headers `authorization, content-type, mcp-session-id, mcp-protocol-version` |
| L | `POST /mcp` initialize 无 key / 错 key | **401**，`WWW-Authenticate: Bearer`，`{"error":"unauthorized"}` |
| M | `POST /mcp` initialize Bearer key / `?key=` + Origin evil / Bearer + Origin evil / Bearer + `Host: evil.example` | **200** `text/event-stream`（`protocolVersion 2025-06-18`、`serverInfo hqvm 0.1.6`）；`tools/list` → **36 个工具** |
| N | `POST /mcp` 只给 Accept json / 无 Accept / `Content-Type: text/plain` / 坏 JSON | **406** / **406** / **415** / **400** `-32700` |
| O | `GET`、`PUT`、`DELETE /mcp` 带 key | **405** "Method not allowed." |
| P | WS `/api/v1/vms/x/vnc` 无 key / 坏 ticket / 其他路径；`?key=<key>` | **401** / **401** / **401**；key 通过后 **409**（无此 VM） |
| Q | `/..%2f..%2fetc%2fpasswd`、`/%2e%2e/%2e%2e/etc/passwd`、`/vendor/novnc/..%2f..%2fpackage.json`、`/vendor/hqvm/package.json` | 200 index.html（SPA 回退）/ 400 / 404 / 404 —— 无穿越 |
| R | `POST /api/v1/vms/x/__proto__ {}` 带 key；未知 GET 路径 | **500** `Cannot read properties of undefined (reading 'shape')`；未知 GET → index.html 200 |

**源码位置.**

- `dist/server.js:57` `hostName = o.host || process.env.HQVM_HOST || '127.0.0.1'`；`dist/cli.js:240-246` 默认端口 7780、`-H` 选项、打印 key 的横幅，以及 `0.0.0.0|::` 时的警告 "The key is God Mode: put TLS in front of it before exposing it to the internet."；`README.md:166-168, 180-183` 写明 `hqvm serve` 监听 `127.0.0.1:7780`、key 为全权限；`README.md:136-138` 写明托管应用 `https://hqvm.pwa.pit.world/app/` "can talk to your server"（CORS 放开的原因）。
- `dist/server.js:22-33`：`serverKey()` = `HQVM_KEY` 或生成 `hqvm_` + `randomBytes(24)` 存 `~/.config/hqvm/key`（0600）；`same()` = 长度检查 + `crypto.timingSafeEqual`。
- `dist/server.js:65`：`app.use('/api/*', cors({origin:'*', allowHeaders:['authorization','content-type'], allowMethods:['GET','POST','PATCH','DELETE','OPTIONS'], maxAge:86400}))`。
- `dist/server.js:71` `/api/health`；`:76-92` `loopback` 正则 + `/api/auth/status` + `/api/auth/coinpay/start`（Host 校验）；`:94-107` `/callback`（`pending` 里的 state、600 秒过期、PKCE 见 `connect.js:31-50`、按 `sub` 认 owner、重定向 `/#key=<key>`，web 端会把它从 URL 抹掉，`web/app.js:127-132`）。
- `dist/server.js:110-116`：`/api/v1/*` 中间件——`authorization` 的 `'Bearer '` 前缀或 `c.req.query('key')`，否则 401；`:143` `ops[action].schema.shape` 无守卫；`:159` `app.route('/api/v1', v1)`；`:160-171` `/vendor/:pkg/*`（只映射 3 个已知包）和 SPA 回退 `app.get('*')`。
- `dist/server.js:173-206`：`/mcp` 分支——鉴权前就设 `access-control-allow-origin: *` 与 allow-headers，`OPTIONS` → 204，Bearer 或 `?key=` 不匹配 → 401，非 POST → 405，请求体无大小上限，`new StreamableHTTPServerTransport({sessionIdGenerator: undefined})`（未传 `enableDnsRebindingProtection`、未传 `allowedOrigins`），异常 → 400 `-32700`。
- `dist/server.js:211-237`：upgrade 处理器——路径须匹配 `/api/v1/vms/:name/vnc`，接受 `?key=` 或绑定 VM 名的 60 秒一次性 ticket（`tickets` 在 `:146-152` 写入），否则 401，VM socket 缺失 → 409。
- `dist/version.js:1` `VERSION = '0.1.6'` 而 `package.json` 是 `0.1.7` → 横幅、`/api/health` 与 host facts 都报 `0.1.6`。

**说明.**

- (1) 判 clean 而非 finding：默认只绑回环，每条 `/api/v1` 路由、`POST /mcp` 与 VNC websocket 都强制要求定时安全的 48 位十六进制 key；`-H 0.0.0.0` 会打印 God-Mode/TLS 警告。通配 CORS 是故意的（托管 PWA 与手机 App 要跨源访问本机服务）；在 key 强制下，跨源页面只能读到 `/api/health`（名称/版本）和 `/api/auth/status`（CoinPay owner 显示名、w3bs 状态），其余即使带 `Origin: evil` / `Host: evil` 也是 401。
- (2) 观察项（非 finding）：`/api/v1` 与 `/mcp` 没有任何 Origin/Host 校验（MCP 指南要求校验 Origin；登录后 `/api/auth/status` 会把 owner 显示名泄露给任意访问的网页）；key 也接受 `?key=` 查询串并打印在 CLI 横幅与 `/#key=` 重定向里；`0.1.7` 报 `0.1.6`；`POST /api/v1/vms/x/__proto__` → 500 TypeError；`/mcp` 仅 POST（GET/PUT/DELETE 405）；未知 GET 路径返回 `index.html` 200（SPA 回退）；`/api/v1/vms?key=` 这类 key 可能落进浏览器历史/日志。
- (3) 未测：真实 CoinPay 登录与 owner 匹配、完整 VM 生命周期（本机没装 QEMU）、经 ticket 的 noVNC RFB 流、`-H 0.0.0.0`、Windows/macOS、Electron/Expo 应用、恰好 Node 20/22。
- (4) 未向上游报告：没有缺陷，仓库无 SECURITY.md、无 issue 模板。

**判定：clean (probed).** `hqvm serve` 默认只绑 `127.0.0.1:7780`，所有 `/api/v1/*` 路由、`POST /mcp` 和 VNC 升级在没有 key（或 60 秒一次性 ticket）时一律 401 关闭；CORS `*` 与不校验 Origin/Host 是托管 PWA/手机 App 设计的副产物，除 `/api/health` 与 `/api/auth/status` 外不存在无 key 路径。

**证据.** `findings/hqvm.transport.txt`；探针 `tmp/c337/probe.py`，输出 `tmp/c337/probe_out.txt`，服务日志 `tmp/c337/srv.out`、`tmp/c337/srv.err`；安装副本 `/tmp/c337/app/node_modules/@profullstack/hqvm/`；registry 元数据 `tmp/c337_npm.json`；GitHub `tmp/c337_gh_repo.json`、`tmp/c337_gh_root.json`。
