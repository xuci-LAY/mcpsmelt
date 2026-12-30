# `@avatargaia/canvas-mcp` 0.1.4：托管 TeamAgent Canvas streamable-http MCP 端点的 stdio 马甲——逐行 JSON-RPC 纯转调，bearer 令牌来自环境变量或 `--token`，0 个监听 socket——clean（100/周）

**结论。** `@avatargaia/canvas-mcp` 0.1.4（bin `canvas-mcp` → `bin/canvas-mcp.js`，113 行，MIT，6 个文件解包 57,999 B，0 依赖，100/周）是一个 **stdio 马甲**：从 stdin 读换行分隔的 JSON-RPC 2.0，把每条消息 `fetch` 到远程 streamable-HTTP MCP 端点（`CANVAS_MCP_URL`，默认 `https://agent.avatargaia.top/api/mcp/canvas`；`CANVAS_MCP_TOKEN` 或 `--token` 作为 `Authorization: Bearer`），把上游的 JSON 或 SSE 最后一条 `data:` 行写回 stdout。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，代理已清）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c368_npm.json`、`tmp/c368/package/`） | 6 个文件：`bin/canvas-mcp.js`（113 行）、`README.md`（101 行）、`llms-install.md`（41 行）、`package.json`、`LICENSE`、`logo.png`；解包 57,999 B；shasum `dcf59b1b…`，tarball sha256 `89c6fdba…`；MIT；维护者 `aurora.zhangjy`、`octopus-arplus`；5 个版本 `0.1.0`（2026-09-12T06:15:15Z）… `0.1.4`（2026-10-03T10:35:05Z）；仓库 `AvatarGaia/canvas-mcp` 公开、未归档、`has_issues = true`、无 SECURITY.md（404）；**0 依赖**，engines node >= 18；`mcpName: io.github.AvatarGaia/canvas-mcp`；api.npmjs.org 2026-12-23..29 = **100/周**（18/15/5/7/21/18/16） |
| B | 通读源码（`bin/canvas-mcp.js` 113 行） | 只用 `fetch`；无 `http`/`https`/`net`/`listen`/`createServer`；POST 带 `Content-Type: application/json`、`Accept: application/json, text/event-stream`、可选 `Authorization: Bearer <token>`；逐行解析 stdin，转发每条消息（含通知），仅在有 `id` 时回包；上游非 2xx → JSON-RPC 错误 `-32000`，内容为 `状态码: 消息`（body JSON 的 `.error` 或前 300 字符）；SSE 取最后一条 `data:` 行；200 非 JSON → `{raw: text.slice(0,500)}`；解析错误 → `-32700`；stdin 关闭后等在途请求落地再 exit 0；唯一硬编码默认 URL 是厂商端点，无其他主机，无遥测 |
| C | 对着本地假上游的 stdio 探针（`127.0.0.1:<port>`，env `CANVAS_MCP_URL=http://127.0.0.1:<port>/api/mcp/canvas`、`CANVAS_MCP_TOKEN=ta_TESTTOKEN123`；`probe_stdio.py` → `probe_out.txt`） | `initialize`（JSON）→ 上游 serverInfo `teamagent-canvas` 0.4.0 原样返回；`tools/list`（SSE 单事件）→ 工具列表；`tools/call hello`（JSON）→ 结果；通知 `notifications/initialized` 转发到上游且 **stdout 不回包**；坏行 `{not json` → `{"id":null,"error":{"code":-32700,"message":"Parse error"}}`；所有请求都带 `Authorization: Bearer ta_TESTTOKEN123`、`Content-Type: application/json`、`Accept: application/json, text/event-stream` |
| D | 上游错误路径 | 401 `{"error":"Missing Authorization header"}` → `-32000 "401: Missing Authorization header"`；402 → `"402: insufficient credits"`；429 → `"429: rate limit"`；503 HTML body → `"503: <html>503 bad gateway</html>"`；端口不可达 → `-32000 "upstream failed: fetch failed"` |
| E | SSE 变体 | 多事件 SSE（先 `notifications/progress` 再最终结果）→ 取最后一条 `data:` 行，结果正确；**`data:` 载荷跨多行 `data:` 拆分的 SSE 事件** → 只解析最后一行，JSON.parse 失败，回退为 `{"raw": "<整段 SSE 文本截断 500>"}`（符合 SSE 规范的多行事件未被重组）；200 text/plain → `{"raw":"plain text ok"}` |
| F | 生命周期 | 发完 1 秒慢响应请求后立即关闭 stdin → 响应仍被打印，exit 0（等在途落地）；不带令牌运行 → 请求不带 `Authorization` 头，stderr 警告 `(⚠️ 无令牌)`；`--url/--token` 覆盖环境变量，最后一条请求打到 `/cli` 带 `Bearer dk_CLITOKEN`；`--help` 用法输出到 stderr，exit 0 |
| G | 监听面（探针期间 `ss -ltnpH` → `tmp/c368/ss_during.txt`） | 19 行 = VM 基线；**canvas-mcp 0 socket** |
| H | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，日志 `tmp/c368/netspy.log`） | 共 **15 次 `fetch`**，主机全部为 `127.0.0.1`（13 次 `/api/mcp/canvas`、1 次 `/cli`、1 次 `/x` 为不可达测试）——只有配置的 URL，无其他主机，无遥测 |

**来源。**

- `bin/canvas-mcp.js` 第 41-43 行：`URL_ = argOf('--url') || process.env.CANVAS_MCP_URL || 'https://agent.avatargaia.top/api/mcp/canvas'`；`TOKEN = argOf('--token') || process.env.CANVAS_MCP_TOKEN || process.env.CANVAS_MCP_KEY || ''`。
- `post()` 第 47-77 行：`fetch(URL_, {method:'POST', headers, body: JSON.stringify(body)})`；非 2xx → `{error:{code:-32000, message:`${r.status}: ${msg}`}}`；`text/event-stream` → 过滤 `data:` 行取最后一条，`JSON.parse(last.slice(5).trim())`；回退 `JSON.parse(text)`；最后回退 `{result:{raw: text.slice(0,500)}}`。
- `VERSION = '0.1.0'` 硬编码（stderr 横幅），而包版本是 0.1.4。
- README：Canvas 门 `https://agent.avatargaia.top/api/mcp/canvas`（厂商称 91 个工具，匿名沙箱可用免费工具，`dk_`/`ta_` key 解锁全部），AICare 门 `/api/mcp/aicare`（7 工具，必须带 key，按次计费）；`/api/dev/register` 可自助领 key。

**备注。**

- (1) clean，不是 finding：无监听 socket，无本地 HTTP 面，无遥测；所有请求只发往配置的 URL，令牌只放在 `Authorization` 头；通知转发但 stdio 不回包；所有上游 HTTP 错误都以 `-32000` 带状态码与消息呈现；在途请求排空后 exit 0。
- (2) 观察项：(a) 符合规范的**多行 SSE** `data:` 事件不会被重组——只解析最后一条 `data:` 行，调用方拿到 `{"raw": "...SSE 文本..."}` 而非 JSON-RPC 消息（单行 `data:` 事件与 JSON 响应正常；取决于厂商端点是否只发单行 data）；(b) stderr 横幅报 `v0.1.0` 而包是 0.1.4（外观）；(c) `--token` 放 argv 会出现在 `ps`/shell 历史，README 自己的客户端配置示例也在 `args` 里传 `--token dk_...`（用 env `CANVAS_MCP_TOKEN` 可避免）；(d) `--url` 接受任意 `http://` URL——远程明文会明文传 bearer 令牌（用户自选）；(e) `llms-install.md` 仍写 Canvas 门有「13 tools」而 README 写 91（包内文档漂移）；(f) 200 非 JSON 时上游原始 body（前 500 字符）作为 `result.raw` 透传。
- (3) 未上报：clean，无内容可报（仓库 `AvatarGaia/canvas-mcp` 公开、开 issue、无 SECURITY.md）。
- (4) 未测：托管厂商端点（Canvas/AICare 门）与注册 key——不在本地包探针范围内。

**判定：clean (probed)。** stdio↔streamable-HTTP 马甲：把按行 JSON-RPC 转发到配置的上游并带可选 bearer 令牌，透传 JSON 与单行 SSE 结果，HTTP 错误包成 `-32000`，0 个监听 socket，无遥测；多行 SSE data 未重组（观察项）。

**证据。** `findings/canvas-mcp.stdio.txt`；探针 `tmp/c368/probe_stdio.py` → `tmp/c368/probe_out.txt`；间谍 `tmp/c368/netspy.log`；`tmp/c368/ss_during.txt`；registry `tmp/c368_npm.json`、`tmp/c368_dl.json`；仓库元数据 `tmp/c368_repo.json`；源码快照 `tmp/c368/package/`。不在 `transport_surface.py` 中（无 socket）。
