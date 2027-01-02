# @postoria/mcp-server 1.6.0 — HTTP 模式默认监听所有网卡、默认关闭 Origin 白名单；畸形 JSON 返回带路径的 HTML 栈；X-Forwarded-Host 被反射

- 包：`@postoria/mcp-server` 1.6.0（npm），Postoria Public API 的 MCP 服务（社交发帖、媒体、分析、Social Inbox）
- 许可：MIT · ESM · `bin postoria-mcp-server -> dist/index.js`（650 B）· engines node >=20.0.0
- 仓库：https://github.com/postoria-app/postoria-mcp-server （公开，1 star，0 fork，main HEAD `6083fdd7`，pushed 2027-01-01T15:56:01Z，历史上 0 issue 0 PR）
- 安全策略：根目录有 `SECURITY.md`（“Do not open public issues for vulnerabilities. Email security concerns to the Postoria maintainers.”），GitHub 私有漏洞报告关闭，公开联系方式 `contact@postoria.io`（npm maintainer 与 commit author）。**私下报告草稿已写入 `autopilot/STATE.md` 待办；未开公开 issue。**
- 周下载（2026-12-25..31）：122（20/11/20/21/20/17/13）· 工具数：28（stdio）/ 27（HTTP，`upload_media_from_file` 仅在 stdio）
- Tarball：解包 309,687 B、88 个文件，sha256 `e304d0b54acaf7f9b6c2c20d687cadc1a29c4f8df589e0f874a6b13e5ddd3c35`，shasum `6ffdfb6d` 与 `dist.shasum` 一致
- 依赖：`express ^4.19.2`、`zod ^3.23.8`、`@modelcontextprotocol/sdk ^1.29.0`

## 结论：finding（low）

### 实测方式
只测已发布 tarball，Node v22.24.0；对 `node dist/index.js http`（或 `MCP_TRANSPORT=http`）用 Python 客户端发请求，`POSTORIA_API_BASE_URL` 指向本机 mock API 记录所有出站调用；stdio 用 9 行 JSON-RPC 驱动。

### 传输面（实测）
- stdio（默认）：`StdioServerTransport`；缺 `POSTORIA_API_KEY` 立即退出（stderr `POSTORIA_API_KEY is required for stdio mode.`，rc 1）；stdout 8/8 行均为 JSON-RPC，stderr 为空；28 个工具（13 个无 annotations，0 个 outputSchema）、1 个资源 `postoria://api-info`、1 个 prompt `postoria_create_social_post`。`upload_media_from_file` 按设计可读任意本地文件（如 `/etc/hostname` 作为 `note.png` 上传）。
- HTTP（参数 `http`/`streamable-http` 或 `MCP_TRANSPORT=http`）：Express + `StreamableHTTPServerTransport`，initialize 分配 UUID 会话；`/health`；可选 OAuth protected-resource metadata；`/mcp` 强制 Bearer（`pst_live_` 前缀直接透传给 Postoria API，其余走 `OAUTH_TOKEN_EXCHANGE_*` 换票）。

### 缺陷（均已复现）
1. **默认监听所有网卡**：`app.listen(port)`，`PORT || 3000`，没有 HOST 选项或环境变量。`ss -ltnpH` 显示 `*:38112`；经本机非回环地址 `169.254.120.183` 访问 `/health` 返回 200；stderr 打印 `Postoria MCP server listening on http://0.0.0.0:38112/mcp`。README 却写的是 “Local HTTP endpoint http://localhost:3000/mcp”。
2. **`ALLOWED_ORIGINS` 不设时 Origin 白名单等于关闭**（默认空；`.env.example` 写“留空用于本地开发”）。默认配置下带 `Origin: https://evil.example` 的 `POST /mcp`（已有会话）返回 200（tools/list）。MCP 规范要求 HTTP 服务校验 Origin 以防 DNS rebinding。设 `ALLOWED_ORIGINS=https://good.example` 后，恶意 Origin 得 403 `Origin is not allowed.`，合法 Origin 200。
3. **即使配置了白名单，`/health` 也绕过 Origin 检查**：`app.get('/health')` 注册在 Origin 中间件之前；`ALLOWED_ORIGINS=https://good.example` 时，`Origin: https://evil.example` 访问 `/health` 仍返回 200 `{"status":"ok"}`。
4. **畸形 JSON 返回带文件路径的 HTML 栈**：`express.json({limit:'2mb'})` 在所有路由之前；`POST /mcp` 发 `{bad json`（不带鉴权也会触发）返回 400 `text/html`，正文含 `SyntaxError ... at parse (<安装目录>/node_modules/body-parser/lib/types/json.js:96:19)` 与完整调用栈，stderr 同样打印栈；超过 2 MB 返回 413 HTML `PayloadTooLargeError` 带栈。JSON-RPC 客户端拿到的是 HTML 而不是 JSON-RPC 错误。
5. **`X-Forwarded-Host` 被信任并反射**：带 `X-Forwarded-Host: evil.example` 的未鉴权请求，401 的 `WWW-Authenticate` 变成 `Bearer resource_metadata="https://evil.example/.well-known/oauth-protected-resource/mcp"`；配置 `OAUTH_AUTHORIZATION_SERVER` 后，带该头访问 `/.well-known/oauth-protected-resource/mcp` 返回 `{"resource":"https://attacker.example/mcp",...}`。

### 观察项（不计入 finding）
- 用 `pst_live_fakeAAA` 建的会话可被另一个 Bearer `pst_live_otherUSER` 复用；mock 上游实际收到的是 `Authorization: Bearer pst_live_otherUSER`，即每次请求都用调用方自己的 token，但会话 id 未与创建它的凭据绑定。
- 任何以 `pst_live_` 开头的字符串都通过 MCP 层检查，真正校验在 Postoria API 一侧。
- `/mcp` 先鉴权再查会话（无 Bearer 401 + JSON-RPC `-32002` + `WWW-Authenticate`）；未知会话 404 `-32001`；无会话且非 initialize 400 `-32000`；`DELETE /mcp` 关闭会话（再调 404）。
- OPTIONS `/mcp` 返回 200 与 `Allow: POST,GET,HEAD,DELETE`，无 CORS 头（浏览器读不到跨域响应）。
- `MCP_PATH=mcp`（无前导斜杠）时 stderr 打印 `http://0.0.0.0:38114mcp` 且 `/mcp` 404；metadata 路径会补斜杠，路由不会。
- 28 个工具中 13 个无 annotations（含 `delete_post`、`publish_post_now`、`schedule_post`、`add_post_to_queue`、`upload_media_from_file`），0 个 outputSchema；`delete_post` 描述说会删除但没有 `destructiveHint`。
- 签名 URL 的 PUT 上传不带 `Content-Type` 头（stdio 路径实测）。

### 修复建议
- HTTP 默认只监听 `127.0.0.1`，提供 `HOST` 覆盖，并在 stderr 与 README 写明。
- `ALLOWED_ORIGINS` 为空时视为“带 Origin 头的请求一律拒绝”（或 HTTP 模式强制要求配置），并把 Origin 中间件放到 `/health` 与 metadata 路由之前。
- 增加 Express JSON 错误处理器：返回 JSON-RPC 错误，绝不输出 `err.stack` 或带路径的 `err.message`。
- 仅在未配置 `OAUTH_PROTECTED_RESOURCE_URL` / `MCP_PUBLIC_URL` 且显式开启 `TRUST_PROXY` 时才信任 `X-Forwarded-Host` / `X-Forwarded-Proto`。

### 证据
- `findings/postoria-app__postoria-mcp-server.transport.txt`
- `tmp/c498/proj/probe_http.py` → `tmp/c498/proj/probe_http.json`
- `tmp/c498/proj/probe_stdio.py` → `tmp/c498/proj/probe_stdio.json`
- 私下报告草稿：`tmp/c498_private_report.md`（发 contact@postoria.io，未发送）
