# @jinzcdev/leetcode-mcp-server 1.5.1 — 纯 stdio 的 LeetCode 服务，可选回环 Streamable HTTP，22 个工具无 annotation，pino 错误日志写 stdout（finding，low）

**判定：** finding（low）—— 在 Node 22.24.0（Linux）上实测。一个缺陷：pino 日志器默认写 stdout，而在 stdio 模式下 stdout 就是 JSON-RPC 通道，错误路径的日志会污染协议流，启动失败的诊断信息会被客户端丢掉。公开 issue 已提：https://github.com/jinzcdev/leetcode-mcp-server/issues/32 （仓库无 `SECURITY.md`、PVR 关闭、提之前 0 个 open issue）。

## 是什么

- npm `@jinzcdev/leetcode-mcp-server` 1.5.1 —— "MCP Server for LeetCode API (supports leetcode.com and leetcode.cn)"。MIT；ESM；bin `leetcode-mcp-server` → `build/index.js`；依赖 @modelcontextprotocol/sdk ^1.32.2、leetcode-query ^2.0.1、minimist ^1.2.8、pino ^9.6.0、ts-node ^10.9.2、zod ^3.24.2。自 2025-04-14T08:24:22Z 起 8 个版本；1.5.1 发布于 2026-11-12T04:13:29Z；102 个文件、解包 385,247 B（build/index.js 7,025 B、build/utils/logger.js 334 B、build/transport/streamable-http.js、13 个 service/tool/resource 模块、README 24,070 B）；tarball 71,351 B，sha1 `2399ef4f77b7421ed2e9e496824e84212dd119ea` = dist.shasum，sha256 `68c13e0348f712891909d7c08adcdf3931846736505272cceff7b19c839e9237`。周下载 2026-12-25..31 = **430**（86/67/81/58/44/54/40）。
- 仓库 `jinzcdev/leetcode-mcp-server`：公开、167 star、32 fork、默认 main、MIT、has_issues true、未归档、created 2025-04-12T18:13:47Z、pushed 2026-11-12T04:11:09Z、树 78 项（57 blob）；issues?state=all 共 26 条（18 PR + 8 issue，全部已关闭——含 #22/#23 给 `get_user_profile` 加输出编码与用户名校验、#24 升 SDK 1.32.2 并给工具输入元素数设上限）；提 #32 之前 0 个 open issue。无 `SECURITY.md`（根与 .github 均无）、PVR 关闭。

## 传输面

- **默认 stdio**：`new McpServer({name:"LeetCode MCP Server", version})` + `StdioServerTransport`（build/index.js）；`maxToolInputElements` 提到 1,007（1,000 个 tags + 6 个信封键 + 1）。
- **可选 Streamable HTTP**：`--transport http`（或 `LEETCODE_TRANSPORT=http`），`--host` 默认 `127.0.0.1`（env `LEETCODE_HTTP_HOST`）、`--port` 3000、`--endpoint` `/mcp`。`build/transport/streamable-http.js` 用 SDK 的 `createMcpExpressApp({host})` 建 app：回环 host 会自动加 `localhostHostValidation()`（DNS rebinding Host 校验，外来 Host → 403 JSON-RPC 错误）；`--host 0.0.0.0` 或 `::` 时 SDK 只在 stderr 打一行 `Warning: Server is binding to 0.0.0.0 without DNS rebinding protection…`，不加任何校验。`express.json({inflate:false})`。有状态会话：`StreamableHTTPServerTransport` + `randomUUID()` 作 sessionId，存在内存里的普通对象 `transports[sessionId]`。无 CORS 中间件（任何响应都没有 `Access-Control-Allow-Origin`）；不校验 `Origin`；自身没有 HTTP 鉴权。
- **凭据**：`--session`（别名 `-c`）或 `LEETCODE_SESSION`；`LeetCodeServiceFactory.createService` 启动时建一个 `Credential` 和一个 service，所有 HTTP 会话共用。建立传输之前启动流程必定先发一次出站请求（见观察项）。`--site cn|global` 选 leetcode.cn 或 leetcode.com；HTTP 模式没有其他鉴权层。
- 路由：POST/GET/DELETE `<endpoint>`；没有 session ID 且不是 initialize 的 POST → 400 `Bad Request: No valid session ID provided`；GET/DELETE 无有效 session → 400 纯文本；`GET /` → 404 Express HTML。
- 无文件写、无 `child_process`、无 `eval`；`readFileSync` 只读自己包的 `package.json` 取版本号。

## 工具（SDK 客户端实测）

- 无 session（9 个）：get_daily_challenge、get_problem、search_problems、get_user_profile、get_recent_submissions、get_recent_ac_submissions、get_user_contest_ranking、list_problem_solutions、get_problem_solution。
- 设了 `LEETCODE_SESSION`（22 个，多注册 13 个）：get_user_status、get_problem_submission_report、get_problem_progress、get_all_submissions、list_problem_lists、get_problem_list、create_problem_list、update_problem_list、add_problems_to_list、reorder_problem_list、remove_problems_from_list、run_code、submit_solution。笔记类工具只在 `--site cn` 下注册（不在上面 22 个里）。
- **22 个工具里 0 个带 annotation 或 title**；输入 schema 由 zod 生成（titleSlug、username、questionSlug、favoriteSlug、topicId、typedCode 等），run_code/submit_solution 另有 timeoutMs/pollIntervalMs。
- resources：3 个静态（categories://problems/all、tags://problems/all、langs://problems/all）+ 2 个模板（problem://{titleSlug}、solution://{topicId}）；prompts → `-32601 Method not found`。未知工具 → JSON-RPC `-32602 Tool does-not-exist not found`（isError true）。

## 缺陷（low）—— stdio 模式下 pino 写 stdout，污染 JSON-RPC 流

`build/utils/logger.js` 调 `pino({...})` 不带目标，pino 默认写 fd 1（stdout）；而 stdio 模式下 stdout 是协议通道。调用 `logger.error` 的地方有：

- `build/index.js` L162 `Failed to start LeetCode MCP Server: %s`（启动失败）
- `build/index.js` L75–89 非法 `--site` / `--transport` / `--port` / `--endpoint`
- `build/leetcode/leetcode-global-service.js` L155 与 `build/leetcode/leetcode-cn-service.js` L170 `Error parsing similarQuestions: %s` —— 在活跃会话的 `tools/call`（fetchProblemSimplified）里就会被触发

复现（Node 22.24.0、SDK 1.32.3 `Client` + `StdioClientTransport`，`stderr: "pipe"`）：

- 设了 `LEETCODE_SESSION`、干净 env 下启动失败（首次 leetcode.com csrftoken 请求 TLS 失败）：进程把 pino 记录写到 **stdout**（300 B）并 exit 1，stderr 0 B —— `{"level":"ERROR",…,"message":"Failed to start LeetCode MCP Server: FetchError: request to https://leetcode.com/graphql/ failed, reason: self-signed certificate in certificate chain"}`。换成官方 SDK 客户端跑同一次启动：报 `MCP error -32000: Connection closed`，**stderr 0 行**，宿主永远拿不到错误原因。
- `node build/index.js --site bogus`：pino ERROR 行写 stdout（190 B），stderr 0 B，exit 1。
- `similarQuestions` 解析失败那条路径会在 stdio 活跃会话的中途打出同类记录，和同一次 `tools/call` 的 JSON-RPC 帧交错。

证据：`tmp/c473/startup_fail_stdout.txt`（300 B）对 `tmp/c473/startup_fail_stderr.txt`（0 B）；`tmp/c473/bogus_so.txt`（190 B）对 `tmp/c473/bogus_se.txt`（0 B）；`tmp/c473/probe_fakesession.json`（connectError 为 `MCP error -32000: Connection closed`，stderrLines 0）。修复建议：`pino({...}, pino.destination(2))`。HTTP 模式下同一日志器也写 stdout（那边 stdout 不是协议通道，无害）。

## HTTP 实测（可选，默认回环）

- `tmp/c473/http_probe.py` → `tmp/c473/http_probe.json`、`tmp/c473/http_38471.err`、`tmp/c473/http_38472.err`。
- 默认 host（`--transport http --port 38471 --site global`）：`ss` → `LISTEN 127.0.0.1:38471`（仅回环）。`OPTIONS /mcp` 带 `Origin: https://evil.example` → 200 text/plain，`Allow: DELETE, GET, HEAD, POST`，**无 CORS 头**。`POST /mcp` initialize 带 `Host: evil.example:38471` → **403** `Invalid Host: evil.example`（SDK host 校验）。带恶意外域 Origin 的 initialize → 200 text/event-stream + mcp-session-id（不校验 Origin；但响应无 ACAO，浏览器读不到，JSON 预检也过不了）。用该 session：`tools/list` 200（9 个工具，流式）；带恶意外域 Origin 的 SSE GET 一直挂到客户端超时。`mcp-session-id: __proto__` 与 `constructor` → 500 `Internal server error`（查到 `Object.prototype`，`transport.handleRequest is not a function`，有日志，未造成原型污染）。无 session 的 DELETE → 400。
- `--host 0.0.0.0 --port 38472`：`ss` → `LISTEN 0.0.0.0:38472`；SDK 只打一行警告；带外来 Host 与 Origin 的 `POST /mcp` → 200 + session；`tools/list` 9 个工具；`tools/call get_daily_challenge` → 200 返回真实 LeetCode 数据（真实出站调用成功）。这是显式 opt-in：默认仍绑 127.0.0.1 且带 Host 校验，README 未就此警告。

## 观察项（未上报）

- 9/22 个工具全部没有 annotation 和 title（读写属性未声明）。
- `--host 0.0.0.0` 会让 DNS rebinding Host 校验静默失效（SDK 在 stderr 警告），服务本身无入站鉴权；若设了 `LEETCODE_SESSION`，任何网络客户端都能用运营者的会话（包括 run_code/submit_solution）。属显式 opt-in，README 没提醒。
- HTTP 会话放在无上限、无过期的 `transports` 普通对象里；命中 `Object.prototype` 的 mcp-session-id 会 500 而不是 400。
- 启动时无论 `--site cn` 与否都先做一次 csrftoken 请求——代码用全局 `Credential.init`（`--site cn` 的报错里也是 `https://leetcode.com/graphql/`），所以 cn 用户启动时仍要能访问 leetcode.com。
- 命令行 `--session` 会把 LeetCode cookie 暴露在进程 argv 中（env `LEETCODE_SESSION` 更安全，README 有写）。
- `ts-node` 是运行时依赖（只影响体积）。
- 早先 issue #22/#23 已修 `get_user_profile` 的输出编码，当前版本已校验用户名；`GET /mcp` 的 SSE 长连接属设计如此。

## 方法备注

- `tmp/c473/proj` 下 `npm install @jinzcdev/leetcode-mcp-server@1.5.1 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts`（74 MB），假 HOME `/tmp/c473_fakehome`；Node 22.24.0、npm 10.9.9。探针：`tmp/c473/proj/probe473.mjs`（stdio，nokey/fakesession 两模式）、`tmp/c473/http_probe.py`（HTTP 默认 host 与 0.0.0.0）。进程全部退出，`ss -ltnpH | wc -l` 回到 19。
- 未测：真实 LeetCode 账号流程（run_code、submit_solution、notes、cn 站点端到端）、Node 18/20/24、Windows/macOS。
