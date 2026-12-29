# `@passionfroot/postgres-mcp` 0.4.1：默认 stdio 的 Postgres MCP，可选 `--http` 只绑回环、每个请求先查 Host、Origin 白名单、出回环强制令牌、`session_vars` 下拒绝 HTTP（4,953/周）

**结论。** `@passionfroot/postgres-mcp` 0.4.1 是带 Prisma 感知 schema 内省的 PostgreSQL MCP server（npm；MIT；2026-02-25 起 6 个版本，0.4.1 于 2026-12-07 发布；73 个文件，解包 298,909 B，tarball 81,695 B，sha256 `9da5cf3c…`；bin `postgres-mcp` → `dist/index.js`，ESM，无 engines；依赖 pg、zod、ssh2、smol-toml、postgres-array、node-sql-parser、@modelcontextprotocol/sdk ^1.30.0；声明的仓库 `Passionfroot/postgres-mcp` 在 GitHub 上 404，该组织只有 3 个公开仓库）。它默认走 stdio；显式 `--http`（Streamable HTTP）模式把传输面检查都做好了：默认只绑 `127.0.0.1:7803`；Host 白名单在其它所有分支之前生效（包括 `/health`）；Origin 白名单由该 Host 列表推导；非回环绑定没有 `--token` 直接拒绝；任一 source 带 `session_vars` 时启动即拒绝 HTTP 模式。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c329/app`；假 source 指向 `127.0.0.1:1`、`readonly = true`，一次性 HOME，端口 39401–39405）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 默认（不带 `--http`） | 无监听；stdio `initialize` → `postgres-mcp 1.0.0`，protocolVersion 2025-06-18，带 tools + resources 能力 |
| B | `--http --port 39401` | `ss` → 仅 `127.0.0.1:39401`；`GET /health` → 200 `{status:"ok", sessions:0}`；initialize → 200，返回 `mcp-session-id`，SSE 结果；`tools/list` → **2 个工具**（`execute_sql`、`search_objects`，描述 112 / 401 字符）；`DELETE` 会话 → 200，之后复用 → 404；伪造会话 → 404；无会话 `GET /mcp` → 400；未知路径 → 404 |
| C | B + 伪造头 | `Host: evil.example:39401` → `/mcp` 与 `/health` 均 **403 Invalid Host header**（即使从回环 socket 发）；`Origin: https://evil.example` → initialize 及带有效会话的 `tools/list` 均 **403 Invalid Origin header**；`Origin: null` → **403**；`Origin: http://localhost:39401` → 200；带伪造 Origin 的 `OPTIONS /mcp` → 400，任何响应都**没有 `Access-Control-*` 头** |
| D | `--http --token s3cr3t-tok --port 39402` | 无令牌 → **401 Unauthorized**；错令牌 → 401；对令牌 → 200；`/health` 无令牌 → `{status:"ok"}`，带令牌 → `{status:"ok", sessions:0}`，用 Basic 方案头 → 仍是 `{status:"ok"}`；有效令牌 + 伪造 Origin → 403；有效令牌 + 伪造 Host → 403 |
| E | `--http --host 0.0.0.0 --port 39403`（无令牌） | 监听前退出 1：“Refusing to bind 0.0.0.0 without --token…”；`ss` 为空 |
| F | `--http --host 0.0.0.0 --token … --port 39404` | `ss` → `0.0.0.0:39404`；用局域网 IP + `Host: <lan-ip>:39404` 访问，无令牌 → 401，带令牌 → 200；伪造 Host → 403；伪造 Origin → 403；`Origin: http://<lan-ip>:39404` → 200；`Host: 127.0.0.1:39404` → 200；局域网 `/health` 无令牌 → `{status:"ok"}` |
| G | 带 `role` + `session_vars` 的配置，`--http` | 退出 1：“Refusing to start in HTTP mode: session_vars set on tenant (app.tenant_id)…” |

**出处。**

- `dist/args.js`：默认 `--stdio`；`--http` 才开启；默认 `DEFAULT_HOST = "127.0.0.1"`、`DEFAULT_PORT = 7803`；`--host`、`--port`、`--token`、`--token-file` 或环境变量 `POSTGRES_MCP_HOST` / `POSTGRES_MCP_PORT` / `POSTGRES_MCP_TOKEN`。
- `dist/http.js` `startHttpServer`：`allowedHosts = [...reachableHostPorts(host, port), localhost:<port>, 127.0.0.1:<port>, [::1]:<port>]`（通配绑定时枚举本机非内部网卡与主机名）；`allowedOrigins` 为每个允许 Host 的 `http://` 与 `https://`；`isLoopbackHost` 且 `if (!isLoopback && !options.token) throw new Error("Refusing to bind … without --token")`；`isAuthorized` 双方 sha256 后 `timingSafeEqual`；请求处理函数先查 `isAllowedHost`，排在 `/health`、`/mcp` 之前；`/health` 对任何人回 `{status:"ok"}`，已授权才加 `sessions`；未知路径 → 404；未知会话 id → 404；无会话的非 POST → 400；无会话的非 initialize POST → 400；4 MiB body 上限（`readCappedBody`，413）；256 会话上限（503）；30 分钟空闲回收；`StreamableHTTPServerTransport({ sessionIdGenerator: () => randomUUID(), enableDnsRebindingProtection: true, allowedHosts, allowedOrigins })`；不设任何 `Access-Control-*` 头；`close()` 2 秒排空上限。
- `dist/index.js`：`assertHttpSafe(config)` 在任一 source 带 `role` 或 `session_vars` 时拒绝 `--http`（RLS 租户绑定）；HTTP 模式下未捕获异常与 rejection 只记日志不退出；SIGTERM/SIGINT 按 transport → 连接池 → 审计日志排空，8 秒硬兜底。
- 无 SECURITY.md（仓库 404）；没有可提的公开 tracker。

**备注。**

- （1）判定 clean (probed)：常见洞全部堵上——默认回环绑定、所有路径先查 Host、`/mcp` 查 Origin 白名单、非回环绑定必须有令牌、不反射 CORS、配置错误直接启动失败（`0.0.0.0` 无令牌、HTTP 下 `session_vars`）。
- （2）观察项而非问题：`initialize` 报 `serverInfo.version: "1.0.0"`，而包版本是 0.4.1（`dist/server.js` L12 写死）；`/health` 只看 Host 不看 Origin，未设令牌时跨源可拿到 `{status:"ok"}`（仅存活字段）；`OPTIONS /mcp` 落到 400 JSON-RPC 错误而非 405；只设令牌不加 `--host` 时回环也照样校验令牌（纵深防御）；npm 的 `repository` 链接指向公开不存在的 `github.com/Passionfroot/postgres-mcp`。
- （3）上游状态：MIT，2 名维护者，仓库未公开 → 无 tracker，未提 issue。
- （4）未测：任何真实 SQL（假 DSN 下 `search_objects` / `execute_sql` 只会返回连接错误）、Prisma schema 模式、SSH 隧道、审计日志、`--token-file`、会话上限与 4 MiB 上限、Windows/macOS、更早版本。

**判定：clean (probed)。** 可选 Streamable HTTP 默认只绑回环；Host 白名单排在 `/health` 与 `/mcp` 之前；Origin 白名单；出回环无令牌直接拒绝，有令牌仍查 Host+Origin；`session_vars` 下拒绝 HTTP。

**证据。** `findings/passionfroot-postgres-mcp.transport.txt`；探针 `tmp/c329/probe.py`；输出 `tmp/c329/probe_out.txt`；静态副本 `tmp/c329/scan/2023b88626/package/`；安装副本 `/tmp/c329/app/node_modules/@passionfroot/postgres-mcp/`。