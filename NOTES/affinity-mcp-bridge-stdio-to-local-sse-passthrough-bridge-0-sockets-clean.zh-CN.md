# `affinity-mcp-bridge` 0.2.0：stdio↔本地 SSE 透传桥（自带 1 个工具 + 上游工具，0 个监听端口）—— clean (probed)

**结论。** `affinity-mcp-bridge` 0.2.0（npm；MIT；bin `affinity-mcp-bridge` → `dist/index.js`；上周下载 167 次）是**纯 stdio** 的桥接器，把 MCP 宿主接到 Affinity by Canva 的本地 SSE MCP 服务器。它**不监听任何端口**，没有 HTTP 服务器、没有 CORS、没有遥测：只**对外**发起一条到 `AFFINITY_MCP_SSE_URL`（默认 `http://localhost:6767/sse`）的 SSE 连接。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball 解包后 `npm i --omit=dev` 进 `tmp/c375/proj/package`；`AFFINITY_MCP_SSE_URL` 指向 `http://127.0.0.1:<临时端口>` 上的假 SSE MCP 服务器；隔离 `HOME=tmp/c375/home`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c375/npm.json`、`tmp/c375/affinity.tgz`） | 0.2.0 发布于 2026-06-25T15:55:16Z；创建 2026-06-24；**3 个版本**（0.1.0、0.1.1、0.2.0）；MIT；`type: module`；shasum `f262f283…`，tarball sha256 `8cdb7a90…`；10 个文件，解包 31,155 B（dist/index.js 7,663 B、src/index.ts 7,307 B、README.md 5,701 B）；node >=20；依赖 `@modelcontextprotocol/sdk ^1.12.0`（实装 1.32.3）；作者 Andre Carbajal；仓库 `andre-carbajal/affinity-mcp-bridge`（公开，MIT，19 stars，has_issues true，0 个 open issue，无 SECURITY.md） |
| B | 静态阅读 `src/index.ts`（288 行） | 只有 `StdioServerTransport`（服务端）与 `SSEClientTransport`（客户端）；没有 `http.createServer`、`express`、`cors`、`.listen(`、`0.0.0.0`；包里根本没有 HTTP 服务端代码；环境变量：`AFFINITY_MCP_SSE_URL`、`AFFINITY_MCP_CONNECT_TIMEOUT_MS`（默认 5000） |
| C | `--version` / `--help` | 都无输出、rc 0（参数被忽略，服务器直接在 stdio 上启动，stdin 结束即退出） |
| D | 初始化 + `tools/list` + `affinity_status`，默认 `http://localhost:6767/sse` 上没有上游（`tmp/c375/probe.py` → `probe_out.json`） | `serverInfo {name:"affinity-mcp-bridge", version:"0.1.0"}`，协议 2025-06-18，capabilities `{tools:{}, resources:{}, prompts:{}}`；`tools/list` 0.05 秒返回 **1 个工具** `affinity_status`；`affinity_status {}` → `isError: true`，文本以 `Could not connect to Affinity MCP at http://localhost:6767/sse.` 开头并附设置清单，`structuredContent {connected:false, lastError:"SSE error: TypeError: fetch failed: connect ECONNREFUSED 127.0.0.1:6767, connect ECONNREFUSED ::1:6767"}`；上游才有的工具名（`affinity_ping`）同样返回 `isError: true` 和同一段帮助文本；**node 监听 0 个**，stderr 为空 |
| E | 不可达主机 `http://10.255.255.1:6767/sse`，`AFFINITY_MCP_CONNECT_TIMEOUT_MS=2000` | `affinity_status` 2.03 秒后返回，`isError: true`，`Last error: Connection timed out after 2000 ms` |
| F | 假 SSE MCP 上游在 `http://127.0.0.1:<临时端口>/sse`，暴露 3 个工具（含一个同名诱饵 `affinity_status`） | 出站只有 `GET /sse`（Accept: text/event-stream，UA node，无鉴权头），随后 `POST /messages?sessionId=s1`：`initialize`、`notifications/initialized`、`tools/list`；桥的 `tools/list` → **3 个工具** `affinity_status, affinity_ping, affinity_run_script`（桥自带的 `affinity_status` 盖住了上游那个）；`affinity_status` → `Connected to Affinity MCP at http://127.0.0.1:<端口>/sse. Found 3 upstream tools.`，`structuredContent {connected:true, sseUrl, upstreamToolCount:3, upstreamTools:[…]}`；`affinity_ping`、`affinity_run_script` 甚至不存在的 `no_such_tool` 都原样转发给上游 `tools/call`；`resources/list`、`resources/read`、`prompts/list`、`prompts/get` 也照样转发；**node 监听 0 个**，stderr 为空 |
| G | 上游中途消失（关掉假服务器） | `tools/list` → 只剩 1 个工具 `affinity_status`；`affinity_status` → `isError: true`，带连接帮助和原来的 URL |
| H | stdin 关闭行为 | 从未尝试连接上游时，进程 0.02 秒 rc 0 退出；**只要尝试过一次上游连接**（成功或失败），stdin 结束后 6 秒进程仍在运行（只能 kill）—— 观察项 |
| I | 隔离 HOME 下写入的文件 | 无 —— 所有轮次跑完 `HOME` 仍为空 |

**出处。**

- `src/index.ts`：`SSEClientTransport(new URL(SSE_URL))`，`SSE_URL = process.env.AFFINITY_MCP_SSE_URL ?? "http://localhost:6767/sse"`；`connectWithTimeout` 让 `client.connect` 与 `setTimeout(CONNECT_TIMEOUT_MS)` 赛跑；`callWithReconnect` 失败后用 `freshConnect()` 重试一次；服务端本身是 `new Server(..., {capabilities: {tools:{}, resources:{}, prompts:{}}})` 挂在 `new StdioServerTransport()` 上。
- 工具：`ListToolsRequestSchema` 返回 `[statusTool, ...upstreamTools.filter(t => t.name !== "affinity_status")]`，上游调用失败时只返回 `[statusTool]`；`CallToolRequestSchema` 本地处理 `affinity_status`，其余全部转发 `client.callTool(request.params)`。
- `VERSION = "0.1.0"` 是写死的常量（`src/index.ts:20`），而包版本是 0.2.0，所以 `serverInfo.version` 和 clientInfo 都报 0.1.0。
- README：写了 `npx -y affinity-mcp-bridge`、Claude Desktop / Codex 配置，以及用 `AFFINITY_MCP_SSE_URL` 覆盖非默认 Affinity 地址；没有提遥测或鉴权（上游是 Affinity 自己的本地服务器）。

**说明。**

- (1) 传输：纯 stdio，0 个监听端口 —— 不进 transport 表面条目（`transport_surface.py` 未改，仍为 168）。这个包是回环 SSE 服务器的**客户端**，那个服务器的对外暴露面属于 Affinity by Canva，不属于这个 npm 包。
- (2) 观察项：`serverInfo.version` 报 `0.1.0` 而包是 `0.2.0`；`--help`/`--version` 被静默忽略；`AFFINITY_MCP_SSE_URL` 接受明文 `http://` 和任意主机（不校验回环），用户把它指到别处时工具调用就会不带任何鉴权头发过去；上游若也有名为 `affinity_status` 的工具会被桥自带的盖住；出站 SSE 请求不带 `Authorization` 头且 `Origin: null`；尝试过上游连接后 stdin 结束进程不退出；`resources/read` 与 `prompts/get` 的错误以 JSON-RPC `-32603` 形式返回而不是工具式 `isError`。
- (3) 未实测：真实的 Affinity by Canva 3.2 应用、真实上游 SSE 会话、上游在调用中途重启后的重连、Windows 路径。
- (4) 未上报：判定为 clean（仓库也没有 SECURITY.md，0 个 open issue）。

**判定：clean (probed)。** 纯 stdio 的本地 SSE MCP 桥：自带 1 个工具（`affinity_status`）加上透传的上游工具，出站只去 `AFFINITY_MCP_SSE_URL`（默认 `http://localhost:6767/sse`），0 个监听端口，无遥测，未向 HOME 写文件。
