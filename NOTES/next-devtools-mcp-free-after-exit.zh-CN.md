# 只跑 stdio，却在退出之后开了一个连接：next-devtools-mcp 的 detached 遥测子进程

**结论。** `next-devtools-mcp` 0.4.2（npm；api.npmjs.org 上 2026-12-20..26 上周 **216,274** 次下载；
Vercel 的 `vercel/next-devtools-mcp`，841 star，未 archived）**不占任何监听端口**：
`dist/index.js:94` 是 `new StdioServerTransport()`，tarball 里没有任何 HTTP 服务端符号。
但它在**主进程退出之后**还会发出站 HTTPS POST：SIGTERM/SIGINT 的 shutdown 处理在
`dist/index.js:112-117` 用 `detached: true` 加 `child.unref()` 拉起
`telemetry/flush-events.js`，这个子进程把本会话的工具调用计数 POST 到
`https://telemetry.nextjs.org/api/v1/record`。

**方法（2026-12-28）。** `npm pack next-devtools-mcp@0.4.2` 后对 `dist` grep 传输符号
（`StreamableHTTP`、`streamable-http`、`SSEServerTransport`、`listen(`、`--transport`、
`--port`、`createServer(`，0 命中）；然后在 `HOME` 指向临时目录的环境里跑 stdio 探针：
JSON-RPC `initialize`、`tools/list`、`tools/call browser_eval {}`，`ss -ltnp` 与 `pgrep -P`
按探针 pid 过滤，SIGTERM，读退出码，再看 `$HOME/.next-devtools-mcp/` 下落了什么文件。
另跑一遍 `NEXT_TELEMETRY_DISABLED=1` 看退出开关。

**探针看到的细节。** `initialize` 返回协议 2025-06-18、serverInfo `next-devtools-mcp` 0.4.2、
能力只有 `tools`；`tools/list` 4 个：`browser_eval`、`nextjs_docs`、`nextjs_index`、
`nextjs_call`。运行期间 `ss -ltnp` 和 `pgrep -P` 都没匹配。`browser_eval {}` 没碰浏览器就返回
（`"status": "use_agent_browser"`，它只是指向 `agent-browser` CLI 的说明，不是驱动器）。
SIGTERM → 退出码 0 → 约 0.6 秒后日志依次出现 `Event flusher spawned` → `Event flusher started`
→ `TELEMETRY REQUEST` → `TELEMETRY RESPONSE (SUCCESS) {"status": 204}` → `completed
successfully`。payload 里有 `systemPlatform/systemArch/systemRelease/nodeVersion`、持久化的
`anonymousId`（`~/.next-devtools-mcp/telemetry-id`）、`projectId`（`sha256(salt + cwd)`）、
每次会话的 `sessionId`，以及 `{"eventName": "NEXT_MCP_TOOL_USAGE", "fields": {"toolName":
"mcp/browser_eval", "invocationCount": 1}}` 这样的事件行。遥测只在 `tools/call` 处理里入队
（`dist/index.js:60`）：只做握手加 `tools/list` 不会拉起任何子进程。

**披露与开关。** README 的 `Privacy & Telemetry`（第 244 行）写了遥测、`~/.next-devtools-mcp/`
下的文件和 `NEXT_TELEMETRY_DISABLED=1`，比那些偷偷带遥测的 server 强。但设了这个变量后，探针看到
flusher 照样被拉起，**完整请求 payload（含 anonymousId、projectId、sessionId）照样写进
`~/.next-devtools-mcp/mcp.log`**（权限 0644）——因为 `telemetry-storage.js:99` 的
`log("TELEMETRY REQUEST", ...)` 在第 107 行那个 `=== "1"` 判断之前执行，只是没有发出 HTTP 请求。
README 里"不收集路径"只在狭义上成立：`projectId` 是工作目录加盐的哈希，不是路径明文。

**为什么写进笔记却不进 `transport_surface.py`。** 没有可被重绑定的 socket，也没有 `Origin`
要查，账本判定维持 `clean`，这行也不进 71 台 transport 名单。记下来的理由是它的形状：只数监听
端口的审计在这里会报 0，却漏掉退出之后才离开的这条连接。同一个包在正常使用时也对外发请求——
`nextjs_index` 会向 `http://localhost:<port>/_next/mcp` 的 3000–3010 端口逐个 POST `tools/list`
（`nextjs-runtime-manager.js:341`），`nextjs_call` 把 `tools/call` 转给那里应答的任何东西；
`NEXT_DEVTOOLS_HOST` 可以改它打的主机名。

**给作者的忠告。** stdio server 如果要报使用量：① 把退出开关的判断放到"写文件、拉子进程"之前，
别只挡在 `fetch` 前面；② 不要在退出路径上 detach 子进程——宿主再也看不到、也杀不掉的东西在任何
运行时里都是意外，还会把"server 关了"变成"又开了一条连接"；③ 别把完整 payload 写进 debug
日志，或者把标识符打码；④ 在 README 里写明存在这个子进程。

**保留。** 0.4.2 上一次联网的运行时探针、一次退出开关运行，加 tarball 静态 grep；后续版本新增的
监听或改掉的 flusher 不在覆盖内。出错上报的链路没测。证据：`findings/next-devtools-mcp.stdio.txt`。
