# `endfield-mcp` 0.6.0：可选 stateless HTTP 默认绑 `0.0.0.0:3000`，无鉴权、不校验 Host/Origin、无 CORS——README 全部写明（周下载 2,117）

**结论。** `endfield-mcp` 0.6.0（npm；MIT；2026-12-21 至 12-27 一周 **2,117 次下载**，2026-12-29 查询；仓库 `3aKHP/Endfield-MCP`，7 star，0 个 open issue，最后推送 2026-12-21，Issues 开启，无 SECURITY.md）是《明日方舟：终末地》同人 MCP server，提供游戏文本、图片与 Wiki 查询（Bun 运行时，9 个只读工具）。默认（`EF_TRANSPORT=stdio`）不监听任何端口。可选 `EF_TRANSPORT=http` 通过 `Bun.serve` 起无状态 Streamable HTTP 端点：`HOST` 默认 `0.0.0.0`，没有鉴权、不校验 `Host`/`Origin`、无 CORS 头；每个请求独立处理，单独一个匿名 POST 就会得到响应。上游 README 在同一版本里把以上全部写明，并告诉只在本机使用的用户设 `HOST=127.0.0.1`、对外部署放在带鉴权的反向代理后面。Not a finding (by design)。

**实测（2026-12-29，vm linux，Bun 1.3.3，代理已 unset，`HOME=/tmp/c294/home`，cwd `/tmp/c294/wd`，`EF_STORY_DB` 指向不存在的文件以跳过约 350 MB 的快照自动安装，因此本地数据工具报“不可用”）。**

| 检查 | 观察 |
|---|---|
| 包 | 解包 319 个文件 / 1,393,329 B（tarball 348,594 B，sha256 `c9f4985983f6b8813d92b6d809f4b6878a2033ec36efb88c6b28e133dc39f231`，shasum `1bacb3131fe9b0c8ee5ebfe2e5b2f8d0aae5135c`）；2026-12-21T17:59:29Z 发布（首个 2026-06-22，共 12 个版本）；`bin` `endfield-mcp` → `dist/server.js`（`#!/usr/bin/env bun`）；engines `bun >=1.2`；依赖 `@modelcontextprotocol/sdk ^1.32.2`（解析 1.32.3）、`zod ^3.25.0`；tarball 只含 `dist/`，无 README |
| 静态传输 | `dist/server.js` 按 `EF_TRANSPORT` 分发（默认 `stdio`；`http` 或 `streamable-http` → `runHttp`）；`dist/transports/http.js` 每个请求新建 `WebStandardStreamableHTTPServerTransport({ sessionIdGenerator: undefined })`（未传 `allowedHosts`/`allowedOrigins`/`enableDnsRebindingProtection`）并调 `Bun.serve({ port, hostname: opts.host, fetch })`；路由：`GET /health`、`POST /mcp`（其它方法 405 `allow: POST`），其余 404 `Not Found`；无鉴权中间件、无 CORS 头 |
| 默认主机 | `dist/config.js`：`httpHost: process.env["HOST"] ?? "0.0.0.0"`；`PORT` 默认 3000 |
| 运行 1：`EF_TRANSPORT=http PORT=7392`（不设 `HOST`） | `ss` 19 → 20：`LISTEN 0.0.0.0:7392`（bun）；stderr `HTTP transport listening on 0.0.0.0:7392 (/mcp, /health)` |
| ├ `GET /health` | 503 `{"status":"unavailable","reason":"EF_STORY_DB 指向的数据库不可用：unable to open database file。…","retry":null}`（按 README 绑定快照后为 200；本次未用真实快照测） |
| ├ `POST /mcp` `initialize`，`Host: evil.example` + `Origin: http://evil.example` | **200** `Content-Type: text/event-stream`，SSE `data:` → `protocolVersion` `2025-06-18`，`capabilities.tools.listChanged: true`，`serverInfo {"name":"Endfield_Wiki_Assistant","version":"0.6.0"}`；无 `mcp-session-id` 头（无状态） |
| ├ `POST /mcp` `tools/list`（另起请求，未先握手） | **200** SSE → **9** 个工具：`ef_search`、`ef_catalog`、`ef_document`、`ef_story`、`ef_timeline`、`ef_character`、`ef_artwork`、`ef_wiki_search`、`ef_wiki_page`；9 个**均无 annotations** |
| ├ `POST /mcp` `tools/call ef_search` | 200 SSE，`isError: true`，文本 `本地游戏资料不可用：EF_STORY_DB 指向的数据库不可用：…`（本次未装本地数据） |
| ├ `POST /mcp` `tools/call ef_wiki_search {"query":"Endfield"}` | **200** SSE，结果文本以 `# Search "Endfield" (3736 matches)` 开头并附 Wiki 摘要——匿名调用成功，服务器代其访问 `https://endfield.wiki.gg`（公开 Wiki 数据，不涉及运营者凭据） |
| ├ `GET /mcp` | 405 `{"jsonrpc":"2.0","error":{"code":-32000,"message":"Method GET not supported on /mcp in stateless mode. Use POST."},"id":null}`，`allow: POST` |
| ├ `OPTIONS /mcp`（`Origin: http://evil.example`，`Access-Control-Request-Method: POST`） | 405 同一 JSON 错误体，`allow: POST`，**无 `Access-Control-*` 头** |
| ├ `GET /nope` | 404 `text/plain` `Not Found` |
| ├ stderr | 共 4 行（启动 3 行 + SIGTERM）；无逐请求日志 |
| 运行 2：`HOST=127.0.0.1` | `ss` `LISTEN 127.0.0.1:7392`；stderr `HTTP transport listening on 127.0.0.1:7392`——文档写的覆盖开关有效 |
| 运行 3：默认 `stdio`（不设 `EF_TRANSPORT`） | stdin/stdout 换行 JSON-RPC：`initialize` → `2025-06-18`、`Endfield_Wiki_Assistant` `0.6.0`；`tools/list` → 9 个工具；SIGTERM → 退出码 0；**0 监听**（`ss` 仍为 19） |
| 文件系统 | 三次运行均未向 `HOME` 或 cwd 写文件；每次结束 `ss` 回到 19 |

**出处。** 上游 `main` 位于 `ec960fdb146e98f034514fea4e3ee317dee8e8ec`（2026-12-21T17:54:01Z，release PR #43 合并）；`ts/src/config.ts` 第 433 行与 `ts/src/transports/http.ts` 第 94 行与 npm 0.6.0 的 `dist/` 逻辑一致。README（`sha 6f05e46536581a475d5931a9d6f9feaa44e69df7`，9,772 字符，同版本）在 Streamable HTTP 一节给出 `EF_TRANSPORT=http PORT=3000 HOST=0.0.0.0 endfield-mcp`，随后写明：*“注意：`/mcp` 与 `/health` 没有任何鉴权，能访问到端口的客户端都能调用全部工具。`HOST` 默认即 `0.0.0.0`（监听所有网卡）——只在本机使用时请显式设 `HOST=127.0.0.1`，需要对外时把它放到带鉴权的反向代理后面。”* 环境变量表列出 `EF_TRANSPORT` 默认 `stdio`、`PORT` 默认 `3000`、`HOST` 默认 `0.0.0.0`。

**判定：not a finding (by design)。** 文档与行为一致：HTTP 要显式开启，全网卡默认与无鉴权在 README 里写明并给出回环开关（`HOST`，已实测有效），对外部署路径（带鉴权的反向代理）也点名了。暴露出去的实例只提供只读的公开同人 Wiki/游戏数据（不涉运营者 API key、无文件写入路径；artwork 默认 `off`），默认 `stdio` 模式不监听任何端口。与 `transport_surface` 里「文档写明监听全网卡的网关」同一口径：文档写明且行为一致即按设计，不提 issue。部署前仍值得知道的残留事实：只设 `EF_TRANSPORT=http` 就把 `/mcp` 暴露给局域网且没有凭据；无状态 `POST` 不需要先 `initialize`；不校验 `Origin`/`Host`、无 CORS 头；`/health` 免认证。未测：真实文本快照自动安装与 6 个本地数据工具、artwork 模式（`EF_ARTWORK_MODE=off`）、GitHub workflows。

**证据。** `findings/endfield-mcp.transport.txt`；探针脚本 `tmp/c294_probe.sh`、输出 `tmp/c294_probe_out.txt`、stdio 探针输出 `tmp/c294_stdio_out.txt`；响应存档 `tmp/c294_health_body.txt`、`tmp/c294_init_body.txt`、`tmp/c294_tools_list_sse.txt`、`tmp/c294_call_local.txt`、`tmp/c294_call_wiki.txt`；tarball 解包与 `npm install --omit=dev --legacy-peer-deps` 在 `/tmp/c294/st5/endfield-mcp/package`。