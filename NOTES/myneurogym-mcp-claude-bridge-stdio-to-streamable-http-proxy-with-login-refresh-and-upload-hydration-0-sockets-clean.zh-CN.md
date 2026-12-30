# `@myneurogym/mcp-claude-bridge` 1.0.1：NeuroGym MCP 的 stdio ↔ Streamable HTTP 代理，带邮箱/密码登录、token 刷新与本地上传水合——0 个监听 socket，出站只有 1 个主机——clean（25/周）

**结论。** `@myneurogym/mcp-claude-bridge` 1.0.1（bin `neurogym-mcp-bridge` → `bin/neurogym-mcp-bridge.js`，MIT，5 个文件、解包 21,680 B）是给托管版 NeuroGym MCP 端点（`POST <NEUROGYM_MCP_URL>/mcp`）用的 Claude Desktop stdio 桥。它用 `NEUROGYM_MCP_EMAIL` / `NEUROGYM_MCP_PASSWORD` 向 `/mcp/auth/login` 登录，把返回的 token 放进 `access_token` 头（可选再加 `Authorization: Bearer <NEUROGYM_MCP_API_KEY>`），通过 `StreamableHTTPClientTransport` 双向转发 JSON-RPC，定时刷新 token，后端丢失 MCP 会话时自动重连并重放，对 `upload_attachment` / `upload_resources` 调用还会读取工具参数里的本地文件路径，把它内联成 `base64Content` 再转发。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，代理已清；在 `tmp/c364/proj` 里 `npm install --registry=https://registry.npmjs.org`，依赖 `@modelcontextprotocol/sdk 1.29.0`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c364_npm.json`、`tmp/c364/package/`） | 5 个文件、解包 21,680 B，shasum `f4f7e174…`，tarball sha256 `d61f7cbf…`；2 个版本（`1.0.0` 2026-06-26T17:29:12Z、`1.0.1` 2026-06-28T18:37:03Z）；MIT；维护者 `codewithabdulrahman`、`neurogym`；`repository` → `myneurogym/neurogym`（`packages/mcp-claude-bridge`）——**GitHub API 返回 404**（私有或不存在）；依赖 `@modelcontextprotocol/sdk` 锁定 `1.29.0`；engines node >=18；api.npmjs.org 2026-12-23..29 = **25/周**（4/1/4/4/3/6/3） |
| B | 通读源码（`bin/neurogym-mcp-bridge.js` 49 B；`src/bridge.mjs` 11,496 B；`src/upload-hydrate.mjs` 6,717 B） | 无 `.listen(`、`createServer`、`http.createServer`、`express`、`hono`；无 telemetry/analytics/sentry；网络只有 `fetch` 到 `${NEUROGYM_MCP_URL}`（`/mcp/auth/login`、`/mcp/auth/refresh`、`/mcp`）和 SDK 的 `StreamableHTTPClientTransport` 到 `${NEUROGYM_MCP_URL}/mcp`；环境变量读 `NEUROGYM_MCP_URL`（默认 `http://localhost:3000`）、`_EMAIL`、`_PASSWORD`、`_API_KEY`、`_TOKEN`、`_PASSWORD_ENCRYPTED`、`_DEBUG`；本地文件读取只发生在上传水合里，仅限工具名 `upload_attachment` / `upload_resources`（≤ 25 MB，路径以 `/`、`file://` 或 `X:\` 开头） |
| C | 无凭据 / 凭据错误（`tmp/c364/probe_stdio.py` → `tmp/c364/probe_out.txt`） | 没有邮箱/密码 → 退出码 **1**，stderr `NEUROGYM_MCP_EMAIL and NEUROGYM_MCP_PASSWORD are required`；密码错误（假 `/mcp/auth/login` 返回 401 `{"message":"Invalid credentials"}`）→ 退出码 **1**，stderr 先 `Logging in as probe@example.com...` 再 `Invalid credentials`；未回显 token 或密钥 |
| D | 对假 Streamable HTTP 服务的代理探针（`tmp/c364/proj/fake_server.mjs` 监听 127.0.0.1，日志 `tmp/c364/server_req.log`） | 登录 `{email,password}` → token + `encrypted_password` → 转发 `initialize`：协议 2025-06-18，serverInfo `neurogym-fake 9.9.9`；`notifications/initialized` → HTTP 202；`tools/list` → 2 个假工具；`tools/call get_me` → 文本 `probe-user`；未知工具 `no_such_tool` 原样穿过为 JSON-RPC 错误 **-32602** `Unknown tool: no_such_tool`；每个 `POST /mcp` 都带 `access_token: probe_jwt_token_123`、`Accept: application/json, text/event-stream`、`Host: 127.0.0.1:<port>`，**无 `Origin`**；SDK 还会开一个 `GET /mcp` SSE 流（假服务返回 400，记作良性 `Failed to open SSE stream`） |
| E | 上传水合（`upload_attachment` 传 `{file:/…/sample.txt}`、`{path:/…/sample.png}`、`{file:/nonexistent/probe.txt}`） | txt → 转发的参数变成 `{base64Content:"aGVsbG8tcHJvYmUK", filename:"sample.txt", mimeType:"application/octet-stream"}`（路径字段已删）；png → `{base64Content:"iVBORw0KGgpmYWtl", filename:"sample.png", mimeType:"image/png"}`；文件不存在 → 本地直接回 `{content:[{type:"text",text:"Error: Cannot read local file …"}], isError:true}`，**不发往远端** |
| F | 监听面 | 探针运行期间 `ss -ltnpH`：20 行 = 基线 19 + 我们的 1 个假服务；**桥自己 0 个 socket**（`tmp/c364/ss_during.txt`） |
| G | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`） | `tmp/c364/netspy.log` 共 10 次 `fetch`，全部到 `127.0.0.1`（2 次 `/mcp/auth/login`，8 次 `/mcp`） |

**来源。**

- `src/bridge.mjs` `buildAuthHeaders()`：`{Accept: "application/json, text/event-stream", access_token: token}` + 可选 `Authorization: Bearer <API_KEY>`；作为 `requestInit.headers` 交给 `StreamableHTTPClientTransport`；登录/刷新后 `applyTokenToHeaders()` 原地改这个对象。
- `login()` / `refreshToken()`：POST `/mcp/auth/login` `{email, password}` 和 `/mcp/auth/refresh` `{email, encrypted_password, token}`；`scheduleRefresh()` 在 `expires_in - 5 分钟`（最少 60 秒）触发，失败退到 `login()`，再失败退出 1。
- `mcpProxy()`：把 stdio JSON-RPC 转给远端传输；遇到 `invalid MCP session` / `Mcp-Session-Id header is required` / `Server not initialized` 错误时重建传输、重发 `initialize` 和最后一条出站消息；stderr 走 `redactSecrets()`（JWT、`access_token`、`Authorization: Bearer`）。
- `src/upload-hydrate.mjs`：`looksLikeFilePath()` → 绝对路径 / `file://` / Windows 路径，≤ 4096 字符，非 200+ 字符 base64；`readLocalFile()` 读候选路径，上限 25 MB；`hydrateUploadToolArguments()` 只处理 `upload_attachment` 和 `upload_resources`。

**备注。**

- (1) clean，不是 finding：纯客户端 stdio 代理——0 个监听 socket，只有一个出站主机（配置的 NeuroGym API），无遥测；凭据只以 POST 体（登录/刷新）或请求头发往该主机。
- (2) 观察项：(a) 登录请求把**明文密码**发往 `${NEUROGYM_MCP_URL}/mcp/auth/login`——用默认 `http://localhost:3000` 或 README 的本地开发设置时走明文 `http://`，生产必须 `https://`；(b) 上传水合会读取 `upload_attachment`/`upload_resources` 参数里给的任意绝对本地路径（≤ 25 MB）并把 base64 内容发给远端——这正是 Claude Desktop 上传的用途，但若远端工具的提示注入让模型传入敏感路径，就成了外泄通道；(c) `repository` 指向的 GitHub 仓库是 404，无法提 issue/PR；(d) `@modelcontextprotocol/sdk` 锁定 `1.29.0`；(e) token 刷新定时器没有 `.unref()`（只在进程关闭后空转时有影响）。
- (3) 未上报：clean；且唯一仓库 URL 是 404。
- (4) 未测：真实 NeuroGym API（其监听地址/鉴权/CORS 在服务端，不在此包范围）、刷新定时器触发、会话恢复路径。

**判定：clean (probed)。** stdio ↔ Streamable HTTP 代理：0 个监听 socket，每次运行 1 个出站主机，错误 JSON-RPC 原样透传，无遥测；水合是文档写的上传功能。

**证据。** `findings/myneurogym-mcp-claude-bridge.stdio.txt`；探针 `tmp/c364/probe_stdio.py` → `tmp/c364/probe_out.txt`；假服务 `tmp/c364/proj/fake_server.mjs`；服务请求日志 `tmp/c364/server_req.log`；间谍 `tmp/c364/netspy.log`；`tmp/c364/ss_during.txt`；registry `tmp/c364_npm.json`、`tmp/c364_dl.json`；仓库元数据 `tmp/c364_repo.json`（404）；源码快照 `tmp/c364/package/`。不在 `transport_surface.py` 中（无 socket）。
