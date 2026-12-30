# `@profullstack/hqdesign` 0.1.0（`hqdesign serve`）：回环 Web 应用 + API + MCP 共用 `127.0.0.1:4747`，所有数据路由强制随机 bearer key，`/mcp` 回 `ACAO: *` 且预检在鉴权前 204，不校验 Host/Origin——clean (probed)（42/周）

**结论。** `@profullstack/hqdesign` 0.1.0 含 CLI、TUI、stdio MCP（`hqdesign mcp`）和可选的 HTTP 服务（`hqdesign serve`，默认 `127.0.0.1:4747`），一个进程同时提供 Web 应用、`/api/v1/*` 与 `POST /mcp`。npm；MIT；`0.1.0` 发布于 2026-12-15；35 个文件 / 解包 161,411 B，shasum `b07c97c2…`；bin `hqdesign` → `dist/cli.js`；node >=22；10 个依赖（`hono`、`@hono/node-server`、`@modelcontextprotocol/sdk` ^1.12.0、`zod`、`commander`、`@profullstack/css`、`@profullstack/hqtui`、`@profullstack/modern-css`、`@profullstack/ai-providers`）；仓库 profullstack/hqdesign 公开、MIT、0 star、创建于 2026-12-15、无 SECURITY.md。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm i @profullstack/hqdesign@0.1.0 --registry=https://registry.npmjs.org` 装进 `/tmp/c349/app`，104 个包；全新 HQDESIGN_HOME/HQDESIGN_CONFIG 下 `hqdesign serve -p 38481 --host 127.0.0.1`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 启动 + `ss`（`tmp/c349/probe2_out.txt`） | 只监听 `127.0.0.1:38481`（默认端口 4747、默认主机 127.0.0.1）；服务进程只拥有 1 个 LISTEN socket、共 1 个 TCP socket；全机监听 19 → 20 → 停后 19 |
| B | 静态读 `dist/server.js`（169 行） | `serverKey()` = `HQDESIGN_KEY` 环境变量，否则 `~/.config/hqdesign/key`（0600），否则 `crypto.randomBytes(24).toString('base64url')`；常量时间比较（`timingSafeEqual`）；`/api/v1/*` 中间件要求 `Authorization: Bearer` 或 `?key=`；`/mcp` 要求同一把 key；`dist/*.js` 任何地方都不读 `Host`/`Origin` |
| C | 无凭据探测（`tmp/c349/probe_out.txt`） | `GET /api/health` → 200 `{"ok":true,"name":"hqdesign","version":"0.1.0"}`；`GET /api/v1/ops` → 401；带 `Origin: http://evil.example` 的 `GET /api/v1/ops` → 401；`GET /` → 200（静态 Web 应用，5,402 B）；`GET /p/deadbeef/demo/index.html` → 404（预览 token 为 `sha256('preview:'+key)` 截取 24 字符） |
| D | `/mcp` CORS 与预检 | 带 `Origin: http://evil.example` 的 `OPTIONS /mcp` → **鉴权前 204**，带 `access-control-allow-origin: *` 与 `access-control-allow-headers: authorization, content-type, mcp-session-id, mcp-protocol-version`；无 key 的 `POST /mcp` → 401 `{"error":"unauthorized"}`，同样带 `ACAO: *` 与 `WWW-Authenticate: Bearer` |
| E | 带 key + 外部 Origin 调 `/mcp`（`tmp/c349/probe_out.txt` #6、#7） | `initialize` → 200 `text/event-stream`，serverInfo `hqdesign` 0.1.0，protocolVersion `2025-03-26`，instructions 约 700 字符，响应带 `ACAO: *`；`GET /mcp` → 405 `-32000 Method not allowed.` |
| F | 工具（`tmp/c349/probe2_out.txt`） | `tools/list` → 20 个工具：`styles, style_get, style_save, style_remove, kinds, prompt, projects, project_get, project_create, project_update, project_remove, generate, revise, auto, write, read, restore, lint, shoot, export`；`tools/call no_such_tool` → `isError:true`，文本 `MCP error -32602: Tool no_such_tool not found`；`tools/call styles` → 风格列表 JSON |
| G | Host 伪造 / query key | 带 `Host: evil.example` 的 `GET /api/health` → 200（不校验 Host）；`GET /api/v1/ops?key=<KEY>` → 200 |

**来源。**

- `dist/server.js` L20-31 `serverKey()`；L32 `same()` = `crypto.timingSafeEqual`；L43 预览 token `sha256('preview:' + key).base64url.slice(0, 24)`。
- L50-56 `app.use('/api/v1/*')`：`Authorization: Bearer` 或 `c.req.query('key')`；缺失或不符 → 401。
- L105-121 `GET /p/:token/:name/*`：校验预览 token 后 `sendFile`，带沙箱 CSP（`connect-src 'none'; form-action 'none'`）；L122-126 `/vendor/*` 与静态 Web 应用。
- L128-163：只有路径为 `/mcp` 的请求进入原生 handler：`ACAO: *`、allow-headers、`OPTIONS → 204` 在 bearer 校验之前、401 JSON + `WWW-Authenticate: Bearer`、非 POST → 405、POST → `StreamableHTTPServerTransport({sessionIdGenerator: undefined})` + `buildMcp()`。
- L164-167 `server.listen(o.port ?? 4747, o.host || '127.0.0.1')`；`dist/cli.js` `serve` 的 `--host` 默认 `127.0.0.1`，任何其他主机只打印 `listening beyond this machine: anyone with the key can design and delete projects`。
- `dist/mcp.js`：`McpServer({name:'hqdesign', version})` 注册 `ops` 全部操作；`hqdesign mcp` 走 `StdioServerTransport`。

**备注。**

- (1) clean，不是 finding：每个 `/api/v1/*` 与 `/mcp` 请求都必须带 key，key 是首次运行随机生成的 192 位值（0600 文件）——DNS 重绑定的页面或外部 Origin 拿不到 key 就读不到也调不动任何东西，且 API 路径不发 CORS 头。无鉴权面只有 `GET /api/health`（名称 + 版本）和静态 Web 应用外壳。
- (2) 观察项（非缺陷）：`/mcp` 每个响应（含 401 和鉴权前的 `OPTIONS 204`）都设 `Access-Control-Allow-Origin: *`，且未列 `Access-Control-Allow-Methods`；全包不校验 `Host`/`Origin`；key 也可通过 `/api/v1` 与 `/mcp` 的 `?key=` 查询参数传入；`--host 0.0.0.0` 只打印控制台警告就继续（数据路由仍需 key）。这些都绕不过 bearer key。
- (3) 未测：`generate`/`revise`/`auto`（需经 `@profullstack/ai-providers` 的模型 key）、`lint`/`shoot`（拉起 headless Chrome）、`write`/`project_create` 写路径；仓库无 SECURITY.md——无内容需要上报。

**判定：clean (probed)。** 默认仅回环、首次生成并在所有数据路由强制 bearer key（`timingSafeEqual`）、外绑有警告；`/mcp` 通配 CORS 与缺少 Host/Origin 校验已记录，但没有 key 不可利用。

**证据。** `findings/hqdesign.transport.txt`；探针 `tmp/c349/probe_out.txt`、`tmp/c349/probe2_out.txt`；registry `tmp/c349_npm.json`；GitHub `tmp/c349_gh_repo.json`；源码快照 `tmp/c349/src/package/`。`transport_surface.py` 第 163 条。
