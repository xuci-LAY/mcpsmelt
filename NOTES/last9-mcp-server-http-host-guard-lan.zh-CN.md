# `@last9/mcp-server` 0.28.0：`--http --host 0.0.0.0` 用服务器自己的组织令牌提供 115 个零鉴权工具，且 Go SDK 的 Host 防护只对回环连接生效（800/周）

**结论。** `@last9/mcp-server` 0.28.0 是 Last9 的 MCP server，覆盖日志、链路、指标、告警与仪表盘（npm；2026-12-21..27 周下载 800；Apache-2.0；仓库 `last9/last9-mcp-server`，64 star，2026-12-29 仍在推送，Issues 开放，无 `SECURITY.md`；5 文件 / 120,833 B；npm 的 `bin/cli.js` 只是包装器，`postinstall` 从 GitHub release `v0.28.0` 下载 Go 二进制，sha256 `ffee5aad2a00c7d33cfc5ef7bc66de58ffa8c42d56f4c10e746e950ba8c6f831`；二进制 `Version: 0.28.0`，commit `26b38434453c28202bb89179669ffd37d94c7332`，基于 `github.com/modelcontextprotocol/go-sdk v1.9.0`）。默认 stdio，不开任何端口。HTTP 模式需显式开启（`--http` / `LAST9_HTTP=true`，`--host` 默认 `localhost`，`--port` 默认 8080）。默认回环绑定下，官方 Go SDK 的 DNS 重绑定防护会拒绝外来 `Host`（403 `Forbidden: invalid Host header`）。但：(1) `--host 0.0.0.0` / `LAST9_HOST=0.0.0.0` 只打一行日志就绑定全部网卡，且当请求到达的非回环地址时 SDK 防护被跳过（`Host: evil.example` → 200，115 个工具）；(2) 默认 shadow 模式（`LAST9_MCP_USER_TOKEN_FALLBACK` 未设 → 开）下端点完全没有入站鉴权，所有工具调用都用服务器的 `LAST9_REFRESH_TOKEN` 访问令牌执行；(3) 任何绑定下都不校验 `Origin`。README 从未提到 `--host`、`LAST9_HOST` 或 `0.0.0.0`。

**实测（2026-12-29，VM linux x86_64，node 22.24.0，HOME/cwd 隔离在 `/tmp/c290`，清代理，无真实 Last9 凭据）。** 二进制启动必须提供 JWT 格式的 refresh token，且其 `aud[0]` 是 API 主机（启动时会请求 `/api/v4/oauth/access_token`，再 `GET /api/v4/organizations/<slug>/datasources`），因此探针在本机起了一个 mock OAuth/API 服务 `https://127.0.0.1:7399`（自签证书用 `SSL_CERT_FILE` 信任，`aud = https://127.0.0.1:7399`，`organization_slug = demo-org`），`LAST9_REFRESH_TOKEN` 指向它。全程没有请求离开 VM 去访问 Last9。

| 运行 | 观察 |
|---|---|
| stdio（`initialize`，不带 `--http`） | `serverInfo` `io.github.last9/last9-mcp-server` 0.28.0，协议 2025-06-18；运行期间 0 个 `last9-mcp` 监听 |
| `LAST9_HTTP=true LAST9_PORT=7361`（不传 `--host`） | 日志 `🚀 MCP server listening on localhost:7361`；`ss`：`LISTEN 127.0.0.1:7361` |
| `POST /mcp` `tools/list`，无 `Authorization`、无 `Origin` | 200 SSE —— **115 个工具**，其中 29 个是写动词开头的名字（`create_*`、`update_*`、`patch_*`、`delete_*`、`set_*`、`mute_*`、`acknowledge_*`、`reassign_*`、`attach_*`、`detach_*`、`run_*`、`send_feedback`） |
| `POST /mcp` `tools/list` + `Origin: http://evil.example` | 200，115 个工具，任何响应都不带 `Access-Control-Allow-Origin` |
| `Host: evil.example` / `localhost.evil.example:7361` / `192.168.1.10:7361`（回环连接） | 403 `Forbidden: invalid Host header "…"` |
| `Host: localhost:7361` / `127.0.0.1:7361` / `127.0.0.2:7361` / `[::1]:7361` | 200 |
| `tools/call get_current_time`，无 `Authorization` | 200 返回（`now` 2026-12-29T04:41:16Z）；日志 `user_token_shadow result=missing method=tools/call tool=get_current_time` |
| `tools/call list_datasources`，无 `Authorization` | 200 返回——启动时用服务器令牌取到的数据源（`demo-ds`） |
| `tools/call get_current_time` + `Authorization: Bearer not.a.jwt` | 200 返回；日志 `user_token_shadow result=malformed`（shadow 模式不拒绝） |
| `OPTIONS /mcp`（预检，`Origin: http://evil.example`） | 405 `Method Not Allowed`，无 CORS 头 |
| `Content-Type: text/plain` / `application/x-www-form-urlencoded` / 缺失 | 415 `Content-Type must be 'application/json'` |
| `Accept` 只带 `application/json` | 400 `Accept must contain both 'application/json' and 'text/event-stream'` |
| 畸形 JSON / 3 MB 请求体 | 400 `malformed payload: unmarshaling jsonrpc message: …`（纯文本，回显请求体开头） |
| `GET /mcp`（`Accept: text/event-stream`） | 405 `Method Not Allowed` |
| `GET /health` | 200 `{"server":"last9-mcp","status":"healthy","version":"0.28.0"}` |
| `GET /server-card` | 200 `application/mcp-server-card+json`，`Access-Control-Allow-Origin: *`（仅静态元数据） |
| `LAST9_MCP_USER_TOKEN_FALLBACK=false`，`tools/call` 无令牌 | 200 SSE，工具错误 `user token required: send a Last9 access token in _meta.last9_user_token or an Authorization: Bearer header`（`isError:true`）；`tools/list` 仍 200 |
| `LAST9_HOST=0.0.0.0 LAST9_PORT=7364`，经 VM 非回环 IPv4 `169.254.114.138` 访问 | `ss`：`LISTEN *:7364`；`Host: evil.example:7364` + `Origin: http://evil.example` → **200，115 个工具**；`Host` 为 LAN IP + 外来 Origin → 200 |
| `LAST9_HOST=0.0.0.0 LAST9_PORT=7362`，经 `127.0.0.1` 访问且 `Host: evil.example:7362` | 403（本端地址是回环时防护仍生效） |
| SIGTERM | 端口关闭，`ss` 回到 19，cwd/HOME 无残留 |

**源码位置。** `main.go` `SetupConfig`：`fs.BoolVar(&cfg.HTTPMode, "http", false, …)`、`fs.StringVar(&cfg.Port, "port", "8080", …)`、`fs.StringVar(&cfg.Host, "host", "localhost", "HTTP server host")`（`ff` 环境变量前缀 `LAST9`，故 `LAST9_HTTP` / `LAST9_PORT` / `LAST9_HOST` 等价于同名参数）；`userTokenFallbackFromEnv()` 除 `false`/`0`/`no` 外一律为 true。`http_server.go` `Start()`：`Addr: h.config.Host + ":" + h.config.Port`，普通 `http.Server`，没有 Origin/Host 中间件，也没有非回环绑定警告。`streamableOptions()` → `&mcp.StreamableHTTPOptions{Stateless: true, MaxRequestBodyBytes: maxRequestBodyBytes, PropagateRequestCancellation: true}`——`CrossOriginProtection` 为 nil，`DisableLocalhostProtection` 为 false。`go-sdk v1.9.0` `mcp/streamable.go` L363-370：`if util.IsLoopback(localAddr.String()) && !util.IsLoopback(req.Host) { 403 }`——本端地址不是回环时条件恒假。`main.go` `toolsetServerBuilderWithSharedRegistry`：HTTP 模式挂了 `userTokenMiddleware`（`callerAttributedTools` 那 7 个 loop 工具即使 shadow 模式也要验证过的调用方令牌；其余工具走服务器令牌，只记一行 `user_token_shadow`）。

**正常、不应被改掉的部分。** 默认 stdio 不开端口；HTTP 默认绑 `127.0.0.1`；回环连接的 DNS 重绑定被 SDK 的 `Host` 校验挡住（`localhost.evil.example`、`192.168.1.10` 亦 403）；没有任何 CORS 头，`OPTIONS` 405、`text/plain` 415 与 `Accept` 双要求意味着浏览器跨源页面发不出免预检请求；请求体有上限；`/health`、`/server-card` 只有版本与静态元数据；`LAST9_MCP_USER_TOKEN_FALLBACK=false` 提供逐调用校验的严格模式。

**判定。** `finding (low)`——账本新增 `@last9/mcp-server` 行，transport surface 第 108 条；已提 issue `last9/last9-mcp-server#1074`（2026-12-29）。HTTP 模式是显式开启的本地开发用通路（README：`LAST9_HTTP=true is for local development`），回环默认本身可以接受；低危的理由是未文档化且静默的组合：`--host 0.0.0.0` 一去，非回环连接上唯一的防护就失效，而端点没有入站鉴权、以组织令牌行事（115 个工具，29 个写动词名），且 `Origin` 从不校验。

**证据。** `findings/last9-mcp-server.transport.txt`；探针输出 `tmp/c290_probe_out.txt`（3 段）与 `tmp/c290_probe_out3.txt`（Host/Origin 矩阵）；源码取自 `https://codeload.github.com/last9/last9-mcp-server/tar.gz/refs/tags/v0.28.0` 的 `http_server.go` / `main.go` / `user_token_middleware.go`。