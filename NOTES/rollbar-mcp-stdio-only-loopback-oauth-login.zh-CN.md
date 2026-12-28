# `@rollbar/mcp-server` 0.10.0：纯 stdio 的 Rollbar MCP server + 回环 OAuth 登录——`127.0.0.1` IP 字面量、PKCE + state + nonce，state 不对回 400（7,792/周）

**结论。** `@rollbar/mcp-server` 0.10.0（npm；MIT；**7,792 次下载**，2026-12-21..27；解包 585,440 B、151 个文件；`bin` `rollbar-mcp-server` → `build/index.js`；运行时依赖 `@modelcontextprotocol/client` 与 `/server` ^2.4.0、`zod`、`dotenv`、`undici`、`rollbar`、`proper-lockfile`；仓库 `rollbar/rollbar-mcp-server`，28 star、5 个 open issue、2026-12-28 有推送、无 SECURITY.md）就是 README 写的 **stdio** 型服务器。运行期间它不持有任何监听套接字；包里唯一的 `.listen(` 是 `login` 命令的 OAuth 重定向接收端——用 IP 字面量绑 `127.0.0.1`，先比 `state`，对不上就退出。

**我们跑了什么（2026-12-29，vm linux，node v22.24.0，隔离 `HOME=/tmp/c270/home`，清掉代理变量，cwd `/tmp/c270`）。**

| 运行 | 观察到的 |
|---|---|
| 静态：`build/` + `src/` | HTTP 服务端传输命中 0（`StreamableHTTP`、`SSEServerTransport`、`hostHeaderValidation`、`express(`、`cors`）；`build/server.js` 用 `@modelcontextprotocol/server/stdio` 的 `serveStdio(...)`；唯一的 `server.listen` 在 `build/oauth/login.js:123`：`server.listen(port, "127.0.0.1", …)`；`build/hosted.js`（导出 `@rollbar/mcp-server/hosted`）是个 handler 工厂，import 不监听任何端口，宿主不传已校验的 `authInfo` 就抛错 |
| A：`node build/index.js`，stdio 管道，无凭据 | rc **1**，stderr：`Error: No Rollbar configuration found. Run "npx -y @rollbar/mcp-server login" to log in, or set ROLLBAR_USER_ACCESS_TOKEN, ROLLBAR_ACCESS_TOKEN or ROLLBAR_ACCOUNT_ACCESS_TOKEN, or create .rollbar-mcp.json …` |
| A：给一个假 `ROLLBAR_USER_ACCESS_TOKEN` | `initialize` → `serverInfo rollbar 0.0.1`、protocol 2025-06-18、capabilities tools + resources；`tools/list` → **17 个工具**（get-item-details、get-deployments、get-version、get-top-items、list-items、update-item、get-replay、list-projects、list-occurrences、list-item-events、post-item-comment、get-metrics、start-rca、start-resolve、get-agent-task-status、list-agent-tasks、send-resolve-feedback）；`ss -ltnpH` **启动前 19、存活时 19、结束 19**；该 node pid 名下监听：无；该 pid 的 TCP 条目：无；关 stdin → rc 0 |
| B：`node build/index.js login --callback-port 7341`（`BROWSER=true`，空 HOME） | 只监听 `127.0.0.1:7341`（`ss` 20，回环 TCP，不是 `0.0.0.0`、不是 `::`）；打印的授权 URL 带 `redirect_uri=http://127.0.0.1:7341/callback`、随机 `state`、`nonce`、`code_challenge` + `S256`、`resource`、`prompt=select_account`；`GET /callback?code=abc&state=wrong` → **HTTP 400** 固定文案 "Login failed" 页面，进程 rc 1 `Error: The browser returned a response to a different login request. Run login again.`，随后连接被拒（`ss` 回 19） |

**为什么判 clean (probed)。** MCP server 是纯 stdio：`serveStdio` 走 stdin/stdout，没有监听，连出站 socket 也要等调用工具才有，`ss -ltnpH` 一直 19。唯一会绑定端口的是交互式 `login` 回调：回环 **IP 字面量**（代码注释引 RFC 8252 §8.3——不用 `localhost`，防 DNS 或 hosts 文件指到别处）、只服务一次尝试、完成或 5 分钟后关闭、先比 `state`、有 `iss`（RFC 9207）就比、再看 `error`/`code`，响应页是固定文案并带 `Cache-Control: no-store` 与 `Referrer-Policy: no-referrer`。拿到 code 之后还会校验 ID token 的 `iss`、单一 `aud`、`azp`、`nonce`、`exp`（签名依赖到 token 端点的 TLS，按 OIDC Core §3.1.3.7 接受），token 类型必须是 `bearer`。

**说明，不是 finding。**
- `ROLLBAR_OAUTH_ISSUER` 非 localhost 时必须 https（`build/oauth/settings.js`）；端点由 issuer 拼出来，因为 Rollbar 的 discovery 文档在登录后才可见。`ROLLBAR_API_BASE` 可把工具指向别的端点。
- `hosted` 导出是给 Rollbar 自家托管部署用的：宿主不给已校验的 token、scopes 和 `extra.tokenType`，`callerFromAuthInfo()` 就抛错；`withoutToken()` 按名字逐个拷字段，避免 SDK 以后新增的字段漏进日志；handler 无状态（`createMcpHandler`，`legacy: "stateless"`）。
- `login` 不往终端打印任何凭据值；回调页面不回显查询参数。

**上游。** 不上报：判定 clean (probed)，没有缺陷。仓库无 SECURITY.md。

**证据。** `findings/rollbar-mcp.transport.txt`；探针脚本 `tmp/c270_probe.py`、`tmp/c270_probe2.py`（输出 `tmp/c270_probe.out`、`tmp/c270_probe2.out`）；`transport_surface.py` 条目 `@rollbar/mcp-server`（clean，仅说明）。