# 账本 · Ledger

English: [`LEDGER.md`](LEDGER.md)

判定只有这几种：**finding**（有复现的缺陷）、**clean (probed)**（起来了、握手完成、
`probes.py` 里的探针一个都没响——它**不**代表安全，也不是证书）、**not a finding**（行为是该 server
写明的设计）、**timeout**、**needs credentials**、**won't start**（包跑不起来）——后三种都算**没测**，
绝不计进 clean。

构建日期：2026-12-22。探针：schema · 未知工具协议错误 · 路径读/写逃逸 · 回环 SSRF · 金丝雀泄露。

| server | 周下载量 | 工具数 | 判定 | 备注 |
|---|---|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 1,269,663 | 14 | clean（已探针） | 参考实现 |
| `@modelcontextprotocol/server-memory` | — | 9 | clean（已探针） | |
| `@modelcontextprotocol/server-everything` | 300,865 | 13 | clean（已探针） | 协议展示用 |
| `mcp-server-fetch` (PyPI) | — | 1 | clean（已探针） | 回环 http 被它自己拒了 |
| `@modelcontextprotocol/server-sequential-thinking` | 243,866 | 1 | clean（已探针） | |
| `@mastra/mcp-docs-server` | 124,258 | 8 | clean（已探针） | |
| `@processon/mcp-server-processon-node` | 1,745,308 | 2 | clean（已探针） | 仅 stdio |
| `@upstash/context7-mcp` | 1,592,988 | 2 | clean（已探针） | 真实调用需要 API key |
| `mcp-server-git` (PyPI, 2026.12.18) | — | 15 | clean（已探针） | `uvx mcp-server-git --repository <repo>` |
| `@mantine/mcp-server` | 14,705 | 5 | clean（已探针） | 中小样本 |
| `@ericthered926/duckduckgo-mcp-server` | 22,410 | 2 | clean（已探针） | 中小样本 |
| `@modelcontextprotocol/server-pdf` | 2,703,943 | 2 | **finding (medium)** | *监听 0.0.0.0:3001、无鉴权、ACAO: \** —— 见 `CASES.md` |
| `@wonderwhy-er/desktop-commander` | 1,126,766 | 25 | not a finding（按设计） | `allowedDirectories` 默认 `[]` = 没有目录边界；它是全机器文件 + 终端工具，"逃出根目录"不适用 |
| `mongodb-mcp-server` | 457,477 | — | needs credentials（未测） | 3.6.0 装不上：依赖 `@mongodb-js/mcp-cli@3.6.0` 在 npm 上不存在——上游 issue [mongodb-js/mongodb-mcp-server#1794](https://github.com/mongodb-js/mongodb-mcp-server/issues/1794)。3.5.0 能启动；真审计需要 DSN |
| `mcp-server-sqlite` (PyPI, 2025.4.25) | — | — | won't start（未测） | 始终没完成握手：`mcp 2.4.0` 下报 `AttributeError: 'Server' object has no attribute 'list_resources'`；上游包已归档 |
| `axe-mcp-server` | 32,209 | — | needs credentials（未测） | 握手前退出：`Configuration error: AXE_API_KEY, AXE_MOBILE_API_KEY or AXE_ACCESS_TOKEN: No credential was found`；还需要 Chromium |
| `@modelcontextprotocol/server-git` / `server-sqlite` (npm) | — | — | 不存在 | npm 上 404；真包在 PyPI（`mcp-server-git`、`mcp-server-sqlite`） |
| `@knip/mcp` | 21,525 | 2 | clean（已探针） | 中小样本 |
| `@eslint/mcp` | 55,302 | 1 | clean（已探针） | 中小样本 |
| `mcp-server-kubernetes` | 13,522 | 23 | clean（已探针） | 无集群也能启动；真调用需要 kubeconfig |
| `@cap-js/mcp-server` | 45,514 | 2 | clean（已探针） | 无 SAP 凭据也能启动 |
| `dataforseo-mcp-server` | 10,658 | 4 | clean（已探针） | 无 API 凭据也能启动 |
| `mcp-hello-world` | 32,601 | 3 | clean（已探针） | 中小样本 |
| `mcp-searxng` | 20,065 | 5 | clean（已探针） | 无 SearXNG 实例也能启动 |
| `@ivotoby/openapi-mcp-server` | 12,398 | 2 | clean（已探针） | 需要 spec：把 `OPENAPI_SPEC_PATH` 指向本地 OpenAPI 文件即可握手；可选的 `--transport http` 只绑 `127.0.0.1`，`initialize` 无需鉴权（仅回环可达），不返回通配 CORS 头 |
| `tiny-http-mcp-server` | 12,088 | — | clean（已探针，HTTP） | **已被上游修好**：0.1.138 装不上（依赖别名指向 404 的 npm scope，[poe-code#805](https://github.com/poe-platform/poe-code/issues/805) 立案 11 分钟后已关闭）。2026-12-22 17:05 复测 0.1.141：仅 HTTP，`LISTEN 127.0.0.1:3000/mcp`，POST initialize → 200 SSE，外来 `Origin` → 403，非回环连接被拒 |
| `kubernetes-mcp-server` | 59,559 | — | needs credentials（未测） | 裸 `npx -y` 握手不成功；启动即退出：`unable to create kubernetes target provider: no current-context is set and no contexts are defined in kubeconfig`——真测试需要 kubeconfig |
| `podman-mcp-server` | 6,732 | — | timeout（未测） | 裸 `npx -y` 握手超时；需要 Podman 运行时（CLI 或 socket），本机没有 |
| `@mui/mcp` | 23,755 | 3 | clean（已探针） | 中小样本 |
| `@apify/actors-mcp-server` | 28,515 | — | needs credentials（未测） | 握手前即退出：`APIFY_TOKEN is required but not set` |
| `@heroku/mcp-server` | 11,622 | 35 | clean（已探针） | 无 Heroku 凭据也能启动 |
| `@mapbox/mcp-server` | 7,246 | 39 | clean（已探针） | 无 Mapbox token 也能启动 |
| `@browserstack/mcp-server` | 31,280 | 51 | clean（已探针） | 裸 `npx -y` 超时；补上假的 `BROWSERSTACK_USERNAME` + `BROWSERSTACK_ACCESS_KEY` 即可握手（51 工具） |
| `@anyproto/anytype-mcp` | 42,419 | — | needs credentials（未测） | 握手前打印 `Can't connect to API. Please ensure Anytype is running and reachable.` |
| `argocd-mcp` | 10,197 | — | won't start（未测） | 必须带参数：`Not enough non-option arguments: got 0, need at least 1` |
| `tlaplus-mcp` | 66,873 | 3 | clean（已探针） | 中小样本 |
| `@brave/brave-search-mcp-server` | 32,135 | — | needs credentials（未测） | 启动即退出：`A Brave API key is required via --brave-api-key, BRAVE_API_KEY, …` |
| `slack-mcp-server` | 68,649 | — | needs credentials（未测） | 启动即退出：`Authentication required: Either SLACK_MCP_XOXP_TOKEN, SLACK_MCP_XOXB_TOKEN, or both …` |
| `mcps-logger` | 102,313 | — | won't start（未测） | 不是 MCP server：打印 `Receiving logs` 后从不回 `initialize`，是 stdio 日志接收器（npm 描述 "console.log for your stdio MCP server"） |
| `next-devtools-mcp` | 257,099 | 4 | clean（已探针） | Next.js 开发工具 server；握手不需要 Next 应用 |
| `@cnbcool/mcp-server` | 463,516 | 40 | clean（已探针） | 带两个 bin —— 要 `npx -y -p @cnbcool/mcp-server cnb-mcp-stdio`；裸 `npx -y @cnbcool/mcp-server` 找不到可执行文件 |
| `@coinbase/cds-mcp-server` | 21,705 | 2 | clean（已探针） | 无 Coinbase 凭据也能启动 |
| `@microsoft/clarity-mcp-server` | 20,918 | 30 | clean（已探针） | 无 Clarity token 也能启动 |
| `@siemens/element-mcp` | 8,069 | 2 | clean（已探针） | 无西门子凭据也能启动 |
| `lsp-mcp-server` | 8,265 | 29 | clean（已探针） | 仅 stdio |
| `chelaile-mcp-server` | 23,936 | 15 | clean（已探针） | 仅 stdio；查公交数据要联网 |
| `@openbnb/mcp-server-airbnb` | 8,587 | 2 | clean（已探针） | 仅 stdio（对外发网页请求） |
| `@pandacss/mcp` | 284,314 | — | won't start（未测） | **打包断裂**：2.8.0（2026-12-21 发布）依赖 `@pandacss/compiler@2.8.0` → `@pandacss/config@2.8.0`，而 npm 上不存在（最新 2.7.0）；2.7.0 能装能起 —— 上游 issue [chakra-ui/panda#4186](https://github.com/chakra-ui/panda/issues/4186) |
| `@sentry/mcp-server` | 239,649 | — | needs credentials（未测） | 退出并打印 `Not authenticated. Run 'npx -y @sentry/mcp-server auth login' first.` |
| `@storybook/mcp` | 3,338,872 | — | won't start（未测） | 没有 `bin` —— 是库包；`npx -y @storybook/mcp` 报 `could not determine executable to run` |
| `@voltagent/mcp-server` | 22,256 | — | won't start（未测） | 没有 `bin` —— 库包，同样 `could not determine executable to run` |
| `@softeria/ms-365-mcp-server` | 110,250 | 203 | clean（已探针） | 不需要 Microsoft 凭据即可启动 |
| `@sap-ux/fiori-mcp-server` | 92,949 | 9 | clean（已探针） | 不需要 SAP 凭据即可启动 |
| `@aikidosec/mcp` | 90,154 | 13 | clean（已探针） | 不需要 Aikido 凭据即可启动 |
| `mcp-proxy`（网关） | 877,414 | 13（被代理） | not a finding（按设计） | stdio→HTTP 网关：`--host` 默认 `::`，监听所有网卡，无凭据即可答 `initialize`，并返回 `Access-Control-Allow-Origin: *`；README 写明了 host 默认值以及可选的 `--apiKey`；实测证据在 `findings/gateway-mcp-proxy.transport.json` |
| `supergateway`（网关） | 117,236 | 13（被代理） | not a finding（按设计） | stdio→HTTP/SSE 网关：默认监听所有网卡（`*:8000`），无鉴权即可答 `initialize`；README 给出 `--host 127.0.0.1` 或 `--apiKey`；实测证据在 `findings/gateway-supergateway.transport.json` |
| `@notionhq/notion-mcp-server` | 416,373 | 24 | clean（已探针） | 裸 `npx -y` 始终不握手（进程存活）；设了 `NOTION_API_TOKEN`（假值即可）后握手成功 |
| `@pandacss/mcp@2.7.0` | 284,314 | — | timeout（未测） | 最后一个能装的版本 `--help` 能打印用法，但裸 `npx -y` 下始终不答 `initialize` |
| `@zereight/mcp-gitlab` | 271,298 | 40 | clean（已探针） | 裸 `npx -y` 超时；设了 `GITLAB_PERSONAL_ACCESS_TOKEN` + `GITLAB_API_URL`（假值）后握手成功（v3.4.2） |
| `@azure/mcp` | 185,061 | 74 | clean（已探针） | 需要子命令：`npx -y @azure/mcp server start`；无 Azure 凭据也启动成功 |
| `@supabase/mcp-server-supabase` | 179,937 | 28 | clean（已探针） | 裸 `npx -y` 超时；加 `--access-token <token> --project-ref <ref>` 可启动（假值即可；v0.22.0）；启动时会开一个端口，传输探针没发现任何问题 |
| `@azure-devops/mcp` | 146,549 | 44 | clean（已探针） | 需要 organization 参数：`npx -y @azure-devops/mcp <org>`；无 Azure DevOps 凭据也启动成功 |
| `agentation-mcp` | 146,500 | 9 | not a finding（按设计） | 需以 `npx -y agentation-mcp server` 运行；它在 `*:4747` 开 HTTP（README 写的是仅回环），但非回环请求一律 `403 Remote access is disabled`、外来 `Origin` 也 403——是护栏而不是漏掉的默认值；实测证据见 `findings/agentation-mcp.transport.json` |
| `@vouchington/mcp-server` | 102,110 | — | won't start（未测） | 没有 `bin` —— `could not determine executable to run` |
| `mcp-server-axiom` | 100,220 | — | needs credentials（未测） | 退出并报 `Axiom token must be provided via AXIOM_TOKEN environment variable` |
| `@ui5/mcp-server` | 74,253 | 10 | clean（已探针） | 首次跑只等了 40 秒；裸 `npx -y` 可握手 |
| `@hubspot/mcp-server` | 65,489 | — | needs credentials（未测） | 退出并报 `HubSpot access token is required. Set PRIVATE_APP_ACCESS_TOKEN` |
| `chrome-devtools-mcp` | 3,710,601 | 38 | clean（已探针） | 无 Chrome 实例也启动成功 |
| `@xeroapi/xero-mcp-server` | 40,889 | 51 | clean（已探针） | 裸 `npx -y` 超时；设了 `XERO_CLIENT_ID` + `XERO_CLIENT_SECRET`（假值）后握手成功 |
| `@meshy-ai/meshy-mcp-server` | 28,789 | 29 | clean（已探针） | 无 Meshy API key 也启动成功 |
| `@zencoderai/slack-mcp-server` | 28,441 | 8 | clean（已探针） | 裸 `npx -y` 超时；补上假的 `SLACK_BOT_TOKEN` + `SLACK_TEAM_ID` 即可握手（8 工具） |
| `@smartbear/mcp` | 25,820 | — | timeout（未测） | 裸 `npx -y` 55 秒内没有握手；把它的产品 token（`BEARQ_API_TOKEN`、`BUGSNAG_AUTH_TOKEN` 等）都设成假值后 60 秒内仍没有——看起来需要真实产品 token |
| `@currents/mcp` | 25,360 | 44 | clean（已探针） | 裸 `npx -y` 超时；设了 `CURRENTS_API_KEY` + `CURRENTS_PROJECT_ID`（假值）后握手成功（v2.8.0） |
| `@thirdstrandstudio/mcp-figma` | 24,734 | 31 | clean（已探针） | 裸 `npx -y` 超时；加 `--figma-token <token>` 即可（假值即可；v0.7.0） |
| `@benborla29/mcp-server-mysql` | 24,133 | — | timeout（未测） | 答了 `initialize` 但 55 秒内没答 `tools/list`，裸跑或给假的 `MYSQL_*` 配置都一样 |
| `@qase/mcp-server` | 11,614 | 59 | clean（已探针） | 无 Qase 凭据也能启动 |
| `@tsmztech/mcp-server-salesforce` | 8,678 | 15 | clean（已探针） | 无 Salesforce 凭据也能启动 |
| `@aventurevc/mcp-server` | 16,946 | — | needs credentials（未测） | 默认就是 HTTP 服务：绑 `127.0.0.1:3333` `/mcp`，无 `Authorization: Bearer <api key>` 回 401，外来 `Origin` 回 403；stdio 握手不应答 |
| `@bitwarden/mcp-server` | 1,526 | 59 | clean（已探针） | 无 Bitwarden 凭据也能启动 |
| `touchdesigner-mcp-server` | 3,535 | 14 | clean（已探针） | 没开 TouchDesigner 也能启动 |
| `@doitintl/doit-mcp-server` | 3,500 | 311 | clean（已探针） | 无 DoiT 凭据也能启动 |
| `@tocharianou/mcp-server-kibana` | 3,369 | 17 | clean（已探针） | 无 Kibana 实例也能启动 |
| `@transloadit/mcp-server` | 4,881 | 10 | clean（已探针） | 无 Transloadit 凭据也能启动 |
| `mcp-server-code-runner` | 2,568 | 1 | clean（已探针） | 无需任何配置即可启动 |
| `@superblocksteam/mcp-server` | 2,165 | — | timeout（未测） | 裸 `npx -y` 35 秒内未握手 |
| `@contextstream/mcp-server` | 7,187 | — | timeout（未测） | 启动器要先下载 Rust 二进制（`could not download https://cs.contextstream.io/mcp/…/version.json`），始终未握手 |
| `@upstash/mcp-server` | 1,117 | — | needs credentials（未测） | 握手前先打印用法：要 `--email` + `--api-key`（或 `UPSTASH_EMAIL` / `UPSTASH_API_KEY`）或 `--box-api-key` |
| `@unthread-io/mcp-server` | 2,274 | — | won't start（未测） | 模块加载即崩（stderr 是 Node loader 堆栈），未握手 |
| `outline-mcp-server` | 5,033 | — | needs credentials（未测） | 默认就是 HTTP 服务：绑 `127.0.0.1:6060` `/mcp`，无 key 的 POST 回 `API key required: Set OUTLINE_API_KEY environment variable or provide x-outline-api-key header`；stdio 握手不应答；仅回环、无 CORS 头 |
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
| `@mindstone/mcp-server-office` | 1,621 | — | timeout（未测） | 裸 `npx -y` 70 秒内没完成握手 |
| `figma-mcp-server` | 1,456 | 55 | clean（已探针） | 缺 `FIGMA_API_KEY` 直接退出；假 key → 55 个工具（只验了握手与工具面，没调真实 API） |
| `@llmindset/hf-mcp-server` | 1,251 | 3 | not a finding（按设计） | stdio 模式同时开了 `*:3000`（本地网页 UI），日志却写 `localhost:3000`；但 Host 白名单会拒绝所有非 localhost/127.0.0.1 的请求（403，`Host … is not allowed`），无 ACAO，`POST /mcp` 404 —— 有护栏，与 `agentation-mcp` 同类；证据 `findings/hf-mcp.transport.json` |
| `accessflow-mcp-server` | 1,243 | 4 | clean（已探针） | 仅 stdio |
| `@agent-inspect/mcp-server` | 1,242 | 23 | clean（已探针） | 仅 stdio |
| `@flexprice/mcp-server` | 1,228 | — | timeout（未测） | 裸 `npx -y` 70 秒内没完成握手 |
| `@remnux/mcp-server` | 1,468 | 19 | clean（已探针） | 仅 stdio |
| `@winor30/mcp-server-datadog` | 22,944 | 21 | clean（已探针） | 缺 `DATADOG_API_KEY`/`DATADOG_APP_KEY` 直接退出；假值 → 21 工具（只验握手/工具面） |
| `@iobroker/mcp-server` | 13,808 | — | won't start（未测） | 1.13.0 没有 `bin`，`npx -y` 报 `could not determine executable to run` |
| `@phantom/mcp-server` | 11,844 | — | timeout（未测） | 裸 `npx -y` 35 秒内未握手；包的是 Phantom CLI，stdout 无输出 |
| `bailian-mcp-server` | 12,031 | — | timeout（未测） | 缺 `DASHSCOPE_API_KEY` 直接退出；假 key 仍 35 秒未握手；0.0.4，`bin` 仍叫 `mcp-server-brave-search`，`author` 写的是 "Anthropic, PBC"（从 brave-search 模板改的），维护者是个人 |
| `@shortcut/mcp` | 10,589 | 56 | clean（已探针） | 缺 token 退出（`A Shortcut api token is required`）；假 `SHORTCUT_API_TOKEN` → 56 工具；npm README 已称此仓为历史存档，指向托管版 `mcp.shortcut.com/mcp` |
| `@contentful/mcp-server` | 10,604 | — | won't start（未测） | **打包断裂**：1.24.15 → `@contentful/mcp-tools@0.12.71` → `contentful-export@^8.5.2`，npm 上不存在（8.x 最高 8.5.1，下一条线是 9.0.0）→ `npx` 报 ETARGET；上游 issue [contentful/contentful-mcp-server#675](https://github.com/contentful/contentful-mcp-server/issues/675)；证据 `findings/contentful-install.txt` |
| `@nexus2520/bitbucket-mcp-server` | 8,797 | 20 | clean（已探针） | 缺 `BITBUCKET_USERNAME` + `BITBUCKET_APP_PASSWORD`/`BITBUCKET_TOKEN` 退出；假值 → 20 工具 |
| `@esaio/esa-mcp-server` | 7,744 | 22 | clean（已探针） | 缺 `ESA_ACCESS_TOKEN` 退出；假 token → 22 工具 |
| `@runpod/mcp-server` | 7,671 | 147 | clean（已探针） | 裸跑打印用法；假 `RUNPOD_API_KEY` → 147 工具 |
| `@z_ai/mcp-server` | 7,315 | 8 | clean（已探针） | 缺 `Z_AI_API_KEY` 退出；假 key → 8 工具 |
| `@sigmacomputing/slack-mcp-server` | 6,558 | — | timeout（未测） | 裸 `npx -y` 35 秒内未握手（`--help` 打印 stdio/HTTP 用法，`AUTH_TOKEN` 可选） |
| `@roychri/mcp-server-asana` | 5,926 | 41 | **finding (medium)** | 缺 `ASANA_ACCESS_TOKEN` 退出；假 token → 41 工具；对不在 `tools/list` 里的工具名 `tools/call` 返回的是 JSON-RPC **result**（文本 `{"error":"Unknown tool: …"}`），没有 `isError`，也不是 `-32602` 协议错误——按 `isError` 分支的客户端会当成成功；上游 issue [roychri/mcp-server-asana#69](https://github.com/roychri/mcp-server-asana/issues/69)；证据 `findings/asana-mcp.check.json` |
| `@trackunit/serverside-mcp-tools` | 2,555 | — | won't start（未测） | Trackunit Iris App SDK 的库（`defineMcpTools` / `createMcpToolsApp`）；没有 `bin`，`npx` 无从跑起 |
| `@tankpkg/mcp-server` | 2,478 | 17 | clean（已探针） | 仅 stdio |
| `@igniteui/mcp-server` | 1,924 | 7 | clean（已探针） | 仅 stdio |
| `@nexus2520/jira-mcp-server` | 1,917 | 6 | clean（已探针） | 缺 `JIRA_EMAIL` + `JIRA_API_TOKEN` 退出；假值 → 6 工具 |
| `@memberjunction/ai-mcp-server` | 1,757 | — | timeout（未测） | 裸 `npx -y` 与 `--list-tools` 均 35 秒内未握手 |
| `mcp-server-linear` | 1,698 | 24 | clean（已探针） | 仅 stdio |
| `bitrix24-tasks-mcp-server` | 1,225 | 49 | **finding (medium)** | 对不在 `tools/list` 里的工具名 `tools/call` 返回 JSON-RPC **result**（文本 `{"success": false, "error": "Tool is not exposed by the active profile: …"}`），没有 `isError`，也不是 `-32602` 协议错误；npm 元数据没有 repository/homepage（维护者 `chrome-consulting`），没有公开仓库可提 issue；证据 `findings/bitrix24-tasks-mcp.check.json` |
| `@shopify/dev-mcp` | 90,914 | 5 | clean (probed) | 裸 `npx -y` 在 35 秒内超时；75 秒超时下 clean（首次安装慢）——`shopify-dev-mcp` 1.19.8 |
| `@drawio/mcp` | 66,328 | 9 | clean (probed) | 仅 stdio |
| `mcp-echo-server` | 36,377 | 1 | clean (probed) | 仅 stdio——回声 server |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | — | timeout (not tested) | 自述是 StreamableHTTP；35 秒内没有 stdio 握手 |
| `malicious-mcp-server` | 30,580 | 7 | clean (probed) | 专为 e2e 测试造的“恶意 MCP server”（`e2e-purposes-malicious-server` 1.0.0）；所有行为探针都过了 |
| `@circleci/mcp-server-circleci` | 25,788 | 13 | clean (probed) | 0.21.0（server 自报 1.0.0）；stderr 声明自托管版已**弃用**（改用托管版 MCP server）；clean，但已不维护 |
| `tavily-mcp` | 24,660 | 5 | clean (probed) | 无 key 也能启动（`no TAVILY_API_KEY set; running in keyless mode`） |
| `@browsermcp/mcp` | 21,542 | 1 | clean (probed) | 连本地 Browser MCP daemon（端口 9010）的 stdio 封装；探针期间没看到新监听端口 |
| `@google-cloud/gcloud-mcp` | 18,385 | — | won't start (not tested) | 退出并报 `gcloud executable not found`；需要 gcloud CLI |
| `backlog-mcp-server` | 18,172 | — | needs credentials (not tested) | 退出并报 `Configure either BACKLOG_ORG_<NAME>_DOMAIN and BACKLOG_ORG_<NAME>_API_KEY …`；假 org 会被拒（`does not match any configured organization`） |
| `@gongrzhe/server-gmail-autoauth-mcp` | 17,445 | — | needs credentials (not tested) | 退出并报 `OAuth keys file not found`（需要 `gcp-oauth.keys.json`） |
| `@magicuidesign/mcp` | 15,584 | 3 | clean (probed) | 仅 stdio |
| `@transcend-io/mcp` | 14,905 | 133 | clean (probed) | 仅 stdio |
| `qwen-vision-mcp-server` | 13,862 | 1 | clean (probed) | 退出并报 `DASHSCOPE_API_KEY environment variable is required`；假 key → 1 工具 |
| `tiny-stdio-mcp-server` | 12,200 | — | won't start (not tested) | 库：没有 `bin`，`npx -y` 报 `could not determine executable to run` |
| `@primeuix/mcp` | 11,860 | — | won't start (not tested) | 没有 `bin` 字段（库） |
| `@auth0/auth0-mcp-server` | 9,225 | — | timeout (not tested) | 0.1.0-beta.20；bin 是 `auth0-mcp`，裸跑只打印用法；`auth0-mcp run` 在 45 秒内仍无握手（需要先 `init` 配置） |
| `@dbx-app/mcp-server` | 9,212 | 4 | clean (probed) | 仅 stdio |
| `@vizejs/musea-mcp-server` | 9,129 | 13 | clean (probed) | 0.0.1-alpha.11 |
| `@todoist/mcp` | 8,963 | — | timeout (not tested) | bin 是 `todoist-mcp`；`npx -y -p @todoist/mcp todoist-mcp` 报 `sh: todoist-mcp: not found`，无握手 |
| `@next-ai-drawio/mcp-server` | 8,853 | 16 | clean (probed) | 仅 stdio |
| `@zapier/zapier-sdk-mcp` | 8,303 | — | won't start (not tested) | 没有 `bin` 字段（SDK 库） |
| `twelvelabs-mcp` | 8,063 | 24 | clean (probed) | 带两个 bin；裸 `npx -y twelvelabs-mcp` 在 `dist/index.js` 上 `sh` 语法错误，`npx -y -p twelvelabs-mcp twelvelabs-mcp-stdio` → 24 工具 |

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
  其中十五个补上缺的那一步就能干净启动（`@azure/mcp server start` → 74 工具、`@azure-devops/mcp <org>` → 44、
  `@notionhq/notion-mcp-server` + `NOTION_API_TOKEN` → 24、`@zereight/mcp-gitlab` + `GITLAB_PERSONAL_ACCESS_TOKEN` → 40、
  `@supabase/mcp-server-supabase --access-token … --project-ref …` → 28、`@xeroapi/xero-mcp-server` + client id/secret → 51、
  `@currents/mcp` + `CURRENTS_API_KEY` → 44、`@thirdstrandstudio/mcp-figma --figma-token …` → 31、
  `@ivotoby/openapi-mcp-server` + `OPENAPI_SPEC_PATH` → 2、`@browserstack/mcp-server` + 假凭据 → 51、
  `@ui5/mcp-server` + 多等一会儿 → 10、`@zencoderai/slack-mcp-server` + 假 `SLACK_BOT_TOKEN`/`SLACK_TEAM_ID` → 8、`qwen-vision-mcp-server` + 假 `DASHSCOPE_API_KEY` → 1、`twelvelabs-mcp` 用它的 `twelvelabs-mcp-stdio` bin → 24、`@shopify/dev-mcp` + 75 秒超时 → 5）；
  其余（`mcp-server-axiom`、`@hubspot/mcp-server` 等）仍记为未测，不是坏了。
  假 token 就足以完成握手，所以这里的 clean 只覆盖工具面。
- `agentation-mcp` 展示了 transport 问题的另一面：它绑了 `*:4747`、README 却写仅回环，但它对非回环请求回 403、对外来 `Origin` 也回 403——因此 *not a finding*。它和 case 001 的差别在于有没有护栏，而不在于默认值。同类第二个样本：`@llmindset/hf-mcp-server` 在 stdio 模式下也开了 `*:3000`，但 Host 白名单把非 localhost/127.0.0.1 的请求一律回 403（`findings/hf-mcp.transport.json`）。
- 有两个 server 在同一个底层约定上翻车：对不在 `tools/list` 里的工具名发 `tools/call`，返回的是普通 JSON-RPC `result`，错误埋在文本里、没有 `isError: true`，而不是 `-32602` 协议错误——`@roychri/mcp-server-asana`（41 工具，5,926/周）和 `bitrix24-tasks-mcp-server`（49 工具，1,225/周）。按 `isError`（文档里的失败信号）分支的客户端会把它当成功。两者都不危险，修起来都很便宜。
- 打包坏了也算发现：`mongodb-mcp-server@3.6.0` 自 2026-12-15 起就装不上（issue #1794）；`tiny-http-mcp-server@0.1.138` 自 2026-12-14 起；`@pandacss/mcp@2.8.0` 自 2026-12-21 起（它依赖的 `@pandacss/config@2.8.0` 根本没发）。其中 `tiny-http-mcp-server` **已修好**：0.1.141 可装、仅回环且有 Origin 护栏（#805 已 close）。
  `@contentful/mcp-server@1.24.15` 自 2026-12-22 起装不上（它的 `@contentful/mcp-tools@0.12.71` 钉了 `contentful-export@^8.5.2`，npm 上 8.x 最高只有 8.5.1；issue contentful/contentful-mcp-server#675）。
- 又有三个包根本没带 `bin`（`tiny-stdio-mcp-server`、`@primeuix/mcp`、`@zapier/zapier-sdk-mcp`）——是 SDK 库发到了 npm，`npx -y` 只会报 `could not determine executable to run`，和 `@iobroker/mcp-server` 一样记为起不来。`@circleci/mcp-server-circleci`（25,788/周，13 工具）过了所有探针，但它自己的 stderr 声明自托管版已弃用、让改用托管版 MCP server——这是维护状态，不是 finding。

## 下一步

- （已报上游：`tiny-http-mcp-server` 打包问题 poe-platform/poe-code#805 已关闭并复测通过；`@pandacss/mcp@2.8.0` chakra-ui/panda#4186；pdf-server 修复 PR modelcontextprotocol/ext-apps#913；`@contentful/mcp-server@1.24.15` contentful/contentful-mcp-server#675；`@roychri/mcp-server-asana` roychri/mcp-server-asana#69。）
- 用它能兼容的 `mcp` 版本把 `mcp-server-sqlite` 拉起来（或者记为已归档）。
- 用一个一次性的本地 DSN 审 `mongodb-mcp-server@3.5.0`。
- 名录扩到 PyPI（pypistats）以及 npm 下载量前 100。
- 继续拿 harness 跑中小 server（周下载 5k–50k），有发现就报上游。
