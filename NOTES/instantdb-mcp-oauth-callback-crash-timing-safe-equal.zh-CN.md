# `@instantdb/mcp` 1.0.67：自托管 HTTP OAuth 服务端被长度不对的 `state` 或 `clientToken` 一击打崩（13,709/周）

**结论。** `@instantdb/mcp` 1.0.67 是 InstantDB 的 MCP server（npm；Apache-2.0；2025-06-06 起 3,117 个版本，1.0.67 于 2026-08-31 发布；**13,709 次下载**（2026-12-22 至 12-28 一周），查询于 2026-12-30；解包 175,870 B，tarball 39,806 B，sha256 `b249c3c6…`；依赖 express `^4.18.2` → 4.22.3、`@modelcontextprotocol/sdk` `^1.17.2` → 1.32.3；bin `instant-mcp` → `dist/index.js`；仓库 instantdb/instant，10,591 star，包目录 `client/packages/mcp`，无 SECURITY.md）。默认 bin 走 stdio（`--token`/`INSTANT_ACCESS_TOKEN`）。设 `SERVER_TYPE=http` 时还会跑一个自托管 OAuth 2.1 代理（`/mcp` Streamable HTTP + 旧版 `/sse`，强制 bearer；OAuth 走动态客户端注册 + PKCE，转发到 Instant 平台 OAuth）。它的两个 OAuth 路由处理函数用 `crypto.timingSafeEqual` 比较攻击者可控字符串时**没先比长度**：长度不等就抛 `RangeError`，Express 4 不会接住被拒的 async 处理函数，Node 进程直接退出——一条无需任何凭据的请求就能打死服务。**已发布**的 1.0.67 还把 `client_name` 原样插进 `/oauth/start` 页面；`main` 已在 #2928（`e541bc76e1`，2026-09-26）修掉，但之后再没发过 npm 版本。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；包从 npm tarball 装到 `/tmp/c323/app`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | `SERVER_TYPE=http PORT=7391 SERVER_ORIGIN=http://localhost:7391 … node dist/index.js`，`ss -ltnpH` | `LISTEN 127.0.0.1:7391`（host 为 `localhost`；设 `IN_FLY` 才变 `0.0.0.0` 并 `trust proxy 2`）；无 CORS 中间件，无 Host/Origin 校验 |
| B | `POST /mcp` `initialize` 无鉴权；`Authorization: Bearer at_fake`；`GET /sse` 无鉴权 | 401 + `WWW-Authenticate: Bearer …`；401 `Token not found.`；401 |
| C | `POST /register`（DCR，无鉴权）`client_name: "<script>alert(document.domain)</script><img src=x onerror=alert(1)>"` | **201**，`client_id 28a42c69-…` |
| D | `GET /authorize?response_type=code&client_id=…&redirect_uri=http://localhost:9999/cb&code_challenge=…&code_challenge_method=S256&state=…` | 302 → `/oauth/start`，`Set-Cookie: __session=_imcp_…; Path=/oauth; HttpOnly; SameSite=Lax` |
| E | 带该 cookie `GET /oauth/start` | 200 HTML 的 `<title>` 与 `client-name` 里出现原样 `<script>…` 与 `<img … onerror=alert(1)>`（1.0.67；main 已转义） |
| F | `POST /oauth/redirect-from-start`（cookie，`clientToken=x`） | 无响应；日志 `RangeError: Input buffers must have the same byte length` at `oauthRedirectFromStart`（`dist/oauth-service-provider.js:516`，`ERR_CRYPTO_TIMING_SAFE_EQUAL_LENGTH`）→ **进程退出** |
| G | 新进程：`/register` → `/authorize` → `/oauth/start` → `GET /oauth/external-redirect?code=abc&state=x`（cookie） | 无响应；`RangeError … at oauthExternalRedirect`（`dist/oauth-service-provider.js:564`）→ **进程退出** |
| H | `OPTIONS /mcp` `Origin: https://evil.example`；`GET /` `Host: evil.example` | 200 `Allow: POST,GET,HEAD,DELETE`，无 `Access-Control-Allow-*`；200（不校验 Host，但 `/mcp` 要 bearer） |
| I | `POST /messages?sessionId=abc`（旧 SSE 端点，无 bearer） | 400 `No transport found for sessionId`（UUID 会话查找；没有活会话就够不着） |

环境里没有 Instant 应用，故用本地桩应答 `POST /admin/query` 与 `/admin/transact`（fetch 预载把 `api.instantdb.com` 转到本机）；两次崩溃都发生在 `@instantdb/mcp` 自己的路由处理函数里。测完已杀进程（`ss -ltnpH` 回到 19）。未测：真实 InstantDB 应用端到端、`IN_FLY=1` 部署、其它 Node 版本、Windows/macOS。

**出处（main 2026-12-30，`client/packages/mcp`）。**

- `src/oauth-service-provider.ts` L703-710 —— `if (!req.body.clientToken || !crypto.timingSafeEqual(Buffer.from(req.body.clientToken, 'utf-8'), Buffer.from(redirect.clientToken, 'utf-8')))`；L788-794 —— `state` 对 `redirect.state` 同样写法。
- L838-846、L863-869 —— `POST /oauth/redirect-from-start` 与 `GET /oauth/external-redirect` 是普通 `async` 处理函数，无 `try/catch`；`package.json` 写 `express ^4.18.2`（Express 4 → 未处理 rejection → Node 退出）。
- `/register` 与 `/authorize` 来自 SDK 的 `mcpAuthRouter`，按 OAuth 设计就是无鉴权的；攻击者用自己那条流程拿到的 cookie 即可，不需要受害者或任何凭据。
- `src/index.ts` L577-584 / L588 —— `PORT` 默认 3123，`host = IN_FLY ? '0.0.0.0' : 'localhost'`，`SERVER_TYPE === 'http'`。
- L492/L495 —— main 上已有 `escapeHtml(…)`（#2928，`e541bc76e1` 加入）；已发布 1.0.67 的 `dist/oauth-service-provider.js` L326-328 没有转义。

**备注。**

- (1) 判定：finding (medium)。其余鉴权面是干净的（`/mcp`、`/sse` 要 bearer，默认绑回环，无 CORS 头）——但 HTTP 模式本就是要放在反向代理后面，任何匿名访客都能反复把它打崩。与之前的进程崩溃类判定（medium）同级。
- (2) XSS 那一半 main 已修（#2928），没有单独上报；1.0.67（latest）仍有只是因为之后没发版。
- (3) 长度相等的错误令牌会干净地返回 400——只有长度不等才抛异常。refresh 响应还会返回负数 `expires_in`（`Math.floor((Date.now() - expiresAt) / 1000)`），上游已有 #2962，这里不重复报。
- (4) 上游：issue instantdb/instant#2967 于 2026-12-29T21:18:39Z 提交（open，公开；仓库无 SECURITY.md）。建议修法：`timingSafeEqual` 前先比长度（或先哈希），接住 async 处理函数的 rejection（或升 Express 5），并发布包含 #2928 的版本。

**判定：finding (medium)。** `@instantdb/mcp` 1.0.67 在 `SERVER_TYPE=http` 模式下，匿名调用者用一条 `state` 或 `clientToken` 长度不对的 OAuth 回调请求就能结束 Node 进程；已发布版本还带着 main 上已修的 `client_name` 未转义页面。

**证据。** `findings/instantdb-mcp.transport.txt`；探针 `tmp/c323_probe.py`、`tmp/c323_probe2.py`，输出 `tmp/c323_probe_D.txt`、`tmp/c323_probe_E_crash2.txt`；桩 `tmp/c323_mock_instant.mjs`、预载 `tmp/c323_preload.mjs`；渲染页面 `tmp/c323_oauth_start.html`；崩溃日志 `tmp/c323_server_after_crash1.log`、`tmp/c323_server_after_crash2.log`；上游源码 `tmp/c323_client_packages_mcp_src_oauth-service-provider.ts`、`tmp/c323_client_packages_mcp_src_index.ts`；issue `tmp/c323_issue_body.md`、`tmp/c323_issue_req.json`、`tmp/c323_issue_resp.json`。