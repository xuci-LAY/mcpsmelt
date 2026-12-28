# `@fangjunjie/ssh-mcp-server` 2.0.2：可选 HTTP 模式保持回环默认，外来 Host/Origin 直接 403（7,921/周）

**结论。** `@fangjunjie/ssh-mcp-server` 2.0.2（npm；2026-12-21 至 12-27 周下载 7,921 次）是一个以 stdio 为先的 SSH 工具 server（`--mcp-transport` 默认 `stdio`）。显式开启 `--mcp-transport http` 后，默认只监听 `127.0.0.1:3000/mcp`，匿名可以 `initialize`/`tools/list`（10 个工具：`execute-command`、`job-start`、`job-status`、`job-kill`、`job-list`、`upload`、`download`、`list-servers`、`read-file`、`write-file`）。与账本里若干被记为 `finding (low)` 的回环工具不同，它自带护栏：`Host: evil.example` → `403 Invalid Host`，`Origin: http://evil.example` → `403 Invalid Origin`，同源 `Origin: http://127.0.0.1:<port>` → `200`；设置 `--http-token` 后，缺失或错误 Bearer → `401`。即使绑 `0.0.0.0` 也仍拒绝外来 Host，并在启动日志里两条醒目警告：任何能访问该端口的客户端都能执行远程 SSH 命令、且没设 bearer token。

**我们跑过什么（2026-12-28，node 22.24.0，VM linux，隔离 `HOME`，清空代理环境变量）。** 占位 SSH 目标 `--host 127.0.0.1 --port 2222 --username probe --password probe`（不调用工具前不会真正连 SSH）：

| 运行 | 观察结果 |
|---|---|
| `--mcp-transport http --http-port 8881` | `ss` 只见 `127.0.0.1:8881`；日志：`http://127.0.0.1:8881/mcp` + 警告（无 bearer token、无命令白名单、无 allowedRemotePaths） |
| `initialize`（2025-06-18，无凭据，`Host: 127.0.0.1:8881`） | `200`，serverInfo `ssh-mcp-server` 2.0.2 |
| `tools/list` | `200`，10 个工具（见上） |
| `Host: evil.example` | `403 {"code":-32600,"message":"Invalid Host"}` |
| `Origin: http://evil.example`（合法 Host） | `403 {"code":-32600,"message":"Invalid Origin"}` |
| `Origin: http://127.0.0.1:8881` / `Host: localhost:8881` | `200` |
| `--http-host 0.0.0.0 --http-port 8882` | 绑定 `0.0.0.0:8882`；启动同时打印 `HTTP transport is listening on 0.0.0.0, which is not a loopback address...` 与 `no bearer token` 警告；局域网 IP 配 `Host: <局域网IP>:8882` → `200`；`Host: evil.example` → `403` |
| `--http-token s3cret --http-port 8883` | 无头 → `401`（带 `WWW-Authenticate: Bearer`），错误 Bearer → `401`，正确 Bearer → `200` |

**来源。** `build/core/http-server.js` 的 `handle()` 依次校验路径 → `headersDistinct.host`（必须只有一个值且落在 `allowedHostHeaders(config.host, localPort, localAddress)` 或 `config.allowedHosts` 中）→ `Origin`（只认 `http://<同一 authority>` 或 `config.allowedOrigins`）→ `authorized()`（Bearer 与配置 token 做 `timingSafeEqual`，未配 token 时放行）。通配绑定时允许的 Host 取自 socket 的 `localAddress`，不信任请求头。`build/index.js` 的 CLI 默认值：`--mcp-transport stdio`、`--http-host 127.0.0.1`、`--http-port 3000`、`--http-path /mcp`，`--http-token` 回退到 `SSH_MCP_HTTP_TOKEN`。

**判定。** `clean (probed)` —— 账本新增 `@fangjunjie/ssh-mcp-server` 行，transport surface 第 77 台。默认回环无 token 在启动时明示，非回环绑定另有一条明确警告，因此不提 issue。（该工具本身是远程 SSH 执行面：如果运维主动绑 `0.0.0.0` 又不设 `--http-token`，等于自行把命令执行暴露给局域网——启动日志已经把这件事说了两遍。）

**证据。** `findings/ssh-mcp-server.transport.txt`；探针材料在 `/tmp/c252/`（临时目录）。