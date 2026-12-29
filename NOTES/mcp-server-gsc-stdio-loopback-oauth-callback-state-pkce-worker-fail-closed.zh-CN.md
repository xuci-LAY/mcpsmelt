# `mcp-server-gsc` 0.4.0：纯 stdio 的 Google Search Console server；唯一监听是 `auth login` 的 127.0.0.1 回环回调，由 48 位十六进制 state + PKCE 把门；另有一套 Cloudflare Worker 构建，OAuth 没配全就 fail closed（9,286/周）

**结论。** `mcp-server-gsc` 0.4.0 是 Google Search Console 的 MCP server（npm；MIT；2024-12-04 起 6 个版本，0.4.0 于 2026-11-24 发布；20 个文件，解包 127,933 B，tarball 36,296 B，sha256 `acb69fcf…`；bin `mcp-server-gsc` → `dist/index.js`，node >= 18；仓库 ahonn/mcp-server-gsc，298 star，无 SECURITY.md，open：issue #20 与 PR #21）。CLI 只有 stdio：没有 `--transport`、`--port` 或 `--host`，没配凭据时连上之前就退出 1。另有两个面：`mcp-server-gsc auth login` 在 `127.0.0.1:<临时端口>/oauth2callback` 开回环 OAuth 回调，带 48 位十六进制 `state`、PKCE S256、5 分钟超时、`600` 权限令牌文件，其余一律 404/400；以及单独部署的 Cloudflare Worker（`wrangler.toml` main 为 `src/remote.ts`）——OAuth client id/secret、`OAUTH_KV`、`ALLOWED_EMAILS` 没配全时 `/mcp` 回 500，配全后 `/mcp` 要 OAuthProvider 的 `gsc` scope bearer、每次调用重查 `ALLOWED_EMAILS`，并校验 Google ID token（iss、aud、exp、nonce、email_verified）。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c326/app`；伪造保存的令牌文件与 Desktop-app 客户端密钥 JSON 走 `auth login`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 无凭据 `node dist/index.js` | stderr “No credentials found…”，退出 1，无监听套接字 |
| B | stdio `initialize` / `tools/list` / `prompts/list`（假令牌，只读 scope） | serverInfo `mcp-server-gsc 0.4.0`，protocolVersion 2025-06-18，能力 tools+prompts；**15 个工具**（均 readOnlyHint/idempotentHint/openWorldHint true）；3 个 prompt；`resources/list` → -32601 |
| C | 同上但 `GSC_ALLOW_WRITE=true` + `webmasters` scope | **19 个工具**（15 + submit_sitemap、delete_sitemap、add_site、delete_site）；instructions 666 → 755 字符 |
| D | `auth login --client-secret fake.json` | stderr 打印 Google URL，含 48 位十六进制 `state`、`code_challenge_method=S256`、`redirect_uri=http://127.0.0.1:40957/oauth2callback`；`ss` → 仅 `127.0.0.1:40957` |
| E | 回调：`GET /`、`/oauth2callback?code=abc`、错 state、错 state + `Host: evil.example` + `Origin: https://evil.example`、`OPTIONS`、错 state 的 `POST`、`/oauth2callback/../` | 404；所有回调变体无论 Host/Origin/方法一律 **400 Invalid state**；路径穿越 404；任何响应都没有 `Access-Control-*` 头 |
| F | 正确 state 但不带 `code` | 400 “Login failed. Return to the terminal.”；登录 promise reject，进程退出，套接字关闭（`ss` 回到 19） |

**出处。**

- `dist/index.js:1-35`：唯一 bin，只用 `StdioServerTransport`；`auth` 子命令 → `runAuthCommand`；缺凭据 → `process.exit(1)`。
- `dist/oauth-login.js:50` `server.listen(0, '127.0.0.1', …)`；`:57` `state = randomBytes(24).toString('hex')`；`:64-89` 处理函数：pathname 必须为 `/oauth2callback` 否则 404，`state` 不等则 400（"Ignore forged requests"），缺 `code` → 400 并 reject；`:94` `redirect_uri` 为 `http://127.0.0.1:<port>/oauth2callback`；`:100-105` 带 `code_challenge` 与 `CodeChallengeMethod.S256`；`:91` 5 分钟计时器；`:31-43` `writePrivateJson` 目录 `0o700`、文件 `0o600`。
- `dist/remote-app.js:13-17` `isOAuthConfigured`（client id + secret + `OAUTH_KV` + 非空 `ALLOWED_EMAILS`）；`:110` 未配置时 `app.all('/mcp')` → 500 “OAuth is not configured”（fail closed）；`dist/remote.js:17-42` `OAuthProvider`（apiRoute `/mcp`、必需 scope `gsc`、access token 3600 秒、refresh 30 天）；`:223-227` `handleMcpRequest` 重查 `ALLOWED_EMAILS` → 403；`:42-70` `readGoogleIdentity`（iss ∈ {accounts.google.com, https://accounts.google.com}、aud、exp、nonce、email_verified）；`:28` 同意页字段走 `escapeHtml`。

**备注。**

- （1）判定 clean (probed)：CLI 没有任何 HTTP 传输；回环回调由 state 把门（48 hex = 192 位）并加 PKCE，错 state 在碰到任何东西之前就被拒；Worker 构建在 OAuth 配全前 fail closed。
- （2）观察项而非问题：回调处理函数不查 `Host` 与方法（靠 state 比较把门，外来 Host/Origin 照样 400）；Worker 的 `/mcp` CORS 未设 `CORS_ORIGIN` 时默认 `Access-Control-Allow-Origin: *`（非凭据模式，调用要页面读不到的 bearer）；`auth login` 把 `client_secret` 写进 0600 令牌文件（Google Desktop-app 客户端的文档形态）；Dockerfile 为 Smithery 生成的单阶段 `node dist/index.js`。
- （3）上游状态：MIT、298 star、2026-11-24 有推送、无 SECURITY.md，CHANGELOG 0.4.0 写明远程 `/mcp` 已收紧（“no longer allows unauthenticated access”）；无 finding，未提 issue。
- （4）未测：真实 Google OAuth 同意/换令牌、真实 Search Console API 调用、Cloudflare 上的 Worker 部署、写工具、Windows/macOS、Node 18–22、0.4.0 之后上游 `master`。

**判定：clean (probed)。** 默认 stdio 且不开监听；`auth login` 只绑 `127.0.0.1` 临时端口，靠 state + PKCE 把门，其余全 404/400；Worker 构建在 OAuth 未配全时 `/mcp` 回 500。

**证据。** `findings/mcp-server-gsc.transport.txt`；探针 `tmp/c326/stdio_probe.py`、`tmp/c326/stdio_probe_w.py`、`tmp/c326/probe.py`；输出 `tmp/c326/stdio_probe_out.txt`、`tmp/c326/probe_out.txt`、`tmp/c326/run/login.err`；包 `/tmp/c326/v/package/`；安装副本 `/tmp/c326/app/node_modules/mcp-server-gsc/`。