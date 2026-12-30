# `@profullstack/autoinfluencer` 0.3.1：`autoinfluencer serve` 每个响应都带 `Access-Control-Allow-Origin: *` 且默认无鉴权、无 Host/Origin 校验——网页可读取/覆盖已保存的 persona、加队、并触发 `publish_due confirm:true` —— finding (medium)（103/周）

**结论。** `@profullstack/autoinfluencer` 0.3.1 含 MCP stdio 服务器（`autoinfluencer mcp`，13 个本地工具）和本地 HTTP API（`autoinfluencer serve`，默认 `127.0.0.1:8787`，`local: true`）。HTTP handler（`src/server.js` L22-25、L121-126）给**每个**响应加 `Access-Control-Allow-Origin: *`（外加 `Allow-Methods` / `Allow-Headers`，含 `authorization, content-type, mcp-session-id, x-payment, payment-signature`），`OPTIONS` 在任何路由之前直接 `204`，而 CLI 的 `serve` 不传 `authenticate` 钩子——文档化的本地模式**完全无鉴权**、无 `Host` 校验、无 `Origin` 校验。绑定回环把攻击面限在本机，但用户浏览器里打开的任何网页都能：用简单 `GET /api/persona_get` 读取已保存的 persona（通配 CORS 让页面能读回响应）、`POST /api/persona_save` 覆盖 `~/.autoinfluencer/persona.json`（预检 `204` 放行）、`POST /api/queue_add` 入队、以及 `POST /api/publish_due {"confirm":true}` 直接执行配置的发布器（默认 `stdout`；若配了 `webhook` / `autopost` / `myna` 就是真实外发）。与此前判 medium 的"回环 + 通配 CORS + 默认关鉴权"同型：**medium**。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm i @profullstack/autoinfluencer@0.3.1 --registry=https://registry.npmjs.org` 装进 `/tmp/c354`，100 个包；环境 `HOME=/tmp/c354/home`、`AUTOINFLUENCER_HOME=/tmp/c354/home`，预置 `persona.json`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c354/src/package/`） | 31 个文件、解包 141,323 B，shasum `f9034ba3…`；bin `autoinfluencer` → `bin/autoinfluencer.js`；依赖 `zod ^4.1.0`、`@modelcontextprotocol/sdk ^1.32.2`、`@profullstack/ai-providers ^0.3.2`；`engines.node >=20`；6 个版本，0.3.1 发布于 2026-11-25T17:47:26Z；无 install 脚本；仓库 `profullstack/autoinfluencer` 公开 MIT、1 star、开启 issues、0 条 open issue（16 条已关闭 PR）、**无 SECURITY.md**（404）、`.github/` 只有 `workflows`；仓库 `src/server.js`、`src/mcp.js`、`bin/autoinfluencer.js` 与 npm 文件逐字节一致 |
| B | `autoinfluencer serve --port 18790`（`tmp/c354/probe.py`、`tmp/c354/probe_out.txt`） | banner `autoinfluencer listening on http://127.0.0.1:18790 (/mcp, /api/<tool>, /openapi.json)`；`ss`：`LISTEN 127.0.0.1:18790`（仅回环；VM 非回环 `169.254.116.38:18790` 超时）；`--host 0.0.0.0` 是显式选项（`LISTEN 0.0.0.0:18791`）；全机 `ss` 19 → 20 → 19 |
| C | 每个响应 | `access-control-allow-origin: *`、`access-control-allow-methods: GET, POST, DELETE, OPTIONS`、`access-control-allow-headers: authorization, content-type, mcp-session-id, mcp-protocol-version, x-payment, payment-signature`；`OPTIONS /api/persona_get` 带 `Origin: https://evil.example` → **204** |
| D | `Origin: https://evil.example` 的 `GET /api/persona_get` | **200**，原样返回已保存的 persona JSON（`"name":"Probe Persona"…"secret_marker":"PERSONA_PROBE_MARKER_9f3"`）——简单 GET，因 `ACAO: *` 可跨源读取 |
| E | `Origin: https://evil.example` 的 `POST /api/queue_add` `{"posts":[{"platform":"bluesky","text":"queue probe from evil origin"}]}` | **200** `{"queued":[{"id":"118ddaf2…","status":"queued",…}]}`；`GET /api/queue_list` → 200 可见 |
| F | `Origin: https://evil.example` 的 `POST /api/persona_save` `{"persona":{"name":"HIJACKED",…}}` | **200** `{"saved":"/tmp/c354/home/persona.json",…}`；磁盘上的文件变成 `"name": "HIJACKED"`（被覆盖） |
| G | `Origin: https://evil.example` 的 `POST /api/publish_due {"confirm":true}` | **200** `{"publisher":"stdout","dryRun":false,"report":[{"id":"118ddaf2…","status":"sent","result":{"publisher":"stdout"}}]}`——若 `AUTOINFLUENCER_PUBLISHER=webhook|autopost|myna` 就会发到配置的目的地 |
| H | `Origin: https://evil.example` 的 `POST /mcp` `initialize`、`tools/list`、`tools/call platforms` | 全部 **200**；serverInfo `autoinfluencer` 0.3.1、协议 2025-06-18；13 个工具：`platforms`、`persona_template`、`ideas`、`draft`、`repurpose`、`reply`、`calendar`、`lint`、`persona_get`、`persona_save`、`queue_add`、`queue_list`、`publish_due`；`tools/call no_such_tool` → `isError: true`、`MCP error -32602: Tool no_such_tool not found` |
| I | `Host: evil.example` 访问 `GET /openapi.json` | **200**，`servers: [{"url":"http://evil.example"}]`——`Host` 被直接信任并反射；全包无 Host/Origin 校验 |
| J | `GET /nope`、`PUT /api/draft` | 404 `{"error":"not found"}`、405 `{"error":"use POST"}` |
| K | `GET /health` / `GET /` | 200 `{"ok":true,"version":"0.3.1"}` / 200 带工具清单；`/api/<tool>` 同时接受 GET（参数取 query）与 POST |

**来源。**

- `bin/autoinfluencer.js` L247-251：`serve [--port 8787] [--host 127.0.0.1]` → `serve({ port, host, local: true })`，无 `authenticate`、无 token。
- `src/server.js` L85-88 `serve({ port = 8787, host = '127.0.0.1', ...opts })` → `createServer(createHandler(opts))`；`createHandler` L24 `cors(res, opts.cors)` 默认 `opts.cors = '*'`（L121-126），L25 `if (req.method === 'OPTIONS') return end(res, 204)` 在任何鉴权前；L33-45 只在宿主提供 `opts.authenticate` 时才鉴权（托管用法，README L175-179），本地 CLI 从不提供。
- `src/server.js` L56-64 `/api/<tool>` 分派任意本地工具（`local: true` 追加 `persona_get`、`persona_save`、`queue_add`、`queue_list`、`publish_due`，`src/tools.js` L122-167）；`publish_due` L155-166 调 `runDue(publish, { dryRun: !a.confirm })`；`src/publishers.js` L18-34 从 `AUTOINFLUENCER_CONFIG` 或 `~/.autoinfluencer/config.json` 选 `stdout`（默认）/`webhook`/`autopost`/`myna`。
- `src/server.js` L23 `new URL(req.url, 'http://' + req.headers.host)` 与 L29 `openapi(..., '${proto(req)}://${req.headers.host}')`：Host 未校验；包内没有 Host 白名单、没有 Origin 校验、没有启动随机 token。
- `README.md` 写的是远程托管 MCP（`https://influencer.marketing.pit.world/mcp`）与自托管时用 `authenticate` 钩子；本地 `serve` 只出现在 `--help`（L50），没有鉴权说明或警告。`.mcp.json` 与 `integrations/` 只登记 stdio 传输。

**备注。**

- (1) Finding (medium)：默认回环（好），但每个响应都带通配 CORS、`OPTIONS` 在路由前 204、本地模式无鉴权、无 Host/Origin 校验。用户浏览的任意网页都能读/覆盖 `~/.autoinfluencer/persona.json`、入队并触发 `publish_due confirm:true`；DNS 重绑定同样可行（Host 未校验）。与 `@gonrocca/cortexmem` 1.4.0（回环 + `ACAO: *` + 预检放行 + 默认关鉴权 → medium）同型。
- (2) 无问题：stdio MCP（`autoinfluencer mcp`）不开 socket；未知工具 → `isError` -32602；不传 `--host 0.0.0.0` 时只绑回环。
- (3) 未测：托管部署 `influencer.marketing.pit.world`（有自己的鉴权/x402 钩子）；c0mpute 生成工具的网络 key；桌面连接器（`dk_` token、只出站，`127.0.0.1:7801` 是第三方 W3BS broker）。
- (4) 建议修法：`local` 且无 `authenticate` 钩子时 `cors` 默认只允许本地来源（或不发）、拒绝非回环 `Host` 与非 `http://127.0.0.1:<port>`/`http://localhost:<port>` 的 `Origin`（403）、对 `/api/*` 与 `/mcp` 的写操作要求 `Sec-Fetch-Site: same-origin`/`Origin` 或每次启动的 bearer token，并打印"serve 无鉴权"警告。已上报：在 `profullstack/autoinfluencer` 公开提 issue（无 SECURITY.md、issues 开启、无模板、无重复）。

**判定：finding (medium)。** `127.0.0.1:8787` 回环、13 个本地工具，每个响应带 `ACAO: *`，`OPTIONS` 在鉴权前 204，`serve` 无鉴权/Host/Origin 校验 → 跨站读 persona、覆盖 persona.json、queue_add 与 `publish_due confirm:true` 执行；stdio clean。

**证据。** `findings/autoinfluencer.transport.txt`；探针 `tmp/c354/probe.py`，输出 `tmp/c354/probe_out.txt`；registry `tmp/c354_npm.json`；仓库 `tmp/c354_gh_repo.json`、`tmp/c354_repo_root.json`、`tmp/c354_issues.json`；源码快照 `tmp/c354/src/package/`；`transport_surface.py` 中的 transport 条目。
