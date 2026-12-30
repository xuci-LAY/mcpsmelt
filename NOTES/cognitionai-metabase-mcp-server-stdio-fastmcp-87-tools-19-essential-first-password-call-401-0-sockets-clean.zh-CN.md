# `@cognitionai/metabase-mcp-server` 2.2.0：纯 stdio 的 Metabase FastMCP 服务器（87 个工具、默认 19 个、0 个监听端口）—— clean (probed)

**结论。** `@cognitionai/metabase-mcp-server` 2.2.0（Cognition 的 Metabase MCP 服务器；npm；MIT；bin `metabase-mcp-server` → `dist/server.js`；14 个文件，解包 198,907 B；上周下载 2,307 次）启动的是**纯 stdio 的 FastMCP 服务器**（`server.start({transportType: "stdio"})`）。它不打开任何监听端口，没有 HTTP/SSE 端点，也没有遥测。启动需要 `METABASE_URL`，再加 `METABASE_API_KEY`（以 `X-API-Key` 发送）或 `METABASE_USERNAME` + `METABASE_PASSWORD`（在 `POST /api/session` 换 `X-Metabase-Session`）。所有出站请求只去这个配置的 Metabase URL。探针在用户名/密码路径上发现一个可复现的功能缺陷——**启动后第一次工具调用不带 `X-Metabase-Session`，必然 401**——但上游已有公开 PR #32 / #37 在处理，因此没有新提 issue。判定：**clean (probed)**。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball `npm i --omit=dev` 进 `tmp/c371/projm/package`；`127.0.0.1:<临时端口>` 上跑假 Metabase HTTP 服务；隔离 `HOME`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c371/meta/npm.json`、`tmp/c371/meta/package/`） | 2.2.0 发布于 2026-08-17T21:02:54Z；创建 2025-08-27；7 个版本；MIT；shasum `7d6b5ca0…`，tarball sha256 `b4ed36e6…`；node >=20.19.0；依赖 `fastmcp 3.23.1`、`mcp-proxy 5.11.2`、`@modelcontextprotocol/sdk ^0.6.1`、`axios ^1.8.2`、`express ^5.1.0`、`cors ^2.8.5`；api.npmjs.org 2026-12-23..29 = **2,307/周**（611/313/240/176/228/338/401）；8 位维护者，含 cognition.ai 邮箱 |
| B | 静态阅读（`dist/server.js` 69 行、`dist/client/metabase-client.js` 718 行、`dist/tools/*.js`） | `FastMCP({name:"metabase-server", version:"2.2.0"})` → `server.start({transportType: "stdio"})`；`dist/` 里没有任何 `express`/`cors`/`listen` 调用（这两个依赖是空挂的）；工具过滤模式 `essential`（默认）/ `write` / `all`；`loadConfig()` 要求 `METABASE_URL` 以及 API key 或用户名密码 |
| C | 不设 `METABASE_URL` 直接 `node dist/server.js` | rc 1，stdout 为空，stderr 堆栈末尾 `Error: METABASE_URL environment variable is required` |
| D | 只设 `METABASE_URL` | rc 1，stderr 堆栈（缺凭据） |
| E | initialize + `tools/list`（默认，设 API key）（`tmp/c371/meta_probe.py` → `meta_probe.json`） | `serverInfo {name:"metabase-server", version:"2.2.0"}`，协议 2025-06-18，capabilities tools+logging+completions；**默认 19 个工具**：`list_dashboards`、`get_dashboard`、`get_dashboard_cards`、`create_dashboard`、`search_dashboards`、`list_databases`、`get_database`、`execute_query`、`list_cards`、`get_card`、`execute_card`、`get_card_dashboards`、`list_tables`、`get_table`、`get_field_id`、`get_collection_items`、`search_content`、`list_collections`、`get_metabase_playground_link`；stderr：`Using Metabase API Key for authentication.` + `Tool filtering mode: essential (default)` |
| F | `--write` / `--all` 下的 `tools/list` | 61 个 / 87 个工具（README 写“81+ Tools”；`--read` 被静默忽略，回落到 essential；对应上游 PR #39） |
| G | 默认模式下调用 | `list_dashboards` → `GET /api/dashboard`，带 `x-api-key: mb_test_key_123`；`list_databases` → `GET /api/database`；`list_cards` → `GET /api/card`；结果 `content: [{type:"text", text: 格式化 JSON}]` |
| H | 未知工具 `no_such_tool_xyz` → JSON-RPC 错误 `-32601 Unknown tool`；默认模式下调 `create_card` → `-32601`（被过滤，不可调）；`get_dashboard {id:7}` → `-32602 parameter validation failed: dashboard_id: Required, root: Unrecognized key(s) in object: 'id'`（`.strict()` schema） | 工具错误走 JSON-RPC 错误通道，不是 `isError` 文本 |
| I | `--all` 下 `create_collection {name:"probe"}` | `POST /api/collection`，body `{"name":"probe"}`，带 `x-api-key`；`get_dashboard` 仍严格校验 |
| J | `METABASE_URL = http://127.0.0.1:<P>/mb/` | 子路径被保留：`GET /mb/api/card`（axios baseURL 拼接） |
| K | 错误路径（`tmp/c371/meta_probe2.py` → `meta_probe2.json`）：假上游返回 401 / 500 / 连接拒绝 | `result.isError: true`，文本 `Tool 'get_dashboard' execution failed: Failed to fetch dashboard 7: Request failed with status code 401`；stdout、stderr 都没有 API key；不可达 → `connect ECONNREFUSED 127.0.0.1:1` |
| L | 用户名/密码认证（`METABASE_USERNAME=u METABASE_PASSWORD=p`）——顺序单次调用 | `POST /api/session`（body `{"username":"u","password":"p"}`），随后 `GET /api/dashboard/1` **不带 `X-Metabase-Session`** → 401 → `isError: true`；第二次 `GET /api/dashboard/2` 带上 `X-Metabase-Session: sess_tok_abc` → 200。token 还没拿到时连续发两个调用 → 发**两次** `POST /api/session`，两个调用都不带 header（客户端 `ensureAuthenticated()` 没有 in-flight 锁）（`tmp/c371/meta_probe3.py` → `meta_probe3.json`） |
| M | 服务器运行时的监听端口（`ss -ltnpH`） | 20 行 = 基线 19 + 假 Metabase python 服务；**node 监听 0 个** |
| N | npm 元数据 / 仓库（`tmp/c371_gh_repo.json`、`tmp/c371_gh_issues.json`） | 仓库 `CognitionAI/metabase-mcp-server` 公开、未归档、65 星、27 个 open issue、最后推送 2026-08-17T21:02:56Z、has_issues true，npm 包里没有 SECURITY.md；open PR **#32** 与 **#37** 都是“在拦截器里给当前请求设 X-Metabase-Session”，**#41** “会话过期后重新登录”，**#39** “--read 模式被移除”，**#40** “加固 SSE 桥” |

**出处。**

- `dist/server.js` L67-69：`server.start({ transportType: "stdio" });` —— 包内没有其他传输（tarball 里没有 `sse-server.js`；仓库根目录那个没有发布）。
- `dist/client/metabase-client.js` L13-25：`axios.create({ baseURL: config.url, headers: {"Content-Type": "application/json"}, timeout: 120000 })`；有 `apiKey` 时 → `defaults.headers.common["X-API-Key"] = config.apiKey`；用户名/密码时 → `getSessionToken()` 先 `POST /api/session`，再设 `defaults.headers.common["X-Metabase-Session"] = this.sessionToken`（L81-83）。因为请求拦截器是在 axios 已把 `defaults.headers` 合并进本次请求 config **之后**才 `ensureAuthenticated()`，所以第一个请求（以及 token 存下之前并发发出的所有请求）都没有会话头 —— 就是 L 行的 401。后续 401 也不会触发重新登录（PR #41 在处理）。
- `dist/utils/tool-filters.js`：优先级 `--all` > `--write` > `--essential` > 默认 `essential`；`--read` 不处理。
- `dist/utils/config.js`：`METABASE_URL` 必填；`METABASE_API_KEY` 或 `METABASE_USERNAME`+`METABASE_PASSWORD` 必填；只做 `new URL(url)` 校验（接受明文 `http://`）。

**说明。**

- (1) 传输：纯 stdio，0 个 socket —— 不进 transport 表面条目（`transport_surface.py` 未改）。
- (2) 观察项：`METABASE_URL` 接受明文 `http://`；README 写“81+ Tools”而包内注册了 87 个（默认 19、`--write` 61）；README 里的 `--read` 被静默当作默认模式；`express`、`cors`、`mcp-proxy` 是依赖但没用到；Metabase/HTTP 失败返回 `isError: true`，未知工具与 schema 错误则走 JSON-RPC `-32601` / `-32602`；API key 只发往配置的 URL，在 401/500/ECONNREFUSED 路径下都没有出现在 stdout/stderr。
- (3) 未实测：真实 Metabase 实例、`execute_query` / `execute_card` 的 SQL 路径、`--all` 下 `create_collection` 之外的写工具、multipart 上传工具。
- (4) 未上报：判定为 clean。用户名/密码路径首次调用 401 是真问题且可复现（`tmp/c371/meta_probe3.json`），但上游 PR #32 / #37 已涵盖，没有新东西可提。

**判定：clean (probed)。** 纯 stdio 的 Metabase FastMCP 服务器：默认 19 个工具（`--all` 87 个），凭据只从环境变量来（`X-API-Key` 或 `/api/session` 会话），出站只去配置的 Metabase URL，0 个监听端口，无遥测。
