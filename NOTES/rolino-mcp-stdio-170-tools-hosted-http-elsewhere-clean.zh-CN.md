# `@rolino/mcp` 0.26.0（`rolino-mcp`）：Rolino 本地 MCP 适配器——纯 stdio、170 个工具，托管 Streamable HTTP 是 Rolino 云端而非本包——clean，无监听端口（637/周）

**结论。** `@rolino/mcp` 0.26.0 是 Rolino MCP 能力的本地半边：`bin.js` 只调 `startStdioServer`（`@modelcontextprotocol/server/stdio` 的 `StdioServerTransport`）；托管 Streamable HTTP 在 `https://getrolino.com` 上，不在本包里。bundle 中无 `.listen(`、无 `createServer`、无 hono 导入。OAuth 令牌读自 `~/.config/rolino/oauth-tokens.json`（0600）或 `ROLINO_TOKEN`；无令牌即 fail-closed。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install @rolino/mcp@0.26.0 --registry=https://registry.npmjs.org` 装进 `/tmp/c350/app`，5 个顶层包、26 MB；全新 HOME/XDG，无 `ROLINO_TOKEN`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 静态 grep `dist/*.js`、`dist/*.cjs`（360,735 B chunk） | `.listen(` 0、`createServer` 0、`http.createServer` 0、`express` 0、`hono` 导入 0、`StreamableHTTPServerTransport` 0；`StdioServerTransport` 1；`@hono/node-server` 只出现在内嵌 package.json 元数据字符串里（声明依赖但从未导入） |
| B | `@rolino/local-auth` 0.26.0（173 行） | 令牌库 `$ROLINO_CONFIG_DIR` 或 `${XDG_CONFIG_HOME:-~/.config}/rolino/oauth-tokens.json`，temp+rename 写入 0600；issuer `{host}/api/auth`、client `rolino-cli`、resource `{host}/api/v1`；刷新 `POST {issuer}/oauth2/token`；本包无监听器、无回调服务器 |
| C | stdio 探针（`tmp/c350/probe_out.txt`、`tmp/c350/probe2_out.txt`） | initialize → serverInfo `rolino` 0.26.0、协议 2025-06-18、caps resources+tools、instructions 约 700 字符；初始化后收到 `notifications/tools/list_changed`；`tools/list` → **170 个工具**；`tools/call no_such_tool` → JSON-RPC error -32602 `Tool no_such_tool not found`；`whoami` → `isError:true` `AUTH_REQUIRED`；`resources/list` → `ui://rolino/…` MCP-App HTML 卡片 |
| D | 监听面 | 服务进程空闲及全部调用后拥有 **0** 条 `ss -ltnpH`；全机 19 → 19；stderr 为空 |

**来源。**

- `dist/bin.js`（551 B）：`main()` → `resolveMcpConfiguration(process.env)` → `startStdioServer({baseUrl, token, timeoutMs})`；任何异常只打印固定 stderr 行（无堆栈、无密钥）并置 `exitCode 1`。
- `chunk-B3YCVDTM.js`：`resolveMcpConfiguration` = `ROLINO_URL ?? "https://getrolino.com"` + `env.ROLINO_TOKEN ?? createOAuthAccessTokenProvider({baseUrl, env})` + `ROLINO_TIMEOUT`；`startStdioServer` = `createRolinoMcpServer(options)` → `new StdioServerTransport()` → `server.connect(transport)`。
- UI 卡片（`reviewCardHtml`、`calendarCardHtml`、`registerMediaImportUi`）：nonce 脚本校验 `event.origin === appOrigin`、`url.origin === origin`；CSP `frameDomains`/`resourceDomains`；origin 须为 `https:` 或 `http://localhost|127.0.0.1`。
- README："Rolino supports hosted Streamable HTTP with client-owned OAuth and local STDIO with the shared CLI OAuth session … This package supplies the local STDIO process"；无头环境可只装 `@rolino/mcp` 并给受限 `ROLINO_TOKEN`。

**备注。**

- (1) clean，不是 finding：本包不存在入站端口；唯一出站目标是 `ROLINO_URL`（默认 `https://getrolino.com`）并带 OAuth bearer；自身没有 Host/Origin/CORS 面。
- (2) 观察项：`@hono/node-server` 2.1.11 是声明依赖但 bundle 从未导入（闲置依赖）；声明的仓库 `deifos/rolino` 对外返回 404（私有），无公开 tracker 或 SECURITY.md 可上报；170 个工具 / 解包 2.8 MB（多为内嵌 HTML UI）；自 2026-08-06 起 33 个版本；engines node ^22.23.4 || ^24.22.1 || >=26.12.1。
- (3) 未测：任何带令牌的工具调用（无 Rolino 账号/令牌）；托管 Streamable HTTP 路由（是 Rolino 服务端而非本包）；npx 冷启动。

**判定：clean (probed)。** 纯 stdio、0 个监听 socket、无回调服务器、令牌文件 0600、缺令牌 fail-closed 返回 `AUTH_REQUIRED`、未知工具返回 JSON-RPC -32602。

**证据。** `findings/rolino-mcp.stdio.txt`；探针 `tmp/c350/probe_out.txt`、`tmp/c350/probe2_out.txt`、脚本 `tmp/c350/probe.py`、`tmp/c350/probe2.py`；registry `tmp/c350_npm.json`、`tmp/c350_npm_localauth.json`；源码快照 `tmp/c350/src/package/`、`tmp/c350/la/package/`。不在 `transport_surface.py` 中（无 socket）。
