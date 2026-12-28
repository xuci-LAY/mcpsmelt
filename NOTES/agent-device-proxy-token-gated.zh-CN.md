# `agent-device` 0.22.20：隧道代理和本地 daemon 都强制校验 token（周下载 1,733,339）

**结论。** `agent-device` 0.22.20 是 Callstack 的开源「设备层」（npm；2026-12-21..27 周下载 1,733,339；MIT；仓库 `callstack/agent-device`，5,911 star）。MCP 入口 `agent-device mcp` 只走 stdio（65 个工具，serverInfo `agent-device 0.22.20`），不监听任何端口。两个 HTTP 面都要手动开启，而且**除文档注明免鉴权的 `/health` 外，每条路由都强制要求 bearer token**：`agent-device proxy`（给本地 daemon 套一层方便隧道穿透的反向代理，默认只绑回环）对 `/rpc`、`/upload*`、`/artifacts` 在无 token 时一律 `401 Invalid proxy token`；它拉起的本地 daemon（`127.0.0.1:<临时端口>`）对 `/rpc`、`/upload`、`/artifacts` 在无 token 时一律 `401 Invalid token`，其 token 以 0600 权限存在 `daemon.json` 里。两者都不校验 `Host`/`Origin`，也都不发任何 CORS 头——网页读不到响应，也拿不到 token。判定：**clean（已探针）**，加固建议见下。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME=/tmp/c256/home`，清代理变量）。**

| 测试 | 观察 |
|---|---|
| `agent-device --version` / `help commands` | `0.22.20`；81 个 CLI 命令 |
| `agent-device mcp`（stdio JSON-RPC） | `initialize` → `serverInfo agent-device 0.22.20`，协议 `2025-06-18`；`tools/list` → **65 个工具**（`action-button`、`alert`、`apps`、`back`、`batch`、`boot` 等）；不开端口 |
| `agent-device proxy --port 8891` | stdout：`✓ Proxy listening at http://127.0.0.1:8891` 与 `Daemon auth token: <64 位十六进制>`；`ss`：`LISTEN 127.0.0.1:8891`（proxy）+ `LISTEN 127.0.0.1:40913`（被拉起的 daemon）；`daemon.json` 权限 `600`，token 48 位十六进制 |
| 代理 `GET /health`，无 token | 200 `{"ok":true,"service":"agent-device-proxy","version":"0.22.20","rpcProtocolVersion":3,"instanceId":…,"hostArch":"x86_64","capabilities":["checked-rpc"],"upstream":{…daemon 版本/instanceId/capabilities…}}`——如文档所说免鉴权（"Health is unauthenticated for reachability probes"） |
| `POST /rpc` 无 token / 错 bearer | `401` `{"jsonrpc":"2.0","id":null,"error":{"code":-32001,"message":"Invalid proxy token",…}}` |
| `POST /rpc` 带 `Authorization: Bearer <token>` / `x-agent-device-token: <token>` | 鉴权通过（`{}` 回 `-32600 Invalid Request`，合法调用回 JSON-RPC 响应） |
| `POST /rpc?token=<token>` / `?auth_token=<token>` | `401`——token 不接受放在 URL 查询串里 |
| `GET /artifacts`、`POST /upload/preflight`、`PUT /upload/direct/abc` 均无 token | 每个都 `401`（`Invalid proxy token`） |
| `POST /rpc` 有效 token + `Host: evil.example` + `Origin: http://evil.example` | 请求被转发；所有响应都没有 `Access-Control-*` 头；`OPTIONS` → 404 |
| 直连 daemon：`GET /health` | 200 `{"service":"agent-device-daemon","version":"0.22.20",…}` |
| 直连 daemon：`POST /rpc` 无 token | `401` `{"error":{"code":-32000,"message":"Invalid token",…}}`；带 params 里的 `token` 或 `Authorization: Bearer <daemon token>` → 通过（无会话时为 404 `SESSION_NOT_FOUND`） |
| 直连 daemon：`GET /artifacts`、`POST /upload` 无 token | 每个都 `401 Invalid token` |
| `agent-device proxy --host 0.0.0.0 --port 8892` | 无警告：`✓ Proxy listening at http://0.0.0.0:8892`；`ss`：`LISTEN 0.0.0.0:8892`；从非回环网卡地址发：`/health` 200、`/rpc` 无 token 401、`/rpc` 有效 bearer + `Host: evil.example` 被转发、`/artifacts` 无 token 401 |

**来源。** `agent-device help proxy`："The proxy starts or reuses a local HTTP daemon, accepts /health, /rpc, /upload … and /artifacts … Health is unauthenticated for reachability probes. Other routes require the generated bearer token printed at startup, or the explicit `--daemon-auth-token` value when provided."；`help mcp`："Start the official stdio MCP server … It accepts no other flags …"。daemon 记录 `~/.agent-device/daemon.json` 以 `600` 创建；代理 token 只在启动时打印到 stdout，不落盘（状态目录里只有 `daemon.json`、`daemon.lock/owner.json`、`daemon.log`、`sessions/`）。

**为什么是 clean（已探针）而不是 finding。** 所有能操作设备或文件的 route 在没有/错误 bearer token 时都 fail closed 回 `401`；token 是每次代理启动新生成的 64 位十六进制（不持久化），默认只绑 `127.0.0.1`，无 CORS 头且预检回 404，默认 MCP 入口是 stdio 不监听。账本里同一形态的先例（`@fangjunjie/ssh-mcp-server`、`@playwright/mcp`）都判 clean：默认回环 + 强制凭据。

**加固建议（不算 finding）。** ① `--host 0.0.0.0` 绑所有网卡时没有任何警告，此后 token 走明文 HTTP；文档给的正路是 TLS 隧道（`cloudflared tunnel --url http://127.0.0.1:4310`，再配 `--public-origin https://…`），所以非回环 `--host` 配一句警告就和文档自身的建议一致了。② `/rpc` 不校验 `Host`/`Origin`（唯一门是 bearer token），token 有效时任意 `Host` 和 `Origin` 都被接受。③ 免鉴权的 `/health` 透露版本、`instanceId`、`hostArch`、能力列表和上游 daemon 能力——敏感度低，文档已写明。

**证据。** `findings/agent-device.transport.txt`；探针文件在 `/tmp/c256/`（临时）。无需上报上游。