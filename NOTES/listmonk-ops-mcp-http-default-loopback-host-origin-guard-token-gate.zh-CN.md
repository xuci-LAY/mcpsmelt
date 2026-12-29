# `@listmonk-ops/mcp` 0.25.3：147 个工具的 Listmonk server，默认回环 HTTP 带 Host/Origin 护栏，非回环绑定无令牌直接拒绝（339/周）

**结论。** `@listmonk-ops/mcp`（bin `listmonk-mcp`，Bun 运行时）是 Listmonk 的 MCP server，与常见纯 stdio 不同，它的**默认传输是 HTTP `localhost:3000`**。每个请求都先过 Host 护栏（只认回环，除非配置 `MCP_HTTP_ALLOWED_HOSTS`）、Origin 护栏（回环源或 `MCP_HTTP_ALLOWED_ORIGINS`；`Origin: null` 拒绝）以及可选的 `MCP_HTTP_AUTH_TOKEN` Bearer 闸；要绑非回环地址，启动时就必须同时配好令牌和两份白名单，否则直接拒绝启动。

**实测（2026-12-29，VM linux x86_64，bun 1.5.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `bun bin/listmonk-mcp.js --port 7391`（无 `MCP_HTTP_AUTH_TOKEN`、无 Listmonk 凭据） | 打一条缺 Listmonk 凭据的警告后启动；`ss` 仅 `[::1]:7391`；`GET /health` 200 `{"status":"ok",...}`；`GET /` 200 `tools_count: 147`；`Host: evil.example` → 403 `Forbidden host`（`/health` 同样 403）；`POST /mcp` 带 `Host: evil.example` → 403；`Origin: http://evil.example` → 403 `Forbidden origin`；`Origin: null` → 403；`Origin: http://localhost:5173` → 200 + `Access-Control-Allow-Origin: http://localhost:5173`；无 Origin → 200；`OPTIONS /mcp` 回环 Origin → 204 带 ACAO 与 `Allow-Methods: GET,POST,OPTIONS`；`OPTIONS /mcp` 外来 Origin → 403；`GET /mcp` → 405 `Allow: POST`；HTTP/1.0 不带 Host → 400；`Host: localhost:7391@evil.example` → 403；在 `[::1]` 监听上发 `Host: 127.0.0.1:7391` → 200 |
| B | 工具面（同 A） | `/tools/list` → 147 个工具，147 个全带 annotations（`readOnlyHint` 67、`destructiveHint` 47、`idempotentHint` 117、`openWorldHint` 108、`title` 147）；MCP `initialize` 200（`serverInfo listmonk-ops 0.25.3`，协议 2025-06-18）；无 Listmonk 凭据时 `tools/call listmonk_ops_health`、`listmonk_status` 正常工作；`listmonk_get_lists` → `isError: true` 带配置提示；`no_such_tool` → `isError: true` `Unknown tool: no_such_tool`（不是 -32602） |
| C | `MCP_HTTP_AUTH_TOKEN=secret-tok --port 7392` | 无认证 `GET /health`、`GET /` 200；无认证 `POST /mcp` → 401 + `WWW-Authenticate: Bearer realm="listmonk-ops-mcp"`；错 bearer → 401；`Bearer secret-tok` → 200；无认证 `POST /tools/list` 401、带令牌 200；无认证 `POST /mc%70`、`POST //mcp`、`GET /health/` → 401；`GET /%68ealth` → 200（解码后的公开 health 路径）；无认证 `OPTIONS /mcp` 回环 Origin → 204；`Authorization: Bearer `（空）与 `Bearer secret-tok extra` → 401 |
| D | 非回环绑定拒绝路径 | `--host 0.0.0.0` 无令牌 → 退出 1 `Refusing non-loopback MCP HTTP binding without MCP_HTTP_AUTH_TOKEN`；只配令牌 → 退出 1 `Non-loopback MCP HTTP binding requires MCP_HTTP_ALLOWED_HOSTS and MCP_HTTP_ALLOWED_ORIGINS`；无令牌只配 `MCP_HTTP_ALLOWED_HOSTS=foo.example` → 退出 1 `TypeError: MCP HTTP allowed hosts and origins require MCP_HTTP_AUTH_TOKEN`；`--port 99999` → 用法错误退出 1 |
| E | 全配：`--host 0.0.0.0 --port 7394` + 令牌 + `MCP_HTTP_ALLOWED_HOSTS=listmonk.internal` + `MCP_HTTP_ALLOWED_ORIGINS=https://ops.example` | `ss` → `0.0.0.0:7394`；`Host: localhost` 无认证 401、带令牌 200；`Host: evil.example` 带令牌 → 403；`Host: listmonk.internal` + `Origin: https://ops.example` + 令牌 → 200 + ACAO `https://ops.example`；允许的 Host + 外来 Origin → 403 |
| F | `--stdio`（stdio 传输） | `initialize` 正常（`serverInfo listmonk-ops 0.25.3`），`tools/list` 147 个工具，EOF 后退出 0，无监听端口 |

**出处。**

- `dist/index.js`：`transport` 默认 `http`（`--transport http|stdio`，`--stdio` 别名）；host = `--host` || `MCP_SERVER_HOST` || `localhost`；端口默认 3000；`MCP_HTTP_AUTH_TOKEN`、`MCP_HTTP_ALLOWED_HOSTS`、`MCP_HTTP_ALLOWED_ORIGINS` 只在 HTTP 传输下读取；通过 `Bun.serve({ port, hostname, fetch: this.app.fetch })` 启动（`dist/server.js` 的 `listen()`）；在 Node 下直接报错拒绝运行。
- `dist/server.js`：每个请求在路由前先跑 `validateHttpRequest()`——`requestHostname()` 解析 Host 头（缺失/畸形 → 403），非回环地址不在 `allowedHttpHosts` 内即拒；`Origin` 若存在必须是回环主机名或在 `allowedHttpOrigins` 里的 `http(s)` 源；设置 `httpAuthToken` 时，除 `OPTIONS` 与 `GET/HEAD /`、`/health` 外都必须 `Authorization: Bearer`（SHA-256 + `timingSafeEqual`），否则 401 带 `WWW-Authenticate`。`assertSecureHttpBinding()` 在非回环 host 缺令牌或任一份白名单时拒绝启动；构造函数拒绝无令牌却配白名单。`cors()` 只反射回环/白名单源。路由：`GET /health`、`GET /`、`POST /tools/list`、`POST /tools/call`、`POST /mcp`（`WebStandardStreamableHTTPServerTransport`，`enableJsonResponse`，无 session id），带 `bodyLimit` 请求体上限。
- `bin/listmonk-mcp.js`：`#!/usr/bin/env bun`。

**备注。**

- 默认姿态是回环 HTTP 且不带 Bearer 令牌：本机任意进程都能调用这 147 个工具（含 47 个 `destructiveHint` 写工具）——与其他无鉴权回环 server 同一姿态；Host + Origin 护栏挡住浏览器/DNS 重绑定，设 `MCP_HTTP_AUTH_TOKEN` 则加一层 Bearer 闸（行 C）。属运营者选择，`--help` 中有说明。
- 任何回环 Origin（任意端口）都被信任并反射进 ACAO——面向本机浏览器客户端的设计；非回环源必须进白名单。
- 运行时前提：需要带 `node:sqlite` 的 Bun（`@listmonk-ops/abtest` 静态 import `node:sqlite` 的 `DatabaseSync`）；本 VM 自带的 bun 1.3.3 启动即失败（`No such built-in module: node:sqlite`），bun 1.5.0 正常；Node 下报 `@listmonk-ops/mcp requires the Bun runtime`。仅环境观察。
- 上游 `imjlk/listmonk-ops`（MIT，3 star，0 fork，1 条 open issue，2026-12-18 推送）的 `SECURITY.md` 要求只走私下渠道（GitHub advisory 或邮件）——没有需要上报的缺陷。

**判定。** clean (probed)。

**证据。** `findings/listmonk-ops-mcp.transport.txt`；探针 `tmp/c311_probe.py`、`tmp/c311_probe_v4.py`，输出 `tmp/c311_probe_A.txt`、`tmp/c311_probe_B.txt`、`tmp/c311_probe_C.txt`；stdio 输出 `tmp/c311_stdio_out.txt`；工具名 `tmp/c311_tool_names.txt`。