# `@enterpret/zendesk-mcp-server` 0.5.0：OAuth 回调服务器绑定全网卡（`*:3000`）、不看 `state` 就收任何 `code`/`error`、错误页把查询串原样当 HTML 回显（1,492/周）

**结论。** `@enterpret/zendesk-mcp-server` 0.5.0（npm；MIT；查询于 2026-12-29，**2026-12-22 至 12-28 周下载 1,492**；9 个版本，首个 2026-06-01，最新 2026-12-04；tarball 61,729 B；6 个文件、解包 285,377 B；`bin zendesk-mcp-server -> dist/index.js`；repository 字段 `aavaz-ai/zendesk-mcp-server` 在 GitHub 返回 **404**）是 Zendesk Support 与 Help Center API 的 stdio MCP server。API token 或 `ZENDESK_OAUTH_BEARER` 模式下不开任何端口。默认的 OAuth 2.1 PKCE 模式下，第一次工具调用会启动临时的回调 HTTP server，监听 3000 端口时**没传 host 参数**（`listen(port)` → `ss`：`*:3000`，在授权流程挂起期间最长 5 分钟内可经主机非回环地址访问）。它打印的授权 URL **没有 `state` 参数**，回调处理只读 `code` 与 `error`/`error_description`，并把 `error_description`（以及上游错误正文）**未转义**地写进 `text/html` 响应——作为 `error_description` 传入的 `<img src=x onerror=…>` 和 `<script>…</script>` 原样回显。判定 finding (low)。

**实测（2026-12-29，vm linux，node v24.24.0，npm 11.21.3，无代理，`HOME=/tmp/c302/home`，包安装在 `/tmp/c302/app/package`）。**

| 检查 | 观察 |
|---|---|
| 包 | 0.5.0，发布于 2026-12-04T14:32:39Z（9 个版本，首个 2026-06-01）；MIT；tarball 61,729 B，sha256 `663b31d788063305112d66174506756a0ce355a4a5cfd26d37ec5adcf24e5d25`，shasum `b0ecbad7495530b855d2cca38e1a3fbee619d015`，6 文件，解包 285,377 B；依赖 `@modelcontextprotocol/sdk 1.29.0`、`cheerio 1.2.0`、`open 11.0.0`、`zod 4.4.3` 及 unified/rehype/remark 链；`engines node >=20`；README 自称 `@fruggr/zendesk-mcp-server` 的 fork，只多一个 `ZENDESK_OAUTH_BEARER` 模式 |
| npm 元数据 | 维护者 shwetankshrey、ishitamundhra、eternaltangent、amand33p_s（enterpret.com）；author 写着 Digital4Better `<hello@digital4better.com>`；repository `git+https://github.com/aavaz-ai/zendesk-mcp-server.git` → GitHub API 404；`aavaz-ai` 组织 24 个公开仓库里没有 `zendesk-mcp-server`；README 的 OAuth 配置要求 Redirect URL 填 `http://localhost:3000/callback` |
| 静态传输（`dist/index.js`，2,065 行） | MCP 侧只有 `StdioServerTransport`；全包里唯一的 `.listen(` 是 OAuth 回调（L109 `callbackServer.listen(config.callbackPort ?? DEFAULT_CALLBACK_PORT, …)`，没传 host，`DEFAULT_CALLBACK_PORT = 3e3`）；没有 `StreamableHTTPServerTransport`、`SSEServerTransport`、Express，也没有 `--transport`/`--port` 开关 |
| 静态 OAuth 流程 | PKCE S256（`randomBytes(32).base64url` verifier、sha256 challenge）；授权 URL 参数只有 `response_type`、`client_id`、`redirect_uri`、`scope=read write`、`code_challenge`、`code_challenge_method`——**没有 `state`**（全文件 grep `state` 只命中格式化辅助函数 `keepAsHtml` 一处）；处理函数只取查询串的 `code`、`error`、`error_description`，别的都不校验（无 state、无 Host、无 Origin）；5 分钟超时后关服务器 |
| 静态错误页 | `res.end(\`…<h1>Authentication failed</h1><p>${desc}</p>…\`)`（`desc = error_description ?? error`）与 `res.end(\`…<h1>Token exchange failed</h1><p>${err.message}</p>…\`)`——都是 `Content-Type: text/html`，不转义，无 CSP 头 |
| 无 subdomain | **rc 1**：`Fatal error: ZodError` … `ZENDESK_SUBDOMAIN is required`（stdout 空） |
| `--mode all` + API token（静态 Basic） | `initialize` 正常（`serverInfo @digital4better/zendesk-mcp-server 0.1.0`，协议 2025-06-18，caps `tools`）；`tools/list` **38 个工具，38 个全带注解**（26 个 `readOnlyHint`）；监听 0、socket fd 0；`ping` 正常 |
| OAuth 模式默认 namespace、不调用工具 | `tools/list` 3 个代理工具（`zendesk_tickets`、`zendesk_help_center`、`zendesk_users`），**无注解**；监听 0、socket fd 0 |
| `--mode single` + `ZENDESK_OAUTH_BEARER` | `tools/list` 1 个代理工具（`zendesk`），无注解；监听 0 |
| `--mode all --read-only` | `tools/list` **26 个工具**，全部 `readOnlyHint: true`，无写工具；监听 0 |
| OAuth 模式 `tools/call get_current_user` | 启动浏览器 OAuth；按 pid 查 `ss -ltnpH`：**`LISTEN 0 511 *:3000 *:*`**，1 个 socket fd；stderr 打印 `Opening browser for Zendesk authentication…` 和授权 URL |
| `GET http://127.0.0.1:3000/nope` | `404`，正文 `Not found`；服务器继续监听 |
| `GET http://<主机非回环IP>:3000/callback?error=err1&error_description=<img src=x onerror=alert(1)><script>alert(2)</script>` | **`400` `text/html`**，正文 `<html><body><h1>Authentication failed</h1><p><img src=x onerror=alert(1)><script>alert(2)</script></p></body></html>`——查询串原样成 HTML；**无** CSP / `X-Content-Type-Options` / CORS / `Set-Cookie` 头；监听关闭、授权 promise reject（一次性）；经非回环地址确实可达 |
| `GET /callback`（无 `code`） | `400` `Missing authorization code`，监听关闭 |
| `GET /callback?code=FAKECODE123&state=whatever` | 处理函数不管 `state`，直接把 code 发往 `https://mcpsmeltprobe.zendesk.com/oauth/tokens`（表单，带本会话真实 `code_verifier`）；上游回 403（Cloudflare 拦截页）→ **`500` `text/html`** 并把上游正文原样贴进页面；监听关闭 |
| 解析打印出的授权 URL | `https://<sub>.zendesk.com/oauth/authorizations/new`，参数 `response_type=code`、`client_id=<sub>_zendesk`、`redirect_uri=http://localhost:3000/callback`、`scope=read write`、`code_challenge=…`、`code_challenge_method=S256`——无 `state` |
| 收尾 | 子进程已退出/被杀；`ss` 回到 19；`:3000` 无残留 |

**出处。** `dist/index.js`（打包的 `src/auth/browser-oauth.ts`）：`callbackServer.listen(config.callbackPort ?? DEFAULT_CALLBACK_PORT, () => { … open(authUrl) … })`——Node 不传 host 时绑 `::`（双栈），而注册的 redirect URI 写的是 `http://localhost:3000/callback`。授权 URL 构造只列 6 个参数、无 `state`；回调查 `url.pathname !== "/callback"` 后只读 `code`、`error`、`error_description`。错误路径把 `desc` 与 `err.message` 直接插进 HTML 模板。

**备注。**（1）`--mode all` 的 38 个工具都有注解；默认 `namespace` 模式（3 个代理工具）和 `single` 模式（1 个代理工具）**完全没有 `annotations`**，依赖 `readOnlyHint` 的客户端看到的代理工具没有任何提示。（2）回调服务器是短时的（首个请求或 5 分钟后关闭），只在 OAuth 模式且工具需要 token 时存在；但它活着时对全网卡应答，这段时间内能访问 3000 端口的人可用 `?error=…` 打断登录、喂进一个 code（PKCE verifier 属于受害者会话，单拿 code 不一定换得到 token——我们没测 Zendesk 对此的处理）、或让反射页返回。（3）3000 端口上没有第三方 web 源，这里的反射 HTML 是临时监听器上的低危页面，不是存储型 XSS；未做浏览器驱动的利用测试。（4）npm 元数据里的仓库地址 404，没有公开 tracker：已写私下邮件草稿，未发。

**判定：finding (low)。** MCP 侧纯 stdio、PKCE S256、配置快速失败、`--mode all` 工具全带注解；OAuth 回调与 README 宣称的 `localhost` 重定向不符（绑全网卡）、无 `state`（任何人可打断/CSRF 窗口）、查询串与上游文本未转义直接当 HTML 回显。

**证据。** `findings/zendesk-mcp-server.transport.txt`；探针脚本 `tmp/c302_probe.py`、`tmp/c302_probe2.py`，输出 `tmp/c302_probe_out.txt`、`tmp/c302_probe2_out.txt`；邮件草稿 `tmp/c302_zendesk_mail_draft.txt`（未发）。