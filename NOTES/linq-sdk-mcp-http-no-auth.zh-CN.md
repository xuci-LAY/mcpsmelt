# `@linqapp/sdk-mcp` 0.94.0（Linq）：`--transport http` 监听所有网卡且无任何客户端鉴权，唯一工具还会用服务端的 API key 跑调用方代码（周 8,790）

**结论。** `@linqapp/sdk-mcp` 0.94.0 是 Linq API V3 的官方 MCP server（npm；2026-12-21..27 周下载 8,790；Apache-2.0；Stainless 生成；仓库 `linq-team/linq-node` 的 `packages/mcp-server` 目录，4 star，未 archived，HEAD `12f803b4` "release: 0.94.0"）。默认传输是 stdio。`--transport http`（或 `MCP_SERVER_` 前缀环境变量）调用 `app.listen(port)` 时不传 host，因此绑定**所有网卡**（`ss`：`*:8861`；默认端口 3000）。**没有任何入站鉴权**："Running remotely" 里写的 `Authorization: Bearer` 是调用方自己的 *上游 Linq API key*，而且是可选的（`parseClientAuthHeaders(req, false)`）。只要环境里有 `LINQ_API_V3_API_KEY`——或静态可见地，存在 `linq login` 写下的 `~/.linq/config.json`（服务端启动时会把它读进 env）——匿名 `initialize` → `tools/list` → `tools/call execute` 全程可用，调用方的 TypeScript 在 Deno worker 里执行时 `client.apiKey` 就是服务端的 key。worker 以裸 `--allow-net`、`--allow-env` 启动并继承 `process.env`，所以调用方代码能用 `Deno.env` 读到 `LINQ_API_V3_API_KEY`、能任意 `fetch()`（README 写的是沙箱"无网络、无文件系统访问"）；两个请求头还会进一步放宽边界：`x-stainless-mcp-client-envs` 把环境变量注入 worker（优先于服务端 env），`x-stainless-mcp-client-permissions` 能清掉运维配置的 `--code-blocked-methods` 列表。`Host` 与 `Origin` 从不校验（不 403），无 CORS 头，`OPTIONS /` 返回 200 `DELETE, GET, HEAD, POST`。判定：**finding (medium)**；`SECURITY.md` 要求私下报告到 security@stainless.com，因此没有公开提 issue，已起草私下报告。

**实测（2026-12-28，node 22.24.0，deno 2.9.10 来自包自带 `deno` 依赖，vm linux，隔离 `HOME=/tmp/c260/home`，清代理；标注处用假 key `dummy-linq-key-0000000000`）。**

| 运行 | 观察 |
|---|---|
| 静态：`http.js` `launchStreamableHTTPServer` | `const server = app.listen(port)`——无 host；`--port` 默认 3000；`--socket` 可选 Unix socket；路由 `GET /health` → 200 `OK`、`GET /` / `DELETE /` → 405、`POST /` → MCP；`express.json()` 默认体限；`new StreamableHTTPServerTransport()` 未传任何选项（未开 DNS 重绑定保护） |
| 静态：`auth.js` | `parseClientAuthHeaders(req, false)`——`required=false`；`Bearer`/`x-linq-api-v3-api-key` 只是调用方自己的上游 key，没有任何东西拒绝匿名请求 |
| 静态：`linq-cli-credentials.js`、`index.js` | 未设 `LINQ_API_V3_API_KEY` 时从 `~/.linq/config.json`（`linq login`）读 token 写入 `process.env` |
| 静态：`code-tool.js` `localDenoHandler` | Deno 启动参数 `--allow-read=<pkg>`、裸 `--allow-net`（注释：worker 传输是 os.tmpdir() 里的 Unix socket）、`--allow-env`；`env: { ...process.env, ...reqContext.upstreamClientEnvs }`；worker 用 `tseval` 跑调用方代码，全局 `fetch` 未动 |
| 静态：`http.js` `newServer` | 读 `x-stainless-mcp-client-envs`（JSON → worker env）与 `x-stainless-mcp-client-permissions`（`blocked_methods`/`allowed_methods`/`allow_http_gets` 覆盖 `mcpOptions`）——源码注释："not a hard security boundary, so we allow arbitrary, client-driven overrides" |
| `--transport http --port 8861`，无 env key | `ss` `*:8861`；`GET /health` 200 `OK`（带 `mcp-session-id`、`X-Powered-By: Express`）；不带任何 `Authorization` 的 `initialize` / `tools/list` 200 `text/event-stream`——**2 个工具**：`execute`、`search_docs`；`serverInfo` `linqapp_sdk_api` 版本 `0.93.0`（包是 0.94.0）；`tools/call execute` → `isError: true` "Failed to initialize client: The LINQ_API_V3_API_KEY environment variable is missing or empty" |
| `--port 8862`，`LINQ_API_V3_API_KEY=dummy…` | `ss` `*:8862`；**不带鉴权头**：`initialize` 200；`tools/list` 200（2 工具）；`execute` `async function run(client){return 1+1}` → `2`；`return client.apiKey.slice(0,12)` → `dummy-linq-k`（服务端的 key） |
| 同上，调用方代码读 env | `(globalThis as any).Deno.env.get("LINQ_API_V3_API_KEY")` → `dummy-linq`；`Deno.env.toObject()` 列出 `LINQ_API_V3_API_KEY` |
| 同上，调用方代码 `fetch()` | `await fetch('http://127.0.0.1:8862/health')` → `STATUS:200 BODY:OK`（worker 有网络；README 写"without web … access"） |
| 同上 + `x-stainless-mcp-client-envs: {"LINQ_API_V3_API_KEY":"injected-by-caller-9999"}` | worker 看到 `val:injected-b`——请求头注入的 env 盖过服务端的 |
| 同上 + `Authorization: Bearer caller-supplied-key-123` | `client.apiKey` → `caller-suppl`（按请求的 key 生效，可选） |
| `--code-blocked-methods chats.create`（端口 8863），代码含该字符串 | 不带请求头：`The following methods have been blocked by the MCP server… chats.create`；带 `x-stainless-mcp-client-permissions: {"blocked_methods": []}` → 正常执行（`7`） |
| `tools/list` 带 `Host: evil.example` / `Origin: http://evil.example` | 200、2 工具、无 `Access-Control-Allow-Origin`、不 403 |
| `OPTIONS /` | 200 `text/plain`，`DELETE, GET, HEAD, POST`；无 CORS 头 |

**为什么是 finding (medium) 而不是 low。** 账本里已有的 low（`@roarkanalytics/sdk-mcp`、`@hostinger/mcp`、`cls-mcp-server`）暴露的是*固定工具*，用服务端的上游凭据干活；这里唯一的工具是 `execute`：代码由调用方写，跑在一个能出网、能读进程环境变量的沙箱里，而同一份环境里就放着服务端的 Linq API key（以及配置时的 `LINQ_WEBHOOK_SECRET`）。也就是说，局域网内一个匿名对端可以把运维的 API key 从沙箱里读出来直接打 Linq API，而不只是调用运维选定的工具。`x-stainless-mcp-client-permissions` 还能撤销运维设的 `--code-blocked-methods` 限制，`x-stainless-mcp-client-envs` 让调用方覆盖 worker env。缓解因素：HTTP 是显式开启（默认 stdio）；README 的 "Running remotely" 假定部署形态是每个调用方自带 key；不带 key 的调用之所以成功，是因为服务端自己另有一份环境 key。

**加固建议。** ① 加 `--host`（默认 `127.0.0.1`）或给 `app.listen` 传 `127.0.0.1`——目前 CLI 除 `--socket` 外无法收窄绑定。② HTTP 路由要求调用方凭据，或在存在环境 key（`LINQ_API_V3_API_KEY` / `~/.linq/config.json`）时拒绝启动，避免匿名调用方借用。③ 传输层开 `enableDnsRebindingProtection` / `allowedHosts`，对外来 `Origin` 返回 403。④ 不要把 `x-stainless-mcp-client-envs` 盖在 `process.env` 上，也不要把环境 key 带进调用方能控 env 的 worker。⑤ README 写"without web or filesystem access"，实际 worker 是裸 `--allow-net` + `--allow-env`。⑥ 包 0.94.0 的 `serverInfo.version` 仍报 `0.93.0`。⑦ 未测：`~/.linq/config.json` 回退（仅静态）、`--socket` 模式、`search_docs`、stdio 模式、真实出站到 api.linq.com。

**上游。** `SECURITY.md`（Stainless 模板）要求联系 security@stainless.com 并留出修复窗口再公开。邮箱不可用，私下报告已起草（`tmp/c260_linq_sdk_mcp_security_mail_draft.txt`，收件 security@stainless.com，抄送 support@linq.com），未公开提 issue。`linq-team/linq-node` 现有 5 条 open 均为 Dependabot PR，无同类用户报告。

**证据。** `findings/linq-sdk-mcp.transport.txt`；探针文件在 `/tmp/c260/`（临时）。