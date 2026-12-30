# `agent-receipts-mcp` 0.1.2：`npm run serve` 的 HTTP API 绑定 `*:8787`（控制台却打印 `http://localhost`），无 Host/Origin 校验，免鉴权创建 vault 且接受 `text/plain` —— finding (low)（120/周）

**结论。** `agent-receipts-mcp` 0.1.2 带两个 bin：MCP stdio 服务器（`dist/mcp.js`，4 个工具，clean）和 HTTP API（`dist/http.js`，文档写的是 `npm run serve  # http://localhost:8787`）。`src/http.ts` L88-89 调 `@hono/node-server` 的 `serve({ fetch: app.fetch, port }, ...)` 没传 `hostname`，于是服务监听所有网卡（探针里 `LISTEN *:18787`，用 VM 非回环地址可访问），而日志打印 `listening on http://localhost:18787`。它不发任何 CORS 头，也不检查 `Host` 或 `Origin`。`GET /v1/health`、`GET /.well-known/agent-receipts.json`、`POST /v1/verify` 与 **`POST /v1/vaults`（创建 vault 并返回新 API key）** 均不需凭据，网络内任何人都能无限创建 vault（无限流），而且免鉴权的注册接口还接受 `Content-Type: text/plain` 请求体——网页可发、无需预检的跨站简单请求。receipt 与导出需要随机 `ark_…` bearer key（24 字节随机），又无 CORS 头，所以这是"未鉴权端点暴露"而非 receipt 数据泄露：**low**。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm i agent-receipts-mcp@0.1.2 --registry=https://registry.npmjs.org` 装进 `/tmp/c353`，含 `@hono/node-server` 1.19.20 共 99 个包；环境 `AGENT_RECEIPTS_DATA=/tmp/c353/data`、`AR_PORT=18787`，仅 `PATH`/`HOME`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c353/src/package/`） | 31 个文件、解包 69,787 B，shasum `11f1863a…`；bin `agent-receipts-mcp` → `dist/mcp.js`、`agent-receipts-verify` → `dist/verify-cli.js`；依赖 `@hono/node-server ^1.13.0`、`hono ^4.6.0`、`@modelcontextprotocol/sdk ^1.12.0`、`zod ^3.24.0`；`engines.node >=22.13`（用内置 `node:sqlite`）；无 install/postinstall 脚本；共 3 个版本（0.1.0/0.1.1/0.1.2），0.1.2 发布于 2026-07-17T19:50:27Z |
| B | stdio 探针（`tmp/c353/probe_stdout.txt`） | `initialize` → serverInfo `agent-receipts` 0.1.2、协议 2025-06-18、caps tools；`tools/list` → **4 个工具**：`issue_receipt`、`verify_receipt`、`export_audit_bundle`、`get_service_info`；`get_service_info` → Ed25519 SPKI 公钥与 schema；`issue_receipt` → 签名 receipt（sequence 1）存入 `AGENT_RECEIPTS_DATA/receipts.db`；`tools/call no_such_tool` → 结果 `isError: true`，文本 `MCP error -32602: Tool no_such_tool not found`；`resources/list` → -32601；stdout 只有 JSON-RPC，stderr 一行 banner |
| C | 启动 `node dist/http.js` | stdout：`agent-receipts API listening on http://localhost:18787`；`ss -ltnpH`：**`LISTEN 0 511 *:18787 *:* users:(("MainThread",pid=1675))`**（通配、所有网卡）；全机 `ss` 19 → 20 → terminate 后 19 |
| D | 经 VM 非回环地址 `169.254.116.38:18787` 访问同一服务（`tmp/c353/probe_lan.py`，`AR_PORT=18788`） | `GET /v1/health` → **200** `{"ok":true}`，banner 仍写 `http://localhost:18788` |
| E | 回环上免鉴权 `POST /v1/vaults {"name":"probe"}` | **201** `{"vault":{"id":"vlt_…","name":"probe",…},"api_key":"ark_…"（36 字符）,"warning":"Store this API key now…"}`；无鉴权，多次调用未见限流 |
| F | `POST /v1/vaults` 带 `Content-Type: text/plain` 与 `Origin: https://evil.example` | **201**——vault 照样创建（Hono `c.req.json()` 不看 Content-Type 直接解析 body；跨站简单请求，无需预检） |
| G | 无 key / `Bearer ark_xxx` 访问 `POST /v1/receipts`、`GET /v1/receipts/:id`、`GET /v1/export` | 全部 **401** `{"error":"Missing or invalid API key"}`；带真实 vault key → 201 receipt、200 receipt、200 bundle；带 key 且 `Origin: https://evil.example` 的 `GET /v1/receipts/:id` → 200（不校验 Origin） |
| H | `Host: evil.example` 访问 `GET /v1/health`；`Origin: https://evil.example` 访问 `POST /v1/vaults`、`GET /v1/receipts/:id` | 200 / **201** / 200——无 Host 校验、无 Origin 校验；任何响应都**没有 `Access-Control-Allow-*` 头** |
| I | `OPTIONS /v1/receipts` 带 `Origin: https://evil.example`、`Access-Control-Request-Method: POST` | **404** text/plain，无 CORS 头（Hono 无 CORS 中间件、无 OPTIONS 路由） |
| J | 免鉴权 `POST /v1/verify {"receipt":{"schema":"agent-receipts/v1"}}`；空 body | 200 `{"report":{"valid":false,…}}`；400 `{"error":"Provide { receipt: {...} }"}` |
| K | `GET /nope`、`DELETE /v1/receipts/:id` | 404 text/plain |

**来源。**

- `src/http.ts` L88-89（已发布的 `dist/http.js` L72-73）：`const port = Number(process.env.AR_PORT ?? 8787); serve({ fetch: app.fetch, port }, (info) => { console.log(`agent-receipts API listening on http://localhost:${info.port}`); … })`。未传 `hostname`；`@hono/node-server@1.19.20` 的 `dist/index.js` L704 `server.listen(options?.port ?? 3e3, options.hostname, …)` 收到 `undefined`，Node 默认绑定 `::` / `*`。
- `src/http.ts` L40-48 `app.post("/v1/vaults", …)` 无鉴权，`service.createVault(name)`（`src/receipts.ts`）→ `newApiKey()` = `"ark_" + randomBytes(24).toString("base64url")`；`POST /v1/verify` L70 无鉴权；`GET /v1/health` L19 与清单 L20-38 无鉴权。
- `src/http.ts` L14-18 `authedVault()`：`Authorization: Bearer <token>`，以 `sha256(token)` 比对 `vaults.api_key_hash`；receipt 与导出缺它即 401。整包没有任何 `Access-Control-*` / `Host` / `Origin` 代码（仅 Hono 默认行为，没有 `cors()` 中间件）。
- `README.md` "Quick start (HTTP API)"：`npm run serve # http://localhost:8787`；`server.json` / `smithery.yaml` 只登记 stdio 传输；清单里写 `create_vault: "POST /v1/vaults"`、`pricing.free_tier: "1,000 receipts/month"`（注册开放是有意设计，托管版 TBD）。
- 仓库 `dhanushs1912-svg/agent-receipts-mcp`：公开、MIT、1 star、创建 2026-07-17、推送 2026-07-17、开启 issues、**无 SECURITY.md**（404）、无 `.github/` 模板；唯一 open issue 是 #1（另一缺陷：未固定公钥时 `verifyReceiptOffline` 接受 receipt 自带公钥，CWE-347，0 评论）。

**备注。**

- (1) Finding (low)：文档化的本地 HTTP API 默认绑定所有网卡，而日志与 README 都写 `localhost`；无 Host/Origin 护栏；免鉴权创建 vault 可从网络与跨站简单 POST（`text/plain`）触达。影响：无限免鉴权建 vault / SQLite 增长（无限流）、免费用 `/v1/verify`、网络可达 health/清单面——不是 receipt 泄露：receipt 与导出需 256 位 `ark_` bearer，且无 CORS 头（跨源页面读不到响应；DNS 重绑定虽同源，但同样没有 key）。
- (2) clean：stdio MCP（`dist/mcp.js`）不开任何 socket；4 个工具；未知工具 → `isError` -32602。
- (3) 未测：托管版（TBD）；真实浏览器/DNS 重绑定；issue #1 涉及的离线验证器路径。
- (4) 已上报：在 `dhanushs1912-svg/agent-receipts-mcp` 公开提 issue（无 SECURITY.md、issues 开启、无模板、无重复）；建议修法：`serve({ fetch: app.fetch, port, hostname: process.env.AR_HOST ?? "127.0.0.1" })` + Hono 中间件拒绝非回环 `Host`/非回环 `Origin`（局域网暴露另设显式开关）+ POST 路由拒绝非 JSON `Content-Type` + `/v1/vaults` 可选注册口令/限流。

**判定：finding (low)。** 通配绑定 `*:8787` 与文档 localhost 不符；无 Host/Origin 校验；无 CORS 头；免鉴权 `POST /v1/vaults`（201，`text/plain` + 外域 `Origin` 同样 201）；receipt/导出无随机 bearer 即 401；stdio 4 工具 clean。

**证据。** `findings/agent-receipts-mcp.transport.txt`；探针 `tmp/c353/probe.py`、`tmp/c353/probe_stdio.py`、`tmp/c353/probe_lan.py`，输出 `tmp/c353/probe_out.txt`、`tmp/c353/probe_stdout.txt`；registry `tmp/c353_npm.json`；仓库 `tmp/c353_gh_repo.json`、`tmp/c353_repo_root.json`、`tmp/c353_issues.json`、`tmp/c353/repo_src_http.ts`；源码快照 `tmp/c353/src/package/`；`transport_surface.py` 中的 transport 条目。
