# `cls-mcp-server` 1.4.2（腾讯云 CLS）：1.4.1 的传输面报告已修复——可选 `MCP_ALLOWED_ORIGINS` Origin 校验、413/400 改 JSON-RPC 错误信封、README 重写；全网卡绑定 + token 可选是文档写明的远端部署设计（周下载 1,845）

**改了什么。** `cls-mcp-server` 1.4.2（npm，2026-12-29T03:42:02Z 发布，6 个文件，解包 303,795 B，tarball sha256 `b161eb4c44e33dce325fcd733001ec4cc5335cb3adf7c2d7d94a5863676f41e6`）带上了针对我们 1.4.1 所提传输面报告 **Tencent/cls-mcp-server#29** 的修复。维护者以 *working as intended* 关闭 #29（2026-12-29T03:29:00Z）并合并了 **PR #31**（`feat(transport): add MCP_ALLOWED_ORIGINS and JSON error handler for http/sse`，2026-12-29T03:27:49Z 合并）。同日复测 1.4.2（node 22.24.0，隔离 `HOME`，清代理变量，假 `TENCENTCLOUD_SECRET_ID`/`SECRET_KEY`）：

| 测试（1.4.2） | 观察 |
|---|---|
| 默认，不设 `TRANSPORT` | stdio `initialize` → `serverInfo {"name":"cls-mcp-server","version":"1.4.2"}`，协议 2025-03-26；stderr `Started ... in stdio transport`；不开监听（`ss` 仍是 19 条基线） |
| `TRANSPORT=http PORT=7351`（无 token、无 `MCP_ALLOWED_ORIGINS`） | `ss` `LISTEN *:7351`；启动警告 `MCP_AUTH_TOKEN is not set...`；`GET /health` → 200 `{"status":"ok"}`；带 `Origin: http://evil.example` 的 `POST /mcp` `initialize` → 200（Origin 校验默认关闭，文档已写明）；`tools/list` → 20 个工具（`SearchLog`、`DescribeLogContext`、`QueryMetric` 等）；`OPTIONS /mcp` → 200 Express 默认（无 CORS 头） |
| `/mcp` 4.3 MB 请求体 | **413 `application/json`** `{"jsonrpc":"2.0","error":{"code":-32600,"message":"Request body too large."},"id":null}`——无栈、无安装路径（1.4.1 是 HTML+栈） |
| `/mcp` 畸形 JSON 请求体 | **400 `application/json`** `{"jsonrpc":"2.0","error":{"code":-32700,"message":"Parse error: invalid JSON body."},"id":null}` |
| `TRANSPORT=http PORT=7352 MCP_AUTH_TOKEN=secret-token-abc MCP_ALLOWED_ORIGINS="https://allowed.example, https://second.example/path"` | `ss` `LISTEN *:7352`；Origin 校验在 token 鉴权**之前** |
| ├ `Origin: https://evil.example`，无鉴权 | **403** `{"jsonrpc":"2.0","error":{"code":-32000,"message":"Forbidden: Origin is not allowed."},"id":null}` |
| ├ `Origin: https://evil.example`，正确 bearer | **403**（同体） |
| ├ `Origin: null`，正确 bearer | **403** |
| ├ `Origin: http://localhost:5173`（不在列表），正确 bearer | **403** |
| ├ `Origin: https://allowed.example`，无鉴权 | **401** `Unauthorized: missing or invalid bearer token.` + `WWW-Authenticate: Bearer realm="cls-mcp-server"` |
| ├ `Origin: https://allowed.example`（或带 `/path` 配置的 `https://second.example`，规范化到 origin），正确 bearer | **200** `text/event-stream`，serverInfo `cls-mcp-server 1.4.2` |
| ├ 不带 `Origin`，正确 bearer | **200**；不带 `Origin`、无鉴权 → **401** |
| ├ `OPTIONS /mcp` 预检 + `Origin: https://evil.example` | **403** JSON 信封 |
| ├ `/mcp` 4.3 MB 请求体 + `Origin: https://evil.example` + 正确 bearer | **403**（Origin 中间件先于 body 解析） |
| └ `GET /health` + `Origin: https://evil.example` | **200** `{"status":"ok"}`（文档注明始终放行） |
| `TRANSPORT=sse PORT=7353 MCP_ALLOWED_ORIGINS="https://allowed.example"`（无 token） | `ss` `LISTEN *:7353`；带 `Origin: https://evil.example` 的 `GET /sse` → **403** JSON 信封；不带 `Origin` → 200 `text/event-stream` `event: endpoint`；带 evil Origin 的 `/health` → 200 |
| 退出 | SIGTERM 后进程退出；`ss` 回到 19；cwd 与 `HOME` 无落盘文件 |

**修复在源码里的位置（1.4.2 `dist/index.js`，2,456 行）。** `parseAllowedOrigins(value)` 按逗号拆 `MCP_ALLOWED_ORIGINS`，每条用 `new URL(entry).origin` 规范化，非法条目打警告；`createOriginValidationMiddleware()` 挂在 `createHttpApp()` 和 SSE app 的**最前**：`/health` 放行、白名单为空放行（默认关闭，向后兼容）、不带 `Origin` 的请求放行，其余必须 `new URL(origin).origin` 在白名单里，否则回 403 JSON-RPC 信封（`code -32000`，`Forbidden: Origin is not allowed.`）；`Origin: null` 过不了 `new URL()`，按不在白名单处理。`createErrorHandler()` 挂在所有路由之后：`entity.parse.failed` → 400 `-32700`，413 → `-32600` `Request body too large.`，其它 4xx → `-32600` 且只回 expose 的 message，5xx → `-32603`；细节只进服务端日志，不回给客户端。`createAuthMiddleware()` 未变（401 + `WWW-Authenticate`、`timingSafeEqual`、`/health` 豁免）。README 在环境变量表里加了 `MCP_ALLOWED_ORIGINS`，写明它*只为符合 MCP 规范、不是安全控制*，`Origin` 只对浏览器来源有意义，鉴权与网络隔离仍由部署方负责；Docker 说明提示部署方加上 `MCP_AUTH_TOKEN` 和 `MCP_ALLOWED_ORIGINS`。

**为什么现在判「not a finding (by design)」。** 1.4.1 当时记 finding (low) 的依据有四条：`app.listen(port)` 不带 host（全网卡、无 `HOST` 环境变量）、token 可选、不校验 Origin/Host、413 HTML 栈页。到 1.4.2：413/400 的栈页已修；符合 MCP Streamable HTTP 规范的 Origin 校验已可用（`MCP_ALLOWED_ORIGINS`，实测在 JSON-RPC 路径、`OPTIONS` 预检和 SSE 上都回 403，且先于鉴权）；剩下的——http/sse 绑全网卡且无回环选项、`MCP_AUTH_TOKEN` 仍可选、`Host` 不校验——是**维护者明确说明且文档写明的设计**：`http`/`sse` 是远端部署模式（README 推荐本机用 `stdio`，并要求用网络/网关手段收敛端口），维护者在 #29 的关闭评论里说明 http/sse 为远端部署绑全网卡、示例级可选 token、Host 校验交给网关都是有意为之。与 `transport_surface` 里「文档写明监听全网卡的网关」同一口径：文档与行为一致即按设计，不算缺陷。部署前仍值得知道的残留事实：选 `http`/`sse` 就会在全部网卡上开端口且没有 `HOST` 开关；`MCP_AUTH_TOKEN` 与 `MCP_ALLOWED_ORIGINS` 默认都关（启动打一行警告）；`Host` 不校验；服务无状态、每个请求独立；20 个工具用的是进程级 `TENCENTCLOUD_SECRET_ID`/`SECRET_KEY`。未复测：任何 `tools/call` 出站行为（只读审查）。

**上游经过。** Issue Tencent/cls-mcp-server#29（2026-12-28 提交）→ 维护者评论 2026-12-29T03:29:00Z（"Working as intended"，列 Addressed in #31：可选 `MCP_ALLOWED_ORIGINS` 在 token 鉴权前回 403 JSON-RPC 信封、413/400 的 JSON 错误处理保留状态码且不露栈和路径、README 重写区分本机 stdio 与远端 http/sse）→ PR #31 于 2026-12-29T03:27:49Z 合并（4 files，+332 −32，154 个测试通过含 12 个新增）→ npm 1.4.2 于 2026-12-29T03:42:02Z 发布 → 我方同日复测并在 #29 回评（comment 8173199879）。

**证据。** `findings/cls-mcp-server.transport.txt`（2026-12-28 的 1.4.1 探针 + 2026-12-29 的 1.4.2 复测）；探针输出 `tmp/c289_probe_out.txt`、脚本 `tmp/c289_probe.sh`；tarball sha256 `b161eb4c44e33dce325fcd733001ec4cc5335cb3adf7c2d7d94a5863676f41e6`，shasum `8a1496df343ff0159ea714d965308747377a4295`。