# `@upload-post/mcp` 0.48.0：Upload-Post 官方 MCP server 默认 stdio；可选 `--http` 主机绑全网卡，但每个请求都要 ApiKey/Bearer、密钥向线上校验、非白名单 Origin 一律 403、HMAC 会话 id 绑定密钥、失败鉴权限流 429（2,909/周）

**结论。** `@upload-post/mcp` 0.48.0 是 Upload-Post 官方社媒发布 MCP server（npm；MIT；2026-07-09 起 59 个版本，0.48.0 于 2026-12-27 发布；300 个文件，解包 2,170,274 B，tarball 507,325 B，sha256 `986d5ff0…`；bin `upload-post-mcp` → `dist/index.js`，node >= 20；仓库 Upload-Post/upload-post-mcp，25 star，无 SECURITY.md，维护者在 #66 里说已开启私下漏洞报告）。默认 stdio，服务端自带 `UPLOAD_POST_API_KEY`。`--http` 是显式 opt-in 的多租户 Streamable HTTP 主机：监听全网卡（`httpServer.listen(port)` 不传 host），`/mcp` 不带任何 CORS 头。每个 `/mcp` 请求都要 `Authorization: ApiKey <key>` 或 `Bearer <key>`；明文 key 首次会向 `${UPLOAD_POST_BASE_URL}/uploadposts/me` 校验并缓存，OAuth 的 `up_oauth_…` 令牌走线上 introspect，会话 id 必须配合开启它的那份凭据才能用（HMAC 签名 id、绑定密钥指纹，换 key → 404）。`Origin` 不在白名单（claude.ai、chatgpt.com、app.upload-post.com、任意端口的 localhost/127.0.0.1，外加 `OAUTH_EXTRA_ALLOWED_ORIGINS`）的请求直接 403 `origin_not_allowed`；同一来源 5 分钟内 20 次失败凭据后转 429 + `Retry-After`。观察项：不校验 Host 头、`--http` 没有 `--host` 选项且日志写 `0.0.0.0`、`/.well-known/glama.json` 公开。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c324/app`；127.0.0.1:7425 的桩对不含 `bad_` 的 key 回 `GET /uploadposts/me` 200 `{"ok":true}`、对其余回 401；`UPLOAD_POST_BASE_URL=http://127.0.0.1:7425 node dist/index.js --http --port 7424`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 启动 `--http --port 7424` | 日志 “streamable HTTP listening on http://0.0.0.0:7424/mcp (auth: ApiKey/Bearer header)”；`ss` → `*:7424`；警告未设 `UPLOAD_POST_MCP_SESSION_SECRET`（id 用进程内随机密钥签名） |
| B | `POST /mcp` initialize：无头 / `Basic` / 空 `Bearer` | **401** + `WWW-Authenticate: ApiKey realm="upload-post"`，正文 “Missing or malformed Authorization header…” |
| C | initialize 带 `Origin: https://evil.example`（无 key、桩合法 key）以及 `OPTIONS /mcp` | 每次都 **403** `{"error":"origin_not_allowed"}`，Origin 校验先于鉴权 |
| D | `Origin: http://localhost:3000` + 桩合法 `Bearer sk_probe_key_1` initialize | **200** SSE，protocolVersion 2025-06-18，`serverInfo upload-post 0.48.0`，`mcp-session-id: s1.…`（197 字符）；`tools/list` → **149 个工具** |
| E | 带会话 id 但无 Authorization / 换 key / 改签名 / 5000 字符垃圾 id；`DELETE` 无认证 | 401 / **404 Session not found** / 404 / 404 / 401 |
| F | `Host: evil.example:7424` + 合法 key + 会话 | 200（不校验 Host 头；观察项） |
| G | 坏 JSON / `text/plain` / 声明 11 MB 请求体 | 400 `Invalid JSON` / 415 Unsupported Media Type / **413** `Payload Too Large` |
| H | 重复用坏 key（`bad_…`，桩回 401） | 每条 → **401** `invalid_api_key`；第 11 次坏调用时 429 `too_many_failed_auth` + `Retry-After: 30`（此前约 10 次 401 仍在 300 秒窗口内）；封禁期间已通过校验的 key 仍 200；全部探针后进程存活 |
| I | `GET /healthz`、`/health`（回环）、`/`、`/.well-known/glama.json`、`/.well-known/oauth-protected-resource`、`POST /register` | 200 `{"ok":true}`；回环下 200 带会话计数；301 → upload-post.com/mcp；200（公开维护者邮箱）；404；404（四个 `OAUTH_*` 变量未设即关闭 OAuth） |
| J | 路径穿越、`PUT`/`PATCH /mcp`、无会话 `GET /mcp` | 404；401；401 |

**出处。**

- `dist/index.js:10-28`：`--http` 开关，`--port` / `UPLOAD_POST_MCP_PORT` 默认 8080；stdio 路径缺 `UPLOAD_POST_API_KEY` 退出 1。
- `dist/transport/http.js:847-849`：`httpServer.listen(opts.port, …)`（不传 host）及 `0.0.0.0` 日志；`/mcp` 不设任何 CORS 头（只有公开的 `/.well-known/openai-apps-challenge` 路径设 `Access-Control-Allow-Origin: *`）。
- `http.js:287-291` Origin 校验先于路由；`isOriginAllowed`（L1174-1210）：默认白名单 + 任意端口的 `localhost`/`127.0.0.1` + `OAUTH_EXTRA_ALLOWED_ORIGINS`；无 Origin 放行（浏览器必带）。
- `http.js:417-445, 519-534`：每个 `/mcp` 请求都要 `Authorization`，`REQUIRE_SESSION_AUTH` 默认 true，会话凭据必须解析出同一密钥指纹；`oauth/auth_resolver.js` 拆 `ApiKey|Bearer`；`transport/api_key_check.js` 调 `GET {baseUrl}/uploadposts/me`（`UPLOAD_POST_MCP_VALIDATE_API_KEYS=false` 可跳过）；`transport/auth_failure_limiter.js`：同一来源 300 秒 20 次 401 → 429（`UPLOAD_POST_MCP_AUTH_FAIL_*`）。
- `transport/session_token.js`：`s1.<payload>.<hmac>` 形式的 id；`verify` 先比签名长度再 `timingSafeEqual`；`keyMark` 把 id 绑到密钥。
- `http.js:437-447, 580-600`：请求体 10 MB 上限 → 413、10,000 个值上限、`initialize` 64 KB 上限；`http.js:807-822` 顶层 `try/catch` → 500；`process.on("unhandledRejection"/"uncaughtException")` 只记日志（L240-245）。

**备注。**

- （1）判定 clean (probed)：`--http` 需显式开启；未认证、畸形或外来 Origin 的请求永远到不了会话或工具，会话离开开启它的凭据就用不了；不存在 instantdb 那类未先比长度的 `timingSafeEqual` 崩溃面（先比长度、处理函数有 try/catch、进程级 rejection 兜底）。
- （2）观察项而非问题：没有 `--host` 选项，`--http` 总是绑 `0.0.0.0`（放在反代后面正是文档写明的部署形态）；不校验 Host 头（浏览器发起的 DNS 重绑定请求会带 `Origin` → 403；带合法 key 的非浏览器调用者本就是目标用户）；`/health` 只对未经代理的回环对端显示会话计数（带 `X-Forwarded-For`/`Forwarded` 时回落 `{ok:true}`）；`/healthz` 恒为 `{ok:true}`；`/.well-known/glama.json` 暴露维护者邮箱；`Origin: http://localhost:<任意端口>` 为本地开发有意放行；stdio 模式的 stdout/stderr 不属于本轮传输面检查。
- （3）上游状态：MIT、活跃（2026-12-27 有推送）、6 个 open issue、无 SECURITY.md 但已开启私下漏洞报告（维护者在 #66 说明并关闭）；没有可报项，未提 issue。
- （4）未测：真实 Upload-Post API key 校验（用桩替代 `/uploadposts/me`）、OAuth 2.1 面（未设 `OAUTH_*` 时 `/register`、`/authorize`、`/token` 均 404）、SSE `GET /mcp` 打开的流后续行为、对真实 API 的 tools/call、Windows/macOS、Node 20–22、0.48.0 之后上游 `main`。

**判定：clean (probed)。** 默认 stdio；opt-in 的 `--http` 虽绑全网卡，但每个请求都要经上游校验的 ApiKey/Bearer、外来 Origin 403、会话绑定密钥、失败鉴权 429 限流。

**证据。** `findings/upload-post-mcp.transport.txt`；探针 `tmp/c324/probe.py`、`tmp/c324/probe2.py`、`tmp/c324/probe3.py`；输出 `tmp/c324/probe_out.txt`、`tmp/c324/probe2_out.txt`、`tmp/c324/probe3_out.txt`；包 `/tmp/c324/v/pkg/package/`；安装副本 `/tmp/c324/app/node_modules/@upload-post/mcp/`。