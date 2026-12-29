# `@agimon-ai/po-logsink` 0.0.1-alpha.310：README 说 collector 只绑回环，实际监听全部网卡，无鉴权、任意 `Origin` 都回带凭据的 CORS（周下载 44,883）

**结论。** `@agimon-ai/po-logsink` 0.0.1-alpha.310 是 Po 的「Log sink MCP server with HTTP ingestion and AI analysis」（MIT；仓库 `AgiFlow/po` 的 `packages/tooling/po-logsink` 目录；bin `po-logsink` → `dist/cli.mjs`）。它的 MCP 传输是 stdio（`mcp-serve`，或 `start` 的 stdio 一侧；README 明说“不再提供旧的 HTTP/SSE MCP 传输参数”）；HTTP 监听来自遥测 collector（`start --http-only`、`http-serve`）。README 写着 *“The collector binds loopback.”*（collector 只绑回环）。在本 VM 上实测并非如此：`po-logsink start --http-only -p 7342 --in-memory` 打印 `HTTP Server: Running on http://localhost:7342`，但 `ss` 显示 `*:7342`（IPv6 通配、双栈），用本机 LAN IPv4 访问 `GET /health` 也返回 `200`。此外 Hono 应用用的是 `cors({ origin: e => e ?? null, credentials: true })`：任何 `Origin` 都会被原样回写为 `Access-Control-Allow-Origin: <Origin>` 并带 `Access-Control-Allow-Credentials: true`，`OPTIONS` 预检返回 `204`。全程没有任何客户端凭据。

**实测记录**（node v22.24.0，`HOME=/tmp/c283/home`，代理变量已清，`start --http-only -p 7342 --in-memory`，内存数据库）：

| 探测 | 结果 |
|---|---|
| `ss -ltnpH` | `LISTEN 0 511 *:7342 *:* users:(("node",pid=1090,fd=34))`（ss 19 → 20 → 19）；进程自己打印 `Running on http://localhost:7342` |
| `GET /health`（经 `127.0.0.1`、`[::1]`、本机 LAN IPv4 三种方式） | 均 `200 {"status":"healthy","service":"log-sink-mcp-http",…,"version":"0.0.1-alpha.310"}`（通配 socket 接受 IPv4） |
| `GET /health` 带 `Origin: http://evil.example` | `200`，`access-control-allow-origin: http://evil.example`，`access-control-allow-credentials: true` |
| `OPTIONS /logs`（`Origin: http://evil.example`，`Access-Control-Request-Method: POST`） | `204`，`access-control-allow-origin: http://evil.example`，`access-control-allow-credentials: true`，`access-control-allow-methods: GET,POST,OPTIONS`，`access-control-allow-headers: Content-Type,Accept,Authorization,x-agent,…,x-workflow-phase` |
| `POST /logs` 带 `Origin: http://evil.example` | `201 {"success":true,"count":1,"message":"Successfully inserted 1 logs"}` |
| `POST /logs` 不带 `Origin` | `201`，同样响应（不要任何凭据） |
| `GET /health` 带 `Host: evil.example:7342` | `200`（无 Host 校验） |
| `GET /api/logs` 带 `Origin: http://evil.example` | `200`，ACAO 回显；返回已存日志行（`id`、`timestamp`、`level`、`message`、`traceId` …） |
| `GET /api/stats`、`/api/services`、`/api/metrics` 带 `Origin: http://evil.example` | `200`，ACAO 回显（`{"totalLogs":2,…}`、`{"services":["c283-probe"],"total":1}`、metrics JSON） |
| `GET /`、`/dashboard`、`GET /api/traces` | `200 text/html`（dashboard 页面）、`404`、`404` |

bundle 里能看到的路由：`/`、`/health`、`/logs`、`/v1/logs`、`/v1/traces` 以及 `/api`（`/api/logs`、`/api/stats`、`/api/services`、`/api/metrics`）。

**成因（dist/cli.mjs）。** HTTP server 用 `@hono/node-server`（安装版本 2.1.12）的 `serve({ fetch: ce.fetch, port: O })` 启动，没传 `hostname`；该包的 `serve` 调 `server.listen(options?.port ?? 3e3, options.hostname, …)`，host 为 undefined 时 Node 监听通配地址（这里是双栈 `::`）。CLI 只有 `--port`、`--db-path`、`--in-memory`、`--http-only`/`--mcp-only`、`--config`、`--global`/`--instance`，**没有任何绑定地址参数**；而注册表元数据把 collector 记成 `host: "127.0.0.1"`。同一 bundle 里 CORS 写的是 `n.use('*', ie({ origin: e => e ?? null, credentials: true, allowMethods: ['GET','POST','OPTIONS'], allowHeaders: ['Content-Type','Accept','Authorization','x-agent',…,'x-workflow-phase'] }))`。

**为什么是 finding（medium）而不是 by-design。** README 确实警告 HTTP 应用“没有内置鉴权边界；没有独立管理的访问控制层就不要把 ingestion 或 dashboard API 暴露到公网。输入校验、限流和 CORS 不是授权”。但它同时把「collector 绑回环」当作本地性的保障，而进程没有任何办法让这句话成立。结果开箱即用就是：LAN 内可写可读；用户访问的任意网页也能通过回显凭据的 CORS 读 `GET /api/logs`（开了 `LOG_SINK_ALLOW_SENSITIVE_TELEMETRY` 时可能含 prompt / 工具载荷）并向 `POST /logs` 注入条目。`mcpo` 那条记为 by-design 是因为文档和 `SECURITY.md` 说明了开放 API 且默认绑定确实是 `127.0.0.1`，这里两条都不成立。修法：给 `serve()` 传 `hostname: "127.0.0.1"`（要出回环得显式 `--host` 并打印警告），并停止对任意 Origin 回显凭据。

**上游。** npm 的 `repository` 与 `bugs` 都指向 `github.com/AgiFlow/po`，带鉴权的 API 请求返回 `404`（私有或不存在，与之前 `@agimon-ai/po-mcp-proxy` 一行相同）；没有公开 issue 跟踪器，也摸不到 `SECURITY.md`。向维护者（`agiflow-ai <agiflow.ai@gmail.com>`）的上报仍待发——项目邮箱被封，草稿 `tmp/c283_po_logsink_mail_draft.txt`。

**证据。** `findings/po-logsink.transport.txt`；工作副本 `/tmp/c283/`（临时）。