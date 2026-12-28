# `@roarkanalytics/sdk-mcp` 7.0.0：不带 OAuth 的 `--transport http` 绑全网卡、不要求 Bearer、反射任意 Origin（8,476/周）

**结论。** `@roarkanalytics/sdk-mcp` 7.0.0 是 Roark 官方 MCP server（npm；2026-12-21 至 12-27 周下载 8,476 次；Stainless 生成，Apache-2.0，仓库 `roarkhq/mcp-roark-analytics`，bin `mcp-server`）。它以 stdio 为先（`--transport` 默认 `stdio`）。显式 `--transport http --port 3000` 提供 Streamable HTTP（协议 2025-06-18；默认 code 面 2 个工具：`execute`、`search_docs`），且当 OAuth 相关环境变量**未设置**时：(1) 绑定所有网卡 —— `app.listen(port)` 不带 host 参数，没有 `--host` 选项，启动日志无任何提示；(2) 不要 `Authorization` 头也接受请求（`initialize`/`tools/list` 200，`Host: evil.example` 200）；(3) 反射任意 `Origin`（`cors({origin: true})` → `Access-Control-Allow-Origin: http://evil.example`）。配合 README 的本地配置（环境变量 `ROARK_API_BEARER_TOKEN`），进程凭据就会被匿名调用方使用：从局域网 IP 发 POST、带 `Origin: http://evil.example`、不带 `Authorization`，`search_docs` 返回了结果。OAuth 模式（`--oauth-issuer` + `--oauth-resource-base-url`）是有鉴权的：无 Bearer → `401 Missing bearer token` + `WWW-Authenticate`。

**我们跑过什么（2026-12-28，node 22.24.0，VM linux，隔离 `HOME`，清空代理变量，只用占位凭据）。**

| 运行 | 观察结果 |
|---|---|
| `mcp-server --transport http --port 8855` | `ss`：`LISTEN *:8855`（通配，node）；日志只有 `MCP Server running on streamable HTTP on port 8855`，没提绑定 |
| `initialize`（2025-06-18，无凭据，`Host: 127.0.0.1:8855`） | `200`，serverInfo 名 `roarkanalytics_sdk_api`，title `Roark` |
| `tools/list`（无凭据） | `200`，2 个工具：`execute`（本地 Deno 里跑 JS `run(sdk)`）、`search_docs` |
| `Host: evil.example` | `200` |
| `Origin: http://evil.example` | `200`，`Access-Control-Allow-Origin: http://evil.example`，`Vary: Origin` |
| `POST http://<局域网IP>:8855/mcp` initialize，无凭据 | `200` |
| `tools/call search_docs`，无凭据、无环境变量 token | `isError: true`，`client_init_failed`（哪里都没有 API token） |
| 以 `ROARK_API_BEARER_TOKEN=dummy-env-token-123` 启动后，从局域网 IP 调 `search_docs`，`Origin: http://evil.example`，无 `Authorization` | `200`，返回结果 |
| 同一 server，从局域网 IP 调 `execute`，无 `Authorization` | `200`，通过 client 初始化，只停在 `Deno is required for code execution but was not found`（README 要用户安装 Deno） |
| `--oauth-issuer … --oauth-resource-base-url … --transport http`（端口 8857） | 无 Bearer → `401 {"code":-32001,"message":"Missing bearer token"}` + `WWW-Authenticate: Bearer resource_metadata="…/.well-known/oauth-protected-resource/mcp"`；`Host: evil.example` → `401` |

**来源。** `src/http.ts`：`streamableHTTPApp()` 写 `app.use(cors({ origin: true, exposedHeaders: ['WWW-Authenticate','mcp-session-id'], allowedHeaders: [...] }))`（注释说反射 origin 是故意的，因为这是公共资源 server、唯一凭据是每个请求自带的 bearer）；`launchStreamableHTTPServer()` 调用 `app.listen(port)` 不带 host；`oauth` 未配置时 `newServer()` 走 `parseClientAuthHeaders(req, false)`（required=false → 无头时为 `{}`），随后 Roark SDK 从环境变量 `ROARK_API_BEARER_TOKEN` 取 token。`src/options.ts`：`--transport` 默认 `stdio`，`--port` 默认 `3000`，`--socket` 可走 Unix socket，没有 `--host`。README 原文：“Launching the client with `--transport=http` launches the server as a remote server… Authorization **can** be provided via the `Authorization` header using the Bearer scheme”，并给了指向 `http://localhost:3000` 带 `Authorization` 头的配置样例。

**判定。** `finding (low)` —— 账本新增 `@roarkanalytics/sdk-mcp` 行，transport surface 第 78 台。HTTP 是显式开启的，远端/OAuth 路径有护栏，所以暴露前提是运维选了旧式 HTTP 模式；但旧式 HTTP 模式正是 README 本地配置样例用的那一种，而它没有回环选项、没有警告、不强制 Bearer、还反射任意 Origin，合起来等于把环境变量里的凭据交给任何猜中端口的局域网主机或网页。已向 `roarkhq/mcp-roark-analytics` 提 issue；未附 PoC（只调了 `search_docs` 和一次没跑起来的 `execute`）。

**证据。** `findings/roark-sdk-mcp.transport.txt`；探针材料在 `/tmp/c253/`（临时目录）。