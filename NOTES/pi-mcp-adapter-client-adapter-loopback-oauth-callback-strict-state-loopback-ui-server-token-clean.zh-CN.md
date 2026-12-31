# `pi-mcp-adapter` 7.0.1：Pi coding agent 的 MCP 客户端适配器 —— 仅回环的 OAuth 回调（严格校验 state）、仅回环的 UI 服务器（Host 白名单 + 每会话令牌）、无 CORS 头（clean）

**结论。** `pi-mcp-adapter` 7.0.1（Pi coding agent 的 MCP 适配器扩展；npm；MIT；2026-01-19 起共 84 个版本，7.0.1 发布于 2026-11-04T05:43:33Z；269 个文件，解包 5,006,143 B；shasum `f4805933…`，tarball sha256 `2a8cfcb4…`；`bin pi-mcp-adapter` → `cli.js`；`type: module`；`engines node >=20`；`pi.extensions: ["./index.ts"]`；仓库 `nicobailon/pi-mcp-adapter` 公开、未归档、MIT、1,691 星、`has_issues: true`、无 `SECURITY.md`；周下载 2026-12-23..29 = 684,901）。判定：**clean (probed)** —— 该包是 MCP **客户端**扩展，自己不暴露 MCP server；它的三个本地监听（OAuth 回调服务器、UI 宿主服务器、沙箱代理）全部绑 `127.0.0.1`，回调严格校验 state，UI 服务器有 Host 白名单与随机每会话令牌，全包没有任何 `Access-Control-*` 头。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；发布 tarball 解到 `tmp/c380/src/package/`，`npm i --omit=dev --ignore-scripts` 到 `tmp/c380/proj/package`；隔离 `HOME=tmp/c380/home`）**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c380/npm.json`、`tmp/c380/dl.json`、`tmp/c380/src/package/`） | 7.0.1 为最新（2026-11-04T05:43:33.957Z），2026-01-19 起共 84 个版本（1.1.0 … 7.0.1）；MIT；269 个文件，解包 5,006,143 B；shasum `f4805933bce4c6d2bd732b146a320780e91ed9b8`，tarball sha256 `2a8cfcb44b9013df2ff0419e51919f1aa03a3bbfdc3e20b37471d15ed5215a3a`；`bin pi-mcp-adapter` → `cli.js`；`type: module`；`engines node >=20`；`pi.extensions ["./index.ts"]`；peer 依赖 `@earendil-works/pi-ai`（可选）、`@earendil-works/pi-tui`、`typebox`、`zod`；周下载 684,901（134,739/136,506/75,163/77,478/75,640/92,636/92,739） |
| B | 仓库信息（`tmp/c380_gh_repo.json`） | `nicobailon/pi-mcp-adapter` 公开、未归档、MIT、1,691 星、406 fork、46 open issues、最后推送 2026-11-21T08:16:20Z、`has_issues: true`、`SECURITY.md` 返回 404 |
| C | `node cli.js --help` 与 `doctor --json`（`tmp/c380/cli_help.out`、`doctor.out`） | 帮助列出 `pi-mcp-adapter init [--dry-run] [--discover-host-configs]`、`doctor [--json]`、`token set/status/remove <server>`；help rc 0（1,060 B，stderr 空）；空隔离 HOME 下 `doctor --json` → `[]`，rc 0；`ss` 19 → 19（0 个监听） |
| D | 静态监听清点（`grep -rn 'listen(' --include='*.ts' --include='*.js'`） | 包内只有三处服务器监听：`mcp-callback-server.ts` L363/L372 `createServer(handleRequest)` + `candidateServer.listen(listenPort, requestedHost)`（requestedHost 默认 `DEFAULT_OAUTH_CALLBACK_HOST = "127.0.0.1"`，`mcp-oauth-provider.ts` L92-94：按 RFC 8252 §7.3 用回环 IP 字面量而非 “localhost”）；`ui-server.ts` L795 `hostServer.listen(candidate, "127.0.0.1")`（端口 8377-8396 再退到临时端口 0）；`ui-server.ts` L782 沙箱代理 `proxy.listen(0, "127.0.0.1")`。其余 `listen(` 命中是 MCP SDK 客户端的 `client.listen()` 订阅（server-manager.ts L955）。全包无 `Access-Control` / `access-control` 字符串 |
| E | UI 服务器请求闸门（`ui-server.ts` L320-…、L947-975） | 缺 `Host` → 400；`isAllowedHost`（仅 `localhost`、`127.0.0.1`、`[::1]`）否则 403 `Invalid host`；不带 `session` 的 `GET /` → 静态提示页；`GET /`、`GET /events`、`GET /health` 需 `?session=<token>`（`validateTokenQuery`，不符 403 `Invalid session`）；所有 `POST` 需 `body.token === sessionToken`（`validateTokenBody`）；令牌默认为宿主未传入时的 `randomUUID()`；`/proxy/tools/call` 还校验服务器启用、工具存在且 `isUiToolCallableByApp`；响应带 `Cache-Control: no-store`，沙箱页面另加 CSP、`Referrer-Policy: no-referrer`、`X-Content-Type-Options: nosniff` |
| F | OAuth 回调闸门（`mcp-callback-server.ts` L214-289） | 路径须等于配置的回调路径（否则 404 `Not found`）；缺 `state` → 400 `Missing required state parameter - potential CSRF attack`；`state` 不在 `pendingAuths`/`reservedAuthStates` → 400 `Invalid or expired state parameter - potential CSRF attack`；无 `code` → 400；state 为 `crypto.getRandomValues` 生成的 32 字节十六进制（64 字符，`mcp-auth-flow.ts` L186-191）；redirect URI 必须 `https://` 或带显式数字端口的回环 `http://`（`mcp-auth-flow.ts` L412-430） |
| G | 回调服务器实跑探针（`tmp/c380/cbprobe.mjs` → `cbprobe.out`；用 `node --experimental-transform-types` 直接导入 `mcp-callback-server.ts`，`MCP_OAUTH_CALLBACK_PORT=38477`，预登记一个 state） | 无 state 的 `GET /callback?code=evil` → 400；错 state → 400；有效 state 但无 code → 400；带 `Origin: https://evil.example` 的 `OPTIONS /callback` → 400，**无任何 `Access-Control-*` 头**；带 `Host: evil.example:38477` 有 code 无 state → 400；`GET /` → 404 `Not found`；预登记 state + `code` → 200 手动成功页；之后错 state → 400；重放该预登记 state → 200 手动成功页（已无挂起授权可解）；退出后 `ss` 19 → 19 |

**出处。**

- `mcp-callback-server.ts` L363-372：一个 `createServer(handleRequest)`；`ensureCallbackServerLocked` 取 `callbackHost ?? DEFAULT_OAUTH_CALLBACK_HOST`；`mcp-oauth-provider.ts` L92-94 设 `DEFAULT_OAUTH_CALLBACK_HOST = "127.0.0.1"` 并注释“RFC 8252 section 7.3: use the loopback IP literal, not 'localhost'”。`handleRequest` 先校验 `state` 是否属于 `pendingAuths`/`reservedAuthStates`，且从不写 CORS 头。
- `ui-server.ts` L795 `hostServer.listen(candidate, "127.0.0.1", …)`，L782 `proxy.listen(0, "127.0.0.1", …)`；请求处理 L320-337 拒绝缺 Host 与非回环 Host 名；`validateTokenQuery`/`validateTokenBody` L951-975 与 `sessionToken`（`options.sessionToken ?? randomUUID()`）比对。
- `cli.js` 是辅助 CLI（help / `init` / `doctor` / `token …`），不起任何服务器；`index.ts` L2727-2728 只注册一个名为 `mcp` 的 Pi 工具（网关代理），包内没有 MCP server 导出。
- 无需引用上游 issue：`nicobailon/pi-mcp-adapter` 无 `SECURITY.md`（404），46 个 open issue，最近可见条目全是 pull request。

**说明。**

- (1) clean：该包自身的攻击面就是三个仅回环监听；OAuth 回调要求 256 位 state 且必须匹配挂起或预登记的授权，UI 服务器对所有数据路由强制回环 Host 白名单与每会话令牌，无任何响应带 `Access-Control-*` 头（回调已实测，全包为静态核对）。
- (2) 观察项，非缺陷：回调服务器不校验 `Host` 头（仍需 state，重绑定页面拿不到有效挂起 state）；UI 服务器用 `!==` 而非常量时间比较会话令牌（令牌是回环上的随机 UUID）；`GET /app-bridge.bundle.js` 无需令牌（仅静态脚本包）；回调对 `reservedAuthStates` 里尚未完成的流程直接回手动成功页但不 resolve 任何东西。
- (3) 未实测：对真实授权服务器的完整 OAuth 流程；UI 服务器端到端（需 Pi 宿主 peer 依赖，只做了静态审查）；浏览器内沙箱代理渲染；v24.24.0 之外的 Node 版本；对已配置 MCP server 的实跑 `doctor`。
- (4) 未上报：判定 clean。

**判定：clean (probed)。** 客户端适配器扩展，自身不提供 MCP server；本地监听只绑 127.0.0.1，并有严格 OAuth state、Host 白名单与每会话令牌，无 CORS 头。
