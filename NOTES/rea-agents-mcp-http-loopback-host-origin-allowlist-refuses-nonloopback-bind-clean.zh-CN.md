# `rea-agents` 7.2.0：`rea mcp --http` —— 默认回环、强制 `Host`/`Origin` 白名单、无 `--allowed-hosts` 时拒绝非回环绑定、无 CORS 头（clean，已实测）

**结论。** `rea-agents` 7.2.0（REA 逆向工程 CLI + MCP 服务器；npm；MIT；2026-07-12T12:46:31Z 起 39 个版本，7.2.0 发布于 2026-12-17T00:53:31Z；11,551 个文件，解包 209,872,602 B（含打包的 `node_modules`）；tarball 51,118,834 B，shasum `1f95845f…`，tarball sha256 `1c49ea2d…`；`bin` `rea`/`rea-agents` → `scripts/rea.mjs`；44 个运行时依赖；周下载 326,136；仓库 `morluto/rea` 公开、未归档、MIT、`has_issues: true`、根目录有 `SECURITY.md`）。其需显式开启的 Streamable HTTP 传输（`rea mcp --http`，路径 `/mcp`）默认绑 `127.0.0.1:0`，外部 `Host` 或 `Origin` 一律 403，非回环绑定除非运维方声明 `--allowed-hosts` / `MCP_ALLOWED_HOSTS` 否则拒绝启动，且不下发任何 `Access-Control-*` 响应头。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，取消代理；发布 tarball 解到 `tmp/c385/rea/src/package/`——自带 `node_modules`，无需 `npm install`；隔离 `HOME=tmp/c385/home`）**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c385/rea/npm.json`、`tmp/c385/rea/dl.json`、`tmp/c385/rea/pkg.tgz`） | 7.2.0 为最新（2026-12-17T00:53:31.670Z），2026-07-12T12:46:31.493Z 起 39 个版本；MIT；11,551 个文件，解包 209,872,602 B；shasum `1f95845f3b0074e257e7264658f7f6e2af0f739a`，tarball sha256 `1c49ea2d…`；`bin` `rea`/`rea-agents` → `scripts/rea.mjs`；engines node `^22.23.4 \|\| ^24.22.1 \|\| >=26.12.1`；44 个依赖含 `@modelcontextprotocol/server` 2.4.0；周下载 2026-12-23..29 = 326,136（54481/46162/42757/40428/41773/48543/51992；12-30 显示 0） |
| B | 仓库（`tmp/c385/rea/gh_repo.json`、`tmp/c385/rea/issue16160.json`） | `morluto/rea` 公开、未归档、MIT、517,414 星、122,291 fork、1,090 个 open issue、最后推送 2026-12-30T17:27:47Z、`has_issues: true`；根目录有 `SECURITY.md`（威胁模型写明：HTTP MCP 为明文、无客户端鉴权，会话 ID 不是鉴权边界，须留在可信环境）；open 设计 issue #16160 请求为 HTTP 传输加可选 bearer 令牌 |
| C | 静态（`dist/mcp/mcpHttpEndpoint-*.js`、`dist/mcp/mcpHttpArguments-*.js`、`dist/mcp/serveStreamableHttp-*.js`、`dist/server/http/listenHttpServer.js`） | `DEFAULT_MCP_HTTP_PORT = 0`；host 默认 `127.0.0.1`（否则 `MCP_HOST`），port 默认 `0`（否则 `MCP_PORT`），允许主机来自 `MCP_ALLOWED_HOSTS` 或 `--allowed-hosts`；`MCP_HTTP_PATH = "/mcp"`；`hostHeaderAllowlist()` = `localhost` 名 + 绑定主机，**仅当绑定地址是回环**；`serveStreamableHttp` 在路由前调用 `hostHeaderValidationResponse` / `originValidationResponse`；`listenHttpServer` → `server.listen({host, port, signal})` |
| D | 全新 `HOME` 下 `node scripts/rea.mjs mcp --http --port 39871`（`tmp/c385/probe.py` → `tmp/c385/probe_out.json`） | 11.4 秒后开始监听：`{"transport":"streamable-http","url":"http://127.0.0.1:39871/mcp","msg":"MCP transport listening"}`；`ss -ltnpH` → `LISTEN 127.0.0.1:39871`；带 `Host: 127.0.0.1:39871` 的 `POST /mcp` → 200 `text/event-stream`，无 `Access-Control-*` 头；`Host: attacker.test:39871` → 403 `Invalid Host: attacker.test`；`Origin: https://attacker.test` → 403 `Invalid Origin: attacker.test`；两者皆假 → 403；带外部 Origin 的 `OPTIONS /mcp` → 403；`GET /mcp` → 400 `Mcp-Session-Id header is required`；SIGTERM 后监听消失（`ss` 19） |
| E | 显式非回环（`tmp/c385/probe2.py` → `tmp/c385/probe2_out.json`） | `--host 0.0.0.0 --port 39872` → rc 1：`Refusing to serve 0.0.0.0 outside loopback without an operator-declared host allowlist; set MCP_ALLOWED_HOSTS (or --allowed-hosts) …`；`--host 0.0.0.0 --port 39873 --allowed-hosts 169.254.115.182` → `LISTEN 0.0.0.0:39873`；经 `169.254.115.182`：`Host: 169.254.115.182:39873` → 200 SSE initialize；`Host: 127.0.0.1:39873` → 403 `Invalid Host: 127.0.0.1`；`Origin: https://attacker.test` → 403 `Invalid Origin: attacker.test`；带外部 Origin 的 `OPTIONS` → 403 |
| F | 协议细节（`tmp/c385/probe3.py` → `tmp/c385/probe3_out.json`） | `initialize` → 200 `text/event-stream`，带 `Mcp-Session-Id` 头；`notifications/initialized` → 202；`tools/list` → 200，默认目录 **288 个工具**；`serverInfo {"name":"rea","version":"7.2.0"}`；同源 `Origin: http://127.0.0.1:39874` → 200 且**无** `Access-Control-*` 头；`OPTIONS` → 405 `allow: GET, POST, DELETE`；缺 `Accept: application/json, text/event-stream` 的 `POST` → 406；收尾后 `ss` 19 |

**出处。**

- `dist/mcp/mcpHttpEndpoint-*.js`：`overrides.host ?? "127.0.0.1"`、`overrides.port ?? 0`，`MCP_ALLOWED_HOSTS` 必须是裸主机名（不带 scheme 或端口）。
- `dist/mcp/serveStreamableHttp-*.js`：`hostHeaderAllowlist(host, bound)` 只在 `isLoopbackAddress(bound)` 时返回 `localhost` 名加已知名；非回环绑定必须有 `allowedHosts`（否则 `StreamableHttpHostAllowlistError` → 进程以 1 退出并打印上面的消息）；`originValidationResponse` 拒绝主机不在白名单内的任何 `Origin`。
- `dist/mcp/mcpHttpArguments-*.js` / `rea.mjs mcp --http --help`：`--host`、`--port`、`--allowed-hosts`（"Host/Origin names a non-loopback bind may serve … default MCP_ALLOWED_HOSTS, else the bind is refused"）；"The bound URL is logged as one JSON line on stderr."

**说明。**

- (1) clean（已实测）：默认回环 + 临时端口、`Host` 白名单（localhost / 127.x / 绑定主机）、`Origin` 白名单、不匹配时在任何 MCP 处理前 403、无 `Access-Control-*` 响应头、不放过预检（`OPTIONS` → 405 `allow: GET, POST, DELETE`）、未声明主机时硬拒绝绑定非回环。属 352/349 先例（回环 + Host 白名单 + 外部 Origin 403 + 无 CORS + 非回环拒启 → clean）。
- (2) HTTP 传输按设计没有客户端鉴权：`SECURITY.md` 写明 HTTP MCP 为明文、无客户端鉴权，会话 ID 不是鉴权边界，须留在可信环境。open 设计 issue（`morluto/rea#16160`，2026-12-03）提议加可选 bearer 令牌（`--http-token-file` / `REA_HTTP_TOKEN_FILE`），非回环绑定时要求令牌或显式 `--insecure-no-auth`；还提到第二次 `initialize` 会关闭现有会话（"session replaced"），回环上其他 OS 账号的本地进程可驱逐活跃会话。我们未验证会话替换行为，也未上报任何 issue。
- (3) 观察项：绑定 URL 以 pino JSON 行打印到 stderr；缺 `Accept` 回 406 JSON-RPC 错误；无 `Mcp-Session-Id` 的 `GET /mcp` 回 400。
- (4) 未实测：stdio MCP 传输；TUI（`--tui`）与 CLI（`--cli`）客户端；Windows/macOS；原生桥接（Ghidra/IDA/Hopper/Cutter）；`MCP_HOST`/`MCP_PORT` 环境变量覆盖；会话替换路径；真实浏览器 DNS 重绑定尝试。

**判定：clean (probed)。** 未提 issue。
