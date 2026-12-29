# `@public-ui/mcp` 5.0.0：文档里的自托管 HTTP 服务器绑全网卡、零鉴权、不校验 Host/Origin（stdio 模式还往 stdout 打两行日志，3,534/周）

**结论。** `@public-ui/mcp` 5.0.0 是 KoliBri 的 MCP server（npm；EUPL-1.2；2025-10-11 起 169 个版本，5.0.0 于 2026-12-24 发布；**3,534 次下载**（2026-12-22 至 12-28 一周），近月 7,596，查询于 2026-12-30；26 个文件，解包 4,242,201 B，tarball 1,042,870 B，sha256 `3a16ed0c…`；依赖 express 5.3.0、`@modelcontextprotocol/sdk` 1.32.2、zod、fuse.js；bin `kolibri-mcp` 与 `@public-ui/mcp` → `dist/cli.cjs`；仓库 public-ui/kolibri，296 star，develop 分支，无 SECURITY.md）。默认的 `bin` 只走 stdio，但包里还带 `dist/mcp.mjs`/`dist/mcp.cjs`：一个**文档写明**的“Self-Hosted HTTP Server”（README：`node dist/mcp.mjs`、`PORT=8080 node dist/mcp.mjs`），它调用 `app.listen(port)` 没传 host，于是监听 `*:3000`，`POST /mcp` 无任何凭据，接受任意 `Host`/`Origin`。6 个工具只读内置的示例/模板索引，所以影响为低。另有一个功能问题：stdio 模式在第一条 JSON-RPC 回复前往 stdout 打了两行非 JSON 日志。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；包从 npm tarball 装到 `/tmp/c322/app`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | `PORT=7391 node node_modules/@public-ui/mcp/dist/mcp.mjs`，`ss -ltnpH` | `LISTEN *:7391`（没传 host；`PORT` 默认 3000）；日志写 “running on http://localhost:7391/mcp”；不存在 `HOST` 变量 |
| B | `POST /mcp` `initialize`（无鉴权） | **200**，`serverInfo {"name":"@public-ui/mcp","version":"5.0.0"}`，协议 `2025-06-18` |
| C | `POST /mcp` `tools/list`（无鉴权） | **200**，6 个工具：`search`、`fetch`、`search_templates`、`fetch_template`、`list_template_tags`、`list_template_types`（全读内置 JSON；无写入、无外连） |
| D | `POST /mcp` `initialize` + `Authorization: Bearer faketoken123` | 200，结果相同（该头被忽略） |
| E | `POST /mcp` `initialize` + `Host: evil.example` | 200，结果相同（没有 421/403） |
| F | `POST /mcp` `initialize` + `Origin: https://evil.example` 与 `Origin: null` | 200，结果相同；响应里没有任何 `Access-Control-Allow-*` 头 |
| G | `OPTIONS /mcp` + `Origin: https://evil.example`、`Access-Control-Request-Method: POST` | 200，`Allow: POST`，正文 `POST`，无 CORS 头——跨源 `fetch` 会被浏览器拦，但 DNS 重绑定后的同源页面无需预检，且 `Host: evil.example` 被接受 |
| H | `POST http://<lan-ip>:7391/mcp` `initialize` | **200**，结果相同 |
| I | `GET /mcp`（`Accept: text/event-stream`）；`GET /` | 404 `Cannot GET /mcp`；404 `Cannot GET /`（只路由了 `POST /mcp`） |
| J | `POST /mcp` 正文 `{bad` | 400，Express 默认 HTML 错误页，带 `SyntaxError …` 栈 |
| K | stdio `node dist/cli.mjs`，原始 stdout | `📚 Initializing template index...` 与 `✅ Template index loaded with 79 resources` 两行出现在 JSON-RPC 回复之前 |
| L | stdio 经 SDK `Client` + `StdioClientTransport`（sdk 1.32.2） | 能连上、`tools/list` → 6 个工具，但客户端触发两次 `onerror: SyntaxError: Unexpected token '', "📚 Initial"… is not valid JSON` |

HTTP 服务器测完已杀（`ss -ltnpH` 回到基线 19）。未测：真实浏览器/DNS 重绑定浏览器实测（由接受 `Host` 与同源 POST 无需预检推断）、SDK stdio 客户端以外的真实 MCP 客户端、Windows/macOS、5.0.0 之后的 develop 分支。

**出处（develop 2026-12-30，`packages/tools/mcp`）。**

- `src/mcp.ts` L560-566 —— “直接运行”守卫匹配 `process.argv[1]` 以 `/mcp.ts`、`/mcp.cjs` 或 `/mcp.mjs` 结尾；这就是跑 `dist/mcp.mjs` 时启动 HTTP 服务器的入口。
- `src/mcp.ts` L571-572 —— `const app = express(); app.use(express.json());` —— 没有 CORS 中间件，没有 `Origin`/`Host` 校验。
- `src/mcp.ts` L574-587 —— 只有一条路由 `app.post('/mcp', …)`；每个请求新建一个 `StreamableHTTPServerTransport`（`sessionIdGenerator: undefined`、`enableJsonResponse: true`）。
- `src/mcp.ts` L589 —— `const port = parseInt(process.env.PORT || '3000');`；L590-591 —— `app.listen(port, () => {…})` 没传 host → `*:port`。
- `src/cli.ts` L21-22 —— `bin` 用 `StdioServerTransport`。
- `src/templates/index.ts` L44 与 L51 —— `console.log('📚 Initializing template index...')` / `console.log(\`✅ Template index loaded with …\`)` → stdio 模式下写到 stdout，而 README 说日志走 stderr。
- `README.md` → “Self-Hosted HTTP Server” 写明 `node dist/mcp.mjs` / `PORT=8080 node dist/mcp.mjs`；远程 HTTP 示例指向托管的 Vercel 端点（未测，不在范围）。仓库无 `SECURITY.md`。

**备注。**

- (1) 判定：finding (low)。HTTP 监听是文档命令主动开启的，6 个工具只读内置的公开 KoliBri 示例/规范/文档/模板，无写入、无秘密、无外连；但一旦启动就绑全网卡、接受任意 `Host`/`Origin`、无凭据，也没有绑地址的选项，任何局域网主机都能查，访问过的网页可通过 DNS 重绑定触达。
- (2) 次要功能 bug：stdio 模式不干净——两条 `console.log` 在 JSON-RPC 回复前写到 stdout；SDK 客户端因此报两次 `SyntaxError` 解析错误（1.32.2 里握手仍成功，更严格的客户端未必容忍）。
- (3) 观察项：畸形 JSON 返回带栈的 Express HTML 错误页；`PORT=abc` 静默变成 `NaN`；没有 `OPTIONS`/`DELETE`/`GET` 处理（没有 SSE 流）；每个请求新建 `StreamableHTTPServerTransport`，不签发 session id。
- (4) 上游：issue public-ui/kolibri#12101 于 2026-12-29T20:36:01Z 提交（open，公开；仓库无 SECURITY.md）。建议修法：默认绑 `127.0.0.1` 并支持显式 `HOST`，在 `/mcp` 校验 `Host`/`Origin`，可选 `MCP_TOKEN`，并把两条 `console.log` 改成 `console.error`。

**判定：finding (low)。** 按文档跑 `node dist/mcp.mjs` 的自托管 HTTP 服务器时，`@public-ui/mcp` 5.0.0 监听 `*:3000`，无鉴权、不校验 `Host`/`Origin`、没有绑地址选项；6 个工具只读内置公开文档，影响为低；stdio 模式还往 stdout 打两行日志。

**证据。** `findings/public-ui-mcp.transport.txt`；探针 `tmp/c322_probe.py`、输出 `tmp/c322_probe_A.txt`、stdio 客户端实测 `tmp/c322_client_test.mjs`；源码 `tmp/c322_mcp.ts`、`tmp/c322_templates_index.ts`、`tmp/c322_tree.json`、`tmp/c322_repo.json`；包 `/tmp/c322/v/pkg/package/`，安装副本 `/tmp/c322/app/node_modules/@public-ui/mcp/`；issue `tmp/c322_issue_body.md`、`tmp/c322_issue_req.json`、`tmp/c322_issue_resp.json`。