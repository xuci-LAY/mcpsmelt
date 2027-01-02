# todoist-mcp 1.3.4 — 纯 stdio 的 Todoist REST/Sync 封装，无 API_KEY 即退出，36 个工具无 annotation，调试日志常开写 stderr（clean，已探测）

**判定：** clean（probed）—— 在 Node 22.24.0（Linux）上实测。未发现缺陷：纯 stdio、无监听端口；缺 `API_KEY` 即 exit 1；token 只进 `Authorization: Bearer` 头，发往写死的 `https://api.todoist.com/api/v1`；上游 PR #19 加的路径校验（先 `^[a-zA-Z0-9_-]+$` 白名单再 `encodeURIComponent`）在发包前就拒掉了所有穿越尝试；查询串走 `URLSearchParams`。未提 issue。

## 是什么

- npm `todoist-mcp` 1.3.4 —— "Todoist MCP Server"。MIT；ESM；bin `todoist-mcp` → `dist/index.js`；engines node >=18；依赖 @modelcontextprotocol/sdk ^1.1.1、uuid ^9.0.1、zod ^3.0.0。自 2025-03-29T16:41:03Z 起 14 个版本；1.3.4 发布于 2026-04-12T09:34:23Z（gitHead `c75898e4…`）；39 个文件、解包 61,045 B（dist/index.js 841 B、dist/clients.js 393 B、dist/utils/helpers.js 297 B、dist/utils/TodoistClient.js 4,120 B、dist/utils/handlers.js 15,795 B、dist/tools/tasks.js 9,539 B、孤立的 dist/tools/sync.js 1,220 B、README 5,800 B）；tarball 15,520 B，sha1 `2cdee08f6fb0a990ab4d8b78e3e2352f6e192c34` = dist.shasum，sha256 `cfcb11558e9621bbb240eb8fc133631f3baac9b68a6ad56c76af6485e24756ec`。周下载 2026-12-25..31 = **535**（89/59/108/78/50/69/82；dl_top 旧快照 515）。
- 仓库 `stanislavlysenko0912/todoist-mcp-server`：公开、62 star、16 fork、默认 main、MIT、has_issues true、未归档、created 2025-03-29T16:13:53Z、pushed 2026-06-30T05:18:24Z、树 34 项；无 `SECURITY.md`（根与 .github 均无）、**PVR enabled=true**；issues?state=all 53 条（10 条 open：功能请求 issue #9 "Read Resources" + 9 个 dependabot PR；7 条已关 issue 含 #34 filter 参数、#41 优先级编号；PR #19 "Fix critical path traversal vulnerability" 于 2025-07-13 合并）。

## 传输面

- **纯 stdio**：`new McpServer({name:"todoist-mcp", version})` + `StdioServerTransport`（dist/clients.js、dist/index.js）。dist/ 里没有 listen/createServer/express/WebSocket/SSE/Streamable HTTP；无入站 socket。
- **失败即退出**：`API_KEY` 未设或为空时 dist/index.js 在 stderr 打一行 `[DEBUG …] Missing required configuration: API_KEY` 后 exit 1。实测 `env -i API_KEY=`：stdout 0 B、stderr 73 B、exit 1；SDK 客户端看到 `MCP error -32000: Connection closed`。
- **凭据**：只读 `process.env.API_KEY` 一个环境变量（dist/utils/helpers.js），只放 `Authorization: Bearer <API_KEY>` 发往写死的基础地址 `https://api.todoist.com/api/v1`（dist/utils/TodoistClient.js）；另有 `Accept: application/json`、`X-Request-Id: <uuid>`、POST 带 `Content-Type: application/json`。无用户可控的 host、URL 或 header。
- **路径 / 查询处理**（dist/utils/handlers.js）：`validatePathParameter` 拒绝一切不匹配 `^[a-zA-Z0-9_-]+$` 的值（`/`、`\`、`..` 过不去），随后再 `encodeURIComponent`；createApiHandler 的 `{id}`、createBatchApiHandler 的 `itemId`、createSyncApiHandler 的 task/project id 全部套用。GET 查询参数用 `URLSearchParams` 拼；POST/SYNC 请求体是 zod 校验后 args 的 `JSON.stringify`。无 fs、无 `child_process`、无 `eval`。
- **stdout 纯净**：`log()` 只写 stderr（`process.stderr.write`），工具错误用 `console.error`；没有 `console.log`。stdout 只走 JSON-RPC 帧。

## 工具（SDK 客户端实测）

- `tools/list` → **36 个工具**，**36/36 都没有 annotation 或 title**。
- 10 个单次调用工具：get_comments_list {project_id, task_id}、get_labels_list {}、get_shared_labels {}、get_projects_list {}、get_collaborators {id}、get_sections_list {project_id}、get_tasks_list {project_id, section_id, label, ids, cursor, limit}、get_tasks_by_filter {query, cursor, limit}、get_completed_tasks {since, until, project_id, section_id, parent_id, cursor, limit}、utils_get_colors {}。
- 26 个批量工具，全部入参 `items` 数组（逐项返回 success/error）：comments create/get/update/delete；labels create/get/update/delete + rename_shared_labels、remove_shared_labels；projects create/get/update/delete + move_projects；sections create/get/update/delete；tasks create/get/update/close/reopen/delete + move_tasks（Sync API item_move、project_move）。
- Prompts：1 个（`projects_list`，把项目与分区渲染成 markdown 表）。Resources / 模板 → `-32601 Method not found`。
- 未知工具 → JSON-RPC `-32602 Tool does-not-exist not found`（isError true）；参数缺失或类型不对 → `-32602 Input validation error`。

## 动态探测

- 假 key `probe_invalid_token_000`（Node 22.24.0、SDK 1.32.3 的 Client + StdioClientTransport、`stderr: "pipe"`、假 HOME）：serverInfo `todoist-mcp` 1.3.4。启动时 `buildInstructions()` 在连接传输之前先发 3 个 GET（/projects、/labels、/labels/shared）；api.todoist.com 回 401 被捕获、打日志后照常连接（`Server connected and running`）。
- 真实出站到 `https://api.todoist.com/api/v1`（TLS 正常）拿到 401：单工具以 isError 文本返回 `Todoist API error (401): …`，批量/同步工具放进 `success:false` 的 `results[].error`。`utils_get_colors` 是本地数据（10 个颜色，不走网）。
- **穿越探测**（全部在发包前被拒）：`get_collaborators {id:"../x"}` → isError `Invalid characters in path parameter 'id': Path traversal characters are not allowed`；`get_tasks`/`update_tasks`/`close_tasks` 的 task_id 传 `"../labels"`、`"../x"`、`"../../x"` 以及 `move_tasks` task_id `"../x"` → 逐项报错 `Invalid characters in path parameter 'task_id': …`；`delete_comments` id `"../tasks"` → 逐项报错。
- **查询编码**：`get_tasks_by_filter {query:"today & @x"}` 发出的是 `GET https://api.todoist.com/api/v1/tasks/filter?query=today+%26+%40x&limit=50`（URLSearchParams）。`get_completed_tasks` 打到 `/tasks/completed/by_completion_date`（401）；`get_tasks_list` 带 project_id+limit 也回同一主机的 401。每次调用的出站主机都是 api.todoist.com。

## 观察项（未提 issue）

- dist/utils/helpers.js 写死 `const debug = true`：每个请求 URL、POST/SYNC 的完整 JSON 请求体（任务标题、评论内容、项目名）以及异常堆栈都会**无条件**写到 stderr。stderr 不是协议通道且只在本机，属日志噪音/敏感数据进日志，不构成泄露，但关不掉。
- 36/36 工具无 annotation、无 title（只读/写/破坏性没有告诉模型）。
- 发布的 tarball 里带了一个孤立的 `dist/tools/sync.js`，它调用 `todoistApi.readResources(...)`，而 TodoistClient 根本没定义这个方法；dist/tools.js 也没 import 它，所以 `read_resources` **不会**出现在 tools/list 里；上游 main 也没有 src/tools/sync.ts。只是死掉的编译残留；open issue #9 是在问要不要支持 read resources。
- 每次启动都额外发 3 个 API 请求（projects、labels、shared labels）来拼 server instructions；`projects_list` prompt 与工具输出直接内嵌 API 数据（项目/分区名、markdown 表）。
- `get_completed_tasks` 的 `since`/`until` 是自由字符串（无格式校验）；`fetch` 没有超时/AbortSignal。

## 方法备注

- `npm install todoist-mcp@1.3.4 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts`（35 MB）装在 `tmp/c474/proj`，假 `HOME=/tmp/c474_fakehome`；Node 22.24.0、npm 10.9.9。探针 `tmp/c474/proj/probe474.mjs`（nokey/fakekey 模式，调用表见 `/tmp/c474_calls*.json`）→ `tmp/c474/probe_nokey.json`、`probe_fakekey.json`、`probe_fakekey2.json`、`probe_fakekey3.json`；无 key 直跑 → `tmp/c474/nokey_so.txt`（0 B）、`tmp/c474/nokey_se.txt`（73 B）。
- 未测：真实 Todoist 账号/token（写路径只到 401 边界）、Node 18/20/24、Windows/macOS。
