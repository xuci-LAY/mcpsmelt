# `@penclipai/mcp-server` 2026.1129.0：封装 Paperclip REST API 的 44 工具 stdio MCP 客户端——bearer 只从环境变量读，逃生口限定在 `/api`，0 个监听 socket——clean（690/周）

**结论。** `@penclipai/mcp-server` 2026.1129.0（bin `paperclip-mcp-server` → `dist/stdio.js`，MIT，31 个文件解包 98,783 B，3 个依赖，**690/周**）是一个**纯 stdio** MCP server，封装 Paperclip REST API（`PAPERCLIP_API_URL` + `PAPERCLIP_API_KEY` bearer；可选 `PAPERCLIP_COMPANY_ID` / `PAPERCLIP_AGENT_ID` / `PAPERCLIP_RUN_ID`）。44 个工具（Paperclip API 读写 + `paperclipApiRequest` 逃生口 + 2 个仅在 `PAPERCLIP_RUNTIME_TOOLS_*` 环境变量成对存在时才生效的 run 级连接意图工具）。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，代理已清）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c369_npm.json`、`tmp/c369/package/`） | 31 个文件：`dist/{stdio,index,client,config,tools,format}.js` + `.d.ts`/map + `dist/tools.test.js`、`README.md`（90 行）、`LICENSE`、`package.json`；解包 98,783 B；shasum `5c325978…`，tarball sha256 `f74a6755…`；MIT；维护者 `penclipai`；**186 个版本**（`2026.408.0-canary.0` … 最新 `2026.1129.0`，2026-11-30T01:21:08Z）；engines node >= 24.11.0；依赖 `@modelcontextprotocol/sdk` ^1.32.2（实装 1.32.3）、`zod` ^4.6.6（4.6.7）、`@penclipai/shared` 2026.1129.0；仓库 `penclipai/paperclip-cn`（`packages/mcp-server`）公开、未归档、114 星、2026-12-28 有推送、**`has_issues = false`**、根目录有 SECURITY.md（指到 `paperclipai/paperclip` 的 GitHub 私密报告）；api.npmjs.org 2026-12-23..29 = **690/周**（12/36/12/98/294/123/115） |
| B | 通读源码（`dist/*.js`，93+27+25+26+6+367 行） | 只用 MCP SDK 的 `StdioServerTransport` + `McpServer`；`fetch` 只出现在 `client.requestJson` 与 `callRuntimeConnectionTool`；无 `http`/`https`/`net`/`createServer`/`listen`/express/CORS；`normalizeApiUrl` 补 `/api`；每个 API 请求：`Authorization: Bearer <PAPERCLIP_API_KEY>`、`Accept: application/json`、有 body 时才加 `Content-Type: application/json`、写方法带 `X-Paperclip-Run-Id: <PAPERCLIP_RUN_ID>`（或 `includeRunId`）；路径必须以 `/` 开头；JSON body 用 `JSON.stringify`；缺 `PAPERCLIP_API_URL` 或 `PAPERCLIP_API_KEY` → stderr `Failed to start Paperclip MCP server: Error: Missing …` 并 exit 1；无遥测 |
| C | 对着本地假 Paperclip API 的 stdio 探针（`127.0.0.1:<port>`，`PAPERCLIP_API_URL=http://127.0.0.1:<port>`，`PAPERCLIP_API_KEY=pc_TESTKEY123`，GUID 形式的公司/代理/运行 id，runtime URL `…/runtime/{connections_search,connection_request}` + `PAPERCLIP_RUNTIME_TOOLS_TOKEN=rt_TESTTOKEN456`；`probe_stdio.py` → `probe_out.txt`） | `initialize` → serverInfo `paperclip` 0.1.0，协议 2025-06-18，caps `tools`；`tools/list` → **44 个工具**；`paperclipMe` → `GET /api/agents/me`；`paperclipListIssues {status:"todo", q:"a b&c=d"}` → `GET /api/companies/<CID>/issues?status=todo&q=a+b%26c%3Dd`；`paperclipGetIssue {issueId:"PAP-1/x y"}` → `/api/issues/PAP-1%2Fx%20y`（已编码）；`paperclipCreateIssue {title:"Probe issue"}` → `POST /api/companies/<CID>/issues`，body `{"visibility":"open","title":"Probe issue","workMode":"standard","priority":"medium","requestDepth":0,"allowDuplicate":false}` 且带 `X-Paperclip-Run-Id`；`paperclipAddComment` → `POST /api/issues/PAP-1/comments`，body `{"body":"hello"}` 带 run-id 头；GET 请求不带 `X-Paperclip-Run-Id`；`paperclipListAgents` → `GET /api/companies/<CID>/agents` |
| D | `paperclipApiRequest` 逃生口 | `GET /me` → `GET /api/me` 正常；`path:"/../admin"` → 拒绝 `path must start with / and be relative to /api, and must not contain '..'`；`path:"me"` → 同样拒绝；`jsonBody:"{not json"` → `Expected property name or '}' in JSON…`；URL 解析始终把请求留在 `/api` 之下（核对过 `%2e%2e` 开头路径的 `new URL` 归一化——slice(1) 后是相对路径，仍在 `/api` 内）；没有任何请求离开 `/api` |
| E | HTTP 错误路径 | 401 `{"error":"Unauthorized: bad token"}` → 文本 `{"error":"GET /unauth/x failed with 401","status":401,"method":"GET","path":"/unauth/x","body":{"error":"Unauthorized: bad token"}}`；404 JSON → `… failed with 404: not found` + body 对象；500 HTML → `… failed with 500` + body `"<html>500 boom</html>"`（原样文本） |
| F | run 级连接意图工具 | 配了 env URL + token → `connections_search {query:"gmail"}` → `POST http://127.0.0.1:<port>/runtime/connections_search`，body `{"query":"gmail"}`，`Authorization: Bearer rt_TESTTOKEN456`；`connection_request {service:"gmail"}` → `POST /runtime/connection_request`，body `{"service":"gmail"}`；间谍里能看到这 3 次 runtime 请求；**没配** runtime env 或只有 URL 没 token → `{"error":"Connection intent tools are available only inside an active Paperclip heartbeat run"}`（不出站） |
| G | 工具分派边界 | 未知工具 `no_such_tool` → JSON-RPC 错误 `-32602: Tool no_such_tool not found`（`isError: true`）；`connections_search`（`.strict()` zod schema）传多余未知参数 `{query:"x", bogus:1}` → **被接受并剥离**，上游 body 为 `{"query":"x"}`（SDK 的 shape 校验先剥离，再进 execute）；工具级错误（校验失败、路径守卫、HTTP 错误）都以 `content[0].text` 返回且**不带 `isError: true`**；stdin 坏行 `not json` → 无 stdout、无 stderr、exit 0 |
| H | 监听面（探针期间 `ss -ltnpH` → `tmp/c369/ss_during.txt`） | 20 行 = VM 基线 19 + 假 Python 上游；**node 0 个监听 socket** |
| I | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，日志 `tmp/c369/netspy.log`） | **13 次 `fetch`**，主机全为 `127.0.0.1`：10 次 `/api/*`（agents/me、issues 列表、建 issue、取 issue、评论、me、unauth、html500、fail404、agents 列表）+ 3 次 `/runtime/*`——只有配置的 API URL，无其他主机，无遥测 |

**来源。**

- `dist/index.js`：`new McpServer({name:"paperclip", version:"0.1.0"})`；`new StdioServerTransport()`；`server.tool(tool.name, tool.description, tool.schema.shape, tool.execute)`。
- `dist/config.js`：`readConfigFromEnv()` 要求 `PAPERCLIP_API_URL` 与 `PAPERCLIP_API_KEY`；`normalizeApiUrl` 去尾斜杠并补 `/api`。
- `dist/client.js` `requestJson`：`new URL(path.slice(1), `${apiUrl}/`)`；头 `Authorization: Bearer …`、`Accept: application/json`；有 body 才发 body；`(includeRunId ?? isWriteMethod(method)) && runId` 时加 `X-Paperclip-Run-Id`；非 2xx 抛 `PaperclipApiError`（带 status/method/path/body）。
- `dist/tools.js` 第 ~209 行：`connections_search` / `connection_request` → `callRuntimeConnectionTool(endpointEnv, body)`，`fetch(process.env[endpointEnv])` 带 `PAPERCLIP_RUNTIME_TOOLS_TOKEN`；第 358-365 行：`paperclipApiRequest` 拒绝不以 `/` 开头或含 `..` 的路径。
- `dist/format.js`：`formatErrorResponse` 返回 `{content:[{type:"text", text: JSON}]}`（无 `isError`）。
- `README.md` 列了 42 个工具；二进制实际暴露 44 个（多了 `paperclipListSkills`、`paperclipRequestCheckboxConfirmation`）。

**备注。**

- (1) clean，不是 finding：纯 stdio，无 HTTP 监听/CORS/Origin 面；bearer 令牌只从环境变量（`PAPERCLIP_API_KEY`）读，不走 argv；请求只发往 `PAPERCLIP_API_URL`（以及配置了才用的 `PAPERCLIP_RUNTIME_TOOLS_*`）；逃生口限定在 `/api` 内（禁 `..`、必须以 `/` 开头、URL 归一化后仍在 `/api`）；未知工具 → `-32602`。
- (2) 观察项：(a) **工具级错误以普通文本内容返回且不带 `isError: true`**——zod 校验错误、`paperclipApiRequest` 路径拒绝、HTTP 401/404/500 都以正常 `result.content` 返回（SDK 只对未知工具置 `isError`），按 `isError` 分支的客户端会把失败当成功；(b) 多余**未知参数**会被 SDK 的 shape 校验静默剥离，`.strict()` zod schema 根本没看到（`{query, bogus:1}` → 上游 `{"query":"x"}`）；(c) stdin 坏行被静默忽略，exit 0；(d) `serverInfo.version` 为 `0.1.0`，包是日历版本 `2026.1129.0`；(e) `PAPERCLIP_API_URL` 接受明文 `http://`（README 示例就是 `http://localhost:3100`）——非本机 HTTP 时 bearer 明文；(f) README 漏列 44 个工具里的 2 个；(g) 环境变量 `PAPERCLIP_COMPANY_ID` 没做 GUID 校验就拼进公司级路径（用户自己的 env，仅自伤）；(h) 非 JSON 错误 body 原样放进 `body` 返回。
- (3) 未上报：clean；且仓库 `penclipai/paperclip-cn` 关了 issue（`has_issues = false`），SECURITY.md 走的是另一仓库的私密披露表单——无内容可报。
- (4) 未测：真实 Paperclip 实例 / 真实 API key；托管控制器。

**判定：clean (probed)。** 封装 REST API 的 stdio MCP server：bearer 只从 env 读，路径限定 `/api` 且做百分号编码，写请求带 `X-Paperclip-Run-Id`，runtime 工具需 env 成对存在，0 个监听 socket，无遥测；错误未标 `isError`（观察项）。

**证据。** `findings/penclipai-mcp-server.stdio.txt`；探针 `tmp/c369/probe_stdio.py` → `tmp/c369/probe_out.txt`；间谍 `tmp/c369/netspy.log`；`tmp/c369/ss_during.txt`；registry `tmp/c369_npm.json`、`tmp/c369_dl.json`；仓库元数据 `tmp/c369_repos_penclipai_paperclip-cn.json`；源码快照 `tmp/c369/package/`。不在 `transport_surface.py` 中（无 socket）。
