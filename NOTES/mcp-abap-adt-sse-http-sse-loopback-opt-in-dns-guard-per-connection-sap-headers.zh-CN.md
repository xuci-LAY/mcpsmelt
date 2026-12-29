# `@mcp-abap-adt/sse` 26.5.14：302 个工具的 SAP ABAP ADT server（HTTP+SSE）——默认回环、按文档设计不做客户端认证、可选 Host/Origin DNS 重绑定护栏且配置不全就拒绝启动（394/周）

**结论。** `@mcp-abap-adt/sse`（bin `mcp-abap-adt-sse`，Node >= 22）是 mcp-abap-adt 家族的 HTTP+SSE 传输包。默认绑 `127.0.0.1:3001`，SAP 凭据只取自打开 SSE 流的那个 `GET` 的 `x-sap-*` 头（没有就 400），并且**不对 MCP 客户端做认证**——上游 `SECURITY.md` 写明这一点，并要求对外暴露时启用可选的 DNS 重绑定护栏（`--sse-enable-dns-protection` 配 `--sse-allowed-hosts` / `--sse-allowed-origins`）。护栏开启后外来 Host 或 Origin 回 403，配置不完整则拒绝启动。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `mcp-abap-adt-sse --sse-port=7391 --system-type=onprem`（未开 DNS 保护） | `ss` 仅 `127.0.0.1:7391`；`GET /mcp/health` 200 `{"status":"ok","version":"26.5.14","transport":"sse","activeSessions":0}`；不带 `x-sap-*` 的 `GET /sse` → 400 `this server takes credentials only from the request's headers: send x-sap-url with x-sap-jwt-token, or with x-sap-login and x-sap-password`；GET 或 POST 带 `x-mcp-destination` → 400 `destinations are served only by mcp-abap-adt (stdio); send x-sap-* headers`；带 `x-sap-url` + `x-sap-login` + `x-sap-password` 的 `GET /sse` → 200 `text/event-stream`，首个事件 `endpoint: /messages?sessionId=<uuid>`——带 `Host: evil.example` 和/或 `Origin: http://evil.example` 也是 200（默认无护栏）；`POST /messages` 无 sessionId 或未知 sessionId → 400 `Invalid session`；`OPTIONS /sse` → 200 `Allow: GET, HEAD`，`OPTIONS /messages` → 200 `Allow: POST`，无 `Access-Control-Allow-Origin` 头；未知路径 → Express 404 HTML；畸形 JSON 体 → 400 Express 默认错误页带 `SyntaxError` 栈（1,033 B） |
| B | 在 7391 上跑一遍 MCP 会话（开 SSE 流后 POST） | `initialize` → 202 Accepted，SSE 返回 `protocolVersion 2025-03-26`、`serverInfo {"name":"mcp-abap-adt-sse","version":"26.5.14"}`、capabilities tools/prompts/completions；`tools/list` → **302 个工具**，0 个带 annotations；`tools/call no_such_tool_xyz` → `isError: true` `MCP error -32602: Tool no_such_tool_xyz not found`；`GetPackageContents {}` → `isError: true` `Input validation error: … Package name is required at package_name`；`GetPackageContents {"package_name":"ZPROBE"}` → `x-sap-url` 指向的 mock SAP 收到 `GET /sap/bc/adt/core/discovery` 再 `GET /sap/bc/adt/discovery`，带 `Authorization: Basic …`（DUMMY:dummy）、`sap-adt-saplb: fetch`、`x-csrf-token: fetch`；mock 回 404 → `isError: true` 文本 `{}`（未崩）；同一会话的 POST 带另一个 `x-sap-url` 头 → 202（只按 `sessionId` 路由）；带 `x-session-id` 头的 POST `/messages` → 202；无会话 POST → 400 |
| C | 开 DNS 护栏的实例：`--sse-port=7392 --sse-enable-dns-protection --sse-allowed-hosts=127.0.0.1:7392,good.internal:7392 --sse-allowed-origins=http://allowed.example` | 合法 Host + 凭据 → 200；白名单别名 `good.internal:7392` → 200；`Host: evil.example` → 403 `{"jsonrpc":"2.0","error":{"code":-32000,"message":"Invalid Host header: evil.example"}}`（不带凭据同样 403）；`Host: 127.0.0.1`（无端口）→ 403；`Origin: http://evil.example` → 403 `Invalid Origin header`；`Origin: null` → 403；白名单 Origin → 200；无 Origin → 200；POST `/messages` 带外来 Host 或外来 Origin → 先 403 再谈会话；`GET /mcp/health` 带外来 Host 仍 200（health 路由在护栏之外） |
| D | 护栏配置不全 | 只给 `--sse-allowed-hosts=…` 不给 `--sse-enable-dns-protection` → 退出 1 `… DNS-rebinding protection checks the hosts and origins only when it is enabled …`；给了 `--sse-enable-dns-protection` 却两个名单都没给 → 退出 1 `… has nothing to check against …` |
| E | `--sse-host 0.0.0.0 --sse-port=7393 --system-type=onprem`（护栏关） | 无任何警告直接启动；`ss` → `0.0.0.0:7393`；从 VM 的 LAN 地址 `GET /mcp/health` 200；带任意 `x-sap-*` 头 + `Host: evil.example` + `Origin: http://evil.example` 的 `GET /sse` → 200 SSE 会话 |
| F | 只配 origins 的护栏：`--sse-port=7396 --sse-enable-dns-protection --sse-allowed-origins=http://allowed.example` | `Host: evil.example` + 凭据 → 200（没给 host 名单）；`Host: evil.example` + `Origin: http://evil.example` → 403；白名单 Origin → 200；POST 带外来 Host → 400 `Invalid session`（该模式下不查 Host） |
| G | 不带 `--system-type` 启动 | 监听前退出 1：`The SAP system type is required — set --system-type, SAP_SYSTEM_TYPE (the environment) or system-type (YAML) to onprem, cloud or legacy; the server did not start` |

**出处。**

- `bin/mcp-abap-adt-sse.js` → `@mcp-abap-adt/server-runtime/sse` 的 `main()`；实现位于 `@mcp-abap-adt/server-runtime` 与 `@mcp-abap-adt/lib`（随包安装：196 个包、108 MB `node_modules`）。
- `server-runtime/dist/sse/config/sseParameters.js`：`--sse-host` 默认 `127.0.0.1`，`--sse-port` 默认 `3001`，`--sse-path` `/sse`，`--post-path` `/messages`，`--sse-enable-dns-protection` 默认 `false`，`--sse-allowed-hosts` / `--sse-allowed-origins`；`incompleteDnsRebindingWords()` 在启动时拒绝半配置。
- `server-runtime/dist/sse/SseServer.js`：`registerRoutes()` 只把 `GET <ssePath>` 与 `POST <postPath>` 包进 `withDnsRebindingProtection(handler, {enable, allowedHosts, allowedOrigins})`；`/mcp/health` 在之前注册、不包护栏；`handleGet()` 调 `headerContext(req.headers)`（解析 x-sap-*，缺了 400），建 `SSEServerTransport(postPath, res)` 并存会话；`handlePost()` 从查询串或 `x-session-id` 头取 `sessionId`，只按它路由；独立模式 `start()` → `server.listen(port, host)`。
- `lib/dist/lib/httpTransport/dnsRebindingProtection.js`：`checkDnsRebinding()` 在 `enable !== true` 时返回 `null`（不检查）；开启时：`allowedHosts` 非空则对 `Host` 精确匹配（含端口），`allowedOrigins` 非空则对存在的 `Origin` 精确匹配；开启但两个名单都空则 fail-closed。
- `SECURITY.md`（仓库根，11,485 B）：“The server does not authenticate its MCP clients … Whoever can reach it is served … Access is therefore controlled where the server is reached: Bind address … Host and Origin allowlists with DNS-rebinding protection … A firewall, a reverse proxy with authentication, or a private network”；`--host=0.0.0.0` “do that only behind the measures below”。

**备注。**

- 不做客户端认证是上游写明的设计（SECURITY.md + README），不是疏漏：SSE 传输本身不持有运维者的 SAP 凭据——每个连接必须自带 `x-sap-*` 头——所以匿名访问默认回环端口只能拿到会话和 `tools/list`，没有自己的凭据就碰不到任何 SAP 系统。DNS 护栏默认关（默认回环），重绑定 Host 或外来 Origin 会被接受（行 A、E），这正是可选护栏（行 C）与启动拒绝（行 D）存在的意义；`--sse-host 0.0.0.0` 启动时不打警告（行 E）。
- 302 个工具都不带 annotations（`readOnlyHint` / `destructiveHint` 等）——属工具面观察，不是传输缺陷；全集含写/改工具。
- 小观察，非 finding：`/mcp/health` 不设防且回版本号和活跃会话数；畸形 JSON 触发 Express 开发模式栈页；`Origin` 只在存在时才查；只配 origins 的模式不查 `Host`。
- 未测：真实 SAP 系统（onprem/cloud）与凭据流程、TLS 选项（`--tls-cert`/`--tls-key`）、`--state-idle-minutes`/`--conf`、真实浏览器客户端、Windows/macOS，以及同仓其他二进制（`@mcp-abap-adt/http`、`compact-*`、stdio `mcp-abap-adt`）。

**判定。** not a finding (by design)。

**证据。** `findings/mcp-abap-adt-sse.transport.txt`；探针 `tmp/c312_probe.py`、`tmp/c312_probe_b.py`、`tmp/c312_session.py`、`tmp/c312_toolcall.py`，mock `tmp/c312_mock_sap.py`；输出 `tmp/c312_probe_A.txt`、`tmp/c312_probe_B.txt`、`tmp/c312_session_A.txt`、`tmp/c312_tool_out.txt`，mock 日志片段见 findings 文件。