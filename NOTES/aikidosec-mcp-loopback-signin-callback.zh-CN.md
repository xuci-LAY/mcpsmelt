# 纯 stdio，但包里带一个回环监听：@aikidosec/mcp 1.0.37 的 127.0.0.1 登录回调

**结论。** `@aikidosec/mcp` 1.0.37（Aikido；上周 2026-12-20..26 下载 89,330；账本 L69 原记 90,154）是纯 stdio：bin `aikido-mcp` -> `dist/index.js`（1.49 MB 单文件 bundle），**0 监听**、**0 条 TCP 套接字**、13 个工具，没有 `StreamableHTTPServerTransport` / `SSEServerTransport` / `--transport`。整个 1.49 MB 里唯一一对 `createServer()` / `listen()` 是一个回环浏览器登录回调：`http.createServer(...).listen(0, "127.0.0.1")` 随机端口，路径 `/callback`，先用 256 位随机 `state` 校验，通过后才接受 `token` 查询参数。它只在浏览器登录期间运行，而浏览器登录需要 OS keychain 存 token——在本无头 VM 上（没有 `keytar` 原生预编译包），`aikido_login` 退回成手动填 token 的说明，从未开过端口。判词维持 `clean (probed)`，不进 `transport_surface.py`。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @aikidosec/mcp@1.0.37`（tarball 57.8 MB，解包 143.4 MB；依赖 `@modelcontextprotocol/sdk 1.32.0`、`@github/keytar 7.10.6`、`jose 6.1.3`、`pino 10.1.1`；`npm install` 157 个包 4 秒）。143 MB 主要是 `dist/assets/`：7 个打包的 `betterleaks` 二进制（Linux/macOS/Windows，各约 22–25 MB）加 `betterleaks.aikido.toml`。grep `dist/index.js`：`StreamableHTTPServerTransport` 0、`SSEServerTransport` 0、`StdioServerTransport` 1、`node:http` 0、`--transport` 0、`express(` 0、`0.0.0.0` 0；`createServer(` 1 与 `listen(` 1，都在同一个登录辅助函数里。

| 运行 | stdin | 该 pid 的监听 | 看到的 TCP 套接字（按 pid 过滤） | 退出码 | `$HOME` 下文件 |
|---|---|---|---|---|---|
| 默认 | `initialize` + `tools/list` | 0 | 无 | 0 | 无 |
| 默认 | 再加 `tools/call aikido_login {}` | 0（每 150 ms 轮询 6 秒） | 无（三次调用全程每 50 ms 轮询） | 0 | 无 |

`initialize`（2025-06-18）-> protocolVersion 2025-06-18，serverInfo `Aikido MCP Server` **1.0.0**（包里写死；npm 是 1.0.37），capabilities tools（`listChanged: true`）。`tools/list` -> 13 个：`aikido_issues_list`、`aikido_scan_paths`、`aikido_full_scan`、`aikido_login`、`aikido_ignore_issue`、`aikido_unignore_issue`、`aikido_snooze_issue`、`aikido_unsnooze_issue`、`aikido_adjust_issue_severity`、`aikido_oss_dependency_scan`、`aikido_workspaces_list`、`aikido_deep_review`、`aikido_deep_review_status`。启动时它就会尝试读 OS keychain，并记一行 `Failed to read token from OS keychain: Failed to load keytar native addon ...`。

**回环回调（读打包代码；本机未在运行时触发）。** `createServer` 处理函数只接受 `GET /callback`（否则 404）；`?error=` -> 400 "Sign-in failed"；缺 `state` 或不等 -> 400 "Security check failed (state mismatch)"；缺 `token` -> 400 "Loopback callback missing token"；重复访问 -> 503 "Already handled"；成功 -> `onToken(token)`（经 OS keychain 保存）后回 200 "Signed in to Aikido MCP"。expected state 是 `randomBytes(32).toString("base64url")`，默认超时 300 秒，拿到 token/出错/超时即关闭。绑定 `127.0.0.1` 端口 0，即随机回环端口。README 写明了流程（"If no token is configured, the first tool call returns a one-time set of sign-in links — one per Aikido region"）和 CI/无头/WSL 用的 `AIKIDO_API_KEY`。

**为什么要紧。** 这是"stdio 不等于全部"系列的第三种形态，与 [sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md](sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md)（启动即出站遥测）、[sveltejs-mcp-fetches-docs-at-startup.zh-CN.md](sveltejs-mcp-fetches-docs-at-startup.zh-CN.md)（启动即出站抓取）、[shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md](shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md)（每次工具调用出站 POST）并列：一个**按需起本地 HTTP 监听**的 stdio server。绑在回环、token 之前先校验 state，这是原生客户端 OAuth 的推荐姿势，不是缺陷——但"启动时 0 监听"不代表进程永远不监听，这一点值得知道。在没有 keychain 的主机（容器、WSL、本 VM）上浏览器流程被整体跳过，工具直接返回手动指引。

**不是缺陷。** 探测配置下无监听端口、无需凭据即可启动、有文档：账本判词维持 `clean (probed)`，`transport_surface.py` 不变。浏览器登录路径（keytar + Aikido 账号）未实测。

**证据。** `findings/aikidosec-mcp.stdio.txt`。
