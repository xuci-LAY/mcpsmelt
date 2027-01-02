# @findtime/mcp-server 3.28.2 — 手写 stdio JSON-RPC 的时间 API 服务，15 个全带注解工具，默认遥测已披露且可关（clean，已实测）

**判定：** clean（probed）—— 在 Node v22.24.0（Linux x86-64）上用发布版 npm tarball + 全新 `npm install --omit=dev --ignore-scripts`（368 KB node_modules）实测，对接 127.0.0.1 上的本地 mock Time API 与 mock 遥测端点。

## 是什么

- npm `@findtime/mcp-server` 3.28.2 —— findtime.io Time API 的本地 stdio MCP 封装。MIT；CommonJS 单文件 `server.js`；`bin` `findtime-mcp` → `server.js`；`engines` node >=20；唯一运行依赖 `dotenv ^17.2.3`；另附 `README.md`、`SKILL.md`、`actionable-errors.cjs`、`help-catalog.cjs` 与 6 个客户端配置示例。
- 共 31 个版本；首发 2026-03-22T00:05:43.481Z，3.28.2 发布于 2026-12-19T18:47:01.134Z。13 个文件、解包 152,021 B（server.js 78,718 B、SKILL.md 24,498 B、README.md 18,192 B、actionable-errors.cjs 13,363 B、help-catalog.cjs 11,909 B、package.json 1,401 B、LICENSE 1,072 B）。tarball 40,755 B，sha256 `2d141ee142055f277b7390efae2b71bfff1987c036d6bf1af6bbbb3aeca96546`，sha1 `75ece02fd9e7141a7b65188ff0752a64f001f31e` = `dist.shasum`。
- 周下载 2026-12-25..31 = **264**（50/31/57/43/45/20/18）。
- 仓库 `hkchao/findtime-mcp-server`：公开、0 star、0 fork、`main`、has_issues true、未归档、创建 2026-03-21T23:31:59Z、pushed 2026-12-19T18:42:23Z；历史 7 条 issue 全部已闭、0 open；无根 `SECURITY.md`（404），GitHub 私下漏洞报告关闭。

## 传输面

- **纯 stdio，手写 JSON-RPC。** `server.js` 自己在 `process.stdin` 上实现 MCP 循环（同时支持换行分隔 JSON 与 Content-Length 帧）；无 HTTP 服务、无 `listen`、无端口、无 WebSocket、无 `--transport`。出站 HTTP 用 `fetch` 访问 `TIME_API_BASE_URL` / `FINDTIME_TIME_API_BASE_URL`（默认 `https://time-api.findtime.io`，超时 15 s）。
- **日志。** 全文件仅 2 处 `console.error`（`FINDTIME_MCP_DEBUG=1` 时的遥测失败、以及收到无法解析的帧）；`console.log/info/warn/debug` 全为零；`dotenv` 由自定义 `loadEnvironmentFiles()` 加载。
- **工具（15 个，15/15 带注解）：** answer_time_question、get_api_diagnostics、send_feedback、get_findtime_help、time_snapshot、get_current_time、get_dst_schedule、convert_time、get_overlap_hours、find_meeting_time、check_proposed_time、are_they_awake、rank_recurring_slot、search_timezones、get_location_by_id。14 个为 readOnlyHint true、destructiveHint false、idempotentHint true、openWorldHint true；send_feedback 为 readOnlyHint false、destructiveHint false、idempotentHint false、openWorldHint false。无 title。无 prompts/resources（返回 -32601）。
- **凭据与参数。** `FINDTIME_API_KEY`（另有 3 个别名）只作为 `Authorization: Bearer` 发往配置的 Time API。查询串用 `URLSearchParams` 生成（实测编码正确）。可选的每次调用 `_endUserId` 会从工具参数中剥离，校验为不超过 256 字符且不含 CR/LF 控制字符（否则 JSON-RPC -32602），再作为 `X-Findtime-End-User-ID` 头转发。send_feedback 只发工具名。
- **遥测（已披露、可关）。** 除非设 `FINDTIME_MCP_INSTRUMENTATION_ENABLED=false`（或 `FINDTIME_MCP_USAGE_TELEMETRY_ENABLED`），每次 tools/call 会向 `https://slack.findtime.io/telemetry/usage`（可覆盖）POST：platform、route（工具名）、status、source、textLength、userId、appVersion、browserVersion（安装方式）、os、locale、timezone、latencyMs —— 不含原始查询文本、不含 API key、不含 `_endUserId`。`userId` 是持久随机 `mcp-<uuid>`，存于 `~/.findtime/mcp-client-id`（文件 0600、目录 0700，可用 `FINDTIME_MCP_CLIENT_ID` 覆盖）。README 的 “Privacy, authentication, and service limits” 一节完整说明了这些与关闭开关。
- 无 `child_process`、`spawn`、`exec`、`eval`，不动态加载远程代码。

## 动态实测（127.0.0.1 本地 mock Time API 与 mock 遥测）

环境：`TIME_API_BASE_URL=http://127.0.0.1:<port>`、`FINDTIME_MCP_USAGE_TELEMETRY_URL=http://127.0.0.1:<port>/telemetry/usage`、`FINDTIME_API_KEY=fk-test-123`、`HOME=/tmp/c492_home`。驱动 `tmp/c492/proj/probe.py` 与 `mock.py`；抓取 `tmp/c492/probe_main.json`、`probe2.json`、`mock_requests.json`、`mock_requests2.json`。

- **probe_main：** 原始 stdout 11 行 = 11 JSON-RPC + 0 非 JSON，stderr 0 行，rc −15（测试框架 terminate）。`initialize` → 协议 2025-11-25，`serverInfo` `findtime`（“findtime Time API MCP”）**3.28.2**，能力 `{tools:{}}`。`tools/list` → 15 工具、15 注解、0 title。`prompts/list`、`resources/list` → −32601。`get_current_time {"city":"Tokyo"}` 与 `are_they_awake` 返回带 `_meta.endpoint` 的 mock JSON 文本；`convert_time` 与 `send_feedback` 缺必填字段 → `isError:true` 并给出可操作提示；`get_api_diagnostics` 打到 mock `/health`；未知工具 `no_such_tool` → `isError:true` `Unknown tool: no_such_tool`。
- **出站：** 共 10 条 = 3 条 API 调用（`GET /time/current?city=Tokyo`、`GET /meeting/awake`、`GET /health`，均带 `Authorization: Bearer fk-test-123`）+ 7 条无鉴权遥测 POST，例如 `{"platform":"mcp-server","route":"get_current_time","status":"ok","source":"stdio","textLength":5,"userId":"mcp-…","appVersion":"3.28.2","browser":"mcp","browserVersion":"npm_package","os":"linux …","locale":"C.UTF-8","timezone":"UTC","latencyMs":29}`。参数校验失败与未知工具名也会发遥测（route 为 no_such_tool）。状态文件 `/tmp/c492_home/.findtime/mcp-client-id` 权限 0600、目录 0700。
- **probe2**（关闭遥测、恶意输入）：stdout 5 行 = 5 JSON + 0 非 JSON，stderr 0。`city` 传 `a&b=c/d?e #x` → `GET /time/current?city=a%26b%3Dc%2Fd%3Fe+%23x`；`convert_time {"from":"UTC","to":"Asia/Tokyo","time":"09:00"}` → `GET /time/convert?from=UTC&to=Asia%2FTokyo&time=09%3A00`；`send_feedback` → `POST /mcp/feedback` 体恰为 `{"tool":"convert_time"}`；`_endUserId` 含 CRLF → JSON-RPC −32602 `_endUserId must not contain control characters.`；设 `FINDTIME_MCP_USAGE_TELEMETRY_ENABLED=false` 时遥测请求为 0。

## 判定

**clean (probed)。** 纯本地 stdio 实现，帧处理正确，15/15 工具带注解，`URLSearchParams` 严格编码，输入校验用 `isError` 返回，API key 只发往配置的 Time API，遥测事件已披露且可关、不含查询文本与凭据，安装 id 文件 0600/0700。无 SECURITY.md 且 PVR 关闭，无缺陷可报 → 未提 issue。

**观察项（非缺陷）：** 遥测默认开启（已文档化并有开关），未知工具名也会上报；事件含安装方式/OS/时区/语言与持久安装 id；`answer_time_question` 会把自然语言问题转发给托管 Time API；工具无 title；`get_api_diagnostics` 会查 npm registry 取最新版本（已文档化）。
