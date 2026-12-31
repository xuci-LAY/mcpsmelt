# `@tanstack/ai-mcp` 1.5.2：TanStack AI 的宿主侧 MCP 客户端 + 服务端工具包 —— 自身不起任何监听；`createMCPServer` 是 fetch 处理器；OAuth 回环接收器只绑 `127.0.0.1` 且拒绝不匹配的 `state`（clean，实测）

**结论。** `@tanstack/ai-mcp` 1.5.2（TanStack AI 的宿主侧 MCP 客户端与服务端工具包；npm；MIT；2026-06-05 起 58 个版本，1.5.2 发布于 2026-12-23T15:36:03Z；214 个文件，解包 7,698,382 B；shasum `29dc5a9d…`，tarball sha256 `1b7ae29e…`；`bin` `tanstack-ai-mcp` → `dist/bin/bin.js`；依赖 `@modelcontextprotocol/client ^2.0.0`、`@modelcontextprotocol/server ^2.0.0`、`@tanstack/ai ^1.16.0`、`jiti`、`jose`；可选 peer `@tanstack/ai-harness ^0.10.0`；仓库 `TanStack/ai` 公开、未归档、3,458 星、496 fork、69 个 open issue、`has_issues: true`、无 `SECURITY.md`；周下载 2026-12-23..29 = 450,584）。判定：**clean (probed)** —— 包自身不打开任何 HTTP 监听。`createMCPServer()` 返回 `fetch(request)` / `handle(request)` 处理器（由应用自行挂载）；`serveMCPStdio()` 只用 stdin/stdout；CLI（`tanstack-ai-mcp generate`）读取配置好的 server 并写文件。登录路径里唯一的 socket 是可选 peer `@tanstack/ai-harness/oauth` 的 `startLoopbackReceiver`：监听 `127.0.0.1:<随机端口>`，只服务 `/callback`，`state` 不匹配即报错终止登录。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，取消代理；发布 tarball 解到 `tmp/c383/src/package/`，`npm i --omit=dev --ignore-scripts`，再 `npm i --no-save @tanstack/ai-harness@^0.10.0` 到 `tmp/c383/proj/package/`；隔离 `HOME=tmp/c383/home`）**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c383/npm.json`、`tmp/c383/dl.json`、`tmp/c383/src/package/`、`tmp/c383/pkg.tgz`） | 1.5.2 为最新（2026-12-23T15:36:03.298Z），2026-06-05T08:44:09Z 起 58 个版本；MIT；214 个文件，解包 7,698,382 B；shasum `29dc5a9d2321d077531e39a5653ed0c9e4497f9c`，tarball sha256 `1b7ae29e44006f3f58fc6d8fdd3de694920f95c7bf5387fed5b7a4e160c04952`；`bin` `tanstack-ai-mcp` → `dist/bin/bin.js`；导出 `.`、`./stdio`、`./apps`、`./server`、`./server/stdio`、`./connector`、`./harness`、`./events`；依赖 `@modelcontextprotocol/client ^2.0.0`、`@modelcontextprotocol/server ^2.0.0`、`@tanstack/ai ^1.16.0`、`jiti ^2.4.2`、`jose ^6.2.12`；peer `@tanstack/ai-harness ^0.10.0`（可选）；周下载 450,584（82,917/49,883/59,737/56,872/54,890/53,436/92,849） |
| B | 仓库信息（`tmp/c383_gh_repo.json`、`tmp/c383_issues.json`） | `TanStack/ai` 公开、未归档、3,458 星、496 fork、69 个 open issue、最后推送 2026-12-31T00:37:17Z、`has_issues: true`、MIT、`SECURITY.md` 404（根目录与 `.github` 均无）；标题含 `ai-mcp` 的 issue/PR 共 75 条；open PR #2539 为 OAuth 重定向辅助函数加 state 校验；没有关于监听绑定的 issue |
| C | 静态监听清点（对 `tmp/c383/src/package/src` 与 `dist/esm` 做 grep） | 0 个真实 HTTP 监听：包内唯一 `.listen(` 是 `this.#client.listen({ toolsListChanged: true })`（`src/client.ts` L403），是 MCP SDK 的订阅；无 `createServer`、无 `Access-Control`、无 `0.0.0.0` |
| D | CLI（`node dist/bin/bin.js`，输出 `tmp/c383/cli.out`） | rc 0：`Usage: tanstack-ai-mcp generate`；`generate` 调 `introspectServer`（客户端连接，列出 tools/resources/prompts）并写 `config.outFile`；无 socket |
| E | `createMCPServer({ name, version, tools: [getWeather] })` 的 fetch 处理器（`tmp/c383/proj/package/probe.mjs` → `tmp/c383/probe_out.json`） | `initialize` → 200 `text/event-stream`，`serverInfo` `weather 1.0.0`、`protocolVersion 2025-06-18`；带 `Host: attacker.test:9999` 与 `Origin: https://attacker.test`（以及 `x-forwarded-host`/`x-forwarded-for`）同样 200、响应体相同；`OPTIONS` → 405 `Allow: POST`（无 `Access-Control-*` 头）；`GET` → 405；`tools/list` → 200 含 `get_weather` |
| F | 同一处理器配置 `auth: { verifier }`（`probe.mjs`） | 无 `Authorization` → 401 `WWW-Authenticate: Bearer error="invalid_token", error_description="Missing Authorization header"`；令牌缺过期时间 → 401 `Token has no expiration time`；verifier 抛出普通 `Error` → 500 `server_error`（SDK 网关期望 `OAuthError`；观察项） |
| G | `@tanstack/ai-harness/oauth` 0.10.0 的 `startLoopbackReceiver({ timeoutMs: 15000 })`（`tmp/c383/proj/package/probe_loop.mjs` → `tmp/c383/probe_loop_out.json`） | `redirectUri` 为 `http://127.0.0.1:35347/callback`；`ss -ltnpH` 只显示 `127.0.0.1:35347`（不是 `*:<port>`）；`GET /foo` → 404；`GET /callback`（无参数）→ 400；`GET /callback?error=access_denied`（无 `state`）→ 400；`GET /callback?code=abc&state=attacker-state` 带 `Host: attacker.example` → 200 "Signed in" 页，但 `waitForCode` 拒绝 `Sign-in failed: the state does not match.`，监听随即关闭（`ss` 过滤为空；`ss -ltnpH` 19 → 19） |
| H | 每次运行前后 `ss -ltnpH` | 19 → 19；无残留 |

**出处。**

- `src/server/create-server.ts` L263 `createMCPServer(...)` → 返回带 `fetch(request)`、`handle(request, options)` 的对象；可选 `auth` 走 MCP SDK 的 bearer 网关（`requireBearerAuth`，L283）。不打开 socket，由应用挂载（README：“Call `server.fetch(request)` in your HTTP route”）。
- `src/server/stdio.ts`：`serveMCPStdio(server)` 只用 `StdioServerTransport`，把每条 JSON-RPC 消息转给 `server.fetch(new Request('http://127.0.0.1/mcp', ...))` —— 该 URL 只是构造 `Request` 用的合成地址，不是 socket。
- `src/connector.ts` L406-407：`/connect` 命令调用 `startLoopbackReceiver({ signal })`（来自 `@tanstack/ai-harness/oauth`），`state = randomBytes(16).toString('base64url')`；接收器在 `@tanstack/ai-harness` 0.10.0 `src/oauth.ts` L222-299，做 `server.listen(0, '127.0.0.1')`，只服务 `/callback`，比较 `returnedState !== state` 并以 "the state does not match" 终止，默认 10 分钟超时。
- `src/connector.ts` L317：已保存客户端没有 redirect URI 时默认 `http://127.0.0.1/callback`（该重连路径没有本地监听，SDK 只做令牌刷新）。
- `src/oauth-redirect.ts`：`finishMCPOAuthRedirect` 把回调查询串交给 MCP SDK `StreamableHTTPClientTransport.finishAuth(callbackParams)`；该辅助函数的 state 处理是上游 open PR #2539（“bind OAuth callbacks to pending state”）的主题。
- `src/events/webhook.ts`：`createMCPEventWebhook` 是 `Request` 处理器，校验 Standard Webhooks 签名，失败回 401；不是监听。
- `dist/bin/bin.js` 是打包文件（内含 TypeScript、prettier 等供代码生成）；`generate` 只做内省和写文件。

**说明。**

- (1) clean 不等于没有注意点：`createMCPServer` 的 `fetch` 处理器不看 `Host` 或 `Origin`（外部 `Host` 和 `Origin` 仍回 200），重绑定防护与 CORS 由应用负责 —— 与 `mcp-handler`（381 班，clean）属于同一类框架无关 fetch 适配器；`OPTIONS` 回 405 且无 `Access-Control-*` 头。
- (2) 观察项，不属于 finding：配置 `auth` 时 verifier 抛出普通 `Error` 得到 500 `server_error` 而非 401（SDK 网关期望 `OAuthError`）；缺过期时间的令牌被 401 `Token has no expiration time` 拒绝；回环接收器对不匹配的 `state` 先回 200 "Signed in" 页面再拒绝并关闭（登录本身按预期失败）；调用 `waitForCode()` 之前接收器没有注册 `request` 监听，提前到来的请求只会挂起（真实流程在 `startLoopbackReceiver` 后立刻调用 `waitForCode`）；接收器不校验 `Host` 头（仅回环）；`finishMCPOAuthRedirect` 的 state 校验交给 MCP SDK，且为 open PR #2539 的主题。
- (3) 未实测：`./apps`、`./harness`（`createHarnessMcpServer`、`mcp()`）、`./events` 的 webhook 校验、`./connector` 对真实授权服务器的完整登录、`tanstack-ai-mcp generate` 对真实 server、`./stdio` 客户端传输、v24.24.0 之外的 Node 版本。

**判定：clean (probed)。** 包内无监听；server API 是 fetch 处理器；stdio server 只用 stdio；connector 用的 OAuth 回环接收器绑 `127.0.0.1` 随机端口，外部 `state` 会让登录失败。
