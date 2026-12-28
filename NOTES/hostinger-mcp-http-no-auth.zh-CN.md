# `@hostinger/mcp` 13.2.0：`--http` 模式把 API token 放在一扇没锁的本地门后面（周下载 375,861）

**结论。** `@hostinger/mcp` 13.2.0 是 Hostinger 官方 MCP 包（npm；2026-12-21..27 周下载 375,861；MIT；仓库 `hostinger/mcp`）。默认传输是 stdio；显式 `--http` 模式（环境里没有 `HOSTINGER_API_TOKEN` 时拒绝启动）会在 `127.0.0.1:8100` 开一个 Streamable HTTP 监听，**不做任何入站鉴权、不校验 `Host`、不校验 `Origin`**，并且所有路由都回 `Access-Control-Allow-Origin: *`。任何能碰到这个端口的人——本机任意进程、用 README 自己的 `--http --host 0.0.0.0 --port 8150` 例子绑到局域网时（启动不打任何警告）的局域网设备、或本机浏览器里任意网页（JSON POST 的预检能过）——都能当 MCP 客户端用进程手里的 token 调 Hostinger API。HTTP 服务还在启动时只建**一个** `StreamableHTTPServerTransport`：第一个 `initialize`（无论来自谁）拿到 session id，之后所有 `initialize` 都是 `400 Invalid Request: Server already initialized`，进程不重启第二个客户端就进不来。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME`，清代理变量，假 `HOSTINGER_API_TOKEN`）。**

| 测试 | 观察 |
|---|---|
| `--http --port 8881`（默认 host） | `ss`：`LISTEN 127.0.0.1:8881`；日志：`Loaded 616 operations`、`7 tools`、`Listening on http://127.0.0.1:8881` |
| 不带 `HOSTINGER_API_TOKEN` 跑 `--http` | 打印 `HTTP transport requires the HOSTINGER_API_TOKEN environment variable` 后退出 |
| `GET /health`（带与不带 `Origin: http://evil.example`） | 200 `{"status":"ok","transport":"http"}`，带 `Access-Control-Allow-Origin: *` |
| `OPTIONS /`，`Origin: http://evil.example`，request-method POST | 204，`ACAO: *`、`Allow-Methods: GET,HEAD,PUT,PATCH,POST,DELETE`、`Allow-Headers: content-type, mcp-protocol-version` |
| `POST /` `initialize`，`Host: evil.example` | 200 `event: message`，`serverInfo hostinger-api-mcp 13.2.0`，发 `mcp-session-id: session-…`，`ACAO: *` |
| 同上，`Host: evil.example:8882` + `Origin: http://evil.example` | 200；外来 Host、外来 Origin 都被接受 |
| 带 session 的 `tools/list` | 200；7 个 meta 工具（`search`、`execute-read`、`execute-write`、`execute-destructive`、`multi-execute-*`），背后是 616 个编目 operation |
| `tools/call search {"query":"domain"}` | 200；从本地编目返回 operation 名（`domains_availability_check` 等），调用方无需任何凭据 |
| `tools/call execute-read vps_virtual-machines_list` | 服务端用 env token 去调 Hostinger API——只因测试 token 是假的才回 `HTTP 401: {"message":"Unauthenticated."}`；调用方没发任何 `Authorization` 头 |
| 初始化后不带 `mcp-session-id` 调 `tools/list` 或 `tools/call` | `400 Bad Request: Mcp-Session-Id header is required`（乱填 id → `404 Session not found`） |
| 同一进程第二次 `initialize` | `400 Invalid Request: Server already initialized`——单一共享 transport，第二个客户端进不来 |
| `--host 0.0.0.0 --port 8883` | `ss`：`LISTEN 0.0.0.0:8883`，日志只有 `Listening on http://0.0.0.0:8883`（无警告）；从非回环网卡地址发 `initialize`，带 `Host: evil.example:8883` + `Origin: http://evil.example` → 200 并拿到 session id |

**来源。** `@hostinger/mcp` 13.2.0 的 `src/core/runtime.ts`：`createApp()` 是 `app.use(cors())`（默认 `Access-Control-Allow-Origin: *`）；`startHttp(host, port)` 启动时建一个 `NodeStreamableHTTPServerTransport`，一个 `OPTIONS /{*splat}` 处理函数写 `Access-Control-Allow-Origin: *` + `GET, POST, PUT, DELETE, OPTIONS` + `Allow-Headers: Content-Type, Authorization, x-session-id`，一个 `GET /health`，以及 `app.post("/", async (req, res) => { res.header("Access-Control-Allow-Origin", "*"); … await httpTransport.handleRequest(req, res, req.body) })`；路由上没有任何 Host 白名单、Origin 校验或 bearer 校验。`startServer()` 默认值 `host: '127.0.0.1'`、`port: 8100`、`stdio: true`。README 的传输章节把 `npx -y @hostinger/mcp --http --host 0.0.0.0 --port 8150` 直接当复制粘贴例子，只提了一句 `--http` 需要 `HOSTINGER_API_TOKEN`。

**为什么是 finding (low) 而不是 clean。** 账本里的先例——`@larksuiteoapi/lark-mcp`、`opensearch-mcp-server-py`、`@roarkanalytics/sdk-mcp`——对「回环 HTTP MCP 无客户端鉴权、无 Host/Origin 校验」都判 low。这里 HTTP 是显式开启（`--http`）、默认只绑回环，且进程手里是能管域名、VPS、主机和账单的 Hostinger API token；通配 CORS 让这个 localhost 端点对网页预检也可达，而 `--host 0.0.0.0` 在文档里出现且启动无警告。不是默认模式问题：走 stdio 时不监听任何端口。能堵上它的做法：HTTP 路由加 bearer（至少无 token 时警告）、Host/Origin 白名单、工具响应不要 `*` CORS、非回环 `--host` 打警告、以及每会话一个 transport 而不是全局共享一个。

**上游。** `hostinger/mcp` 没有 `SECURITY.md`；唯一 issue 模板是 `[BUG]`。#50、#57、#84 是公开索要私下渠道的 issue，维护者在 #50、#57 的答复都是按负责任披露政策发 `security@hostinger.com`，而该政策的范围内域名列表不包含这个 npm 包（#57 里有报告者说 HackerOne 判其 out of scope）。本环境没有可用的私下渠道（GitHub API 无私下报案 mutation；项目邮箱暂不可用），因此已公开提 issue：**hostinger/mcp#87**（2026-12-28），附复现步骤并说明如维护者偏好私下渠道可挪走。

**证据。** `findings/hostinger-mcp.transport.txt`；探针文件在 `/tmp/c255/`（临时）。