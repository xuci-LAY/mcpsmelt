# @rad-security/mcp-server 0.0.51 — HTTP 传输默认全网卡 + CORS 通配 + env 模式无入站鉴权（finding medium）

**判定：** finding（medium）—— 在 Node 22.24.0（Linux）上实测。上游 `rad-security/mcp-server` 没有 `SECURITY.md`、GitHub 私下漏洞报告（PVR）关闭、issue 开放（0 open；历史上 1 个测试 issue + 49 个 PR），因此走公开 issue：https://github.com/rad-security/mcp-server/issues/61

## 是什么

- npm `@rad-security/mcp-server` 0.0.51 —— "RAD Security MCP Server for AI-powered security insights"：给 RAD Security 账号用的 Kubernetes/云安全工具（containers、clusters、images、findings、runtime、audit、workflows、knowledge base、RADQL、dashboards、integrations）。MIT；作者 RAD Security；ESM；bin `mcp-server` → `dist/index.js`；engines node >=20；依赖 @modelcontextprotocol/sdk 1.32.2、cors 2.8.5、express 4.22.3、pino ^9.6.0、pino-pretty ^13.0.0、zod 4.6.7。78 个版本自 2025-04-02T13:26:21Z，0.0.51 发布于 2026-12-21T10:09:45Z；63 个文件、解包 353,175 B（dist/index.js 75,394 B、dist/client.js 12,504 B、15 个 operations 模块）；tarball 67,570 B，sha1 `4cbf9c8e82a39a2a274382c242b565bde6b37d8c` = dist.shasum，sha256 `37f489d8efd8610985d5a2bcecb2c89b1e22c6b2d81c9d0bc24a6af579181ecf`。周下载 2026-12-25..31 = **425**（35/29/191/78/55/14/23）。
- 仓库 `rad-security/mcp-server`：公开、7 star、5 fork、默认 main、MIT、has_issues true、未归档、created 2025-03-07T15:26:55Z、pushed 2026-12-21T10:07:57Z、树 43 项（38 个 blob：src/ 与 dist/ 对应，test/api-path.test.mjs、test/tenant-scope.test.mjs、Dockerfile、start.sh、3 个 workflow）。无 `SECURITY.md`（根与 .github 均无）、PVR 关闭；`issues?state=all` 返回 50 条：49 个已关闭 PR（多为安全加固：#56 路径段编码、#57 依赖升级、#59/#60 清 CVE、#41 按请求鉴权、#44 按请求工具集裁剪）和 1 个已关闭测试 issue（#14）；0 open issue、0 open PR。

## 传输面

- **默认 stdio**：SDK 低层 `Server('RAD Security MCP Server','0.0.51')` + `StdioServerTransport`；pino 日志写 fd 2，stdout 只有 JSON-RPC。
- **可选 HTTP**：`TRANSPORT_TYPE=sse|streamable`（默认 stdio，其他值启动即退出 1）。`PORT` 默认 3000。日志里写的是 `http://localhost:<port>/…`，但 `app.listen(port)` **没有 host 参数** → Node 绑定通配地址 `*:PORT`。
- **入站鉴权**：`MCP_AUTH_MODE=env|header`（默认 `env`）。`header` 只支持 streamable（header+sse 启动即退出 1）。`env` 下每个请求都直接用进程环境里的 `RAD_SECURITY_*` 凭据，无客户端鉴权（`clientForRequest()` 不论请求头如何都返回 `RadSecurityClient.fromEnv()`）。
- **streamable**：`express.json()`、`cors({origin:"*", methods:[GET,POST,OPTIONS,HEAD,DELETE], allowedHeaders:[Content-Type, Authorization, mcp-session-id, mcp-protocol-version, X-Rad-Toolkits, X-Rad-Exclude-Toolkits, X-Rad-Readonly], exposedHeaders:[mcp-session-id]})`；`POST /mcp` 无状态（`sessionIdGenerator: undefined`），`GET`/`DELETE /mcp` → 405，`GET /healthz` → 200 且无鉴权。凭据错误 → 401 + `WWW-Authenticate`（仅 header 模式会走到）。
- **sse**（代码里标注已弃用）：`cors({origin:"*", methods:[GET,POST,OPTIONS,HEAD], allowedHeaders:[Content-Type]})`，`GET /sse` → `SSEServerTransport('/messages', res)`，`POST /messages?sessionId=`，`HEAD /sse`、`HEAD /messages`、`GET /healthz`；只能用 env 凭据。
- 全程无 `Host`/`Origin` 校验；没有可限制监听地址的 `HOST` 环境变量或参数。
- **54 个工具，54/54 带 annotation**（title 都在 `annotations.title`）：42 个 `readOnlyHint: true`，12 个 `readOnlyHint: false`（ignore_cve、unignore_cve、update_security_finding_status、mark_inbox_item_as_false_positive、run_workflow、create_custom_workflow、update_custom_workflow、add_workflow_schedule、update_workflow_schedule、delete_workflow_schedule、create_dashboard、update_dashboard），其中 3 个 `destructiveHint: true`（unignore_cve、run_workflow、delete_workflow_schedule）。无 resources、无 prompts（-32601）。`list_accounts` 只对 tenant 级客户端开放（否则返回 `{"error":"Tool \"list_accounts\" is not enabled for this session"}`）。
- 出站：`RAD_SECURITY_API_URL`（默认 https://api.rad.security）+ `/authentication/authenticate`（access key 换 token）+ REST 路径全部经 `apiPath` 标签模板（插值一律 encodeURIComponent）与 `assertSafeEndpoint` 兜底（拒绝 `?`、`#`、`\`、`..`）；查询参数走 URLSearchParams。无 fs、无 child_process。

## Finding（medium）—— HTTP 传输：全网卡监听 + `Access-Control-Allow-Origin: *` + env 模式无入站鉴权

静态（`dist/index.js` L1260-1265、L1299 为 sse；L1306-1327、L1391 为 streamable；L1205-1210 `clientForRequest`，L1220 默认 `env`）：`app.use(cors({ origin: "*", … }))` 且 `app.listen(port, …)` 不带 host；默认 `env` 模式对任何请求都使用环境凭据。

实测（Node 22.24.0，假 `RAD_SECURITY_*` 凭据，`RAD_SECURITY_API_URL` 指向本地假 API）：

| 检查 | 观察 |
|---|---|
| 监听（streamable PORT=38471、sse PORT=38473） | `LISTEN 0 511 *:38471 *:* users:(("node",…))`，通配双栈，sse 同 |
| `GET /healthz` 无鉴权 | 200，`ACAO: *` |
| `OPTIONS /mcp`，`Origin: https://evil.example` | 204，`ACAO: *`，允许 `Authorization`、`mcp-protocol-version`、`X-Rad-*` 头 |
| `POST /mcp` tools/list，恶意外域、**无任何凭据** | 200 `text/event-stream`，`ACAO: *`，返回完整 54 工具列表 |
| `POST /mcp` tools/call list_clusters，恶意外域、无凭据 | 200，`ACAO: *`；服务端用运营者 env 凭据去认证（假 API 收到 `POST /authentication/authenticate` 带 access_key_id/secret_key，随后 `GET /accounts/probeacct/clusters?page_size=50&page=1` 带 `Authorization: Bearer ory_st_probe_session_token`），并把 API 返回体原样交给调用方 |
| `MCP_AUTH_MODE=header` 无 Authorization | 401 + `WWW-Authenticate`（但 401 与预检仍带 `ACAO: *`） |
| `MCP_AUTH_MODE=header` 伪造格式头 `Bearer abc` | 401，并回显凭据格式要求 |
| sse：`OPTIONS /sse` 恶意外域、`HEAD /sse` | 204 `ACAO: *`；200 `ACAO: *` |

为什么文档里那句提示不够：README 确实写了 env 模式"**unauthenticated at the HTTP layer**，must not be reachable from untrusted networks"，但默认配置下根本无法做到——全网卡监听（没有 `HOST` 选项）、README 自己的 Docker 示例 `-p 3000:3000` 会发布到宿主机所有接口、每个响应都带 `ACAO: *`，意味着运营者浏览器里任意一个网页都能跨域 POST 到本机 `http://localhost:3000/mcp` 并读到结果。结果就是：局域网内任何人、或一个路过网页，都能拿运营者的 RAD Security 凭据列出并调用全部 54 个工具——包括 12 个写工具，还能读 findings、容器清单、集群数据、知识库文档；`X-Rad-Readonly: false` 请求头也可以由调用方自带。

建议修复：默认绑 `127.0.0.1`（`const host = process.env.HOST || "127.0.0.1"; app.listen(port, host, …)`），容器场景显式 `HOST=0.0.0.0`；或改用 SDK 的 `createMcpExpressApp({host, allowedHosts})`（默认 127.0.0.1 且启用 DNS rebinding Host 校验）；不配置显式 origin 白名单时不发 CORS 头；`TRANSPORT_TYPE` 为 HTTP 且未设 `MCP_AUTH_MODE` 时拒绝启动或大声告警，而不是静默 `env`。

## 观察项（未上报）

- 未知工具名返回**成功**结果（无 isError），文本 `{"error":"Tool \"does-not-exist\" is not enabled for this session"}`，既非 isError 也非 -32602。
- `list_clusters {limit: "notanumber"}` 通过了处理器（inputSchema 只是描述，处理器直接走到取 token/调 API）——服务端未做参数类型校验。
- pino 以 info 级别把每次调用的工具 `arguments` 对象写进 stderr，未脱敏（凭据来自 env 不在参数里）。
- serverInfo 名称 `RAD Security MCP Server` 0.0.51；title 均在 `annotations.title`（54/54）。
- `RAD_SECURITY_SESSION_TOKEN` 不以 `ory_st_` 开头时以 `Cookie: ory_kratos_session=…` 形式发送，否则 Bearer。
- 未做：真实 RAD Security API（无账号）、托管端点 https://api.rad.security/mcp/、Kubernetes 部署、Node 20/24、Windows/macOS、SSE 完整消息流。

## 方法备注

- `npm install @rad-security/mcp-server@0.0.51 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts`（43 MB），Node 22.24.0、npm 10.9.9、假 HOME `/tmp/c471_fakehome`。
- `tmp/c471/proj/probe471.mjs` → `tmp/c471/probe_stdio.json`（stdio）；`tmp/c471/http_probe.py` → `tmp/c471/http_probe.json`（三种模式，端口 38471–38473，`RAD_SECURITY_API_URL=http://127.0.0.1:9` 关闭端口，无真实 API 流量）；`tmp/c471/e2e_probe.py` → `tmp/c471/e2e_probe.json`（本地假 API 127.0.0.1:38479 记录请求，然后一次无凭据 tools/call）。
- 清理：三个服务进程均已终止；`ss -ltnpH | wc -l` 回到 19。
