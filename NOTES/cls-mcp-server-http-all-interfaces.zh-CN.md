# `cls-mcp-server` 1.4.1（腾讯云 CLS）：`TRANSPORT=http` 绑全网卡、token 默认不开、`Origin`/`Host` 从不校验（周下载 1,845）

**结论。** `cls-mcp-server` 1.4.1 是腾讯云 CLS（日志服务）官方 MCP 服务（npm；2026-12-21..27 周下载 1,845；Apache-2.0；仓库 `Tencent/cls-mcp-server`，21 star）。默认传输 stdio，什么端口都不开。显式 `TRANSPORT=http`（Streamable HTTP，无状态）或 `TRANSPORT=sse` 走 `app.listen(port)` **不带 host 参数**，于是监听 `*:3000`（全网卡）；而且**不校验 `Origin`、不校验 `Host`、没有任何 CORS 层**。`MCP_AUTH_TOKEN` 是可选的：没设时只打一行警告，然后所有路由和全部 **20 个工具**都匿名可用，这些工具用的是进程级的 `TENCENTCLOUD_SECRET_ID` / `TENCENTCLOUD_SECRET_KEY`。探针里从非回环地址请求 `/health` 回 200，带 `Origin: http://evil.example` 或 `Host: evil.example` 的 `tools/list` 也回 200。README 的 Security 章节写得很坦率（“authentication and network isolation are therefore the deployer's responsibility”），但它自己的 `.env` 示例把 `MCP_AUTH_TOKEN` 注释掉，Docker 示例 `-p 3000:3000` 也不带 token，且没有 `HOST` 环境变量能把监听收回到回环。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME`，清代理变量，假 `TENCENTCLOUD_SECRET_ID=AKIDdummy` / `SECRET_KEY=dummykey`）。**

| 测试 | 观察 |
|---|---|
| 不设 `TRANSPORT`（stdio） | stdin `initialize` → `serverInfo {"name":"cls-mcp-server","version":"1.4.1"}`，协议 2025-03-26；stderr `Started ... in stdio transport`；不开监听（`ss` 仍是 19 条基线） |
| `TRANSPORT=http PORT=8872`（无 token） | `ss`：`LISTEN *:8872`；日志：`[MCP] MCP_AUTH_TOKEN is not set. The HTTP/SSE endpoint is NOT authenticated. Do not expose it to the public internet...` 然后 `Started ... on port 8872`；`GET http://<非回环地址>:8875/health` → 200 `{"status":"ok"}` |
| `POST /mcp` `initialize`（无 `Authorization`） | 200 `text/event-stream`、`event: message`，serverInfo `cls-mcp-server 1.4.1`，协议 2025-03-26；无状态（`sessionIdGenerator: undefined`，带 `Mcp-Session-Id` 也会被忽略） |
| `POST /mcp` `tools/list` + `Origin: http://evil.example` | 200，完整 20 个工具（`SearchLog`、`DescribeLogContext`、`QueryMetric`、`DescribeAlarms`、`DescribeTopics`、`DescribeLogsets` 等）；不 403，也没有 `Access-Control-Allow-Origin` |
| `POST /mcp` `tools/list` + `Host: evil.example` | 200，完整 20 个工具 |
| `POST /mcp` `initialize` + `Authorization: Bearer wrong`（未配 token） | 200——该头被忽略 |
| `OPTIONS /mcp` 预检 `Origin: http://evil.example` | 200 `text/plain` `DELETE, GET, HEAD, POST`（Express 默认），没有任何 CORS 头 |
| `GET /mcp` / `DELETE /mcp` | 405 `Method not allowed in stateless mode.` |
| `POST /other`、`GET /`、http 模式下的 `GET /sse` | 404 HTML |
| `POST /mcp` 4 MB+ 请求体 | 413 HTML `PayloadTooLargeError` 页面，带 Node 栈和绝对安装路径（`/tmp/c258/i/node_modules/raw-body/index.js:163:17`） |
| `TRANSPORT=http PORT=8873 MCP_AUTH_TOKEN=secret-token-abc` | `POST /mcp` 无鉴权 → 401 `Unauthorized: missing or invalid bearer token.` + `WWW-Authenticate: Bearer realm="cls-mcp-server"`；`OPTIONS /mcp` 无鉴权 → 401；`POST /messages` 无鉴权 → 401；正确 `Authorization: Bearer secret-token-abc` → 200；`GET /health` 始终 200（文档已注明） |
| `TRANSPORT=sse PORT=8874`（无 token） | `ss`：`LISTEN *:8874`；`GET /sse` 无需凭据即开流（首事件 `event: endpoint`）并建会话；`POST /messages` 不带或乱填 `sessionId` → 400 `Session not found...`；`/health` → `{"status":"ok","activeSessions":0}` |

**来源。** `dist/index.js` 1.4.1：`startHttpServer()` → `const httpServer = app.listen(resolvedPort);`；`main()` 的 SSE 分支 → `app.listen(port);`（两处都没有 host；`PORT` 默认 3000，没有 `HOST` 环境变量也没有 `--host` 参数）。`createAuthMiddleware()` 读 `MCP_AUTH_TOKEN`，为空时警告并 `if (!token) return next();`；设了就用 `crypto.timingSafeEqual` 比较，除 `/health` 外一律 401 + `WWW-Authenticate`。`createHttpApp()` 是 `app.use(createAuthMiddleware())` + 一条 `POST /mcp`（每请求新建 `McpServer` 与无状态 `StreamableHTTPServerTransport`）+ `GET/DELETE /mcp` 405 + `GET /health`；`createSseApp()` 是同一中间件 + `GET /sse`（新建 `SSEServerTransport('/messages', res)`，30 秒心跳、5 分钟空闲超时）+ `POST /messages`。依赖含 `express ^5.1.0`、`@modelcontextprotocol/sdk ^1.32.2`；没有 `cors`，全文没有 Origin/Host 中间件。`safeEqual` 用 `timingSafeEqual`；20 个工具分属四个模块（日志检索、指标、告警、工具类）。

**为什么是 finding (low) 而不是 clean。** 先例：`@roarkanalytics/sdk-mcp`（显式 `--transport http` 无 OAuth → `app.listen(port)` 绑 `*:3000`、无 bearer、不校验 Host/Origin → finding low）和 `@hostinger/mcp`（`--http` + 无入站鉴权 + 不校验 Host/Origin → finding low）最接近；`mcporter`/`transcend` 判 by_design 是因为文档要求保持回环，而这里根本没有 host 选项。两条减轻情节让它停在 low 而不是 medium：http/sse 是显式开启（默认 stdio 什么都不开），且设了 `MCP_AUTH_TOKEN` 后除 `/health` 外每条路由都有正确护栏（401 + `WWW-Authenticate`，常量时间比较）。剩下的问题：运行时默认值与 README 的“部署方负责”模型相抵（绑全网卡且无法选回环；示例里 token 被注释掉）；从不校验 `Origin`，而 MCP Streamable HTTP 规范要求对无效 Origin 回 403；也从不校验 `Host`（本机 `localhost:3000` 场景仍给浏览器 DNS 重绑定留路）。未实测：`tools/call` 出站行为（只读型服务，只列了工具）。能堵上它的做法：默认 `app.listen(port, '127.0.0.1')` + 增加 `HOST` 环境变量（非回环时打醒目警告）、校验 Origin/Host、示例默认打开 token（或 fail-closed）、自定义 413 处理。

**上游。** `Tencent/cls-mcp-server` 1.4.1 没有 `SECURITY.md`、没有 issue 模板，提报时 0 条 open issue（5 条已关闭，无一条关于鉴权/绑定）。已公开提 issue：**Tencent/cls-mcp-server#29**（2026-12-28），附复现步骤、源码位置与修复建议，并说明如需私下渠道可挪走。

**证据。** `findings/cls-mcp-server.transport.txt`；探针文件在 `/tmp/c258/`（临时）。