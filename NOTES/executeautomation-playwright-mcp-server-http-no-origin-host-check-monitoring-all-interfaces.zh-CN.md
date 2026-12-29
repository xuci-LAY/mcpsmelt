# `@executeautomation/playwright-mcp-server` 1.0.12：显式开启的 `--port` HTTP 模式不校验 Origin 和 Host（无 DNS 重绑定防护），且 HTTP 模式还会在所有网卡上开一个无鉴权的监控监听（9,984/周）

**结论。** `@executeautomation/playwright-mcp-server` 1.0.12 是 ExecuteAutomation 的 Playwright 浏览器自动化 MCP server（npm；MIT；2024-12-05 起 25 个版本，1.0.12 发布于 2025-12-12；83 个文件、解包 250,507 B、tarball 52,013 B，sha256 `dcf4bc8e…`；bin `playwright-mcp-server` → `dist/index.js`；仓库 `executeautomation/mcp-playwright`，5,685 star、37 条 open issue + 16 个 open PR，无 SECURITY.md，最后推送 2025-12-13）。默认传输是 stdio，不开套接字（33 个工具，含 `playwright_evaluate`、`playwright_navigate`、`playwright_get/post/put/patch/delete`）。`--port <n>` 需显式开启，MCP 主体只绑 `127.0.0.1:<n>`，**但既不校验 `Origin` 也不校验 `Host`，也没有任何凭据**：带 `Origin: https://evil.example` 或 `Host: evil.example` 的 `POST /mcp` initialize → **202 Accepted**，initialize 结果经 SSE 返回；DNS 重绑定后的网页与 `http://127.0.0.1:<n>/mcp` 同源，可触达全部 33 个工具。另外 HTTP 模式总会启动第二个 Express 监听（`startMetricsCollection(0)`），它绑在**所有网卡**的随机端口上、无鉴权，提供 `/health`、`/metrics`、`/ready`（内存、运行时长、请求计数），局域网可达。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；包从 npm tarball 装到 `/tmp/c327/app`；默认 stdio 及 `--port 39123` / `39124`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | stdio `dist/index.js` | 该 pid 无 LISTEN；initialize → `playwright-mcp 1.0.11`（包是 1.0.12），capabilities `resources:{} tools:{}`，protocolVersion 2025-06-18 |
| B | `--port 39123`，`ss -ltnpH` | `LISTEN 127.0.0.1:39123` **以及** `LISTEN *:33877`（监控，全网卡、随机端口）；控制台仍打印“bound to localhost only … Not accessible from external networks” |
| C | `GET /mcp` SSE，带 `Origin: https://evil.example`、`Host: evil.example:39123` | **200** `text/event-stream`，`event: endpoint` → `/mcp?sessionId=<uuid>` |
| D | `POST /mcp?sessionId=<真实>` initialize，无凭据，`Origin: https://evil.example` | **202 Accepted**；SSE 返回 `serverInfo playwright-mcp 1.0.11`，protocolVersion 2025-03-26 |
| E | 同上改带 `Host: evil.example` | **202 Accepted**，结果相同 |
| F | `tools/list`，无凭据 | **33 个工具**（4 个 codegen，29 个 playwright_*，含 evaluate、navigate、get/post/put/patch/delete、upload_file、save_as_pdf） |
| G | `OPTIONS /mcp` 带 `Origin` + ACRM POST；`text/plain` POST；未知会话；无会话；`DELETE /mcp` | 200 `Allow: GET,HEAD,POST`，无 `Access-Control-*`；400 content-type 不支持；400 No transport found；400 sessionId required；404 |
| H | 监控 `http://127.0.0.1:33877/health`、`/metrics`、`/ready` 及 `http://<lan-ip>:33877/metrics` | 各自 **200**，无鉴权、无 CORS 头：堆/rss 内存、运行 9.3 秒、requestCount 1——**经局域网地址也是 200** |

**出处。** `dist/http-server.js` L75 `new SSEServerTransport(messageEndpoint, res)`（未传 options；SDK 1.24.3 `sse.js` L21 默认 `enableDnsRebindingProtection: false`，L29 直接跳过校验）；L174-176 `const host = '127.0.0.1'; app.listen(port, host, …)`；L40-54 只有一个日志中间件；对全部 `dist/*.js` grep 不到任何 `Origin`、`Host`、`Authorization`、`Bearer` 或 `Access-Control-*` 处理（`cors` 依赖从未被 import）；L23-24 `MonitoringSystem({enabled:true})` + L216 `startMetricsCollection(0)`；`dist/monitoring/system.js` L154 `this.app.listen(port, cb)` 不带 host，路由 `/health` `/metrics` `/ready` 无鉴权。仓库 main 的 `src/http-server.ts` 逻辑相同（L217-221 host `127.0.0.1`，L263 `startMetricsCollection(0)`）。

**备注。** 上游相关：#248“[Bug] Monitoring endpoints expose metrics without authentication”（已存在、0 评论）已覆盖监控监听；#243 是 `playwright_navigate` 的 SSRF；#259/#258/#260 请求开启私下漏洞报告，无人回复——仓库自 2025-12-13 起维护者无推送。默认的 stdio 是干净的：无套接字，监控在 stdio 下保持 `enabled:false`。`OPTIONS` 返回 200 且无 CORS 头也挡不住：DNS 重绑定后网页同源。`serverInfo.version` 在 1.0.12 包里硬编码为 "1.0.11"。未运行：任何工具调用（会启动浏览器）、真实浏览器重绑定。上报：issue executeautomation/mcp-playwright#263。

**判定。** finding (low)——仅绑回环、显式开启的 HTTP 无鉴权且不校验 Host/Origin（DNS 重绑定可触达 33 个工具，含 JS 求值与网络请求），且 HTTP 模式另开一个全网卡无鉴权监控监听。

**证据。** `findings/playwright-mcp-server.transport.txt`、`tmp/c327/probe.py` → `tmp/c327/probe_out.txt`、`tmp/c327/probe2.py` → `tmp/c327/probe2_out.txt`。