# `frappe-mcp-server` 0.6.0：README 写明的 HTTP 与“推荐”的 Streamable HTTP 模式绑全部网卡、无入站鉴权，匿名调用直接用运营者的 Frappe API key（3,079/周）

**结论。** `frappe-mcp-server` 0.6.0 是给 Frappe / ERPNext 用的 MCP server（npm；2026-12-21..27 周下载 3,079；ISC；32 个版本；最后发布 2025-07-30；依赖 `@modelcontextprotocol/sdk ^1.17.0`、express ^5.1.0、cors ^2.8.5、frappe-js-sdk ^1.7.0）。`repository` 字段指向 `appliedrelevance/frappe_mcp_server`，该仓库现在 GitHub 上返回 404（该组织如今唯一的 frappe MCP 仓库 `appliedrelevance/frappe-mcp-server` 是 2025-09-15 另建的 Python 项目）；没有 SECURITY.md。默认 bin（`frappe-mcp-server` → `build/index.js`）是纯 stdio，0 监听（28 个工具）。README 还文档化了另外两种传输——HTTP（`npm run start-http` → `build/http-server.js`，端口 51966）和 Streamable HTTP（“Recommended”，`npm run start-streamable` → `build/streamable-http-server.js`，端口 51953）——并让远程用户“Deploy the Streamable HTTP server to a public URL”。两个 HTTP server 都是：(1) `app.listen(port)` 不传 host 参数，代码里也没有 `HOST` 变量，因此绑全部网卡，日志却打 `http://localhost:<port>`；(2) CORS 允许任意源——legacy 是 `app.use(cors())`，Streamable 是 `cors({ origin: NODE_ENV === 'production' ? 'https://claude.ai' : '*', credentials: true })`——任何源都拿到 `Access-Control-Allow-Origin: *`（Streamable 还带 `Allow-Credentials: true`）；(3) 没有 Host/Origin 校验（`Host: rebind.evil.example`、`Origin: http://evil.example` 都回 200）；(4) 完全没有入站鉴权——唯一检查只是启动时的 `validateApiCredentials()`，问一下环境变量里有没有 `FRAPPE_API_KEY` / `FRAPPE_API_SECRET`。因此匿名调用者的 `tools/call list_documents` 会用运营者的 `Authorization: token <key>:<secret>` 打到配置的 Frappe 实例；HTTP 暴露的 6 个工具（`ping`、`find_doctypes`、`get_module_list`、`check_doctype_exists`、`get_doctype_schema`、`list_documents`）能读这把 key 能读的任何 DocType。README 的 Authentication 一节只讲 Frappe API key，从未说明 HTTP 传输没有入站鉴权。Streamable 模式还每收到一次匿名 `initialize` 就往内存 sessions Map 里存一条（30 分钟过期，无上限）。

**我们跑了什么（2026-12-29，VM linux x86_64，node 22.24.0，隔离 `HOME`/cwd，清代理，仅用哑 `FRAPPE_API_KEY=TESTKEY123` / `FRAPPE_API_SECRET=TESTSECRET456`，`FRAPPE_URL` 指向本地 mock Frappe，未离开 VM）。**

| 运行 | 观察 |
|---|---|
| 默认 stdio（`node build/index.js`） | `initialize` → 2024-11-05，`frappe-mcp-server` 0.6.0；`tools/list` 28 个工具（含 `create_document`、`delete_document`、`call_method`、`run_query_report`）；0 监听 |
| `PORT=7395 node build/http-server.js`（README：`npm run start-http`） | `ss`：`LISTEN *:7395` —— 日志打的是 `http://localhost:7395` |
| `GET /health` 带 `Host: rebind.evil.example` | `200 {"status":"healthy",...}`，`Access-Control-Allow-Origin: *` |
| `GET /info` 带 `Origin: http://evil.example` | `200`，`Access-Control-Allow-Origin: *`，列出 6 个工具 |
| `POST /` `initialize` 带 `Host: rebind.evil.example` + `Origin: http://evil.example` | `200`，`serverInfo` `frappe-mcp-server` 0.2.16（硬编码），`Access-Control-Allow-Origin: *` |
| `POST /` `tools/list`，无鉴权 | `200`，6 个工具（schema 把 Zod 内部结构原样吐出来，观感问题） |
| `POST /call/ping`，无鉴权 | `200` `pong` |
| `POST /call/list_documents {"doctype":"User","limit":1}` + `Origin: http://evil.example`，无鉴权 | `200 []`；mock Frappe 收到 `GET /api/resource/User?order_by=&limit=1&as_dict=true`，带 `Authorization: token TESTKEY123:TESTSECRET456`（服务器环境变量里的 key） |
| `OPTIONS /call/ping` + 外来 Origin | `204`，`Access-Control-Allow-Origin: *`，`Allow-Methods: GET,HEAD,PUT,PATCH,POST,DELETE` |
| `PORT=7394 node build/streamable-http-server.js`（README：`npm run start-streamable`） | `ss`：`LISTEN *:7394` —— 日志打的是 `http://localhost:7394` |
| `GET /health` 带 `Host: rebind.evil.example` | `200`，`Access-Control-Allow-Origin: *` + `Access-Control-Allow-Credentials: true` |
| `POST /` `initialize` 带外来 Host + Origin | `200`，发 `x-session-id`，`serverInfo` 0.2.16 |
| `POST /` `tools/list` 与 `tools/call ping` 带外来 Origin | `200`，6 个工具；`200` `pong` |
| `POST /` `tools/call list_documents`（无 Origin、无鉴权） | `200` SSE；mock Frappe 收到同样的 `GET /api/resource/User?...`，带 `Authorization: token TESTKEY123:TESTSECRET456` |
| `POST /` `tools/call ping`，`Accept: text/event-stream` | `200 text/event-stream`，progress + 最终帧，chunked |
| `OPTIONS /` + 外来 Origin | `204`，`Access-Control-Allow-Origin: *`，`Allow-Credentials: true`，`Allow-Methods: POST,OPTIONS`，`Allow-Headers: Content-Type,Authorization,x-session-id` |
| 收尾 | node 子进程与 mock 停止，`ss` 回到 19，`HOME`/cwd 0 文件 |

**出处。** `build/http-server.js`：L17 `const port = process.env.PORT || 0xCAFE`，L18 `app.use(cors())`，路由 L93 `/health`、L102 `/info`、L119 `/tools`、L128 `/call/:toolName`、L164 `/mcp/call`、L195 `/`，L286 `validateApiCredentials()`（仅启动时），L296 `app.listen(port, ...)`。`build/streamable-http-server.js`：L18 `const port = process.env.PORT || 0xCAF1`，L19 `sessions = new Map()`，L22-27 `cors({ origin: NODE_ENV === 'production' ? 'https://claude.ai' : '*', credentials: true, ... })`，L28 `express.json({ limit: '4mb' })`，L139 `app.post('/')` 手写 JSON-RPC，无鉴权、无 Origin/Host 校验，L163 每次 `initialize` 都 `sessions.set(...)`，L354 `/health`，L364 `/info`，L388 启动凭据检查，L398 `app.listen(port, ...)`。`build/api-client.js` L3-6 从环境变量读 `FRAPPE_URL` / `FRAPPE_API_KEY` / `FRAPPE_API_SECRET`，L13 拼出 `token = key:secret`。`package.json` 脚本 `start-http` / `start-streamable`；README 的 “HTTP Transport”、“Streamable HTTP Transport (Recommended)”、“Remote MCP Server (Streamable HTTP transport)” 三节。

**备注。** 该包自 2025-07-30 起未再更新，声明的仓库已 404，没有可提 issue 的公开 tracker（该组织较新的同名仓库是另一个 Python 项目）；已给 npm 维护者邮箱 `geverit4@gmail.com` 写了私下邮件草稿（未发：项目邮箱当前不可用），本结论记录在案。若作者恢复维护，修法很小：默认只监听 `127.0.0.1`、显式 `HOST` 才外绑并打警告；HTTP 路由要求 bearer token；不要让 `origin: '*'` 与 `credentials: true` 同时出现。未测：真实 Frappe 实例（仅 mock）、`NODE_ENV=production` 的 CORS 分支、stdio 写工具、`mcp-server-publisher` bin。

**判定。** `finding (low)` —— 账本新增 `frappe-mcp-server` 行（3,079/周、6 工具），transport surface 第 115 条。HTTP 是可选开启、stdio 才是默认，但 README 把两种 HTTP 模式当作受支持的传输来写（其中一种“Recommended”，还教人部署到公网 URL），却不提醒其没有入站鉴权、没有回环选项、CORS 通配，且任何能连到端口的人都在用运营者的 Frappe 凭据。与 `ref-tools-mcp`（low，账本第 1036 行）同类。仅私下披露（仓库 404）。

**证据。** `findings/frappe-mcp-server.transport.txt`；探针脚本 `tmp/c297_probe.sh`、输出 `tmp/c297/probe_out.txt`（220 行）；mock Frappe `tmp/c297_mock_frappe.py`；邮件草稿 `tmp/c297_frappe_mail_draft.txt`。