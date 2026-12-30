# `@whichapi/macro-mcp` 0.3.0（`whichapi-macro`）：回环 MCP + REST 服务，Host 与 Origin 双重护栏、可选 bearer key、13 个工具——clean (probed)（46/周）

**结论。** `@whichapi/macro-mcp` 0.3.0 是零依赖的只读宏观数据服务器（纽约联储、FRED、财政部、TIC、每日财政部报表、联邦公报、SEC、国家统计局），同时提供 stdio MCP（`whichapi-macro mcp`，默认命令）和 HTTP 服务（`whichapi-macro serve`）：在 `127.0.0.1:3220` 上提供 `POST /mcp` 的 JSON-RPC MCP 以及 `/v1` 下的轻量 REST。回环模式下它会拒绝非回环 `Host`（421）和非回环 `Origin`（403），不发任何 CORS 头；监听非回环地址时未设 `MACRO_API_KEY` 且未加 `--allow-anonymous` 会直接拒绝启动。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm i @whichapi/macro-mcp@0.3.0 --registry=https://registry.npmjs.org` 装进 `/tmp/c352`，0 个依赖；探针环境清空 MACRO_*/WHICHAPI_*/FRED_API_KEY/SEC_USER_AGENT/TRUST_PROXY/PORT/HOST）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c352/src/package/`） | 14 个文件、解包 116,903 B，shasum 2e2269c4…；bin `whichapi-macro` → `bin/whichapi-macro.js`（3,630 B）；`src/http.js` 9,008 B、`src/mcp.js` 4,284 B、`src/stdio.js` 952 B、`src/upstream.js` 8,807 B、`src/sources.js` 20,032 B、`src/china.js` 19,964 B、`src/tools.js` 15,489 B、`src/console.js` 10,397 B；零运行时依赖；无 install/postinstall 脚本 |
| B | stdio 探针（`tmp/c352/probe_out.txt`） | initialize → serverInfo `whichapi-macro` 0.3.0、协议 2025-06-18、caps 仅 tools；`tools/list` → **13 个工具**；`resources/list` → []；`prompts/list` → []；`tools/call no_such_tool` → JSON-RPC 错误 **-32602** `Unknown tool: no_such_tool`；`list_macro_panels` → 本地文本列表；stdout 只有 JSON-RPC，stderr 一行 banner |
| C | `serve --host 0.0.0.0` 不设 key（`tmp/c352/probe2_out.txt`） | 退出码 2：`Refusing to listen on 0.0.0.0 without MACRO_API_KEY. Set a key, bind 127.0.0.1, or pass --allow-anonymous.` |
| D | 默认 `serve`（回环、无 key） | `ss -ltnpH` 仅一条 LISTEN `127.0.0.1:51055` 属服务进程，全机 19 → 20 → 退出后 19；`GET /health` 200；`GET /v1/panels` 200（2,458 B）；`POST /mcp` initialize 200；`Content-Type: text/plain` → 415；`/mcp` 调 `tools/call x` → 200 JSON-RPC 错误 -32602；`GET /v1/tools/nope` → 404；`GET /v1/tools/list_macro_panels` → 200；`GET /` → JSON 索引，`Accept: text/html` → 9,568 B 控制台页面，带 `Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`；`GET /mcp` → 405（仅 POST，无 SSE）；Host `evil.example:3220` → **421 misdirected_request**；`Origin: http://evil.example` → **403 forbidden**（`OPTIONS /mcp` 同样）；回环 Origin → 200 且**无**任何 `Access-Control-Allow-*` 头 |
| E | 回环 + 设 `MACRO_API_KEY` | 无头 → **401 unauthorized** + `WWW-Authenticate: Bearer`；`Authorization: Bearer <key>` → 200；`GET /health` 仍 200；带 key `POST /mcp` ping → 200 `{}` |
| F | `serve --host 0.0.0.0 --allow-anonymous`（无 key） | 显式开关：任意 Host/Origin 访问 `/v1/panels` 均 200，仍无 CORS 头 |

**来源。**

- `src/http.js`（L13）`LOOPBACK = new Set(['127.0.0.1', '::1', 'localhost', '[::1]'])`；`createHttpServer`（L55-60）`loopbackOnly = LOOPBACK.has(host)`；`if (!loopbackOnly && !apiKey && !options.allowAnonymous) throw new Error('Refusing to listen on … without MACRO_API_KEY. …')`。
- 请求处理顺序（L68-86）：用 `new URL('http://' + header)` 解析 `hostOf(req.headers.host)` 并与回环集合比对，回环模式下非回环 Host → 421；`/health` 和 HTML 控制台页在鉴权前返回（不含数据）；随后 `if (origin && loopbackOnly)` 非回环 Origin → 403；然后 `if (apiKey)` 用 `timingSafeEqual(sha256(头), sha256('Bearer ' + apiKey))`，不匹配 → 401 + `WWW-Authenticate: Bearer`；再按 IP 限流 120 次/分钟（仅 `TRUST_PROXY=1` 时才看 `X-Forwarded-For`）。
- `/mcp` 只接受 `POST` + `application/json`（其它方法 405——"does not open SSE streams"；其它 Content-Type 415）；请求体上限 `MAX_BODY = 64 * 1024`，超出 413；批量数组合并为一个 JSON 回复；`handleMessage` 对未知工具返回 JSON-RPC `-32602`（`src/mcp.js` L48-50）；REST `/v1/tools/{name}` 未知工具 → 404。
- `console.js` 是静态同源 HTML 页面（`connect-src 'self'`）；包内的 `fetch(` 只在浏览器端。服务端出站请求都走 `src/upstream.js` 的 `getText()`：仅 HTTPS、`ALLOWED_ORIGINS` 白名单（7 个官方主机）、拒绝带用户名/密码的 URL、响应上限 16 MiB、30 秒超时、内存缓存；FRED 与可选 WhichAPI 服务（`WHICHAPI_URL`，默认 `https://whichapi-macro.onrender.com`）按调用显式加 `allowOrigin`；`FRED_API_KEY` 须为 32 位小写字母数字且不进结果或错误信息；进入 URL 的工具入参都有正则校验（`series_id ^[A-Z0-9_]{1,40}$`、CIK 数字、US-GAAP concept `^[A-Za-z0-9_]{2,100}$`、联邦公报 agency/type 映射）。
- `src/stdio.js`（952 B）：`readline` 读 stdin → `handleRaw`，每行一条 JSON-RPC 回复，日志只走 stderr。
- `README.md`（中文）L110-114 写明默认值：只监听 127.0.0.1；回环 Host 白名单 + 拒绝非回环 Origin（防 DNS 重绑定）；设 `MACRO_API_KEY` 后除 `/health` 外都要 Bearer；非回环绑定无 key 拒绝启动，除非 `--allow-anonymous`。

**备注。**

- (1) clean，不是 finding：默认回环 HTTP 同时有 Host 白名单与非回环 Origin 拒绝，完全无 CORS 头，设 `MACRO_API_KEY` 后即强制 bearer key，非回环绑定无 key 直接拒绝启动。工具只读；未知工具 → JSON-RPC -32602；鉴权前的控制台页是静态无数据页面。
- (2) 观察项，非 finding：默认回环 `serve` 在未设 `MACRO_API_KEY` 时对同机非浏览器调用方不鉴权（文档已写，护栏覆盖浏览器与 DNS 重绑定路径）；非回环绑定加 `--allow-anonymous` 会接受任意 Host/Origin（开关名已明示）；非回环绑定会跳过 Host/Origin 检查，只剩 bearer key（`--allow-anonymous` 除外）；`fetch(..., redirect: 'follow')` 不重新校验白名单（仅当白名单主机重定向时才相关）；不带 `Accept: text/html` 的 `GET /` 在鉴权前返回静态 JSON 索引。
- (3) 未上报：已发布包为 clean；仓库 `GgMacroFinance-dotcom/Intelligent-Position-release` 有 SECURITY.md，要求走 GitHub Private Vulnerability Reporting，且无缺陷可报。
- (4) 未测：12 个联网工具（需要访问官方主机及/或 `FRED_API_KEY`、`WHICHAPI_API_KEY`、`SEC_USER_AGENT`）；托管服务 `whichapi-macro`；真实代理下的 `TRUST_PROXY`；国家统计局 POST 路径。

**判定：clean (probed)。** 13 个工具；默认仅回环；回环下 Host → 421、Origin → 403；无 CORS 头；设 `MACRO_API_KEY` 后无 Bearer → 401；非回环绑定无 key 退出码 2；未知工具 → -32602。

**证据。** `findings/whichapi-macro.transport.txt`；探针 `tmp/c352/probe.py`、`tmp/c352/probe2.py`、`tmp/c352/probe_out.txt`、`tmp/c352/probe2_out.txt`；registry `tmp/c352_npm.json`；仓库 `tmp/c352_gh_repo.json`、`tmp/c352/repo_SECURITY.md`；源码快照 `tmp/c352/src/package/`；`transport_surface.py` 中的 transport 条目。
