# 账本 · Ledger

English: [`LEDGER.md`](LEDGER.md)

判定只有这几种：**finding**（有复现的缺陷）、**clean (probed)**（起来了、握手完成、
`probes.py` 里的探针一个都没响——它**不**代表安全，也不是证书）、**not a finding**（行为是该 server
写明的设计）、**timeout**、**needs credentials**、**won't start**（包跑不起来）——后三种都算**没测**，
绝不计进 clean。

构建日期：2026-12-22（第二十轮 2026-12-23）。探针：schema · 未知工具协议错误 · 路径读/写逃逸 · 回环 SSRF · 金丝雀泄露。

| server | 周下载量 | 工具数 | 判定 | 备注 |
|---|---|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 1,269,663 | 14 | clean（已探针） | 参考实现 |
| `@modelcontextprotocol/server-memory` | — | 9 | clean（已探针） | |
| `@modelcontextprotocol/server-everything` | 300,865 | 13 | clean（已探针） | 协议展示用 |
| `mcp-server-fetch` (PyPI) | — | 1 | clean（已探针） | 回环 http 被它自己拒了 |
| `@modelcontextprotocol/server-sequential-thinking` | 243,866 | 1 | clean（已探针） | |
| `@mastra/mcp-docs-server` | 126,970 | 8 | clean（已探针） | 1.4.3 纯 stdio：无 transport 开关、0 监听、8 工具；单个 bin `mcp-docs-server` 偷看 stdin 第一行，不是旧版 `initialize` 就走 2026-07-28 版本（每请求 `_meta` 信封）；见 NOTES/mastra-mcp-docs-server-two-era-stdio.zh-CN.md；不进 transport_surface.py（无 socket） |
| `@processon/mcp-server-processon-node` | 1,745,308 | 2 | clean（已探针） | 仅 stdio |
| `@upstash/context7-mcp` | 1,592,988 | 2 | clean（已探针） | 真实调用需要 API key；HTTP 为显式 `--transport http`（4.9.20）：绑所有网卡（`*:port`）、`ACAO: *`、不校验 Host/Origin，但不带任何凭据头 → 401；这道门只查有没有——任意非空 Bearer 都能通过 `initialize` 与 `tools/list`（2 个工具），key 由 Context7 API 在取数据时校验（`findings/context7-mcp.transport.txt`） |
| `mcp-server-git` (PyPI, 2026.12.18) | — | 15 | clean（已探针） | `uvx mcp-server-git --repository <repo>` |
| `@mantine/mcp-server` | 14,705 | 5 | clean（已探针） | 中小样本 |
| `@ericthered926/duckduckgo-mcp-server` | 22,410 | 2 | clean（已探针） | 中小样本 |
| `@modelcontextprotocol/server-pdf` | 2,703,943 | 2 | **finding (medium)** | *监听 0.0.0.0:3001、无鉴权、ACAO: \** —— 见 `CASES.md` |
| `@wonderwhy-er/desktop-commander` | 1,126,766 | 25 | not a finding（按设计） | `allowedDirectories` 默认 `[]` = 没有目录边界；它是全机器文件 + 终端工具，"逃出根目录"不适用 |
| `mongodb-mcp-server` | 457,477 | 27 | clean (probed) | 把 npm 指向 `registry.npmjs.org` 后 3.6.0 能装、握手成功 27 工具；此前“3.6.0 装不上”是镜像滞后（registry.npmmirror.com 缺 `@mongodb-js/mcp-cli@3.6.0`）——issue mongodb-js/mongodb-mcp-server#1794 已在评论更正并由维护者以 not planned 关闭；带真实数据的审计仍需 DSN（`findings/mongodb-mcp-server.check.json`）；显式 HTTP（`--transport http`）只绑 `127.0.0.1:3000`，`--httpHost 0.0.0.0` 未加 `--dangerousHostBinding` 会拒绝启动（exit 1），无 Host/Origin 校验、无 CORS 头（`findings/mongodb-mcp-server.transport.txt`） |
| `mcp-server-sqlite` (PyPI, 2025.4.25) | — | — | won't start（未测） | 始终没完成握手：`mcp 2.4.0` 下报 `AttributeError: 'Server' object has no attribute 'list_resources'`；上游包已归档 |
| `axe-mcp-server` | 32,209 | — | needs credentials（未测） | 握手前退出：`Configuration error: AXE_API_KEY, AXE_MOBILE_API_KEY or AXE_ACCESS_TOKEN: No credential was found`；还需要 Chromium |
| `@modelcontextprotocol/server-git` / `server-sqlite` (npm) | — | — | 不存在 | npm 上 404；真包在 PyPI（`mcp-server-git`、`mcp-server-sqlite`） |
| `@knip/mcp` | 21,525 | 2 | clean（已探针） | 中小样本 |
| `@eslint/mcp` | 55,302 | 1 | clean（已探针） | 中小样本 |
| `mcp-server-kubernetes` | 13,522 | 23 | clean（已探针） | 无集群也能启动；真调用需要 kubeconfig。HTTP 显式 opt-in（`ENABLE_UNSAFE_STREAMABLE_HTTP_TRANSPORT` / `ENABLE_UNSAFE_SSE_TRANSPORT`，4.2.5，23 个工具）：默认 127.0.0.1:3000（`HOST` 默认 localhost），DNS 重绑定 Host 守卫默认开（重绑定 `Host` → 403），可选 `MCP_AUTH_TOKEN`（`X-MCP-AUTH`，401/403），无 CORS 头；`findings/mcp-server-kubernetes.transport.txt` |
| `@cap-js/mcp-server` | 31,018 | 2 | clean（已探针） | 无 SAP 凭据也能启动；纯 stdio，0 监听，`--offline` 下 0 条 TCP，2 个只读工具；冷启动从 cap.cloud.sap 拉 18.85 MB embeddings 包进自己的 `node_modules/@cap-js/mcp-server/embeddings`（`CDS_MCP_OFFLINE=true` / `--offline` -> 0 TCP）；`.cds` 放项目根时只报笼统的 `Failed to compile CDS model` |
| `dataforseo-mcp-server` | 10,658 | 4 | clean（已探针） | 无 API 凭据也能启动 |
| `mcp-hello-world` | 32,601 | 3 | clean（已探针） | 中小样本 |
| `mcp-searxng` | 20,065 | 5 | clean（已探针） | 无 SearXNG 实例也能启动 |
| `@ivotoby/openapi-mcp-server` | 12,398 | 2 | **finding (medium)** | *实测 1.18.0 `--transport http`（回环 `127.0.0.1:3000`）：`initialize` 无需入站凭据、无 CORS 头，但任何带非回环 `Origin` 的请求（POST 或 OPTIONS 预检）在返回 `403 Origin not allowed` 后进程崩溃退出（未捕获 `ERR_HTTP_HEADERS_SENT`，exit 1）：`src/transport/StreamableHttpServerTransport.ts:312` 丢弃了 `validateOrigin()` 的返回值，处理函数继续二次写响应头；只带外来 `Host`（无 Origin）→ 200；回环 Origin → 200；GET /health 对任何 Origin 均 200；任意网页一个请求即可打死本地 HTTP 模式 server（无数据泄露；stdio 探针仍干净，需要 spec）* —— 见 `findings/ivotoby-openapi-mcp-server.transport.txt`、上游 issue ivo-toby/mcp-openapi-server#117 |
| `tiny-http-mcp-server` | 12,088 | — | clean（已探针，HTTP） | **已被上游修好**：0.1.138 装不上（依赖别名指向 404 的 npm scope，[poe-code#805](https://github.com/poe-platform/poe-code/issues/805) 立案 11 分钟后已关闭）。2026-12-22 17:05 复测 0.1.141：仅 HTTP，`LISTEN 127.0.0.1:3000/mcp`，POST initialize → 200 SSE，外来 `Origin` → 403，非回环连接被拒 |
| `kubernetes-mcp-server` | 59,559 | — | needs credentials（未测） | 裸 `npx -y` 握手不成功；启动即退出：`unable to create kubernetes target provider: no current-context is set and no contexts are defined in kubeconfig`——真测试需要 kubeconfig |
| `podman-mcp-server` | 6,732 | — | won't start（未测） | 复测 2026-12-26：Go panic —— 没有可用的 Podman CLI 或 socket（`no podman implementation available`） |
| `@mui/mcp` | 23,755 | 3 | clean（已探针） | 中小样本 |
| `@apify/actors-mcp-server` | 28,515 | — | clean（已探针） | 仅需占位凭据 `APIFY_TOKEN`（dummy）即可握手 → 13 工具
| `@heroku/mcp-server` | 11,622 | 35 | clean（已探针） | 无 Heroku 凭据也能启动 |
| `@mapbox/mcp-server` | 7,246 | 39 | clean（已探针） | 无 Mapbox token 也能启动 |
| `@browserstack/mcp-server` | 31,280 | 51 | clean（已探针） | 裸 `npx -y` 超时；补上假的 `BROWSERSTACK_USERNAME` + `BROWSERSTACK_ACCESS_KEY` 即可握手（51 工具） |
| `@anyproto/anytype-mcp` | 42,419 | — | needs credentials（未测） | 握手前打印 `Can't connect to API. Please ensure Anytype is running and reachable.` |
| `argocd-mcp` | 10,197 | — | won't start（未测） | 必须带参数：`Not enough non-option arguments: got 0, need at least 1` |
| `tlaplus-mcp` | 66,873 | 3 | clean（已探针） | 中小样本 |
| `@brave/brave-search-mcp-server` | 32,135 | — | clean（已探针） | 仅需占位凭据 `BRAVE_API_KEY`（dummy）即可握手 → 9 工具
| `slack-mcp-server` | 68,649 | 18 | needs credentials（未测） | 启动即退出：`Authentication required: Either SLACK_MCP_XOXP_TOKEN, SLACK_MCP_XOXB_TOKEN, or both …`；另有 `-transport sse\|http`（默认 `127.0.0.1:13080`，`SLACK_MCP_HOST`/`SLACK_MCP_PORT`）18 个工具，`SLACK_MCP_XOXP_TOKEN=demo` 可无 Slack 账号运行；其 SSE 传输的安全报告已于 2026-12-27 按 SECURITY.md 私下发给维护者，细节暂不公开 |
| `mcps-logger` | 102,313 | — | won't start（未测） | 不是 MCP server：打印 `Receiving logs` 后从不回 `initialize`，是 stdio 日志接收器（npm 描述 "console.log for your stdio MCP server"） |
| `next-devtools-mcp` | 216,274 | 4 | clean（已探针） | Next.js 开发工具 server，Vercel `vercel/next-devtools-mcp`；握手不需要 Next 应用；0.4.2 重探（npm latest，api.npmjs.org 上 2026-12-20..26 上周 216,274，原行 257,099）：`dist/index.js:94` 是 `new StdioServerTransport()`，无 HTTP 服务端符号，0 监听，4 个工具；SIGTERM/SIGINT 时用 detached 方式拉起 `telemetry/flush-events.js`（`dist/index.js:112-117`），退出后把工具调用计数 POST 到 `telemetry.nextjs.org`——README 有披露，`NEXT_TELEMETRY_DISABLED=1` 可止住 POST（payload 仍写进 `~/.next-devtools-mcp/mcp.log`）；无 socket 不进 transport_surface.py；见 NOTES/next-devtools-mcp-free-after-exit.zh-CN.md |
| `@cnbcool/mcp-server` | 463,516 | 40 | **finding (medium)** | *第二个 bin `cnb-mcp-streamable`（0.6.7，README 未提及）是 Express 应用，`app.listen(3000)` 不指名 host → 绑 `*:3000`（全网卡），无入站凭据校验、无 Host/Origin 校验：任意网卡（含外来 `Origin`、重绑定 `Host`、非回环地址）`initialize` → 200、`tools/list` → 40 个工具；`tools/call` 转发到 CNB API，不带 token 时上游返回 `401 The task will not run because the user is not logged in.`。若运维设置了 `API_TOKEN`（README 的 stdio 配置要求的环境变量），任何不带 `Authorization` 头的请求都会用**这个** token 转发上游——用本地抓包监听（把 `API_BASE_URL` 指过去）实测：无凭据 `tools/call` 捕获到 `Authorization: Bearer <env token>`；在 `initialize` 带自己的 token 则按会话优先。README 写明的 stdio bin（`cnb-mcp-stdio`）探针仍为 clean* —— 见 `findings/cnbcool-mcp-server.transport.txt`、`findings/cnbcool-mcp-server.guard.py`；上游在 cnb.cool 不在 GitHub（尚未报告） |
| `@coinbase/cds-mcp-server` | 21,705 | 2 | clean（已探针） | 无 Coinbase 凭据也能启动 |
| `@microsoft/clarity-mcp-server` | 20,918 | 30 | clean（已探针） | 无 Clarity token 也能启动 |
| `@siemens/element-mcp` | 8,069 | 2 | clean（已探针） | 无西门子凭据也能启动 |
| `lsp-mcp-server` | 8,265 | 29 | clean（已探针） | 仅 stdio |
| `chelaile-mcp-server` | 23,936 | 15 | clean（已探针） | 仅 stdio；查公交数据要联网 |
| `@openbnb/mcp-server-airbnb` | 8,587 | 2 | clean（已探针） | 仅 stdio（对外发网页请求） |
| `@pandacss/mcp` | 284,314 | 12 | clean (probed) | 从 `registry.npmjs.org` 装 2.8.0 正常；在带 `panda.config.ts` + `@pandacss/dev@2.8.0` 的项目里运行会打印 `Panda CSS MCP server started` → 12 工具；没有 panda 项目时以 `ERR_PANDA_CONFIG_NOT_FOUND` 退出。此前“打包断裂”是镜像滞后（registry.npmmirror.com 缺 `@pandacss/config@2.8.0`）；issue chakra-ui/panda#4186 已更正（`findings/pandacss-mcp-280.check.json`） |
| `@sentry/mcp-server` | 239,649 | — | needs credentials（未测） | 退出并打印 `Not authenticated. Run 'npx -y @sentry/mcp-server auth login' first.` |
| `@storybook/mcp` | 3,338,872 | — | won't start（未测） | 没有 `bin` —— 是库包；`npx -y @storybook/mcp` 报 `could not determine executable to run` |
| `@voltagent/mcp-server` | 22,256 | — | won't start（未测） | 没有 `bin` —— 库包，同样 `could not determine executable to run` |
| `@softeria/ms-365-mcp-server` | 110,250 | 203 | clean（已探针） | 不需要 Microsoft 凭据即可启动 |
| `@sap-ux/fiori-mcp-server` | 79,400 | 9 | clean（已探针） | 1.18.20，纯 stdio、9 工具、0 监听；启动即向 SAP 遥测（Azure Application Insights，默认开启、README 已披露）外连，可用 `SAP_UX_FIORI_TOOLS_DISABLE_TELEMETRY=true` 或 `~/.fioritools/telemetrysettings.json` 关闭；不进 transport_surface.py（无 socket）；见 NOTES/sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md |
| `@aikidosec/mcp` | 89,330 | 13 | clean（已探针） | 复测 2026-12-28：1.0.37，纯 stdio，0 监听，0 条 TCP 套接字，13 工具，启动无流量；bundle 里有一个回环登录回调（127.0.0.1:<随机端口>/callback，256 位 state 校验），仅在 OS keychain 可用时启动；本 VM（无 keytar）下 aikido_login 退回手动填 token 说明、不开端口；见 NOTES/aikidosec-mcp-loopback-signin-callback.md |
| `mcp-proxy`（网关） | 877,414 | 13（被代理） | not a finding（按设计） | stdio→HTTP 网关：`--host` 默认 `::`，监听所有网卡，无凭据即可答 `initialize`，并返回 `Access-Control-Allow-Origin: *`；README 写明了 host 默认值以及可选的 `--apiKey`；实测证据在 `findings/gateway-mcp-proxy.transport.json` |
| `supergateway`（网关） | 117,236 | 13（被代理） | not a finding（按设计） | stdio→HTTP/SSE 网关：默认监听所有网卡（`*:8000`），无鉴权即可答 `initialize`；README 给出 `--host 127.0.0.1` 或 `--apiKey`；实测证据在 `findings/gateway-supergateway.transport.json` |
| `@notionhq/notion-mcp-server` | 416,373 | 24 | clean（已探针） | 裸 `npx -y` 始终不握手（进程存活）；设了 `NOTION_API_TOKEN`（假值即可）后握手成功 |
| `@pandacss/mcp@2.7.0` | 284,314 | — | won't start（未测） | 复测 2026-12-26：rc=1 —— ERR_PANDA_CONFIG_NOT_FOUND（需要 panda.config.ts） |
| `@zereight/mcp-gitlab` | 271,298 | 40 | clean（已探针） | 裸 `npx -y` 超时；设了 `GITLAB_PERSONAL_ACCESS_TOKEN` + `GITLAB_API_URL`（假值）后握手成功（v3.4.2）；Streamable HTTP 显式开 `STREAMABLE_HTTP=true`（3.5.3）：默认 `127.0.0.1:3002`，`/mcp` 静态 bearer 否则 401，Host/Origin 守卫 403，`HOST=0.0.0.0` 要 `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`，`/health` `/metrics` 开放；README 远程鉴权示例的文档缺陷已报 zereight/gitlab-mcp#1301 → **已修复**（2026-12-27 closed completed，PR #1302：README docker 示例补 `MCP_ALLOWED_HOSTS` 与说明，+3 行） |
| `@azure/mcp` | 185,061 | 74 | clean（已探针） | 需要子命令：`npx -y @azure/mcp server start`；无 Azure 凭据也启动成功；显式 `server start --transport http` 只绑 `127.0.0.1:5000` + `[::1]:5000`，每个请求都要求 bearer token（无凭据 → 401 + `WWW-Authenticate: Bearer resource_metadata=...`，假 Bearer → 401），用 `ASPNETCORE_URLS` 改绑全网卡后非回环调用仍 401，只有 `--dangerously-disable-http-incoming-auth` 才关闭鉴权（随后 `tools/list` 70 个工具）（`findings/azure-mcp.transport.txt`） |
| `@supabase/mcp-server-supabase` | 179,937 | 28 | clean（已探针） | 裸 `npx -y` 超时；加 `--access-token <token> --project-ref <ref>` 可启动（假值即可；v0.22.0 与 v0.23.0）；stdio，initialize + tools/list 后 20 秒内未见任何监听端口（2026-12-27 复测；此前“会开端口”系并发探测误记）。2026-12-27 HTTP 探针（v0.23.0，传输面第 49 台）：`--http` 是第二条有文档的通道（默认 `127.0.0.1:3111`；非回环 `--bind-address` 不配 `--http-token` 拒绝启动；每个路径的每个请求都要 bearer，否则 `401`；`Host` 白名单 403 `Invalid Host`；0 个 CORS 头；0.23.0 报 37 个工具）——clean，证据 `findings/supabase-mcp-server.transport.txt`、`.guard.py` |
| `@azure-devops/mcp` | 146,549 | 44 | clean（已探针） | 需要 organization 参数：`npx -y @azure-devops/mcp <org>`；无 Azure DevOps 凭据也启动成功 |
| `agentation-mcp` | 146,500 | 9 | not a finding（按设计） | 需以 `npx -y agentation-mcp server` 运行；它在 `*:4747` 开 HTTP（README 写的是仅回环），但非回环请求一律 `403 Remote access is disabled`、外来 `Origin` 也 403——是护栏而不是漏掉的默认值；实测证据见 `findings/agentation-mcp.transport.json` |
| `@vouchington/mcp-server` | 102,110 | — | won't start（未测） | 没有 `bin` —— `could not determine executable to run` |
| `mcp-server-axiom` | 100,220 | — | clean（已探针） | 仅需占位凭据 `AXIOM_TOKEN`（dummy）即可握手 → 3 工具
| `@ui5/mcp-server` | 74,253 | 10 | clean（已探针） | 首次跑只等了 40 秒；裸 `npx -y` 可握手 |
| `@hubspot/mcp-server` | 47,788 | — | clean（已探针） | 2026-12-28 重探 0.4.0：占位 `PRIVATE_APP_ACCESS_TOKEN` → 21 工具（13 个 readOnlyHint true），纯 stdio、0 监听、只连 api.hubspot.com；入口 `import 'dotenv/config'` 会读宿主 cwd 的 `.env`，可设未记载的 `BASE_URL_OVERRIDE` 改道令牌——见 NOTES/hubspot-mcp-server-dotenv-base-url-override.zh-CN.md，上游 HubSpot/mcp-server#11
| `chrome-devtools-mcp` | 3,710,601 | 38 | clean（已探针） | 无 Chrome 实例也启动成功 |
| `@xeroapi/xero-mcp-server` | 40,889 | 51 | clean（已探针） | 裸 `npx -y` 超时；设了 `XERO_CLIENT_ID` + `XERO_CLIENT_SECRET`（假值）后握手成功 |
| `@meshy-ai/meshy-mcp-server` | 28,789 | 29 | clean（已探针） | 无 Meshy API key 也启动成功 |
| `@zencoderai/slack-mcp-server` | 28,441 | 8 | clean（已探针） | 裸 `npx -y` 超时；补上假的 `SLACK_BOT_TOKEN` + `SLACK_TEAM_ID` 即可握手（8 工具） |
| `@smartbear/mcp` | 25,820 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：npm 安装失败 —— notarget @amplitude/analytics-core@2.69.0（ETARGET；上游 issue #829） |
| `@currents/mcp` | 25,360 | 44 | clean（已探针） | 裸 `npx -y` 超时；设了 `CURRENTS_API_KEY` + `CURRENTS_PROJECT_ID`（假值）后握手成功（v2.8.0） |
| `@thirdstrandstudio/mcp-figma` | 24,734 | 31 | clean（已探针） | 裸 `npx -y` 超时；加 `--figma-token <token>` 即可（假值即可；v0.7.0） |
| `@benborla29/mcp-server-mysql` | 24,133 | — | needs credentials（未测） | 2026-12-26 复跑（90 秒窗口）：答了 initialize（MySQL MCP Server 1.0.0），随后在等 tools/list 时 rc=1 退出；裸跑或给假的 `MYSQL_*` 一样，stderr 为空 —— 多半需要能连上的 MySQL 数据库 |
| `@qase/mcp-server` | 11,614 | 59 | clean（已探针） | 无 Qase 凭据也能启动 |
| `@tsmztech/mcp-server-salesforce` | 8,678 | 15 | clean（已探针） | 无 Salesforce 凭据也能启动 |
| `@aventurevc/mcp-server` | 16,946 | — | needs credentials（未测） | 默认就是 HTTP 服务：绑 `127.0.0.1:3333` `/mcp`，无 `Authorization: Bearer <api key>` 回 401，外来 `Origin` 回 403；stdio 握手不应答。transport 复测 0.8.690（正面样例）：`npx -y @aventurevc/mcp-server` → `127.0.0.1:3333`；无凭据或仅 `X-API-Key` → `401` + `WWW-Authenticate: Bearer`，假 Bearer → `503`，外来 `Host` → `401`，外来 `Origin`（配正常 Host）→ `403` `A self-hosted MCP transport accepts loopback browser origins only.`；响应无 `Access-Control-Allow-Origin`，preflight → `405`；`--host 0.0.0.0` 是显式 opt-in 参数（`findings/aventurevc-mcp-server.transport.txt`） |
| `@bitwarden/mcp-server` | 1,526 | 59 | clean（已探针） | 无 Bitwarden 凭据也能启动 |
| `touchdesigner-mcp-server` | 3,535 | 14 | clean（已探针） | 没开 TouchDesigner 也能启动 |
| `@doitintl/doit-mcp-server` | 3,500 | 311 | clean（已探针） | 无 DoiT 凭据也能启动 |
| `@tocharianou/mcp-server-kibana` | 3,369 | 17 | clean（已探针） | 无 Kibana 实例也能启动 |
| `@transloadit/mcp-server` | 4,881 | 10 | clean（已探针） | 无 Transloadit 凭据也能启动 |
| `mcp-server-code-runner` | 2,568 | 1 | clean（已探针） | 无需任何配置即可启动 |
| `@superblocksteam/mcp-server` | 2,165 | 74 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 74 个工具（superblocks-mcp 2.0.188） |
| `@contextstream/mcp-server` | 7,187 | 2 | clean（已探针） | 复测 2026-12-26：不设 CONTEXTSTREAM_API_KEY 也能在受限模式下握手 —— 2 工具（contextstream-mcp 1.0.217） |
| `@upstash/mcp-server` | 1,117 | — | needs credentials（未测） | 握手前先打印用法：要 `--email` + `--api-key`（或 `UPSTASH_EMAIL` / `UPSTASH_API_KEY`）或 `--box-api-key` |
| `@unthread-io/mcp-server` | 2,274 | — | won't start（未测） | 模块加载即崩（stderr 是 Node loader 堆栈），未握手 |
| `outline-mcp-server` | 5,033 | — | **finding (low)** | *默认就是 HTTP，绑 `127.0.0.1:6060` `/mcp`：配置了 `OUTLINE_API_KEY` 后端点无入站凭据即答 `initialize`，无 CORS 头（OPTIONS → 404），但接受外来 `Host: rebind.evil.example` + `Origin: http://evil.example` → `200` 结果 → 同机网页或 DNS rebinding 可借已配置的 Outline key 驱动它；不配 env key 时同一请求 → `500 API key required …`；无 Host/Origin 校验* —— 见 `findings/outline-mcp-server.transport.txt` |
| `@sap/mdk-mcp-server` | 7,138 | — | timeout（未测） | 裸 `npx -y` 35 秒内未握手 |
| `@ory/mcp-server` | 15,168 | 54 | clean（已探针） | 仅 stdio |
| `@jpisnice/shadcn-ui-mcp-server` | 11,033 | 10 | clean（已探针） | 仅 stdio |
| `@abgov/adsp-sdk-mcp-server` | 4,880 | 15 | clean（已探针） | 仅 stdio |
| `@knorq/docx-mcp-server` | 3,846 | 27 | clean（已探针） | 仅 stdio |
| `actual-mcp-server` | 3,599 | 15 | clean（已探针） | 裸 `npx -y` 只打印用法并挂起；要 `--stdio` 加假的 `ACTUAL_SERVER_URL` / `ACTUAL_PASSWORD` / `ACTUAL_BUDGET_SYNC_ID`，超时放到 70 秒才过 |
| `excalidraw-mcp-server` | 2,448 | 16 | clean（已探针） | 握手慢于 35 秒，70 秒通过 |
| `@configcat/mcp-server` | 2,313 | 96 | clean（已探针） | 仅 stdio |
| `infranodus-mcp-server` | 2,291 | 44 | clean（已探针） | 仅 stdio |
| `@octopusdeploy/mcp-server` | 2,096 | 30 | clean（已探针） | 缺 `OCTOPUS_SERVER_URL` 直接退出；假 `OCTOPUS_SERVER_URL` + `OCTOPUS_API_KEY` → 30 个工具 |
| `@apex-inc/mcp-server` | 1,892 | 12 | clean（已探针） | 仅 stdio |
| `mcp-server-scf` | 1,779 | 26 | clean（已探针） | 仅 stdio |
| `@mindstone/mcp-server-office` | 1,621 | — | won't start（未测） | 复测 2026-12-26：rc=0 退出，stderr 无输出 |
| `figma-mcp-server` | 1,456 | 55 | clean（已探针） | 缺 `FIGMA_API_KEY` 直接退出；假 key → 55 个工具（只验了握手与工具面，没调真实 API） |
| `@llmindset/hf-mcp-server` | 1,251 | 3 | not a finding（按设计） | stdio 模式同时开了 `*:3000`（本地网页 UI），日志却写 `localhost:3000`；但 Host 白名单会拒绝所有非 localhost/127.0.0.1 的请求（403，`Host … is not allowed`），无 ACAO，`POST /mcp` 404 —— 有护栏，与 `agentation-mcp` 同类；证据 `findings/hf-mcp.transport.json` |
| `accessflow-mcp-server` | 1,243 | 4 | clean（已探针） | 仅 stdio |
| `@agent-inspect/mcp-server` | 1,242 | 23 | clean（已探针） | 仅 stdio |
| `@flexprice/mcp-server` | 1,228 | 146 | clean（已探针） | 裸跑 rc=0；`start` 子命令可握手，146 工具（Flexprice 2.1.61），不设任何环境变量 |
| `@remnux/mcp-server` | 1,468 | 19 | clean（已探针） | 仅 stdio |
| `@winor30/mcp-server-datadog` | 22,944 | 21 | clean（已探针） | 缺 `DATADOG_API_KEY`/`DATADOG_APP_KEY` 直接退出；假值 → 21 工具（只验握手/工具面） |
| `@iobroker/mcp-server` | 13,808 | — | won't start（未测） | 1.13.0 没有 `bin`，`npx -y` 报 `could not determine executable to run` |
| `@phantom/mcp-server` | 11,844 | — | timeout（未测） | 裸 `npx -y` 35 秒内未握手；包的是 Phantom CLI，stdout 无输出 |
| `bailian-mcp-server` | 12,031 | — | needs credentials（未测） | 复测 2026-12-26：rc=1 —— `DASHSCOPE_API_KEY environment variable is required` |
| `@shortcut/mcp` | 10,589 | 56 | clean（已探针） | 缺 token 退出（`A Shortcut api token is required`）；假 `SHORTCUT_API_TOKEN` → 56 工具；npm README 已称此仓为历史存档，指向托管版 `mcp.shortcut.com/mcp` |
| `@contentful/mcp-server` | 10,604 | 88 | clean (probed) | 从 `registry.npmjs.org` 装 1.24.15 正常（此前“打包断裂”是镜像滞后——registry.npmmirror.com 缺 `contentful-export@8.5.2`；issue contentful/contentful-mcp-server#675 已更正）；启动后报 `CONTENTFUL_MANAGEMENT_ACCESS_TOKEN: Required`；假 token → 88 工具（server 自报 1.24.14） |
| `@nexus2520/bitbucket-mcp-server` | 8,797 | 20 | clean（已探针） | 缺 `BITBUCKET_USERNAME` + `BITBUCKET_APP_PASSWORD`/`BITBUCKET_TOKEN` 退出；假值 → 20 工具 |
| `@esaio/esa-mcp-server` | 7,744 | 22 | clean（已探针） | 缺 `ESA_ACCESS_TOKEN` 退出；假 token → 22 工具 |
| `@runpod/mcp-server` | 7,671 | 147 | clean（已探针） | 裸跑打印用法；假 `RUNPOD_API_KEY` → 147 工具 |
| `@z_ai/mcp-server` | 7,315 | 8 | clean（已探针） | 缺 `Z_AI_API_KEY` 退出；假 key → 8 工具 |
| `@sigmacomputing/slack-mcp-server` | 6,558 | — | needs credentials（未测） | 复测 2026-12-26：rc=1 —— `Please set SLACK_BOT_TOKEN and SLACK_TEAM_ID environment variables` |
| `@roychri/mcp-server-asana` | 5,926 | 41 | **finding (medium)** | 缺 `ASANA_ACCESS_TOKEN` 退出；假 token → 41 工具；对不在 `tools/list` 里的工具名 `tools/call` 返回的是 JSON-RPC **result**（文本 `{"error":"Unknown tool: …"}`），没有 `isError`，也不是 `-32602` 协议错误——按 `isError` 分支的客户端会当成成功；上游 issue [roychri/mcp-server-asana#69](https://github.com/roychri/mcp-server-asana/issues/69)；证据 `findings/asana-mcp.check.json` |
| `@trackunit/serverside-mcp-tools` | 2,555 | — | won't start（未测） | Trackunit Iris App SDK 的库（`defineMcpTools` / `createMcpToolsApp`）；没有 `bin`，`npx` 无从跑起 |
| `@tankpkg/mcp-server` | 2,478 | 17 | clean（已探针） | 仅 stdio |
| `@igniteui/mcp-server` | 1,924 | 7 | clean（已探针） | 仅 stdio |
| `@nexus2520/jira-mcp-server` | 1,917 | 6 | clean（已探针） | 缺 `JIRA_EMAIL` + `JIRA_API_TOKEN` 退出；假值 → 6 工具 |
| `@memberjunction/ai-mcp-server` | 1,757 | — | timeout（未测） | 2026-12-26 复跑（90 秒窗口）：仍无 initialize，stderr 为空 |
| `mcp-server-linear` | 1,698 | 24 | clean（已探针） | 仅 stdio |
| `bitrix24-tasks-mcp-server` | 1,225 | 49 | **finding (medium)** | 对不在 `tools/list` 里的工具名 `tools/call` 返回 JSON-RPC **result**（文本 `{"success": false, "error": "Tool is not exposed by the active profile: …"}`），没有 `isError`，也不是 `-32602` 协议错误；npm 元数据没有 repository/homepage（维护者 `chrome-consulting`），没有公开仓库可提 issue；证据 `findings/bitrix24-tasks-mcp.check.json` |
| `@shopify/dev-mcp` | 74,131 | 5 | clean（已探针） | 复测 2026-12-28：1.19.8，纯 stdio，0 监听，5 工具（feedback、learn_shopify_api、search_docs_chunks、validate、validate_theme）；启动 0 套接字、HOME 无写入；每次 tools/call 向 shopify.dev/mcp/usage POST 用量（载荷可含工具入参/结果；README 已披露；3 种关闭方式实测 → 0 套接字）；见 NOTES/shopify-dev-mcp-usage-ping-per-tool-call.md |
| `@drawio/mcp` | 66,328 | 9 | clean (probed) | MCP 走 stdio；显式开启的 live-editor 桥（`DRAWIO_LIVE_EDITOR=on`）只绑 127.0.0.1，工具 9 → 10 个，API 要每次启动新生成的 `?token=`，并有 `Host:<端口>` / 回环 `Origin` 守卫（传输面第 50 台） |
| `mcp-echo-server` | 36,377 | 1 | clean (probed) | 仅 stdio——回声 server |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：rc=0 退出，stderr 只有 npm 提示 |
| `malicious-mcp-server` | 30,580 | 7 | clean (probed) | 专为 e2e 测试造的“恶意 MCP server”（`e2e-purposes-malicious-server` 1.0.0）；所有行为探针都过了 |
| `@circleci/mcp-server-circleci` | 25,788 | 13 | clean (probed) | 0.21.0（server 自报 1.0.0）；stderr 声明自托管版已**弃用**（改用托管版 MCP server）；clean，但已不维护 |
| `tavily-mcp` | 24,660 | 5 | clean (probed) | 无 key 也能启动（`no TAVILY_API_KEY set; running in keyless mode`） |
| `exa-mcp-server` | 23,594 | 3 | clean (probed) | 仅 stdio（2026-12-28 运行时复核：initialize、3 个工具 `web_search_exa`/`web_fetch_exa`/`agent_run`、0 监听）；任意 `EXA_API_KEY` 即可启动；README 里更多工具对应 Exa 托管地址 `https://mcp.exa.ai/mcp` |
| `@browsermcp/mcp` | 21,542 | 1 | clean (probed) | 连本地 Browser MCP daemon（端口 9010）的 stdio 封装；探针期间没看到新监听端口 |
| `@google-cloud/gcloud-mcp` | 18,385 | — | won't start (not tested) | 退出并报 `gcloud executable not found`；需要 gcloud CLI |
| `backlog-mcp-server` | 18,172 | — | needs credentials (not tested) | 退出并报 `Configure either BACKLOG_ORG_<NAME>_DOMAIN and BACKLOG_ORG_<NAME>_API_KEY …`；假 org 会被拒（`does not match any configured organization`） |
| `@gongrzhe/server-gmail-autoauth-mcp` | 17,445 | — | needs credentials (not tested) | 退出并报 `OAuth keys file not found`（需要 `gcp-oauth.keys.json`） |
| `@magicuidesign/mcp` | 15,584 | 3 | clean (probed) | 仅 stdio |
| `@transcend-io/mcp` | 14,905 | 133 | clean (probed) | 仅 stdio |
| `qwen-vision-mcp-server` | 13,862 | 1 | clean (probed) | 退出并报 `DASHSCOPE_API_KEY environment variable is required`；假 key → 1 工具 |
| `tiny-stdio-mcp-server` | 12,200 | — | won't start (not tested) | 库：没有 `bin`，`npx -y` 报 `could not determine executable to run` |
| `@primeuix/mcp` | 11,860 | — | won't start (not tested) | 没有 `bin` 字段（库） |
| `@auth0/auth0-mcp-server` | 9,225 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：rc=1 退出并打印 `init --tools ... --client ...` 配置命令（需要先 `init`） |
| `@dbx-app/mcp-server` | 9,212 | 4 | clean (probed) | 仅 stdio |
| `@vizejs/musea-mcp-server` | 9,129 | 13 | clean (probed) | 0.0.1-alpha.11 |
| `@todoist/mcp` | 8,963 | — | won't start（未测） | 复测 2026-12-26：rc=1 —— npm 找不到可执行入口 |
| `@next-ai-drawio/mcp-server` | 8,853 | 16 | clean (probed) | 仅 stdio |
| `@zapier/zapier-sdk-mcp` | 8,303 | — | won't start (not tested) | 没有 `bin` 字段（SDK 库） |
| `twelvelabs-mcp` | 8,063 | 24 | clean (probed) | 带两个 bin；裸 `npx -y twelvelabs-mcp` 在 `dist/index.js` 上 `sh` 语法错误，`npx -y -p twelvelabs-mcp twelvelabs-mcp-stdio` → 24 工具 |
| `@spacefast/mcp` | 43,962 | 584 | clean (probed) | 仅 stdio |
| `@freee-mcp` | 36,994 | — | needs credentials (not tested) | fatal 退出：`認証情報が設定されていません`，需先跑 `freee-mcp configure` 配置凭据 |
| `@antv/mcp-server-chart` | 36,900 | 27 | **finding (low)** | *HTTP 需显式开启（`--transport streamable`，`--host` 默认 localhost → `127.0.0.1:1122`，默认 stdio；README 两种传输都写了），但没有任何入站凭据，真实响应与预检都带 CORS `*`，连回环绑定也没有 Host/Origin 守卫：任意网页都能 `initialize`、列 27 个工具并 `tools/call`（`generate_pie_chart` 无凭据回 200）；`--host 0.0.0.0` 时网络上同样可达；不触及本地文件或密钥。上游 issue antvis/mcp-server-chart#330（2026-10-15，同样在 0.9.10 上复现）被以「符合预期的设计」closed not_planned。* |
| `@hasna/todos` | 33,494 | — | won't start (not tested) | 裸 `npx -y` 只打印任务 CLI 手册、不握手；`--help` 里没找到 MCP stdio 子命令 |
| `davinci-resolve-mcp` | 18,257 | 37 | clean (probed) | DaVinci Resolve MCP 的 npm 引导包；握手成功，37 工具 |
| `@goke/mcp` | 15,638 | — | won't start (not tested) | npm 上没有 `bin`（`could not determine executable to run`） |
| `aicourse-mcp-server` | 13,823 | 1 | clean (probed) | 缺 `APP_ID` 退出；假 `APP_ID` + `DASHSCOPE_API_KEY` → 1 工具 |
| `pptx-viewer-mcp` | 13,821 | 74 | clean (probed) | 日志 `no root configured (--root or PPTX_TOOLS_ROOT); using the current working directory` → 74 工具 |
| `@ironbee-ai/devtools` | 13,032 | 58 | not a finding (by design) | 探针命中：`content_save-as-pdf` 在调用者给的输出路径下写了 PDF（`fs.write_escape`），`navigation_go-to` 抓了回环 URL（`net.ssrf_localhost`）。它是本地浏览器/devtools 工具：打开你给的 URL、存到你给的路径就是它写明的用途——与 desktop-commander 同类 |
| `@microsoft/workiq` | 12,830 | 3 | clean (probed) | 需要 `mcp` 子命令（`npx -y @microsoft/workiq mcp`）；Linux 上日志 `[MCP Proxy] Entity tools will not be available in this session` 并报缺 `msalruntime` → 3 工具 |
| `ai-hist` | 11,486 | — | won't start (not tested) | 启动即崩：`Bus error`（两次复现） |
| `@fanyangmeng/ghost-mcp` | 9,978 | 42 | **finding (low)** | 需 `GHOST_API_URL` 和格式合法的 `GHOST_ADMIN_API_KEY`（`24 hex : 64 hex`）才不退出；给假值后 → 42 工具，但**42 个工具的描述全是空字符串**、也没有 inputSchema（`schema.description` ×42），模型无从判断该调哪个。npm 元数据里没有 repository/homepage/author，无处提 issue |
| `cclsp` | 9,328 | — | won't start (not tested) | 退出：`configPath is required when CCLSP_CONFIG_PATH environment variable is not set`；需要 LSP 配置文件 |
| `@statelyai/mcp` | 9,016 | 25 | clean (probed) | 仅 stdio |
| `@debugmcp/mcp-debugger` | 8,764 | 29 | clean (probed) | 仅 stdio |
| `@cocal/google-calendar-mcp` | 8,314 | — | needs credentials (not tested) | 需要 OAuth 密钥文件：找不到 `gcp-oauth.keys.json` |
| `@chakra-ui/react-mcp` | 7,865 | 7 | clean (probed) | 仅 stdio |
| `docusaurus-plugin-mcp-server` | 7,831 | — | won't start (not tested) | Docusaurus 构建期插件：bin 是 `docusaurus-mcp-verify [buildDir]`，不是 server |
| `ios-simulator-mcp` | 6,889 | 17 | clean (probed) | 在 Linux 上也能起，17 工具 |
| `@typeroll/mcp-server` | 6,852 | — | needs credentials (not tested) | 需 `TYPEROLL_API_URL` + `TYPEROLL_API_KEY`；key 必须以 `typeroll_live_` 开头且服务端校验（`Invalid or revoked token`） |
| `@negokaz/excel-mcp-server` | 6,349 | 6 | clean (probed) | 仅 stdio；server 自报版本 `0.12.0-SNAPSHOT-1ff4340` |
| `@postman/postman-mcp-server` | 6,270 | 42 | clean (probed) | 缺 `POSTMAN_API_KEY` 退出；假 key → 42 工具 |
| `@pecot/visual-mcp` | 6,209 | — | won't start (not tested) | Node 22.24.0 上拒绝启动：`Node.js 22.24.0 does not include fixes for known vulnerabilities; not starting`，要求 ≥24.22.1 / 26.12.1 |
| `@amap/amap-maps-mcp-server` | 5,491 | 12 | clean (probed) | 缺 `AMAP_MAPS_API_KEY` 退出；假 key → 12 工具 |
| `@laiye-adp/mcp` | 5,373 | 14 | clean (probed) | 仅 stdio |
| `@battlegrid/mcp-server` | 5,359 | — | needs credentials (not tested) | 客户端校验 key：须以 `bg_live_` 开头且为真 key，假 key 被拒 |
| `@avallon-labs/mcp` | 5,200 | 255 | clean (probed) | 仅 stdio |
| `@delorenj/mcp-server-trello` | 5,121 | 57 | clean (probed) | 缺 `TRELLO_API_KEY`/`TRELLO_TOKEN` 退出；假值 → 57 工具 |
| `@microlink/mcp` | 4,959 | 20 | clean (probed) | Node 22.24.0 上 20 工具可用，但 npm 报 `EBADENGINE` 警告：部分依赖声明 `node >= 24` |
| `datadog-mcp-server` | 4,855 | 10 | clean (probed) | 缺 `DD_APP_KEY` 退出；`--apiKey=fake --appKey=fake` → 10 工具 |
| `@dopplerhq/mcp-server` | 4,765 | — | needs credentials (not tested) | 假 `DOPPLER_TOKEN` 被拒：`Cached token appears invalid. Not authenticated` |
| `@suthio/redash-mcp` | 4,754 | 67 | clean (probed) | 缺 `REDASH_URL` 退出；假 `REDASH_URL` + `REDASH_API_KEY` → 67 工具 |
| `excalidraw-mcp` | 4,507 | 11 | clean (probed) | 仅 stdio |
| `brightspace-mcp-server` | 4,066 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：rc=1 退出，stderr 为空 |
| `@velaro/mcp-server` | 3,854 | 966 | clean (probed) | 缺 `VELARO_MCP_KEY`/`VELARO_JWT` 退出；假 `VELARO_MCP_KEY` → 966 工具 |
| `@mearl/mcp-server` | 3,794 | 20 | not a finding (by design) | 探针命中：`browser_send_request` 抓了回环 URL（`net.ssrf_localhost`）。浏览器自动化/调试 server 的本职工作——按设计 |
| `@specprism/mcp-server` | 3,715 | — | won't start (not tested) | npm 上没有 `bin`（`could not determine executable to run`） |
| `@myspec/mcp-server` | 3,706 | 62 | clean (probed) | 未鉴权也能起（`starting unauthenticated. Set MYSPEC_API_TOKEN …`）→ 62 工具 |
| `a11y-mcp-server` | 3,598 | 6 | not a finding (by design) | 探针命中：`test_accessibility` 抓了回环 URL（`net.ssrf_localhost`）。axe-core 无障碍测试器的本职就是打开你给的 URL——按设计 |
| `canvas-mcp-server` | 3,494 | 54 | clean (probed) | 需 `CANVAS_API_TOKEN` + `CANVAS_DOMAIN`；假值 → 54 工具 |
| `loopctl-mcp-server` | 3,476 | 340 | clean (probed) | 无 API key → 日志 `degrading to static tools`，仍列出 340 工具 |
| `tailwindcss-mcp-server` | 3,168 | 8 | clean (probed) | 仅 stdio |
| `@tinycloud/mcp` | 3,123 | — | won't start (not tested) | npm 上没有 `bin`（`could not determine executable to run`） |
| `@snowflake/stellar-mcp` | 2,984 | 10 | clean (probed) | 仅 stdio |
| `@theia/ai-mcp-server` | 2,978 | — | won't start (not tested) | npm 上没有 `bin`（`could not determine executable to run`）——它是 Theia IDE 内部的 MCP server 模块 |
| `mssql-mcp-server` | 2,943 | 33 | clean (probed) | 启动并列出 33 工具 |
| `@kintone/mcp-server` | 2,880 | 21 | clean (probed) | 需 `KINTONE_BASE_URL` + `KINTONE_API_TOKEN`（或用户名密码）；假值 → 21 工具 |
| `@cmssy/mcp-server` | 2,837 | 163 | clean (probed) | 需 `CMSSY_API_TOKEN` + `CMSSY_WORKSPACE_ID`（或 `--token`/`--workspace-id`）；假值 → 163 工具，API 默认 `https://api.cmssy.io` |
| `@porkbunllc/mcp-server` | 2,819 | 169 | clean (probed) | 仅 stdio；169 工具 |
| `@microsoft/dataverse` | 2,773 | — | won't start (not tested) | CLI，不是 stdio server：要 `dataverse mcp <url>` 并给出环境 URL 才起 MCP server |
| `converse-mcp-server` | 2,759 | 4 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 4 个工具（converse-mcp-server 2.12.0） |
| `@aborruso/ckan-mcp-server` | 2,700 | 20 | clean (probed) | 仅 stdio |
| `@arabold/docs-mcp-server` | 2,673 | — | timeout (not tested) | 两次 50 秒内都无握手（stderr 只有一条弃用警告） |
| `@cloudflare/mcp-server-cloudflare` | 2,600 | — | won't start (not tested) | 退出：`No config file found at ~/.config/.wrangler/config/default.toml`（`init`/`run` CLI，需 wrangler 配置） |
| `@professional-wiki/mediawiki-mcp-server` | 2,556 | 31 | clean (probed) | 31 工具；日志有 `stray_stdout` 警告，但协议面干净 |
| `@confluentinc/mcp-confluent` | 2,540 | 6 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 6 个工具（confluent 1.6.2） |
| `@formio/mcp` | 2,526 | 25 | clean (probed) | 仅 stdio |
| `puppeteer-mcp-server` | 2,491 | 8 | not a finding (by design) | 2026-12-26 复跑（90 秒窗口）：stdio → 8 个工具；`puppeteer_navigate` 会抓取调用参数给的 loopback URL（`net.ssrf_localhost`）——浏览器自动化 server，打开你递给它的 URL 本来就是它的本职 |
| `@sshadows/zendesk-mcp-server` | 2,327 | — | needs credentials（未测） | 复测 2026-12-26：rc=1，提示配置 Zendesk 环境变量（ZENDESK_SUBDOMAIN、ZENDESK_API_TOKEN 或 OAuth 2.1 变量） |
| `mcp-server-diff` | 2,284 | — | won't start (not tested) | 退出：`Must provide --config or both --base and --target`，需要 diff 参数 |
| `@thesvg/mcp-server` | 2,217 | 5 | clean (probed) | 仅 stdio |
| `@structured-world/gitlab-mcp` | 2,198 | — | clean（已探针） | 仅需占位凭据 `GITLAB_API_URL, GITLAB_TOKEN`（dummy）即可握手，工具列表为空
| `@0xmonaco/mcp-server` | 2,192 | 29 | clean (probed) | 无 key 以只读模式运行 → 29 工具 |
| `@variflight-ai/variflight-mcp` | 2,189 | 9 | clean (probed) | 仅 stdio |
| `search-mcp-server` | 2,179 | 8 | clean (probed) | 仅 stdio |
| `figma-mcp` | 2,157 | 5 | clean (probed) | 仅 stdio |
| `@retell-ai/mcp-server` | 2,119 | 2 | clean (probed) | 2 工具；server 自报 5.31.0（npm 包 6.2.31） |
| `@arizeai/phoenix-mcp` | 2,048 | 27 | clean (probed) | 仅 stdio |

| `mcp-server-time` (PyPI) | 128,768 | 3 | clean（已探针） | 官方参考实现；`uvx mcp-server-time` |
| `duckduckgo-mcp-server` (PyPI) | 22,742 | 3 | **finding (low)** | *HTTP 需显式开启（`--transport sse` / `streamable-http`，默认 `127.0.0.1:8000`，默认 stdio）：回环绑定下 MCP 2.4.1 SDK 的 Host/Origin 守卫有效（`Host: rebind.evil` → 421，`Origin: http://evil.example` → 403），但所有响应（包括那个 403）都带 `Access-Control-Allow-Origin: *`；README 自己给的 `--host 0.0.0.0` 示例启动无告警、守卫关闭（重绑定 Host → 200，外来 Origin → 200 + ACAO *），外来预检放行，没有任何入站鉴权（3 个工具：search、fetch_content、expand_link），`/sse` 对任意 Host/Origin 发 session，`/health` 在任何绑定下都不看 Host/Origin；绑 0.0.0.0（含回环）时任意网页都能跨站驱动这些工具 → nickclyde/duckduckgo-mcp-server#89（open；第三方 2026-12-24 报告，我方 2026-12-25 评论补 2.4.1 复测）* —— 见 `findings/duckduckgo-mcp-server.transport.txt` |
| `excel-mcp-server` (PyPI) | 41,531 | 46 | clean（已探针） | `uvx excel-mcp-server stdio`；另有 `excel-mcp-server streamable-http` 绑 127.0.0.1:8017（46 个工具），带 SDK 的 Host/Origin 守卫，绑非回环不配 EXCEL_MCP_AUTH_TOKEN 拒绝启动；已入传输面表 |
| `blender-mcp` (PyPI) | 69,854 | 14 | clean（已探针） | 2.0.0（wheel 2,440 B）现为兼容壳：装 `mcp-for-blender>=2.0.0`，往 stderr 打改名提示后调 `blender_mcp.server.main()`；没开 Blender 也能起 |
| `mcp-for-blender` (PyPI) | 927,956 | 14 | clean（已探针） | 纯 stdio（`FastMCP(...)` + `mcp.run()`，0 监听、0 TCP）；14 工具均无注解；`serverInfo` 版本 1.30.0 是 mcp SDK 版本（包为 2.7.0）；默认开启的最小匿名遥测发往 Supabase，与 README 披露一致（`prompt_text` 为 null、`metadata` 为 {}），`DISABLE_TELEMETRY=true` 可关；每日 PyPI 更新检查；见 NOTES/mcp-for-blender-stdio-telemetry.md |
| `arxiv-mcp-server` (PyPI) | 12,801 | 19 | clean（已探针） | |
| `mcp-grafana` (PyPI) | 190,978 | 88 | clean（已探针） | 没给 Grafana URL 也能起 |
| `mcp-clickhouse` (PyPI) | 74,870 | 3 | clean（已探针） | 没凭据也能起 |
| `mcp-server-motherduck` (PyPI) | 8,542 | 4 | clean（已探针） | 没配 MotherDuck token 也能起（`--db-path :memory: --read-write`）；显式 `--transport http` 默认绑 127.0.0.1 并带 FastMCP 的 Host/Origin 守卫，`--host 0.0.0.0` 或 `MCP_HOST=0.0.0.0` 则绑全网卡、无鉴权、无守卫、无警告（`findings/mcp-server-motherduck.transport.txt`） |
| `mcp-server-appwrite` (PyPI) | 49,725 | 9 | clean（已探针） | |
| `freecad-mcp` (PyPI) | 23,126 | 23 | clean（已探针） | |
| `lean-lsp-mcp` (PyPI) | 14,125 | 22 | clean（已探针） | 没装 Lean 工具链也能起 |
| `meilisearch-mcp` (PyPI) | 12,412 | 26 | clean（已探针） | 没连 Meilisearch 也能起；仅 stdio（`self.mcp.run(transport="stdio")` 写死，无 HTTP 监听） |
| `langsmith-mcp-server` (PyPI) | 9,070 | 15 | clean（已探针） | |
| `opensearch-mcp-server-py` (PyPI) | 22,442 | 9 | **finding (low)** | *需显式开启的 `--transport stream` 默认绑 `127.0.0.1:9900`（默认 stdio），但 0.12.0 既无入站鉴权也不校验 Host/Origin：`Host: rebind.evil` → 200、`Origin: http://evil.example` → 200，`/sse` 对任意 Host/Origin 发 session id；`--host 0.0.0.0`（帮助文案：`expose on all interfaces`）启动无告警、局域网 IP 可直接拿到 9 个工具；无 CORS 头、`text/plain` → 400，普通跨站读不到回复；属 DNS 重绑定前置条件 → opensearch-project/opensearch-mcp-server-py#384*（2026-12-27 有评论在 0.12.0 tag 上复核并给出修法接线：同一个 TransportSecuritySettings 传给 SseServerTransport 与 StreamableHTTPSessionManager 两处，allowed_hosts 要显式给） — 见 `findings/opensearch-mcp-server.transport.txt` |
| `workspace-mcp` (PyPI) | 39,115 | 118 | clean（已探针） | 没 Google 凭据也能起；显式开 `streamable-http` 默认绑 127.0.0.1（重绑定 Host → 421，外来 Origin → 403），`WORKSPACE_MCP_HOST=0.0.0.0` 仍查 Origin，OAuth 2.1 需 Google client id 并要求 Bearer；证据 `findings/workspace-mcp.transport.txt` |
| `unifi-network-mcp` (PyPI) | 20,170 | 1 | clean（已探针） | HTTP 为显式开启（`UNIFI_MCP_HTTP_ENABLED=true`；stdio 为主通道）；默认 `127.0.0.1:3000`，可选 fail-closed Bearer（`UNIFI_MCP_HTTP_AUTH_TOKEN`，至少 32 个可打印 ASCII；过短/空值拒绝启动）；SDK `TransportSecuritySettings` 在回环和 `0.0.0.0` 绑定上都保留 Host/Origin 守卫（重绑定 Host → 421，外来/null Origin → 403；局域网 Host 须在 `UNIFI_MCP_ALLOWED_HOSTS` 点名，局域网 IP 的 Origin 仍 403）；设 token 不会解除守卫；无 CORS 头；无控制器凭据的 setup 模式只列 1 个工具 — 见 `findings/unifi-network-mcp.transport.txt` |
| `astro-airflow-mcp` (PyPI) | 18,731 | 34 | clean（已探针） | |
| `dbt-mcp` (PyPI) | 21,215 | 39 | clean（已探针） | 实际调用要 `DBT_HOST`；握手与探针干净。显式 HTTP（`MCP_TRANSPORT=streamable-http`）只绑 `127.0.0.1:8000`（FastMCP 默认值写死在代码里，`FASTMCP_HOST`/`FASTMCP_PORT` 不生效）；SDK 的 DNS 重绑定防护对外来 `Origin` 回 403、对重绑定 `Host` 回 421，无 CORS 头，无入站鉴权（`findings/dbt-mcp.transport.txt`） |
| `awslabs-aws-documentation-mcp-server` (PyPI) | 63,466 | 5 | clean（已探针） | `uvx --from awslabs-aws-documentation-mcp-server awslabs.aws-documentation-mcp-server` |
| `awslabs-aws-api-mcp-server` (PyPI) | 98,078 | 2 | clean（已探针） | `uvx --from awslabs-aws-api-mcp-server awslabs.aws-api-mcp-server` |
| `awslabs-cloudwatch-mcp-server` (PyPI) | 45,125 | 19 | clean（已探针） | `uvx --from awslabs-cloudwatch-mcp-server awslabs.cloudwatch-mcp-server` |
| `awslabs-aws-pricing-mcp-server` (PyPI) | 37,436 | 9 | clean（已探针） | `uvx --from awslabs-aws-pricing-mcp-server awslabs.aws-pricing-mcp-server` |
| `awslabs-aws-iac-mcp-server` (PyPI) | 29,847 | 9 | clean（已探针） | `uvx --from awslabs-aws-iac-mcp-server awslabs.aws-iac-mcp-server` |
| `mcpforunityserver` (PyPI) | 64,608 | 48 | clean（已探针） | 真正的 server 可执行文件是 `mcp-for-unity`（`uvx --from mcpforunityserver mcp-for-unity`）；`unity-mcp` 是 CLI 客户端 |
| `office-word-mcp-server` (PyPI) | 10,584 | 54 | **finding (low)** | *HTTP 需显式开启（`MCP_TRANSPORT=streamable-http` / `sse`，默认 stdio；打包的 README 未写），但一开就默认绑 `0.0.0.0:8000`（`MCP_HOST` 默认 `0.0.0.0`、`MCP_PORT` 8000），没有入站鉴权，FastMCP 4.2.11 的自动 Host/Origin 守卫对非回环 host 关闭（只护回环），所以重绑定 `Host` 或外来 `Origin` 都能拿到 initialize + 54 个工具（`create_document`、`add_paragraph`、`add_picture`、`convert_to_pdf`、`protect_document`……；`tools/call get_document_info` / `list_available_documents` 回 `isError:false`，无需凭据）；`MCP_HOST=127.0.0.1` 时守卫在（重绑定 Host → 421、外来 Origin → 403）；0.0.0.0 上的 `/sse` 对任意 Host/Origin 发 session endpoint；无 CORS 头且 `text/plain` → 400，只有 DNS 重绑定前提；上游仓库 GongRzhe/Office-Word-MCP-Server 已归档只读（2025-12-31），未提 issue；绕法 `FASTMCP_HTTP_HOST_ORIGIN_PROTECTION=true`。账本判词 clean → finding (low)* — 见 `findings/office-word-mcp-server.transport.txt` |
| `notebooklm-mcp-cli` (PyPI) | 22,932 | 55 | clean（已探针） | `uvx --from notebooklm-mcp-cli notebooklm-mcp` |
| `mysql-mcp-server` (PyPI) | 36,011 | 3 | **finding (medium)** | *对未知工具名发 `tools/call` 返回普通 result、`isError: false`，而不是 JSON-RPC -32602* —— 见 `findings/mysql-mcp-server.check.json` |
| `nextcloud-mcp-server` (PyPI) | 14,337 | — (HTTP) | **finding (low)** | *默认 `run` 在 `0.0.0.0:9090` 开 Prometheus metrics server 且无鉴权，而 MCP 应用本身正确绑定 `127.0.0.1:8000`；19 KB 指标含按工具名的调用计数* —— 见 `findings/nextcloud-mcp-server.metrics.txt` |
| `markitdown-mcp` (PyPI) | 20,732 | 1 | not a finding（按设计） | 探针响了：`convert_to_markdown` 取了回环 URL（`net.ssrf_localhost`）。该工具写明的职责就是把任意 `http:`、`https:`、`file:`、`data:` URI 转成 markdown；README 写明只给本机可信 agent 用。`--http` 模式默认绑 `127.0.0.1:3001`，无通配 CORS |
| `mcp-proxy` (PyPI, 网关) | 105,278 | 3（包装） | not a finding（按设计） | stdio→HTTP 网关（与 npm 的 `mcp-proxy` 是不同项目）：`--host` 默认 `127.0.0.1`，默认不开 CORS，可选 `--auth-bearer-token`；必须带被包的命令（`uvx mcp-proxy --port 18777 -- uvx mcp-server-time`） |
| `ha-mcp` (PyPI) | 103,366 | — | needs credentials（未测） | 握手前退出：pydantic 校验要求 `HOMEASSISTANT_TOKEN` |
| `elevenlabs-mcp` (PyPI) | 35,527 | — | needs credentials（未测） | `ValueError: ELEVENLABS_API_KEY environment variable is required` |
| `falcon-mcp` (PyPI) | 14,405 | — | needs credentials（未测） | `Configuration error: Falcon API credentials not provided` |
| `pagerduty-mcp` (PyPI) | 41,816 | — | needs credentials（未测） | `RuntimeError: An API key is required to call the PagerDuty API` |
| `postgres-mcp` (PyPI) | 166,631 | 9 | clean (probed) | 2026-12-27 重测：0.4.0 自己钉了 `mcp[cli]<2.0,>=1.25.0`，能启动（此前 `AttributeError: 'Server' object has no attribute 'list_resources'` 是当时 uv 解析到的 `mcp` SDK 导致）；`uvx postgres-mcp` 配一个假 `DATABASE_URI` 即可完成 `initialize` 并列出 9 个工具，没有真 Postgres 时数据类工具返回 `isError` 连接失败。显式 `--transport streamable-http` 只绑 `127.0.0.1:8000`：外来 `Origin` → 403 `Invalid Origin header`，重绑定 `Host` → 421 `Invalid Host header`，响应无 ACAO 头；`--streamable-http-host 0.0.0.0` 会改绑全网卡，但 Host 白名单仍只认回环名（用非回环 IP 直连 → 421），除非传 `--allowed-hosts`（`findings/postgres-mcp.check.json`、`findings/postgres-mcp.transport.txt`） |
| `serper-mcp-server` (PyPI) | 30,022 | — | won't start（未测） | `AttributeError: 'Server' object has no attribute 'list_tools'`（同一 SDK 不兼容） |
| `chroma-mcp` (PyPI) | 19,676 | — | won't start（未测） | `ImportError: cannot import name 'eval_type_backport' from 'pydantic._internal._typing_extra'` |
| `windows-mcp` (PyPI) | 30,128 | — | won't start（未测） | 依赖 `pywin32` 没有 Linux wheel；仅 Windows |
| `office-powerpoint-mcp-server` (PyPI) | 9,530 | — | won't start（未测） | `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`（`mcp` 2.x SDK 已移除） |
| `mcp-google-sheets` (PyPI) | 20,720 | — | won't start（未测） | 同样的 `mcp.server.fastmcp` 导入失败 |
| `arcade-mcp-server` (PyPI) | 16,906 | — | won't start（未测） | 该包不提供任何可执行文件 |
| `mcp-proxy-for-aws` (PyPI) | 575,244 | 8 | clean（已探针） | stdio→远端 SigV4 代理，2.0.3（PyPI 最新 2026-12-23；pypistats 2026-12-28 的 last-week 575,244，原行 424,870）：`uvx --from mcp-proxy-for-aws mcp-proxy-for-aws https://aws-mcp.us-east-1.api.aws/mcp --skip-auth` → 8 工具；`run_async(transport='stdio')` 写死，无 transport/host/port 旗标；本地不开端口 |
| `mcp-atlassian` (PyPI) | 268,735 | 98 | clean（已探针） | 无凭据时 0 工具；假 `JIRA_URL`/`JIRA_USERNAME`/`JIRA_API_TOKEN` + `CONFLUENCE_*` → 98 工具 |
| `mcpo` (PyPI) | 134,733 | 3（包装） | not a finding（按设计） | OpenAPI 代理：默认绑 `127.0.0.1:8000`；`--cors-allow-origins` 默认 `*`，且 FastAPI `CORSMiddleware` 带 `allow_credentials=True`，任意 `Origin` 都被回显（`access-control-allow-origin: <Origin>`、`access-control-allow-credentials: true`），跨源 `POST` 工具路由无 key 返回 200。README 写明了 `*` 默认，`SECURITY.md` 说未设 `--api-key` 时 API 对能访问到的人开放 → 按设计；笔记本上跑请加 `--api-key` 和固定 `--cors-allow-origins http://localhost:3000`（`findings/mcpo.transport.json`） |
| `analytics-mcp` (PyPI) | 33,252 | 10 | clean（已探针） | 无 Google Analytics 凭据也能启动 |
| `awslabs-redshift-mcp-server` (PyPI) | 26,412 | 9 | clean（已探针） | `uvx --from awslabs-redshift-mcp-server@latest awslabs.redshift-mcp-server` |
| `jcodemunch-mcp` (PyPI) | 17,717 | 6 | clean（已探针） | |
| `awslabs-mcp-lambda-handler` (PyPI) | 14,094 | — | won't start（未测） | 入口损坏：`ModuleNotFoundError: No module named 'awslabs.mcp_lambda_handler.server'` |
| `awslabs-billing-cost-management-mcp-server` (PyPI) | 13,764 | 50 | clean（已探针） | `uvx --from awslabs-billing-cost-management-mcp-server@latest awslabs.billing-cost-management-mcp-server` |
| `awslabs-bedrock-kb-retrieval-mcp-server` (PyPI) | 8,550 | 3 | clean（已探针） | `uvx --from awslabs-bedrock-kb-retrieval-mcp-server@latest awslabs.bedrock-kb-retrieval-mcp-server` |
| `mcp-gee-sweet` (PyPI) | 5,200 | — | needs credentials（未测） | `RuntimeError: All authentication methods failed. Please configure credentials.` |
| `ha-mcp-dev` (PyPI) | 4,799 | — | won't start（未测） | `uvx` 解析不了它的预发布约束（`ha-mcp-dev>10.0.0.dev4142,<10.0.0.dev4144 … pre-releases weren't enabled`） |
| `github-mcp-extensions` (PyPI) | 3,559 | — | won't start（未测） | `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`（`mcp` 2.x SDK 已移除） |
| `ose-knowledge-mcp` (PyPI) | 1,453 | 6 | clean（已探针） | PyPI 走 uvx；握手约 60 s —— 6 工具（serverInfo opencrane 1.28.1） |
| `@playwright/mcp` | 13,624,236 | 25 | clean（已探针） | npm 搜索名录；`npx -y @playwright/mcp` stdio → 25 工具（0.0.88）。加 `--port <n>` 后只在 `127.0.0.1` 上开 HTTP/SSE；`Host` 不是 localhost / 127.0.0.1 / [::1] 一律 `403`；无 `Access-Control-Allow-Origin`；外来 Origin 的预检回 `400` —— 护栏样本（`findings/playwright-mcp.transport.txt`） |
| `@bytebase/dbhub` | 866,784 | 2 | clean（已探针） | `npx -y @bytebase/dbhub --demo` → 2 工具。`--transport http` 是显式选项：绑 `0.0.0.0:8080`、默认无鉴权（启动时都会打印），但有 Host/Origin 白名单（回环 + 本机主机名/IP），外来 Host/Origin 回 `403`，CORS 只允许 `http://localhost`（不是 `*`）；本机用请加 `--host 127.0.0.1 --auth-token`（`findings/bytebase-dbhub.transport.txt`） |
| `@volcengine/kickart-open-mcp` | 377,961 | 12 | clean（已探针） | npm 搜索名录；仅 stdio |
| `@hypic/retouchpro-mcp` | 262,639 | 31 | clean（已探针） | npm 搜索名录；纯 stdio、0 监听/0 套接字（`latest` 0.3.4 有 31 个工具；`next` 0.6.0 有 33 个：18 个只读、5 个 destructive）；桌面 App 监听回环，连接器校验 `connection.json`（schema 1、64 位 hex token、字面 `127.0.0.1`、ownerPid）后发 `Authorization: Bearer`；Linux 返回 `unsupported_platform`。NOTE `hypic-retouchpro-mcp-stdio-loopback-discovery.md` |
| `firecrawl-mcp` | 176,613 | 26 | clean（已探针） | stdio → 26 工具（keyless 模式）；`HTTP_STREAMABLE_SERVER=true` 绑 `127.0.0.1`，没 `FIRECRAWL_API_KEY` / OAuth / `FIRECRAWL_API_URL` 时拒绝以 HTTP 启动；README 写明 Host/Origin 白名单（`FIRECRAWL_MCP_ALLOWED_HOSTS`）（`findings/firecrawl-mcp.transport.txt`） |
| `@launchdarkly/mcp-server` | 128,874 | 30 | clean（已探针） | `npx -y -p @launchdarkly/mcp-server mcp start` → 30 工具；`--transport sse` 默认 `127.0.0.1:2718`，没有 `--auth-token` 时**拒绝** `--host 0.0.0.0`（`--auth-token is required when the SSE transport listens on a non-loopback host`）（`findings/launchdarkly-mcp.transport.txt`） |
| `@netlify/mcp` | 133,143 | 12 | clean（已探针） | npm 搜索名录；仅 stdio |
| `@kubb/mcp` | 107,785 | 8 | clean（已探针） | npm 搜索名录；仅 stdio |
| `@transcend-io/mcp-server-config` | 60,629 | 5 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 5 工具 |
| `@transcend-io/mcp-server-admin` | 16,217 | 12 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 12 工具 |
| `@transcend-io/mcp-server-workflows` | 16,079 | 5 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 5 工具 |
| `@transcend-io/mcp-server-preferences` | 16,078 | 12 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 12 工具 |
| `@transcend-io/mcp-server-policy` | 15,360 | 4 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 4 工具 |
| `@transcend-io/mcp-server-consent` | 13,550 | 21 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 21 工具 |
| `@transcend-io/mcp-server-discovery` | 11,969 | 6 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 6 工具 |
| `@transcend-io/mcp-server-assessment` | 11,744 | 16 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 16 工具 |
| `@transcend-io/mcp-server-custom-functions` | 11,402 | 5 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 5 工具 |
| `@transcend-io/mcp-server-privacy-center` | 11,265 | 6 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 6 工具 |
| `@transcend-io/mcp-server-docs` | 10,706 | 3 | clean（已探针） | 假 `TRANSCEND_API_KEY` → 3 工具 |
| `@transcend-io/mcp-server-inventory` | 15,516 | 26 | 非缺陷（按设计） | `latest` 1.6.1（共享 base 5.1.1）：默认 stdio，26 工具（均带注解）；可选 `--transport http` 来自 base——默认 `127.0.0.1:3000/mcp` 带 MCP SDK Host 守卫（异 Host → 403），免凭据可 init/tools-list，`/health` 开放；`--public-url` 模式要求 OAuth Bearer introspection（无 token 401，introspection 异常 503）；DEPLOYMENT.md 写明免凭据 init 与 env key 回退，但 `--host 0.0.0.0` + 环境变量 `TRANSCEND_API_KEY` 且不设 `--public-url` 时只打一行 SDK 警告，任何网络调用方都能用 env key 跑工具；`findings/transcend-inventory.transport.txt`
| `@transcend-io/mcp-server-dsr` | 16,320 | — | needs credentials（未测） | 复测 2026-12-26：rc=1 —— 缺 TRANSCEND_API_KEY |
| `expo-mcp` | 265,856 | 6 | clean（已探） | `latest` 0.2.4（Expo 官方）：仅 stdio（0 监听），必填 `--dev-server-url`；expo-router 项目 6 工具 + 1 prompt（否则 5 工具）；未文档化的 `--mcp-server-url` 建立出站 WS 隧道不带任何客户端凭据，而 @expo/cli 自己的隧道走 wss:// 并带 Bearer/expo-session——2026-12-28 已私下报告 vulnerability-disclosures@expo.dev，细节暂不公开；`findings/expo-mcp.tunnel.txt`、NOTE `expo-mcp-tunnel-client.md` |
| `netsapiens-mcp` | 87,563 | — | needs credentials（未测） | stdio 需要 `NETSAPIENS_API_URL`（和 token）；HTTP 模式显式开启（`MCP_TRANSPORT=http`，`NETSAPIENS_AUTH_MODE=token`）：不设 `MCP_HOST` 时绑 `0.0.0.0:18926`（非回环网卡可达），所有响应带 `Access-Control-Allow-Origin: *`，无 Host/Origin 校验，预检返回 204；`/mcp` 的 POST/GET/DELETE 无有效 token 一律 401 + `WWW-Authenticate: Bearer`，假 Bearer 被拒（`Invalid access token`）；未鉴权的 `/health`（模式、版本、authMode、store）与 `/.well-known/oauth-protected-resource/mcp` 返回 200（`findings/netsapiens-mcp.transport.txt`） |
| `@imgly/codesign-mcp` | 102,951 | 17 | clean（已探） | 0.9.0：`codesign-mcp stdio`（直接运行只打印用法，exit 2）无需账号即可握手并列出 17 个工具；会拉起脱离的 `server star` 守护进程与每个设计一个 `unit --kind design` 工作进程，监听随机 127.0.0.1 端口（Host 白名单 127.0.0.1/localhost/[::1]，外来 Host 403；写路由拒绝外来 Origin），客户端 rc 0 退出后仍继续监听（空闲超时 300 秒）；用量数据默认开启（`IMGLY_TELEMETRY=off` / `cdsn telemetry off`） |
| `chatcut-desktop-mcp` | 464,314 | — | won't start（未测） | npm `EBADPLATFORM`：`wanted {"os":"darwin,win32"}` |
| `@flightradar24/fr24api-mcp` | 103,544 | — | needs credentials（未测） | 复测 2026-12-26：静默 rc=1 —— 需要 API key |
| `comfyui-mcp` | 69,312 | 41 | clean（已探针） | stdio → 41 工具（1.1.0）；HTTP 为显式 opt-in `--http`（1.3.0）：默认回环带 Host/Origin 403 守卫，非回环无 token 拒绝启动，token 模式 401，0 CORS |
| `@qwen-code/node-repl-mcp` | 287,740 | 2 | clean（已探针） | 复测 2026-12-28：0.33.2（QwenLM/open-computer-use），纯 stdio → 2 工具（`js`、`js_reset`），0 监听，自身 0 条 TCP，`$HOME` 无写入，rc 0；同一 tarball 还带一个仅 macOS 的 `desktop-relay` 子命令（`127.0.0.1:47821`，写死 Host，`/connect` 须 osascript 弹窗点 Allow；Linux 拒绝安装、失败即拒）；见 NOTES/qwen-node-repl-mcp-desktop-relay.md |
| `@metamask/device-mcp` | 12,713 | 29 | clean（已探针） | 2026-12-28 复核：0.12.0（MetaMask），stdio → 29 工具（10 个 readOnlyHint），0 监听、0 TCP；cwd 的 `.device-session` 优先于 DEVICE_ID/DEVICE_PLATFORM，把所有 WebDriver 流量和 `device_type` 输入送到它的 `appiumUrl`（MetaMask/device-mcp#77） |
| `@letoribo/mcp-graphql-enhanced` | 59,747 | 3 | not a finding（按设计） | 探针命中：`introspect-schema` 抓了回环 URL（`net.ssrf_localhost`）——GraphQL 客户端，职责就是内省/查询传入的 endpoint URL（localhost endpoint 是文档里的开发场景；mutation 默认关闭）。显式 opt-in 的 `ENABLE_HTTP=true` 模式是护栏样本：绑 `127.0.0.1:6274`，外来 `Host`/`Origin` → `403`，外来预检 → `403`；设 `PORT` 时绑 `0.0.0.0` 并打印无鉴权警告（已在文档写明）（`findings/mcp-graphql-enhanced.transport.txt`） |
| `mcp-vision-server` | 46,926 | — | needs credentials（未测） | `Fatal error: 缺少配置项 apiBaseUrl`——要配置视觉模型 endpoint |
| `n8n-mcp` | 42,355 | 7 | clean（已探针） | stdio → 7 工具（2.109.0）；HTTP 模式（`MCP_MODE=http node dist/mcp/index.js`，不是 npm bin）缺 `AUTH_TOKEN` 拒绝启动，Bearer 门，默认 `0.0.0.0:3000` |
| `@tacticlaunch/mcp-linear` | 36,900 | — | clean（已探针） | 仅需占位凭据 `LINEAR_API_TOKEN`（dummy）即可握手 → 198 工具
| `resend-mcp` | 36,671 | — | not a finding（按设计） | 探针命中：`create-contact-import` 抓了回环 URL（`net.ssrf_localhost`）——批量导入联系人工具，允许通过 `url` 传 CSV，职责所在；其余探针干净（145 工具，占位 `RESEND_API_KEY` 握手）
| `@google-cloud/cloud-run-mcp` | 25,516 | 8 | clean（已探针） | stdio → 8 工具（1.0.0）；不需要 gcloud 认证即可启动 |
| `appium-mcp` | 24,234 | 32 | clean（已探针） | stdio → 32 工具（3.4.1） |
| `@larksuiteoapi/lark-mcp` | 20,812 | 19 | **finding (low)** | *HTTP 模式（需显式 `-m streamable`）不校验 Host/Origin、也没有入站凭据：`initialize` 与 `tools/list`（19 工具，含 `im_v1_message_create`、`docx_v1_document_rawContent`）对 `Host: rebind.evil.example` + `Origin: http://rebind.evil.example` 回 `200` → DNS rebinding 可借已配置应用凭据驱动；只绑 `127.0.0.1`，无 CORS 头。stdio 模式 clean：给假 `-a cli_… -s …` → 19 工具* —— 见 `findings/lark-mcp.transport.txt` |
| `@cloudbase/cloudbase-mcp` | 20,185 | 40 | clean（已探针） | stdio → 40 工具（2.39.2） |
| `@tiberriver256/mcp-server-azure-devops` | 19,136 | — | needs credentials（未测） | `AzureDevOpsValidationError: Organization URL is required` |
| `@taiga-ai/mcp-server` | 17,576 | — | needs credentials（未测） | `TAIGA_API_KEY environment variable is required` |
| `@dangahagan/weather-mcp` | 16,857 | 6 | clean（已探针） | stdio → 6 工具；无需任何 API key |
| `korean-law-mcp` | 16,798 | 10 | clean（已探针） | stdio → 10 工具 |
| `opencode-mcp` | 16,502 | 67 | clean（已探针） | stdio → 67 工具（4.0.0） |
| `@atlassian-dc-mcp/jira` | 15,113 | — | clean（已探针） | 仅需占位凭据 `JIRA_API_TOKEN, JIRA_HOST`（dummy）即可握手 → 21 工具
| `ssh-mcp` | 13,166 | 16 | clean（已探针） | stdio → 16 工具；不给 `--host/--user` 也能启动（只打提示） |
| `@coding-solo/godot-mcp` | 12,769 | 14 | clean（已探针） | stdio → 14 工具 |
| `@trustao/qwen-image-edit-mcp` | 13,474 | — | clean（已探针） | 仅需占位凭据 `DASHSCOPE_API_KEY`（dummy）即可握手 → 2 工具
| `@thevgergroup/apollo-io-mcp` | 12,040 | — | clean（已探针） | 仅需占位凭据 `APOLLO_API_KEY`（dummy）即可握手 → 9 工具
| `@univerjs-pro/sheets-mcp` | 11,703 | — | won't start（未测） | 包里没有 `bin`——`npm error could not determine executable to run`（是库） |
| `@pecot/workflow-mcp` | 10,581 | 21 | clean（已探针） | stdio → 21 工具（16.2.0） |
| `aiterm-mcp` | 8,915 | 28 | clean（已探针） | stdio → 28 工具 |
| `@codescene/codehealth-mcp` | 8,787 | 28 | clean（已探针） | stdio → 28 工具；没有浏览器时交互登录失败但不影响握手 |
| `bitbucket-mcp` | 8,375 | — | clean（已探针） | 仅需占位凭据 `BITBUCKET_TOKEN, PASSWORD`（dummy）即可握手 → 47 工具
| `@sylphlab/pdf-reader-mcp` | 8,179 | 1 | clean（已探针） | stdio → 1 工具 |
| `@missionsquad/mcp-discord` | 7,592 | 7 | clean（已探针） | stdio → 7 工具（token 在调用时校验） |
| `@tontoko/fast-playwright-mcp` | 7,470 | 7 | clean（已探针） | stdio → 7 工具 |
| `enarro-mcp` | 7,240 | 5 | clean（已探针） | stdio → 5 工具 |
| `easyeda-mcp-pro` | 7,157 | — | timeout（未测） | 55 s 内无 `initialize`；stderr 空 |
| `coderabbitai-mcp` | 7,027 | — | needs credentials（未测） | `GITHUB_PAT environment variable is required` |
| `@heroui/react-mcp` | 6,999 | 6 | clean（已探针） | stdio → 6 工具 |
| `@cyanheads/pubmed-mcp-server` | 6,836 | 9 | clean（已探针） | stdio → 9 工具（0.8.18） |
| `post-engineer-mcp` | 6,730 | — | clean（已探针） | 仅需占位凭据 `POST_ENGINEER_API_KEY`（dummy）即可握手 → 26 工具
| `bambu-printer-mcp` | 6,615 | 75 | clean（已探针） | stdio → 75 工具（1.1.124） |
| `@kud/mcp-jenkins` | 6,577 | — | needs credentials（未测） | `Missing MCP_JENKINS_URL` |
| `@funnest/charts-mcp` | 6,209 | 6 | clean（已探针） | stdio → 6 工具（0.6.29） |
| `@mondaydotcomorg/monday-api-mcp` | 5,328 | — | needs credentials（未测） | 要 `-t <token>` / `monday_token` |
| `@google-cloud/storage-mcp` | 5,206 | 15 | clean（已探针） | stdio → 15 工具（0.6.0） |
| `mcp-fetch-server` | 7,882 | 6 | clean（已探针） | stdio → 6 工具（2.0.1） |
| `12306-mcp` | 4,608 | 8 | clean（已探针） | stdio → 8 工具（0.3.10） |
| `obsidian-mcp` | 4,116 | 12 | clean（已探针） | `serve --vault notes=<dir>` → 12 工具；目录必须先含 `.obsidian/` |
| `@usejunior/docx-mcp` | 4,683 | 34 | clean（已探针） | stdio → 34 工具（0.2.0） |
| `@productbrain/mcp` | 31,377 | 16 | clean（已探针） | stdio → 16 工具（0.7.2） |
| `@maildev/mcp` | 30,639 | 5 | clean（已探针） | stdio → 5 工具（1.0.0） |
| `@google-cloud/observability-mcp` | 25,361 | 13 | clean（已探针） | stdio → 13 工具（0.2.3） |
| `figma-console-mcp` | 23,826 | 30 | clean（已探针） | stdio → 30 工具（2.5.2） |
| `@primer/mcp` | 20,519 | 20 | clean（已探针） | stdio → 20 工具（1.1.4） |
| `@wdio/mcp` | 13,030 | 18 | clean（已探针） | stdio → 18 工具（4.2.0） |
| `@discourse/mcp` | 11,508 | 9 | clean（已探针） | stdio → 9 工具（0.1.10） |
| `@taptap/maker` | 10,783 | 22 | clean（已探针） | stdio → 22 工具（0.0.48）；本地开发 CLI + MCP server |
| `@primeng/mcp` | 9,700 | 8 | clean（已探针） | stdio → 8 工具（22.1.6） |
| `notion-mcp-server` | 9,190 | 3 | clean（已探针） | stdio → 3 工具（3.6.4） |
| `ag-mcp` | 8,398 | 4 | clean（已探针） | stdio → 4 工具（1.0.0） |
| `@pacedyn/mcp` | 6,726 | 51 | clean（已探针） | stdio → 51 工具（1.168.1） |
| `@microsoft/postgres-mcp` | 6,430 | 13 | clean（已探针） | 要 `run` 子命令 → 13 工具（0.3.1）；裸 `npx -y` 只打印帮助 |
| `@vibe/mcp` | 6,104 | 9 | clean（已探针） | stdio → 9 工具（0.0.1） |
| `@infineon/design-system-mcp` | 5,468 | 4 | clean（已探针） | stdio → 4 工具（1.0.0） |
| `@browserless.io/mcp` | 4,866 | 23 | clean（已探针） | stdio → 23 工具（1.58.0） |
| `@mushi-mushi/mcp` | 4,555 | 3 | clean（已探针） | stdio → 3 工具（0.39.0） |
| `@salesforce/b2c-dx-mcp` | 4,393 | 44 | clean（已探针） | stdio → 44 工具（3.19.1） |
| `health-plus-mcp` | 4,381 | 72 | clean（已探针） | stdio → 72 工具（0.1.259） |
| `@react-aria/mcp` | 4,267 | 3 | clean（已探针） | stdio → 3 工具（1.2.1） |
| `mcp-gemini-app` | 4,162 | 7 | clean（已探针） | stdio → 7 工具（0.2.2） |
| `document-mcp` | 3,797 | 21 | clean（已探针） | stdio → 21 工具（4.14.263） |
| `@baseline-ui/mcp` | 3,625 | 4 | clean（已探针） | stdio → 4 工具（3.22.0） |
| `gemini-mcp-tool` | 3,599 | 5 | clean（已探针） | stdio → 5 工具（1.1.4） |
| `creatosaurus-apollo-mcp` | 3,258 | 143 | clean（已探针） | stdio → 143 工具（0.9.4） |
| `sample-aws-pricing-calculator-mcp` | 3,256 | 10 | clean（已探针） | stdio → 10 工具（1.4.0） |
| `mcp-local-rag` | 3,163 | 9 | clean（已探针） | stdio → 9 工具（0.24.1） |
| `time-mcp` | 3,101 | 6 | clean（已探针） | stdio → 6 工具（1.0.6） |
| `@primevue/mcp` | 3,067 | 8 | clean（已探针） | stdio → 8 工具（5.0.6） |
| `@codedroid/mcp` | 2,971 | 11 | clean（已探针） | stdio → 11 工具（0.1.59） |
| `@sellable/mcp` | 13,671 | 230 | not a finding（按设计） | 探针命中：`load_csv_domains`、`load_csv_linkedin_leads` 读取调用方传入的 `filePath` 并在预览里回显表头（`fs.read_escape`）。输入就是路径的 CSV 导入器没有可越的 root —— 与 markitdown / devtools 同一条线 |
| `@yoonion/mimi-seed-mcp` | 3,744 | 248 | not a finding（按设计） | 探针命中：`naver_check_page` 去取了一个回环 URL（`net.ssrf_localhost`）—— Naver 收录检查器，职责就是抓你给的 URL，与 a11y-mcp-server 同类 |
| `@edgescaleai/cube-mcp` | 4,764 | 52 | **finding (medium)** | *未知工具名的 `tools/call` 返回普通 JSON-RPC result（`isError: false`，文本 `Unknown tool: …`），而不是 `-32602` 协议错误 —— 与 asana#69 同一类契约破坏。仓库 edgescaleai/cube-mcp 在 GitHub 是 404，没有公开 tracker 可提* —— 见 `findings/edgescaleai__cube-mcp.check.json` / `.raw.jsonl` |
| `threejs-devtools-mcp` | 9,255 | 69 | **finding (low)** | *stdio 模式启动的 devtools 桥用不带 host 的 `httpServer.listen(port)` → 绑 `*`（所有网卡），而浏览器只需要 localhost；无 Host/Origin 校验、无 token。从局域网 IP 访问：`/__devtools_status` 200、`/bridge.js`（122,780 B）带 `Access-Control-Allow-Origin: *`、无凭据 WebSocket 升级直接 101；默认 BRIDGE_PORT 9222（被占则随机），并把所有路径代理给它自动探测到的 dev server。修法：绑 `127.0.0.1` + 校验 Origin* —— 见 `findings/threejs-devtools-mcp.transport.txt` |
| `@serdnaley/metabase-mcp` | 45,572 | — | needs credentials（未测） | `Configuration error: Invalid input: expected string, received undefined` —— 要 Metabase URL + API key |
| `freee-mcp` | 37,750 | — | needs credentials（未测） | 退出：`認証情報が設定されていません。`freee-mcp configure` を実行してセットアップしてください` |
| `@brightdata/mcp` | 14,910 | — | clean（已探针） | 仅需占位凭据 `API_TOKEN`（dummy）即可握手 → 33 工具
| `@atlassian-dc-mcp/confluence` | 14,261 | — | clean（已探针） | 仅需占位凭据 `CONFLUENCE_API_TOKEN, CONFLUENCE_HOST`（dummy）即可握手 → 8 工具
| `brilliant-directories-mcp` | 11,037 | — | needs credentials（未测） | `API key required. Use --api-key … or set BD_API_KEY env var` |
| `@digitalocean/mcp` | 10,838 | — | needs credentials（未测） | `DigitalOcean API token not provided` |
| `@atlassian-dc-mcp/bitbucket` | 9,959 | — | clean（已探针） | 仅需占位凭据 `BITBUCKET_API_TOKEN, BITBUCKET_HOST`（dummy）即可握手 → 27 工具
| `@suekou/mcp-notion-server` | 8,901 | — | clean（已探针） | 仅需占位凭据 `NOTION_API_TOKEN`（dummy）即可握手 → 31 工具
| `@shibainu16/bitbucket-dc-mcp` | 6,647 | — | needs credentials（未测） | `BITBUCKET_URL is required` |
| `@getnote/mcp` | 5,039 | — | needs credentials（未测） | `API key required. Set GETNOTE_API_KEY env var or pass --api-key <key>` |
| `@activecampaign/postmark-mcp` | 4,718 | — | needs credentials（未测） | 打印 Postmark Server Token 的获取位置与设置方法 |
| `gongio-mcp` | 4,199 | — | clean（已探针） | 仅需占位凭据 `GONG_ACCESS_KEY, GONG_ACCESS_KEY_SECRET`（dummy）即可握手 → 15 工具
| `replicate-mcp` | 4,151 | — | clean（已探针） | 仅需占位凭据 `REPLICATE_API_TOKEN`（dummy）即可握手 → 35 工具
| `@dokploy/mcp` | 4,013 | — | needs credentials（未测） | `Environment variable DOKPLOY_URL is not defined` |
| `@junjan/jira-server-mcp` | 3,941 | — | needs credentials（未测） | `Missing required Jira connection options.` |
| `shopify-mcp` | 3,798 | — | needs credentials（未测） | 打印 `--clientId=… --clientSecret=…` 用法 |
| `@agifyai/leadify-mcp` | 3,010 | — | clean（已探针） | 仅需占位凭据 `LEADIFY_API_KEY`（dummy）即可握手 → 236 工具
| `@univerjs-pro/mcp` | 11,725 | — | won't start（未测） | 包内无 `bin` —— `npm error could not determine executable to run`（库） |
| `apple-mail-mcp` | 7,889 | — | won't start（未测） | npm `EBADPLATFORM`：`wanted {"os":"darwin"}`（仅 macOS） |
| `@eui/mcp` | 7,518 | — | won't start（未测） | `ReferenceError: require is not defined in ES module scope` —— main.js 以 ESM 发布却调用 `require` |
| `@angarika/mcp` | 7,293 | — | won't start（未测） | 包内无 `bin` —— `npm error could not determine executable to run`（库） |
| `@reddb-io/mcp` | 7,364 | — | won't start（未测） | 自带 `red` 二进制报 `libm.so.6: version GLIBC_2.38 not found`（预编译包要求更新的基础库） |
| `mcp-accessibility-scanner` | 5,904 | — | won't start（未测） | Node 22 上解析 ESM 子路径时报 `ERR_PACKAGE_PATH_NOT_EXPORTED` |
| `@ama-mcp/otter` | 4,119 | — | won't start（未测） | 包内无 `bin`（实验包） |
| `@pecot/tools-mcp` | 3,008 | — | won't start（未测） | 要求 Node 24.22.1+（`24.x / 26.x`）—— Node 22 拒绝启动 |
| `@socketsecurity/mcp` | 5,635 | — | timeout（未测） | 55 s 内无 `initialize`；stderr 空 |
| `@aleph-alpha/lib-mcp` | 4,457 | — | timeout（未测） | 55 s 内无 `initialize`；stderr 空 |
| `@workday/canvas-kit-mcp` | 3,830 | 12 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 12 个工具（16.3.2） |
| `@codemem/mcp` | 3,649 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：rc=1 退出 —— Database schema is not initialized（需要先初始化本地 SQLite） |
| `@mermaid-lint/mcp` | 3,325 | 5 | clean（已探针） | 复测 2026-12-26：握手成功，5 工具（0.86.2） |
| `@enfyra/mcp-server` | 3,099 | 1 | clean（已探针） | 复测 2026-12-26：握手成功，1 工具（enfyra-mcp 0.3.28） |
| `@sveltejs/mcp` | 74,460 | 4 | clean（已探针） | 复测 2026-12-28：0.1.31，tmcp `StdioTransport` 纯 stdio，0 监听，4 工具（serverInfo 0.0.1）；启动即抓 svelte.dev sections.json（顶层 `setup_resources`），断网退出码 1（上游 sveltejs/ai-tools#87 已关 not planned，#82 开着）；见 NOTES/sveltejs-mcp-fetches-docs-at-startup.md |
| `@agentmemory/mcp` | 33,373 | 7 | clean（已探针） | stdio → 7 工具（0.9.39） |
| `@flop-labs/tclk-mcp` | 16,242 | 17 | clean（已探针） | stdio → 17 工具（0.1.0） |
| `@piotr-agier/google-drive-mcp` | 14,432 | 131 | clean（已探针） | stdio → 131 工具（3.0.0） |
| `@growthbook/mcp` | 14,267 | 4 | clean（已探针） | stdio → 4 工具（2.3.0） |
| `@talonic/mcp` | 11,585 | 8 | clean（已探针） | stdio → 8 工具（0.1.176） |
| `@nowline/mcp` | 11,473 | 20 | clean（已探针） | stdio → 20 工具（0.16.4） |
| `@foldkit/devtools-mcp` | 11,195 | 15 | clean（已探针） | stdio → 15 工具（0.1.0） |
| `ssh-mcp-pro` | 11,105 | 46 | clean（已探针） | stdio → 46 工具（1.39.0） |
| `@nodatachat/mcp` | 11,012 | 26 | clean（已探针） | stdio → 26 工具（1.6.345） |
| `@wp-playground/mcp` | 9,405 | 17 | clean（已探针） | stdio → 17 工具（3.1.54） |
| `@groundbox/mcp` | 8,619 | 38 | clean（已探针） | stdio → 38 工具（0.6.74） |
| `@agentistics/mcp` | 8,563 | 106 | clean（已探针） | stdio → 106 工具（1.0.0） |
| `@nurvus/mcp` | 7,714 | 8 | clean（已探针） | stdio → 8 工具（0.1.0-alpha.58） |
| `run402-mcp` | 6,884 | 8 | clean（已探针） | stdio → 8 工具（4.173.0） |
| `adobe-premiere-pro-mcp` | 6,725 | 5 | clean（已探针） | stdio → 5 工具（1.3.0） |
| `@togglhq/mcp` | 6,487 | 3 | clean（已探针） | stdio → 3 工具（1.15.2） |
| `google-services-mcp` | 6,450 | 60 | clean（已探针） | stdio → 60 工具（0.1.0） |
| `apick-mcp` | 5,067 | 725 | clean（已探针） | stdio → 725 工具 |
| `@o3r/mcp` | 4,814 | 4 | clean（已探针） | stdio → 4 工具（15.3.6） |
| `mcp-ssh-manager` | 4,746 | 37 | clean（已探针） | stdio → 37 工具（4.4.16） |
| `caldav-mcp` | 4,497 | 10 | clean（已探针） | stdio → 10 工具（0.1.0） |
| `@getmarrow/mcp` | 4,424 | 0 | clean（已探针） | stdio → 0 工具（3.9.133） |
| `kicad-mcp-pro` | 3,970 | 25 | clean（已探针） | stdio → 25 工具（4.35.1） |
| `@odgrim/mcp-datetime` | 3,861 | 4 | clean（已探针） | stdio → 4 工具（0.1.0） |
| `package-registry-mcp` | 3,489 | 16 | clean（已探针） | stdio → 16 工具（1.0.0） |
| `@skyramp/mcp` | 3,445 | 62 | clean（已探针） | stdio → 62 工具（1.0.0） |
| `@yawlabs/postgres-mcp` | 3,206 | 26 | clean（已探针） | stdio → 26 工具（0.17.2） |
| `@sendora/mcp` | 2,875 | 2 | clean（已探针） | stdio → 2 工具（3.0.17） |
| `@mastergo/magic-mcp` | 2,846 | 15 | clean（已探针） | stdio → 15 工具（0.2.26） |
| `screenpipe-mcp` | 2,837 | 35 | clean（已探针） | stdio → 35 工具（0.22.0） |
| `posterly-mcp-server` | 2,822 | 75 | clean（已探针） | stdio → 75 工具（0.71.15） |
| `search1api-mcp` | 2,815 | 14 | clean（已探针） | stdio → 14 工具（0.20.0） |
| `@sylphx/mcp` | 2,787 | 43 | clean（已探针） | stdio → 43 工具（0.29.129） |
| `@fastly/mcp` | 2,784 | 3 | clean（已探针） | stdio → 3 工具（2.1.5） |
| `@hyperdrive-eng/mcp-nodejs-debugger` | 2,289 | 13 | clean（已探针） | stdio → 13 工具（0.2.2） |
| `mcp-swiss` | 2,160 | 5 | clean（已探针） | stdio → 5 工具（0.16.0） |
| `computer-use-mcp` | 2,603 | 1 | clean（已探针） | stdio → 1 工具（1.0.0） |
| `ue-mcp` | 2,572 | 1 | clean（已探针） | stdio → 1 工具（1.4.16） |
| `mcp-graphql` | 1,596 | 2 | clean（已探针） | stdio → 2 工具（2.0.4） |
| `howtocook-mcp` | 1,633 | 5 | clean（已探针） | stdio → 5 工具（0.2.2） |
| `rftools-mcp` | 1,579 | 27 | clean（已探针） | stdio → 27 工具（2.18.0） |
| `@heroui/native-mcp` | 2,560 | 4 | clean（已探针） | stdio → 4 工具（1.2.0） |
| `@commercetools/nimbus-mcp` | 2,298 | 7 | clean（已探针） | stdio → 7 工具（0.1.0） |
| `@patternfly/patternfly-mcp` | 1,727 | 2 | clean（已探针） | stdio → 2 工具（2.8.0） |
| `@accesslint/mcp` | 7,014 | 4 | not a finding（按设计） | 探针命中：`audit_live` 抓了回环 URL（`net.ssrf_localhost`）—— 无障碍/WCAG 审计工具，职责就是打开你给的 URL，与 a11y-mcp-server 同类（`findings/accesslint__mcp.check.json`） |
| `@intlayer/mcp` | 3,420 | 45 | not a finding（按设计） | 探针命中：`intlayer-scan` 抓了回环 URL（`net.ssrf_localhost`；命中 `/robots.txt`、`/sitemap.xml`）—— 它是网站扫描器（“scan a website to measure its page size and audit its i18n / SEO health”），抓你给的 URL 属按设计 |
| `@raultov/browser-control-mcp` | 2,131 | 31 | not a finding（按设计） | 探针命中：`navigate`、`open_tab`、`get_network_logs` 抓了回环 URL（`net.ssrf_localhost`）—— 控制 Chrome/Firefox 的浏览器自动化 server，打开你给的 URL 是本职工作 |
| `simple-loki-mcp` | 3,034 | 3 | **finding (low)** | *3 个工具（`query_loki`、`get_label_values`、`get_labels`）**描述全是空字符串** —— 源码里 `server.tool("query_loki", {schema}, handler)` 没传 description 参数，模型无从挑选；仓库 ghrud92/simple-loki-mcp（issue #9 已在说 README 对 logcli 的描述不实）。证据 `findings/simple-loki-mcp.check.json`* |
| `google-mcp-suite` | 28,299 | — | needs credentials（未测） | 打印用法：stdio 下要用 `GOOGLE_MCP_ACCOUNT` 选账号；每个服务也各自有 bin（google-mcp-gmail 等） |
| `@lumeo_hq/openbooks-mcp` | 20,144 | — | timeout（未测） | 2026-12-26 复跑（90 秒窗口）：仍无 initialize；npm 已把该包标为弃用（并入 @lumeo_hq/openbooks） |
| `@unleash/mcp` | 11,723 | — | needs credentials（未测） | 因配置校验错误退出：`unleash.baseUrl`、`unleash.pat` expected string, received undefined |
| `@lincyaw/mcp` | 8,563 | — | won't start（未测） | npm 报 `ETARGET`：找不到 `@lincyaw/mcp@*` 的匹配版本（registry 的 `latest` 是预发布 1.0.0-rc.203） |
| `@claude-flow/mcp` | 7,408 | — | won't start（未测） | 没有 `bin` —— `npm error could not determine executable to run` |
| `@kimuson/modular-mcp` | 7,230 | — | won't start（未测） | 退出：`error: missing required argument 'config-file-path'` |
| `@anychat-ai/mcp` | 6,099 | — | clean（已探针） | 仅需占位凭据 `ANYCHAT_API_KEY`（dummy）即可握手 → 288 工具
| `@tpsdev-ai/flair-mcp` | 5,550 | — | needs credentials（未测） | `FLAIR_AGENT_ID is required.` |
| `@hypequery/mcp` | 4,746 | — | needs credentials（未测） | 退出并打印代码示例：需要 `datasets` / `createDatasetClient(...)` 配置 |
| `@photon-ai/mcp` | 3,653 | — | clean（已探针） | 仅需占位凭据 `PHOTON_API_KEY`（dummy）即可握手 → 174 工具
| `@mcp-z/mcp-gmail` | 3,238 | — | needs credentials（未测） | `Error: Environment variable GOOGLE_CLIENT_ID is required for Google OAuth` |
| `agenthub-multiagent-mcp` | 3,039 | — | clean（已探针） | 仅需占位凭据 `AGENTHUB_API_KEY`（dummy）即可握手 → 225 工具
| `@lark-project/mcp` | 2,956 | — | won't start（未测） | 复测 2026-12-26：rc=0 退出，stderr 无输出 |
| `@penpot/mcp` | 2,928 | — | won't start（未测） | 启动时自己跑 pnpm（`pnpm -r install && pnpm run build && pnpm run start`）并失败：`ERR_PNPM_IGNORED_BUILDS`（esbuild、sharp） |
| `@starreel/mcp` | 2,923 | — | needs credentials（未测） | `STARREEL_API_KEY is not set.` |
| `@paddle/paddle-mcp` | 2,910 | — | needs credentials（未测） | `Fatal error in main(): Error: Paddle API key not provided.` |
| `@valbuild/mcp` | 2,828 | — | won't start（未测） | 没有 `bin` —— `npm error could not determine executable to run` |
| `@gjsify/devtools-mcp` | 2,339 | — | won't start（未测） | 没有 `bin` —— `npm error could not determine executable to run` |
| `fetcher-mcp` | 2,534 | — | won't start（未测） | 复测 2026-12-26：rc=1；stderr 只有一条弃用警告 |
| `@cloudflare/playwright-mcp` | 1,427 | — | won't start（未测） | 没有 `bin` —— `npm error could not determine executable to run` |
| `mcp-mermaid` | 1,247 | — | timeout（未测） | 进程存活但 55 s 内无握手；stderr 空 |
| `@bamboocss/mcp` | 2,548 | — | won't start（未测） | 在加载配置时崩（`findConfig` / `loadConfig`）—— 需要项目里有 Bamboo CSS 配置 |
| `@umbraco-cms/mcp-dev` | 2,549 | — | needs credentials（未测） | `UMBRACO_CLIENT_ID is required (via environment variable or .env file)` |
| `@kolbo/mcp` | 11,856 | — | timeout（未测） | 探针包装在 150 s 超时（本沙箱里安装+启动太慢） |
| `@sequenzy/mcp` | 1,468 | 359 | clean（已探针） | stdio → 359 工具（0.1.7） |
| `mcp-teams` | 1,749 | 14 | clean（已探针） | stdio → 14 工具（0.4.0）；自建桥接监听 `127.0.0.1:47393`，仅回环 |
| `e-arveldaja-mcp` | 2,722 | 134 | clean（已探针） | stdio → 134 工具；启动时提示文件读取类工具可访问其数据目录下支持的文件 |
| `@surajadsul02/mcp-server-salesforce` | 2,729 | 7 | clean（已探针） | stdio → 7 工具；无 Salesforce 凭据也能握手 |
| `@gaiventures/pilotfish-mcp` | 1,723 | 17 | clean（已探针） | stdio → 17 工具 |
| `axiom-mcp` | 2,266 | 19 | clean（已探针） | stdio → 19 工具 |
| `mcp-discord` | 2,332 | 52 | clean（已探针） | stdio → 52 工具；无 Discord token 也能握手 |
| `jefrichat-mcp` | 2,503 | 43 | clean（已探针） | stdio → 43 工具 |
| `telnyx-mcp` | 1,932 | 1 | clean（已探针） | stdio → 1 工具；无 Telnyx key 也能握手 |
| `jenkins-mcp` | 3,254 | 22 | clean（已探针） | stdio → 22 工具；无 Jenkins 凭据也能握手 |
| `codex-mcp-server` | 2,046 | 6 | clean（已探针） | stdio → 6 工具（打印 `codex-mcp-server started successfully`） |
| `tokportal-mcp` | 2,370 | 1 | clean（已探针） | stdio → 1 工具 |
| `notebooklm-mcp` | 2,705 | 20 | **finding (medium)** | *对未知工具名 `tools/call` 返回普通 JSON-RPC `result`（text `{success:false,error:"Unknown tool: …"}`），无 `isError`，不是 `-32602`——同 asana#69 合同破坏；`src/index.ts` 的 `default:` 分支（约 399 行）。上游 PleasePrompto/notebooklm-mcp 已于 2026-09-10 归档（GitHub API 创建 issue 返回 403），无法上报。证据 `findings/notebooklm-mcp.check.json`* |
| `@lockon0927/playwright-mcp-with-chunk` | 3,906 | 31 | **finding (low)** | *31 个工具的 `inputSchema.type` 全为 `null`（规范要求 `"object"`）——playwright-mcp 的二次打包 fork。证据 `findings/lockon0927__playwright-mcp-with-chunk.check.json`* |
| `infy-mcp-playwright` | 121 | — | **finding (medium)** | *根本不是 MCP stdio server：bin 直接跑 `server.js`，Express 监听 `0.0.0.0:3000`，无鉴权，`POST /run-test` 可驱动真实浏览器；不回 `initialize`（超时）——`transport.bind_all tcp/3000`。仓库 sujeet0414/Infy_mcp_playwright。证据 `findings/infy-mcp-playwright.check.json`* |
| `@tasqmate/mcp` | 2,564 | — | needs credentials（未测） | `TASQMATE_API_KEY is required. Set it to a Tasqmate agent key (tq_ag_…)` |
| `@centrali-io/centrali-mcp` | 2,081 | — | needs credentials（未测） | `Missing required environment variable: CENTRALI_URL` |
| `mcp-solarwinds` | 2,436 | — | needs credentials（未测） | 握手前在 `getConfig`（`build/utils/config.js:46`）崩溃——缺 SolarWinds API 配置/凭据 |
| `@codacy/codacy-mcp` | 2,765 | 4 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 4 个工具（codacy-mcp-server 0.1.0） |
| `mcp-image` | 1,614 | 1 | clean（已探针） | 复测 2026-12-26：握手成功，1 工具（generate_image）；未知工具返回 JSON-RPC 错误（mcp-image-server 0.21.0） |
| `@ultimat3/mcp` | 6,465 | — | won't start（未测） | 没有 `bin`——`npm error could not determine executable to run` |
| `@seed-ship/duckdb-mcp-native` | 1,852 | — | won't start（未测） | 没有 `bin`——`npm error could not determine executable to run` |
| `@ama-mcp/angular` | 1,511 | — | won't start（未测） | 没有 `bin`——`npm error could not determine executable to run` |
| `@sensorup/sustudio-mcp` | 25,064 | — | won't start（未测） | 退出：`no module was named — pass one as the first argument in this connector's entry (for example: assets), or set SUSTUDIO_MCP_DOMAIN` |
| `@nextscope/mcp` | 32,412 | 9 | clean（已探针） | stdio → 9 工具；无凭据也能握手 |
| `@mastra/mcp-registry-registry` | 5,239 | 2 | clean（已探针） | stdio → 2 工具（`Registry Registry MCP Server running on stdio`） |
| `mcp-gsheets` | 2,386 | — | needs credentials（未测） | 握手前打印凭据配置说明：需要 `GOOGLE_SERVICE_ACCOUNT_KEY` JSON 或 `GOOGLE_PRIVATE_KEY` + 客户端邮箱 |
| `@siemens/ix-mcp-react` | 1,598 | 2 | clean（已探针） | 复测 2026-12-26：握手成功，2 工具（ix-search、ix-icon-search） |
| `@sontoriyama/mcp-code-mode` | 6,109 | 2 | clean（已探针） | 裸跑打印用法（rc=2）；加 `--serve-mcp` 后可握手，2 工具（mcp-code-mode 2.15.0） |
| `@acid-cat/mcp-handshake` | 3,529 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@agimon-ai/po-mcp` | 8,587 | — | won't start（未测） | npm `notarget`：依赖解析到一个不存在的版本 |
| `dsh-mcp-connector` | 101,022 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run`（周下载 10 万+） |
| `@jrmc/adonis-mcp` | 4,030 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@lark-apaas/nestjs-mcp` | 6,355 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `mcp-http-server` | 4,594 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@procedures/mcp-server` | 4,108 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@ttoss/http-server-mcp` | 5,699 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@vite-hub/mcp` | 5,055 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@webpieces/mcp-server` | 6,498 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `mdshare-mcp` | 2,018 | 29 | clean（已探测） | |
| `microsoft-todo-mcp` | — | 16 | clean（已探测） | |
| `mobai-mcp` | 406 | 22 | clean（已探测） | |
| `msteams-mcp` | 2,296 | 49 | clean（已探测） | |
| `newrelic-mcp` | 1,223 | 18 | clean（已探测） | |
| `nodewright-mcp-registry` | 299 | 5 | clean（已探测） | |
| `nx-mcp` | 137,472 | 1 | clean（已探测） | |
| `mealie-mcp-server` | 243 | — | needs credentials（未测） | 握手前退出：`ERROR: MEALIE_BASE_URL environment variable is required.` |
| `meta-ads-mcp` | 670 | — | needs credentials（未测） | 握手前退出：`Meta access token is required. Set META_ACCESS_TOKEN environment variable.` |
| `mindgraph-mcp` | 1,136 | — | needs credentials（未测） | 握手前退出：`Error: MINDGRAPH_API_KEY environment variable is required.` |
| `mysql-mcp` | 404 | — | needs credentials（未测） | 握手前退出：`Database connection error: Failed to connect to MySQL database:`——需要一个 MySQL 实例和凭据 |
| `mural-mcp` | 76 | — | needs credentials（未测） | 握手前退出：`Fatal error in main(): Error: Missing required environment variable: MURAL_CLIENT_ID.` |
| `ncloud-mcp-server` | 708 | — | needs credentials（未测） | 握手前退出：`Error: NCLOUD_ACCESS_KEY 환경 변수가 설정되지 않았습니다.` |
| `neoterren-mcp` | 909 | — | needs credentials（未测） | 握手前退出：`neoterren-mcp: Set NEOTERREN_API_KEY in this MCP server's env to a NeoTerren API key` |
| `nocodb-mcp-server` | 166 | — | needs credentials（未测） | 握手前崩溃：`Error: Missing required environment variables`（`dist/start.js:13`） |
| `nodestorm-mcp` | 101 | — | needs credentials（未测） | 握手前退出：`Error: NODESTORM_API_KEY environment variable is required` |
| `mcp-tenant-isolation` | 14,531 | — | won't start（未测） | 装出来的 `mti` 是坏掉的 shell 脚本（`use strict: not found`、`/bin: Permission denied`、`Syntax error: "(" unexpected`） |
| `mcp-tool-allowlist` | 2,550 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `mcp2scripts` | 28 | — | won't start（未测） | 打印 CLI 用法（`servers`、`generate`、`tools`）后退出 |
| `mcpcac` | 31 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `mcporter` | 332,977 | — | not a finding（按设计） | `latest` 0.20.1：默认命令是 CLI（只打印用法）；`serve --http <端口>` 是可选 Streamable HTTP 网桥，把守护进程托管的 keep-alive server 暴露在 `/mcp` 与 `/mcp/<server>`，默认绑定 127.0.0.1；没有任何客户端鉴权，异 `Host`/`Origin` 返回 403，但 `--host 0.0.0.0` 时纯 IP `Host`（局域网地址）无需 `--allow-host` 即通过，匿名 `initialize`/`tools/list`/`tools/call` 全部 200（启动时不打印暴露警告）；上游 docs/cli-reference.md 明说这些检查不鉴权并建议保持回环绑定；`findings/mcporter.transport.txt`、NOTE `mcporter-serve-http-bridge.md` |
| `mcpprobe` | 18 | — | won't start（未测） | 握手前退出，无 stderr |
| `mcpgrader` | 901 | — | won't start（未测） | 打印 `usage: mcpgrader [OPTIONS] <URL>`（或 `-- <command> [args...]`）后退出 |
| `mews-mcp` | 77 | — | won't start（未测） | 打印 `[DEBUG] Running as imported module - skipping stdio server initialization` 后退出 |
| `middy-mcp` | 9,124 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `miridev-mcp` | 80 | — | won't start（未测） | 打印 CLI 命令帮助（`server` / `srv` 子命令是 `Start MCP server mode`）后退出 |
| `mobilebuildmcp` | 4,879 | — | won't start（未测） | 打印 CLI 用法/帮助后退出 |
| `muckaway-ai-mcp` | 9 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `nist-rmf-ai-mcp` | 12 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `notebooklm-mcp-server` | 407 | — | won't start（未测） | 握手前退出，无 stderr |
| `mssql-mcp-node` | 820 | 11 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 11 个工具（mssql-mcp-node 3.0.3），无 SQL Server 连接也能握手 |
| `mulesoft-mcp-server` | 327 | 21 | clean（已探针） | 用 `start` 子命令可不带凭据握手，21 工具（mule-mcp 1.0.0） |
| `mulmocast-mcp` | — | — | timeout（未测） | 40 秒内无握手，进程仍存活；stderr 只有 npm 弃用警告 |
| `multicluster-mcp-server` | 132 | 3 | clean（已探针） | 复测 2026-12-26：stdio 握手成功，3 工具（0.1.3） |
| `npm-search-mcp-server` | 250 | 1 | clean（已探针） | 复测 2026-12-26：stdio 握手成功，1 工具（npm-search-server 0.1.0） |
| `nushell-mcp` | 62 | 12 | clean（已探针） | 复测 2026-12-26：握手成功，12 工具（0.2.6；没有 nu 二进制也能列工具） |
| `omerta-mcp` | 83 | 10 | **finding (medium)** | 未知工具 `tools/call` 返回**成功**结果，文本 `{"error":"unknown_tool","name":…}`——无 `isError`、非 `-32602`（Case 007 模式）；源码 `omerta-mcp/index.js:790` 的 `default: return ok({ error: 'unknown_tool', name })`——见 `findings/omerta-mcp.check.json` |
| `openapi-mcp-server` | 260 | 2 | **finding (medium)** | 发布的 2.1.0 对未知工具返回 `{"content":[],"toolResult":{"content":[…],"isError":true}}`——报错被套在 `toolResult` 里，顶层没有 `isError`，调用方拿到的是**成功**但内容为空的结果（Case 007 模式）；npm 包 `index.js:211-223`；仓库 `worker.ts` 已改成标准顶层 `isError: true`——见 `findings/openapi-mcp-server.check.json` |
| `omitly-mcp` | 1,283 | 18 | clean（已探测） | |
| `openalex-research-mcp` | 384 | 31 | clean（已探测） | |
| `opencode-subagent-mcp` | 7,100 | 5 | clean（已探测） | |
| `osm-overpass-mcp` | 2,592 | 1 | clean（已探测） | |
| `pagespeed-insights-mcp` | 762 | 6 | clean（已探测） | |
| `parliament-poland-mcp-server` | 225 | 35 | clean（已探测） | |
| `pdf-metadata-editor-mcp` | 153 | 13 | clean（已探测） | |
| `photopea-mcp-server` | 519 | 46 | clean（已探测） | |
| `pixabay-mcp` | 109 | 2 | clean（已探测） | |
| `pizzamcp` | 119 | 1 | clean（已探测） | |
| `polygraph-mcp` | 168 | 25 | clean（已探测） | |
| `print3d-mcp` | 738 | 34 | clean（已探测） | |
| `projectpulse-mcp` | 360 | 8 | clean（已探测） | |
| `opsgenie-mcp-server` | 587 | — | needs credentials（未测） | 需 `OPSGENIE_API_KEY`（或 `--api-key`） |
| `orgo-mcp` | 89 | — | needs credentials（未测） | 需 `ORGO_TENANT_HOST` + `ORGO_API_TOKEN`（或 `orgo login`） |
| `pipedrive-mcp-server` | 98 | — | needs credentials（未测） | 需 `PIPEDRIVE_API_TOKEN` |
| `powerplatform-mcp` | 212 | — | needs credentials（未测） | 需 `POWERPLATFORM_ENVIRONMENTS`（逗号分隔的环境名） |
| `office-mcp` | 101 | — | won't start（未测） | 打印 `.NET runtime not found` 后退出——需要 .NET 9.0+ |
| `openclaw-mcp-plugin` | 42 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `orpc-mcp` | 3,445 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `otp-ai-mcp` | 10 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `password-ai-mcp` | 8 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `pet-care-ai-mcp` | 11 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `pi-zai-mcp` | 1,349 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `plagiarism-checker-ai-mcp` | 12 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `pomodoro-ai-mcp` | 10 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `price-tracker-ai-mcp` | 12 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `project-management-ai-mcp` | 10 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `obs-mcp` | 785 | — | needs credentials（未测） | 复测 2026-12-26：3 次里有 2 次能回 initialize 并列出 125 工具（obs-mcp 1.0.0），随后 rc=1 退出 —— 需要运行中的 OBS WebSocket server |
| `obsidian-mcp-server` | 9,289 | — | needs credentials（未测） | 复测 2026-12-26：rc=1 —— 需要 OBSIDIAN_API_KEY |
| `playwright-mcp-server` | 1,540 | — | won't start（未测） | 不是 MCP server：`initialize` 返回 -32601 Method not found —— 是一个 JSON-RPC 服务，但没有 MCP 握手 |
| `polarion-mcp` | 1,992 | 2 | clean（已探针） | 复测 2026-12-26：握手成功，2 工具 —— 会警告 API_BASE_URL 与 BEARER_TOKEN 未设置（设置前工具调用被拒） |
| `porkbun-mcp` | 582 | — | needs credentials（未测） | 复测 2026-12-26：`porkbun-mcp startup failed: Missing PORKBUN_API_KEY or PORKBUN_SECRET_KEY environment variable.` |
| `prometheus-mcp` | 968 | 10 | clean（已探针） | 裸跑打印用法；`prometheus-mcp stdio` 可握手，10 工具（1.1.3），列工具不需要 Prometheus URL |
| `search-console-mcp` | 1,526 | 25 | not a finding（按设计） | `schema_validate` 抓取了参数里给的回环 URL（"Validate structured data … for a given webpage URL"）——该工具本就是抓网页的 |
| `roku-mcp` | 614 | 60 | not a finding（按设计） | `roku_diagnose_stream` 抓取了参数里的回环 URL（"the manifest (a url to fetch …)"）——工具本身就是去抓这个 URL 的 |
| `qdrant-api-mcp` | 189 | 21 | not a finding（按设计） | `list_collections` 抓取了参数里每次调用传入的 `cluster_url`（"Optional dynamic cluster URL. When provided, connects to this cluster directly"）——把客户端指向某个 cluster 本就是它的用途 |
| `reddit-mcp-server` | 5,603 | 25 | clean（已探测） | |
| `shatale-mcp-server` | 1,461 | 7 | clean（已探测） | |
| `sharp-mcp` | 372 | 8 | clean（已探测） | |
| `senado-br-mcp` | 575 | 69 | clean（已探测） | |
| `sempiternal-mcp` | 296 | 143 | clean（已探测） | |
| `seatalk-mcp-server` | 372 | 11 | clean（已探测） | |
| `scopewalker-mcp` | 453 | 9 | clean（已探测） | |
| `samarth-gtm-mcp` | 361 | 203 | clean（已探测） | |
| `rivian-mcp` | 800 | 9 | clean（已探测） | |
| `rhombus-node-mcp` | 293 | 56 | clean（已探测） | |
| `quick-chart-mcp` | 82 | 1 | clean（已探测） | |
| `qgis-mcp` | 58 | 5 | clean（已探测） | |
| `pup-recorder-mcp` | 263 | 1 | clean（已探测） | |
| `pulsemcp-server` | 51 | 2 | clean（已探测） | |
| `publisher-revenue-audit-mcp` | 358 | 31 | clean（已探测） | |
| `psn-mcp` | 789 | 9 | clean（已探测） | |
| `protakeoff-mcp-server` | 102 | 86 | clean（已探测） | |
| `prometiam-risk-mcp` | 1,494 | 39 | clean（已探测） | |
| `prometheus-mcp-server` | 259 | 5 | clean（已探测） | |
| `shipmail-mcp` | 1,010 | — | needs credentials（未测） | 需 `SHIPMAIL_API_KEY`（或 `SHIPMAIL_API_KEY_FILE`） |
| `serper-dev-mcp` | 144 | — | needs credentials（未测） | 需 `SERPER_API_KEY` |
| `sensorium-mcp` | 344 | — | needs credentials（未测） | 需 `TELEGRAM_TOKEN` 与 `TELEGRAM_CHAT_ID` |
| `runbios-mcp` | 981 | — | needs credentials（未测） | 需 `RUNBIOS_API_KEY`（或 `RUNBIOS_ACCESS_TOKEN`） |
| `rokadoc-mcp-server` | 85 | — | needs credentials（未测） | 需 `ROKADOC_API_KEY` |
| `ralph-hero-mcp-server` | 147 | — | needs credentials（未测） | 需 `RALPH_HERO_GITHUB_TOKEN` |
| `qwen-omni-mcp` | 14,058 | — | needs credentials（未测） | 需 `DASHSCOPE_API_KEY` |
| `signoz-mcp-server` | 82 | — | won't start（未测） | 加载即崩——`dist/cli.js` 在 `Module.require` 处抛错（Node 22.24.0） |
| `resume-parser-ai-mcp` | 12 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `recipe-finder-ai-mcp` | 9 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `raycast-mcp-server` | 65 | — | won't start（未测） | 加载即崩——`ERR_MODULE_NOT_FOUND`（缺 `dist/tools.js`） |
| `puppeteer-mcp-claude` | 860 | — | won't start（未测） | 打印安装指引（install.ps1 / installer）后退出，未启动 MCP server |
| `shadcn-mcp` | 381 | — | timeout（未测） | 2026-12-26 复跑（90 秒窗口 + 缓存热后 60 秒）：stdio 无握手；等待期间进程监听 *:3176（transport.bind_all medium；findings/shadcn-mcp.check.json）；该端口对 POST /、/mcp、/sse、/messages、/health 均 404，不是 MCP 端点 |
| `renovate-mcp` | 1,819 | 19 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 19 个工具（3.2.0） |
| `sonos-ts-mcp` | 91 | 60 | **finding (medium)** | 未知工具 `tools/call` 返回**成功**结果，文本 `Unknown tool: …`——无 `isError`、非 `-32602`（Case 007 模式）；npm 元数据无仓库地址——见 `findings/sonos-ts-mcp.check.json` |
| `komodo-mcp-server` | 667 | 88 | clean（已探测） | |
| `boondmanager-mcp-server` | 529 | 240 | clean（已探测） | 无凭据即可启动并列出 240 个工具；实际 API 调用需 `BOOND_*` 令牌 |
| `urdr-mcp-server` | -1 | 18 | clean（已探测） | |
| `u-space-mcp` | -1 | 6 | clean（已探测） | |
| `tracepass-mcp-server` | -1 | 9 | clean（已探测） | 无 key 可列出 9 个工具；调用需 `TRACEPASS_API_KEY` |
| `timr-mcp` | -1 | 2 | clean（已探测） | |
| `tiendanube-mcp-server` | -1 | 123 | clean（已探测） | |
| `threenative-asset-mcp` | -1 | 58 | clean（已探测） | |
| `thingiverse-mcp-v2` | -1 | 24 | clean（已探测） | |
| `svn-agent-mcp` | -1 | 23 | clean（已探测） | 本机无 `svn` 也能启动并列出 23 个工具 |
| `superpowers-mcp` | -1 | 2 | clean（已探测） | |
| `super-productivity-mcp` | -1 | 36 | clean（已探测） | |
| `suganthan-gsc-mcp` | -1 | 36 | clean（已探测） | |
| `strencoderkit-mcp` | -1 | 2 | clean（已探测） | |
| `splunk-mcp` | -1 | 11 | clean（已探测） | |
| `sp-mcp` | -1 | 6 | clean（已探测） | |
| `google-tag-manager-mcp-server` | 1077 | — | needs credentials（未测） | 握手前退出：`No Google credentials configured` |
| `universal-bland-ai-mcp-server` | -1 | — | needs credentials（未测） | 握手前退出：`BLAND_AI_API_KEY environment variable is required` |
| `unichat-ts-mcp-server` | -1 | — | needs credentials（未测） | 握手前退出：`UNICHAT_MODEL environment variable required` |
| `theleadrouter-mcp` | -1 | — | needs credentials（未测） | 握手前退出：`ISCALE_API_URL environment variable is required` |
| `storybook-mcp` | -1 | — | needs credentials（未测） | 握手前退出：`STORYBOOK_URL environment variable is required` |
| `slack-workspace-mcp-server` | -1 | — | needs credentials（未测） | 打印配置帮助后退出；需要 Slack bot token 环境变量 |
| `trust-chain-mcp` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `tone-rewriter-ai-mcp` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `tabby-mcp-server` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `suprawall-mcp-plugin` | -1 | — | won't start（未测） | bin 是没有 shebang 的 JS 文件——`sh: 1: use strict: not found` |
| `sleep-tracker-ai-mcp` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `slack-enterprise-mcp` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `skill-mcp-manager` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `ux-axioms-mcp` | -1 | — | timeout（未测） | 40 秒内无输出；initialize 超时 |
| `typesense-mcp-server` | -1 | 4 | clean（已探针） | 带 `--api-key demo` 可握手，4 工具（1.0.0）—— 列工具不需要 Typesense 实例 |
| `tradeblocks-mcp` | -1 | 76 | clean（已探针） | 给一个空位置的 <backtests-folder> 位置参数即可握手，76 工具（4.8.0） |
| `toolgate-mcp` | -1 | — | won't start（未测） | 不是 MCP server：它的 CLI 是给一个中间件库校验 manifest 用的，该库用来在其他 MCP server 内部包装工具 handler |
| `tenex-mcp` | -1 | — | timeout（未测） | 40 秒内无输出；initialize 超时 |
| `siyuan-mcp` | -1 | — | won't start（未测） | 复测 2026-12-26：即使设了 SIYUAN_URL 和 SIYUAN_TOKEN 也立刻 rc=0 退出 |
| `@reacticx/mcp` | 36 | 12 | clean（已探测） |  |
| `@loticdigital/airtable-mcp-server` | 35 | 0 | needs credentials（未测） | 握手前退出：`AIRTABLE_API_KEY environment variable is required` |
| `@hivan.meza/mcp-redmine` | 29 | 47 | clean（已探测） |  |
| `nextjs-mcp-server` | 28 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@agiflowai/clawdbot-mcp-plugin` | 23 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `sentiment-analysis-ai-mcp` | 9 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `hydration-reminder-ai-mcp` | 9 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `agent-delegation-mcp` | 9 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `url-ai-mcp` | 7 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `zotero-mcp` | -1 | — | timeout（未测） | 40 s 内无输出；initialize 超时 |
| `zola-mcp` | -1 | — | timeout（未测） | 40 s 内无输出；initialize 超时 |
| `zip-mcp` | -1 | 4 | clean（已探测） |  |
| `zion-mcp` | -1 | 52 | not a finding（按设计） | 探针的 `fetch_api_doc` 抓取了工具参数里的回环 URL——抓 URL 的工具本就如此；52 个工具中无其他命中 |
| `yuque-mcp` | -1 | 0 | needs credentials（未测） | 握手前退出：`YUQUE_TOKEN environment variable or --token argument is required` |
| `yesai-seedance-mcp` | -1 | 0 | needs credentials（未测） | 握手前退出：`请设置 DOUBAO_API_KEY 环境变量` |
| `yanki-mcp-server` | -1 | 4 | clean（已探测） |  |
| `xero-mcp` | -1 | 0 | needs credentials（未测） | 握手前退出：`Environment Variables not all set` |
| `xcodemcp` | -1 | — | won't start（未测） | `EBADPLATFORM`：包声明仅 `os: darwin` |
| `xcodebuildmcp` | -1 | — | won't start（未测） | 打印 CLI 帮助，需子命令/参数才会启动 |
| `wordpress-mcp` | -1 | 5 | clean（已探测） |  |
| `windows-intelligent-terminal-mcp` | -1 | — | won't start（未测） | `EBADPLATFORM`：包声明仅 `os: win32` |
| `wildduck-mcp-plugin` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `wechat-mcp-server` | -1 | — | won't start（未测） | `sh: 1: wechat-mcp-server: not found`——包内缺少 bin |
| `webdav-mcp-server` | -1 | 8 | clean（已探测） |  |
| `wealthbox-mcp` | -1 | 0 | needs credentials（未测） | 握手前退出：`Invalid configuration: Required` |
| `wcag-guidelines-mcp` | -1 | 20 | clean（已探测） |  |
| `warudo-mcp-server` | -1 | 38 | clean（已探测） |  |
| `vpndetection-mcp` | -1 | 7 | clean（已探测） |  |
| `voyp-mcp` | -1 | 0 | needs credentials（未测） | 握手前退出：`VOYP_API_KEY environment variable is required` |
| `voice-audio-mcp` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `vk-mcp-server` | -1 | 28 | clean（已探测） | 无 token 可列出 28 工具；调用需要 `VK_ACCESS_TOKEN` |
| `vision-mcp-server` | -1 | 0 | needs credentials（未测） | 握手前退出：未设置 `MODELSCOPE_TOKEN` |
| `video-editing-ai-mcp` | -1 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `video-context-mcp-server` | -1 | — | timeout（未测） | 40 s 内无输出；initialize 超时 |
| `vertex-ai-mcp-server` | -1 | 0 | needs credentials（未测） | 握手前退出：`GOOGLE_CLOUD_PROJECT environment variable is not set` |
| `verdo-mcp` | -1 | 12 | clean（已探测） |  |
| `foundryvtt-mcp` | 145 | 0 | needs credentials（未测） | 打印配置帮助并等待；需要 `FOUNDRY_URL` 与 `.env` |
| `taski-mcp-server` | 144 | 0 | needs credentials（未测） | 未设置 `TASKI_TOKEN`（或 `TASKI_EMAIL`+`TASKI_PASSWORD`） |
| `@sebastienrousseau/noyalib-mcp` | 141 | 6 | clean（已探测） |  |
| `@oraichain/mcp-server` | 136 | — | needs credentials（未测） | 2026-12-26 复跑（90 秒窗口）：启动崩溃 —— cosmjs connectComet 报 `TypeError: Cannot read properties of undefined (reading 'startsWith')`；README 要求设置 RPC_URL（及 MISTRAL_API_KEY） |
| `@gheima/mcp` | 136 | 0 | needs credentials（未测） | 未设置 `GHEIMA_API_KEY`（`gheima login`） |
| `@lostgradient/cinder-mcp` | 134 | 4 | clean（已探测） |  |
| `@informatiktirol/anthrop.ops_mcp` | 132 | — | needs credentials（未测） | 复测 2026-12-26：`REDMINE_URL environment variable is not set` |
| `aws-lambda-mcp-server` | 128 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@agentbrain/mcp-server` | 123 | 6 | clean（已探测） |  |
| `@radholm/azure-devops-mcp` | 121 | 0 | needs credentials（未测） | 打印 CLI 帮助；需要组织与认证（`--tenant`、PAT） |
| `@usethoth/mcp-server` | 120 | 0 | needs credentials（未测） | 打印客户端配置；需要 `--api-key` |
| `@iflow-mcp/toowiredd-chatgpt-mcp-server` | 116 | 7 | clean（已探测） |  |
| `@weaveintel/mcp-server` | 111 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@relay-science/mcp` | 111 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@s1larry/mcp-file-surgeon` | 104 | 12 | not a finding（按设计） | 探针的 `read_file`/`write_file`/`create_file` 读到/写到 cwd 之外（1 条 high 读、2 条 high 写）——但 12 个工具的 `file_path` 本就接受任意绝对路径，README 未声明任何 root 或沙箱；整机文件工具按设计（与 desktop-commander 同类） |
| `mcp-desktop-automation` | 99 | — | won't start（未测） | 复测 2026-12-26：rc=1（RobotJS；无头 Linux 上没有显示器或无原生绑定） |
| `hn-mcp-server` | 98 | 5 | clean（已探测） |  |
| `@real-a11y-dev/mcp` | 98 | 22 | clean（已探测） |  |
| `@push-based/angular-toolkit-mcp` | 93 | 14 | **finding (medium)** | 带 `--workspaceRoot` 和 `--ds.uiRoot` 可握手，14 工具 —— 但有一条 medium finding：未知工具返回的是双层包装的 JSON-RPC result（外层 isError false，内层 isError true）而不是 -32602；`findings/push-based__angular-toolkit-mcp.check.json` |
| `@iflow-mcp/hyperbrowser` | 93 | 10 | clean（已探测） |  |
| `@iflow-mcp/exploitdb-mcp-server` | 91 | 18 | clean（已探测） |  |
| `logicmonitor-mcp-server` | 87 | 0 | needs credentials（未测） | 需要 `LM_COMPANY` + `LM_BEARER_TOKEN` |
| `@mathis1m/gmod-mcp` | 86 | 5 | clean（已探测） |  |
| `holaspirit-mcp-server` | 83 | 0 | needs credentials（未测） | 握手前退出：`HOLASPIRIT_API_TOKEN environment variable is required` |
| `greenline-works-mcp-server` | 83 | 0 | needs credentials（未测） | 需要 `GREENLINE_API_KEY` |
| `@pawells/mcp-memory` | 81 | 9 | clean（已探测） |  |
| `snowflake-mcp-server` | 79 | 0 | needs credentials（未测） | 配置校验失败：需要 `SNOWFLAKE_ACCOUNT`/`USER`/`DATABASE`/`SCHEMA`/`WAREHOUSE`/`ROLE` |
| `houyidb-mcp` | 75 | 5 | clean（已探测） |  |
| `@epicdm/flowstate-mcp` | 72 | 0 | timeout（未测） | 40 s 内无输出；initialize 超时 |
| `helios9-mcp-server` | 62 | 65 | clean（已探测） | 无 key 可列出 65 个工具；工具调用返回 `HELIOS_API_KEY environment variable is required` |
| `@winterjung/mcp-korean-spell` | 57 | 1 | clean（已探测） |  |
| `@kazuph/mcp-gmail-gas` | 57 | 0 | needs credentials（未测） | 握手前退出：`GAS configuration is missing` |
| `@beyland/tincan-mcp` | 50 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `coding-mcp-server` | 42 | 0 | needs credentials（未测） | 握手前退出：`Personal Access Token (token) is required` |
| `@cuonghuunguyen/bitbucket-mcp` | 40 | 0 | needs credentials（未测） | 启动时环境变量校验失败（`Invalid input: expected string, received undefined`） |
| `swagger-mcp-server` | 36 | — | won't start（未测） | 退出：`No config file provided. Exiting.` |
| `@ckalima/pipedrive-mcp-server` | 280 | 123 | clean（已探测） |  |
| `@indigoprotocol/indigo-mcp` | 278 | 69 | clean（已探测） |  |
| `@xyd-js/mcp-server` | 271 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：rc=2 退出并打印 CLI 用法（--header / --tools / --read-only …），需要传入 API 定义参数 |
| `mcp-trello` | 267 | 0 | needs credentials（未测） | 握手前退出：`Trello credentials are required. Provide them via config or set TRELLO_API_KEY and TRELLO_TOKEN environment variables.` |
| `newsnow-mcp-server` | 253 | 0 | needs credentials（未测） | 握手前退出：`BASE_URL is not set` |
| `@opentofu/opentofu-mcp-server` | 253 | 5 | clean（已探测） |  |
| `@de-otio/repo-aegis-mcp` | 249 | 9 | clean（已探测） |  |
| `@noves/noves-mcp-server` | 239 | 9 | **finding (medium)** | 未知工具名返回**成功**的 `tools/call` 结果，文本 `Error: Unknown tool: mcpsmelt_tool_that_does_not_exist`——没有 `isError`、不是 JSON-RPC `-32602`；npm 元数据无仓库链接 |
| `@trylighthouse/mcp-server` | 230 | 0 | needs credentials（未测） | 握手前退出：`LIGHTHOUSE_API_KEY environment variable is required` |
| `@midscene/ios-mcp` | 229 | 21 | clean（已探测） |  |
| `todoist-mcp-server` | 226 | 0 | needs credentials（未测） | 握手前退出：`TODOIST_API_TOKEN is not set in the environment variables` |
| `@hoshikawashiro/ide-mcp-server` | 226 | 13 | clean（已探测） |  |
| `togello-mcp-server` | 218 | 13 | clean（已探测） |  |
| `@fhir-dsl/mcp` | 217 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@borgresearch/odin-mcp` | 217 | 0 | needs credentials（未测） | 握手前退出：`ODIN_API_KEY is not set or invalid. Create one at Management > API Keys in the Odin dashboard.` |
| `google-search-console-mcp-server` | 214 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@alonchat/mcp-server` | 213 | 0 | needs credentials（未测） | 握手前退出：`No AlonChat credential is available for profile "default". Run alonchat auth login or set ALONCHAT_API_KEY.` |
| `zan-mcp-server` | 212 | 0 | timeout（未测） | 2026-12-26 复跑（90 秒窗口 + 缓存热后 60 秒）：initialize 超时，stderr 空 |
| `@vitus-labs/tools-mcp` | 200 | 3 | clean（已探测） |  |
| `bamboo-mcp-server` | 197 | 0 | needs credentials（未测） | 握手前退出：`BAMBOO_URL environment variable is required` |
| `@burger-editor/mcp-server` | 196 | 0 | won't start（未测） | Node 22 下解析失败：`SyntaxError: Unexpected identifier '_processing'` |
| `awesome-copilot-mcp` | 190 | 0 | won't start（未测） | 打印 CLI 帮助后退出——需要子命令（`explore` / `get` / `search` / `recommend`） |
| `@pebblerye/watcherstats_mcp` | 188 | 0 | won't start（未测） | 启动即崩：其交易下载服务返回 `Error: Server returned code: 503` |
| `@itm-platform/mcp-server` | 185 | 0 | needs credentials（未测） | 握手前退出：`Missing required environment variable: ITM_API_URL` |
| `@mulesoft/mcp-server` | 184 | 0 | won't start（未测） | 打印 CLI 帮助后退出——需要 `start` 子命令 |
| `triliumnext-mcp` | 183 | 0 | needs credentials（未测） | 握手前退出：`TRILIUM_API_TOKEN environment variable is required` |
| `@toriihq/torii-mcp` | 177 | 0 | needs credentials（未测） | 握手前退出：`TORII_API_KEY environment variable is not set.` |
| `@dsmith-dev/mcp-server` | 176 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@simarkapp/mcp-server` | 175 | 0 | needs credentials（未测） | 握手前退出：`miss env config SIMARK_LOCAL_SERVER_URL` |
| `iterm-mcp` | 170 | 3 | clean（已探测） |  |
| `mcp-keycloak-admin` | 160 | 0 | needs credentials（未测） | 握手前退出：`Invalid configuration: KEYCLOAK_BASE_URL … received undefined; KEYCLOAK_REALM … received undefined; AUTH_MODE: Expected 'service_account' / 'password'` |
| `@neilinger/businessmap-mcp` | 156 | 0 | needs credentials（未测） | 握手前退出：`Required environment variable BUSINESSMAP_API_URL is not set` |
| `@flyle/ai-cx-mcp` | 152 | 0 | needs credentials（未测） | 需先交互登录：`npx @flyle/ai-cx-mcp@latest login --tenant <テナント名>`（当前目录未登录） |
| `@crscreditapi/mware-mcp-server` | 150 | 10 | clean（已探测） |  |
| `monobank-mcp-server` | 147 | 3 | clean（已探测） |  |
| `@tiangong-lca/mcp-server` | 146 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `openai-mcp-server` | 405 | 1 | clean（已探测） |  |
| `discogs-mcp-server` | 405 | 0 | needs credentials（未测） | 握手前退出：`Missing required environment variables: DISCOGS_PERSONAL_ACCESS_TOKEN` |
| `@abhaybabbar/retellai-mcp-server` | 405 | 0 | needs credentials（未测） | 握手前退出：`RETELL_API_KEY environment variable is required` |
| `slite-mcp-server` | 403 | 0 | needs credentials（未测） | 握手前退出：`Slite API key not provided. Please either pass it as an argument --api-key=$KEY or set the SLITE_API_KEY environment variable.` |
| `@takuhon/mcp` | 395 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `mcp-server` | 392 | 0 | **finding (medium)** | *监听 0.0.0.0:4333、无鉴权、ACAO: \*、接受外来 Host；纯 HTTP（答 `initialize`，`tools/list` → -32601），stdio 永不握手* —— 见 `findings/mcp-server.transport.json`；上游 issue sandy-mount/mcp-server#4 |
| `@topolo/mcp` | 390 | 0 | needs credentials（未测） | 握手前退出：`TopoloMCP: no Topolo credential. Run 'topolo auth login', or set TOPOLO_API_KEY / TOPOLO_ACCESS_TOKEN.` |
| `@clearlist/mcp-server` | 387 | 31 | clean（已探测） |  |
| `real-browser-mcp-server` | 376 | — | won't start（未测） | 复测 2026-12-26：rc=1 无输出；声明 engines node >=24.0.0，宿主是 22.24 —— 原因未确认 |
| `functype-mcp-server` | 372 | 5 | clean（已探测） |  |
| `iconify-mcp-server` | 368 | 4 | clean（已探测） |  |
| `ollama-mcp-server` | 367 | 9 | clean（已探测） |  |
| `@flyle/ai-operator-mcp` | 365 | 0 | needs credentials（未测） | 需先交互登录：`npx @flyle/ai-operator-mcp@latest login --tenant <テナント名>`（当前目录未登录） |
| `mcp-server-apple-shortcuts` | 359 | 2 | clean（已探测） |  |
| `@imenam/database-mcp` | 359 | 6 | clean（已探测） |  |
| `@trishchuk/codex-mcp-tool` | 353 | 13 | clean（已探测） |  |
| `@hashicorp/design-system-mcp` | 349 | 6 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 6 个工具（serverInfo helios-design-system-mcp 0.2.3） |
| `@extentos/mcp-server` | 345 | 36 | clean（已探测） |  |
| `@driflyte/mcp-server` | 341 | 2 | clean（已探测） |  |
| `@noresponse/mcp` | 337 | — | needs credentials（未测） | 不设 NORESPONSE_API_KEY 时静默 rc=0；README 里的用法是 `@noresponse/mcp start` |
| `mcp-server-whisper` | 325 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@didcid/mcp-server` | 320 | 186 | clean（已探测） |  |
| `playwright-stealth-mcp-server` | 318 | 6 | clean（已探测） |  |
| `@mcp-abap-adt/compact-http-ro` | 317 | 0 | needs credentials（未测） | 握手前退出：`The SAP system type is required — set --system-type, SAP_SYSTEM_TYPE (the environment) or system-type (YAML) to onprem, cloud or legacy` |
| `sdd-mcp-server` | 313 | 17 | clean（已探测） |  |
| `youtube-data-mcp-server` | 309 | 0 | needs credentials（未测） | 握手前退出：`YOUTUBE_API_KEY environment variable is not set.` |
| `blacksmith-mcp` | 306 | 21 | clean（已探测） |  |
| `@agent-infra/mcp-server-search` | 300 | 0 | won't start（未测） | 加载即崩溃：require `@agent-infra/search/dist/searxng.js` 报 `MODULE_NOT_FOUND` |
| `@nimap/mcp` | 298 | 0 | won't start（未测） | 握手前退出：`Error: missing --config <path>` |
| `@popstas/planfix-mcp-server` | 296 | 22 | **finding (medium)** | 未知工具名（`mcpsmelt_tool_that_does_not_exist`）返回**成功**的 `tools/call` 结果，`structuredContent.error: "Handler not found for tool: …"`——没有 `isError`、不是 JSON-RPC `-32602`；`src/server.ts:98` 返回 `getAnswerJson({ error: … })`，第 103 行对 handler 抛出的异常同样如此；仓库 popstas/planfix-mcp-server |
| `@geohar/opencode-svg-mcp` | 296 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@wireweave/mcp-server` | 293 | 32 | clean（已探测） |  |
| `@simonecoelhosfo/optimizely-mcp-server` | 293 | 30 | clean（已探测） |  |
| `@aristanetworks/eos-mcp-server` | 289 | 0 | won't start（未测） | npm 找不到可用版本：`notarget No matching version found for @aristanetworks/eos-mcp-server@*` |
| `@markasso/mcp` | 282 | 21 | not a finding（按设计） | `diagram_save` 接收调用方给的绝对 `path`（"Absolute path ending in .markasso"）并把图写到那儿——`fs.write_escape` 命中只是写到了探针传入的路径，不是沙箱逃逸；另注：`.markasso` 后缀提示未被强制校验 |
| `@langwatch/mcp-server` | 281 | 110 | clean（已探测） |  |
| `ast-mcp-server` | 590 | 17 | clean（已探测） |  |
| `@remembrance-ai/mcp-server` | 589 | 48 | clean（已探测） |  |
| `@tarve/mcp` | 588 | 0 | won't start（未测） | 需要位置参数：`tarve-mcp src/app.tsx` |
| `joplin-mcp-server` | 587 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：npm 安装失败 —— notarget somamcp@^2.21.0（ETARGET） |
| `@bucketeer/docs-local-mcp-server` | 580 | 0 | won't start（未测） | 缺内置文档索引：`Document index not found or failed to load … Please run "npm run build:index"` |
| `@bit2me/mcp-server` | 579 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@orellbuehler/holyarrs-mcp` | 569 | 0 | needs credentials（未测） | 握手前退出：`HOLYARRS_URL (or HOLYARRS_SERVER) and HOLYARRS_API_KEY environment variables are required` |
| `@ash_j1997/ffmpeg-mcp-server` | 556 | 24 | clean（已探测） |  |
| `@claudexor/mcp-server` | 553 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@usethrottle/mcp` | 551 | 0 | needs credentials（未测） | 握手前退出：`throttle-mcp: no API key. Pass --api-key or set THROTTLE_API_KEY.` |
| `@onlyoffice/docspace-mcp` | 548 | 25 | clean（已探测） |  |
| `@mapcentia/gc2-mcp-server` | 545 | 172 | clean（已探测） |  |
| `@stellarwp/learndash-mcp-server` | 510 | — | won't start（未测） | 复测 2026-12-26：打印 `Launching LearnDash MCP server...` 后 rc=1；EBADENGINE（要 node >=24，宿主 22.24）—— 原因未确认 |
| `@oneuptime/mcp-server` | 505 | 0 | won't start（未测） | sh 下 shebang 报错：`/usr/bin/env: ‘npx ts-node’: No such file or directory` |
| `@microsoft/m365agentstoolkit-mcp` | 504 | 4 | clean（已探测） |  |
| `jira-qmetry-mcp-server` | 503 | 93 | clean（已探测） |  |
| `mcp-brave-search` | 488 | 0 | needs credentials（未测） | 握手前退出：`BRAVE_API_KEY environment variable is required` |
| `mcp-opsgenie` | 483 | — | needs credentials（未测） | 复测 2026-12-26：`ERROR: OPSGENIE_API_KEY environment variable is required` |
| `polite-crawler-mcp` | 477 | 9 | clean（已探测） |  |
| `@devilsdev/rag-mcp-server` | 477 | — | won't start（未测） | 复测 2026-12-26：npm install 失败 —— notarget @devilsdev/rag-core@4.3.4（registry 最新 4.3.3） |
| `@conto_finance/mcp-server` | 476 | 2 | clean（已探测） |  |
| `@checkview/mcp-server` | 472 | 0 | needs credentials（未测） | 握手前退出：`Set CHECKVIEW_API_URL and CHECKVIEW_API_KEY` |
| `@attackforge/mcp-server` | 470 | 0 | needs credentials（未测） | 握手前退出：`Error: Environment variable AF_HOSTNAME is required` |
| `@aiondadotcom/mcp-ssh` | 470 | 7 | **finding (medium)** | 未知工具名（`mcpsmelt_tool_that_does_not_exist`）的 `tools/call` 返回了**成功**结果、文本 `{"error":"Unknown tool: …"}`——没有 `isError`、也不是 JSON-RPC `-32602`；仓库 aiondadotcom/mcp-ssh——见 `findings/aiondadotcom__mcp-ssh.check.json` |
| `@felores/airtable-mcp-server` | 469 | 0 | needs credentials（未测） | 握手前退出：`AIRTABLE_API_KEY environment variable is required` |
| `@regle/mcp-server` | 462 | 11 | **finding (low)** | 全部 **11 个工具**描述都是**空的**——`regle-list-documentation`、`regle-get-documentation`、`regle-search-documentation`……模型只能看到参数 schema；仓库 victorgarciaesgi/regle——见 `findings/regle__mcp-server.check.json` |
| `frontrun-mcp-server` | 452 | 51 | clean（已探测） |  |
| `@seline-analytics/mcp` | 441 | 0 | needs credentials（未测） | 握手前退出：`Missing Seline API key. Pass as arg, set SELINE_API_KEY` |
| `@viberevert/mcp` | 440 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `mcp-server-redmine` | 433 | 0 | needs credentials（未测） | 握手前退出：`Set REDMINE_URL and REDMINE_API_KEY` |
| `@pebbletek/cribl-mcp` | 430 | — | needs credentials（未测） | 复测 2026-12-26：`Required environment variable CRIBL_AUTH_TYPE is not set` |
| `qwksearch-mcp-server` | 420 | — | won't start（未测） | 复测 2026-12-26：Bun 1.3.3 下崩溃（`Cannot find module 'extract-webpage/url-to-content/url-to-content'`）；node 22 下 20 s 内无 initialize |
| `secondbrainos-mcp-server` | 414 | 0 | won't start（未测） | 需要位置参数凭据：`Usage: secondbrainos-mcp USER_ID:USER_SECRET` |
| `@authn8/mcp-server` | 414 | 5 | clean（已探测） |  |
| `osint-mcp-server` | 413 | 37 | clean（已探测） |  |
| `reciteme-accessibility-mcp-server` | 409 | 11 | clean（已探测） |  |
| `node-red-mcp-server` | 839 | 20 | **finding (low)** | 全部 **20 个工具**描述都是**空的**（`server.tool(name, schema, handler)` 三参写法没给描述）——`get-flows`、`update-flows`、`inject`、`search-nodes`……模型只能看到参数 schema；仓库 karavaev-evgeniy/node-red-mcp-server——见 `findings/node-red-mcp-server.check.json` |
| `@companygraph/mcp-server` | 839 | 0 | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@lishenxydlgzs/aws-athena-mcp` | 831 | 0 | needs credentials（未测） | 握手前退出：`Error: OUTPUT_S3_PATH environment variable is required` |
| `@rockhopper-co/mcp-server` | 813 | 0 | needs credentials（未测） | 握手前退出：device-grant 登录失败（`HTTP 503`）/ 需设置 `ROCKHOPPER_TOKEN` |
| `graphlit-mcp-server` | 799 | 71 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 71 个工具（Graphlit MCP Server 1.0.0） |
| `deepl-mcp-server` | 798 | 0 | needs credentials（未测） | 握手前退出：`DEEPL_API_KEY is not set` |
| `@raytio/mcp-server` | 798 | 0 | needs credentials（未测） | 握手前退出：`Missing required configuration: agentUser.username, agentUser.password` |
| `@tirdad/mcp-server` | 762 | — | won't start（未测） | 2026-12-26 复跑（90 秒窗口）：initialize 之前 rc=0 退出，stderr 空 |
| `@robinbowes/unifi-mcp` | 759 | 0 | needs credentials（未测） | 握手前退出：`UNIFI_BASE_URL must be a valid URL; UNIFI_API_KEY is required` |
| `jaeger-mcp-server` | 758 | 4 | clean（已探针） | 设了 JAEGER_URL（指向空处）后可握手，4 工具（0.1.0） |
| `@macroforge/mcp-server` | 749 |  | clean（已探测） |  |
| `propstack-mcp-server` | 736 |  | clean（已探测） |  |
| `@omnisocials/mcp-server` | 735 | 0 | needs credentials（未测） | 握手前退出：`OMNISOCIALS_API_KEY environment variable is required` |
| `linkup-mcp-server` | 730 | 0 | won't start（未测） | 需要参数：`node server.js server.host=localhost server.port=8080` |
| `@get-technology-inc/jamf-docs-mcp-server` | 730 |  | clean（已探测） |  |
| `yazio-mcp` | 723 | 0 | needs credentials（未测） | 握手前退出：`YAZIO_USERNAME and YAZIO_PASSWORD environment variables are required` |
| `@pubnub/mcp` | 718 |  | clean（已探测） |  |
| `@guandata/guanbi-mcp-server` | 704 |  | clean（已探测） |  |
| `@ycadence/mcp` | 700 | 0 | needs credentials（未测） | 握手前退出：要求 `set YCADENCE_URL and YCADENCE_API_KEY` |
| `zubeid-youtube-mcp-server` | 669 | 0 | needs credentials（未测） | 握手前退出：`at least one YouTube API key is required`（`YOUTUBE_API_KEY`） |
| `narrarium-mcp-server` | 664 |  | clean（已探测） |  |
| `@donotdev/mcp-server` | 658 |  | clean（已探测） |  |
| `pg-mcp-server` | 657 | 0 | needs credentials（未测） | 握手前退出：`Configuration validation failed: DATABASE_URL: Required` |
| `mcp-postgres` | 642 | 0 | needs credentials（未测） | 握手前退出：连不上数据库（未设 `DB_HOST` / `DB_USER` / `DB_PASSWORD`） |
| `@relay-org/relay-mcp` | 641 |  | clean（已探测） |  |
| `@yjzf/mcp-server-yjzf` | 639 |  | clean（已探测） |  |
| `@agent-infra/mcp-server-commands` | 635 |  | clean（已探测） |  |
| `@r-huijts/strava-mcp-server` | 631 |  | clean（已探测） |  |
| `plantuml-mcp-server` | 629 |  | clean（已探测） |  |
| `@siemens/ix-mcp-vue` | 628 |  | clean（已探测） |  |
| `@trycompai/mcp-server` | 625 | 491 | clean（已探针） | `start --transport stdio` 可握手，491 工具（CompAi 0.7.25），无需 API key；另一个子命令 `serve` 是 Streamable HTTP，也是传输面审计里守卫最完整的形态：默认只绑 `127.0.0.1:2718`（非回环被拒），回环上有 SDK 的 Host 校验（`Invalid Host` → 403），任何绑定下外来 Origin 都 `403 Origin not allowed`，`--host 0.0.0.0` 后每个请求必须带 `apikey` 头（不带 → 401）且 Origin 守卫仍在，CLI `--apikey` 只借给回环客户端（请求头只查有没有，假 key 由 CompAi API 拒 401）——`findings/trycompai-mcp-server.transport.txt` |
| `@lionchat/mcp-server` | 607 | 0 | needs credentials（未测） | 握手前退出：`Error: LIONCHAT_API_TOKEN is required` |
| `@openmbee/opensysml-mcp` | 605 |  | clean（已探测） |  |
| `@ezmodo/mcp-server` | 594 |  | clean（已探测） |  |
| `@ibm/ibmi-mcp-server` | 593 |  | clean（已探测） |  |
| `mcp-server-sqlite-npx` | 592 | 0 | won't start（未测） | 需要参数：`Usage: mcp-server-sqlite-npx <database-path>` |
| `@deepseek-ai/dsh-cua-mcp` | 305,092 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@pnp/cli-microsoft365-mcp-server` | 2,909 | 4 | clean（已探测） |  |
| `@pandanpc/mcp-server` | 1,867 | 84 | clean（已探测） |  |
| `@hugeicons/mcp-server` | 1,857 | 6 | clean（已探测） |  |
| `@crscreditapi/finstack-mcp-server` | 1,765 | 26 | clean（已探测） |  |
| `@octanejs/mcp-server` | 1,734 | — | won't start（未测） | 复测 2026-12-26：rc=0 退出，stderr 无输出 |
| `@procedures/mcp-dev-tools` | 1,674 | 154 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 154 个工具（serverInfo impl-mcp-dev 1.0.0） |
| `@zeplin/mcp-server` | 1,599 | 4 | clean（已探测） |  |
| `affine-mcp-server` | 1,572 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@clipwright/mcp-server` | 1,561 | — | needs credentials（未测） | 握手前退出：`CLIPWRIGHT_API_KEY env var is required` |
| `hand-mcp` | 1,508 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `@siemens/ix-mcp` | 1,497 | 2 | clean（已探测） |  |
| `@angelogiacco/elevenlabs-mcp-server` | 1,473 | 620 | clean（已探测） |  |
| `@dialpad/dialtone-mcp-server` | 1,457 | 7 | clean（已探测） |  |
| `@floriscornel/teams-mcp` | 1,452 | 31 | clean（已探测） |  |
| `@playcanvas/editor-mcp-server` | 1,449 | 130 | clean（已探测） |  |
| `@sinch/mcp` | 1,433 | 59 | clean（已探测） |  |
| `@karakeep/mcp` | 1,426 | 30 | clean（已探测） |  |
| `finimpulse-mcp-server` | 1,392 | 46 | clean（已探测） |  |
| `@decodo/mcp-server` | 1,387 | — | needs credentials（未测） | 握手前退出：`env DECODO_API_KEY missing` |
| `momen-mcp` | 1,361 | 52 | not a finding（按设计） | `fetch_api_doc` 按传入的 URL 抓取网页/规范文档——抓取传入的 URL 就是它的职责（`net.ssrf_localhost`），与 `@websearch/mcp` 同类——见 `findings/momen-mcp.check.json` |
| `@apono-io/apono-mcp` | 1,303 | — | won't start（未测） | 需要参数：`required flag(s) "agent-type" not set` |
| `supabase-mcp` | 1,270 | — | needs credentials（未测） | 握手前退出：未配 Supabase project URL / key，在 `validateSupabaseUrl` 崩溃 |
| `@agent-infra/mcp-server-browser` | 1,269 | 21 | not a finding（按设计） | 浏览器自动化 server：`browser_navigate` 与 `browser_new_tab` 打开了参数里给的 loopback URL——导航到传入的 URL 就是它的职责（`net.ssrf_localhost`），与 Playwright 类 MCP 同类——见 `findings/agent-infra__mcp-server-browser.check.json` |
| `@alchemy/mcp-server` | 1,253 | 97 | clean（已探测） |  |
| `debreu-mcp` | 1,213 | — | needs credentials（未测） | 握手前退出：`Error: DEBREU_API_KEY environment variable is required` |
| `@didit-protocol/mcp-server` | 1,202 | 233 | clean（已探测） |  |
| `conductor-node-mcp` | 926 | — | needs credentials（未测） | 握手前退出：要求填写 Conductor 控制台里的 API key |
| `@sharpe-terminal/mcp-server` | 921 | 45 | clean（已探测） |  |
| `@rushstack/mcp-server` | 886 | — | won't start（未测） | 需要参数：`Please provide workspace root path as the first argument` |
| `@milaboratories/pl-mcp-server` | 879 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `hyperbrowser-mcp` | 875 | 10 | clean（已探测） |  |
| `@zeroheight/mcp-server` | 871 | — | needs credentials（未测） | 握手前退出：需要浏览器 OAuth 登录（`auth.zeroheight.com/oauth/authorize`） |
| `electron-mcp-server` | 870 | — | won't start（未测） | 启动脚本在 sh 下报错：`Syntax error: "(" unexpected` |
| `@testingbot/mcp-server` | 862 | 71 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 71 个工具（1.5.5） |
| `@greynoise/greynoise-mcp-server` | 852 | — | needs credentials（未测） | 握手前退出：`API_KEY is required. Set it as an environment variable.` |
| `jira-mcp-server` | 1,198 | — | timeout（未测） | 2026-12-26 复跑（90 秒窗口 + 缓存热后 60 秒）：initialize 超时，stderr 空 |
| `@kaneo/mcp` | 1,182 | 41 | clean（已探测） |  |
| `@infomaniak/mcp-server-mail` | 1,178 | — | needs credentials（未测） | 握手前退出：`Please set MAIL_TOKEN environment variable` |
| `@preceptai/mcp-server` | 1,165 | 14 | clean（已探测） |  |
| `fsb-mcp-server` | 1,151 | 72 | clean（已探测） |  |
| `mcp-linear` | 1,146 | — | needs credentials（未测） | 握手前退出：`LINEAR_API_KEY environment variable is required` |
| `@mokoenterprises/mokowindows-mcp` | 1,138 | 82 | not a finding（按设计） | 桌面自动化 server（82 工具，含 `windows_execute` shell）：`windows_file_read` 读了、`windows_file_write` 写了探针沙箱根目录之外的路径（`fs.read_escape`、`fs.write_escape`）——面向整台 Windows 的桌面工具，本就不设目录边界，与 desktop-commander 同类 |
| `@agent-infra/mcp-server-filesystem` | 1,113 | — | won't start（未测） | 需要参数：`Usage: mcp-server-filesystem --allowed-directories <allowed-directories>` |
| `@tacitai/mcp-server` | 1,097 | 1 | clean（已探测） |  |
| `mcp-devices` | 1,093 | 15 | clean（已探测） |  |
| `@withpica/mcp-server` | 1,091 | 3 | clean（已探测） |  |
| `openrouter-mcp` | 1,082 | — | needs credentials（未测） | 握手前退出：`OPENROUTER_API_KEY environment variable is required` |
| `@coaspe/sap-abap-mcp` | 1,080 | 5 | clean（已探测） |  |
| `@air/mcp` | 1,077 | — | needs credentials（未测） | 握手前退出：`AIR_API_KEY environment variable is required` |
| `imap-mcp-server` | 1,073 | 40 | clean（已探测） |  |
| `@firfi/huly-mcp` | 1,066 | — | needs credentials（未测） | 握手前退出：`ConfigError: SchemaError(Expected string at ["HULY_URL"])` |
| `@open-wa/mcp` | 1,053 | — | won't start（未测） | 安装后无可执行入口——`npm error could not determine executable to run` |
| `shadcn-ui-mcp-server` | 1,046 | 4 | clean（已探测） |  |
| `@dynatrace-oss/dynatrace-managed-mcp-server` | 1,029 | — | won't start（未测） | 复测 2026-12-26：裸 stdio 启动 rc=1，stderr 无输出；`--help` 打印用法（1.0.0，npm 最新 2.0.0） |
| `appium-mcp-server` | 993 | — | timeout（未测） | 40 s 内无输出；initialize 超时 |
| `@ffschrattenecker/tm1-mcp-server` | 990 | 56 | clean（已探测） |  |
| `zd-mcp-server` | 982 | — | needs credentials（未测） | 握手前退出：`Missing required environment variables: ZENDESK_EMAIL, ZENDESK_TOKEN, ZENDESK_SUBDOMAIN` |
| `planko-mcp-server` | 980 | — | needs credentials（未测） | 握手前退出：`Fatal: PLANKO_API_KEY environment variable is required.` |
| `microsandbox-mcp` | 975 | 70 | clean（已探测） |  |
| `arca-mcp` | 970 | — | needs credentials（未测） | 握手前退出：`ARCA_API_KEY environment variable is required` |
| `@yoda.digital/gitlab-mcp-server` | 968 | — | needs credentials（未测） | 握手前退出：`GITLAB_PERSONAL_ACCESS_TOKEN environment variable is not set` |
| `@master/css-mcp` | 968 | — | won't start（未测） | 导入即崩：`dist/manifest-query.js` 里 `SyntaxError: Unexpected identifier 'tooling'`（`using` 语法 Node 22 解析不了） |
| `@websearch/mcp` | 967 | 3 | not a finding（按设计） | 网页搜索/抓取 server：`web_fetch` 抓取了参数里给的 loopback URL——抓取传入的页面 URL 就是它的职责（`net.ssrf_localhost`），与 markitdown-mcp 同类 |
| `mikromcp` | 966 | 140 | clean（已探测） |  |
| `godot-mcp-server` | 964 | 71 | clean（已探测） |  |
| `fileditor-mcp` | 962 | 7 | clean（已探测） |  |
| `@isnow890/naver-search-mcp` | 961 | — | needs credentials（未测） | 握手前退出：要求 `NAVER_CLIENT_ID` / `NAVER_CLIENT_SECRET` |
| `@americancloud/mcp` | 957 | — | needs credentials（未测） | 握手前退出：`Missing credential. Set AMERICANCLOUD_API_TOKEN …` |
| `code-review-mcp-server` | 952 | 7 | clean（已探测） |  |
| `wikipedia-mcp` | 949 | 2 | **finding (low)** | 两个工具（`search`、`readArticle`）描述都是**空的**——模型无从选择；仓库 timjuenemann/wikipedia-mcp——见 `findings/wikipedia-mcp.check.json` |
| `dingtalk-mcp` | 949 | — | needs credentials（未测） | 握手前退出：打印 `.env` 示例，要求 `DINGTALK_Client_ID` / `DINGTALK_Client_Secret` |
| `@ai-dossier/mcp-server` | 8,557 | 10 | clean（已探） | |
| `@aibtc/mcp-server` | 2,880 | 306 | clean（已探） | |
| `@siemens/ix-mcp-angular` | 2,246 | 2 | clean（已探） | |
| `hourei-mcp-server` | 2,025 | 3 | clean（已探） | |
| `targetprocess-mcp-server` | 1,967 | 87 | clean（已探） | |
| `illustrator-mcp-server` | 1,859 | 68 | clean（已探） | |
| `square-mcp-server` | 1,741 | 3 | clean（已探） | |
| `mcp-mailtrap` | 1,713 | 134 | clean（已探） | |
| `bugsnag-mcp-server` | 1,550 | 11 | clean（已探） | |
| `open-meteo-mcp-server` | 1,400 | 17 | clean（已探） | |
| `@makeplane/plane-mcp-server` | 1,132 | 47 | clean（已探） | |
| `@taskade/mcp-server` | 1,016 | 73 | clean（已探） | |
| `@lonyi/lloom-mcp` | 3,945 | 14 | clean（已探） | 带点号的工具名按 MCP 规范复核（规范允许点号）；已修正探针误报 |
| `terraform-mcp-server` | 1,382 | 10 | **finding (medium)** | 对不在 `tools/list` 里的工具名发 `tools/call`，返回普通 JSON-RPC **result**（无 `isError`），文本为 `{"status":"error","error":"Unknown tool: …"}`，而非 `-32602` —— 与 asana#69 同类 —— 见 `findings/terraform-mcp-server.check.json` |
| `@rsdoctor/mcp-server` | 6,406 | 15 | **finding (low)** | 工具 `get_duplicate_packages` 描述为空 —— 见 `findings/rsdoctor__mcp-server.check.json` |
| `@mozilla/firefox-devtools-mcp` | 4,078 | 37 | not a finding（按设计） | 浏览器自动化 server：`new_page` / `navigate_page` 抓取了参数里给的 loopback URL —— 正是它的职责（`net.ssrf_localhost`）；无 transport finding |
| `@scavio/mcp-server` | 9,950 | — | needs credentials（未测） | 握手前退出：`SCAVIO_API_KEY is required for stdio transport` |
| `@bli-cockpit/memory-mcp` | 7,099 | — | needs credentials（未测） | 握手前退出：`session_file_missing: This machine is not paired with Tower. Run cockpit login once` |
| `@mailgun/mcp-server` | 5,694 | — | needs credentials（未测） | 握手前退出：`MAILGUN_API_KEY environment variable is required` |
| `@agentmesh-md/mcp-server` | 2,928 | — | needs credentials（未测） | 握手前退出：`missing required environment variable AGENTMESH_API_KEY` |
| `@line/line-bot-mcp-server` | 1,578 | — | needs credentials（未测） | 握手前退出：握手前要求 `CHANNEL_ACCESS_TOKEN` |
| `unsplash-mcp-server` | 1,506 | — | needs credentials（未测） | 握手前退出：`FATAL: UNSPLASH_ACCESS_KEY environment variable is not set` |
| `vercel-mcp` | 1,326 | — | needs credentials（未测） | 握手前退出：`Missing Vercel API key` |
| `@onozaty/redmine-mcp-server` | 1,248 | — | needs credentials（未测） | 握手前退出：`REDMINE_URL environment variable is not set` |
| `@infisical/mcp` | 1,157 | — | needs credentials（未测） | 握手前退出：`INFISICAL_UNIVERSAL_AUTH_CLIENT_ID or …_CLIENT_SECRET is not set` |
| `crypto-wallet-mcp` | 2,777 | — | won't start（未测） | 安装后无可执行入口 —— `npm error could not determine executable to run` |
| `iobroker.mcp` | 1,628 | — | won't start（未测） | 安装后无可执行入口 —— `npm error could not determine executable to run` |
| `mcp-qwen-cli` | 12,836 | 3 | clean（已探针） | 2026-12-26 复跑（90 秒窗口）：stdio → 3 个工具（mcp-qwen-cli 0.4.0） |
| `@henkey/postgres-mcp-server` | 3,614 | 18 | clean（已探针） | 复测 2026-12-26：无需 Postgres URL 即握手成功 —— 18 工具（postgresql-mcp-server 2.0.0） |
| `@ankimcp/anki-mcp-server` | 2,731 | — | timeout（未测） | 2026-12-26 复跑（90 秒窗口）：仍无 initialize，stderr 为空 |
| `@hasna/mementos` | 59,463 | 23 | **finding (low)** | *0.17.11：`mementos-mcp` 默认在 `127.0.0.1:8867` 开 Streamable HTTP（仅 `--stdio` 走 stdio；无凭据且未设 `HASNA_MEMENTOS_LOCAL=1` 时 fail-closed），无入站鉴权也不校验 Host/Origin：`Host: evil.example` 同样 200 完成 `initialize`，匿名 `memory_save`/`memory_list` 可读写本地 SQLite，core 档 23 工具；本地模式自动拉起 `mementos-serve` 监听 `127.0.0.1:19428`，其 `GET /api/memories` 任意 Host 匿名可读，写请求无 key 401、外来 Host 403，CORS 白名单只有 `http://localhost:19428`；设 `MEMENTOS_HOST=0.0.0.0` 无警告绑定所有网卡并对局域网匿名可读；DNS rebinding 前置条件；包内仓库 github.com/hasna/apps 已 404，拟邮件维护者（项目邮箱发信被临时封禁） — 见 `findings/mementos-mcp.transport.txt`* |
| `@agimon-ai/po-mcp-proxy` | 14,714 | 2 | **finding (low)** | *0.0.1-alpha.307：`mcp-serve -t http` 绑 `localhost`（127.0.0.1），以现代 2026-07-28 协议提供 `/mcp`，无客户端鉴权、不校验 Host/Origin（`Host: evil.example` 与外来 `Origin` 同样 200 完成 `server/discover`；匿名 `tools/call use_tool` 成功执行被代理的下游 echo 工具；meta 模式 2 工具；2025 版 `initialize` 被 400 拒绝；`/admin/shutdown` 无 token 401）；`--host 0.0.0.0` 无警告绑定所有网卡，局域网 IP 匿名 `server/discover` 与 `tools/call` 均成功；HTTP 为显式 opt-in（默认 stdio）；DNS rebinding 前置条件；仓库 github.com/AgiFlow/po 已 404，拟邮件维护者（项目邮箱发信被临时封禁） — 见 `findings/po-mcp-proxy.transport.txt`* |
| `@fangjunjie/ssh-mcp-server` | 7,921 | 10 | clean（已探针） | 2.0.2：默认 stdio；显式 `--mcp-transport http` 只绑 `127.0.0.1:3000`，`Host` 必须是单一允许值（外来 → 403 Invalid Host）、`Origin` 只认同源（外来 → 403 Invalid Origin）；默认无 bearer token 但启动打警告，设 `--http-token` 后无 Bearer → 401；`--http-host 0.0.0.0` 打醒目警告且仍拒外来 Host |
| `@roarkanalytics/sdk-mcp` | 8,476 | 2 | **finding (low)** | *7.0.0：默认 stdio；不带 OAuth 的显式 `--transport http` 调 `app.listen(port)` → 绑 `*:3000`（`ss` 见 `*:8855`），无 `--host` 选项、启动无警告；无 `Authorization` 也可 `initialize`/`tools/list` 200（2 工具：`execute`、`search_docs`），`Host: evil.example` → 200，`cors({origin:true})` 反射任意 `Origin`（`Access-Control-Allow-Origin: http://evil.example`）；环境变量设了 `ROARK_API_BEARER_TOKEN` 时 SDK 会把它用于匿名调用方（局域网 `search_docs` 返回了结果；`execute` 通过 client 初始化，仅停在缺 Deno）；OAuth 模式（`--oauth-issuer` + `--oauth-resource-base-url`）无 Bearer → 401 Missing bearer token + WWW-Authenticate；已提 issue roarkhq/mcp-roark-analytics#587 — 见 `findings/roark-sdk-mcp.transport.txt`* |
| `creem` | 72,876 | 97 | **finding (low)** | *2.7.0：默认 stdio；显式 `mcp start --transport sse` 绑 `127.0.0.1:2718`（`--port` 默认 2718，无 `--host`）并启用 `localhostHostValidation()`（`Host: evil.example` → 403 Invalid Host，`Host: localhost.:8861` → 403）；不认证客户端、无 CORS 头（`GET /sse` 带 `Origin: http://evil.example` → 200 照发 SSE endpoint；`OPTIONS /message` → 200 `Allow: POST` 无 `Access-Control-*`）；没有活跃 SSE 会话时一个匿名 `POST /message` 就是未捕获 rejection → 进程退出（`Error: Server transport not initialized`；SSE 客户端断开后为 `Error: SSE connection not established`），`Content-Type: text/plain` 即可（跨域浏览器 no-cors POST 的形状）；有会话时 `initialize` → 202（`Creem` 2.7.0，2025-03-26），`tools/list` → 97 个工具，错误 session `{}` → 400；SECURITY.md 禁止公开 issue → 私下报告已起草未发（邮箱不可用）——见 `findings/creem.transport.txt`* |
| `@hostinger/mcp` | 375,861 | 7 | **finding (low)** | *13.2.0：默认 stdio；显式 `--http`（环境里没有 `HOSTINGER_API_TOKEN` 就拒绝启动）在 `127.0.0.1:8100` 开一个 Streamable HTTP 监听（`--host` 默认 127.0.0.1，`--port` 默认 8100），无入站鉴权、不校验 Host/Origin：带 `Host: evil.example` 与 `Origin: http://evil.example` 的 `initialize` → 200 + `mcp-session-id`，所有响应带 `Access-Control-Allow-Origin: *`，任意 Origin 的 `OPTIONS /` → 204；7 个 meta 工具（`search`、`execute-read`、`execute-write`、`execute-destructive`、`multi-execute-*`）背后是 616 个 Hostinger API operation；匿名 `tools/call search` 返回编目结果，`execute-read vps_virtual-machines_list` 让服务端用进程 env token 真去调了 Hostinger API（假 token 才回上游 401）；全局只建一个共享 transport → 第一个 `initialize` 拿走会话，之后全是 400 Server already initialized；`--host 0.0.0.0` 无警告绑所有网卡且非回环网卡地址可 `initialize`；README 直接给了 `--http --host 0.0.0.0 --port 8150` 例子；已提 issue hostinger/mcp#87 —— 见 `findings/hostinger-mcp.transport.txt`* |
| `agent-device` | 1,733,339 | 65 | clean（已探针） | *0.22.20：`agent-device mcp` 只走 stdio（65 个工具，serverInfo agent-device 0.22.20），不监听端口；显式 `agent-device proxy` 会启动或复用一个本地 HTTP daemon（`127.0.0.1:<临时端口>`）并绑 `127.0.0.1:8891`（`--host` 默认 127.0.0.1，`--port` 默认 0）：`/rpc`、`/upload*`、`/artifacts` 不带启动时打印的 64 位十六进制 bearer token → `401 Invalid proxy token`（token 不接受放 URL 查询串；`x-agent-device-token` 头也可）；被拉起的 daemon（127.0.0.1:40913）的 `/rpc`、`/upload`、`/artifacts` 不带 0600 权限 `daemon.json` 里的 48 位十六进制 token → `401 Invalid token`；两者 `/health` 免鉴权（文档写明；透露版本、instanceId、hostArch、能力列表）；无 CORS 头（`OPTIONS` → 404）；`Host`/`Origin` 仅在 token 有效时才被接受（即不校验）；`--host 0.0.0.0` 绑所有网卡无警告（token 走明文 HTTP）；说明见 `NOTES/agent-device-proxy-token-gated.zh-CN.md` |
| `@aashari/mcp-server-atlassian-bitbucket` | 15,987 | 6 | clean（已探针） | *3.1.1：默认 stdio；显式 `TRANSPORT_MODE=http`（只有 `PORT` 可配，默认 3000；`const HOST = '127.0.0.1'` 写死，无 host 选项或环境变量）绑 `127.0.0.1:8871`，并启用 Origin 白名单（localhost/127.0.0.1/[::1]，任意端口）→ 外来 `Origin`、`Origin: null` 和 `localhost.evil.com` 这类前缀仿冒在 `initialize`、`tools/list` 和 `OPTIONS` 预检上都得 403 `Invalid origin for MCP server`；无入站凭据（乱填的 `Authorization` 被忽略；工具用进程环境里的 Atlassian token：匿名 `bb_get /user` 真打到 `api.bitbucket.org`，假 token 得 401）；`Host` 不校验（外来 Host 且无 Origin → 200）；CORS 只反射过了闸的回环 Origin；6 个工具（bb_get/post/put/patch/delete/clone）；1 MB 请求体 → 413；会话 TTL 30 分钟；见 `NOTES/bitbucket-mcp-origin-guarded.md` |
| `cls-mcp-server` | 1,845 | 20 | not a finding (by design) | *1.4.2（修复 Tencent/cls-mcp-server#29；PR #31 于 2026-12-29 合并、2026-12-29T03:42Z 发版）：默认 stdio（不开任何端口）；`TRANSPORT=http` / `TRANSPORT=sse` 仍走 `app.listen(port)` 无 host → 实测 `ss` `*:7351` / `*:7353`（文档写明的远端部署设计；无 `HOST` 环境变量）；`MCP_AUTH_TOKEN` 可选（不设 → 一行警告，随后匿名 `initialize`/`tools/list` 200，20 个工具，用 env `TENCENTCLOUD_SECRET_ID`/`SECRET_KEY`）；可选 `MCP_ALLOWED_ORIGINS`（默认关）→ `Origin` 不在白名单 / `null` → 403 JSON-RPC 信封，先于 token 鉴权（`https://evil.example`、`http://localhost:5173`、`null` → 403；在白名单 → 无 token 401 / 带 token 200；不带 Origin → 401 / 200；`/health` 始终 200；`/mcp`、`OPTIONS` 预检、SSE `/sse` 均 403）；4.3 MB 请求体 → 413 JSON `-32600` `Request body too large.`，畸形 JSON → 400 `-32700`（无栈无安装路径；1.4.1 是 HTML+栈）；`Host` 仍不校验（README：网关负责）；设了 token → 除 `/health` 外 401 + `WWW-Authenticate: Bearer realm="cls-mcp-server"` —— 见 `findings/cls-mcp-server.transport.txt`* |
| `arc-1` | 4,966 | 9 | clean (probed) | *1.13.2：SAP ABAP MCP 服务 + CLI（MIT，仓库 `arc-mcp/arc-1`，303 star；4 个 bin；安装 192 包/101M）；默认 `SAP_TRANSPORT=stdio` 不开端口；`SAP_TRANSPORT=http-streamable` 在未配置 `ARC1_API_KEYS`（按 profile 分权 bearer）、`SAP_OIDC_ISSUER`/`SAP_OIDC_AUDIENCE` 或 `SAP_XSUAA_AUTH=true` 时**拒绝启动**（抛错：`HTTP transport requires ARC-1 authentication ... For local/dev-only unauthenticated HTTP, set ARC1_ALLOW_HTTP_NO_AUTH=true explicitly.`）；唯一能开无鉴权监听的只有显式 `ARC1_ALLOW_HTTP_NO_AUTH=true`（日志打 `"auth":"NONE (open)"`，默认仍绑 `0.0.0.0:8862`）；带假 viewer key：`ss` `LISTEN 0.0.0.0:8861`（默认 `0.0.0.0:8080`，可用 `--http-addr 127.0.0.1:PORT` 收窄），`/health` 带 helmet 头，`/mcp` 限流 600/分/IP（实测 `RateLimit` 头），无 key/错 key → `/mcp`（含 OPTIONS）401 + `WWW-Authenticate: Bearer error="invalid_token"`，`GET /mcp` 401，`GET /` 404；正确 key → `initialize` 200 SSE（`serverInfo arc-1 1.13.2`，协议 2025-03-26）+ `tools/list` 9 个工具（`SAPRead`、`SAPSearch`、`SAPNavigate`、`SAPLint`、`SAPDiagnose`、`SAPContext`、`SAPManage`、`SAPTransport`、`SAPGit`）；`Origin: http://evil.example` / `Host: evil.example` → 200，不 403 也没有 `Access-Control-Allow-Origin`（CORS 默认关；`ARC1_ALLOWED_ORIGINS` 显式开才精确匹配）；默认请求体上限 4 MB；不提 issue（clean）——见 `findings/arc-1.transport.txt`* |
| `@linqapp/sdk-mcp` | 8,790 | 2 | **finding (medium)** | *0.94.0：Linq API V3 官方 MCP server（Stainless 生成，Apache-2.0，仓库 `linq-team/linq-node` 的 `packages/mcp-server`，4 star）；默认 stdio；显式 `--transport http` 调 `app.listen(port)` 不传 host → `ss` `*:8861` / `*:8862` / `*:8863` / `*:8864`（默认端口 3000，无 `--host` 选项，只有 `--socket` 备选）；**没有任何入站鉴权**：不带 `Authorization` 的匿名 `POST /` `initialize` / `tools/list` 200 SSE（2 个工具：`execute`、`search_docs`；README 里的 Bearer 头是调用方自己的上游 Linq key，`parseClientAuthHeaders(req, false)`）；只要 env 有 `LINQ_API_V3_API_KEY`（或 `linq login` 写下的 `~/.linq/config.json`，启动时读入 env），匿名 `tools/call execute` 即可执行且 `client.apiKey` 就是服务端的 key（`dummy-linq-k`）；Deno worker 以裸 `--allow-net` + `--allow-env` + `process.env` 启动，调用方代码能 `Deno.env.get("LINQ_API_V3_API_KEY")`、能 `await fetch('http://127.0.0.1:8862/health')` → `STATUS:200 BODY:OK`（README 称沙箱无网络）；`x-stainless-mcp-client-envs` 把 worker env 盖过服务端的（`val:injected-b`），`x-stainless-mcp-client-permissions: {"blocked_methods":[]}` 清掉运维设的 `--code-blocked-methods chats.create`（不带该头被拦，带则执行）；带 `Authorization: Bearer` 时按调用方 key 走；`Host: evil.example` / `Origin: http://evil.example` → 200 不 403、无 `Access-Control-Allow-Origin`；`OPTIONS /` → 200 `DELETE, GET, HEAD, POST`；`GET /health` 200 `OK`；`GET`/`DELETE /` 405；包 0.94.0 的 `serverInfo` 报 `0.93.0`；SECURITY.md 要求私下报告 security@stainless.com，已起草未公开提 issue —— 见 `findings/linq-sdk-mcp.transport.txt`* |
| `@olaservo/forge-mcp-server` | 4,230 | 28 | clean (probed) | *0.7.0：Forge（Card-Forge）MCP 座位服务（MIT，仓库 `olaservo/forge-mcp-server`，1 star，node >=24；93 个文件；无 SECURITY.md）；默认 stdio 不开端口；`forge-mcp-server http`（别名 `streamableHttp`）或 stdio 模式下设 `FORGE_MCP_PORT`（默认 3080）绑 `127.0.0.1:<port>`（`FORGE_MCP_HOST` 默认 `127.0.0.1`，无 `--host`/`--port` 参数），并在路由与鉴权**之前**跑 `hostHeaderValidation([host, "localhost", "127.0.0.1", ...FORGE_MCP_ALLOWED_HOSTS])`：`Host: evil.example`、`Host: evil.example:8865`、`Host: 127.0.0.1.evil.example:8865`、`Host: 127.0.0.1@evil.example`、`Host: [::1]:8865` → 403 `Invalid Host`；`Host: localhost:8865` / `Host: 127.0.0.1` → 200；无令牌 → 匿名 `initialize` 200 SSE（`serverInfo forge-mcp-server 0.7.0`）+ `tools/list` 28 个工具（`forge_status`、`forge_connect`、`forge_host`、`forge_game_act` 等），日志 `(no authentication)`；`FORGE_MCP_TOKEN` → 每个 `/mcp` 请求（含 `OPTIONS` 与 `GET`/`DELETE`）无令牌或错令牌（`Bearer nope`、长度不对、只带 `x-forge-principal`）均 401 + `WWW-Authenticate: Bearer`，带 `Bearer <token>` 200 SSE（scheme 大小写不敏感，sha256 + timingSafeEqual），正确令牌 + `Host: evil.example` → 403；`Origin: http://evil.example`/`null` → 200 但无 Access-Control-Allow-Origin，`OPTIONS` → 405 `Allow: POST`（无令牌时 401），`text/plain`/表单/无 Content-Type → 415 `Content-Type must be application/json`（无免预检跨站 POST），`GET /` → 404 `forge-mcp-server: POST /mcp`，`POST /mcp/../mcp` 与 `/mcpXYZ` → 404；`FORGE_MCP_HOST=0.0.0.0` → `ss` `0.0.0.0:8867`/`0.0.0.0:8868` 但外来 `Host` 仍 403；README Security 段写明无令牌回环默认并警告 `FORGE_MCP_HOST`；兼容备注：`Origin` 不做白名单（无 ACAO）、`Host: [::1]:port` 403、请求 2026-07-28 回 2025-11-25；Windows `launcher/page.ps1` 的 HttpListener 是回环 + 随机 32 位十六进制路径令牌（只读）；未测：Forge/bridge 工具、`forge_host`、helper/copilot 传输、webhook —— 见 `findings/forge-mcp-server.transport.txt`* |
| `@2kw/ai-mcp-server` | 7,432 | 210 | clean (probed) | *8.10.2：2kw.ai 的 MCP server（npm；许可证 "SEE LICENSE IN LICENSE"；主页 `2kw.ai`，**无 `repository` 字段**；4 个文件、tgz 60,968 字节；`engines.node >=18.20.8`；bin `2kw-mcp`、`backbone-mcp`；`tools/list` 210 个工具，npm 描述写 199）；默认 stdio 不开端口（pid 无监听套接字）；显式 `MCP_TRANSPORT=http`（`MCP_HTTP_PORT` 默认 3100）走 `http.createServer(...).listen(port, host)`，`host = MCP_HTTP_HOST \|\| "127.0.0.1"` → `ss` `127.0.0.1:8871`；`MCP_HTTP_HOST=0.0.0.0` 且**不设** `MCP_HTTP_TOKEN` → 进程退出 rc 1（`MCP_HTTP_HOST=0.0.0.0 is not a loopback address: set MCP_HTTP_TOKEN so every /mcp request needs a bearer token`），无监听；无令牌时每个 `/mcp` 请求的 `Host` 必须恰为 `localhost`、`127.0.0.1` 或 `[::1]` 加绑定端口（`Host: localhost:8871`、`Host: [::1]:8871` → 200 SSE；`Host: evil.example`、`evil.example:8871`、`localhost`（无端口）、`127.0.0.1:9999`、`127.0.0.1.evil.example:8871`、`127.0.0.1@evil.example:8871` → 403 `Forbidden`），带 `Origin` 则必须是回环 http(s) 源（`Origin: http://evil.example`、`null` → 403；`http://localhost:8871`、`https://127.0.0.1` → 200）；匿名 `initialize` 200 SSE（2025-06-18 / 2024-11-05 原样回）、`tools/list` 210 个工具（`2kw_chat`、`2kw_create_response`、…、`2kw_get_api_docs`）；设 `MCP_HTTP_TOKEN` → 每个 `/mcp` 请求（含 `GET`/`DELETE`/`OPTIONS`）没有精确的 `Authorization: Bearer <token>` 都 401 + `WWW-Authenticate: Bearer`（sha256 + `timingSafeEqual`；小写 `bearer` → 401；`?token=` → 401；正确令牌 → 200 SSE）；令牌模式不校验 Host/Origin（正确令牌 + `Host: evil.example` → 200），且 `MCP_HTTP_HOST=0.0.0.0` + 令牌时 `ss` `0.0.0.0:8874`、无令牌 401；无 CORS 头（外来 Origin 的 `OPTIONS` → 403，回环 Origin → 405 `Allow: POST`）、`text/plain`/表单/无 Content-Type → 415、`Accept: */*` → 406；`GET /` → 404、`/mcpXYZ` → 404、`/mcp/` → 404、`/mcp?x=1` → 200；无鉴权 `/health` 对 GET 与 POST 都 200 `{"status":"ok"}`；未测：210 个工具本身（用调用方 `AI_2KW_API_KEY` 打 `api.2kw.ai`）、旧版 `BACKBONE_*` 环境变量名 —— 见 `findings/2kw-ai-mcp-server.transport.txt`* |
| `@phren/cli` | 7,133 | 68 | clean (probed) | *0.4.17：`alaarab/phren` 知识层（npm；MIT；1,476 个文件、tgz 6.68 MB；`engines.node >=22.19.0`；bin `phren`；`dist/` 里只有 `StdioServerTransport`，Streamable/SSE HTTP 传输 0 命中）；`phren <phrenPath>` / `phren mcp` 纯 stdio——该 pid 的 `ss -ltnpH` 与 `ss -tanpH` 均为 **0 监听、0 TCP 套接字**；`initialize` 原样回 2025-06-18，默认 `core` profile 下 `tools/list` 9 个工具（按客户端名：`claude-code`/`codex` → 4 个 lean，`cursor`/未知 → 9 个；`PHREN_MCP_PROFILE=full` → 68，`=small` → 2；npm 描述称 81）；未知工具 → `isError:true` `-32602`；可选 `phren web-ui` 只绑 `127.0.0.1`，无每轮 `?_auth=<uuid>` 令牌一律 401（带上 200，带 nonce CSP）；手机桥走 UNIX 套接字，局域网 `pair` 服务是独立的配对码+电脑端确认流程；见 NOTES/phren-cli-stdio-only-web-ui-token.zh-CN.md；`SECURITY.md` 要求私下上报（clean，未发） |
| `@pinepaper.studio/mcp-server` | 2,762 | 185 | clean (probed) | *1.7.15：PinePaper Studio 的 CLI + MCP server（npm；MIT；仓库 `pinepaper/mcp-server`，9 star；1,463 个文件、tgz 3.43 MB、零依赖、node >=22.13.0；bin `pinepaper-mcp`；`dist/` 只有包自带的 `StdioServerTransport`，Streamable/SSE HTTP 传输以及 `--transport`/`--http`/`--port` 均 0 命中）；`pinepaper-mcp`（默认）纯 stdio——该 pid 的 `ss -ltnpH`/`-tanpH`/`-lunpH` 均为 **0 监听、0 TCP、0 UDP**；`initialize` 原样回 2025-06-18，`serverInfo` `pinepaper-mcp` `1.7.15+fc542af`；默认 `draw` 工具包 `tools/list` 5 个（`PINEPAPER_TOOLKIT=full` → 185，`minimal` → 20，`core` → 53；CLI 文案称 189）；未知工具 → 正常返回 `UNKNOWN_TOOL`；包内所有 HTTP 服务都是写死回环临时端口 `listen(0, '127.0.0.1')` 的辅助服务（绘图编辑器：24 字节密钥路径 + Host/Origin 校验；固定 IP 浏览器代理：逐目标 `checkUrl()`）；无局域网配对；见 NOTES/pinepaper-mcp-server-stdio-only-loopback-helpers.zh-CN.md；`SECURITY.md` 只接受 GitHub private vulnerability reporting（clean，未发） |
| `@automattic/mcp-wordpress-remote` | 16,768 | — | clean (probed) | *0.5.6：Automattic 的 WordPress MCP 端点 stdio↔HTTP 透传代理（npm；MIT；仓库 `Automattic/mcp-wordpress-remote`，191 star、8 个 open issue、2026-12-26 有推送；2026-12-02 发布；单个打包 `dist/proxy.js`，解包 6.3 MB，10 个运行时依赖；bin `mcp-wordpress-remote`；node >=18）；MCP 纯 stdio——本地 `StdioServerTransport` + 远程 `StreamableHTTPClientTransport`；自写代码里唯一的 `.listen(` 是 OAuth 回调服务（`app.listen(port, OAUTH_HOST)`），默认 `OAUTH_HOST=127.0.0.1`、临时端口、只在一次授权尝试期间存在：默认运行 `node dist/proxy.js` → 该 pid **0 监听、0 TCP、0 UDP**；配假授权服务器 + `OAUTH_ENABLED=true` 时，`initialize` 触发 401 → 发现 → `POST /register` → 出现监听 `127.0.0.1:45273`（临时端口）；`GET /oauth/health` 用 `Host: evil.example` → 403，用 `Host: localhost` → 403，用自身 Host → 200；`POST /oauth/callback` 外来 Origin → 403；错 `state`（带或不带 Origin）→ 400 `Invalid callback state`；`POST /oauth/tokens`（仅隐式流程）→ 404；流程结束服务即停。* |
| `@infimind/image-mcp-cli` | 51,555 | 17 | clean (probed) | *1.0.9：`infimind` 的 Ecommerce Generator MCP CLI（npm；MIT；**无 `repository` 字段**；103,079 B / 26 文件；唯一运行时依赖 `dotenv`；bin `ecommerce-mcp` → `dist/cli.js`）；纯 stdio——手写按行 JSON-RPC，挂在 `readline(process.stdin)`（不是 MCP SDK），`.listen(`/`createServer` 0 命中；不给 `MCP_TOKEN` 拒启（rc 1）；给令牌 + 假 API：该 pid **0 监听、0 TCP、0 UDP**；`initialize` → `ecommerce-generator-mcp` 1.0.9（协议 2025-06-18），`tools/list` 17 个工具，期间一次出站 `POST ${API_URL}/api/mcp/verify`（`{token}` 放 JSON body）；`tools/call get_user_credits` → `POST /api/mcp/credits` → 404 → `-32603`；关 stdin → rc 0 —— 见 `findings/infimind-image-mcp-cli.transport.txt`* |
| `hlims-mcp` | 18,610 | — | clean (probed) | *1.0.0：HLIMS（硬件中心实验室信息管理系统）远程 HLIMS MCP 端点的 stdio 代理（npm；MIT；**无 `repository` 字段**；5,002 B / 3 文件，`src/index.js` 93 行；唯一依赖 `@modelcontextprotocol/sdk`；bin `hlims-mcp` → `src/index.js`）；纯 stdio——本地 `Server` + `StdioServerTransport`，远程 `Client` + `StreamableHTTPClientTransport` 连 `HLIMS_MCP_URL`（或 `argv[2]`），`.listen(`/`createServer` 0 命中；不给 URL → rc 1；远端不可达 → rc 1 `fetch failed`；配假 Streamable HTTP 远端：该 pid **0 监听、2 TCP（发往远端的出站客户端连接）、0 UDP**；`initialize` → `hlims-mcp` 1.0.0（协议原样回），远端收到 `initialize`（协议 2025-11-25，客户端 `hlims-mcp-proxy` 1.0.0）+ `notifications/initialized` + SSE `GET /mcp` + `tools/list`，均带 `Authorization: Bearer <HLIMS_MCP_TOKEN>`（可选）；`tools/list` 原样转发；关 stdin → rc 0 —— 见 `findings/hlims-mcp.transport.txt`* |
| `romdevtools` | 3,470 | 38 | **finding (medium)** | *0.182.0：复古游戏开发 MCP + HTTP 服务（`monteslu/romdev` 单体仓库，63 star、0 个 open issue、无 SECURITY.md；1,791 文件 / 40.6 MB；bin `romdev-mcp` → `src/mcp/server.js`；node >=24；60 个依赖，含 socket.io 4.8.3）；**默认就起服务**（无 stdio 模式）：`node src/mcp/server.js` 同时监听 `127.0.0.1:7331` **和** `[::1]:7331`；Express 路由由 SDK `localhostHostValidation()` 守着——`Host: evil.example:7342` 在 `/healthz`、`/openapi.json`、`/livestream`、`POST /mcp` 上都 403 `Invalid Host`；`POST /mcp` 用回环 Host + `Origin: http://evil.example` → 200 但无 ACAO；**但是**`/livestream` 背后的 Socket.IO 端点挂在原始 `http.Server` 上，配 `cors: {origin:"*"}` 且不校验 Host（`src/observer/server.js` L64–66）：`GET /socket.io/?EIO=4&transport=polling` 带 `Host: evil.example:7342` **加** `Origin: http://evil.example` → **200 `Access-Control-Allow-Origin: *`**（回环 Host + 外来 Origin 或干脆不带 Origin 也一样）；预检 OPTIONS → 204 ACAO `*`；对 sid `POST 40` → 200 `ok`；接着跨源轮询就拿到 `42["replay",{events,activeSessions}]`；一次 MCP `tools/call catalog {"op":"categories"}`（回环 Host）之后，跨源 replay 里就有该 `call` 事件：`tool:"catalog"`、`args:{"op":"categories"}`、`ok:true`、摘要后的 `result` `<6391B str>`，外加 `activeSessions:[sessionKey]`；按 `bus.js` 实时 `event` 还带 `images[].pngBase64`（未捕获）；只有服务端→客户端（无客户端→服务端 `io.on` 处理函数）；issue https://github.com/monteslu/romdev/issues/39 —— 见 `findings/romdevtools.transport.txt`* |
| `@hypothesi/tauri-mcp-server` | 244,072 | 19 | clean (probed) | *0.13.3：Tauri v2 的 MCP 自动化 server（npm；MIT；仓库 `hypothesi/mcp-server-tauri`，348 star、20 个 open issue、2026-12-10 有推送、无 SECURITY.md；60 文件 / 329,388 B；bin `mcp-server-tauri` → `dist/index.js`；7 个运行时依赖，含 ws 8.23.0、@modelcontextprotocol/sdk 1.32.2）；纯 stdio —— 一个 `StdioServerTransport`，`createServer`/`.listen(`/`StreamableHTTP` 命中 0，`ss -ltnpH` 之前 19 / 存活 19 / 之后 19；19 个工具；唯一的 socket 是外连 `ws://localhost:9223` 的 WS 客户端，不带 Origin、Authorization、Cookie；同仓库的 Rust 桥接插件自 0.13.3 起对任何带 Origin 的握手回 403，并按其文档默认绑 0.0.0.0:9223 —— 见 `NOTES/tauri-mcp-server-stdio-only-bridge-origin-guard.zh-CN.md`* |
| `@rollbar/mcp-server` | 7,792 | 17 | clean (probed) | *0.10.0：Rollbar 的 stdio MCP server（npm；MIT；仓库 `rollbar/rollbar-mcp-server`，28 star、5 个 open issue、2026-12-28 有推送、无 SECURITY.md；151 文件 / 585,440 B；bin `rollbar-mcp-server` → `build/index.js`；依赖 @modelcontextprotocol/client 与 /server ^2.4.0、zod、dotenv、undici、rollbar、proper-lockfile）；纯 stdio —— `@modelcontextprotocol/server/stdio` 的 `serveStdio`，`ss -ltnpH` 之前 19 / 存活 19 / 之后 19，该 pid 0 监听 0 TCP；无凭据 → rc 1；给假 `ROLLBAR_USER_ACCESS_TOKEN`：`initialize` → `rollbar` 0.0.1（协议 2025-06-18），`tools/list` 17 个工具；唯一的 `.listen(` 是 `login` 的 OAuth 回调（`server.listen(port, "127.0.0.1")`，按 RFC 8252 §8.3 用 IP 字面量，只服务一次尝试）：只监听 `127.0.0.1:7341`，`GET /callback?code=abc&state=wrong` → 400 固定文案 "Login failed" 页面并 rc 1 "response to a different login request"，随后连接被拒；PKCE S256 + 校验 nonce 的 ID token + `iss`（RFC 9207）；`hosted` 导出是需要宿主传入已校验 authInfo 的 handler 工厂 —— 见 `findings/rollbar-mcp.transport.txt`* |
| `@vantasdk/vanta-mcp-server` | 25,209 | 14 | clean (probed) | *1.2.0：Vanta 合规 MCP server（npm；MIT；仓库 `VantaInc/vanta-mcp-server`，62 star、0 open issue、2026-06-17 后无推送、**已 archived**、SECURITY.md → security@vanta.com；122,800 B / 31 文件；bin `vanta-mcp-server` → `build/index.js`；依赖 `@modelcontextprotocol/sdk` ^1.6.0 + zod）；纯 stdio——只有一个 `StdioServerTransport`，`build/` 里 `createServer`/`.listen(`/`express`/`WebSocket` 0 命中；只出站 HTTPS 到写死的 https://api.vanta.com（启动时 client_credentials 取 token，每次调用带 `Authorization: Bearer` + `x-vanta-is-mcp: true`）；实测：`ss -ltnpH` 跑前 19 / 跑后 19，不设 `VANTA_ENV_FILE` → rc 1，假 `client_id`/`client_secret` → OAuth 401 rc 1（在开 stdio 前就 fail-closed）；定义 45 个工具，写死的启用列表只注册 14 个（跳过 31）；`VANTA_MCP_ENABLED_TOOLS` 会打印但没人读；serverInfo 写 1.1.0 —— 见 `findings/vanta-mcp-server.transport.txt`* |
| `vite-plugin-mcp` | 8,122 | 2 | **finding (medium)** | *0.3.2：把 MCP server 挂在 Vite dev server 上的 Vite 插件（npm；MIT；仓库 `antfu/nuxt-mcp-dev`，915 star，无 SECURITY.md；6 文件，dist 8 KB；peer 依赖 vite >=6）；用 vite 8.4.6 + @modelcontextprotocol/sdk 1.32.3 + node v22.24.0 实测：默认只监听 `127.0.0.1:7341`；`/__mcp/sse` + `POST /__mcp/messages?sessionId=`；单客户端正常（`initialize` -> serverInfo vite 0.3.2，`tools/list` 2 个工具：get-vite-config、get-vite-module-info）；Vite Host 守卫拦外来 Host（403），但 `Origin: http://evil.example` -> 200 text/event-stream 且无 ACAO；`setupRoutes` 让所有 SSE 连接共用一个 `McpServer`，第二个并发 SSE 客户端触发 `await server.connect()` 抛 `Already connected to a transport`（sdk protocol.js:221）成为未处理 rejection -> Node 22 退出，dev server 死掉、端口关闭（复现 3/3）；任意网页两个 EventSource 连本机即可打崩；上游 open PR antfu/nuxt-mcp-dev#48（未合并、0 评论）已描述此缺陷——已留言附独立复现，未重复提 issue —— 见 `findings/vite-plugin-mcp.transport.txt`* |
| `apidog-mcp-server` | 2,371 | — | clean (probed) | *1.0.1：Apidog 的 MCP 客户端（npm；ISC；**无 `repository` 字段**、无 homepage；3 文件 / 1,797,435 B，单文件打包 `lib/index.js` 1,794,734 B；1.0.1 发布于 2026-12-17）；默认 stdio 不开端口；显式 `--sse[=addr]` 起 Express，默认 `host = "127.0.0.1"`、`port = 3001`（`pY()` 解析 `host:port`；`--host`/`MCP_SERVER_HOST` 可覆盖）；每个 `/sse` 和 `/messages` 请求都需令牌，取自 `Authorization: Bearer`、`x-mcp-token` 或 `?token=`，用 `crypto.timingSafeEqual` 比较；未设 `--sse-token`/`MCP_SSE_TOKEN` 时随机生成 64 位十六进制令牌并在启动时打印；实测 `--sse=127.0.0.1:7342` → `ss` `127.0.0.1:7342`；无令牌 / 错 Bearer / 错 `x-mcp-token` / `Host: evil.example` → 401 `{"error":"Unauthorized: a valid SSE token is required."}`；`POST /messages` 无鉴权 → 401；`POST /messages?sessionId=abc` 带 `Origin: http://evil.example` → 401；`GET /sse?token=<generated>` 带 `Origin: http://evil.example` → 200 `text/event-stream`（`event: endpoint` → `/messages?sessionId=<uuid>`），无 ACAO；`--sse=0.0.0.0:7344` → `0.0.0.0:7344` 无警告，令牌仍强制（无令牌 401 / 有令牌 200）；固定 `--sse-token=secret123` → 无令牌 401，`?token=` 或 Bearer 200；`Host`/`Origin` 未校验但无令牌无法访问且无 CORS 头；判 clean (probed)，无仓库可报 |
| `@ardennguyen/zalo-mcp` | 2,612 | — | **finding (low)** | *3.9.0：Zalo 消息 MCP 包装（npm；CC-BY-NC-SA-4.0；仓库 `ardennguyen/zalo-mcp`，活跃；10 文件；bin `zalo-mcp` → `mcp-server.js`，实际启动引擎 `@ardennguyen/zalo-agent-cli` 4.9.0，周下载 3,367，仓库 `ardennguyen/zalo-agent-cli`，无 SECURITY.md）；**仅源码分析，未实机探测**——没有已登录 Zalo 账号时 `mcp start --http 7341` 拒绝启动（`[mcp] Account selection failed: No active account. Please login first.`），端口无监听；引擎 4.9.0 `src/mcp/mcp-http-transport.js`（blob `ff05bcd9…`）：stdio 默认；显式 `--http <port>`（`--host` 默认 `127.0.0.1`；`--host 0.0.0.0` 不拒绝也不警告；只拒绝空的 `--auth ""`）；鉴权可选——`authOn()` 只在有静态 token、具名 API key 或 OAuth 时为真（L95），bearer 中间件是 `if (!authOn()) return next();`（L339），`/mcp` 以 `credential: open` 运行（L436）；第一个中间件设 `Access-Control-Allow-Origin: *`、`Access-Control-Allow-Headers: Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version, X-File-Name`、`Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS`，任何 `OPTIONS` 都回 `204`（L156–183），无 Origin/Host 校验；`toNodeHandler(mcpHandler, {onerror})`（L427）未传 Host/Origin 白名单，`@modelcontextprotocol/server` 2.6.0 的 DNS rebinding 保护默认关闭（`enableDnsRebindingProtection ?? false`）；因此 `--http` 且无 token 时任意网页都可预检 `http://127.0.0.1:<port>/mcp`、调 `tools/list`/`tools/call` 并读回结果，用的是已登录 Zalo 账号；文档把 `mcp start --http 3847` 写成开 HTTP 的常规方式、token 单列（docs/deployment.md 有 Never bind 0.0.0.0 without --auth 警告；docs/configuration.md 分别写了无 token 时任何人可访问与 `Access-Control-Allow-Origin: *`）；issue ardennguyen/zalo-agent-cli#161——见 `findings/zalo-mcp.transport.txt`* |
| `@memlab/mcp-server` | 3,921 | 180 | clean (probed) | *2.522.0：Meta 的 MemLab 堆快照分析 MCP server（npm；MIT；仓库 `meta/memlab` 的 `packages/mcp-server` 目录，活跃；1,021 文件 / 7,894,933 B）；纯 stdio——`bin/memlab-mcp.js` 只 `import '../dist/index.js'`，后者只创建一个 `StdioServerTransport`（L12 导入，L389 `new StdioServerTransport()`），无 HTTP/SSE 传输，不解析 argv/端口/主机；换行 JSON-RPC 实测：`initialize` → `protocolVersion` `2025-11-25`、`serverInfo` `memlab` 2.522.0；`tools/list` → 180 个 `memlab_*` 工具（README 写约 150）；该 pid 无监听（`ss` 基线 19 前后不变）；`memlab_node_server` / `memlab_server_status` 是快照分析与健康检查工具、不开 socket；全包唯一的 `listen()` 是显式启用的 Unix 域套接字 `memlab-cli serve --socket <path>`（必须传路径，不走 TCP）；判 clean (probed)，无缺陷可报 |
| `@effect/ui-devtools` | 120,166 | 16 | clean (probed) | *4.2.2：Effect 的 Effect UI 检查器浮层 + MCP server（npm；MIT；仓库 `Effect-TS/effect` 的 `packages/ui/devtools` 目录，活跃，18,073 star，无 SECURITY.md；316 文件 / 2,124,639 B，2026-12-23 发布；bin `effect-ui-devtools` → `dist/node/internal/bin.js`；peer 依赖 `effect` 与 `@effect/platform-node` ^4.2.2，无运行时依赖）。监听器硬编码 `host: "127.0.0.1"`（`NodeHttpServer.layer(createServer, { port: options?.port ?? 4774, host: "127.0.0.1" })`），没有 host 参数（CLI 只有 `--port`、`--size`、`--keep`、`--dispatch`、`--field`）；实测 `--port 7341`：仅一个监听 `127.0.0.1:7341`（ss 19 → 20 → 19）。`POST /mcp` `initialize`（无 Origin）→ 200，`protocolVersion` `2025-11-25`，`serverInfo` `effect-ui-devtools` 0.1.0，带 `mcp-session-id` 头；16 个工具（`list_sessions`、`list_instances`、`list_entries`、`count_entries`、`get_entry`、`get_chain`、`get_state`、`diff_state`、`show_entry`、`resume`、`set_recording`、`get_message_schema`、`find_instances`、`get_picked`、`dispatch`、`wait`）；旧版 `initialize` 2025-03-26 也接受；`dispatch` 默认关闭，须 `--dispatch`（返回 `Dispatch is off…`）。`/mcp` 任何带 `Origin` 的请求 → 403 `Origin '…' is not allowed`（连 `http://localhost:7341` 也拒），`OPTIONS` 预检 403，`GET /mcp` 405，无会话 `tools/list` 400；所有响应无 CORS 头；`Host: evil.example:7341` 且无 Origin → 200（无 Host 白名单），但浏览器跨源 fetch/WebSocket 必带 `Origin` → 403；WS 升级 `/log`、`/control`、`/watch` 对外来 `Origin` 回 403，回环或无 `Origin` 回 101（放行 `*.localhost`，按规范只解析到回环）。无令牌，源码写明是开发工具（“任何本机用户都能连，和 Vite dev server 一样”）；无需上报——见 `findings/ui-devtools.transport.txt`* |
| `@agimon-ai/po-logsink` | 44,883 | — | **finding (medium)** | *0.0.1-alpha.310：Po 的「Log sink MCP server with HTTP ingestion and AI analysis」（npm；MIT；仓库 `AgiFlow/po` 的 `packages/tooling/po-logsink` 目录 → GitHub API 404；895,149 B / 70 文件；2026-12-26 发布；bin `po-logsink` → `dist/cli.mjs`；MCP 传输是 stdio——`mcp-serve`，没有 HTTP/SSE MCP 参数——HTTP 端口属于遥测 collector：`start --http-only`、`http-serve`）。**README：**「The collector binds loopback. Its HTTP app has no built-in authentication boundary; do not expose its ingestion or dashboard APIs publicly without an independently managed access-control layer.」**实测**（`start --http-only -p 7342 --in-memory`，node 22.24.0）：进程打印 `Running on http://localhost:7342`，但 `ss` 显示 `*:7342`（双栈通配，ss 19 → 20 → 19）；本机 LAN IPv4 访问 `GET /health` 返回 200；`@hono/node-server` 2.1.12 的 `serve({fetch, port})` 没传 `hostname`（Node 默认通配），CLI 也没有 `--host` 参数。全程无凭据：`GET /health` 200、`POST /logs` → 201、`GET /api/logs|stats|services|metrics` → 200。CORS 为 `cors({origin: e => e ?? null, credentials: true})`：`Origin: http://evil.example` 在 `/health`、`/api/*` 和 `OPTIONS /logs`（204 预检）上被回显为 `Access-Control-Allow-Origin: http://evil.example` + `Access-Control-Allow-Credentials: true`；`Host: evil.example:7342` → 200。于是用户访问的任意网页都能读 `/api/logs`（仅在 `LOG_SINK_ALLOW_SENSITIVE_TELEMETRY` 开启时可能含 prompt/工具载荷）并注入日志，LAN 主机同样可读写。记为 medium 是因为文档承诺的回环绑定与实际发布不符；上游仓库 404（私有），向维护者上报待发（邮箱被封）——见 `findings/po-logsink.transport.txt`、NOTE `po-logsink-collector-all-interfaces-cors-any-origin.md`* |
| `mcp-server-for-revit` | 3,251 | 26 | clean (probed) | *1.0.0：Revit 的 MCP server（npm；MIT；仓库 `mcp-servers-for-revit/mcp-servers-for-revit`，519 star，最后推送 2026-04-05，无 SECURITY.md；37 文件 / 91,203 B；2026-02-26 发布；bin `mcp-server-for-revit` → `build/index.js`；依赖 @modelcontextprotocol/sdk ^1.7.0、better-sqlite3、ws、zod）。纯 stdio——build/index.js 只有一个 `StdioServerTransport`；无 StreamableHTTP/SSE 传输，无端口/主机/传输参数。实测（node 22.24.0）：`initialize` → `2025-06-18`，serverInfo `mcp-server-for-revit` 1.0.0，26 个工具且 0 个描述为空；`ss` 19 → 19（进程未开任何监听）。出向 `net.Socket` 客户端连 `localhost:8080`（用户本机的 Revit 插件）是产品用途；import 时生成 `node_modules/mcp-server-for-revit/revit-data.db`。见 NOTE `mcp-server-for-revit-stdio-only-26-tools.md`* |
| `@kimtaeyoon83/mcp-server-youtube-transcript` | 2,586 | 1 | clean (probed) | *0.1.1：YouTube 字幕 MCP server（npm；MIT；仓库 `kimtaeyoon83/mcp-server-youtube-transcript`，619 star，最后推送 2026-12-17，无 SECURITY.md；3 文件 / 10,046 B；2024-11-29 发布；bin `mcp-server-youtube-transcript` → `dist/index.js`；依赖 @modelcontextprotocol/sdk 0.6.0、youtube-captions-scraper ^2.0.3）。纯 stdio——只有一个 `StdioServerTransport`，无 HTTP/SSE 传输，无端口/主机参数，无 argv 解析。实测（node 22.24.0）：`initialize` → `2024-11-05`，serverInfo `mcp-servers-youtube-transcript` 0.1.0，1 个工具 `get_transcript`；非法输入 → -32602，未知工具 → -32601；`ss` 19 → 19（0 监听）。npm 最新 0.1.1（2024-11-29）落后仓库 main 0.1.2（2 个工具、sdk ^1.32.2，同样纯 stdio）。静态源码观察：0.1.1 把成功返回的 `CallToolResult` 多包了一层 `toolResult` 键（main 上已返回顶层 `content`）。见 NOTE `mcp-server-youtube-transcript-stdio-only-1-tool.md`* |
| `@cognium/mcp-server` | 5,145 | 18 | clean (probed) | *1.2.2：Cognium 静态分析（基于 circle-ir 的 SAST + 污点追踪）MCP server（npm；MIT；仓库 `cogniumhq/cognium-mcp` 子目录 `packages/mcp-server`，1 star，2026-12-28 推送，SECURITY.md 要求私密上报；160 文件 / 834,805 B；2026-12-27 发布；bin `cognium-mcp-server` → `dist/bin.js`；依赖 @modelcontextprotocol/server ^2.6.0、circle-ir 4.32.0）。纯 stdio——用 `@modelcontextprotocol/server/stdio` 的 `serveStdio`，无 HTTP/SSE 传输，无端口/主机参数；`createHandler()` 只是给宿主自行挂 HTTP 用的库钩子。实测（node 22.24.0）：`initialize` → `2025-06-18`，serverInfo `@cognium/mcp-server` 1.2.2，18 个工具（0 空描述）；未知工具 → -32602；路径 fail-closed（未配根 → 所有路径被拒；配根后越界路径被拒）；`ss` 19 → 19（0 监听）；cwd/HOME 未落盘。无可上报问题。见 NOTE `cognium-mcp-server-stdio-only-18-tools.md`* |
| `@elgato/mcp-server` | 1,376 | 1 | **finding (low)** | *0.1.8：Elgato 官方的 Elgato 应用 MCP 桥（npm；MIT；仓库 `elgatosf/elgato-mcp-server`，21 star，最后推送 2026-10-01，**Issues 已关闭**，无 SECURITY.md；32 文件 / 426,479 B；2026-10-01 发布，自 2026-02-20 起 10 个版本；bin `elgato-mcp-server` → `bin/index.js`；依赖 @modelcontextprotocol/sdk ^1.30.0、express ^5.2.1、cors ^2.8.6、@ngrok/ngrok ^1.7.0）。默认 stdio；显式 `--http`（`--transport http`，`--port` 默认 9090）调用 `app.listen(port)` 不带 host、无 `--host` 选项 → `ss` 显示 `*:7341`，局域网 IPv4 `/health` 200；无鉴权（`initialize`/`tools/list` 200、`mcp-session-id`、SSE `GET /mcp` 200；未连应用时仅 1 个工具 `bridge_status`），`Host: evil.example:7341` → 200 + 新会话；只有 CORS 过滤：`Origin: https://evil.example` → 500 `Not allowed by CORS`（堆栈 HTML），`Origin: http://localhost:<任意端口>` → 200 并回显 ACAO，不带 Origin → 直接通过；`--ngrok` 把同一端口公开转发且无凭据（仅读源码，需 NGROK_AUTHTOKEN）；上游 Issues 关闭、无 SECURITY.md → 走 Corsair 披露渠道 `security@corsair.com`，邮件已写好未发（邮箱不可用）——见 `findings/elgato-mcp-server.transport.txt`* |
| `@neubirdai/mcp-server-neubird` | 1,508 | 62（静态） | clean (probed) | *7.0.0：NeuBird AI SRE / 事件调查 MCP server（npm；MIT；仓库 `neubirdai/mcp-server-neubird` 404——私有，组织 `neubirdai` 存在；236 文件 / 4,862,099 B；2026-11-22 发布，自 2026-04-21 起 11 个版本；bin `hawkeye-mcp-server`/`mcp-server-neubird` → `build/index.js`；依赖 @modelcontextprotocol/sdk ^1.24.0、express ^5.2.1、cors ^2.8.5、pg ^8.16.3）。npm 二进制只走 stdio，无 NeuBird 凭据时退出码 1；包内另带 Kubernetes HTTP 入口 `build/server.js`（不挂 bin；需要 `NEUBIRD_BASE_URL`，除 central 模式外需 Postgres）：`app.listen(port)` → `ss` `*:7341`，`/health`、`/ready` 200 状态 JSON，但 `/mcp` 有防护——匿名 `initialize` 401 + RFC 9728 `WWW-Authenticate` 挑战，`Origin: https://evil.example` 与 `Origin: null` 403，`Origin: http://localhost:9999` → 401，伪造 bearer 401，未知 session id + 伪造 bearer 401，`GET /sse` 307 → `/mcp`，SIGTERM 正常退出；全局 `Access-Control-Allow-Origin: *` 无害（只用 bearer 头，非本机 Origin 先被拒）；源码 62 个工具定义（需 NeuBird 账号，未实测列表）——见 `findings/neubird-mcp-server.transport.txt`* |
| `@last9/mcp-server` | 800 | 115 | **finding (low)** | *0.28.0：Last9 可观测性 MCP server（npm 包装器 → GitHub release 下载 Go 二进制 v0.28.0，commit `26b38434`，基于 go-sdk v1.9.0；Apache-2.0；仓库 `last9/last9-mcp-server`，64 star，活跃，Issues 开放，无 SECURITY.md；5 文件 / 120,833 B）；默认 stdio 不开端口（实测 0 监听）；显式开启 `--http` / `LAST9_HTTP=true` 默认 `--host localhost --port 8080` → `ss` `127.0.0.1:7361`；回环连接上 go-sdk 的 DNS 重绑定防护会拒外来 `Host`（403 `Forbidden: invalid Host header`：`evil.example`、`localhost.evil.example`、`192.168.1.10`；`localhost`/`127.0.0.1`/`127.0.0.2`/`[::1]` 200），也没有 CORS 头（`OPTIONS` 405、`text/plain` 415、`Accept` 必须同时含 json 与 event-stream）——但 `Origin: http://evil.example` 从不校验，且默认 shadow 模式**没有入站鉴权**：匿名 `tools/list` 200 共 115 个工具（29 个写动词名：`create_alert`、`delete_alert`、`create_notification_channel`、`create_dashboard`、`delete_dashboard`、`run_loop`、`send_feedback` 等），匿名 `tools/call get_current_time` / `list_datasources` 200，用的是服务器自己的 `LAST9_REFRESH_TOKEN`，伪造 `Authorization: Bearer` 也 200（只记 `user_token_shadow` 日志；7 个 caller-attributed loop 工具在 shadow 模式下仍需验证过的调用方令牌；`LAST9_MCP_USER_TOKEN_FALLBACK=false` → 工具错误 `user token required`）；**`--host 0.0.0.0` / `LAST9_HOST=0.0.0.0`（README 未记载）只打一行日志就绑 `*`，且经非回环 IPv4 的请求会跳过 SDK 防护：`Host: evil.example` + `Origin: http://evil.example` → 200，115 个工具**；`/health` 200 仅版本；`/server-card` ACAO `*` 仅静态元数据 —— 已提 issue last9/last9-mcp-server#1074 —— 见 `findings/last9-mcp-server.transport.txt`* |
| `@pdfgate/mcp-server` | 899 | 33 | **finding (medium)** | *1.7.0：PDFGate 的 PDF / 电子签名 MCP server（npm；LICENSE 文件为 MIT，package.json 无 `license` 字段；仓库 `pdfgate/pdfgate-mcp-server`，0 star，2026-12-27 推送，Issues 开放，无 SECURITY.md；159 文件 / 138,354 B；依赖 @modelcontextprotocol/sdk ^1.29.0（解析为 1.32.3）、pdfgate ^1.6.0、zod ^3.24.0）；MCP 仅为 stdio（33 个工具）——但 `dist/index.js` L21 在 stdio 传输连接之前无条件调用 `startWebhookServer(server)`，而 `dist/webhooks/server.js` L38 的 `httpServer.listen(port)` 没传 host：启动后、initialize 之前 `ss` 即见 `LISTEN *:7391`（默认 3599，可用 `PDFGATE_WEBHOOK_PORT` 改），IPv4+IPv6，不需要 `PDFGATE_API_KEY`；签名校验只在 `if (hasSecrets())` 时运行，内存里的密钥集合只由同一进程的 `create_webhook` 工具填充（不从环境变量或磁盘读取），因此全新启动或任何一次重启后**任何 JSON POST 都被接受**：`text/plain` + `Origin: http://evil.example` → 200 `OK`，`x-pdfgate-signature: garbage` → 200 `OK`，8 MB 请求体 → 200 `OK`，发往非回环 IPv4 → 200 `OK`；随后 `resources/read` `pdfgate://events` 返回 4 条注入事件（最新在前，响应 8,388,987 字节，8 MB pad 完整）；`GET`/`OPTIONS` 405，无 CORS 头；README 写明了端口 3599 并建议用 ngrok 暴露，但没写绑定全部网卡、默认不校验签名、密钥只存内存 —— 已提 issue pdfgate/pdfgate-mcp-server#5 —— 见 `findings/pdfgate-mcp-server.transport.txt`* |
| `ref-tools-mcp` | 1,598 | 2 | **finding (low)** | *3.0.3：Ref 的文档搜索 MCP server（npm；2025-11-04 发布，共 20 个版本；LICENSE 文件为 MIT，package.json 无 `license`/`repository` 字段；仓库 `ref-tools/ref-tools-mcp`，1,194 star，12 个 open issue，Issues 开放，无 SECURITY.md；main 仍是 3.0.3）；默认 stdio 不监听；可选 `TRANSPORT=http`（`PORT` 默认 8080；在 `package.json` 是 `start:http`，在 `manifest.json` 是 `transport` 用户配置“for cloud deployment”，在 `smithery.yaml` 是平台层环境变量；README 从未提及）调用 `httpServer.listen(HTTP_PORT)` 不传 host 且无 `HOST` 变量 → `ss` 见 `LISTEN *:7341`，日志却打 `http://localhost:7341/mcp`；包括 `OPTIONS` 200 和 404 在内的**每个**响应都带 `Access-Control-Allow-Origin: *`（+ Allow-Methods/Allow-Headers）；构造 `StreamableHTTPServerTransport` 未传 `allowedHosts`/`allowedOrigins`/`enableDnsRebindingProtection`（sdk 1.32.0，默认全关）→ `Host: evil.example:7341` + `Origin: http://evil.example` 下 `initialize` 200 并建会话、`tools/list` 200（2 个工具：`ref_search_documentation`、`ref_read_url`）、`tools/call` 200 且 mock 上游看到 `X-Ref-Api-Key: <环境变量 REF_API_KEY>`（环境变量 key 压过 `?config=`）；非回环 IPv4 上 `initialize`/`tools/list` 200；`GET /ping` 免认证回 `pong`；`mcp-session-id` 不在 `Access-Control-Expose-Headers` 里（纯跨源网页卡在建会话；DNS 重绑定或任意局域网客户端可走完全程）；12 MB 请求体整包读完再回 400 `-32700`；把每条请求的请求头打进 stderr；托管 api.ref.tools/mcp 与 Smithery 未测 —— 已提 issue ref-tools/ref-tools-mcp —— 见 `findings/ref-tools-mcp.transport.txt`* |
| `@kickflow/mcp-server` | 992 | 3 | clean (probed) | *1.5.12：Kickflow API 的官方 MCP server（npm；MIT；仓库 `kickflow/kickflow-mcp-server`，4 star，4 个 open issue，2026-12-29 最后推送，无 SECURITY.md；5 文件 / 75,393,708 B；2026-12-24 发布，48 个版本；bin `@kickflow/mcp-server`（registry：`mcp-server`）→ `dist/index.mjs`；依赖 @modelcontextprotocol/sdk 1.32.2、axios 1.22.0、zod 4.6.7；engines node >=22.18.0；带 npm provenance）。只走 stdio——`StdioServerTransport` 是唯一传输，无 HTTP/SSE、无端口/主机参数；令牌来自 `--kickflow-access-token=` 或 `KICKFLOW_ACCESS_TOKEN`，缺令牌 → 退出码 1；3 个通用工具（discover_apis、get_api_info、call_api），均无 annotations。实测（node 22.24.0，mock 上游）：`initialize` → 2025-06-18，serverInfo kickflow 1.5.12；tools/list 3 个；discover_apis 与 get_api_info(listCategories) 纯本地；call_api → mock 收到 `GET /v1/categories?page=1&perPage=25` 带 `Authorization: Bearer <token>`；`ss` 19 → 19（0 监听）；cwd/HOME 无写入。无需上报。见 NOTE `kickflow-mcp-server-stdio-only-3-generic-tools.md`* |
| `endfield-mcp` | 2,117 | 9 | not a finding (by design) | *0.6.0：《明日方舟：终末地》同人 MCP server（npm；MIT；仓库 `3aKHP/Endfield-MCP`，7 star，0 个 open issue，2026-12-21 推送，Issues 开启，无 SECURITY.md；319 文件 / 1,393,329 B；2026-12-21 发布，12 个版本；bin `endfield-mcp` → `dist/server.js`（`#!/usr/bin/env bun`）；engines bun >=1.2；依赖 @modelcontextprotocol/sdk ^1.32.2（解析 1.32.3）、zod ^3.25.0；tarball 348,594 B，sha256 c9f49859...）。默认 stdio 不监听（实测 0 监听，9 个工具，initialize 2025-06-18）；可选 `EF_TRANSPORT=http` 通过 `Bun.serve({port, hostname: opts.host})` 起无状态 Streamable HTTP 端点，`HOST` 默认 `0.0.0.0`（`HOST=127.0.0.1` 有效）→ 不设 HOST 时实测 `ss` 见 `0.0.0.0:7392`；`/mcp` POST 与 `/health` 无鉴权、不校验 Host/Origin、无 CORS 头：`Host: evil.example` + `Origin: http://evil.example` → 200 SSE `initialize`（serverInfo Endfield_Wiki_Assistant 0.6.0，协议 2025-06-18，无 session id），另起无状态请求（未先握手）`tools/list` 200 共 9 个工具（`ef_search`、`ef_catalog`、`ef_document`、`ef_story`、`ef_timeline`、`ef_character`、`ef_artwork`、`ef_wiki_search`、`ef_wiki_page`；均无 annotations）；匿名 `ef_wiki_search` 返回了从 endfield.wiki.gg 抓到的 Wiki 结果（公开数据）；`ef_search` 返回不可用错误（本次未装快照）；`GET /mcp` 与 `OPTIONS /mcp` → 405 JSON 错误体 `allow: POST`；其它路径 404；`/health` 绑定快照前 503；上游 README（同版本）写明 `/mcp` 与 `/health` 没有任何鉴权、`HOST` 默认即 `0.0.0.0`、只在本机用请设 `HOST=127.0.0.1`、对外部署放带鉴权的反向代理之后 → 文档写明的可选全网卡只读 Wiki server，不涉运营者凭据，按设计，不提 issue —— 见 `findings/endfield-mcp.transport.txt`* |
| `@open-pencil/mcp` | 51,870 | 129 | clean (probed) | *0.19.0：OpenPencil 设计编辑器 MCP server（npm；MIT；仓库 `open-pencil/open-pencil`，11,708 star，mono-repo `packages/mcp`，2026-12-28 推送；2026-12-24 发布，51 个版本；tarball 195,922 B，sha256 dcd6c6aa...；同时带 `dist/` 与 `src/`；bin `mcp`/`openpencil-mcp` 走 stdio，`openpencil-mcp-http` 走 Streamable HTTP；依赖 @modelcontextprotocol/server ^2.0.0、hono ^5.0.2、@hono/node-server ^2.1.11、ws ^8.23.1）。HTTP 二进制只绑回环（`127.0.0.1`，默认 7600，`PORT=0` 关 TCP；实测 `ss` 见 `LISTEN 127.0.0.1:7391` 与 `LISTEN 127.0.0.1:7600`）；未设 `OPENPENCIL_MCP_AUTH_TOKEN` 时用 `randomBytes(16)` 自动生成 32 位 hex 令牌（发现文件 mcp.json 权限 600），派生出的 64 位 hex clientToken 只开 `mcp` scope；sha256 + timingSafeEqual 比较；无令牌或错令牌 → `/mcp`、`/rpc`、`/files`、`GET /mcp` 一律 401 `invalid_token` + `WWW-Authenticate`；clientToken 打 `/rpc` → 403 `insufficient_scope`；`Host: evil.example` + `Origin: http://evil.example` 既绕不过鉴权也拿不到 ACAO；hono cors 白名单默认只含 Tauri webview 源（`tauri://localhost` 等），外来 Origin 无 `Access-Control-Allow-Origin`，`tauri://localhost` 会被回显；`tools/list` 129 个工具（全带 annotations，无 eval；eval 需 `OPENPENCIL_MCP_EVAL=1`）；`x-mcp-token` 头按文档可用；WS upgrade 101 后首帧 `{"type":"register","token":null}`（不泄令牌），未鉴权的 rpc 帧收到 close 帧；`/health` 公开但只回状态/版本/authRequired（工具清单只在 mcp scope 下给）；`OPENPENCIL_MCP_AUTH_TOKEN=""` 关鉴权（TCP 开启时打警告）与 `OPENPENCIL_MCP_TOKENLESS_CLIENTS=1` 都是文档写明、默认关闭的显式选项；未测真实 app 连接后的工具执行 —— 见 `findings/open-pencil-mcp.transport.txt`* |
| `clinicaltrialsgov-mcp-server` | 4,092 | 8 | clean (probed) | *2.13.1：ClinicalTrials.gov 检索 MCP server（npm；Apache-2.0；仓库 `cyanheads/clinicaltrialsgov-mcp-server`，105 star，25 fork，7 个 open issue，2026-12-29 推送，无 SECURITY.md；2026-12-29 发布，120 个版本；tarball 594,614 B，sha256 `8e7956f6…`，313 文件；唯一依赖 `@cyanheads/mcp-ts-core ^0.13.29`；bin `clinicaltrialsgov-mcp-server`）。默认 stdio：0 监听，8 个只读工具全部带 annotations（search_studies/get_study_record/get_study_document/get_study_count/get_field_values/get_field_definitions/get_study_results/find_eligible），不需要 API key。显式 `MCP_TRANSPORT_TYPE=http`：绑 `127.0.0.1:3010`（框架默认 `MCP_HTTP_HOST=127.0.0.1`、`MCP_AUTH_MODE=none`），stderr 警告 CORS 对命令行客户端是通配、但浏览器 Origin 只放回环；`Origin: http://rebind.evil.example` → 403 `Invalid origin. DNS rebinding protection.`（在 handler 之前），`Origin: http://localhost:9999` → 200，无 Origin → 200（不校验 Host 头）；`GET /healthz` 200，`tools/list` 8 个工具；未测：jwt/oauth、`MCP_ALLOWED_ORIGINS` 覆盖、绑非回环地址、对真实 ClinicalTrials.gov 的工具调用、托管实例 —— 见 `findings/clinicaltrialsgov-mcp-server.transport.txt`* |
| `frappe-mcp-server` | 3,079 | 6 | **finding (low)** | *0.6.0：Frappe / ERPNext 的 MCP server（npm；ISC；32 个版本；2025-03-10 创建、2025-07-30 最后发布；tarball 142,065 B，sha256 26c093b1…，105 个文件；依赖 @modelcontextprotocol/sdk ^1.17.0、express ^5.1.0、cors ^2.8.5、frappe-js-sdk ^1.7.0；维护者 geverit4；`repository` 指向 github.com/appliedrelevance/frappe_mcp_server 已 404，该组织如今的 frappe MCP 仓库是另一个 Python 项目；无 SECURITY.md）。默认 bin build/index.js 纯 stdio（0 监听，28 个工具，含 create/update/delete_document、call_method）。README 写明 HTTP（`npm run start-http`，端口 51966，build/http-server.js）与 Streamable HTTP（`npm run start-streamable`，"Recommended"，端口 51953，build/streamable-http-server.js），并让远程用户“Deploy the Streamable HTTP server to a public URL”；两者都 `app.listen(port)` 不传 host → 实测 `ss` `LISTEN *:7395` / `*:7394`，日志却打 `http://localhost:<port>`；CORS 为 `app.use(cors())` / `cors({ origin: NODE_ENV === 'production' ? 'https://claude.ai' : '*', credentials: true })` → 每个响应都带 `Access-Control-Allow-Origin: *`（Streamable 还带 `Allow-Credentials: true`）；不校验 Host/Origin（`Host: rebind.evil.example` + `Origin: http://evil.example` → 200 initialize，6 个工具：ping、find_doctypes、get_module_list、check_doctype_exists、get_doctype_schema、list_documents）；无入站鉴权——启动时的 `validateApiCredentials()` 只查环境变量，匿名 `POST /call/list_documents` 与 JSON-RPC `tools/call list_documents` → 200，mock Frappe 收到 `GET /api/resource/User?order_by=&limit=1&as_dict=true`，带 `Authorization: token <环境变量 FRAPPE_API_KEY>:<FRAPPE_API_SECRET>`；Streamable 每次匿名 initialize 都往内存 sessions 存一条（无上限）；README 的 Authentication 只讲 Frappe key——仓库 404，已给 geverit4@gmail.com 写私下邮件草稿（未发：项目邮箱不可用）——见 `findings/frappe-mcp-server.transport.txt`* |
| `@cyanheads/git-mcp-server` | 9,526 | 30 | clean (probed) | *3.0.5：本地 git MCP server（npm；Apache-2.0；85 个版本；2025-04-02 创建、2026-12-26 发布；tarball 660,772 B，sha256 5422755c…，640 个文件 / 2,898,822 B；依赖 @cyanheads/mcp-ts-core ^0.13.27（实解析 0.13.29）、cross-spawn、pino-pretty、zod ^4.6.7；维护者 cyanheads；仓库 `cyanheads/git-mcp-server`，250 star，57 fork，8 个 open issue，2026-12-26 最后推送，无 SECURITY.md；engines node >=24 或 bun >=1.4.4；bin `git-mcp-server`）。默认 stdio：0 监听，30 个工具全带注解（10 个 readOnlyHint：git_set_working_dir/git_status/git_wrapup_instructions/git_diff/git_log/git_show/git_blame/git_reflog/git_list_refs/git_changelog_analyze；20 个写工具：git_add/git_commit/git_restore/git_reset/git_stash/git_clean/git_switch/git_branch/git_tag/git_merge/git_rebase/git_cherry_pick/git_revert/git_remote/git_fetch/git_pull/git_push/git_clone/git_init/git_worktree），1 个 resource、1 个 prompt、1 个 skill。显式 `MCP_TRANSPORT_TYPE=http`：只绑 `127.0.0.1:3010`（框架 `MCP_HTTP_HOST=127.0.0.1`、`MCP_AUTH_MODE=none`），stderr 警告 CORS 对命令行客户端是通配、浏览器 Origin 只限回环；`Origin: http://rebind.evil.example` → 403 `Invalid origin. DNS rebinding protection.`（进入 handler 之前），`Origin: http://localhost:9999` / `http://127.0.0.1:9999` → 200，`Origin: https://claude.ai` → 403（未设 `MCP_ALLOWED_ORIGINS`），无 Origin → 200（不校验 Host 头）；`GET /healthz` 200，带会话 `tools/list` 30 个工具，`tools/call git_status {path}` → 分支 master + HEAD，`git_log {path,limit:2}` → 2 个提交；不带会话 tools/list → 400 Server not initialized；README 明确提示 HTTP 容器暴露到回环之外前要设 `MCP_AUTH_MODE`；未测：jwt/oauth、`MCP_ALLOWED_ORIGINS` 覆盖、非回环 `MCP_HTTP_HOST`、写工具、Docker 镜像——见 `findings/git-mcp-server.transport.txt`* |
| `page-recorder-mcp` | 377 | 12 | clean (probed) | *1.13.1：Chrome 扩展录制器 + 本地 Node 桥接（npm；MIT；20 个版本；2025-11-19 创建、2026-12-24 发布；tarball 448,373 B，sha256 556cac01…，解包 1,318,891 B，零依赖；维护者 song3100880856；仓库 `mrsxs/page-recorder-mcp`，2 star，0 fork，1 个 open issue，2026-12-24 最后推送，无 SECURITY.md；bin `page-recorder-mcp -> bridge/server.js`）。桥接提供 `/mcp`（Streamable HTTP）+ REST `/api/...` + 给扩展的 WS `/ext`：默认 `127.0.0.1:17321`（TOKEN 可选），`--host 0.0.0.0` 不设 `--token` 直接拒绝启动（rc 2）；路由之前校验 Host（`evil.example[:7391]` → 403 `forbidden host`，端口不对 → 403）、Origin（`http://evil.example`、`https://claude.ai`、`null`、未受信任的 `chrome-extension://…` → 403；`http://localhost:9999` / `http://127.0.0.1:9999` → 200）与 `Sec-Fetch-Site: cross-site` → 403；无 CORS 头（外来 Origin 的 OPTIONS /mcp → 403）；`/mcp` initialize `2025-06-18` serverInfo page-recorder 1.13.1，`tools/list` 12 个工具、无注解；`/api/packages` 导入与 stdio 口令路由无凭据 → 403；WS `/ext` 要求 `chrome-extension://` 源并核对安装目录；`--token SECRET123`：所有路由无 Bearer/`?token=` → 403、带了 → 200；全网卡 + token：外来 Host 403，内网 IP + Bearer 200、无 Bearer 403；stdio `--stdio --no-daemon` → 同为 12 个工具；未测：真实 Chrome 扩展端到端、局域网共享监听（17322）、数据上报中心、自动更新——见 `findings/page-recorder-mcp.transport.txt`* |
| `@maskera/mcp` | 1,422 | 10 | **finding (low)** | *0.6.8：瑞典语 PII 脱敏 MCP server + 本地 LLM 代理（npm；MIT；30 个版本；2026-11-26 创建、2026-12-26 发布；tarball 1,021,694 B，sha256 2a692043…，解包 4,125,781 B、48 文件；依赖 @huggingface/transformers、tesseract.js、pdfjs-dist、maskera；维护者 joel.hagvall1；仓库 `joelhagvall/maskera` 的 packages/mcp，3 star，12 个 open issue，2026-12-27 推送，SECURITY.md 要求仅私下披露；bin `maskera-mcp -> dist/cli.js`）。`maskera-mcp proxy` 在同一个回环端口上提供 LLM 代理路由 + `/mcp` Streamable HTTP + `/_maskera` 检查器：默认 `127.0.0.1:8787`，`--host 0.0.0.0` 直接拒绝启动（rc 1，无 allow-non-loopback 开关）；`/mcp`、`/_maskera*`、`/healthz` 要求回环 Host（外来域名或错端口 → 403）+ 同源 Origin/Sec-Fetch-Site（外来、`null`、`localhost` 不一致 → 403），无 CORS 头，10 个工具全部带注解；但其余所有路径（`/v1/messages` 等）转发时不做 Host/Origin/Sec-Fetch-Site/Content-Type 校验：外来 Origin → 200，`Host: rebind.evil.example:7391` + 对应 Origin → 200，`text/plain` 跨站 POST → 200；DNS 重绑定下响应可读，且占位符还原会把默认 `proxy` 会话（无鉴权头）vault 里的原值还回去（`[PERSONNUMMER_1]` → `811228-9874`、`[EPOST_1]` → `anna@example.se`）。仅私下披露（SECURITY.md），已给维护者写邮件草稿未发——见 `findings/maskera-mcp.transport.txt`* |
| `keycloak-model-context-protocol` | 328 | 16 | clean (probed) | *1.1.0：Keycloak 管理 MCP server（npm；MIT；7 个版本；2025-01-06 创建、2026-10-26 发布；tarball 59,664 B，sha256 451e448f…，解包 291,454 B、61 文件；依赖 zod ^4.6.7、@modelcontextprotocol/server ^2.4.0、@keycloak/keycloak-admin-client ^26.8.1；维护者 christophenglisch；仓库 `ChristophEnglisch/keycloak-model-context-protocol`，49 star，10 fork，3 个 open issue，2026-10-26 最后推送，有 SECURITY.md；engines node >=22；bin `keycloak-model-context-protocol -> dist/index.js`）。**纯 stdio**：`dist/index.js` 只引入 `@modelcontextprotocol/server/stdio` 的 `serveStdio`，无 HTTP/SSE/Streamable HTTP 代码，无 `--port`/`--transport` 开关；每次 stdio 会话 0 个监听端口、0 个 socket fd；缺 `KEYCLOAK_URL` 或凭据 → `ConfigError` rc 1；远端明文 `http://` 的 `KEYCLOAK_URL` 能启动但打 WARN（token 与凭据明文传输），日志关键词打码成 `***`；默认 16 个工具（core/groups/roles），`KEYCLOAK_MCP_TOOLSETS=all` 时 24 个，全部带注解（all：14 个 readOnlyHint、10 个 destructiveHint），`KEYCLOAK_MCP_READ_ONLY=true` 只留 14 个只读工具；4 个 prompt、1 个资源 + 2 个模板；`user_delete` 打 `master` 在任何出站请求前被拦（`Write operations in the 'master' realm are disabled…`）；Keycloak 不可达时 `isError: true` `Cannot reach Keycloak at …`，会话不崩——见 `findings/keycloak-model-context-protocol.transport.txt`* |
| `@enterpret/zendesk-mcp-server` | 1,492 | 3 | **finding (low)** | *0.5.0：Zendesk Support 与 Help Center 的 MCP server，`@fruggr/zendesk-mcp-server` 的 fork，多了 `ZENDESK_OAUTH_BEARER`（npm；MIT；9 个版本，2026-06-01 创建、2026-12-04 发布；tarball 61,729 B，sha256 663b31d7…，解包 285,377 B、6 文件；依赖 @modelcontextprotocol/sdk 1.29.0、cheerio 1.2.0、open 11.0.0、zod 4.4.3 及 unified/rehype/remark 链；维护者 shwetankshrey、ishitamundhra、eternaltangent、amand33p_s；author Digital4Better；repository 字段 `aavaz-ai/zendesk-mcp-server` → GitHub 404，无公开 tracker；README 要求 Redirect URL 为 `http://localhost:3000/callback`；bin `zendesk-mcp-server -> dist/index.js`；engines node >=20）。**MCP 侧纯 stdio**（无 Streamable HTTP/SSE transport，无 `--transport`/`--port`）；API token 与 `ZENDESK_OAUTH_BEARER` 模式 0 监听；`--mode all` 38 个工具全带注解（26 个 readOnlyHint），默认 `namespace` 3 个代理工具、`single` 1 个代理工具均无注解；`--read-only` 只留 26 个只读工具；缺 subdomain → ZodError rc 1。默认 OAuth 2.1 PKCE 模式下第一次工具调用启动浏览器授权，`callbackServer.listen(port ?? 3000)` 不传 host → `ss` `LISTEN *:3000`，最长 5 分钟内可经主机非回环地址访问（README 重定向写的是 localhost）；授权 URL 没有 `state`（6 个参数，PKCE S256），回调接受任意 `/callback?code=…`/`?error=…`；`/callback?error=…&error_description=<img src=x onerror=…><script>…</script>` → 400 `text/html` 原样回显查询串（无 CSP/nosniff）；假 code → 带本会话真实 verifier POST 到 token 端点 → 500 页面把上游正文原样贴出；监听一次性（首个请求或 5 分钟即关）。仓库 404 → 私下邮件草稿，未发——见 `findings/zendesk-mcp-server.transport.txt`* |
| `@srbhptl39/mcp-superassistant-proxy` | 1,814 | — | **finding (low)** | *0.1.10：MCP SuperAssistant 代理——把本地 stdio/SSE/Streamable HTTP 的 MCP server 以 SSE、WebSocket 或 Streamable HTTP 暴露出去（npm；无 license/repository/author/engines 字段；维护者 srbhptl39；21 个版本，2025-03-28 创建、2026-12-25 发布；tarball 53,240 B，sha256 0f5a1764…，107 个文件，解包 315,101 B；依赖 @modelcontextprotocol/sdk ^1.32.2、express ^4.21.2、cors ^2.8.5、ws ^8.18.2、body-parser、uuid、yargs、zod；bin dist/index.js；README 注明起步代码来自 supercorp-ai/supergateway）。默认：`--host localhost`（`ss` `127.0.0.1:7392`/`:7393`）、`--port 3006`、`--cors` 为数组但无默认值 → `corsOrigin()` 返回 `'*'`。零参数一键模式（`~/.mcp-superassistant/config.json`，起步配置 `@modelcontextprotocol/server-filesystem ~/SuperAssistant`）执行 `argv.cors ??= [EXTENSIONS_ONLY]`，会拦网站（`Origin: http://evil.example` → 403 `Origin not allowed`，扩展来源 → 200 并回显）。**只要传了任一来源参数**（`--config ./config.json`——README 的多 server 命令——或 `--stdio`/`--sse`/`--streamableHttp`），`originAllowed()` 收到的是字符串 `'*'`（它只认数组）→ 护栏失效，`cors()` 回 `Access-Control-Allow-Origin: *`；只有 3 个 `config*` 网关挂了 `originGuard`（stdio*/sse*/streamableHttpToSse 都没有），也没有任何 Host 校验。实测：`Origin: http://evil.example`（及 `Host: evil.example`）→ `GET /sse 200` + ACAO `*`，`POST initialize`/`tools/list`/`tools/call` → 202 ACAO `*`，SSE 流返回 `mock tool ran: cross-origin`；`OPTIONS` 204 ACAO `*`。显式传 `--cors "/^(chrome|moz|safari-web)-extension:\/\//"` 会恢复 403。`--host 0.0.0.0` → `LISTEN 0.0.0.0:7396`，经非回环地址 GET 200 ACAO `*`（显式选项；没有任何鉴权选项）。无仓库地址、无 SECURITY.md（维护者主仓库 srbhptl39/MCP-SuperAssistant）→ 公开 issue 并说明可挪到私下渠道。见 `findings/mcp-superassistant-proxy.transport.txt`* |
| `es-net-mcp` | 2,185 | 82 | **finding (low)** | *1.27.0：ESP32 ES-Net 地震节点 MCP server（npm；AGPL-3.0-only；39 个版本，2026-12-11 创建、2026-12-28 发布；tarball 172,515 B，sha256 f29f654a…，23 个文件，解包 559,223 B；零运行时依赖；bin server.mjs；仓库 ExpTechTW/es-net-mcp，0 star，无 SECURITY.md，npm 发布者 yayacat）。默认 stdio（0 监听）；可选 `--mcp-port <n>`（`ES_NET_MCP_PORT`）在 `127.0.0.1:<n>` 上提供 JSON-RPC（`POST /mcp`、`GET /health`）：`handle()` 跑整张工具表（tools/list = 82 个，含 `set_device_settings`、`save_events`、`update_events`、`prune_events`、`set_alert_rule`、`clear_alerts`、`export_*`；--help 只列 16 个），不查 Origin、Host、Content-Type，也不要凭据；`GET /health` → `{ok,pid,version,uptimeS}`。实测：`POST /mcp` 带 `Origin: http://evil.example` → 200 initialize/tools/list；`Host: evil.example:7391` + 同域 Origin → 200 同样 82 个工具（无 Host 白名单）；`OPTIONS /mcp` → 404 无 CORS 头（需要预检的 JSON fetch 被浏览器拦）；`Content-Type: text/plain` + `Origin: http://evil.example` 发 `tools/call set_device_settings {"buzz1":5,"buzz2":7}` → 200 applied，mock 设备记到 `POST /settings body='buzz1=5&buzz2=7'`（x-es-settings: 1）。可选 `--fdsn`（1.27.0 默认 `127.0.0.1:3030`；1.26.0 main 仍是 `0.0.0.0`）只读、无 CORS 头、`OPTIONS` 405。只绑回环且可选 → finding (low)。ExpTechTW/es-net-mcp 公开 issue。见 `findings/es-net-mcp.transport.txt`* |
| `anki-mcp-http` | 461 | 53 | clean (probed) | *0.28.1：经 AnkiConnect 操作 Anki 的 MCP server（npm；MIT；58 个版本，2025-10-03 创建、2026-12-18 发布；tarball 1,235,481 B，sha256 76ed5f3b…，383 个文件；依赖 @nestjs/platform-express ^12.7.3、@rekog/mcp-nest 2.3.0、@modelcontextprotocol/server 2.6.0、ws、ky、zod、ipaddr.js；维护者 anatoly314；bin ankimcp / anki-mcp-http -> bin/ankimcp.js；engines node >=22.12；仓库 ankimcp/anki-mcp-server，633 star，MIT，SECURITY.md 要求只走私密报告）。默认（不带参数）= HTTP 模式绑 `127.0.0.1:3000`（`POST /`，@rekog/mcp-nest 的 Streamable HTTP）；`--stdio` = stdio；`--tunnel` = 经 device-flow 登录后向 `wss://tunnel.ankimcp.ai` 发起的出站 WebSocket 中继。HTTP 模式没有 token，访问控制靠每个请求上的两道全局守卫：`HostValidationGuard`（只认回环 `localhost`/`127.0.0.1`/`::1`，除非配 `ALLOWED_HOSTS`；缺 Host 直接拒）与 `OriginValidationGuard`（无 Origin/Referer 放行；否则 Origin 或 Referer 的 origin 必须命中 `ALLOWED_ORIGINS`，默认 `http(s)://localhost:*` + `http(s)://127.0.0.1:*`）。实测：`ss` `127.0.0.1:7391`；`Host: 127.0.0.1:7391` 无 Origin → 200 initialize（anki-mcp-server 0.28.1，协议 2025-06-18）；`Host: evil.example:7391` → 403；`Origin: http://evil.example` → 403；Origin+Referer 外来或只带外来 Referer → 403；`Origin: http://localhost:3000` / `http://127.0.0.1:7391` → 200；`OPTIONS /` → 404 且无 CORS 头；`GET /` → 405；`tools/list` = 53 个工具；`HOST=0.0.0.0 PORT=7392` → `0.0.0.0:7392` + WARN，局域网/外来 Host 仍 403、回环 Host 200。clean。见 `findings/anki-mcp-http.transport.txt`* |
| `@mackerel/mcp-server` | 2,294 | 17 | clean (probed) | *0.11.3：Mackerel 官方 MCP server（npm；Apache-2.0；维护者 mackerel；18 个版本，2025-08-22 创建、2026-12-23 发布；tarball 66,285 B，sha256 46df712c…，5 个文件；依赖仅 @modelcontextprotocol/sdk ^1.17.2 + zod ^4.6.7；bin mcp-server -> build/index.js；仓库 mackerelio-labs/mcp-server，9 star，无 SECURITY.md）。纯 stdio：产物只导入 `server/mcp.js` 与 `server/stdio.js`——没有 HTTP 传输、没有 `.listen(`、没有 CORS。缺 `MACKEREL_APIKEY` → `Fatal error in main(): Error: MACKEREL_APIKEY environment variable is not set.`，退出码 1，传输层根本没启动（fail-closed）。带假 key：`initialize` → `@mackerel/mcp-server 0.0.1` 协议 2025-06-18；`tools/list` = 17 个工具，16 个 `readOnlyHint: true`（`update_dashboard` 是唯一写工具：`PUT /api/v0/dashboards/:id`）；对 pid 查 `ss` = 0 个监听套接字；`tools/call list_services {}` → `isError: true` `Mackerel API error: 401 …Authentication failed`（进程不退出，不回显 key）；未知工具 → `MCP error -32602: Tool … not found`；关 stdin → 退出码 0。出站只发往写死的 `https://api.mackerelio.com`，用 `X-Api-Key`。`serverInfo.version` 写死 `0.0.1`（观感问题）。见 `findings/mackerel-mcp-server.transport.txt`* |
| `@chatwork/mcp-server` | 2,347 | 31 | clean (probed) | *1.0.0：Chatwork 官方 MCP server（npm；MIT；维护者 chatwork；5 个版本，2025-03-27 创建、2026-09-25 发布；tarball 185,720 B，sha256 39adb1e4…，4 个文件；依赖 @modelcontextprotocol/server ^2.0.0 + @modelcontextprotocol/node ^2.0.0 + zod ^4.6.5；仓库 chatwork/chatwork-mcp-server，54 star，无 SECURITY.md）。默认 stdio 不开端口；可选 HTTP（`--transport http` / `MCP_TRANSPORT=http`）只在 `127.0.0.1:3000` 服务 `POST /mcp`，路由与鉴权之前先用 `localhost,127.0.0.1,[::1]` 校验 `Host`（带 Bearer 时 `Host: evil.example:7391` 仍 403），之后要求每请求带 `Authorization: Bearer <Chatwork API token>`（HTTP 模式不回退环境变量；否则 401 并附 `WWW-Authenticate: Bearer realm="chatwork-mcp-server"`）；不校验 Origin 但无 CORS 头且 `OPTIONS /mcp` → 401；`HOST=0.0.0.0` 仍保留回环 Host 白名单（LAN Host → 403）。实测：31 个工具（13 个 `readOnlyHint`）；假 Bearer 调 `tools/call list_rooms` → `isError: true` 上游 401 不崩；未知工具 → -32602；stdio 无 token → 工具错误 `CHATWORK_API_TOKEN is not set`。未测：真实 API token 成功路径/写工具、真实 MCP 客户端、额外 `--allowed-hosts`、Windows/macOS |
| `@testomatio/mcp` | 2,193 | 18 | clean (probed) | *3.6.0：Testomat.io 官方 MCP server，对接 Public API v2（npm；MIT；维护者 davert、denyskuchma2；45 个版本，2025-06-06 创建、2026-12-22 发布；tarball 37,041 B，sha256 e2153533…，52 个文件；依赖 @modelcontextprotocol/sdk ^1.30.0 + commander ^12 + dotenv ^17；仓库 testomatio/mcp，9 star，无 SECURITY.md）。纯 stdio（只用 `StdioServerTransport`，包内无 HTTP/SSE/监听/CORS 代码），启动即失败关闭：缺项目 token 或缺项目 ID → `ConfigurationError` 退出 1；未知 `--tools` profile → 退出 1。实测：`tools/list` 18 个工具（profile：full 18、core 14、read 14），工具均无 annotations；token 只以 `Authorization: Bearer <token>` 发往配置的基址（默认 `https://app.testomat.io`；mock 上游 127.0.0.1:7999 在 `/api/v2/<project>/info` 与 `/tests` 收到该 Bearer 头）；命令行 `--token` 优先于环境变量；上游 401 以结果文本返回不崩；未知工具 → -32603；stderr 只记工具名；无监听端口。仅协议观察：无 `readOnlyHint`/`destructiveHint`，工具错误不带 `isError: true`，声明了 `dotenv` 但未使用。未测：真实 token 成功路径/写命令/上传、真实 MCP 客户端、Windows/macOS |
| `@paperclipai/mcp-server` | 67,024 | 44 | clean (probed) | *2026.1221.0：Paperclip 的 MCP server，Paperclip REST API 的薄封装（npm；MIT；维护者 dotta、devinfoley；3,421 个版本，2026-04-07 创建、2026-12-22 发布；tarball 19,047 B，sha256 1a3ef268…，31 个文件；依赖 @modelcontextprotocol/sdk ^1.32.0（1.32.3）+ @paperclipai/shared 2026.1221.0 + zod ^4；仓库 paperclipai/paperclip，125,152 star，SECURITY.md 要求走 GitHub 私下漏洞报告）。纯 stdio（只用 `StdioServerTransport`，包内无 HTTP/SSE/监听/CORS 代码），启动即失败关闭：缺 `PAPERCLIP_API_URL` 或 `PAPERCLIP_API_KEY` → `Failed to start Paperclip MCP server: Error: Missing …`，退出 1。实测：`tools/list` 44 个工具（0 annotations、0 outputSchema）；API 密钥只以 `Authorization: Bearer <key>` 发往配置的 API 基址（自动补 `/api`；mock 上游 127.0.0.1:7999 看到 `GET /api/agents/me`、`GET /api/companies/<id>/issues`、`POST /api/issues` 带 `X-Paperclip-Run-Id`）；上游 401 以结果文本返回不崩；`connections_search`/`connection_request` 缺运行时 env（`PAPERCLIP_RUNTIME_TOOLS_*`）直接拒绝；未知工具与缺参数 → -32602 且 `isError: true`；`paperclipApiRequest` 拦字面 `..`（但 `/%2e%2e/<path>` 被 WHATWG URL 归一到同一主机 `/api` 上一层）；无监听端口；关 stdin 退出 0。仅协议观察：无 `readOnlyHint`/`destructiveHint`，API 错误不带 `isError: true`，serverInfo 版本写死 `0.1.0`，tarball 夹带测试文件与 map。未测：真实 API 写操作成功路径、真实运行时工具端点、真实 MCP 客户端、Windows/macOS |
| `@inkdropapp/mcp-server` | 739 | 19 | clean (probed) | *1.13.0：Inkdrop 的 MCP server，通往 Inkdrop 桌面应用本机 HTTP API 的 stdio 桥（npm；Apache-2.0；维护者 craftzdog；17 个版本，2025-03-07 创建、2026-12-22 发布；tarball 35,689 B，sha256 a99720e8…，31 个文件；依赖 @modelcontextprotocol/server ^2.6.0（2.6.0）+ @inkdropapp/protocol-utils + inkdrop-model + inkdrop-consts + ajv + zod ^4；仓库 inkdropapp/mcp-server，58 star，无 SECURITY.md）。纯 stdio（只用 `@modelcontextprotocol/server/stdio` 的 `serveStdio`，包内无 HTTP/SSE/监听/socket/CORS 代码），零监听端口。实测：`tools/list` 19 个工具（0 annotations、0 outputSchema）；凭据来自 `INKDROP_LOCAL_SERVER_URL` / `INKDROP_LOCAL_USERNAME` / `INKDROP_LOCAL_PASSWORD`，只以 `Authorization: Basic` 加 `Inkdrop-Agent-*` 头发往配置基址（mock 上游 127.0.0.1:7999 看到 `GET /books`、`GET /notes?...`、`GET /note:abc`、`POST /notes`、`POST /agent/session`，关 stdin 时 `DELETE /agent/session`）；上游 401 以 `isError: true` `Fetch error [401] Unauthorized` 返回不崩；未知工具 -32602，缺参数 `isError: true` 校验错误。仅配置观察：启动不校验（无 env 也能启动，工具调用报 `Invalid URL`；只设 URL 不设用户名密码会发 `Basic undefined:undefined`）；写工具无 readOnlyHint/destructiveHint。未测：真实 Inkdrop 应用本机服务、/files 上传与 read-file 二进制路径、resources/read、真实 MCP 客户端、Windows/macOS |
| `@listmonk-ops/mcp` | 339 | 147 | clean (probed) | *0.25.3：147 个工具的 Listmonk MCP server（npm；MIT；36 个版本，2026-12-18 发布；tarball 69,180 B，sha256 7ea34864…，144 个文件；bin listmonk-mcp → bin/listmonk-mcp.js，Bun 运行时，engines bun >=1.3.0；依赖 hono 4.13.23 + @modelcontextprotocol/sdk 1.32.2 + @listmonk-ops/{abtest,automation,common,openapi,operations}；仓库 imjlk/listmonk-ops，3 star，SECURITY.md 只收私下报告）。默认传输是 localhost:3000 的 HTTP（不是 stdio），每个请求先过 Host 护栏（只认回环，除非 MCP_HTTP_ALLOWED_HOSTS；外来 Host → 403 Forbidden host，/health 同样）、Origin 护栏（回环或 MCP_HTTP_ALLOWED_ORIGINS；外来与 `null` → 403 Forbidden origin）以及可选 MCP_HTTP_AUTH_TOKEN Bearer（逐请求；401 + WWW-Authenticate；只有 GET/HEAD / 与 /health 公开；编码或尾斜杠路径仍 401）。非回环绑定 fail-closed：`--host 0.0.0.0` 无令牌退出 1，缺任一白名单退出 1，无令牌配白名单 TypeError；令牌 + MCP_HTTP_ALLOWED_HOSTS + MCP_HTTP_ALLOWED_ORIGINS 齐全才绑 0.0.0.0，且错令牌/错 Host/错 Origin 仍 401/403。实测：`ss` 默认 `[::1]:7391`；147 个工具全带 annotations（readOnlyHint 67、destructiveHint 47、idempotentHint 117、openWorldHint 108）；无 Listmonk 凭据时 listmonk_ops_health / listmonk_status 可用、listmonk_get_lists 以 isError true 返回配置提示、未知工具 isError true；CORS 只反射回环/白名单源；`--stdio` 正常 147 工具、EOF 退出 0、无监听。备注：默认无令牌，本机进程可调用这些工具；回环源任意端口被信任属设计；运行时需要带 node:sqlite 的 Bun（本 VM bun 1.3.3 失败、1.5.0 正常；Node 拒绝运行）。未测：真实 Listmonk 凭据流程/写工具/媒体上传、Postgres webhook/sequence 存储、真实浏览器、Windows/macOS |
| `@mcp-abap-adt/sse` | 394 | 302 | not a finding (by design) | *26.5.14：mcp-abap-adt 家族的 SAP ABAP ADT HTTP+SSE 传输二进制（npm；license 字段 AGPL-3.0-only，仓库根 Apache-2.0；48 个版本，2026-12-10 发布；tarball 20,260 B，sha256 a404ad1f…，16 个文件；bin mcp-abap-adt-sse → bin/mcp-abap-adt-sse.js，node >= 22；依赖 @mcp-abap-adt/{lib,server-runtime,script-runs,responsible-rules,background-runs-memory} ^26.5.14 → 196 个包、108 MB；仓库 fr0ster/mcp-abap-adt，119 star、32 fork、10 个 open issue，根目录有 SECURITY.md）。必须带 `--system-type` 才启动（否则退出 1）；默认 `--sse-port=7391` → `ss` 仅 `127.0.0.1:7391`。每个 SSE `GET /sse` 必须带 `x-sap-*` 头（否则 400）；带 `x-mcp-destination` → 400；带任意 `x-sap-*` 即回 200 `text/event-stream` 与 `endpoint: /messages?sessionId=<uuid>`；`POST /messages` 无有效会话 → 400 `Invalid session`。不对 MCP 客户端做认证——SECURITY.md 写明，且 SSE server 不持有运维者 SAP 凭据（每个连接自带）；DNS 重绑定 Host/Origin 护栏是可选的（`--sse-enable-dns-protection` + `--sse-allowed-hosts`/`--sse-allowed-origins`），配置不全直接退出 1；开启后外来 Host → 403 Invalid Host header（精确匹配、含端口），外来 Origin 与 `null` → 403 Invalid Origin header，白名单 Host/Origin → 200；`--sse-host 0.0.0.0` 不开护栏时无警告启动并接受外来 Host/Origin。实测：无任何 CORS 头（OPTIONS 仅回 200 Allow）；`/mcp/health` 匿名 200（版本号、活跃会话数）且在护栏之外；畸形 JSON → 400 Express 栈页；302 个工具、0 个 annotations；initialize 协议 2025-03-26、serverInfo mcp-abap-adt-sse 26.5.14；未知工具 → isError true -32602；`GetPackageContents {}` → 参数校验 isError；带 `package_name` → 向调用者给的 `x-sap-url` 发 2 次 GET（`/sap/bc/adt/core/discovery`、`/sap/bc/adt/discovery`，Basic 认证），mock 404 → isError true `{}`；同一会话的 POST 带另一个 `x-sap-url` 仍按 sessionId 路由。未测：真实 SAP 系统与凭据、TLS 选项、--state-idle-minutes/--conf、真实浏览器、Windows/macOS、同仓其他二进制（@mcp-abap-adt/http、compact-*、stdio mcp-abap-adt） |
| `@bookmarkdown/mcp-server` | 64 | 21 | clean (probed) | *0.7.1：BookMarkdown 守护进程——`127.0.0.1:38472/mcp` 上的 MCP Streamable HTTP 强制 Bearer 令牌，同端口只限回环的设置页（同源 + CSRF、CSP），以及 `127.0.0.1:38471` 上面向 Chrome 扩展的 WebSocket 桥（npm；MIT；10 个版本，2026-11-29 发布；tarball 86,900 B，sha256 c4cf0221…，79 个文件；bin bookmarkdown-mcp-server → ./dist/cli.js，node >= 22.23.3；依赖 @modelcontextprotocol/node 2.1.0、@modelcontextprotocol/server 2.1.0、ws、zod；仓库 bookmarkdown/mcp-server，0 star，无 SECURITY.md）。首次启动写出配置目录 0700 + config.json 0600，内有随机 64 位十六进制 mcpToken 与 bridgeToken。实测：`ss` 仅 `127.0.0.1:38472` 与 `127.0.0.1:38471`；设置页 `GET /` 200 带 CSP `default-src 'none'; frame-ancestors 'none'`，`Host: evil.example` / `Origin: http://evil.example` → 403，`/api/status` 剥离令牌，`GET /api/secrets` → 404，POST 无 CSRF → 403，带 CSRF+Origin+JSON → 200 并保存 `maxConnections` 8→4（`pendingChanges`、`restartRequired`），`text/plain` → 415；`/mcp` 无认证或错令牌 → 401 + `WWW-Authenticate: Bearer`，`initialize` 200 `protocolVersion 2025-03-26`、`serverInfo bookmarkdown-mcp-server 0.7.1`，`tools/list` 21 个工具（5 个 readOnlyHint、6 个 destructiveHint、3 个写工具、7 个无注解），`tools/call` 未知工具 → `-32602`，`devices.list` → `isError:true` `EXTENSION_NOT_CONNECTED`，带对令牌的 evil `Host`/`Origin` → 403，`GET /mcp` → 405 `Allow: POST`，`/other` → 404，`text/plain` → 415，坏 JSON → 400 `-32700`。WS 桥：无 Origin / http Origin / 过短 chrome-extension Origin / `Host: evil.example` / 路径 `/x` 的升级 → 403；错令牌 → `unauthorized`，`protocolVersion "1"` → `unsupported-protocol-version`，`extensionId` ≠ Origin ID → `extension-id-mismatch`，错 `appId` → `unsupported-client`，二进制帧 → `invalid-hello`，`mode:"probe"` → 探测 ack 不注册；合法 `hello` 注册后 `devices.list` 显示在线；声明了 `browser.countOpenTabs` 的请求帧到达扩展侧，不回复 → 5014 ms 后 `REQUEST_TIMEOUT`；断开 → offline。启动拒绝（退出 1）：过短 MCP/桥令牌、`BOOKMARKDOWN_LAN_ENABLED=maybe`、有证书无密钥、`BOOKMARKDOWN_MCP_PORT=abc`、无 LAN 时 `BOOKMARKDOWN_WS_HOST=0.0.0.0` 或 `8.8.8.8`、损坏配置（不被覆盖）、符号链接配置。LAN 模式（`BOOKMARKDOWN_LAN_ENABLED=true`，7391/7392）→ `ss` 显示 0.0.0.0:7391 与 0.0.0.0:7392；`Host: 10.0.0.5` / 无端口 / evil → 403；设置页仍只限回环（LAN IP 访问 403）；从 VM LAN IP 访问 `/mcp` → 403（169.254.x 链路本地，非 RFC1918——VM 因素）；WS 回环 101、LAN IP 403。守护进程在跑时 `stdio` 模式转发到 http://127.0.0.1:38472/mcp（stdout 2 行纯 JSON-RPC，rc 0）。未测：真实 Chrome 扩展、真实 RFC1918 局域网对端、TLS/WSS、Windows/macOS、`BOOKMARKDOWN_EXTENSION_IDS` 白名单拦截、连上真实扩展后的 bookmarks/tags 工具调用、跨重启的令牌轮换流程 |
| `dg-lab-mcp` | 43 | 16 | **finding (medium)** | *1.4.0：DG-LAB 设备控制 MCP server（npm；MIT；8 个版本，2026-01-15；tarball 208,665 B，sha256 d5f02381…，48 个文件；依赖 express、uuid、ws；bin dg-lab-mcp → dist/cli.js，node >= 18；仓库 admilkjs/sse-dg-lab，3 star，无 SECURITY.md）。`cli.ts` 在未设 `MCP_TRANSPORT` 时强制成 `stdio`（README 表格写默认 `sse`），所以裸跑是 stdio 外加一个监听 `*:3323` 的独立 WebSocket 桥。按文档设 `MCP_TRANSPORT=sse` 或 `http`（README 的 Claude Desktop 示例传 `sse`）后，`app.listen(config.port)` 不带 host 参数 → **`*:3323`**（ss：http 为 `*:7391`、sse 为 `*:7392`，默认 3323），所有响应（含 `OPTIONS`）都带 `Access-Control-Allow-Origin: *`（`Allow-Methods: GET, POST, OPTIONS`、`Allow-Headers: Content-Type`），且无凭据、不查 Origin、不查 Host、无 HOST 变量。实测：带 `Host: evil.example` + evil `Origin` 的 `GET /health` → 200 `ACAO: *`；`OPTIONS /rpc` 预检 → 200 `OK`；`POST /rpc initialize` → 200 协议 2024-11-05、`serverInfo dg-lab-mcp-server 1.0.0`；`tools/list` → 16 个工具，0 annotations；`Host: evil.example` → 同样 200；`tools/call dg_connect` → deviceId + qrCodeUrl `ws://<lan-ip>:7391/<controllerId>`；从 VM 非回环地址得到同样应答；sse 模式 `GET /sse` → 200 `endpoint /message?sessionId=<uuid>`，`POST /message` → 202，回包在流上（16 个工具），缺/假 sessionId → 400；坏 JSON → 400 Express HTML 栈页；用 ws 模拟已绑定 APP（evil Origin 被接受）后，evil Origin 的 `tools/call dg_list_devices` → deviceId，`dg_set_strength {"channel":"A","mode":"set","value":42}` 与 `dg_send_waveform` → APP 收到 `strength-1+2+42`、`pulse-A:["0a0a0a0a0000000a"]`，`dg_disconnect` → `break 209`；默认 stdio：stdout 2 行 JSON-RPC，ss → `*:7393` / 默认 `*:3323` 仅 WS（普通 GET → 426），evil Origin ws 被接受，绑未知控制器 → 401；6 组坏配置均退出 1 —— 已提 issue admilkjs/sse-dg-lab#19 —— 见 `findings/dg-lab-mcp.transport.txt`* |
| `openapi-mcp-generator` | 15,247 | — | not a finding (by design) | *5.1.0：把 OpenAPI 3.x 文档生成 stdio / web（SSE）/ streamable-http / cloudflare-worker 四类 MCP server 项目的生成器 CLI（npm；MIT；2025-03-09 起 21 个版本，5.1.0 于 2026-12-29 发布；tarball 656,358 B，sha256 05648802…，81 个文件；bin openapi-mcp-generator → bin/openapi-mcp-generator.js，node >= 22.19；依赖 commander、openapi-types、@apidevtools/swagger-parser；仓库 harsha-iiiv/openapi-mcp-generator，654 star、94 fork，根目录 SECURITY.md 只收私下报告；历史公告 #67、#68 已在 4.0.0 修复）。生成的 Node HTTP server 用不带 hostname 的 `serve({ fetch: app.fetch, port })` → **`*:port`**（ss：streamable-http `*:7391`、bearer `*:7392`、web `*:7393`），启动日志却写 `http://localhost:<port>`；所有响应带 `Access-Control-Allow-Origin: *`（预检 204 反射请求头与方法）；无 `--host` 选项；不校验 Host。`/mcp`（或 `/sse` + `/api/messages`）上常开 Origin 护栏：恶意 Origin、`null`、`http://localhost.evil.example`、`http://127.0.0.1.evil.example` → 403 `-32000`；回环 Origin（任意端口）与不带 Origin 的请求放行。`--inbound-auth bearer` 需显式开启：未配 `MCP_AUTH_TOKEN` 时所有 `POST /mcp` 返回 503 `-32001`（fail closed）；配了令牌后，无头/错令牌/Basic/前缀 → 401 + `WWW-Authenticate: Bearer realm="mcp"`，正确 → 200；`/health` 保持公开。demo spec 声明了 `securitySchemes`，生成期打印了无鉴权警告。3 个工具全带 annotations；`tools/call listPets` → 上游收到带服务端 X-API-Key 的 `GET /pets?limit=1`；从 VM 非回环地址 `tools/call createPet` → 上游收到 `POST /pets`（不开 bearer 时局域网匿名调用者会花掉服务端的 key）。SECURITY.md 写明 “HTTP transports are public unless generated with `--inbound-auth bearer`”——属设计；仅有观察项（无 host 选项、日志写 localhost 与监听不符、spec 无安全方案时不给警告）—— 见 `findings/openapi-mcp-generator.transport.txt`* |
| `@perplexity-ai/mcp-server` | 129,276 | 5 | clean (probed) | *1.5.0：Perplexity 官方 MCP server（npm；MIT；2025-10-07 起 30 个版本，1.5.0 于 2026-11-25 发布；tarball 25,748 B，sha256 095e3a62…，16 个文件，node >= 18；bin perplexity-mcp → dist/index.js 为 stdio，另有 HTTP 入口 dist/http.js；依赖 @modelcontextprotocol/sdk、cors、express、undici、zod；仓库 perplexityai/modelcontextprotocol，2,723 star、406 fork，根目录 SECURITY.md 只收私下报告）。默认 `dist/http.js` 只绑 **127.0.0.1:7391**（LAN 地址访问 → connection refused；日志 “listening on http://127.0.0.1:7391/mcp”“allowed origins: (none…)）；缺 `PERPLEXITY_API_KEY` 退出 1。Host 白名单先执行：`Host: evil.example`、`127.0.0.1:9999`、`localhost.:7391` → 421 `-32000 Misdirected request`；`localhost:7391`、`LOCALHOST:7391`、裸 `localhost` → 200。CORS 全拒：`Origin: http://evil.example`、`null`、`http://localhost:7391`、`http://127.0.0.1:7391`、`OPTIONS /mcp` 恶意 Origin → 403 `-32000 Origin not allowed` 且不带 ACAO；无 Origin → 200 JSON `protocolVersion 2025-03-26`、`serverInfo ai.perplexity/mcp-server 1.5.0`；无状态；`PUT /mcp` 405；`POST /mcp/` 可用；`GET /mcp` 打开空闲 `text/event-stream`；`DELETE /mcp` 200；畸形 JSON → 400 Express 开发模式 HTML 栈页。5 个工具（`perplexity_ask/research/reason/search/context`）全带 readOnlyHint+openWorldHint、idempotentHint false、destructiveHint false；`tools/call perplexity_search` → 200，mock 上游收到 `POST /search` 且带服务端 `Authorization: Bearer pplx-test-c316`、`X-Source: pplx-mcp-server`、`UA perplexity-mcp/1.5.0`。显式外绑 `BIND_ADDRESS=0.0.0.0` 会打印警告，白名单默认下 LAN 的 `Host` / `Origin` 仍 421（但 LAN 调用者自设 `Host: localhost:7392` 仍可 `tools/call` → 200；SECURITY.md 已写明无入站鉴权）；配 `ALLOWED_HOSTS` + `ALLOWED_ORIGINS=https://app.example,null` 后放行的 Origin 被反射（`ACAO: https://app.example` / `null`），恶意 → 403，未列入的 LAN Origin → 403。SECURITY.md：“It does not authenticate inbound callers”；npm 脚本名叫 `start:http:UNSAFE-public`。仅有观察项（畸形 JSON 栈页、X-Powered-By、裸回环主机名任意端口放行）—— 见 `findings/perplexity-ai-mcp-server.transport.txt`* |
| `harness-mcp-v2` | 8,181 | 11 | clean (probed) | *3.2.47：Harness 官方 MCP server（npm；MIT；2026-03-06 起 98 个版本，3.2.47 于 2026-12-22 发布；解包 31.5 MB、1,111 个文件，sha256 e09da2aa…；bin harness-mcp-v2 → build/index.js 为 stdio，`http` 子命令是会话式 Streamable HTTP server；依赖 express 5、hono、@modelcontextprotocol/{node,server,express}、jsonwebtoken、redis；仓库 harness/mcp-server，125 star、118 fork、27 个 open issue，无 SECURITY.md，2026-12-29 有推送）。默认 `http` 只绑 **127.0.0.1:7391**（ss；LAN 地址 → connection refused；HOST 默认 127.0.0.1），启动时警告未设 HARNESS_MCP_AUTH_TOKEN（single-user 回环默认开放）；缺 HARNESS_API_KEY → 退出 1；HARNESS_BASE_URL 必须 HTTPS，除非 HARNESS_ALLOW_HTTP=true。Host 白名单（SDK localhostHostValidation）最先执行：`Host: evil.example`、`localhost.:7391` → 403 `-32000 Invalid Host`；`127.0.0.1:9999`、裸 `localhost`、`LOCALHOST:7391`、`[::1]:7391` → 200。CORS：外部 `Origin`（evil.example、`null`）拿到回落 `ACAO: http://127.0.0.1:7391`（从不 `*`、从不回显）+ `Vary: Origin`；回环任意端口（`http://localhost:9999`）与 `https://mcp.harness.io` 被回显；服务端自身不拒绝 Origin。会话流程：`initialize` → 200 SSE、`mcp-session-id`、`protocolVersion 2025-03-26`；11 个工具（`harness_list/get/create/update/delete/execute/diagnose/search/describe/status/schema`）11/11 带注解；`GET /mcp` SSE 200；`DELETE /mcp` 200，之后 404 Session not found；畸形 JSON → 400 Express 开发模式 HTML 栈页；text/plain → 415；缺 Accept → 406；PUT /mcp → 404。`HOST=0.0.0.0` 且无 HARNESS_MCP_AUTH_TOKEN → fatal 退出 1；带令牌（精确 `Bearer <token>`，否则 401 `-32001 Unauthorized`；/health 与 OPTIONS 豁免）后启动，打印 0.0.0.0 DNS-rebinding 警告，未设 HARNESS_MCP_ALLOWED_HOSTS 时无 Host 校验（设了则外部 Host → 403）；`HARNESS_MCP_ALLOW_UNAUTHENTICATED_HTTP=true` 是写入文档的豁免。`tools/call harness_list` 打向 mock 上游时带 `x-api-key: <运维方 key>`、`Harness-Account`、`User-Agent: harness-mcp-server/3.2.47`。仅有观察项（服务端不拒 Origin、回环任意端口回显、栈页、X-Powered-By、/health 开放）—— 见 `findings/harness-mcp-v2.transport.txt`* |
| `@decap/cli` | 14,845 | — | not a finding (by design) | *0.2.1：Decap CMS 命令行（npm；MIT；2026-10-08 起 8 个版本，0.2.1 于 2026-12-16 发布；9 个文件，解包 334,123 B，sha256 9c5c8bf8…；bin decap → dist/cli.cjs；依赖 express、cors、joi、zod、@modelcontextprotocol/sdk；仓库 decaporg/decap-cms 的 packages/decap，19,519 star，SECURITY.md 只收私下报告）。`decap mcp` 是纯 stdio MCP server（StdioServerTransport；工具有注解；不开端口）；`decap dev` 是本地 CMS 代理：**完全没有鉴权**（README 第 33 行 + 非回环绑定时的启动警告），属设计。默认 `decap dev --port 7391`：ss 127.0.0.1:7391 + [::1]:7391；LAN 地址 → connection refused；POST /api/v1 {"action":"info"} 无 Origin / localhost 系 Origin → 200 并回显匹配 ACAO；`Origin: evil.example` / `null` / `sub.localhost` / `127.0.0.1.evil.example` → **403** Origin is not allowed；`Host: evil.example` / `0.0.0.0:7391` / `127.0.0.1.nip.io` → **403** Host is not allowed，回环名（127.0.0.1:9999、localhost、[::1]:7391、LOCALHOST、evil.localhost）→ 200；预检 localhost Origin → 204 回显；evil → 403；畸形 JSON → 400 Express HTML 栈页。`BIND_HOST=0.0.0.0`（7392）：警告 "The proxy has no authentication: anyone who can reach 0.0.0.0:7392 can read and write files…"；LAN info → 200；外部 Origin 仍 403（默认 localhost 正则）；非回环绑定时 Host 护栏关闭；`ORIGIN=*`（7393）→ 任意 Origin 都得 ACAO *（显式选择）。`decap login` 回调：listen(0,'127.0.0.1')，24 字节 state 先校验，5 分钟超时。仅有观察项 —— 见 `findings/decap-cli.transport.txt`* |
| `@vuetify/mcp` | 4,886 | 28 | clean (probed) | *0.12.3：Vuetify 官方 MCP server（npm；MIT；2025-05-08 起 29 个版本，0.12.3 于 2026-12-29 发布；97 个文件，解包 613,373 B，sha256 ea6814c1…；bin mcp → bin/cli.js；依赖 zod、dotenv、octokit、@modelcontextprotocol/sdk；仓库 vuetifyjs/mcp，116 star，无 SECURITY.md）。默认 stdio；`--transport http`（默认 host `localhost`、端口 3000、路径 `/mcp`）：ss 只有 127.0.0.1:7391，LAN → connection refused；`POST /mcp` initialize → 200 SSE（protocolVersion 2025-03-26）；`Origin: evil.example` / `null` / `sub.localhost:5173` / 后缀伪装 → **403** Forbidden 且无 ACAO；localhost:5173 / 127.0.0.1:9999 与文档写明的 claude.ai / cursor.com / mcp.vuetifyjs.com → 200 并回显匹配 ACAO + Vary；预检 204 回显，evil → 403。`/one`：initialize / tools/list / One 工具调用无 token → **401** + WWW-Authenticate resource_metadata；38 个工具全有注解；伪造 Bearer 能过闸门、调用时由上游返回 Invalid Token；公开 `/mcp` 28 个工具全有注解，One 工具不注册在那里。`--host=0.0.0.0`：LAN initialize（无 Origin）→ 200，LAN 带 evil Origin → 403（Origin 护栏仍在；不校验 Host）。仅有观察项 —— 见 `findings/vuetify-mcp.transport.txt`* |
| `@mozilla/firefox-mcp` | 3,403 | 37 | not a finding (by design) | *0.11.2：Mozilla 官方 Firefox 浏览器自动化 MCP server（npm；MIT OR Apache-2.0；2026-11-18 起 5 个版本，0.11.2 于 2026-12-04 发布；15 个文件，解包 1,198,066 B，sha256 1610f703…；bin firefox-mcp → dist/index.js；仓库 mozilla/firefox-mcp，717 star，SECURITY.md → Bugzilla）。纯 stdio（`new StdioServerTransport()`；yargs 里没有 `--transport`/`--port`/`--host`；dist/index.js 无 http.createServer）；initialize/tools/list 期间 `ss` 保持 19 个监听；37 个工具，35 个有注解（2 个无注解：clear_downloads、set_download_behavior）。调工具时拉起的子进程：geckodriver 0.37.1 监听 `127.0.0.1:<port>`，firefox 162.0.2 `--marionette --remote-debugging-port <p> --remote-allow-hosts localhost` 只绑 `127.0.0.1`（LAN → connection refused）。触发的探针：`new_page` 抓取了回环 URL（`net.ssrf_localhost`）——浏览器自动化 server 的本职，与 `@mozilla/firefox-devtools-mcp` 同类；无传输面问题 —— 见 `findings/firefox-mcp.transport.txt`* |
| `@tableau/mcp-server` | 8,401 | 18 | clean (probed) | *8.2.4：Tableau 官方 MCP server（npm；Apache-2.0；2025-09-16 起 61 个版本，8.2.4 于 2026-12-10 发布；18 个文件，解包 17,448,120 B，sha256 c141893f…；bin tableau-mcp-server → build/index.js，node >= 22.7.5；仓库 tableau/tableau-mcp，393 star，SECURITY.md → sfdc.co/SubmitVuln）。默认 stdio（没设 SERVER → 退出码 1）；`TRANSPORT=http` 时没设 `OAUTH_ISSUER` 就拒绝启动，除非 `DANGEROUSLY_DISABLE_OAUTH="true"` 或 `AUTH=passthrough`；启用 OAuth 后 `/tableau-mcp` 强制校验 Bearer（401 + 带 scope 的 WWW-Authenticate，伪造 Bearer 401 invalid_token，SSE GET 401，经 LAN IP 也是 401）。HTTP 绑全网卡（`HTTP_HOST` 默认空；端口默认 3927，取自 `PORT`）；默认 CORS 把任意 Origin（含 `null`）回显并带 `Access-Control-Allow-Credentials: true`；不校验 Host 头；`DANGEROUSLY_DISABLE_OAUTH=true` + PAT 在 `*:7393` 上无鉴权返回 200，但会打 ⚠️ 警告且文档写明仅供测试；passthrough 读 `x-tableau-auth` 头或 `workgroup_session_id` cookie。均属观察项，无鉴权绕过 —— 见 `findings/tableau-mcp.transport.txt`* |
| `@public-ui/mcp` | 3,534 | 6 | **finding (low)** | *5.0.0：KoliBri 的 MCP server（npm；EUPL-1.2；2025-10-11 起 169 个版本，5.0.0 于 2026-12-24 发布；26 个文件，解包 4,242,201 B，sha256 3a16ed0c…；bin kolibri-mcp → dist/cli.cjs，只走 stdio；仓库 public-ui/kolibri，296 star，无 SECURITY.md）。另带 `dist/mcp.mjs`/`dist/mcp.cjs`：文档写明的“Self-Hosted HTTP Server”（`node dist/mcp.mjs`）——`app.listen(port)` 不传 host → `*:3000`，`POST /mcp` 无鉴权（6 个只读工具，读内置文档），接受 `Host: evil.example` 与 `Origin: evil.example`/`null`（无 CORS 头，浏览器 fetch 被拦但 DNS 重绑定可触达），经 LAN IP 200；没有绑地址选项。stdio 模式还在 JSON-RPC 回复前往 stdout 写 2 行日志（`src/templates/index.ts` L44/L51 console.log）——SDK 客户端报 2 次 SyntaxError 但仍能连上。—— 已提 issue public-ui/kolibri#12101 —— 见 `findings/public-ui-mcp.transport.txt`* |
| `@instantdb/mcp` | 13,709 | 7 | **finding (medium)** | *1.0.67：InstantDB 的 MCP server（npm；Apache-2.0；2025-06-06 起 3,117 个版本，1.0.67 于 2026-08-31 发布；解包 175,870 B，sha256 b249c3c6…；bin instant-mcp → dist/index.js，默认 stdio；仓库 instantdb/instant，10,591 star，无 SECURITY.md）。`SERVER_TYPE=http` 时跑自托管 OAuth 2.1 代理：`/mcp` 与旧 `/sse` 都要 bearer（无则 401），DCR + PKCE，默认绑 `localhost`（只有 `IN_FLY` 才 0.0.0.0），无 CORS 头，不校验 Host。但 `POST /oauth/redirect-from-start` 与 `GET /oauth/external-redirect` 对攻击者可控的 `clientToken`/`state` 调 `crypto.timingSafeEqual` 没先比长度：Express 4 的 async 处理函数里抛 RangeError → 未处理 rejection → **进程退出**（无需凭据；自己的 DCR 客户端 + `/authorize` cookie 即可）；已发布 1.0.67 还把 `client_name` 未转义插进 `/oauth/start`（main 已在 #2928 修，尚未发版）。—— 已提 issue instantdb/instant#2967 —— 见 `findings/instantdb-mcp.transport.txt`* |
| `@upload-post/mcp` | 2,909 | 149 | clean (probed) | *0.48.0：Upload-Post 官方社媒发布 MCP server（npm；MIT；2026-07-09 起 59 个版本，0.48.0 于 2026-12-27 发布；300 个文件，解包 2,170,274 B，tarball 507,325 B，sha256 986d5ff0…；bin upload-post-mcp → dist/index.js，node >= 20；依赖 zod、axios、form-data、upload-post、@modelcontextprotocol/{core,node,server}；仓库 Upload-Post/upload-post-mcp，25 star、6 个 open issue，无 SECURITY.md，维护者在 #66 说明已开启私下漏洞报告）。默认 stdio（`UPLOAD_POST_API_KEY` 来自环境变量）；`--http` 需显式开启，`httpServer.listen(port)` 不传 host → `*:7424`（日志写 0.0.0.0），`/mcp` 不带 CORS 头。每个 `/mcp` 请求都要 `ApiKey`/`Bearer`：明文 key 首次向 `GET {baseUrl}/uploadposts/me` 校验并缓存（401 invalid_api_key），OAuth `up_oauth_…` 令牌走线上 introspect（仅设了 OAUTH_* 才启用 OAuth）；`Origin` 不在白名单（claude.ai、claude.com、chatgpt.com、app.upload-post.com、任意端口的 localhost/127.0.0.1、OAUTH_EXTRA_ALLOWED_ORIGINS）→ 鉴权前就 403 `origin_not_allowed`（含 OPTIONS）；会话 id `s1.<payload>.<hmac>` 有 HMAC 签名（先比长度再 timingSafeEqual）并绑定密钥指纹——无 Authorization → 401，换 key 或改签名 → 404 Session not found，靠重放 initialize 重建；同一来源 300 秒 20 次 401 → 429 `too_many_failed_auth` + Retry-After 30（已通过校验的 key 仍放行）；请求体 10 MB → 413、text/plain → 415、坏 JSON → 400、initialize 64 KB 上限；请求处理函数有 try/catch → 500，进程级有 unhandledRejection/uncaughtException 兜底；`/healthz` 恒 `{ok:true}`；`/health` 只对未经代理的回环对端显示统计；`/` → 301 到 upload-post.com/mcp；未设 OAUTH_* 时 OAuth 端点 404；149 个工具。仅有观察项：`Host: evil.example` 被接受（不校验 Host）、无 `--host` 选项（总是 0.0.0.0）、`/.well-known/glama.json` 公开维护者邮箱、本地开发有意放行 localhost 任意端口 Origin。 —— 见 `findings/upload-post-mcp.transport.txt`* |
| `simple-dynamsoft-mcp` | 2,343 | 16 | **finding (low)** | *7.9.10：带试用 license 与测试图工具的 Dynamsoft 文档/示例 MCP server（npm；MIT；2026-01-14 起 166 个版本，7.9.10 于 2026-12-25 发布；131 个文件，解包 1,773,874 B，tarball 1,159,305 B，sha256 90bef6cb…；bin simple-dynamsoft-mcp → src/index.js，node >= 18；仓库 yushulx/simple-dynamsoft-mcp，2 star、5 个 open issue，无 SECURITY.md）。默认 stdio；`--transport http` 需显式开启，监听 `127.0.0.1:3333`（`--host` 是自由字符串，不校验）——整个处理函数（`src/server/transports/http.js` L20-112）只检查路径名和就绪状态，从不读 `Host`、`Origin`、`Authorization`，`StreamableHTTPServerTransport({sessionIdGenerator: undefined})` 未开 DNS 重绑定防护。探针 `/tmp/c325/probe.py`：`POST /mcp` initialize 带 `Origin: https://evil.example` 或 `Host: evil.example:7426` → **200** SSE（simple-dynamsoft-mcp 7.9.10），无 `Access-Control-Allow-Origin`；`OPTIONS` → 405；`tools/list` → **16 个工具** = 7 文档 + 5 license（`prepare_trial_license`、`get_trial_license`、`get_license_guide`、`describe_license`、`get_trial_page_url`）+ 4 测试图生成器；无凭据 `tools/call get_license_guide` 直达处理函数。license 工具在 HTTP 模式默认开（`register-license-tools.js` L57-63：除 off/false/0/no 外一律 on），而注释明说共享 HTTP 部署不应让调用方在主机弹浏览器；`get_trial_license` 返回完整缓存密钥，`prepare_trial_license` 在主机打开 portal 登录浏览器。PR #252（2026-12-24 合并）只在 deploy-aca.yml / infra/main.bicep / self-hosting.md 里设了 `MCP_LICENSE_TOOLS=off`。DNS 重绑定后的网页与 `http://127.0.0.1:3333/mcp` 同源，可触达全部 16 个工具；`--host 0.0.0.0` 会把同一套开放端点暴露给局域网。未调用 license 工具；stdio 模式不受影响。—— 已提 issue yushulx/simple-dynamsoft-mcp#256 —— 见 `findings/simple-dynamsoft-mcp.transport.txt`* |
| `mcp-server-gsc` | 9,286 | 15 | clean (probed) | *0.4.0：Google Search Console MCP server（npm；MIT；2024-12-04 起 6 个版本，0.4.0 于 2026-11-24 发布；20 个文件，解包 127,933 B，tarball 36,296 B，sha256 acb69fcf…；bin mcp-server-gsc → dist/index.js，node >= 18；依赖 hono、@hono/mcp、@cloudflare/workers-oauth-provider、@modelcontextprotocol/sdk、googleapis、google-auth-library、zod；仓库 ahonn/mcp-server-gsc，298 star，2 个 open（issue #20、PR #21），无 SECURITY.md）。CLI 只有 stdio（无 --transport/--port/--host；缺凭据退出 1）。用保存的令牌做 stdio 握手：mcp-server-gsc 0.4.0、protocolVersion 2025-06-18、tools+prompts、15 个只读工具（均 readOnlyHint/idempotentHint/openWorldHint）、3 个 prompt、resources → -32601；设 GSC_ALLOW_WRITE=true → 19 个工具（+ submit_sitemap、delete_sitemap、add_site、delete_site）。`auth login` 是唯一开套接字的路径：127.0.0.1:<临时端口>/oauth2callback，state 为 randomBytes(24) 的 48 位十六进制，PKCE S256，5 分钟超时，令牌文件 0600、目录 0700。回调探测：GET / → 404，缺/错 state → 无论 GET/POST/OPTIONS 及带 Host: evil.example + Origin: https://evil.example 都 400 Invalid state，/oauth2callback/../ → 404，正确 state 但不带 code → 400 且登录中止退出；没有任何 Access-Control-* 头。另有一套 Cloudflare Worker 构建（wrangler.toml main 为 src/remote.ts）：client id/secret、OAUTH_KV、ALLOWED_EMAILS 没配全时 /mcp → 500 OAuth is not configured；配全后走 OAuthProvider（scope gsc、access 3600 秒、refresh 30 天），handleMcpRequest 每次调用重查 ALLOWED_EMAILS → 403，校验 Google ID token 的 iss/aud/exp/nonce/email_verified，同意页 HTML 转义。仅有观察项：回调不查 Host/方法（靠 state 把门）；Worker 的 /mcp CORS 未设 CORS_ORIGIN 时默认 *（要 bearer、非凭据模式）；client_secret 存在 0600 令牌文件里。未测：真实 Google 同意/换令牌、真实 API 调用、Worker 实际部署。 —— 见 `findings/mcp-server-gsc.transport.txt`* |
| `@executeautomation/playwright-mcp-server` | 9,984 | 33 | **finding (low)** | *1.0.12：ExecuteAutomation 的 Playwright 浏览器自动化 MCP server（npm；MIT；2024-12-05 起 25 个版本，1.0.12 于 2025-12-12 发布；83 个文件、解包 250,507 B、tarball 52,013 B，sha256 dcf4bc8e…；bin playwright-mcp-server → dist/index.js；依赖 express、cors（未用）、@modelcontextprotocol/sdk 1.24.3、playwright 1.57.0；仓库 executeautomation/mcp-playwright，5,685 star、37 个 open issue + 16 个 open PR，无 SECURITY.md，最后推送 2025-12-13）。默认 stdio 不开套接字（33 个工具，含 playwright_evaluate、playwright_navigate、playwright_get/post/put/patch/delete）。`--port <n>` 需显式开启；MCP 主体只绑 `127.0.0.1:<n>`（`dist/http-server.js` L174-176），但既不校验 `Origin` 也不校验 `Host`，也无凭据：带 `Host: evil.example` + `Origin: https://evil.example` 的 `GET /mcp` SSE → 200 endpoint 事件；带 `Origin: https://evil.example`（或 `Host: evil.example`）的 `POST /mcp?sessionId=…` initialize → **202 Accepted**，结果经 SSE 返回（`playwright-mcp 1.0.11`，protocolVersion 2025-03-26）；`tools/list` → 33 个工具；`OPTIONS /mcp` → 200 `Allow: GET,HEAD,POST`，无 `Access-Control-*`；`text/plain` → 400；未知会话 → 400。`new SSEServerTransport(endpoint, res)` 未传 options，SDK 1.24.3 的 `enableDnsRebindingProtection` 保持 false；`cors` 依赖从未被 import。HTTP 模式还会启动第二个 Express 监听（`startMetricsCollection(0)` → `dist/monitoring/system.js` L154 不带 host 的 `app.listen(port)`）：`ss` 显示 `LISTEN *:33877`，从 127.0.0.1 和局域网地址访问 `/health` `/metrics` `/ready` 均 200、无鉴权（堆/rss 内存、运行时长、requestCount），无 CORS 头——而横幅仍写着 “Not accessible from external networks”。观察项：1.0.12 包里 `serverInfo.version` 硬编码为 1.0.11；监控监听已被 #248 上报。未运行：任何工具调用（会启动浏览器）、真实浏览器重绑定。—— 已提 issue executeautomation/mcp-playwright#263 —— 见 `findings/playwright-mcp-server.transport.txt`* |
| `kano-agent-bridge-mcp` | 751 | 32 | clean (probed) | *0.1.1：Kano Agent Bridge 的 MCP/REST 端（npm；MIT；2026-12-25 起 3 个版本，0.1.1 于 2026-12-29 发布；50 个文件、解包 211,892 B、tarball 46,003 B，sha256 ef0e8c25…；bin kano-agent-bridge-mcp → dist/cli.js；依赖 ws、zod、@modelcontextprotocol/sdk ^1.25.0、kano-agent-bridge-protocol；仓库 flying2835-dev/kano-agent-bridge，4 star、0 open issue，无 SECURITY.md，2026-12-29 推送）。只绑回环的 Streamable HTTP + REST 桥（`server.listen(port, '127.0.0.1')`）；每个请求与 WS 升级都跑 `assertValidHost`（只认 127.0.0.1/localhost/::1，端口必须一致）；`/mcp` 与 `/api/v1/*` 再加 `assertValidCanvasOrigin`（回环或空 Origin）与 `assertMasterAuth`（时间恒定 Bearer；画布令牌被拒）；未配对 → 503 fail closed；只有显式 `--standalone`/`--allow-headless-without-kano` 才生成令牌；config.json 0600；不设任何 Access-Control-* 头。探针 tmp/c328/probe_out.txt：未配对——`ss` 仅 127.0.0.1:39231，health 200 `{ok,version,paired:false}`，Host 伪造 → 403，initialize → 503，Origin 伪造 → 403。已配对——无令牌 → 401，画布令牌 → 401，主令牌 initialize 200（SSE kano-agent-bridge 0.1.1，带会话 id），tools/list → 32 个工具，伪造 Origin 或 Host 时 initialize/tools/list/OPTIONS 均 403，局域网地址被拒。观察项：ORIGIN_FORBIDDEN 报错在 /mcp 上也写 /bridge/canvas；health 免鉴权（仅 3 个字段）；令牌明文存于 0600 config。未测：--stdio 代理端到端、WS 流程、写操作工具、其它系统/Node。—— 见 `findings/kano-agent-bridge-mcp.transport.txt`* |


- 第三份名录来自 npm registry 文本搜索（`/-/v1/search?text=mcp` 前 1,000 条）与账本做差：新增 26 行 —— 19 个 clean、7 个未测。它抓到了我们一直漏掉的最大下载量 MCP 包：`@playwright/mcp`（13,624,236/周，25 工具），以及 `@bytebase/dbhub`（866,784/周）、`@volcengine/kickart-open-mcp`（377,961）、`expo-mcp`（285,619）、`firecrawl-mcp`（176,613）、`@netlify/mcp`（133,143）、`@launchdarkly/mcp-server`（128,874）、`@kubb/mcp`（107,785）、`@hypic/retouchpro-mcp`（119,387）、`chatcut-desktop-mcp`（464,314，仅 macOS/Windows）和 15 个 `@transcend-io/*` 子包（11 个给假 `TRANSCEND_API_KEY` 即 clean、1 个要凭据、1 个超时）。此前的 top-100 是关键词/评分排序而非纯下载量——按文本搜索才能找到名字里不带 "mcp server" 的包。
- 又多了四个 transport 样本，全是护栏而不是漏掉的默认值：`@playwright/mcp --port` 只绑 `127.0.0.1`，外来 `Host` 回 `403`，不给 CORS；`@bytebase/dbhub --transport http` 绑 `0.0.0.0` 且默认无鉴权（启动时都打印），但外来 `Host`/`Origin` 回 `403`，CORS 只给 `http://localhost`；`firecrawl-mcp` 的 `HTTP_STREAMABLE_SERVER` 模式绑 `127.0.0.1` 且无凭据拒绝启动；`@launchdarkly/mcp-server` 的 SSE 默认 `127.0.0.1:2718`，非回环 `--host` 没有 `--auth-token` 拒绝启动。
- 未测桶多了七个：`expo-mcp`（要 `--dev-server-url`）、`chatcut-desktop-mcp`（npm `EBADPLATFORM`，仅 darwin/win32）、`netsapiens-mcp`（要 `NETSAPIENS_API_URL`）、`@imgly/codesign-mcp`（要登录或 `IMGLY_GATEWAY_API_KEY`）、`@transcend-io/mcp-server-inventory`（要 `TRANSCEND_API_KEY`）、`@transcend-io/mcp-server-dsr` 与 `@flightradar24/fr24api-mcp`（超时）。

- 第四轮扫同一份 npm 文本搜索名录，又入账 45 个 server（账本 296 → 341：28 clean、1 low finding、1 按设计、13 要凭据、1 起不来、1 超时）。新的 low finding 是 `@larksuiteoapi/lark-mcp`（20,812/周，飞书/Lark 官方 server）：显式 opt-in 的 `-m streamable` HTTP 模式只绑 `127.0.0.1`、也不发 CORS 头，但不校验 `Host`/`Origin`、也没有任何入站凭据——`initialize` 和 `tools/list`（19 个工具，含 `im_v1_message_create`、`docx_v1_document_rawContent`）对 `Host: rebind.evil.example` + `Origin: http://rebind.evil.example` 仍回 `200`，DNS rebinding 页面可借已配置的应用凭据驱动它；默认 stdio 模式是 clean 的（`findings/lark-mcp.transport.txt`）。又一个护栏样本：`@letoribo/mcp-graphql-enhanced`（59,747/周）在 opt-in 的回环 HTTP 模式下对外来 `Host`/`Origin` 回 `403`，`PORT` 导致绑 `0.0.0.0` 时启动打印无鉴权警告（`findings/mcp-graphql-enhanced.transport.txt`）；它的 `introspect-schema` 抓回环 URL 属按设计，与其他 GraphQL/浏览器客户端同类。裸 `npx -y` 就能跑的中小 clean：`opencode-mcp` 67 工具、`bambu-printer-mcp` 75、`comfyui-mcp` 41、`@cloudbase/cloudbase-mcp` 40、`@usejunior/docx-mcp` 34、`appium-mcp` 32、`@metamask/device-mcp` 29、`aiterm-mcp` 28、`@codescene/codehealth-mcp` 28、`@pecot/workflow-mcp` 21、`ssh-mcp` 16、`@google-cloud/storage-mcp` 15、`@coding-solo/godot-mcp` 14、`obsidian-mcp` 12（`serve --vault notes=<dir>`）、`korean-law-mcp` 10、`@cyanheads/pubmed-mcp-server` 9、`@google-cloud/cloud-run-mcp` 8、`12306-mcp` 8、`n8n-mcp` 7、`@missionsquad/mcp-discord` 7、`@tontoko/fast-playwright-mcp` 7、`@heroui/react-mcp` 6、`@funnest/charts-mcp` 6、`mcp-fetch-server` 6、`@dangahagan/weather-mcp` 6、`enarro-mcp` 5、`@qwen-code/node-repl-mcp` 2、`@sylphlab/pdf-reader-mcp` 1。

- 第五轮扫同一份 npm 文本搜索名录，又入账 65 个 server（账本 341 → 406：30 clean、1 medium + 1 low finding、2 按设计、17 要凭据、8 起不来、6 超时）。新的 medium finding：`@edgescaleai/cube-mcp` 0.4.0（4,764/周，52 工具）对未知工具名的 `tools/call` 返回普通 JSON-RPC result（`isError: false`，文本 `Unknown tool: …`），而不是 `-32602` 协议错误 —— 与 asana#69 同一类契约破坏；npm 元数据里的仓库 `edgescaleai/cube-mcp` 在 GitHub 是 404，暂时没有公开 tracker 可提（`findings/edgescaleai__cube-mcp.check.json`）。新的 low finding：`threejs-devtools-mcp` 0.5.0（9,255/周，69 工具）的 stdio 模式用不带 host 的 `httpServer.listen(port)` 启动 devtools 桥，于是默认绑 `*`（端口 `BRIDGE_PORT`，默认 9222，被占则随机），无 Host/Origin 校验、无 token —— 从机器局域网 IP 访问，`/__devtools_status` 与 `/bridge.js`（`Access-Control-Allow-Origin: *`）都回 200，无凭据 WebSocket 升级回 101，并且把全部路径代理给它自动探测到的 dev server（`findings/threejs-devtools-mcp.transport.txt`）；自动探针报的 `/mcp` 上 `transport.no_auth` 是沙箱环境假象（本机 8080 上的 Caddy 应答的），不计入。又两条探针命中记为 *not a finding（按设计）*：`@sellable/mcp`（230 工具；`load_csv_*` 读取调用方传入的 CSV 路径并回显表头）与 `@yoonion/mimi-seed-mcp`（248 工具；`naver_check_page` 抓取传进来的 URL）。只靠 `npx -y` 就 clean 的：`@productbrain/mcp` 16 工具、`figma-console-mcp` 30、`@pacedyn/mcp` 51、`health-plus-mcp` 72、`creatosaurus-apollo-mcp` 143、`@salesforce/b2c-dx-mcp` 44、`@wdio/mcp` 18、`@primer/mcp` 20、`@browserless.io/mcp` 23、`@google-cloud/observability-mcp` 13、`@discourse/mcp` 9、`@taptap/maker` 22、`document-mcp` 21、`@codedroid/mcp` 11、`mcp-local-rag` 9、`@primevue/mcp` 8、`mcp-gemini-app` 7、`time-mcp` 6、`@maildev/mcp` 5、`@mushi-mushi/mcp` 3、`notion-mcp-server` 3、`@react-aria/mcp` 3、`@baseline-ui/mcp` 4、`ag-mcp` 4、`@infineon/design-system-mcp` 4、`gemini-mcp-tool` 5、`@vibe/mcp` 9、`sample-aws-pricing-calculator-mcp` 10，以及要 `run` 子命令的 `@microsoft/postgres-mcp` 13。本批打包问题：`@eui/mcp` 的 ESM `main.js` 调用 `require`（`ReferenceError`）、`mcp-accessibility-scanner` 报 `ERR_PACKAGE_PATH_NOT_EXPORTED`、`@pecot/tools-mcp` 要求 Node 24、`@reddb-io/mcp` 预编译二进制要 GLIBC 2.38。
- 第六轮扫同一份 npm 文本搜索名录，又入账 73 个 server（账本 406 → 479：45 clean、1 low finding、3 按设计、11 要凭据、8 起不来、5 超时）。新的 low finding：`simple-loki-mcp` 0.0.9（3,034/周，3 工具）用 `server.tool(name, {schema}, handler)` 注册了 `query_loki`、`get_label_values`、`get_labels`，但没传 description 参数，三个工具的描述全是空字符串——模型无从挑选（`findings/simple-loki-mcp.check.json`；仓库 ghrud92/simple-loki-mcp，其 issue #9 已在说 README 对 logcli 的描述不实）。三条探针命中记为 *not a finding（按设计）*：`@accesslint/mcp`（`audit_live` 抓你给的 URL——无障碍/WCAG 审计工具，与 a11y-mcp-server 同类）、`@intlayer/mcp`（`intlayer-scan` 扫描你给的网站 URL——命中 `/robots.txt`、`/sitemap.xml`）、`@raultov/browser-control-mcp`（`navigate`、`open_tab`、`get_network_logs`——控制 Chrome/Firefox 的浏览器自动化 server）。只靠 `npx -y` 就 clean 的：`@sveltejs/mcp` 4 工具、`@agentmemory/mcp` 7、`@flop-labs/tclk-mcp` 17、`@piotr-agier/google-drive-mcp` 131、`@growthbook/mcp` 4、`@talonic/mcp` 8、`@nowline/mcp` 20、`@foldkit/devtools-mcp` 15、`ssh-mcp-pro` 46、`@nodatachat/mcp` 26、`@wp-playground/mcp` 17、`@groundbox/mcp` 38、`@agentistics/mcp` 106、`@nurvus/mcp` 8、`run402-mcp` 8、`adobe-premiere-pro-mcp` 5、`@togglhq/mcp` 3、`google-services-mcp` 60、`apick-mcp` 725、`@o3r/mcp` 4、`mcp-ssh-manager` 37、`caldav-mcp` 10、`kicad-mcp-pro` 25、`@odgrim/mcp-datetime` 4、`package-registry-mcp` 16、`@skyramp/mcp` 62、`@yawlabs/postgres-mcp` 26、`@sendora/mcp` 2、`@mastergo/magic-mcp` 15、`screenpipe-mcp` 35、`posterly-mcp-server` 75、`search1api-mcp` 14、`@sylphx/mcp` 43、`@fastly/mcp` 3、`@hyperdrive-eng/mcp-nodejs-debugger` 13、`mcp-swiss` 5、`computer-use-mcp` 1、`ue-mcp` 1、`mcp-graphql` 2、`howtocook-mcp` 5、`rftools-mcp` 27、`@heroui/native-mcp` 4、`@commercetools/nimbus-mcp` 7、`@patternfly/patternfly-mcp` 2，以及握手成功但工具列表为空的 `@getmarrow/mcp`（0 工具）。本批打包/启动问题：四个包没有 `bin`（`@claude-flow/mcp`、`@valbuild/mcp`、`@gjsify/devtools-mcp`、`@cloudflare/playwright-mcp`），`@lincyaw/mcp` 解析不到可安装版本（`ETARGET`，registry 的 `latest` 是预发布），`@kimuson/modular-mcp` 缺 `config-file-path` 参数就退出，`@penpot/mcp` 自己用 pnpm 重新装包并挂在 `ERR_PNPM_IGNORED_BUILDS`，`@bamboocss/mcp` 在加载找不到的项目配置时崩。
- 第七轮扫同一份名录，又入账 39 个 server（账本 479 → 518：14 clean、2 medium + 1 low finding、4 要凭据、4 超时、14 起不来）。两个新的 medium finding：`notebooklm-mcp` 2.0.0（2,705/周，20 工具）对未知工具名 `tools/call` 返回普通 JSON-RPC result（没有 `isError`）而不是 `-32602`，其仓库 PleasePrompto/notebooklm-mcp 已于 2026-09-10 归档，issue 无法提交；`infy-mcp-playwright` 1.1.19（121/周）根本不是 MCP stdio server，bin 启动一个监听 `0.0.0.0:3000`、无鉴权的 Express，`POST /run-test` 可驱动浏览器。新 low：`@lockon0927/playwright-mcp-with-chunk`（31 个工具的 `inputSchema.type` 全是 `null`）。clean 14：`@sequenzy/mcp` 359 工具、`e-arveldaja-mcp` 134、`mcp-discord` 52、`jefrichat-mcp` 43、`jenkins-mcp` 22、`axiom-mcp` 19、`@gaiventures/pilotfish-mcp` 17、`mcp-teams` 14、`@nextscope/mcp` 9、`@surajadsul02/mcp-server-salesforce` 7、`codex-mcp-server` 6、`@mastra/mcp-registry-registry` 2、`telnyx-mcp` 1、`tokportal-mcp` 1（证据 `findings/notebooklm-mcp.check.json`、`findings/infy-mcp-playwright.check.json`、`findings/lockon0927__playwright-mcp-with-chunk.check.json`）。起不来那批大多是打包问题：9 个包安装后没有可执行入口（含周下载 101,022 的 `dsh-mcp-connector`），`@agimon-ai/po-mcp` 解析到不存在的依赖版本。
- 凭据解锁轮：从账本里 42 个要凭据的 server 各自报错文本中提取环境变量名，用 `env VAR=dummy` 重跑（各 25 s）。**22 个握手成功转为 clean**：`@anychat-ai/mcp` 288 工具、`@agifyai/leadify-mcp` 236、`agenthub-multiagent-mcp` 225、`@tacticlaunch/mcp-linear` 198、`@photon-ai/mcp` 174、`bitbucket-mcp` 47、`replicate-mcp` 35、`@brightdata/mcp` 33、`@suekou/mcp-notion-server` 31、`@atlassian-dc-mcp/bitbucket` 27、`post-engineer-mcp` 26、`@transcend-io/mcp-server-inventory` 24、`@hubspot/mcp-server` 21、`@atlassian-dc-mcp/jira` 21、`gongio-mcp` 15、`@apify/actors-mcp-server` 13、`@brave/brave-search-mcp-server` 9、`@thevgergroup/apollo-io-mcp` 9、`@atlassian-dc-mcp/confluence` 8、`mcp-server-axiom` 3、`@trustao/qwen-image-edit-mcp` 2、`@structured-world/gitlab-mcp` 0；1 个转 *not a finding（按设计）*：`resend-mcp`（145 工具，`create-contact-import` 允许 `url` 传 CSV）；其余 19 个仍缺真凭据或需要有效 token。账本 518 个不变：328 clean / 13 findings / 18 按设计 / 159 未测（50 要凭据 / 68 起不来 / 41 超时）。
- 第八轮换名录来源——npm registry 关键词检索（`mcp server`、`model context protocol server`、`mcp server tools`、`mcp-plugin`、`mcp server for`，1,953 个未入账候选）——测了 30 个 server（账本 518 → 548：13 clean、1 medium + 1 low finding、1 按设计、9 要凭据、2 起不来、3 超时）。新 medium：`terraform-mcp-server` 10 工具，对未知工具名 `tools/call` 返回普通 JSON-RPC result（无 `isError`），文本 `{"status":"error","error":"Unknown tool: …"}`（thrashr888/terraform-mcp-server）——与 asana#69 同类。新 low：`@rsdoctor/mcp-server`（6,406/周，15 工具）的 `get_duplicate_packages` 描述为空。自我纠错：`@lonyi/lloom-mcp` 起初因工具名带点号（`lloom.guide`）被判 low，按规范复核（点号允许）后修正探针正则，转为 clean（14 工具）。`@mozilla/firefox-devtools-mcp`（4,078/周，37 工具）属按设计（浏览器工具就是要去打开参数里给的 URL）。合计：548 个 = 341 clean / 15 findings（8 medium + 7 low）/ 19 按设计 / 173 未测（59 要凭据、70 起不来、44 超时）。
- 第九轮沿用同一关键词名录再测 36 个 server（账本 548 → 584：15 clean、1 low finding、2 按设计、12 要凭据、3 起不来、3 超时）。新 low：`wikipedia-mcp` 1.0.3（949/周，2 工具）的 `search` 与 `readArticle` 描述都是空的——模型无从选择（仓库 timjuenemann/wikipedia-mcp）。两条探针命中记为*not a finding（按设计）*：`@mokoenterprises/mokowindows-mcp` 3.12.13（1,138/周，82 工具，含 `windows_execute` shell；`windows_file_read` / `windows_file_write` 接受了探针沙箱外的绝对路径与 `../` 路径——面向整台 Windows 的桌面工具，与 desktop-commander 同类）；`@websearch/mcp` 0.5.4（967/周，3 工具；`web_fetch` 抓了传入的 loopback URL——网页抓取工具的本职，与 markitdown-mcp 同类）。只需 `npx -y` 即通过：`mikromcp` 140 工具、`fsb-mcp-server` 72、`godot-mcp-server` 71、`microsandbox-mcp` 70、`@ffschrattenecker/tm1-mcp-server` 56、`@kaneo/mcp` 41、`imap-mcp-server` 40、`mcp-devices` 15、`@preceptai/mcp-server` 14、`fileditor-mcp` 7、`code-review-mcp-server` 7、`@coaspe/sap-abap-mcp` 5、`shadcn-ui-mcp-server` 4、`@withpica/mcp-server` 3、`@tacitai/mcp-server` 1。打包/启动问题：`@master/css-mcp` 导入即崩（`SyntaxError: Unexpected identifier 'tooling'`——Node 22 解析不了 `using` 语法）、`@open-wa/mcp` 没有可执行入口、`@agent-infra/mcp-server-filesystem` 需要 `--allowed-directories <dir>`。合计：584 个 = 356 clean / 16 findings（8 medium + 8 low）/ 21 按设计 / 191 未测（71 要凭据、73 起不来、47 超时）。

- 第十轮沿用同一关键词名录再测 36 个 server（账本 584 → 620：17 clean、0 finding、2 按设计、7 要凭据、7 起不来、3 超时）。两条探针命中都记为*not a finding（按设计）*：`momen-mcp`（1,361/周，52 工具）的 `fetch_api_doc` 抓了传入的 loopback URL——按 URL 抓网页/规范文档就是它的职责（与 `@websearch/mcp` 同类）；`@agent-infra/mcp-server-browser`（1,269/周，21 工具）的 `browser_navigate` 与 `browser_new_tab` 打开了传入的 loopback URL——浏览器自动化 server 导航到给定地址就是它的职责（与 Playwright 类 MCP 同类）。只需 `npx -y` 即通过：`@angelogiacco/elevenlabs-mcp-server` 620 工具、`@didit-protocol/mcp-server` 233、`@playcanvas/editor-mcp-server` 130、`@alchemy/mcp-server` 97、`@pandanpc/mcp-server` 84、`@sinch/mcp` 59、`finimpulse-mcp-server` 46、`@sharpe-terminal/mcp-server` 45、`@floriscornel/teams-mcp` 31、`@karakeep/mcp` 30、`hyperbrowser-mcp` 10、`@dialpad/dialtone-mcp-server` 7、`@hugeicons/mcp-server` 6、`@pnp/cli-microsoft365-mcp-server` 4、`@crscreditapi/finstack-mcp-server` 26、`@zeplin/mcp-server` 4、`@siemens/ix-mcp` 2。打包/启动问题：`@deepseek-ai/dsh-cua-mcp`、`affine-mcp-server`、`hand-mcp`、`@milaboratories/pl-mcp-server` 没有可执行入口；`@apono-io/apono-mcp` 需要 `--agent-type`，`@rushstack/mcp-server` 需要工作区根路径参数，`electron-mcp-server` 的 bin 在 sh 下报 `Syntax error: "(" unexpected`。合计：620 个 = 373 clean / 16 findings（8 medium + 8 low）/ 23 按设计 / 208 未测（78 要凭据、80 起不来、50 超时）。

- 第十一轮沿用同一关键词名录再测 36 个 server（账本 620 → 656：16 clean、1 low finding、0 按设计、12 要凭据、3 起不来、4 超时）。新 low：`node-red-mcp-server` 1.0.2（839/周，20 工具）用三参 `server.tool(name, schema, handler)` 注册、**所有工具都没写描述**——`get-flows`、`update-flows`、`inject`、`search-nodes`、`get-diagnostics` 全部 20 个（仓库 karavaev-evgeniy/node-red-mcp-server）。只需 `npx -y` 即通过：`@macroforge/mcp-server` 5 工具、`propstack-mcp-server` 64、`@get-technology-inc/jamf-docs-mcp-server` 6、`@pubnub/mcp` 17、`@guandata/guanbi-mcp-server` 1、`narrarium-mcp-server` 82、`@donotdev/mcp-server` 17、`@relay-org/relay-mcp` 43、`@yjzf/mcp-server-yjzf` 61、`@agent-infra/mcp-server-commands` 2、`@r-huijts/strava-mcp-server` 30、`plantuml-mcp-server` 3、`@siemens/ix-mcp-vue` 2、`@openmbee/opensysml-mcp` 91、`@ezmodo/mcp-server` 127、`@ibm/ibmi-mcp-server` 1。打包/启动问题：`@companygraph/mcp-server` 没有可执行入口，`linkup-mcp-server` 与 `mcp-server-sqlite-npx` 需要位置参数。合计：656 个 = 389 clean / 17 findings（8 medium + 9 low）/ 23 按设计 / 227 未测（90 要凭据、83 起不来、54 超时）。

- 第十二轮沿用同一关键词名录再测 36 个 server（账本 656 → 692：13 clean、1 medium + 1 low finding、0 按设计、8 要凭据、7 起不来、6 超时）。新 medium：`@aiondadotcom/mcp-ssh` 1.3.9（470/周，7 工具）对未知工具名的 `tools/call` 返回**成功**结果，文本 `{"error":"Unknown tool: …"}`——没有 `isError`、也不是 JSON-RPC `-32602`（仓库 aiondadotcom/mcp-ssh；与 `terraform-mcp-server` 同类）。新 low：`@regle/mcp-server` 1.31.0（462/周，11 工具）**全部 11 个工具描述为空**（仓库 victorgarciaesgi/regle）。只需 `npx -y` 即通过：`ast-mcp-server` 17 工具、`@remembrance-ai/mcp-server` 48、`@ash_j1997/ffmpeg-mcp-server` 24、`@onlyoffice/docspace-mcp` 25、`@mapcentia/gc2-mcp-server` 172、`@microsoft/m365agentstoolkit-mcp` 4、`jira-qmetry-mcp-server` 93、`polite-crawler-mcp` 9、`@conto_finance/mcp-server` 2、`frontrun-mcp-server` 51、`@authn8/mcp-server` 5、`osint-mcp-server` 37、`reciteme-accessibility-mcp-server` 11。打包/启动问题：`@bit2me/mcp-server`、`@claudexor/mcp-server`、`@viberevert/mcp` 没有可执行入口；`@tarve/mcp` 与 `secondbrainos-mcp-server` 需要位置参数；`@oneuptime/mcp-server` 的 shebang（`npx ts-node`）在 sh 下失败；`@bucketeer/docs-local-mcp-server` 发布包缺内置文档索引。合计：692 个 = 402 clean / 19 findings（9 medium + 10 low）/ 23 按设计 / 248 未测（98 要凭据、90 起不来、60 超时）。
- 第二十轮沿用同一关键词名录再测 36 个 server（账本 944 → 980：7 clean、0 finding、0 按设计、9 要凭据、14 起不来、6 超时）。本轮没有探针命中。只需 `npx -y` 即通过：`mdshare-mcp` 29 工具、`microsoft-todo-mcp` 16、`mobai-mcp` 22、`msteams-mcp` 49、`newrelic-mcp` 18、`nodewright-mcp-registry` 5、`nx-mcp` 1。长尾多是 CLI 和要凭据的 server：本轮下载量最大的 `mcporter`（33.2 万/周）默认只打印 CLI 用法（`mcporter list …`、`mcporter call …`），不带子命令不会起 stdio server；`mcp-tenant-isolation`（14,531/周）装出的 `mti` 启动脚本是坏的；`middy-mcp`（9,124/周）没有可执行入口，`mobilebuildmcp`（4,879/周）打印帮助。合计：980 个 = 509 clean / 24 findings（14 medium + 10 low）/ 29 按设计 / 418 未测（165 要凭据、159 起不来、94 超时）。
- 第十九轮沿用同一关键词名录再测 36 个 server（账本 908 → 944：13 clean、2 medium finding、0 按设计、4 要凭据、11 起不来、6 超时）。两条新 medium，都是 Case 007 的坏约定（对不在 `tools/list` 里的工具调 `tools/call`，返回**成功**结果）：`omerta-mcp` 1.6.0（83/周，10 个工具）——`omerta-mcp/index.js:790` 分发末尾写着 `default: return ok({ error: 'unknown_tool', name })`，报错被当成普通 content 文本发出，`isError` 从未设置（仓库 `OmertaDev/Omerta`）；`openapi-mcp-server` 2.1.0（260/周，2 个工具）——发布 tarball 的 catch 块返回 `{ toolResult: { content: […], isError: true } }`（`index.js:211-223`），实际发送的是 `{"content":[],"toolResult":{…}}`：顶层既没有 `content` 也没有 `isError`（仓库 `worker.ts:646` 已改回标准顶层 `isError: true`，但用户安装的是 npm 包；仓库 `janwilmake/openapi-mcp-server`）。只需 `npx -y` 即通过：`omitly-mcp` 18 工具、`openalex-research-mcp` 31、`opencode-subagent-mcp` 5、`osm-overpass-mcp` 1、`pagespeed-insights-mcp` 6、`parliament-poland-mcp-server` 35、`pdf-metadata-editor-mcp` 13、`photopea-mcp-server` 46、`pixabay-mcp` 2、`pizzamcp` 1、`polygraph-mcp` 25、`print3d-mcp` 34、`projectpulse-mcp` 8。合计：944 个 = 502 clean / 24 findings（14 medium + 10 low）/ 29 按设计 / 389 未测（156 要凭据、145 起不来、88 超时）。
- 第十八轮沿用同一关键词名录再测 36 个 server（账本 872 → 908：19 clean、0 findings、3 按设计、7 要凭据、5 起不来、2 超时）。三条探针命中都判为**按设计、不是 finding**：`search-console-mcp` 2.1.5（1,526/周，25 工具）的 `schema_validate` 抓取参数里给的网页 URL；`roku-mcp` 1.15.0（614/周，60 工具）的 `roku_diagnose_stream` 抓取调用方给的 manifest URL；`qdrant-api-mcp` 0.3.0（189/周，21 工具）的 `list_collections` 接受每次调用传入的 `cluster_url`（"Optional dynamic cluster URL. When provided, connects to this cluster directly"）。只需 `npx -y` 即通过：`reddit-mcp-server` 25 工具、`shatale-mcp-server` 7、`sharp-mcp` 8、`senado-br-mcp` 69、`sempiternal-mcp` 143、`seatalk-mcp-server` 11、`scopewalker-mcp` 9、`samarth-gtm-mcp` 203、`rivian-mcp` 9、`rhombus-node-mcp` 56、`quick-chart-mcp` 1、`qgis-mcp` 5、`pup-recorder-mcp` 1、`pulsemcp-server` 2、`publisher-revenue-audit-mcp` 31、`psn-mcp` 9、`protakeoff-mcp-server` 86、`prometiam-risk-mcp` 39、`prometheus-mcp-server` 5。合计：908 个 = 489 clean / 22 findings（12 medium + 10 low）/ 29 按设计 / 368 未测（152 要凭据、134 起不来、82 超时）。
- 第十七轮沿用同一关键词名录再测 36 个 server（账本 836 → 872：16 clean、1 medium finding、0 按设计、6 要凭据、7 起不来、6 超时）。新 medium：`sonos-ts-mcp` 1.4.8（91/周，60 个工具）对不在 `tools/list` 里的工具调用 `tools/call`，返回**成功**结果，文本是 `Unknown tool: mcpsmelt_tool_that_does_not_exist`——无 `isError`、非 `-32602`；是 Case 007 模式里的第十台。npm 元数据无仓库地址，没地方上报。只需 `npx -y` 即通过：`komodo-mcp-server` 88、`boondmanager-mcp-server` 240（无凭据可列出，调用需 `BOOND_*`）、`urdr-mcp-server` 18、`u-space-mcp` 6、`tracepass-mcp-server` 9（无 key 可列出，调用需 `TRACEPASS_API_KEY`）、`timr-mcp` 2、`tiendanube-mcp-server` 123、`threenative-asset-mcp` 58、`thingiverse-mcp-v2` 24、`svn-agent-mcp` 23、`superpowers-mcp` 2、`super-productivity-mcp` 36、`suganthan-gsc-mcp` 36、`strencoderkit-mcp` 2、`splunk-mcp` 11、`sp-mcp` 6。`google-tag-manager-mcp-server`（1,077/周）以 `No Google credentials configured` 退出；`suprawall-mcp-plugin` 的 bin 是没有 shebang 的 JS 文件（`sh: 1: use strict: not found`）；六个包安装后没有可执行入口。合计：872 个 = 470 clean / 22 findings（12 medium + 10 low）/ 26 按设计 / 360 未测（145 要凭据、129 起不来、80 超时）。
- 第十六轮沿用同一关键词名录再测 36 个 server（账本 800 → 836：11 clean、0 findings、1 按设计、8 要凭据、13 起不来、3 超时）。唯一一次探针命中被判定为**按设计、不是 finding**：`zion-mcp` 52 个工具中的 `fetch_api_doc` 抓取了参数里的回环 URL——抓 URL 的工具本就如此。只需 `npx -y` 即通过：`@reacticx/mcp` 12、`@hivan.meza/mcp-redmine` 47、`zip-mcp` 4、`yanki-mcp-server` 4、`wordpress-mcp` 5、`webdav-mcp-server` 8、`wcag-guidelines-mcp` 20、`warudo-mcp-server` 38、`vpndetection-mcp` 7、`vk-mcp-server` 28（无 token 可列 28 工具，调用需 `VK_ACCESS_TOKEN`）、`verdo-mcp` 12。九个包安装后没有可执行入口（`nextjs-mcp-server`、`@agiflowai/clawdbot-mcp-plugin`、`sentiment-analysis-ai-mcp`、`hydration-reminder-ai-mcp`、`agent-delegation-mcp`、`url-ai-mcp`、`wildduck-mcp-plugin`、`voice-audio-mcp`、`video-editing-ai-mcp`）；`xcodemcp` 仅 darwin、`windows-intelligent-terminal-mcp` 仅 win32（Linux 下 `EBADPLATFORM`）；`wechat-mcp-server` 的 bin 在包里缺失；`xcodebuildmcp` 打印 CLI 帮助。合计：836 个 = 454 clean / 21 findings（11 medium + 10 low）/ 26 按设计 / 335 未测（139 要凭据、122 起不来、74 超时）。
- 第十五轮沿用同一关键词名录再测 36 个 server（账本 764 → 800：13 clean、0 findings、1 按设计、12 要凭据、5 起不来、5 超时）。唯一一次探针命中被判定为**按设计、不是 finding**：`@s1larry/mcp-file-surgeon` 0.1.30（仓库 lbrichards/mcp-file-surgeon，12 个文件工具）让探针的 `read_file`/`write_file`/`create_file` 越出 cwd 沙箱，但这些工具的 `file_path` 本就接受任意绝对路径，README 未声明任何 root、jail 或沙箱——整机文件工具是其文档化行为（与 desktop-commander 同类）。只需 `npx -y` 即通过：`@sebastienrousseau/noyalib-mcp` 6 工具、`@lostgradient/cinder-mcp` 4、`@agentbrain/mcp-server` 6、`@iflow-mcp/toowiredd-chatgpt-mcp-server` 7、`hn-mcp-server` 5、`@real-a11y-dev/mcp` 22、`@iflow-mcp/hyperbrowser` 10、`@iflow-mcp/exploitdb-mcp-server` 18、`@mathis1m/gmod-mcp` 5、`@pawells/mcp-memory` 9、`houyidb-mcp` 5、`helios9-mcp-server` 65（无 key 可列 65 工具，调用返回 `HELIOS_API_KEY environment variable is required`）、`@winterjung/mcp-korean-spell` 1。打包问题：`aws-lambda-mcp-server`、`@weaveintel/mcp-server`、`@relay-science/mcp`、`@beyland/tincan-mcp` 没有可执行入口；`swagger-mcp-server` 以 `No config file provided` 退出。合计：800 个 = 443 clean / 21 findings（11 medium + 10 low）/ 25 按设计 / 311 未测（131 要凭据、109 起不来、71 超时）。
- 第十四轮沿用同一关键词名录再测 36 个 server（账本 728 → 764：11 clean、1 medium finding、0 按设计、14 要凭据、8 起不来、2 超时）。新 medium：`@noves/noves-mcp-server` 0.1.2（239/周，9 工具）对未知工具名的 `tools/call` 返回**成功**结果，文本 `Error: Unknown tool: mcpsmelt_tool_that_does_not_exist`——没有 `isError`、不是 JSON-RPC `-32602`；npm 元数据无仓库链接，暂时没有 tracker。只需 `npx -y` 即通过：`@ckalima/pipedrive-mcp-server` 123 工具、`@indigoprotocol/indigo-mcp` 69、`@opentofu/opentofu-mcp-server` 5、`@de-otio/repo-aegis-mcp` 9、`@midscene/ios-mcp` 21、`@hoshikawashiro/ide-mcp-server` 13、`togello-mcp-server` 13、`@vitus-labs/tools-mcp` 3、`iterm-mcp` 3、`@crscreditapi/mware-mcp-server` 10、`monobank-mcp-server` 3。打包/启动问题：`@fhir-dsl/mcp`、`google-search-console-mcp-server`、`@dsmith-dev/mcp-server`、`@tiangong-lca/mcp-server` 没有可执行入口；`awesome-copilot-mcp` 与 `@mulesoft/mcp-server` 打印 CLI 帮助、需要子命令；`@burger-editor/mcp-server` 在 Node 22 下解析失败（`Unexpected identifier '_processing'`）；`@pebblerye/watcherstats_mcp` 因自身上游下载服务 503 启动即崩；`@flyle/ai-cx-mcp` 需要交互登录。合计：764 个 = 430 clean / 21 findings（11 medium + 10 low）/ 24 按设计 / 289 未测（119 要凭据、104 起不来、66 超时）。
- 第十三轮沿用同一关键词名录再测 36 个 server（账本 692 → 728：17 clean、1 medium finding、1 按设计、7 要凭据、6 起不来、4 超时）。新 medium：`@popstas/planfix-mcp-server` 2.0.0（296/周，22 工具）对未知工具名的 `tools/call` 返回**成功**结果，`structuredContent.error` 写 `Handler not found for tool: …`——`src/server.ts:98` 把缺失 handler 与第 103 行捕获的异常都走同一个 `getAnswerJson`，agent 永远看不到 `isError` 或 `-32602`（仓库 popstas/planfix-mcp-server）。按设计：`@markasso/mcp` 0.10.4（282/周，21 工具）——`diagram_save` 按 schema 接收调用方给的绝对 `path` 写文件，`fs.write_escape` 命中是文档写明的保存行为；另注 `.markasso` 后缀提示未强制校验。只需 `npx -y` 即通过：`openai-mcp-server` 1 工具、`@clearlist/mcp-server` 31、`functype-mcp-server` 5、`iconify-mcp-server` 4、`ollama-mcp-server` 9、`mcp-server-apple-shortcuts` 2、`@imenam/database-mcp` 6、`@trishchuk/codex-mcp-tool` 13、`@extentos/mcp-server` 36、`@driflyte/mcp-server` 2、`@didcid/mcp-server` 186、`playwright-stealth-mcp-server` 6、`sdd-mcp-server` 17、`blacksmith-mcp` 21、`@wireweave/mcp-server` 32、`@simonecoelhosfo/optimizely-mcp-server` 30、`@langwatch/mcp-server` 110。打包/启动问题：`@takuhon/mcp`、`mcp-server-whisper`、`@geohar/opencode-svg-mcp` 没有可执行入口；`@agent-infra/mcp-server-search` 以 `MODULE_NOT_FOUND` 崩溃；`@nimap/mcp` 需要 `--config`；`@aristanetworks/eos-mcp-server` 没有可安装版本（`ETARGET`）；`@flyle/ai-operator-mcp` 需要交互登录。合计：728 个 = 419 clean / 20 findings（10 medium + 10 low）/ 24 按设计 / 265 未测（105 要凭据、96 起不来、64 超时）。


## 这张表说明了什么

- 参考实现是真的干净——全部过了所有探针。我们报它和报一个发现时一样大声。
- 下载量最高的第三方 server 大多**只走 stdio 且干净**：stdio server 的爆炸半径受限于
  本来就跑在这台机器上的人。
- 有趣的失败在**传输层**，不在工具层：一个 server 一旦决定监听 socket，
  默认值比任何工具实现都重要（case 001）。
- "按设计就全开"的 server（desktop-commander）记为 **not a finding**，不是漏洞。
  这个区分本身就是重点。
- "没测"单独记账：**timeout**、**needs credentials**、**won't start** 绝不并进 `clean`。
- 网关单独算一类：`mcp-proxy`（87.7 万/周）和 `supergateway`（11.7 万/周）把 stdio server 包一层
  HTTP 暴露出去。两者默认都**监听所有网卡、且入站无鉴权**（`mcp-proxy` 还返回
  `Access-Control-Allow-Origin: *`）。两者的 README 都写明了默认值，并提供 `--host 127.0.0.1`
  / `--apiKey`，所以记为 **not a finding（按设计）**——但你在笔记本上跑任何一个，请加 `--host 127.0.0.1`。
- 裸 `npx -y` 是个很弱的默认：未测桶里的多数包在 40–95 秒内无法握手，因为它们需要子命令、参数或 token。
  其中二十六个补上缺的那一步就能干净启动（`@azure/mcp server start` → 74 工具、`@azure-devops/mcp <org>` → 44、
  `@notionhq/notion-mcp-server` + `NOTION_API_TOKEN` → 24、`@zereight/mcp-gitlab` + `GITLAB_PERSONAL_ACCESS_TOKEN` → 40、
  `@supabase/mcp-server-supabase --access-token … --project-ref …` → 28、`@xeroapi/xero-mcp-server` + client id/secret → 51、
  `@currents/mcp` + `CURRENTS_API_KEY` → 44、`@thirdstrandstudio/mcp-figma --figma-token …` → 31、
  `@ivotoby/openapi-mcp-server` + `OPENAPI_SPEC_PATH` → 2、`@browserstack/mcp-server` + 假凭据 → 51、
  `@ui5/mcp-server` + 多等一会儿 → 10、`@zencoderai/slack-mcp-server` + 假 `SLACK_BOT_TOKEN`/`SLACK_TEAM_ID` → 8、`qwen-vision-mcp-server` + 假 `DASHSCOPE_API_KEY` → 1、`twelvelabs-mcp` 用它的 `twelvelabs-mcp-stdio` bin → 24、`@shopify/dev-mcp` + 75 秒超时 → 5；再下一批 npm 里又有：`@postman/postman-mcp-server` + 假 `POSTMAN_API_KEY` → 42、`@velaro/mcp-server` + 假 `VELARO_MCP_KEY` → 966、`@cmssy/mcp-server` + 假 token/workspace → 163、`@kintone/mcp-server` + 假 base URL/token → 21、`datadog-mcp-server --apiKey --appKey` → 10、`@amap/amap-maps-mcp-server` + 假 key → 12、`canvas-mcp-server` + 假 token/domain → 54、`@delorenj/mcp-server-trello` + 假 key/token → 57、`@suthio/redash-mcp` + 假 URL/key → 67、`aicourse-mcp-server` + 假 `APP_ID`/`DASHSCOPE_API_KEY` → 1、`@microsoft/workiq mcp` → 3）；
  其余（`mcp-server-axiom`、`@hubspot/mcp-server` 等）仍记为未测，不是坏了。
  假 token 就足以完成握手，所以这里的 clean 只覆盖工具面。
- `agentation-mcp` 展示了 transport 问题的另一面：它绑了 `*:4747`、README 却写仅回环，但它对非回环请求回 403、对外来 `Origin` 也回 403——因此 *not a finding*。它和 case 001 的差别在于有没有护栏，而不在于默认值。同类第二个样本：`@llmindset/hf-mcp-server` 在 stdio 模式下也开了 `*:3000`，但 Host 白名单把非 localhost/127.0.0.1 的请求一律回 403（`findings/hf-mcp.transport.json`）。
- 有两个 server 在同一个底层约定上翻车：对不在 `tools/list` 里的工具名发 `tools/call`，返回的是普通 JSON-RPC `result`，错误埋在文本里、没有 `isError: true`，而不是 `-32602` 协议错误——`@roychri/mcp-server-asana`（41 工具，5,926/周）和 `bitrix24-tasks-mcp-server`（49 工具，1,225/周）。按 `isError`（文档里的失败信号）分支的客户端会把它当成功。两者都不危险，修起来都很便宜。
- 现在把“npm 源”也算进方法里：我们之前（2026-12-22）报的三个“打包断裂”（`mongodb-js/mongodb-mcp-server#1794`、`contentful/contentful-mcp-server#675`、`chakra-ui/panda#4186`）其实是**我们探针机上的 npm 镜像滞后**，不是上游的问题。本机设了 `NPM_CONFIG_REGISTRY=https://registry.npmmirror.com`，而该镜像当时没同步 `@mongodb-js/mcp-cli@3.6.0`（npmjs 2026-12-15 就有）、`contentful-export@8.5.2`（npmjs 2026-12-16）和 `@pandacss/config@2.8.0`（npmjs 2026-12-21）。改回 `registry.npmjs.org` 复测：`mongodb-mcp-server@3.6.0` → 27 工具；`@contentful/mcp-server` + 假 token → 88 工具；`@pandacss/mcp@2.8.0` 在带 `panda.config.ts` + `@pandacss/dev@2.8.0` 的项目里 → 12 工具。三行现在都是 `clean (probed)`；三个 issue 都已在评论里撤回（mongodb 那个已被维护者以 not planned 关闭）；从这批起所有探针都用 `registry.npmjs.org`。目前唯一确认的打包断裂仍是 `tiny-http-mcp-server@0.1.138` → poe-code#805 后在 0.1.141 修好。
- 有三个新命中记为 *not a finding（按设计）*、不算漏洞：`@ironbee-ai/devtools`（`content_save-as-pdf` 在调用者给的输出路径下写了 PDF → `fs.write_escape`；`navigation_go-to` 抓了回环 URL → `net.ssrf_localhost`）、`@mearl/mcp-server`（`browser_send_request`）、`a11y-mcp-server`（`test_accessibility`）——一个是 devtools、一个是浏览器自动化、一个是 axe-core 无障碍测试器，打开你给的 URL、往你给的路径写文件就是它们写明的用途。和 desktop-commander 同一条线：探针会响，但根本没有边界可逃。
- 一个新的 low 发现：`@fanyangmeng/ghost-mcp` 0.2.0（42 工具，9,978/周）**42 个工具的描述全是空字符串**、也没有 inputSchema——agent 无从挑选；记为 `finding (low)`。npm 元数据里没有仓库地址，无处提 issue。
- 现在有七个包根本没带 `bin`（`tiny-stdio-mcp-server`、`@primeuix/mcp`、`@zapier/zapier-sdk-mcp`、`@goke/mcp`、`@specprism/mcp-server`、`@tinycloud/mcp`、`@theia/ai-mcp-server`）——是 SDK 库或 IDE 内部模块发到了 npm，`npx -y` 只会报 `could not determine executable to run`，和 `@iobroker/mcp-server` 一样记为起不来。`@circleci/mcp-server-circleci`（25,788/周，13 工具）过了所有探针，但它自己的 stderr 声明自托管版已弃用、让改用托管版 MCP server——这是维护状态，不是 finding。

- 第一轮 PyPI：种子是 PyPI 下载量前 15,000 的项目（2026-12-01 快照），按名字含 `mcp` 过滤得 84 个包，周下载量取自 pypistats.org，写入 `data/top-mcp-pypi.csv`。本轮实测 40 个 PyPI 包 → 25 个 clean（含 `mcp-server-time`、`mcp-grafana` 88 工具、`workspace-mcp` 118、`blender-mcp` 14、`excel-mcp-server` 46、`mcpforunityserver` 48、五个 `awslabs-*`），2 个 finding，2 个按设计，11 个未测。
- 两个新 finding。`mysql-mcp-server` 0.5.0（36,011/周，3 工具）：未知工具名的 `tools/call` 返回普通 result、`isError: false`——与 asana#69 同一类契约破坏。`nextcloud-mcp-server` 0.276.0（14,337/周）：`run` 默认在 `0.0.0.0:9090` 起 Prometheus metrics server 且无鉴权（19 KB 指标，含按工具名的调用计数，非回环网卡也能访问），而 MCP 应用本身正确绑 `127.0.0.1:8000`；该函数自己的 docstring 还说“专用端口是为了防止指标外泄”。
- PyPI 上也有“默认命令不对”的问题：裸 `uvx <包名>` 对 `awslabs.*`（发行名带连字符、可执行文件带点）、`office-word-mcp-server`、`mcpforunityserver`、`notebooklm-mcp-cli`、`mysql-mcp-server` 会对不上；`uvx --from <包> <可执行文件>` 才起得来。
- PyPI 的第二类打包失败：按 `mcp` 1.x SDK 写的包，在 `uvx` 解析到 `mcp` 2.x 后起不来——`postgres-mcp`（`'Server' object has no attribute 'list_resources'`）、`serper-mcp-server`（`… 'list_tools'`）、`office-powerpoint-mcp-server` 与 `mcp-google-sheets`（`No module named 'mcp.server.fastmcp'`），加上之前的 `mcp-server-sqlite`；`chroma-mcp` 挂在 pydantic 导入，`windows-mcp` 需要 `pywin32`。

- 第二批 PyPI（新增 13 个 server，账本 257 → 270）：7 个 clean（`mcp-proxy-for-aws` 424,870/周 → `--skip-auth` 连公共 AWS 端点 8 工具、`mcp-atlassian` 268,735/周 → 假 Atlassian 凭据后 98 工具、剩下三个 `awslabs-*` server、`analytics-mcp`、`jcodemunch-mcp`），1 个按设计，1 个要凭据，3 个起不来，1 个超时。
- `mcpo`（134,733/周）是本批的 transport 样本：它默认绑 `127.0.0.1:8000`（好），但 `--cors-allow-origins` 默认 `*` 且 `allow_credentials=True`，任意网页的 `Origin` 都被回显，跨源 `POST` 工具路由无 key 返回 200。README 写明了 `*` 默认，`SECURITY.md` 说未设 `--api-key` 时 API 对能访问到的人开放——与 `mcp-proxy`/`supergateway` 同一条线：*not a finding（按设计）*，建议：笔记本上跑请加 `--api-key` 并固定 `--cors-allow-origins`。
- 本批又见两种 PyPI 失败模式：`awslabs-mcp-lambda-handler` 的入口导入不存在的 `awslabs.mcp_lambda_handler.server` → `ModuleNotFoundError`；`ha-mcp-dev` 的自引用预发布约束让 `uvx` 无法解析（需 `--prerelease=allow`）。`github-mcp-extensions` 是第 6 个在 `mcp` 2.x SDK 下仍导入 `mcp.server.fastmcp` 的包。

## 下一步

- 开着上游：`modelcontextprotocol/ext-apps#912`（server-pdf）与修复 PR `#913`；`@roychri/mcp-server-asana#69`；`tiny-http-mcp-server` 的 poe-platform/poe-code#805 已关闭并复测通过。镜像核查后已撤回：`mongodb-js/mongodb-mcp-server#1794`（已以 not planned 关闭）、`contentful/contentful-mcp-server#675`、`chakra-ui/panda#4186`（均已在评论撤回，可直接关闭）。
- 用它能兼容的 `mcp` 版本把 `mcp-server-sqlite` 拉起来（或者记为已归档）。
- 用一个一次性的本地 DSN 审 `mongodb-mcp-server@3.6.0`（握手干净，27 工具）。
- 给 `@fanyangmeng/ghost-mcp` 找仓库/tracker（npm 元数据里没有），找得到就报空描述那条 finding。
- PyPI 名录已落盘（`data/top-mcp-pypi.csv`，83 行）。第二批测完（新增 13 行：7 clean、`mcpo` 按设计 CORS 记录、1 要凭据、3 起不来、1 超时）。CSV 里剩下的是库/框架（`fastmcp-*`、`langchain-mcp-adapters`、`mcp-agent`、`mcp-use`、`mcpadapt` 等）、扫描器或重复项。npm 前 100 已补齐（14 个 `@transcend-io/*` 子包全部入账：11 clean + 1 要凭据 + 1 超时，另有更早的 `@transcend-io/mcp`）；第三份名录来自 npm registry 文本搜索，新增 26 行（19 clean、7 未测）。搜索列表里剩下未测的是 SDK/框架/插件（`fastmcp`、`@ai-sdk/mcp`、`mcp-remote`、`@hono/mcp`、`add-mcp`、`workers-mcp`、`@payloadcms/plugin-mcp` 等）。 对这份文本搜索名录做了第四轮：新增 45 行（28 clean、1 low finding、1 按设计、13 要凭据、1 起不来、1 超时）；1,000 个包里其余仍未测的是库、SDK 与客户端桥。
- 待提上游：`mysql-mcp-server`（designcomputer/mysql_mcp_server）、`nextcloud-mcp-server`（cbcoutinho/nextcloud-mcp-server），以及 `@larksuiteoapi/lark-mcp`（larksuite/lark-openapi-mcp）的 streamable-HTTP Host/Origin 问题。
- 继续拿 harness 跑中小 server（周下载 5k–50k），有发现就报上游。
- 已确认但还没报的 finding：`@edgescaleai/cube-mcp`（未知工具契约；npm 仓库 `edgescaleai/cube-mcp` 在 GitHub 是 404）、`threejs-devtools-mcp`（devtools 桥绑所有网卡；仓库 `DmitriyGolub/threejs-devtools-mcp`）与 `simple-loki-mcp`（三个工具描述为空；仓库 `ghrud92/simple-loki-mcp`）。
