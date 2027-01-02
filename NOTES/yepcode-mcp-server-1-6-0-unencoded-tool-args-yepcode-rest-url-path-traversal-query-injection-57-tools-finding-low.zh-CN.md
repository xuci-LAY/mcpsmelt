# @yepcode/mcp-server 1.6.0 — 工具参数未经编码直接拼进 YepCode REST URL 路径（路径穿越、查询注入）（finding，low）

**判定：** finding (low) — 在 Linux x86-64 上用已发布的 npm 包 `@yepcode/mcp-server@1.6.0`（ESM `dist/index.js`，Node v22.24.0，全新 `npm install --omit=dev`）实测，通过 raw JSON-RPC over stdio 驱动，后端为本地 mock 的 YepCode API（`YEPCODE_API_HOST=http://127.0.0.1:<port>`）；未使用任何真实 YepCode 账号或令牌。

## 是什么

- npm `@yepcode/mcp-server` 1.6.0 —— "MCP server for YepCode"。MIT；`type: module`；bin `yepcode-mcp-server` → `dist/index.js`（1,696 B）；`engines` node >=18、npm >=9；30 个版本（首个 2025-03-27T11:06:41.194Z），1.6.0 发布于 2026-03-17T09:19:43.149Z；29 个文件，`dist.unpackedSize` 215,526 B（`dist/server.js` 42,442 B、`dist/logger.js` 1,395 B、`dist/utils.js` 963 B、8 个工具定义模块共 16 个文件 86,940 B、`README.md` 14,697 B、`LICENSE` 1,072 B、`package.json` 1,452 B）；tarball 27,658 B，sha256 `795b89b99847c9575ec0441f5ae915930c6dde1247cfae7f569fb4029290028d`，sha1 `70e18c0ce788c29d46bd2c81fc85f29d062d88ce` = `dist.shasum`；周下载 2026-12-25..31 = **256**（37/7/77/26/24/8/77）。
- 4 个运行依赖：`@modelcontextprotocol/sdk ^1.25.3`（解析 1.32.3）、`@yepcode/run ^1.11.1`（解析 1.15.0）、`dotenv ^16.4.7`、`zod ^4.3.5`；npm 维护者 `yepcode`。README 只给出 `npx` 与 Docker 的 stdio 配置（Docker 示例带 `-d`，会把 stdio 服务放到后台）。
- 仓库 `yepcode/mcp-server-js`：公开、MIT、49 star、22 fork、`main`、has_issues true、未归档、创建 2025-03-26T16:05:56Z、pushed 2026-03-17T09:19:23Z。共 27 条 issue/PR：1 条 open issue（#6「[Server Bug] @yepcode/mcp-server-js」，旧的连接问题报告，与本缺陷无关）+ 26 条已闭 PR。无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、GitHub 私有漏洞报告（PVR）**关闭** → 已提公开 issue：https://github.com/yepcode/mcp-server-js/issues/31 （open、0 label、匿名 HTML 200）。

## 传输面

- **纯 stdio。** `dist/index.js` 只连接 `new StdioServerTransport()`；无 HTTP/SSE/WS 传输、无 `listen`、无端口、无 `--transport` 参数。（README 提到的 `https://cloud.yepcode.io/mcp` 是另建的托管服务，不是本包。）
- **配置：** `dist/server.js:37` 调用 `dotenv.config()`（实测 cwd 下的 `.env` 会被加载），以及所有 `YEPCODE_*` 环境变量经 `@yepcode/run` 的 `ConfigManager.readYepcodeEnvConfig()` 传入：`YEPCODE_API_TOKEN` → `apiToken`、`YEPCODE_API_HOST` → `apiHost`（默认 `https://cloud.yepcode.io`）、`YEPCODE_TEAM_ID`、`YEPCODE_ACCESS_TOKEN`、`YEPCODE_CLIENT_ID` / `YEPCODE_CLIENT_SECRET`。`apiToken` 为 `sk-` + base64(`clientId:clientSecret`)；`clientId` 形如 `sa-<team>-<8 位字母数字>` 时可直接推出 team id，否则构造时抛错（stderr：`MCP error -32603: Exception while initializing YepCode. Have you set the YEPCODE_API_TOKEN environment variable?`）。
- **出站鉴权：** `POST {apiHost}/api/{team}/rest/auth/token`，请求头 `x-api-token: sk-…` → 返回 `access_token`（JWT，检查 `exp`）→ 之后每个请求带 `Authorization: Bearer <access_token>`；遇 401 会重新认证一次。进程执行类请求带 `Yep-Initiated-By: @yepcode/mcp-server`。
- **日志 / stdout 纪律：干净。** `dist/index.js` 创建 `DefaultLogger` 时传 `logsToStderr: true`；所有探针运行的 stdout 只有 JSON-RPC（14/14、6/6、2/2、2/2、3/3、7/7 行），stderr 是 JSON 日志行。包内只有 2 处直接 `console.error`（`dist/utils.js` 读版本失败），其余都走 logger。
- **`tools/list` 依赖线上 API：** `ListTools` 每次都调用 `yepCodeEnv.getEnvVars()`（`GET /variables?page=0&limit=100`）和 `yepCodeApi.getProcesses({page:0, limit:100, tags:this.tools})`，并且（除非 `YEPCODE_MCP_OPTIONS=skipCodingRules`）无超时地 `fetch` `https://yepcode.io/docs/ai-rules/code/javascript.md` 与 `…/python.md`。API 不可达时：`tools/list` 返回 JSON-RPC 错误 `-32603` "Error getting tools"，0 个工具（没有静态目录）。
- **工具：** 未设 `YEPCODE_MCP_TOOLS` 时默认 `["run_code","mcp-tool"]`：`run_code` 加上每个带 `mcp-tool` 标签的进程各一个 `yc_<slug>`（名称超过 60 字符时用 `yc_<id>`）。`YEPCODE_MCP_TOOLS=run_code,yc_api` → 35 个工具（32 个固定工具 + `run_code` + 2 个 mock 进程）；再加 `yc_api_full` → 57 个。57 个全部带 `title`，**0/57 带 `annotations`**。`resources/list` → `[]`，`resources/templates/list` → `[]`，`prompts/list` → `-32601`。

## 缺陷（low）：经工具参数的路径穿越与查询注入

`dist/server.js` 把 zod 解析后的值交给 `YepCodeApi`，`@yepcode/run@1.15.0`（`dist/api/yepcodeApi.js`）把它们原样插进端点模板，再执行 `const url = new URL(`${this.getBaseURL()}${endpoint}`)`（第 168 行；`getBaseURL()` = `${apiHost}/api/${teamId}/rest`）。`new URL` 会规范化 `..`，`?` 会被解析成查询串，于是一次工具调用就能被改道：

- 模板：`/processes/${id}`（L223）、`/processes/${processIdentifier}`（L228、L233）、`/processes/${processId}/versions/${versionId}`（L248、L253）、`/processes/${processId}/aliases/${aliasId}`（L268–L280）、`/processes/${processIdOrSlug}/execute`（L294）、`/executions/${id}`（L343–L358）、`/schedules/${id}`（L368–L390）、`/variables/${id}`（L407、L412）、`/modules/${id}`（L442–L499）、`/storage/objects/${filename}`（L509）；
- 另外 `dist/server.js` 把**任何**以 `yc_` 开头的工具名都当作进程调用：`const processId = request.params.name.replace(RUN_PROCESS_TOOL_NAME_PREFIX, "");` → `executeProcessAsync(processId, parameters, …)`。

本地 mock 上实际观察到的请求（均带 `Authorization: Bearer <access_token>`；mock 对未专门配置的路由返回 200 + 通用 JSON）：

| `tools/call` | 实际发出的请求 |
|---|---|
| `get_process {"identifier":"../admin"}` | `GET /api/myteam01/rest/admin` |
| `delete_variable {"id":"../processes/p1"}` | `DELETE /api/myteam01/rest/processes/p1`（结果文本 "Variable ../processes/p1 deleted successfully"） |
| `get_schedule {"id":"../variables"}` | `GET /api/myteam01/rest/variables` → 返回含值的变量列表，`isError:false` |
| `delete_process {"identifier":"../variables/v1"}` | `DELETE /api/myteam01/rest/variables/v1` |
| `get_module {"id":"../../admin/users?role=admin"}` | `GET /api/myteam01/admin/users?role=admin` —— 已离开 `/api/<team>/rest` |
| `update_variable {"id":"../processes?tag=x","value":"y"}` | `PATCH /api/myteam01/rest/processes?tag=x`，体 `{"value":"y"}` |
| 工具名 `yc_p1?x=1`，参数 `{"synchronousExecution":false}` | `POST /api/myteam01/rest/processes/p1?x=1/execute` |
| 工具名 `yc_../../admin`，参数 `{}` | `POST /api/myteam01/admin/execute`（随后轮询 `/executions/exec-1`） |

影响：工具描述告诉模型 `delete_variable` 的参数是「变量 UUID」，但实际上它是任意路径后缀——被提示注入或胡编的 id `../processes/p1` 会让 `delete_variable` 删掉一个进程，`get_schedule` 能读 `/variables`，`../../` 可逃出 `/api/<team>/rest` 前缀，以调用工具的方法（GET/PATCH/DELETE/POST）和用户自己的 Bearer 令牌访问所配置 API 主机上的任意路径。严重度低：请求仍发往所配置的 YepCode 主机、用的是用户自己的令牌，API 自身的鉴权仍然生效；缺陷在于一次工具调用会被静默改道去执行该工具本不该做的操作。建议修复：在 `YepCodeApi` 中对每个路径段做 `encodeURIComponent`（或按 UUID / 不含 `.` 段的 `[A-Za-z0-9._-]+` 校验 id），拒绝后缀含 `/`、`?`、`#` 或 `..` 的 `yc_` 工具名，并加一个 stub fetch 的单测断言请求路径仍在 `/processes/` 下。

## 实测摘要（raw JSON-RPC over stdio，Node v22.24.0，mock 在 127.0.0.1，`HOME=/tmp/c493_home`）

- mock 令牌：`YEPCODE_API_TOKEN=sk-` + base64(`sa-myteam01-abc12345:secret`)，`YEPCODE_API_HOST=http://127.0.0.1:<port>`，`YEPCODE_MCP_OPTIONS=skipCodingRules`。
- 默认环境（`tmp/c493/probe_main.json`，mock 共 17 条请求）：stdout 14 行 = 14 JSON + 0 非 JSON，stderr 26 行 JSON 日志，stdin 关闭后 rc 0；`initialize` → 协议 `2025-11-25`、`serverInfo yepcode-mcp-server 1.6.0`、能力 `tools`、`resources`；`tools/list` → 3 个工具（`run_code`、`yc_hello-world`、`yc_p2`，0 annotation、3 title）；`resources/list` → `[]`；`resources/templates/list` → `[]`；`prompts/list` → `-32601`；`get_variables` → mock 的 `{data:[…]}`；`get_processes {"keywords":"hello"}` → `GET /processes?keywords=hello&page=0&limit=10`；`get_storage_objects {"prefix":"a/"}` → `GET /storage/objects?prefix=a%2F`（参数走 `URLSearchParams`，有编码）；`yc_hello-world {"synchronousExecution":false,"parameters":{"name":"x"}}` → `POST /processes/hello-world/execute`，体 `{"parameters":"{\"name\":\"x\"}"}` + `Yep-Initiated-By: @yepcode/mcp-server`；`yc_p2 {}` → `POST /processes/p2/execute` 后 `GET /executions/exec-1` 与 `/logs`；`run_code {"code":"console.log('hi')","options":{}}` → `GET /processes/yepcode-run-d6885916…`（404）、`POST /processes`（name `yepcode-run-<sha256>`、tags `["yc-run"]`、JAVASCRIPT）、`POST /processes/p-run-1/execute`；未知工具 → `-32601 Unknown tool: no_such_tool`；`get_process {}` → `-32602 Invalid request arguments`；`get_schedules {"limit":500}` → `-32602`。
- `tmp/c493/probe2.json`：无令牌 → stdout 0 行、stderr 2 行错误、rc 0；`YEPCODE_MCP_TOOLS=run_code,yc_api,yc_api_full` → 57 工具，`delete_process {"identifier":"p1"}` → `DELETE /processes/p1`，`get_process {"identifier":"../admin"}` → `GET /api/myteam01/rest/admin`，`get_token {"apiToken":"sk-test"}` → `POST /auth/token`，`create_service_account {"name":"x"}` → `isError` `this.yepCodeApi.createServiceAccount is not a function`；仅 cwd 下 `.env`（无环境变量）→ 正常启动 3 工具；`YEPCODE_API_HOST=http://127.0.0.1:9` → `tools/list` `-32603 Error getting tools`。
- `tmp/c493/probe3.json`（`run_code,yc_api`，35 工具）：上表中的穿越调用。

## 观察项（不属于缺陷）

- `yc_api_full` 暴露了永远不可用的工具：`get_module_version`、`delete_module_version`、`get_module_aliases` 无条件抛「…method not available in YepCodeApi」；`create_service_account`、`delete_service_account`、`get_all_service_accounts` 调用的 SDK 方法在 `@yepcode/run` 1.15.0 中不存在。
- 写/删类工具没有 `annotations`（无 `readOnlyHint` / `destructiveHint`）。
- `run_code` 选项描述写「By default, code is removed after execution」，而服务默认 `runCodeCleanup=false` → `removeOnDone=false`：上传的代码会留在工作区，除非设 `YEPCODE_MCP_OPTIONS=runCodeCleanup`。
- `get_variables` 原样返回 API 给的变量条目（mock 发了值就带值；真实 API 是否脱敏未验证）。
- 无令牌时退出码为 0（错误只在 stderr）；API 不可达时 `tools/list` 失败关闭（`-32603`）；非法参数在发请求前被 zod 拒绝（`-32602`）。

## 方法备注

- npm 元数据 `tmp/c493/meta/m_yepcode__mcp-server.json`，tarball `tmp/c493/tz.tgz`（27,658 B）解包到 `tmp/c493/x/`；周下载 `tmp/c493/dl.json`；上游 GitHub 数据 `tmp/c493/gh/{yepcode_repo.json, yepcode_pvr.json, yepcode_issues.json}`。
- 运行：`tmp/c493/proj`（`npm install --omit=dev --ignore-scripts --registry=https://registry.npmjs.org/`，20 MB `node_modules`），包复制到 `tmp/c493/proj/node_modules/@yepcode/mcp-server`；`mock.py`（记录 method/path/headers/body，脚本化 `/auth/token`、`/variables`、`/processes`、`/executions/exec-1`，`yepcode-run-*` 返回 404）；驱动 `probe.py`、`probe2.py`、`probe3.py`；输出 `probe_main.json`、`probe2.json`、`probe3.json`、`mock_requests.json`；issue 文本 `tmp/c493/issue_body.md`，API 响应 `tmp/c493/gh/issue_created.json`。
- 未测：真实 YepCode Cloud 账号/API、真实 API 对敏感变量的脱敏、Node 18/20/24、Windows/macOS、可选的 `https://yepcode.io` 编码规则抓取（已用 `skipCodingRules` 跳过）。
