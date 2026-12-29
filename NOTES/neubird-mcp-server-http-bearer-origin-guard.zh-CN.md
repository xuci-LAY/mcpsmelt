# `@neubirdai/mcp-server-neubird` 7.0.0：stdio 二进制 fail-closed，HTTP 入口强制 OAuth bearer + Origin 白名单，零匿名访问（1,508/周）

**结论。** `@neubirdai/mcp-server-neubird` 7.0.0（npm；MIT；2026-12-21 至 12-27 一周 **1,508 次下载**，2026-12-29 查询；仓库地址 `neubirdai/mcp-server-neubird` 返回 404——私有，组织 `neubirdai` 存在）是 NeuBird AI SRE / 事件调查平台的 MCP server。它的 npm 二进制（`build/index.js`，bin `mcp-server-neubird` 与 `hawkeye-mcp-server`）只走 stdio，未配置 NeuBird 凭据时直接退出码 1。包内另带一个 Kubernetes 部署用的 HTTP 入口（`build/server.js`，未挂到任何 bin；需要 `NEUBIRD_BASE_URL`，除 central `{deployment}` 模式外还需数据库）。实测在 7341 端口监听 `*:7341`，但所有匿名访问被拒：`POST /mcp` 无 `Authorization` → 401 并带 RFC 9728 `WWW-Authenticate` 挑战；`Origin: https://evil.example` 或 `Origin: null` → 403；伪造 bearer → 401；未知 session id 配伪造 bearer → 401。Clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，代理已 unset，`HOME=/tmp/c288/home`，cwd `/tmp/c288/wd`）。**

| 检查 | 观察 |
|---|---|
| 包 | 解包 236 个文件 / 4,862,099 B；最新 7.0.0 发布于 2026-11-22T03:08:00Z（首个 0.1 为 2026-04-21，共 11 个版本）；bin `hawkeye-mcp-server`、`mcp-server-neubird` → `build/index.js`；engines node >=22.0.0；依赖 `@modelcontextprotocol/sdk ^1.24.0`、`express ^5.2.1`、`cors ^2.8.5`、`pg ^8.16.3`、`zod ^4.6.7`、`axios ^1.20.0`、`dotenv ^16.4.5`；tarball sha256 `e64e9c86…a020ab`，shasum `b051a196…` |
| 仓库 / 披露 | `GET /repos/neubirdai/mcp-server-neubird` → 404（组织 `neubirdai` 返回 200）；读不到 SECURITY.md；README 指向 docs.neubird.ai 与 `support@neubird.ai`；README 记录了 HTTP 传输环境变量（`TRANSPORT_MODE`、`HTTP_PORT`、`MCP_ALLOWED_HOSTS`、`MCP_ALLOWED_ORIGINS`、OAuth issuer），并写明 HTTP/SSE 传输只接受 OAuth bearer token |
| 静态 bin（`build/index.js` 115 行） | 只有 `StdioServerTransport`；无 `.listen(`、无端口/传输参数；`stdin` `close` → 正常退出；没有 `NEUBIRD_EMAIL`+`NEUBIRD_PASSWORD`、`NEUBIRD_BEARER_TOKEN` 或 `~/.config/neubird/neubird.json` 时拒绝启动 |
| 静态 HTTP 入口（`build/server.js` 633 行） | `app.use(cors())`（所有响应 ACAO `*`）；`/mcp`（`app.all`）① `originAllowed(req.headers.origin)` → 403 `Forbidden: Origin not allowed`，除非不带 Origin、在 `MCP_ALLOWED_ORIGINS` 中、或是 `localhost`/`127.0.0.1`/`[::1]` 上的 `http(s)` URL（任意端口）② `extractAuthInfo(headers)` → 401 并在设置 `OAUTH_ISSUER` 或开启 Raven SSO 时附 `WWW-Authenticate: Bearer resource_metadata=…` ③ 已有 `mcp-session-id` 要求同一 bearer/用户/部署，未知 id 配有效 bearer → 404 ④ 新会话必须先经 `createUserServices` 向 NeuBird 验证 bearer；`GET /sse` → 307 到 `/mcp`；`/health`、`/ready` 是不鉴权的状态 JSON；`app.listen(config.port)` 不带 host；`externalBaseUrl()` 在设置了 `NEUBIRD_UI_URL`/`MCP_ALLOWED_HOSTS` 时把对外公布的 host 固定下来 |
| fail-closed：无配置 | `node build/index.js`（无凭据）→ 退出码 1 `Missing NeuBird credentials…`；`node build/server.js`（无 env）→ 退出码 1 `NEUBIRD_BASE_URL environment variable is required…`；cwd 与 `HOME` 均未写文件 |
| HTTP 运行（central 模式，内存状态） | env `NEUBIRD_BASE_URL=https://{deployment}.app.neubird.ai/api`、`NEUBIRD_AUTH_URL`/`OAUTH_ISSUER` 设为无效占位、`AUTH0_MCP_AUDIENCE`、`NEUBIRD_SSO_OAUTH=false`、`HTTP_PORT=7341`；`ss` 显示 `LISTEN *:7341`；`GET /health` 与 `GET /ready` 在回环与 VM 非回环 IPv4 上均 200（`{"status":"healthy","database":"none"}`） |
| `POST /mcp` initialize，无 Origin 无鉴权 | 401 `{"error":"Authentication required"}` + `WWW-Authenticate: Bearer resource_metadata="http://127.0.0.1:7341/.well-known/oauth-protected-resource/mcp"` |
| `POST /mcp` 带 Origin | `https://evil.example` → **403** `Forbidden: Origin not allowed`；`null` → **403**；`http://localhost:9999`（无鉴权）→ 401 |
| `POST /mcp` 带 `Authorization: Bearer not.a.jwt` | 401 `Authentication failed: This server accepts only tokens from its own MCP sign-in.`；配未知 `mcp-session-id` 同样 401 |
| `POST /mcp` 带 `Host: evil.example:7341`，无鉴权 | 401（挑战 URL 回显了该 Host——只是对外公布的元数据，未泄露任何数据或会话） |
| `OPTIONS /mcp` 来自 `https://evil.example` 的预检 | 204 + `Access-Control-Allow-Origin: *`（cors() 默认），不带凭据；真正的 `POST` 仍 403 |
| `GET /.well-known/oauth-protected-resource/mcp` | 200 元数据 JSON（`resource`、`authorization_servers`、`scopes_supported`、`bearer_methods_supported: ["header"]`） |
| `GET /sse`、`DELETE /mcp`（无鉴权） | 307 → `/mcp`；401 |
| 关闭 | SIGTERM → `HTTP server closed`，退出码 0；`ss` 中 7341 行数归 0，回到基线 19；cwd 与 `HOME` 未写文件 |

**备注。**
- 未实测工具列表：工具 schema 需要 NeuBird 账号与可达的 NeuBird API；源码（`build/tools/index.js` 2,609 行）定义 **62** 个带可配置前缀的工具定义（`<prefix>_list_projects` 等）。探针未调用任何工具。
- central 模式未设 `CONFIGDB_URI` 时每用户状态存内存（服务会打警告）；per-deployment 模式需要 Postgres——两者都不改变上面的鉴权结果。
- 所有响应带 `Access-Control-Allow-Origin: *` 对这个 API 无害：`/mcp` 只用 `Authorization: Bearer` 头鉴权、从不用 cookie，而且非本机浏览器 Origin 在鉴权之前就被拒。`/health` 和 `/ready` 是无鉴权的纯状态 JSON，属 Kubernetes 探针常规做法。
- `GET /.well-known/oauth-protected-resource/mcp` 按设计不鉴权（RFC 9728 客户端发现）；未设 `NEUBIRD_UI_URL`/`MCP_ALLOWED_HOSTS`（本地开发服务器）时它会回显请求的 `Host`，不涉及任何凭据移动。
- 无须上报上游：`probes.py` 没有检查项触发，且仓库私有（404），也就没有公开 issue 页脚或 SECURITY.md 可读。
- Clean (probed) 是 mcpsmelt 口径：`probes.py` 没有检查项触发；不代表安全认证。

**证据。** `findings/neubird-mcp-server.transport.txt`；tarball 解包在 `/tmp/c288/_neubird/package`，安装在 `/tmp/c288/inst`；探针脚本 `/tmp/c288/probe.sh`，输出 `/tmp/c288/failclosed.txt`、`/tmp/c288/http.log`、`/tmp/c288/probe_out.txt`；副本在 `tmp/c288_*`（`tmp/c288_repo.json` 404、`tmp/c288_failclosed.txt`、`tmp/c288_probe.sh`）。