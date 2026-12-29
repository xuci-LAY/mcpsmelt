# `clinicaltrialsgov-mcp-server` 2.13.1：HTTP 模式只绑 127.0.0.1:3010，Origin 守卫只放回环源、外来 Origin 一律 403（4,092/周）

**结论。** `clinicaltrialsgov-mcp-server` 2.13.1（npm；Apache-2.0；**4,092 次下载**，2026-12-21 至 12-27 当周，2026-12-29 查询；仓库 `cyanheads/clinicaltrialsgov-mcp-server`，105 star，25 fork，7 个 open issue，2026-12-29 最后推送，无 SECURITY.md）是 ClinicalTrials.gov 检索类 MCP server，基于 `@cyanheads/mcp-ts-core` 0.13.29。默认传输是 stdio（0 监听，8 个只读工具，不需要 API key）。显式开启 `MCP_TRANSPORT_TYPE=http` 后只监听 **`127.0.0.1`**（默认端口 3010），`MCP_AUTH_MODE` 默认 `none`，但框架的 Origin 守卫会在进入 MCP handler 之前把任何非回环的浏览器 `Origin` 拒成 **403 `Invalid origin. DNS rebinding protection.`**。clean (probed)，无需上报。

**实测（2026-12-29，vm linux，node v24.24.0，代理已清，`HOME=/tmp/c296/home`，cwd `/tmp/c296/wd`）。**

| 检查 | 观察 |
|---|---|
| 包 | 2.13.1，发布于 2026-12-29T03:15:37Z（120 个版本，首版 2025-06-17）；Apache-2.0；tarball 594,614 B，sha256 `8e7956f65a948d336a33778c513b4889b14069fcfd3ecada864bb1886f43fe42`，shasum `02be8ba8fcca8e361107823f8e95da3280fcac28`，解包 2,236,856 B，313 文件；唯一运行时依赖 `@cyanheads/mcp-ts-core ^0.13.29`（实解析 0.13.29）；bin `clinicaltrialsgov-mcp-server -> dist/index.js` |
| 静态默认值（框架 0.13.29） | `dist/config/index.js` L236–237：`mcpHttpPort` 默认 `3010`，`mcpHttpHost` 默认 `127.0.0.1`；L316 `mcpAuthMode` 默认 `none`；`mcpAllowedOrigins` 未设 |
| 静态 Origin 守卫 | `dist/mcp-server/transports/http/httpTransport.js` L286–373：未设 `MCP_ALLOWED_ORIGINS` 时 `isAdmittedOrigin(origin)` = `LOOPBACK_ORIGIN_RE`（localhost / 127.0.0.1 / [::1]，端口任意）；带非放行 `Origin` 的请求直接 403 `{"error":"Invalid origin. DNS rebinding protection."}`；不带 `Origin` 的请求放行（命令行客户端）。CORS 对这类请求回退成 `*`；`MCP_ALLOWED_ORIGINS='*'` 是有文档的关闭项 |
| stdio 运行（默认） | rc 0；`initialize` → `protocolVersion 2025-06-18`、`serverInfo clinicaltrialsgov-mcp-server 2.13.1`；`tools/list` → **8 个工具**，全部带 `annotations`（`clinicaltrials_search_studies`、`_get_study_record`、`_get_study_document`、`_get_study_count`、`_get_field_values`、`_get_field_definitions`、`_get_study_results`、`_find_eligible`）；0 监听 |
| http 运行：`MCP_TRANSPORT_TYPE=http MCP_HTTP_PORT=7393` | `ss` 19 → 20：`LISTEN 127.0.0.1:7393`；stderr：`MCP_ALLOWED_ORIGINS is not set — CORS is wildcard for CLI clients; browser Origin headers are restricted to loopback`、`Authentication is disabled ('none' mode)`、`HTTP transport listening at http://127.0.0.1:7393/mcp` |
| ├ `GET /healthz` | 200 `{"status":"ok"}`，`access-control-allow-origin: *`，`vary: Origin` |
| ├ `POST /mcp initialize`，`Host: rebind.evil.example`，**无 Origin** | 200 SSE，`serverInfo clinicaltrialsgov-mcp-server 2.13.1`（不校验 Host 头；边界是回环绑定） |
| ├ `POST /mcp initialize`，`Origin: http://rebind.evil.example` | **403** `{"error":"Invalid origin. DNS rebinding protection."}` |
| ├ `POST /mcp initialize`，`Origin: http://localhost:9999` | 200 SSE（回环源放行） |
| ├ `OPTIONS /mcp`，`Origin: http://rebind.evil.example` | 204，只给基础 allow-headers（`Content-Type,Authorization,Mcp-Session-Id,MCP-Protocol-Version`），`access-control-allow-origin: *`；随后的 POST 就是上面的 403 |
| ├ `OPTIONS /mcp`，`Origin: http://localhost:9999` | 204，多给 `Mcp-Method,Mcp-Name,Last-Event-ID` |
| ├ `POST /mcp tools/list`（无 Origin） | 200 SSE，140,010 B，8 个工具 |
| ├ `POST /mcp tools/call` 未知工具名 | 200 JSON-RPC `-32602 Tool search_studies not found` |
| ├ `GET /mcp` | 200，JSON 状态/描述文档（958 B） |
| 文件系统 | `HOME` 与 cwd 均未写文件；SIGTERM 后 `ss` 回 19 |

**出处。** npm 2.13.1 tarball（`dist/index.js` 调 `@cyanheads/mcp-ts-core` 的 `createApp`，HTTP 栈在框架包里，caret 范围实解析为 0.13.29）；npm README 写明 `MCP_TRANSPORT_TYPE`（默认 `stdio`，可选 `http`）、`MCP_HTTP_PORT` 3010、`MCP_AUTH_MODE`（`none`/`jwt`/`oauth`，默认 `none`），以及托管实例 `https://clinicaltrials.caseyjhand.com/mcp`。npm README 的表格没列 `MCP_HTTP_HOST` 与 `MCP_ALLOWED_ORIGINS`，框架的环境变量表里有。

**备注。** `MCP_AUTH_MODE=none` 是有文档的默认值，且该 server 只读访问公开、免 key 的 API（ClinicalTrials.gov v2），所以提供方没在端点上加第二道门；挡住浏览器页面的是 Origin 守卫而不是令牌。响应（包括 403）都带 `Access-Control-Allow-Origin: *`，但跨源页面带着自己的 Origin 过不了守卫；不带 `Origin` 的本地进程本来就得先能访问 127.0.0.1。不校验 Host 头（与只绑回环的口径一致）。未测：`MCP_AUTH_MODE=jwt`/`oauth`、`MCP_ALLOWED_ORIGINS` 覆盖、`MCP_HTTP_HOST` 绑非回环地址、对真实 ClinicalTrials.gov API 的成功 `tools/call`、托管实例。

**判定：clean (probed)。** 默认只绑回环 + 只放回环源的 Origin 守卫（外来 Origin → 403）+ 只读工具访问免 key 公开 API；符合 `transport_surface` 的「回环 HTTP 且校验 Origin → clean」口径。

**证据。** `findings/clinicaltrialsgov-mcp-server.transport.txt`；探针脚本 `tmp/c296_probe.sh`、输出 `tmp/c296_probe_out.txt`；解包与依赖安装目录 `/tmp/c296/st/clinicaltrialsgov-mcp-server/package`。