# `apidog-mcp-server` 1.0.1：显式 SSE 模式默认回环且强制令牌鉴权（2,371/周）

**结论。** `apidog-mcp-server` 1.0.1（npm；ISC；查询于 2026-12-29 的最近一周 **2,371 次下载**；**无 `repository` 字段**；单个打包文件 `lib/index.js` 1.79 MB）是 Apidog 的 MCP 客户端。默认走 stdio，不开任何端口；显式 `--sse[=addr]` 模式启动 Express 服务，默认 `127.0.0.1:3001`。每个请求都要带令牌（取自 `Authorization: Bearer`、`x-mcp-token` 或 `?token=`），用 `crypto.timingSafeEqual` 比较；未给 `--sse-token`/`MCP_SSE_TOKEN` 时进程随机生成 64 位十六进制令牌并打印。没有令牌时 `/sse` 和 `/messages` 一律 401。`Host`/`Origin` 未校验，不返回 CORS 头，`--sse=0.0.0.0:<port>` 可无警告绑定全网卡，但令牌门仍然生效。判 clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，已清代理，`APIDOG_ACCESS_TOKEN=dummy --project-id=1`）。**

| 测试 | 结果 |
|---|---|
| 静态 `lib/index.js` | 默认 stdio（`StdioServerTransport`）；`--sse` 起 Express，默认 `host = "127.0.0.1"`、`port = 3001`，`pY()` 解析 `host:port`；令牌取 `--sse-token`/`MCP_SSE_TOKEN`，否则 `randomBytes(32)` 生成并打印；`GET /sse` 有令牌门，`POST /messages` 需有效令牌或已知 `sessionId`；无 Host/Origin 校验、无 CORS |
| `--sse=127.0.0.1:7342` | `ss` `127.0.0.1:7342`；stdout 打印生成的 64 位十六进制令牌。`GET /sse` 无令牌 / 错 Bearer / 错 `x-mcp-token` / `Host: evil.example` → **401** `{"error":"Unauthorized: a valid SSE token is required."}`；`POST /messages` 无鉴权 → 401；`POST /messages?sessionId=abc` 带 `Origin: http://evil.example` → 401 |
| 有令牌 + 外来 Origin | `GET /sse?token=<generated>` 带 `Origin: http://evil.example` → **200** `text/event-stream`，`event: endpoint` / `data: /messages?sessionId=<uuid>`，**无 `Access-Control-Allow-Origin`** |
| `--sse=0.0.0.0:7344` | `ss` `0.0.0.0:7344`（无警告）；生成令牌；`POST /messages` 无鉴权 → 401；`GET /sse?token=<generated>` → 200 |
| `--sse=127.0.0.1:7345 --sse-token=secret123` | 不再打印生成令牌；`GET /sse` → 401；`?token=secret123` → 200；`Authorization: Bearer secret123` → 200 |

**备注。**
- `Host`/`Origin` 未校验，但无令牌只能拿到 401，且响应不带 CORS 头，网页无法读取响应或在没有令牌时建立 SSE 流。
- `--sse=0.0.0.0:<port>` 会无警告暴露到所有网卡，令牌仍强制；查询串里的 `?token=` 会被接受，可能进入日志。
- 该包无 `repository` 字段，无上游 issue 渠道；本次也没有发现需要上报的缺陷。

**证据。** `findings/apidog-mcp-server.transport.txt`；解包目录 `/tmp/c277/apidog-mcp-server_1.0.1/package`。