# `@zuwiki/mcp` 0.4.2：可选 `--http` 模式监听 127.0.0.1:3333，每个 `/mcp` 请求都要求 Bearer 令牌（原样转发给 Zuwiki API 验证），无 Host/Origin 校验、无 CORS 头 —— clean（已探针，1,074/周）

**结论。** `@zuwiki/mcp` 0.4.2 是 Zuwiki 的文档 / 内部知识库 MCP server（npm；MIT；2026-05-19 起 6 个版本，0.4.2 于 2026-09-25 发布；69 个文件、解包 183,044 B，shasum `44cd901b…`；bin `zuwiki-mcp` → `dist/cli.js`，Node ≥ 20；依赖 `@modelcontextprotocol/sdk ^1.30.1`、`open ^10.2.0`、`zod ^3.25.76`；registry 元数据无 `repository`/`bugs` 字段，主页 https://zuwiki.com；GitHub 搜索 `zuwiki` 仓库为 0，没有公开 tracker，也没有 SECURITY.md）。默认走 stdio，用 OAuth 2.1（Authorization Code Flow + PKCE `S256` + RFC 7591 动态客户端注册；令牌存 `0600`）登录。`--http` 是 README 明确记录的可选 Streamable HTTP 模式：默认绑 `127.0.0.1:3333`，路径 `/mcp`，除公开的 RFC 9728 元数据 `/.well-known/oauth-protected-resource/mcp` 外，每个请求都必须带 `Authorization: Bearer <token>`（否则 401 + `WWW-Authenticate`）。Bearer 字符串只在本地做格式检查，随后原样转发给 Zuwiki API；伪造令牌在 `tools/call` 时被上游 401 拒绝，`tools/list` 用任意非空令牌即可拿到 31 个工具名。没有 Host/Origin 校验，也没有任何 CORS 头（预检 `OPTIONS /mcp` → 401），但回环默认值加强制 Bearer 挡住了跨站页面和 DNS 重绑定页面。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已取消代理；包从 npm registry tarball 安装到 `/tmp/c333/zw`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `node dist/cli.js --http --port 39471` | stderr `Zuwiki MCP HTTP server listening on http://127.0.0.1:39471/mcp`；`ss` → 仅 **`127.0.0.1:39471`** |
| B | `GET /.well-known/oauth-protected-resource/mcp`（无凭据） | **200** JSON `{resource, authorization_servers:["https://zuwiki.com"], scopes_supported:["wiki:read","wiki:write","offline_access"], bearer_methods_supported:["header"]}`，`cache-control: public, max-age=300` |
| C | `POST /mcp` initialize，无 `Authorization`（以及 `Bearer` 为空） | **401**，`WWW-Authenticate: Bearer resource_metadata="http://127.0.0.1:39471/.well-known/oauth-protected-resource/mcp"`，JSON `{"error":"unauthorized",…}` |
| D | `OPTIONS /mcp`，`Origin: http://evil.example`、`Access-Control-Request-Method: POST` | **401**，无 `Access-Control-*` 头 |
| E | `POST /mcp` initialize，`Authorization: Bearer fake-token-probe` | **200** `text/event-stream`，`mcp-session-id`（UUID），`serverInfo` `zuwiki-mcp` `0.1.0`，`protocolVersion` `2025-06-18` |
| F | `notifications/initialized`，再 `tools/list`（同一伪造 Bearer + session） | **202**，随后 **200** SSE → **31 个工具**（`zuwiki_list_organizations`、`zuwiki_set_active_organization`、`zuwiki_get_active_organization`、`zuwiki_list_wikis`、`zuwiki_list_all_wikis`、`zuwiki_get_wiki`、`zuwiki_get_wiki_editor`、`zuwiki_list_subwikis`、`zuwiki_create_subwiki`、`zuwiki_update_subwiki`、`zuwiki_delete_subwiki`、`zuwiki_search`、`zuwiki_create_wiki`、`zuwiki_update_wiki`、`zuwiki_delete_wiki`、`zuwiki_create_category`、`zuwiki_rename_category`、`zuwiki_delete_category`、`zuwiki_create_page`、`zuwiki_rename_page`、`zuwiki_delete_page`、`zuwiki_get_page_content`、`zuwiki_update_page_content`、`zuwiki_get_page_settings`、`zuwiki_update_page_settings`、`zuwiki_set_page_status`、`zuwiki_get_page_history`、`zuwiki_restore_page_history`、`zuwiki_move_page`、`zuwiki_reorder_items`、`zuwiki_apply_editor_order`） |
| G | `tools/call` `zuwiki_list_organizations {}`（伪造 Bearer + session） | **200** SSE，结果 `isError:true`：`"Authentication failed and refresh is not possible: No token source configured."` —— 伪造令牌确实被转发到 Zuwiki API（收到 401），是上游 API 在拒绝 |
| H | initialize 带 `Host: evil.example:39471` + `Origin: http://evil.example:39471`（以及仅 Host），伪造 Bearer | **200** SSE + session id —— 无 Host/Origin 校验 |
| I | `GET /other` | 404 `{"error":"not_found"}` |

**来源。**

- `dist/cli.js:7-9`：`http: false`、`host: process.env.ZUWIKI_HTTP_HOST ?? "127.0.0.1"`、`port: parseIntEnv(process.env.ZUWIKI_HTTP_PORT, 3333)`；`:23-33` 参数 `--http`、`--host`、`--port`、`--path`（默认 `/mcp`）、`--public-url`；`:93-98` 帮助文本（"--host <host>  HTTP host (default: 127.0.0.1)"）。
- `dist/transports/http.js:13-17` 元数据路径免鉴权；`:19-23` 其它路径 404；`:25-29` 先 `parseAuthInfo(req)`，失败即 `sendUnauthorized`（401）；`:112-126` `parseAuthInfo` 用 `/^bearer\s+(.+)$/i` 取任意非空 token（`clientId: ""`、`scopes: []`）；`:128-138` 401 带 `WWW-Authenticate: Bearer resource_metadata="…"`；`:78` `server.listen(opts.port, opts.host)`；`:85-108` `createSession` 新建 `StreamableHTTPServerTransport({ sessionIdGenerator: () => randomUUID(), onsessioninitialized })`，未传 `enableDnsRebindingProtection` / `allowedHosts` / `allowedOrigins`，`buildServer({...})` 也未传 `perRequestToken`；`:154-169` `resolvePublicOrigin` 读 `X-Forwarded-Host`/`req.headers.host` 仅用于拼元数据 URL。整个文件没有 Host 或 Origin 校验。
- `dist/server.js:24-46`：`getAccessToken()` 依次取 `opts.perRequestToken`、`extra.authInfo?.token`（即 `http.js:30` 写入的 `req.auth`），都没有就抛 `No token source configured.`；HTTP 模式下 `invalidateAndRefreshToken()` 无法刷新。`dist/api/http.js:35-48`：用该 token 发请求，首次 401 调 `invalidateAndRefreshToken()`，失败则抛 `ApiError("Authentication failed and refresh is not possible: …", 401)`。
- `dist/auth/flow.js`（stdio OAuth 登录）：`:8-15` PKCE 对 + 随机 `state`；`:26-29` 回调 `state` 不符 → `"OAuth state does not match, possible CSRF attempt."`；`:50-52` `code_challenge_method=S256`；`:62-93` 回调服务只响应 `/callback`，且必须同时有 `code` 和 `state`；`:93` `redirect_uri = http://127.0.0.1:<端口>/callback`；`:113` `server.listen(port, "127.0.0.1")`。
- `README.md`（0.4.2）：L99 OAuth 2.1 + PKCE + RFC 7591，令牌 `0600` 存储；L137-141 `--host`/`--port` 默认 `127.0.0.1`/`3333`；L176-182 "HTTP mode"："Every client must send its own bearer token via the Authorization header on every request. The server forwards that token as is when talking to the Zuwiki API and never persists it."；L192-197 "Security"：令牌 0600，HTTP 模式只转发不持久化。

**说明。**

- （1）clean，不是 finding：HTTP 监听是可选模式，默认回环（`127.0.0.1:3333`），README 写明每个客户端自带 Bearer，所有 `/mcp` 请求都要 `Authorization: Bearer <token>`。不带令牌时 POST 和 OPTIONS 都是 401；带任意令牌虽可建立会话，但第一个真实调用由 Zuwiki API 验证令牌（实测 `tools/call` 401）。响应不带任何 CORS 头，浏览器预检过不去；DNS 重绑定页面（`Host: evil.example` 被接受）同样拿不到令牌，也无法跨源读取。另：包无 `repository` 字段、GitHub 搜不到 Zuwiki 仓库，也无处提 issue。
- （2）观察项，不是 finding：完全没有 Host/Origin 校验（未传 SDK 的 DNS 重绑定保护选项；`parseAuthInfo` 接受任意非空 Bearer，令牌只靠上游 API 校验）；伪造 Bearer 即可建会话并 `tools/list`（31 个工具名与 schema，无数据）；`resolvePublicOrigin` 信任 `X-Forwarded-Host` 来拼元数据/`WWW-Authenticate` URL；会话状态在内存；`/mcp` 为有状态会话；默认传输是 stdio。
- （3）未测：stdio 传输端到端（会打开浏览器做 OAuth）、真实 Zuwiki 令牌、`--host 0.0.0.0` 或 `--public-url`、带真实 refresh token 的刷新、Windows/macOS、Node 20–22、精确的 SDK 1.30.1（安装解析到 1.32.3）。

**判定：clean（已探针）。** 默认 stdio 不监听；可选 `--http` 绑 `127.0.0.1:3333`，每个 `/mcp` 请求（含 `OPTIONS`）无 Bearer 即 401 失败关闭，不发任何 CORS 头，令牌校验交给 Zuwiki API；缺少 Host/Origin 校验属于加固观察项，没有无需凭据就能触达数据或工具的路径。

**证据。** `findings/zuwiki-mcp.transport.txt`；探针 `tmp/c333/probe.py`、输出 `tmp/c333/probe_out.txt`、服务日志 `tmp/c333/a.err`；安装副本 `/tmp/c333/zw/node_modules/@zuwiki/mcp/`；元数据 `tmp/c333_reg.json`、`tmp/c333_dl.json`、`tmp/c333_pkg.json`。