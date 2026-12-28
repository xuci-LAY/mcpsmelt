# `@agimon-ai/po-mcp-proxy` 0.0.1-alpha.307：可选 HTTP 监听在 `localhost` 上无客户端鉴权、不校验 Host/Origin（14,714/周）

**结论。** `@agimon-ai/po-mcp-proxy` 0.0.1-alpha.307（npm `latest`；2026-12-21..27 周下载 14,714，月下载 41,679）是一个把多个下游 stdio/HTTP MCP server 聚合成单一端点的代理。默认监听是 stdio；`mcp-serve --type http` 在 `localhost:<port>`（127.0.0.1）起 Node HTTP 服务，`/mcp` 以现代 `2026-07-28` 协议（`server/discover`、`tools/list`、`tools/call`）应答任何调用方，不要求 `Authorization` 头。带 `Host: evil.example` 或 `Origin: http://evil.example` 的请求拿到同样的 `200` 结果；匿名 `tools/call use_tool` 成功执行了被代理的下游工具（`echo`）。`--host 0.0.0.0` 无警告绑定所有网卡，局域网 IP 随后可匿名 `server/discover` 与 `tools/call`。`/admin/shutdown` 有 token 保护（无 token 401）。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME`）。** 配置里挂一个本地 stdio 夹具（`echo`），运行 `po-mcp-proxy mcp-serve -t http -p 8871 -c ./mcp-config.yaml`：

| 操作 | 观察结果 |
|---|---|
| `ss -ltnpH` | `127.0.0.1:8871`（默认 `localhost`）；`/health` 200，`protocolVersion: 2026-07-28` |
| 2025 版 `initialize`（protocol 2025-06-18） | `400 -32022 Unsupported protocol version: 2025-06-18`，`supported: ["2026-07-28"]`（SDK `legacy: 'reject'`） |
| `server/discover`（现代 `_meta` 信封 + `MCP-Protocol-Version`/`Mcp-Method` 头，无鉴权） | `200`，serverInfo `@agimon-ai/po-mcp-proxy` 0.1.0，含 `tools`/`resources`/`prompts`，instructions 列出被代理的 `fake (echo)` |
| 同上带 `Host: evil.example` 或 `Origin: http://evil.example` | `200`，响应体完全相同；`OPTIONS /mcp`（405）与 `/health` 均无 CORS 头 |
| `tools/list` | meta 模式下 2 个工具（`describe_tools`、`use_tool`） |
| 匿名 `tools/call use_tool` → `echo` | `200`，`"echo:hello from assay"` |
| 无 token `POST /admin/shutdown` | `401 Unauthorized shutdown request: invalid or missing shutdown token` |
| `-t http --host 0.0.0.0 -p 8872` | 无警告绑定 `0.0.0.0:8872`；局域网 IP `/health` 200、`server/discover` 200、`tools/call` → `"echo:lan-anon"` |

**来源。** `src/transports/http.ts` 的 `start()` 用裸 `http.createServer` 调 `server.listen(port, host)`，`/mcp` 直接进 `handleMcpRequest` → `createMcpHandler(factory, { legacy: 'reject' })`；Hono 应用上只有 `GET /health` 与带 token 校验的 `POST /admin/shutdown`。`src/commands/mcp-serve.ts` 里 `DEFAULT_HOST = 'localhost'`，可被 `--host`、`MCP_HOST` 或配置文件覆盖。`src/` 中 `origin` 出现 0 次；README 的 "Authentication boundaries" 只讲下游 URL server，对代理自身监听的调用方鉴权只字未提。SDK 文档明确说 `createMcpHandler` "deliberately validation-free"，要求调用方自己在前面加 Host/Origin 校验 —— 本包没有加。

**判定。** `finding (low)` —— 账本新增 `@agimon-ai/po-mcp-proxy` 行。HTTP 是显式 opt-in 且默认绑回环，所以是 DNS rebinding 前置条件：rebinding 网页可触达无鉴权、接受任意 `Host`/`Origin` 的 `/mcp`，调用全部被代理的下游工具；`--host 0.0.0.0` 则把同一工具面对整个局域网匿名开放。坑：`po-mcp-proxy stop --host 0.0.0.0 --port <p>` 会报 runtime 不可达（"Removed stale runtime record"）但进程仍在运行。上游：package.json 的 `repository`/`bugs` 指向 `github.com/AgiFlow/po`，API 与网页均 404；给 npm 维护者（agiflow-ai，agiflow.ai@gmail.com）的短信已存草稿 `tmp/c251_po_mcp_proxy_mail_draft.txt`，尚未发出 —— 项目 Outlook 邮箱发信被临时封禁（sendMail 403，待验证）。

**证据。** `findings/po-mcp-proxy.transport.txt`；探针文件在 `/tmp/c251/`（`srv.log`、`srv2.log`、`ws/mcp-config.yaml`、`fake.mjs`）。