# `@veyanet/mcp` 1.3.1：`npx` 直接启动一个绑 0.0.0.0:8788 的开放读取 Streamable HTTP server（默认无 Bearer，属文档写明的公共连接器），可选 `MCP_API_KEY` Bearer，CORS 白名单默认空即拒绝浏览器 Origin，无 Host/Origin 校验 —— 非 finding（by design，已探针，92/周）

**结论。** `@veyanet/mcp` 1.3.1 是 VEYA Protocol 面向 Robinhood Chain 的 MCP server（npm；MIT；2026-09-10 起 18 个版本，1.3.1 于 2026-12-08 发布；82 个文件、解包 2,876,411 B，shasum `9f3db4c1…`；bin `veya-mcp` → `dist/cli.js`，Node ≥ 20；依赖 `@modelcontextprotocol/sdk ^1.30.0`、`express ^4.21.2`、`cors ^2.8.5`、`express-rate-limit ^7.5.1`、`@veyanet/sdk 1.3.1`、`ethers ^6.17.0` 等；仓库 https://github.com/veyanet/veya-mcp 公开、MIT、0 个 open issue；`SECURITY.md` 要求私下报到 security@veyanet.tech，其支持版本表还只写到 1.2.x/1.1.x）。不带任何参数运行该 bin，会启动一个 Express Streamable HTTP server，默认绑 `0.0.0.0:8788`（可用 `HOST`/`PORT` 覆盖）；除非设置 `MCP_API_KEY`，否则**没有任何入站鉴权**：`POST /mcp` 对任何能连上端口的人都能 `initialize`、`tools/list`（75 个工具）以及 `veya_describe` / `veya_writes_status` 这类读取工具。这是文档写明的公共连接器形态：README 与 `docs/TRANSPORT.md` 把 `POST /mcp` 的鉴权写作 "None (keys are tool args)"、`HOST` 默认 `0.0.0.0`；`SECURITY.md` 写 "Public tools have no key. That is intentional."。写链/ fleet 工具以工具参数形式要求产品 `apiKey`（外加用户自己的钱包）。浏览器 `Origin` 拿不到任何 CORS 头（白名单默认空，预检失败）。传输层没有 Host/Origin 校验，也没开 DNS 重绑定保护。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已取消代理；包从 npm registry tarball 安装到 `/tmp/c334/app`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `node dist/cli.js`（PORT=39472，未设 HOST、未设 MCP_API_KEY） | `ss` → **`0.0.0.0:39472`**（全网卡；默认端口 8788） |
| B | `GET /health` | **200** JSON `{status:"ok", service:"@veyanet/mcp", version:"1.3.1", publicMcpUrl:"https://mcp.veyanet.tech/mcp", network:"mainnet", writesEnabled:true, operatorRelayerWrites:false, sealed:"AES-256-GCM", paidCallGuard:{enabled:false}}` |
| C | `POST /mcp` initialize，无 `Authorization` | **200** `text/event-stream`，`serverInfo` `@veyanet/mcp` `1.3.1`，`protocolVersion` `2025-06-18` |
| D | `POST /mcp` `tools/list`，无鉴权 | **200** SSE，47,190 字节 → **75 个工具**（`veya_describe`、`veya_ping_chain`、`veya_hash_blake3`、`veya_verify_transaction`、`veya_api_health`、`veya_prove`、`veya_seal_decision`、`veya_pq_*`、`veya_run_consensus`、`veya_sealed_execute`、`veya_set_tool_policy`、`veya_route_*`、`veya_store_memory`、`veya_read_memory`、`veya_invalidate_memory`、`veya_public_*`、`veya_*_onchain`、`veya_guest_login`、`veya_account`、`veya_tier`、`veya_list_*`、`veya_create_environment`、`veya_deploy_agent`、`veya_run_protected_execution`、`veya_boundnet_invoke`、`veya_verify_proof_api`、`veya_writes_status`、`veya_store_commitment`、`veya_attest_execution`、`veya_register_*`、`veya_anchor_*`、`veya_permissions_*`、`veya_permission_*`、`veya_emergency_stop`、`veya_tasks_*`、`veya_task_*`、`veya_activity_receipts`） |
| E | `tools/call` `veya_describe {}` / `veya_writes_status {}`，无鉴权 | **200** SSE：服务/网络/合约信息；写状态 `{userPaidWrites:true, operatorRelayerWrites:false, requires:{apiKey:"veya_dev_ or veya_live_ …", payerPrivateKey:"your wallet …"}}` |
| F | `POST /mcp` initialize 带 `Origin: http://evil.example` | **200** SSE，**无**任何 `Access-Control-Allow-*` 头 |
| G | `OPTIONS /mcp` 带 `Origin: http://evil.example`、`Access-Control-Request-Method: POST` | **200** Express 默认 `Allow: GET,HEAD,POST,DELETE`，**无** CORS 头 → 浏览器预检失败 |
| H | initialize 带 `Host: evil.example` + `Origin: http://evil.example` | **200** SSE —— 无 Host/Origin 校验 |
| I | `POST /mcp/session` initialize，再用返回的 `mcp-session-id` 发 `tools/list`；未知 sid | **200** SSE + UUID；后续 **200** → 75 个工具；未知 sid **400** `{"code":-32000,"message":"No valid MCP session"}` |
| J | `tools/call` `veya_run_consensus {apiKey:"veya_dev_fake_probe",…}` | **200** SSE `isError:true` `{"error":"fetch failed"}`，0.3 秒 —— 服务端先查产品 API 的账户，再才会调 validator；探针机连不上 api.veyanet.tech，所以没观察到拒绝本身 |
| K | 加 `MCP_API_KEY=probe-secret-123` 重启：initialize 无鉴权 / 错 Bearer / 对 Bearer | **401** `{"error":"unauthorized"}` / **401** / **200** SSE |
| L | 设 `MCP_API_KEY` 后：`POST /mcp/session` 无鉴权；`GET /mcp` `Accept: text/html`；`OPTIONS /mcp` 无鉴权 | **401**（鉴权中间件挂在 `/mcp` 前缀上，覆盖 `/mcp/session`）；**200** 5,999 字节 HTML 信息页（该路由注册在鉴权中间件之前）；**401** |

**来源。**

- `src/cli.ts:6-13`：无 `--stdio` 参数 → `startHttpServer(cfg)`；`--stdio` → `StdioServerTransport`。
- `src/config.ts:69-71`：`port: Number(process.env.PORT || 8788)`、`host: process.env.HOST || "0.0.0.0"`、`publicMcpUrl: process.env.PUBLIC_MCP_URL || "https://mcp.veyanet.tech/mcp"`；`:98-101` `corsOrigins: (process.env.CORS_ORIGIN || "").split(",").filter(Boolean)`（默认空）；`:111-114` `mcpApiKey: process.env.MCP_API_KEY?.trim() || null`（默认 null）。
- `src/http.ts:34-36` JSON 体积上限 1 MB、`trust proxy 1`；`:37-48` `cors({origin})` 在白名单为空时对任何浏览器 Origin 回 `cb(null, false)`；`:59-66` `/health`、`/healthz`、`/stats` 免鉴权；`:74-78` `GET /mcp` 且 `Accept: text/html` 返回设置说明页，注册在鉴权中间件之前；`:81-101` `handleMcp` 每次请求新建 `McpServer` + `new StreamableHTTPServerTransport({sessionIdGenerator: undefined})`，不传 `enableDnsRebindingProtection` / `allowedHosts` / `allowedOrigins`，限速 120/分；`:102-114` `requireOperatorKey` 在 `!cfg.mcpApiKey` 时直接放行，否则用 `timingSafeEqual` 比对 `extractBearer(req)`（`src/auth.ts`：`/^Bearer\s+(.+)$/i`）→ 401；`:143` `app.use("/mcp", mcpLimiter, requireOperatorKey, countToolCalls)`（前缀匹配，覆盖 `/mcp/session`）；`:149-203` 有状态 `/mcp/session` Map（上限 1000、空闲 30 分钟、`randomUUID`）；`:226-243` `app.listen(cfg.port, cfg.host)`。全文件没有 Host 或 Origin 校验。
- `src/tools/fleet.ts:24-72`：`veya_run_consensus` 与 `veya_sealed_execute` 先 `scopedKey(apiKey)` → `assertKeyRate` → `readAccountForKey(cfg, key)`，之后才调 `runConsensus(cfg.validatorNodes, …)` / `protectedExec(cfg.sealedNodeUrl, …)`；fleet 默认地址是回环 `http://127.0.0.1:7701..7703` 与 `http://127.0.0.1:7800`。
- `README.md` L195 环境变量表（`HOST` 默认 `0.0.0.0`、`PORT` 8788、`CORS_ORIGIN` 白名单为空即拒绝带凭据的浏览器 Origin）；L488-503 端点表与 Auth Model（"Public tools: no key"）；`docs/TRANSPORT.md` §3（`POST /mcp` 鉴权 "None (keys are tool args)"、`POST /mcp/session` 无）与 §9 CORS；`SECURITY.md` 信任模型（"Public tools have no key. That is intentional."；fleet 默认回环、不得暴露到公网防火墙；只接受私下报 security@veyanet.tech，禁止公开 issue）。

**说明。**

- （1）不是 finding：全网卡绑定与无鉴权 `/mcp` 是文档写明的公共连接器设计（与本账本里的 `@likec4/mcp`、`@taiga-ui/mcp` 同类）；读的是公开链数据，写链与 fleet 工具要求以参数传入产品 `apiKey`（加用户钱包），且先做账户查询；对浏览器 Origin 不发任何 CORS 头，跨站页面读不到响应、JSON 预检也过不了。不在 SECURITY.md 的 in-scope 列表内；未上报。
- （2）观察项，不是 finding：完全不校验 Host/Origin，创建 transport 时未开 SDK 的 DNS 重绑定保护；`OPTIONS /mcp` 落到 Express 默认 200 `Allow`（仍无 CORS 头）；设了 `MCP_API_KEY` 时 `GET /mcp`（`Accept: text/html`）仍免鉴权返回 5,999 字节信息页；`/stats` 与两张 PNG 公开；`SECURITY.md` 支持版本表停在 1.2.x，而 npm latest 是 1.3.1。
- （3）未测：用真实产品 API key 访问 api.veyanet.tech（探针机 `fetch failed`）、真实链上读取、`--stdio` 模式、付费调用模式（`VEYA_PAID_CALLS=1` 按 README 是 78 个工具）、Windows/macOS、Node 20–22、精确的 SDK 1.30.0（安装解析到 1.32.3）。

**判定：非 finding（by design）。** 默认 HTTP 绑 `0.0.0.0:8788`，未设 `MCP_API_KEY` 时无入站鉴权；README、`docs/TRANSPORT.md` 与 `SECURITY.md` 明确写了开放读取的公共连接器模型。可选 Bearer 在 `/mcp` 与 `/mcp/session` 都生效（不带即 401），CORS 拒绝浏览器 Origin，缺 Host/Origin 校验只是加固观察项。

**证据。** `findings/veyanet-mcp.transport.txt`；探针 `tmp/c334/probe.py`、`tmp/c334/tl.py`、`tmp/c334/count.py`，输出 `tmp/c334/probe_out.txt`，日志 `/tmp/c334/srv.err`、`srv2.err`、`srv3.err`；安装副本 `/tmp/c334/app/node_modules/@veyanet/mcp/`；元数据 `tmp/c334_reg.json`、`tmp/c334/gh_repo.json`。