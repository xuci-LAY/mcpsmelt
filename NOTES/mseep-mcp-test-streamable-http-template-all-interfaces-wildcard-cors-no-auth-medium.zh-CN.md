# `@mseep/mcp-test` 1.0.0：Streamable HTTP MCP 模板监听全网卡，`Access-Control-Allow-Origin: *` 且默认无鉴权（15/周）

**结论。** `@mseep/mcp-test` 1.0.0（npm；ISC；**周下载 15**，2026-12-21 至 12-27，`tmp/c329/scan.json`；维护者 `skydeckai`，npm 发布者 `mseep`；npm 元数据无仓库、无主页）是一个 MCP "Streamable HTTP Server Template"。其 bin `mcp-streamable-server` 启动 Express 应用时调用 `app.listen(PORT)`——不带 host 参数，Node 因此绑定 IPv6/IPv4 通配地址 `*:8123`（可用 `PORT` 或 `--port=` 改端口）。所有响应（包括 `OPTIONS` 预检）都带 `Access-Control-Allow-Origin: *`（可用 `CORS_ORIGIN` 改）。鉴权只是可选项：`MCP_AUTH_REQUIRED === 'true'` 才拦截 `POST /mcp`，默认 `validateApiKey` 直接返回 `true`。代码从不读取 `Host` 或 `Origin`。结果：用户访问的任何网页都能跨源调用本机服务的 `initialize`、`tools/list`、`tools/call` 并读取回复，局域网主机也能直接调用。

**实测（2026-12-30，vm linux x86_64，node v24.24.0，清空代理，`HOME=/tmp/c345/home`；`npm i @mseep/mcp-test@1.0.0 --ignore-scripts` 到 `/tmp/c345/app`，100 个包）。**

| 检查 | 观察 |
|---|---|
| 包 | 1.0.0，2026-06-22T06:39:38Z 发布（唯一版本）；ISC；7 个条目、解包 60,659 B，shasum `30d8f7a2571845e4e0774159cee5be284cd4a730`；bin `mcp-streamable-server -> build/index.js`；依赖 `@modelcontextprotocol/sdk ^1.11.4`、`dotenv ^16.4.5`、`express ^5.1.0`；15/周 |
| 静态 | `build/index.js` L38-60 `validateApiKey`：`const authRequired = process.env.MCP_AUTH_REQUIRED === 'true'; if (!authRequired) return true;`；L98-112 CORS 中间件：`res.header('Access-Control-Allow-Origin', process.env.CORS_ORIGIN || '*')`、`Allow-Methods: GET, POST, OPTIONS`、`Allow-Headers: Content-Type, mcp-session-id, Authorization`、`OPTIONS -> 200`；L134 `app.listen(PORT, ...)`；全文不读 `Host` / `Origin` |
| 监听 | `ss` 19 -> 20；`LISTEN *:38451`（通配，双栈）；stdout `MCP Streamable HTTP Server listening on port 38451`，stderr 为空 |
| `GET /` 带 `Host: evil.example:38451` | 200，`Access-Control-Allow-Origin: *`，状态 JSON |
| `OPTIONS /mcp` 带 `Origin: http://evil.example` | 200，`ACAO: *`，`Allow-Headers: Content-Type, mcp-session-id, Authorization` |
| `POST /mcp` initialize，`Origin: http://evil.example`，无凭据 | 200，`ACAO: *`，协议 2024-11-05，`serverInfo mcp-server 1.0.0` |
| `POST /mcp` tools/list，`Origin: http://evil.example`，无凭据 | 200，`ACAO: *`，2 个工具：`get-alerts`（state）、`get-forecast`（latitude, longitude） |
| 非回环网卡 | 经 VM eth0 IP `GET /` -> 200 |
| `MCP_AUTH_REQUIRED=true`（重启） | 无 Authorization 的 `POST /mcp` -> 401；`GET /`（中间件跳过）-> 200 |
| 清理 | SIGTERM；`ss` 回 19 |

**来源。** npm 1.0.0 tarball `build/index.js` L38-60（`validateApiKey` / `authMiddleware`）、L92-97（请求日志把 `req.headers` 连 Authorization 一起打到 stdout）、L98-112（CORS）、L134-136（`app.listen(PORT)`）。`build/server.js` L6-7：工具请求 `WEATHER_API_BASE_URL`（默认 `https://api.weather.gov`）。

**说明。** (1) 判定是结构性的：暴露的工具只是模板自带两个天气查询（`get-alerts`、`get-forecast`），泄露面小；但模板示范的写法是"通配绑定 + 通配 CORS + 鉴权可选默认关"，运维若把 `WEATHER_API_BASE_URL` 指向别处，该端点就是无鉴权、可跨源触发的 `fetch()` 原语。(2) `OPTIONS` 在鉴权前即返回 200，`GET /` 按设计跳过鉴权。(3) 观察项：每个请求都把全部请求头（含 `Authorization`）打进 stdout。(4) npm 元数据无仓库、无主页；维护者 `skydeckai`，发布者 `mseep`（镜像 scope）；没有公开追踪地址，未提 issue。(5) 未测：对真实 NWS API 的 `tools/call`、Cloudflare Workers 入口（`worker.js`，同样硬编码 `ACAO: *` 无鉴权）、`MCP_SESSION_HEADER_NAME`、流式 GET 行为。

**判定：finding (medium)** —— `@mseep/mcp-test` 1.0.0：Streamable HTTP 模板绑定全网卡、跨源返回 `ACAO: *`，且不设 `MCP_AUTH_REQUIRED=true` 就没有鉴权。未上报：npm 元数据无仓库。

**证据。** `findings/mseep-mcp-test.transport.txt`；`tmp/c345/probe1.sh` -> `probe1_out.txt`；静态 `tmp/c345/mseep/package/`；npm 元数据 `tmp/c345/npm.json`；扫描 `tmp/c329/scan.json`。
