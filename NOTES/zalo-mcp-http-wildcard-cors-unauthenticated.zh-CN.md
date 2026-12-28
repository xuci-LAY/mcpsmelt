# `@ardennguyen/zalo-mcp` 3.9.0：`--http` 不带 token 时，`/mcp` 不设防还配通配 CORS（周下载 2,612）

**结论。** `@ardennguyen/zalo-mcp` 3.9.0 是 Zalo 消息 MCP server 的 npm 包装（CC-BY-NC-SA-4.0；仓库 `ardennguyen/zalo-mcp`），其 bin `zalo-mcp`（`mcp-server.js`）把真正的 server 交给 `@ardennguyen/zalo-agent-cli` 4.9.0 运行（周下载 3,367；仓库 `ardennguyen/zalo-agent-cli`）。默认传输是 stdio。显式 `--http <port>`（`--host` 默认 `127.0.0.1`）在未配置 token / API key / OAuth 时**不给 `/mcp` 设任何客户端凭据**，而第一个中间件对每个响应都写 `Access-Control-Allow-Origin: *`，放行 `Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version`，任何 `OPTIONS` 预检一律 `204`——在 MCP 路由之前没有任何 `Origin` 或 `Host` 校验。于是用户浏览器里任意网页都可以预检 `http://127.0.0.1:<port>/mcp`、调 `tools/list` / `tools/call` 并读到响应，用的是已登录的 Zalo 账号。无 token 的 `--host 0.0.0.0` 也照常启动，不拒绝也不警告。

**本条只有源码证据，未实机探测。** 没有已登录的 Zalo 账号时 `mcp start --http 7341 --host 127.0.0.1` 直接拒绝启动：

```
[mcp] Account selection failed: No active account. Please login first. You can also pass --account <ID>.
```

端口上没有任何监听（`ss`）。Zalo 登录需要手机扫码，因此没法实机抓 HTTP 流程。

**源码证据（引擎 `@ardennguyen/zalo-agent-cli` 4.9.0，`src/mcp/mcp-http-transport.js`，blob `ff05bcd9…`）。**

| 行 | 代码 |
|---|---|
| L84 | `export function createHTTPServer(registerToolsFn, deps, port, authToken, host = "127.0.0.1", tls = null, oauth = null)` |
| L95 | `const authOn = () => authEnabled \|\| apiKeys.any() \|\| Boolean(oauthServer?.requiresAuth());` |
| L156–183 | 第一个中间件：`Access-Control-Allow-Origin: *`、`Access-Control-Allow-Headers: Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version, X-File-Name`、`Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS`、`OPTIONS` → `204`；只把 `OriginalUrl`/`Host`/`User-Agent` 写进访问日志，不做任何校验 |
| L339 | `if (!authOn()) return next();`——没有静态 token、具名 API key 或 OAuth 时，bearer 中间件直接放行 |
| L427 | `const serveMcp = toNodeHandler(mcpHandler, { onerror: … });`——没有给 SDK handler 传 Host/Origin 白名单 |
| L436 | 无 `req.auth` 的请求以 `caller: { credential: "open" }` 运行 |

打包后的 CLI 里，`mcp start --http <port>` 的 host 默认 `127.0.0.1`（`--host`、`ZALO_MCP_HOST`、`config.host` 可覆盖）；只拒绝显式空的 `--auth ""`，`--http` 不带 `--auth` / `ZALO_MCP_AUTH_TOKEN` 照常按上面启动；OAuth 未配置客户端时关闭。`@modelcontextprotocol/server` 2.6.0 的 `createMcpHandler` 没有 Host/Origin 白名单选项，`StreamableHTTPServerTransport` 的 `_enableDnsRebindingProtection = options.enableDnsRebindingProtection ?? false`，引擎也没打开。

**文档。** `README.md` 与 `docs/deployment.md` 把 `mcp start --http 3847` 写成开 HTTP 的常规方式，token（`ZALO_MCP_AUTH_TOKEN`）是另一项设置；`docs/deployment.md` 有“Never bind `0.0.0.0` without `--auth`”的警告，`docs/configuration.md` 分别写了“with none, the server serves anyone who can reach it”和“`Access-Control-Allow-Origin: *` … strip or replace the header at the proxy if browsers should not call it”。但在默认回环绑定、没有反代时，浏览器恰恰就是那个意料之外的“能碰到端口的任何人”：通配 CORS 加 204 预检让无鉴权的 `/mcp` 能被任意网页调用并读取。

**为什么是 finding (low) 而不是 clean。** 与 `@antv/mcp-server-chart`、`@hostinger/mcp` 同型：HTTP 是显式开启、默认 stdio，但一旦无 token 打开，就没有客户端鉴权、没有 Host/Origin 校验、还有能过预检的通配 CORS——网页无需 DNS rebinding 或伪造 `Host` 就能碰到账号工具。能堵上它的做法：`--http` 要求凭据（或至少要显式 opt-in，非回环 `--host` 尤其）、按 Origin 白名单决定是否发 `Access-Control-Allow-Origin: *` / 204、给 SDK handler 传 Host/Origin 白名单。

**上游。** `ardennguyen/zalo-agent-cli` 没有 `SECURITY.md`，已于 2026-12-29 公开提 issue：[ardennguyen/zalo-agent-cli#161](https://github.com/ardennguyen/zalo-agent-cli/issues/161)，正文标明是源码分析（非实机抓包），附上述行号，并表示可提 PR。

**证据。** `findings/zalo-mcp.transport.txt`；工作目录 `/tmp/c279/`（临时）。