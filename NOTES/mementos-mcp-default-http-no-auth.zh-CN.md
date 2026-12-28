# `@hasna/mementos` 0.17.11：`mementos-mcp` 默认在 `127.0.0.1:8867` 开 HTTP 监听，无入站凭据、不校验 Host/Origin（59,463/周）

**结论。** `@hasna/mementos` 0.17.11（npm；2026-12-21..27 周下载 59,463，月下载 153,235）提供三个 bin：`mementos`、`mementos-mcp`、`mementos-serve`。`mementos-mcp` 默认走 Streamable HTTP（只有显式 `--stdio` / `MCP_STDIO=1` 才走 stdio），绑定 `127.0.0.1:8867`。任何调用方都能得到 `initialize` 与 `tools/list`（默认 `core` 档 23 个工具）；带 `Host: evil.example` 的请求拿到同样的 `200`，匿名 `tools/call memory_save` 写入本地 SQLite 后再用 `memory_list` 能读回来。加 `HASNA_MEMENTOS_LOCAL=1` 时它还会拉起子进程 `mementos-serve` 监听 `127.0.0.1:19428`：该 REST 服务对任意 `Host` 的 `GET /api/memories` 无需 key 即返回全部记忆；写请求未配 key 时 `401`，Host 不是 `localhost:19428` 时 `403`。

**实测（2026-12-28，bun 1.3.3，vm linux，隔离 `HOME`）。** 无凭据也未设 `HASNA_MEMENTOS_LOCAL` → `mementos-mcp` 打印 fail-closed 说明并 exit 1。设 `HASNA_MEMENTOS_LOCAL=1 MCP_HTTP_PORT=8867` 后：

| 操作 | 观察结果 |
|---|---|
| `ss -ltnpH` | `127.0.0.1:8867`（mementos-mcp）与 `127.0.0.1:19428`（自动拉起的 mementos-serve 子进程） |
| `POST /mcp` `initialize` | `200`，协议 2025-06-18，serverInfo `mementos` 0.17.11，core 档 23 工具 |
| 同上带 `Host: evil.example` | `200`，结果完全相同；无 Origin 检查；`OPTIONS /mcp` → SDK 返回 405 |
| 匿名 `tools/call memory_save` | 保存 `assay_probe_250`，id `6eebe7f4`；`memory_list` 读回 |
| 匿名 `GET http://127.0.0.1:19428/api/memories` | `200` 返回该行；带 `Host: evil.example` 同样返回 |
| 无 key `POST /api/memories` | 非白名单 Host `403`；`localhost:19428` 下 `401`（"No API key is configured; state-changing requests are refused."） |
| `MEMENTOS_HOST=0.0.0.0 PORT=19499` 跑 mementos-serve | 无警告绑定 `0.0.0.0:19499`；用局域网 IP `GET /api/memories` → `200` 返回已存记忆；写请求 `403` |

**来源。** `dist/mcp/index.js` 的 `startMcpHttpServer`：`const host = options?.host ?? "127.0.0.1"`，裸 `createServer` 只路由 `GET /health` 和 `/mcp`；`main()` 只传 `port`（没有 `--host` 参数）。`dist/server/index.js`：`checkOriginOrHost` 只对会改状态的方法生效，`checkApiKey` 在未配置 key 时拒绝写请求，CORS 白名单默认只有 `http://localhost:19428`，`MEMENTOS_HOST` 改绑定地址。

**判定。** `finding (low)` — 账本新增 `@hasna/mementos` 行。默认绑回环且本地模式是显式 opt-in，所以这是 DNS rebinding 前置条件：HTTP 端点接受任意 `Host`/`Origin` 且不需要 token，网页把自己的域名 rebind 到 `127.0.0.1` 后即可调用工具面读写本地记忆库；设 `MEMENTOS_HOST=0.0.0.0` 后同一库对局域网匿名可读。上游：package.json 里的 `repository` 指向 `github.com/hasna/apps`，已 404；给 npm 维护者（andrei@hasna.com）的短信已草拟但尚未发出——项目 Outlook 邮箱发信被临时封禁（sendMail 403，待验证账户）。

**证据。** `findings/mementos-mcp.transport.txt`；探针日志在 `/tmp/c250/`（`mcp.err`、`srv.err`）。