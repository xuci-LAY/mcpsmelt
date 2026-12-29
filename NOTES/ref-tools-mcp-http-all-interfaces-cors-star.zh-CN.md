# `ref-tools-mcp` 3.0.3：`TRANSPORT=http` 绑全部网卡、`Access-Control-Allow-Origin: *`、不校验 Host/Origin，匿名调用直接用运营者的 `REF_API_KEY`（1,598/周）

**结论。** `ref-tools-mcp` 3.0.3 是 Ref 的文档搜索 MCP server（npm；2026-12-21..27 周下载 1,598；LICENSE 文件为 MIT，package.json 无 `license`/`repository` 字段；仓库 `ref-tools/ref-tools-mcp`，1,194 star，Issues 开放，无 SECURITY.md；main 仍是 3.0.3）。默认 stdio 不监听任何端口。可选开启的 `TRANSPORT=http` 模式（`PORT` 默认 8080；在 `package.json` 里是 `start:http` 脚本，在 `manifest.json` 里是 `transport` 用户配置“for cloud deployment”，在 `smithery.yaml` 里是平台层环境变量）提供 Streamable HTTP（协议 2025-06-18；2 个工具 `ref_search_documentation`、`ref_read_url`，均为 `readOnlyHint: true`），并且：(1) `httpServer.listen(HTTP_PORT)` 没传 host 参数，代码里也没有 `HOST` 变量，因此绑定全部网卡，日志却打 `http://localhost:<port>/mcp`；(2) **每个**响应（包括 `OPTIONS` 预检和 404）都带 `Access-Control-Allow-Origin: *`（外加 `Allow-Methods` / `Allow-Headers`）；(3) 构造 `StreamableHTTPServerTransport` 时没有传 `allowedHosts` / `allowedOrigins` / `enableDnsRebindingProtection`（SDK 1.32.0 三者都支持、默认全关），所以 `Host: evil.example`、`Origin: http://evil.example` 都返回 `200`；(4) 没有任何入站鉴权——只要运营者环境里有 `REF_API_KEY`（README 的 stdio 配置就是如此），匿名调用者的 `tools/call` 就会带着这把 key 出站（`X-Ref-Api-Key`），任何局域网主机或 DNS 重绑定页面都能拿运营者的 Ref 账户搜索，并按工具描述加 `ref_src=private` 搜索运营者的私有文档。纯跨源网页只在建会话这一步卡住（响应头 `mcp-session-id` 不在 `Access-Control-Expose-Headers` 里）；DNS 重绑定（外来 `Host` 被接受）或任何非浏览器局域网客户端可以走完全程。`GET /ping` 无需认证即回 `pong`。

**我们跑了什么（2026-12-29，VM linux x86_64，node 22.24.0，隔离 `HOME`/cwd，清代理，仅用哑 `REF_API_KEY`，`REF_URL` 指向本地 mock，未离开 VM）。**

| 运行 | 观察 |
|---|---|
| 默认 stdio（无 `TRANSPORT`） | 0 个 node 监听 |
| `TRANSPORT=http PORT=7341 REF_API_KEY=ref-key-PROBE-123 REF_URL=http://127.0.0.1:7398` | `ss`：`LISTEN *:7341`；stderr：`Ref MCP Server running on HTTP at http://localhost:7341/mcp` |
| `GET /ping` | `200 pong`，`Access-Control-Allow-Origin: *`、`Allow-Methods: GET,POST,OPTIONS,DELETE`、`Allow-Headers: Content-Type, MCP-Session-Id, mcp-session-id` |
| `OPTIONS /mcp`（`Origin: http://evil.example`，ACRM `POST`） | `200`，同样三个 CORS 头 |
| `GET /` | `404`，同样三个 CORS 头（在路由之前就设了） |
| `POST /mcp` `initialize`，`Host: evil.example:7341`，`Origin: http://evil.example` | `200`，发 `mcp-session-id`，`serverInfo` `Ref` 3.0.3，协议 2025-06-18 |
| `notifications/initialized` + `tools/list`（同一外来 Origin） | `202`，然后 `200` —— 2 个工具（`ref_search_documentation`、`ref_read_url`） |
| `tools/call ref_search_documentation`（`Origin: http://evil.example`，无凭据） | `200` 返回结果；mock 上游收到 `GET /search_documentation?query=probe%20query`，带 `X-Ref-Api-Key: ref-key-PROBE-123`（服务器环境变量里的 key） |
| `POST http://<局域网 IPv4>:7341/mcp` `initialize` + `tools/list` | 均为 `200`，2 个工具 |
| `POST http://<局域网 IPv4>:7341/mcp?config=<base64 {"refApiKey":"query-key-XYZ"}>`，`Origin: null`，`tools/call` | `200`；mock 上游看到的仍是 `X-Ref-Api-Key: ref-key-PROBE-123`（环境变量 key 压过 `?config=`） |
| 12 MB JSON 请求体 | 整包读完，随后被 SDK schema 拒为 `400 -32700 Parse error` —— handler 无请求体大小上限 |
| SIGTERM | 端口关闭，`ss` 回到 19，`HOME`/cwd 无文件写入 |

**出处。** `index.ts`（main，590 行）：L40 `const TRANSPORT_TYPE = process.env.TRANSPORT || 'stdio'`，L41 `const HTTP_PORT = parseInt(process.env.PORT || '8080', 10)`（无 host 变量）；L411-413 三个 `res.setHeader('Access-Control-Allow-*')` 位于请求处理函数最前；L467-475 `?config=` base64 JSON 设置 `currentApiKey`，但 L233-242 `getAuthHeaders()` 把 `process.env.REF_API_KEY` 放在最前；L484-488 `new StreamableHTTPServerTransport({ sessionIdGenerator, enableJsonResponse: true, onsessioninitialized })` 未传任何防护选项（SDK 1.32.0 构造函数：`_allowedHosts`、`_allowedOrigins`、`_enableDnsRebindingProtection = options.enableDnsRebindingProtection ?? false`）；L564-566 `httpServer.listen(HTTP_PORT, () => console.error('…http://localhost:${HTTP_PORT}/mcp'))`；L453-454 把每条 MCP 请求的 `req.headers` 打到 stderr。`manifest.json` 把 `transport`（默认 `stdio`，“http (for cloud deployment)”）和 `port`（默认 8000）暴露为用户配置；`smithery.yaml` 在平台层设 `env: TRANSPORT: "http"`；Dockerfile 无状态（`EXPOSE 8080`、`ENTRYPOINT ["node","dist/index.cjs"]`）。README 第 60 行：“This repo contains the legacy stdio server.”——全篇未提 `TRANSPORT`、`PORT`、`/ping`、CORS 头或 `?config=`。

**判定。** `finding (low)` —— 账本新增 `ref-tools-mcp` 行，transport surface 第 110 条。HTTP 是可选开启，README 让本地用户用 stdio、远程用托管 `https://api.ref.tools/mcp`，所以风险前提是运营者在本机跑 `TRANSPORT=http`（或 manifest 的 `transport: http`）；但该模式没有回环选项、没有警告、没有入站凭据、`Access-Control-Allow-Origin` 为 `*`、SDK 现成提供的 `Host`/`Origin` 防护没用上，并且把运营者的 `REF_API_KEY` 交给任何能连到端口的人。与 `@roarkanalytics/sdk-mcp`（low，账本第 1004 行）同类。已在 `ref-tools/ref-tools-mcp` 提 issue。托管 `https://api.ref.tools/mcp` 与 Smithery 部署未测。

**证据。** `findings/ref-tools-mcp.transport.txt`；探针脚本 `tmp/c292_probe.sh`、输出 `tmp/c292/probe_out.txt`；mock 上游 `tmp/c292/mock_upstream.py`（临时目录 `/tmp/c292/`）。