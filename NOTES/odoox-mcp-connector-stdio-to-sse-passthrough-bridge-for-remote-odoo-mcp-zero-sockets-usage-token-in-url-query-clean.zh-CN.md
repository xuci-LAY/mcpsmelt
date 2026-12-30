# `odoox-mcp-connector` 1.0.1：给远程 Odoo MCP server 用的 stdio↔SSE 透传桥——0 个监听 socket，出站只有一个主机（你传的 `--url`），消息原样转发——clean（29/周）

**结论。** `odoox-mcp-connector` 1.0.1（bin `odoox-mcp-connector` → `index.js`，MIT，3 个文件，无仓库）是一个约 2.9 KB 的 ESM 启动器，让 Claude Desktop 能连上以旧式 HTTP+SSE 暴露的远程 MCP server。它为用户传入的 `--url` 建一个 SDK `SSEClientTransport`，为 Claude 建一个 SDK `StdioServerTransport`，然后把两者当成原始 JSON-RPC 直通代理接起来（自己不用 `Client`、不用 `Server`，也没有任何工具逻辑）。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install --registry=https://registry.npmjs.org tmp/c362/pkg.tgz` → 99 个包、29 MB，装在 `tmp/c362/proj`，`@modelcontextprotocol/sdk` 按 `^1.0.1` 解析到 1.32.3）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c362_npm.json`、`tmp/c362/package/`） | 3 个文件、解包 4,468 B，shasum `f95385a0…`，tarball sha256 `b36cc208…`；2 个版本（1.0.0 2026-08-04T21:59:08Z、1.0.1 2026-08-04T22:37:04Z）；MIT；author 为空，维护者 `recognate <recognate.hub@gmail.com>`；**无 `repository`、无 `homepage`**；GitHub 搜 `odoox-mcp-connector` / `odoox mcp odoo` 均为 0 个仓库；bin `odoox-mcp-connector`；`type: module`；依赖 `@modelcontextprotocol/sdk ^1.0.1`；api.npmjs.org 2026-12-23..29 = **29/周**（4/0/2/6/10/4/3） |
| B | 通读源码（`index.js`，2,861 B，84 行） | 只 import `SSEClientTransport`（client/sse.js）和 `StdioServerTransport`（server/stdio.js）；无 `.listen(`、`createServer`、`http`、`express`、`hono`、`fetch`、`process.env`、写文件；从 `process.argv` 解析 `--url <SSE_ENDPOINT_URL>`；只打印 `new URL(sseUrl).origin`（从不打印查询串）；注册 `unhandledRejection` 处理；无 telemetry/analytics 代码 |
| C | 参数处理 | 无参数 → 退出码 **1**，stderr `Usage: npx odoox-mcp-connector --url <SSE_ENDPOINT_URL>`；`--url "not a url"` → 退出码 **1**，stderr `[Connector] Fatal error: Invalid URL`（走 `main().catch`，不打印堆栈） |
| D | stdio→SSE 探针，配一个假的远程 SSE MCP server（`tmp/c362/proj/fake_sse_server.mjs`，SDK `SSEServerTransport` 监听 127.0.0.1，工具 `odoo_search`；connector 以 `node index.js --url "http://127.0.0.1:<port>/sse?token=probe_jwt_123"` 启动；`tmp/c362/probe_stdio.py` → `tmp/c362/probe_out.txt`） | connector stderr：`Connecting to http://127.0.0.1:45611...` / `SSE connection established.` / `Ready. Proxying messages...`；stdin `initialize` → 假 server 的响应原样从 stdout 回给客户端（协议 2025-06-18，serverInfo `fake-odoox 9.9.9`）；`tools/list` → `odoo_search`；`tools/call odoo_search` → `fake-result`；远端收到 `GET /sse?token=…`，之后 4 个 `POST /messages?sessionId=…`（`content-type: application/json`），connector **未发送 `Origin` 头，也未发送 `Authorization` 头** |
| E | 监听面 | 双方运行期间 `ss -ltnpH` 20 行（基线 19 + 我们自己假 SSE server 的 127.0.0.1:45611），**connector 拥有 0 行**（`tmp/c362/ss_during.txt`） |
| F | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`；`SPY_LOG=tmp/c362/netspy.log`） | 5 次 `fetch`，全部到 `127.0.0.1`：`GET /sse?token=probe_jwt_123`，之后 initialize、notifications/initialized、tools/list、tools/call 的 `POST /messages?sessionId=…`——**没有其他主机** |

**来源。**

- `index.js` 1–30 行：`SSEClientTransport(new URL(sseUrl))` + `new StdioServerTransport()`；`--url` 必须放在倒数第二个位置；README 示例里 token 走 URL 查询串（`…/sse?token=YOUR_JWT_TOKEN`），没有 header/凭据选项。
- `index.js` 32–60 行：`serverTransport.onmessage = async (m) => clientTransport.send(m)` 及反向——原始 JSON-RPC 转发，不做检查、过滤或改写；任何出错都会关掉两个 transport 并 `process.exit(0)`。
- `index.js` 62–80 行：close/error 处理打 stderr 并退出；`await clientTransport.start()` 包在 try/catch 里，SSE 端点连不上则 exit 1。
- README：Claude Desktop 的 `claude_desktop_config.json` 配置片段（`command: npx`，`args: ["-y","odoox-mcp-connector","--url","https://…/sse?token=…"]`）外加两行“How It Works”；没有安全章节。

**备注。**

- (1) clean，不是 finding：这个包完全没有 server 端——0 个监听 socket，出站只有用户配置的那一个 `--url` 目的地，无遥测、不读环境变量、不写文件，stderr 只打印 origin，所以查询串里的 token 不会在本地被回显。
- (2) 传输面观察项（客户端侧，给上游 server 运营者看，不是本包的 bug）：(a) connector **不发 `Origin` 头**，只有 `Host: <host:port>`（Node fetch），行为跟任何非浏览器 HTTP 客户端一样——远程 SSE server 仍得自己做 Host/Origin/鉴权检查；(b) README 唯一的鉴权方式是 token 放查询串，会落到服务端/代理的访问日志里——加个 `--header` 选项会更好，但这是设计建议不是漏洞；(c) 唯一依赖 `@modelcontextprotocol/sdk ^1.0.1` 未锁小版本，现在会解析到 1.32.3。
- (3) 未上报：clean；`package.json` 无 repository、无 homepage，也找不到 GitHub 仓库（搜 `odoox-mcp-connector`、`odoox mcp odoo` 都是 0 个结果）。
- (4) 未测：真实的远程 Odoo MCP SSE server（没有提供）、Claude Desktop 本身、以及 SSE 之外的行为（这个 connector 只讲旧式 HTTP+SSE，不支持 Streamable HTTP）。

**判定：clean (probed)。** 极小的 stdio↔SSE 透传桥：0 个监听 socket，出站只有一个主机（你给的 `--url`），无遥测，只打印 origin。

**证据。** `findings/odoox-mcp-connector.stdio.txt`；探针 `tmp/c362/probe_stdio.py` → `tmp/c362/probe_out.txt`，假 SSE server `tmp/c362/proj/fake_sse_server.mjs`；间谍 `tmp/c361/netspy.cjs` → `tmp/c362/netspy.log`；`tmp/c362/ss_during.txt`；registry `tmp/c362_npm.json`；源码快照 `tmp/c362/package/`；安装目录 `tmp/c362/proj`。不在 `transport_surface.py` 中（无 socket）。
