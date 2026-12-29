# `@open-pencil/mcp` 0.19.0：HTTP 传输绑 127.0.0.1:7600，自动生成 bearer 令牌、按 scope 区分的客户端令牌、只放行 Tauri 源的 CORS 白名单（51,870/周）

**结论。** `@open-pencil/mcp` 0.19.0（npm；MIT；**51,870 次下载**，2026-12-21 至 12-27 当周，2026-12-29 查询；仓库 `open-pencil/open-pencil`，11,708 star，mono-repo 目录 `packages/mcp`，MIT，2026-12-28 最后推送）是 AI 原生设计编辑器 OpenPencil 的 MCP server。它带三个 bin：`mcp`、`openpencil-mcp`（stdio）与 `openpencil-mcp-http`（给浏览器扩展和脚本用的 Streamable HTTP）。HTTP 二进制**只绑回环**（`127.0.0.1`，默认端口 7600，`PORT=0` 关掉 TCP），未设 `OPENPENCIL_MCP_AUTH_TOKEN` 时随机生成 128 位 bearer 令牌，对 `/mcp`、`/rpc`、`/files` 的无令牌或错误令牌请求一律 401 + `WWW-Authenticate`。CORS 白名单默认只含三个 Tauri webview 源，外来 `Origin` 拿不到 `Access-Control-Allow-Origin`。clean (probed)，无需上报。

**实测（2026-12-29，vm linux，node v22.24.0，代理已清，`HOME=/tmp/c295/home`，cwd `/tmp/c295/wd`，`OPENPENCIL_MCP_DISCOVERY_PATH=/tmp/c295/disc/mcp.json`）。**

| 检查 | 观察 |
|---|---|
| 包 | 0.19.0，2026-12-24T08:52:52Z 发布（共 51 版，首版 2026-03-02）；MIT；tarball 195,922 B，sha256 `dcd6c6aa7e7056dd4f546a6350ebbc0595b56ed4f959d0eb17d9e76d4eabfcae`，shasum `b2306afb3ab23f00197526860f4e31e51540274a`；解包 864K；同时带 `dist/` 与 `src/`（TypeScript）；依赖 `@modelcontextprotocol/server ^2.0.0`、`hono ^5.0.2`、`@hono/node-server ^2.1.11`、`ws ^8.23.1`、`@open-pencil/* ^0.19.0`；`--version` → `0.19.0` |
| 静态绑定 | `src/server/lifecycle.ts` L155：`const host = '127.0.0.1'`；`ts.listen(httpPort, host)`。默认端口 = `AUTOMATION_HTTP_PORT` = 7600（`@open-pencil/core` 常量）；`PORT=0` 关 TCP、只留 Unix socket（`--help` 写明） |
| 静态鉴权 | `src/server.ts` L298：令牌取自 `OPENPENCIL_MCP_AUTH_TOKEN`，未设则 `randomBytes(16).toString('hex')`；`clientToken` 派生且只开 `mcp` scope（server 令牌开 `mcp`/`rpc`/`files`/`app`）；比较用 sha256 + `timingSafeEqual`；拒绝沿用 SDK OAuth 形态（401 `invalid_token` / 403 `insufficient_scope`）。`OPENPENCIL_MCP_AUTH_TOKEN=""` 是唯一关闭鉴权的方式，且 TCP 开启时向 stderr 打警告 |
| 静态 CORS | `hono/cors` 配 `resolveCORSOrigins(OPENPENCIL_MCP_CORS_ORIGIN)`；默认 = `tauri://localhost`、`http://tauri.localhost`、`https://tauri.localhost`（`src/transport/origins.ts`） |
| 静态 WebSocket | `wireUpgrade` 接受任意 upgrade，再由 `src/browser-rpc.ts` 门控：未鉴权的 socket 只能发 `register`/`auth`；注册提示是 `{"type":"register","token":null}`，永不带令牌；未鉴权 socket 发其它消息直接关连接 |
| 运行 1：`PORT=7391` | `ss` 19 → 20：`LISTEN 127.0.0.1:7391`（node）；stderr `Socket: /run/user/1234/openpencil/mcp-7391.sock`、`HTTP: http://127.0.0.1:7391`；发现文件 `mcp.json` 权限 `600`，`authRequired: true`，`authToken` 32 位 hex，`clientToken` 64 位 hex |
| ├ `GET /health` 无鉴权 | 200 `{"status":"no_app","version":"0.19.0","installCommand":"npm i -g @open-pencil/mcp@0.19.0","authRequired":true,...}`——**没有 `tools` 字段**，无 `Access-Control-Allow-Origin` |
| ├ `GET /health` 带客户端令牌 | 200，45,660 B，列出 135 个工具描述符 |
| ├ `POST /mcp` `initialize`，`Host: evil.example` + `Origin: http://evil.example`，**无**令牌 | **401** `{"error":"invalid_token","error_description":"Unknown token"}`，`www-authenticate: Bearer error="invalid_token", ..., scope="mcp"`，**无 `Access-Control-Allow-Origin`** |
| ├ 同请求 + `Authorization: Bearer <clientToken>` | 200，`mcp-session-id: <uuid>`，`protocolVersion 2025-06-18`，`serverInfo {"name":"open-pencil","version":"0.19.0"}`；会话回复是普通 JSON（非 SSE） |
| ├ 该会话 `tools/list` | 200，**129 个工具**，**129 个全带** `annotations`；无 `eval`（不设 `OPENPENCIL_MCP_EVAL=1` 不开） |
| ├ 用 `x-mcp-token: <clientToken>` 代替 `Authorization` | 200（文档写明的替代头） |
| ├ 错误令牌（`Bearer deadbeef`） | 401 `invalid_token` |
| ├ `OPTIONS /mcp` `Origin: http://evil.example` | 204，有 allow-methods/headers/expose-headers，**无 `Access-Control-Allow-Origin`** |
| ├ `OPTIONS /mcp` `Origin: tauri://localhost` | 204，`access-control-allow-origin: tauri://localhost` |
| ├ `POST /rpc` 无鉴权 / `GET /files/` 无鉴权 / `GET /mcp` 无鉴权 | 各自 401 `invalid_token` |
| ├ `POST /rpc` 带**客户端**令牌 | 403 `{"error":"insufficient_scope"}`（客户端令牌仅限 `mcp`） |
| ├ `POST /rpc` 带 server 令牌（无 app 连接） | 已接受，5 秒内无响应（RPC 在等 app，不是拒绝） |
| ├ `tools/call eval` | 200 JSON-RPC 错误 `-32602` `Tool eval not found` |
| ├ WebSocket `/` 无鉴权 | 101；首帧文本 `{"type":"register","token":null}`（不含令牌）；未鉴权发 rpc 帧 → close 帧（op 8）；`register` 带错令牌 → 无回复 |
| 运行 2：不设 `PORT`（默认） | `ss` `LISTEN 127.0.0.1:7600`；socket `/run/user/1234/openpencil/mcp.sock`；WS 行为相同；`/health` 无鉴权 200 |
| 文件系统 | `HOME` 与 cwd 无写入；每次运行后 `ss` 回到 19 |

**出处。** npm 0.19.0 tarball（自带 `src/` 与 `dist/` 一致）、`--help` 输出（写明 `PORT` 7600、`OPENPENCIL_MCP_AUTH_TOKEN`、`OPENPENCIL_MCP_CORS_ORIGIN`、`OPENPENCIL_MCP_TOKENLESS_CLIENTS` 等），以及上游 `packages/mcp/README.md`（`sha f9f8eedea9e426c220016452211f30afaaa92d4a`，1,406 字符，与 npm README 同一文本）。README 写明文件访问限制在 MCP root 内，本地客户端优先走私有的 Unix domain socket，Windows 或无 socket 时才回退到 localhost TCP。

**备注。** 残留事实：不校验 `Host` 头（回环绑定下无必要，且仍需令牌）；`/health` 有意公开，只回状态/版本/安装命令/是否要鉴权；发现文件存了两个令牌，权限 `600`；32 位 hex 的 `authToken`（128 位）每次启动重新生成，除非用环境变量固定。两个关闭项（`OPENPENCIL_MCP_AUTH_TOKEN=""`、`OPENPENCIL_MCP_TOKENLESS_CLIENTS=1`）都是显式、有文档、默认关闭。未测：真实 OpenPencil app 连接后的工具执行、Unix socket 鉴权、开启 `eval`、Windows/macOS。

**判定：clean (probed)。** 默认只绑回环 + 强制自动生成的 bearer + 按 scope 分离的客户端令牌 + 仅 Tauri 源的 CORS 白名单 + WebSocket 鉴权门控；符合 `transport_surface` 的「回环默认 + 强制 bearer → clean」口径。

**证据。** `findings/open-pencil-mcp.transport.txt`；探针脚本 `tmp/c295_probe.sh`、输出 `tmp/c295_probe_out.txt`；WS 探针 `tmp/c295_ws_probe.py`、输出 `tmp/c295_ws_out.txt`；解包与依赖安装目录 `/tmp/c295/st/op/package`。