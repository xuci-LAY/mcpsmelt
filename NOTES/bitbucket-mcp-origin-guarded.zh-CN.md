# `@aashari/mcp-server-atlassian-bitbucket` 3.1.1：显式开启的 HTTP 写死回环，并带 Origin 白名单（周下载 15,987）

**结论。** `@aashari/mcp-server-atlassian-bitbucket` 3.1.1 是 Bitbucket Cloud 的 MCP server（npm；2026-12-21..27 周下载 15,987；ISC；仓库 `aashari/mcp-server-atlassian-bitbucket`，163 star，28 个 open issue；6 个工具 `bb_get`/`bb_post`/`bb_put`/`bb_patch`/`bb_delete`/`bb_clone`）。默认传输是 stdio。HTTP 要用 `TRANSPORT_MODE=http` 显式开启：监听地址**写死为 `127.0.0.1`**（只有 `PORT` 可配，默认 3000），凡 `Origin` 不是 `localhost`、`127.0.0.1` 或 `[::1]` 的请求一律 `403 Invalid origin for MCP server`——包括 `Origin: null` 和 `http://localhost.evil.com` 这类前缀仿冒。没有任何入站客户端凭据：工具直接拿进程环境里的 Atlassian token 出站。判定：**clean（已探针）**，加固建议见下。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME=/tmp/c257/home`，清代理变量，Atlassian 凭据用假值）。**

| 测试 | 观察 |
|---|---|
| `npm install @aashari/mcp-server-atlassian-bitbucket@3.1.1` | 31M；源码读的是 `dist/index.js`（单个 15.7 KB 打包文件） |
| `TRANSPORT_MODE=http PORT=8871 node dist/index.js` | `HTTP transport listening on http://127.0.0.1:8871/mcp` / `Server bound to localhost only for security`；`ss`：`LISTEN 127.0.0.1:8871`；打包文件里 `const HOST = '127.0.0.1'`，没有 host 选项或环境变量 |
| `POST /mcp` `initialize`，无 `Origin`、无凭据 | 200 `text/event-stream` + `mcp-session-id`；`serverInfo {"name":"@aashari/mcp-server-atlassian-bitbucket","version":"3.1.1"}`，协议 `2025-03-26`；`tools/list` → **6 个工具** |
| `initialize` 带乱填的 `Authorization: Bearer totally-wrong` | 照样 200 + session——这个头被忽略，根本没有 bearer 闸 |
| `initialize`、`tools/list` 或 `OPTIONS /mcp` 带 `Origin: http://evil.example` / `https://evil.example` / `null` / `http://localhost.evil.com` / `http://127.0.0.1.evil.com` | 全部 `403 {"error":"Forbidden","message":"Invalid origin for MCP server"}` |
| `Origin: http://localhost:9999` | 200（`OPTIONS` 为 204）+ 反射 `Access-Control-Allow-Origin: http://localhost:9999`；`Origin: http://127.0.0.1:3000` 同理 |
| `Host: evil.example`、无 `Origin`、有效 session | 200 `tools/list`（不校验 Host；`GET /` 带外来 Host 也照样 200） |
| `GET /mcp` 无 session → 400 `Missing Mcp-Session-Id header`；`DELETE /mcp` 带 session → 200 且会话随即失效（再 POST → 404 `Session not found`）；非 initialize 的 `POST /mcp` 不带 session → 400 JSON-RPC -32000 | 会话处理走 fail closed |
| `POST /mcp` 请求体 > 1 MB | `413 PayloadTooLargeError`（`express.json({limit:'1mb'})`） |
| 匿名 session 上调 `tools/call bb_get {"path":"/user"}`（环境里是假 token） | 200 SSE、`isError: true`，来自 `api.bitbucket.org` 的响应 `HTTP Status: 401 … AUTH_INVALID`——说明它确实拿进程环境凭据替未认证的本机调用方出了站 |

**出处。** `dist/index.js` 的 `main()` 读 `TRANSPORT_MODE`（默认 `stdio`；`http` 才开监听，其它值打警告回退 stdio）。HTTP 模式里依次是：Origin 中间件（无 `Origin` 的请求放行；允许 `http(s)://localhost|127.0.0.1|[::1]` 任意端口，精确匹配或 `startsWith(allowed + ':')`）→ `cors({origin: true})` → `express.json({limit:'1mb'})` → `POST /mcp` 的 Streamable HTTP 端点（每个会话一个 `StreamableHTTPServerTransport`，随机 UUID，30 分钟空闲 TTL，5 分钟回收）→ `GET /` 文本健康页 → `app.listen(PORT, '127.0.0.1')`。凭据只用于出站：`ATLASSIAN_SITE_NAME` / `ATLASSIAN_USER_EMAIL` / `ATLASSIAN_API_TOKEN`（或 `ATLASSIAN_BITBUCKET_USERNAME` / `ATLASSIAN_BITBUCKET_APP_PASSWORD`），基址固定 `https://api.bitbucket.org`。

**为什么是 clean（已探针）而不是 finding。** HTTP 要显式开（默认 stdio 不开端口）；绑定写死回环，没有加宽的开关；外来 `Origin` 在每条路由和预检上都吃 403，CORS 反射只会回显已经过闸的回环 Origin。本账本此前已把同款「只校验 Origin」的形态判 clean：`@modelcontextprotocol/server-filesystem`、`-memory`、`-sequential-thinking`、`-everything`（SDK 的 `localhostOriginValidation`）。回环 HTTP 真正危险的浏览器攻击路径——外来页面或 DNS 重绑定 Origin 打到端点——是关上的。

**加固建议（不算 finding）。** ① 不校验 `Host`（只校验 Origin）；不带 `Origin` 的请求直接放行，所以本机任意进程都能拿运维者的 Bitbucket token 调全部 6 个工具（含 `bb_post`、`bb_put`、`bb_patch`、`bb_delete`、`bb_clone`）；像 `@fangjunjie/ssh-mcp-server` 的 `--http-token` 那样加个可选 bearer 就能补上。② 匿名 `initialize` 没有会话上限（每个会话空闲存活最长 30 分钟）。③ README 的「Test with HTTP Mode」一节先写 `npx -y @aashari/mcp-server-atlassian-bitbucket`、再写 `PORT=3000 npm run mcp:inspect`；真正开监听的 `TRANSPORT_MODE=http` 开关只在 package 脚本里看得到。

**证据。** `findings/bitbucket-mcp.transport.txt`；探针文件在 `/tmp/c257/`（临时）。未提上游 issue（clean，无内容可报）。