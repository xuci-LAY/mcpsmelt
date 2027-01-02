# mcp-firebird 2.13.0 — HTTP 安全层做得相当细，但默认 HTTP/Docker 路径仍是 0.0.0.0 无鉴权 + 通配 CORS，且 `/health` 被 Bearer 鉴权挡住（finding，low）

**结论：** finding（low）——在 Linux 上用 Node v22.24.0 对 npm tarball 实测。这个包自带双模 HTTP 防护：`MCP_HTTP_SECURITY_MODE=strict` 确实扎实（只绑 `127.0.0.1`、Host 白名单、鉴权前校验 Origin、无 CORS、非回环 `HTTP_HOST` 未带 `MCP_ALLOW_REMOTE=true` 和 `MCP_ALLOWED_HOSTS` 时直接启动失败），`FIREBIRD_API_KEY` 的 Bearer 校验用 `timingSafeEqual`。但**默认**模式（`compat`）绑 `0.0.0.0`、`Access-Control-Allow-Origin: *`、不校验 Host/Origin，并在 `FIREBIRD_API_KEY` 为空时（随包 `Dockerfile` 里正是空串）允许任意网络对端或本地浏览器里的任意网页建立会话、列出 32 个工具并调用数据库工具。另外 `GET /health` 挂在 Bearer 中间件之后，设了 key 就返回 401，随包 `docker-compose.yml` 的 healthcheck 必然失败。无 SECURITY.md、PVR 关闭 → 已提公开 issue。

## 是什么

- npm `mcp-firebird` 2.13.0——Firebird 数据库 MCP 服务（查询、元数据、存储过程、触发器、事件、索引建议）。MIT，ESM（`"type":"module"`），`bin` `mcp-firebird` → `dist/cli.js`，`main` `dist/index.js`，engines `node >=20.19.0`。依赖：`@modelcontextprotocol/node ^2.1.2`、`@modelcontextprotocol/server ^2.4.0`、`@modelcontextprotocol/server-legacy ^2.4.0`、`cors ^2.8.5`、`dotenv ^16.4.7`、`express ^5.2.1`、`minimist ^1.2.8`、`node-firebird ^1.1.5`、`url-pattern ^1.0.3`、`zod ^4.6.7`。共 293 个版本；首个 2025-03-21T02:53:34Z，2.13.0 发布于 2026-10-29T17:14:54Z。65 个文件，`dist.unpackedSize` 450,162 B（盘上 491,122 B）；tarball 113,252 B，sha1 `75f1c6326febbfa42f89df2c0bf7ed28ba8edad3` = `dist.shasum`，sha256 `27cfa5a238600af7eb71fee9f9cf2d106b8e8fab0c7700907c47473f670859db`。周下载 2026-12-25..31 = **1,156**（28/38/579/199/213/59/40）。32 个工具。
- 上游仓库 `PuroDelphi/mcpFirebird`（README/badge 指向；npm 元数据里没有 `repository` 字段）：公开、MIT、76 star、29 fork、`main`、has_issues true、未归档、创建 2025-03-24T03:11:20Z、最后推送 2026-10-29T17:16:04Z、树 219 项（`docs/`、`src/__tests__/security/`、Dockerfile/compose 多不在 npm tarball 里）。无 `SECURITY.md`（根/.github 404）、**PVR enabled=false**。41 条 issues/PR，**0 条 open**；无一覆盖本报告。仓库里的 Dockerfile（blob `a68b8e02…`）与随包发布的完全一致。

## 传输面（静态，`dist/`）

- **传输选择**（`dist/cli.js` → `dist/server/index.js`）：`TRANSPORT_TYPE` 默认 `stdio`（`serveStdio`）。`http`/`sse`/`unified` 都走 `createHttpApplication` 并 `http.app.listen(port, config.host)`；默认端口 `3003`（`PORT`/`HTTP_PORT`/`SSE_PORT`）。`dist/http-entry.js`（非 bin）把 `TRANSPORT_TYPE` 默认设为 `http`。
- **监听主机/模式**（`dist/security/config.js` 的 `loadHttpSecurityConfig`）：`MCP_HTTP_SECURITY_MODE` 默认 `compat`；`host = HTTP_HOST || (strict ? '127.0.0.1' : '0.0.0.0')`。compat 下除非 `MCP_ALLOW_REMOTE=false` 否则允许非回环；strict 下非回环必须同时给 `MCP_ALLOW_REMOTE=true` 和 `MCP_ALLOWED_HOSTS`，否则抛错。`allowedHosts` 默认 `[]`（compat）或 `['localhost','127.0.0.1','[::1]', host]`（strict）；`allowedOrigins` 默认 `['*']`（compat）或 `[]`（strict）。
- **中间件顺序**（`dist/server/http-server.js`）：`createRequestOriginMiddleware` → `cors(buildCorsOptions)`（compat 为 `*`，strict 为 `false`）→ OAuth 发现路由（仅 oauth2 模式）→ `express.json({limit:'1mb'})` → `createBearerAuthMiddleware(FIREBIRD_API_KEY || FB_API_KEY)` → 各路由。也就是说鉴权在 body 解析**之后**，`OPTIONS` 直接放行。
- **Bearer 中间件**（`dist/server/http-security.js`）：未配置 key 直接 `next()`（匿名）；配了 key 则 `Authorization: Bearer <key>` 用 `crypto.timingSafeEqual`（先比长度）校验；缺 → 401 + `WWW-Authenticate: Bearer`；错 → 403；`oauth2` 授权模式则向 HTTPS introspection 端点校验。
- **路由**（`http-server.js`、`sse.js`、`streamable-http.js`）：`GET /` → `{"status":"healthy"}`；现代 `createMcpHandler` 在 `POST /mcp`（另有旧版 Streamable HTTP 路由与 SSE 路由：`GET /sse`、`POST /messages`、`GET /health`）。`/`、`/health`、`/sse`、`/mcp` **全部**挂在 Bearer 中间件之后。
- **Docker**（`Dockerfile`，与上游一致）：`ENV TRANSPORT_TYPE=http`、`ENV HTTP_PORT=3003`、`ENV FIREBIRD_API_KEY=""`、`EXPOSE 3003`、`USER node`、`CMD ["node","dist/cli.js","--use-native-driver"]`。`docker-compose.yml` 示例反而更严（`FIREBIRD_API_KEY: my_secure_token_123`、`MCP_HTTP_SECURITY_MODE: strict`、`HTTP_HOST: 0.0.0.0`、`MCP_ALLOW_REMOTE: "true"`、`MCP_ALLOWED_HOSTS: localhost,127.0.0.1,mcp-firebird`，端口映射 `127.0.0.1:3003:3003`），但 healthcheck 是 `wget --spider -q http://localhost:3003/health`。
- **文档**：`README.md` 写了 CORS 默认 `*`；`docs/security.md` 明确描述 compat 默认（绑 `0.0.0.0`、非 cookie 通配 CORS、无 Host 白名单、启动告警、勿暴露无鉴权数据库访问），但 README 里 `docker run -p 3003:3003` 的 SSE 示例与 `npx mcp-firebird --transport-type http/unified …` 示例既没设 key 也没开 strict。
- **工具**：32 个、全部带 annotation，包括 `execute-query`、`execute-batch-queries`、`get-table-data`、`subscribe_to_event`。

## 动态探测（Node v22.24.0，对 tarball `npm install --omit=dev`，node_modules 56 MB）

- **A. 默认 HTTP 无 key**（`TRANSPORT_TYPE=http node dist/cli.js --transport-type http --http-port 9441`）：`LISTEN 0 511 0.0.0.0:9441`；stderr 一行 WARN（HTTP compatibility mode preserves historical network/CORS defaults…）。无 `Authorization` 的 `POST /mcp` `initialize` → 200 SSE 并发 `mcp-session-id`，`Access-Control-Allow-Origin: *`。带 `Origin: http://evil.example` → 200 且 `ACAO: *`；带 `Host: evil.example` → 200；evil Origin 的 `OPTIONS` → 204 + `ACAO: *`；无鉴权 `GET /sse` → 200 `text/event-stream`。`tools/list` → 32 个工具；`tools/call get-database-info` → JSON-RPC 结果 `DATABASE_CONNECTION_ERROR Connection refused at 127.0.0.1:1`（调用确实到达配置的 Firebird 端点）。
- **B. compat + key**（`FIREBIRD_API_KEY=sekret123 … --api-key sekret123`，端口 9447；客户端 token 不匹配时 CLI 拒绝启动）：仍 `LISTEN 0.0.0.0:9447`；无 token → 401 `WWW-Authenticate: Bearer`；错 token → 403；对 token → 200（仍带 `ACAO: *`，evil Origin 仍 200）。`GET /health` → **401**，`wget --spider -q` 退出码 **6**。
- **C. strict**（端口 9443）：只 `LISTEN 127.0.0.1:9443`；普通 initialize 200 且无 CORS 头；`Host: evil.example` → 403 `Invalid Host header`；`Origin: http://evil.example` → 403 `Invalid Origin header`；`Origin: http://localhost:5173` → 403（strict 需显式白名单）；无 key 时 `/health` 200、wget rc 0。
- **D. strict + `HTTP_HOST=0.0.0.0`** 不给白名单 → 拒绝启动（“Non-loopback HTTP_HOST requires MCP_ALLOW_REMOTE=true and MCP_ALLOWED_HOSTS” / “Remote HTTP exposure requires an explicit MCP_ALLOWED_HOSTS list”）。
- **E. Docker 默认**即上面静态读到的：镜像内置环境变量就是 A 场景、端口 3003。

## 缺陷（low）与观察项

1. **默认 HTTP 家族传输与随包镜像：无鉴权 `0.0.0.0` + `ACAO: *` + 不校验 Host/Origin。** 不带 key 直接 `--transport-type http|sse|unified`，或按 README `docker run -p 3003:3003` 跑随包镜像，就把 32 个数据库工具暴露给网络；且因 `ACAO: *` 且不校验 Host/Origin，本地运行时任意网页也能访问。压到 low 的因素：启动 WARN、`docs/security.md` 明文写的 compat 段落、实测与文档一致且可以 fail-closed 的 strict 模式、compat 下配 key 也能强制 401/403/200。已连同具体修改方向上报（镜像默认 strict 或回环；compat 非回环绑定且无 key 时拒绝启动；修 README `docker run` 示例；把 `express.json` 挪到鉴权之后）。
2. **`GET /health` 在 Bearer 鉴权之后，导致随包 compose 的 healthcheck 必然失败。** 设了 `FIREBIRD_API_KEY` 后 `/health` 返回 401（`wget --spider -q` rc 6），于是 compose 推荐的加固配置下容器永远 `unhealthy`。建议：`GET`/`HEAD /health` 免鉴权，或 healthcheck 带 key。
3. 公开 issue：https://github.com/PuroDelphi/mcpFirebird/issues/48 （2027-01-02 提交，匿名 HTML 200，提交时 0 评论）。已在 issue 末尾表示可按维护者选定的方向补带测试的 PR。
