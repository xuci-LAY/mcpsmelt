# @schedulala/mcp-server 0.26.0 — 纯 stdio 的 Schedulala REST 薄代理，38/38 工具带 annotation，无 key 即退出（clean）

**判定：** clean（probed）—— 在 Node 22.24.0（Linux）上实测，未发现缺陷，未提 issue。上游 `schedulala/schedulala-agent` 无 `SECURITY.md`、PVR 关闭、历史上从未有过 issue（0 条），若有缺陷会走公开 issue。

## 是什么

- npm `@schedulala/mcp-server` 0.26.0 —— "MCP server for Schedulala — schedule social media posts from AI tools"：对 Schedulala Developer REST API（`/api/v1/*`）的纯 stdio 薄包装。MIT；ESM；bin `schedulala-mcp` → `build/index.js`；main 与 exports `.`、`./lib`（无副作用的再导出入口）；engines node >=18；依赖 @modelcontextprotocol/sdk ^1.29.0、zod ^3.25.76；`mcpName: com.schedulala/schedulala`。24 个版本自 2026-07-12T17:28:31Z，0.26.0 发布于 2026-12-26T22:33:37Z；56 文件、解包 441,696 B（build/index.js 3,012 B、build/lib/api-client.js 14,149 B、13 个工具模块、README 16,404 B）；tarball 98,469 B，sha1 `c4e2b89be58d29b3bce40424cea36841436a422b` = dist.shasum，sha256 `7caebfb53fe677429a8bb53d93ca9e807f1b44788297b3c0009b8966e8bdf730`。周下载 2026-12-25..31 = **591**（50/227/115/56/67/33/43）。
- 仓库 `schedulala/schedulala-agent`：公开、3 star、0 fork、默认 main、MIT、has_issues true、未归档、created 2026-07-24T00:34:28Z、pushed 2026-12-22T02:46:39Z、树 25 项；历史上 0 条 issue。无 `SECURITY.md`（根与 .github 均无）、PVR 关闭。仓库是 Agent Skill（`.claude-plugin/`、`skills/schedulala/SKILL.md`、`references/`、`examples/`），**不含 npm 包的 TypeScript 源码**（tarball 里有 source map，但仓库没有 `src/`）。

## 传输面

- **纯 stdio**：`new McpServer({name:'schedulala-mcp-server', version:'0.6.0'})` + `StdioServerTransport`（build/index.js）；无 HTTP/SSE/WS 传输、无 `listen`、无 socket；只用 `console.error`（build/ 下无 `console.log`），stdout 只走 JSON-RPC。
- **无 key 即退出**：`SchedulalaApiClient.fromEnv()` 在 `SCHEDULALA_API_KEY` 缺失或空白时以 exit 1 退出并在 stderr 打 3 行提示（实测：连接报 `MCP error -32000: Connection closed`，stderr `[schedulala-mcp] FATAL: SCHEDULALA_API_KEY environment variable is required.`）。
- 读取的环境变量：`SCHEDULALA_API_KEY`（只作 `Authorization: Bearer <key>`）、`SCHEDULALA_API_URL`（默认 https://schedulala.com，README 说明是本地/dev 覆盖用）；key 不写日志、不回显；不读其他 env。
- 出站：只有 `build/lib/api-client.js` 里一处 `fetch`；带 id 的路径全部 `encodeURIComponent` 编码；查询串用 `URLSearchParams`；请求体为 zod 校验后的 args。无 fs、无 child_process、无 eval。
- **38 个工具，38/38 带 annotation**（全部有 title、readOnlyHint、destructiveHint）：22 个 `readOnlyHint: true`（list_posts、get_post、validate_post、list_accounts、get_usage、get_post_analytics、get_follower_growth、get_best_posting_times、get_google_business_performance、list_comments、list_mentions、get_video_transcript、get_video_retention、search_instagram_music、search_instagram_locations、search_tiktok_music、search_feeds、lookup_profile、list_feed_keywords、list_media、connect_account、get_upgrade_link），16 个 `readOnlyHint: false`（create_post、cancel_post、update_post、retry_post、bulk_create_posts、create_thread、reply_to_comment、hide_comment、like_comment、delete_comment、create_pinterest_board、update_feed_keywords、upload_media、begin_generated_media_upload、append_generated_media_chunk、finish_generated_media_upload），其中 12 个 `destructiveHint: true`，17 个 `openWorldHint: true`。无 resources、无 prompts（-32601）。
- 错误处理：未知工具 → JSON-RPC `-32602 Tool does-not-exist not found`（isError true）；缺参/类型错 → `-32602 Input validation error: …`；API 失败 → 工具结果 isError true，文本 `Schedulala API error [<code>]: <message>`（带 `Details:` JSON 块）。

## 实测（clean）

- `tmp/c472/proj/probe472.mjs` → `tmp/c472/probe_nokey.json`、`tmp/c472/probe_fakekey.json`；SDK 1.32.3、Node 22.24.0、npm 10.9.9、假 HOME `/tmp/c472_fakehome`、node_modules 35 MB；env 为 `{PATH,HOME}` + 假 key、`SCHEDULALA_API_URL=http://127.0.0.1:9`（关闭端口）。
- 无 key：进程 exit 1，stderr 3 行，无握手。假 key：serverInfo `schedulala-mcp-server` 0.6.0；tools/list 38 个；stderr 恰 1 行（`[schedulala-mcp-server] v0.6.0 ready on stdio.`）；stdout 只有 JSON-RPC；`list_accounts {}` → isError true `Schedulala API error [network_error]: Failed to reach Schedulala API at http://127.0.0.1:9: fetch failed`（1–17 ms；沙箱到 schedulala.com 不通，上游成功路径未实测）。
- 假 API 探针（`tmp/c472/fakeapi_run.py` → `tmp/c472/fakeapi_log.json`、`tmp/c472/fakeapi_out.txt`、`tmp/c472/proj/probe_fakeapi.json`）：本地 127.0.0.1:38481 记录到 `GET /api/v1/accounts`、`GET /api/v1/usage`、`GET /api/v1/posts/..%2F..%2Fetc%2Fpasswd%3Fx%3D1`（`get_post {postId:"../../etc/passwd?x=1"}` 被编码成单个路径段，无路径穿越）、`GET /api/v1/posts/probe-id-123`；每个请求 `Authorization: Bearer sk_live_probe_invalid_000`、`User-Agent: schedulala-mcp-server/0.5.0`，无 cookie，未访问其他主机。
- 未知工具 → `MCP error -32602: Tool does-not-exist not found`（isError true）；`get_post {}` → -32602 Required at postId；`get_post {postId:123}` → -32602 Expected string, received number at postId。

## 观察项（无缺陷，未上报）

- `serverInfo.version` 写死 0.6.0、`User-Agent` 写死 `schedulala-mcp-server/0.5.0`，而 npm 包是 0.26.0。
- `fetch` 无超时/AbortSignal；API 挂起会卡住工具调用。
- `./lib` 再导出入口无副作用（不连传输、不读 argv），可安全 import。
- 非 API 类异常（如响应缺 `data`）落入 `Unexpected error: Cannot read properties of undefined (reading '…')`（isError true，不泄露堆栈）。
- 公开仓库 `schedulala/schedulala-agent` 只有 Agent Skill 文档，npm 包的 TypeScript 源码不在仓库里（tarball 带 source map）。
- README 还提到托管远程端点 https://schedulala.com/api/mcp（OAuth 登录）——不在本包内，未实测。

## 方法备注

- `npm install @schedulala/mcp-server@0.26.0 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts`（35 MB），假 HOME `/tmp/c472_fakehome`，假 API 127.0.0.1:38481；进程全部退出，`ss -ltnpH | wc -l` 回到 19。
- 未测：真实 Schedulala API（无账号）、托管端点 schedulala.com/api/mcp、Node 18/20/24、Windows/macOS。
