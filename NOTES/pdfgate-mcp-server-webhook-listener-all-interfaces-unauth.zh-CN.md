# `@pdfgate/mcp-server` 1.7.0：stdio 服务器每次启动都无条件在所有网卡上开一个无鉴权的 webhook 监听，任何 JSON POST 都会变成 `pdfgate://events` 条目（899/周）

**结论。** `@pdfgate/mcp-server` 1.7.0 是 PDFGate 的 MCP server，覆盖 PDF 生成、文档与电子签名（npm；2026-12-21..27 周下载 899；`LICENSE` 为 MIT，`package.json` 无 `license` 字段；仓库 `pdfgate/pdfgate-mcp-server`，0 star，2026-12-27 仍在推送，Issues 开放、0 条 open，无 `SECURITY.md`；159 文件 / 138,354 B；发布于 2026-12-27T15:26:29Z；依赖 `@modelcontextprotocol/sdk ^1.29.0`、`pdfgate ^1.6.0`、`zod ^3.24.0`；`bin` `pdfgate-mcp-server` → `dist/index.js`）。本地包是纯 stdio MCP server，33 个工具。但 `dist/index.js` 在启动时、stdio 传输连接之前就无条件调用 `startWebhookServer(server)`，而 `dist/webhooks/server.js` 的 `httpServer.listen(port)` 没传 host → **`*:3599`**（`PDFGATE_WEBHOOK_PORT` 可改），IPv4 与 IPv6 全部网卡，每次启动都开，连 `PDFGATE_API_KEY` 都不需要。签名校验只在 `if (hasSecrets())` 时才跑，而内存里的 `secrets` 集合只由同一进程里的 `create_webhook` 工具填充——所以全新启动时，或重启后已有订阅仍然活着时，**任何**能解析成 JSON 的 POST 体都会被接受，`unshift` 进 100 条上限的事件数组，并作为 MCP 资源 `pdfgate://events` 提供出来。请求体没有大小上限（8 MB 原样保存并返回）。不校验 `Content-Type` 也不校验 `Origin`，所以网页也能对 `http://127.0.0.1:3599` 发免预检的跨源 POST。README 写明了端口并建议公网暴露（"Expose port 3599 to the internet (e.g. via ngrok)"），但从未提到绑定全部网卡、默认不校验签名、以及密钥只存内存。

**实测（2026-12-29，VM linux x86_64，node 22.24.0，npm 10.9.9，HOME/cwd 为 `/tmp/c291` 下空目录，清代理，无 `PDFGATE_API_KEY`，未调用任何 PDFGate API）。** tarball `https://registry.npmjs.org/@pdfgate/mcp-server/-/mcp-server-1.7.0.tgz`，shasum `8841000fac2905e0447384ab7d028e1e72d0cad2`（与 `dist.shasum` 一致），sha256 `b7089b44aaba3670fc5685751816f6fd53db99cd2e38fdc542e5004457196d6a`；隔离前缀安装；以 `PDFGATE_WEBHOOK_PORT=7391` 启动 `node node_modules/@pdfgate/mcp-server/dist/index.js`，stdio JSON-RPC 由 `tmp/c291_probe.mjs` 驱动。

| 运行 | 观察 |
|---|---|
| 启动后、MCP `initialize` 之前 `ss -ltnpH` | `LISTEN 0 511 *:7391 *:* users:(("node",…))`——全部网卡 |
| stderr | `PDFGate webhook listener started on port 7391` |
| stdio `initialize` | `serverInfo` `pdfgate` 1.7.0，协议 2025-06-18；capabilities 含 tools 与 resources（`listChanged`） |
| stdio `tools/list` | 33 个工具（`generate_pdf`、`upload_file`、`create_envelope`、`send_envelope`、`create_webhook` 等） |
| `GET /` | 405，空响应体 |
| `OPTIONS /` + `Origin: http://evil.example` | 405，无 CORS 头 |
| `POST /` `Content-Type: text/plain`、`Origin: http://evil.example`，体 `{"id":"injected-1","type":"envelope.completed",…}` | **200 `OK`** |
| `POST /` `Content-Type: application/json`、`x-pdfgate-signature: garbage` | **200 `OK`** |
| `POST /` 体 `{not json` | 400 `Invalid JSON` |
| `POST /` 8 MB JSON 体（`pad` 8,388,608 字符） | **200 `OK`** |
| `POST /` 发往本机非回环 IPv4 `169.254.114.132:7391` | **200 `OK`** |
| 之后经 stdio `resources/read` `pdfgate://events` | 4 条，最新在前：`injected-lan`、`injected-3`（pad 完整）、`injected-2`、`injected-1`；响应 8,388,987 字节 |
| SIGTERM | 端口关闭，`ss` 回到 19，HOME/cwd 无文件写入 |

**源码位置（1.7.0 的 `dist`）。** `dist/index.js` L21 `startWebhookServer(server);`——无条件，位于 L22-23 `server.connect(new StdioServerTransport())` 之前。`dist/webhooks/server.js`：L6 `parseInt(process.env.PDFGATE_WEBHOOK_PORT ?? "3599", 10)`；L15-27 `if (hasSecrets()) { const signature = req.headers["x-pdfgate-signature"]; … 401 "Missing signature" / "Invalid signature" }`；`req.on("data", chunk => chunks.push(chunk))` 无上限；任何 JSON → `addEvent(event)` → `mcpServer.server.sendResourceUpdated({ uri: "pdfgate://events" })`；L38 `httpServer.listen(port, …)` 没传 host。`dist/webhooks/secrets.js`：`const secrets = new Set()`，只由 `addSecret()` 填充；`addSecret` 只在 `dist/tools/create-webhook.js` L32 于 API 返回 `result.secret` 后被调用；没有任何代码从环境变量或磁盘读取密钥。`dist/webhooks/store.js`：`events.unshift(event); if (events.length > 100) events.length = 100;`——整个对象保留。`dist/client.js` 惰性读取 `PDFGATE_API_KEY`，所以没有 key 监听也会起来。

**正常、不应被改掉的部分。** MCP 传输本身只有 stdio（npm 包里没有 HTTP MCP 端点；托管的 `https://mcp.pdfgate.com/server` 用 OAuth / `X-API-KEY`，是另一个部署，未测）；webhook 监听对 `GET`/`OPTIONS` 返回 405，不带 CORS 头；`create_webhook` 被调用时确实会登记签名密钥；事件存储上限 100 条；有密钥时处理函数确实要求 `x-pdfgate-signature` 并做校验——这一步需要真实 API key，本次未实测。

**判定。** `finding (medium)`——账本新增 `@pdfgate/mcp-server` 行，transport surface 第 109 条；已提 issue `pdfgate/pdfgate-mcp-server#5`（2026-12-29）。定 medium 而非 low 的理由：监听是默认开的（不是显式开启）、绑定全部网卡、无 key 也会启动、在该进程调用 `create_webhook` 之前（以及每次重启之后）接受任何无签名的 JSON POST、网页可用 `text/plain` 跨源 POST、且把攻击者选定的对象无大小上限地直接放进 agent 可读的 MCP 资源。

**证据。** `findings/pdfgate-mcp-server.transport.txt`；探针脚本与输出 `tmp/c291_probe.mjs`、`tmp/c291_probe_out.txt`；npm 元数据与 tarball 来自 `https://registry.npmjs.org/@pdfgate/mcp-server`。