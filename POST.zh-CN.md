# 发布稿（尚未发出）· Launch draft (zh-CN)

在没有第一个外部引用之前先别发——新账号只有一次机会。顺序：issue → 维护者回应 → 第一个引用 → 再发。
英文版：[`POST.md`](POST.md)

---

## Show HN

**标题：** Show HN: Mcpsmelt —— 我用行为探针查了 149 个 MCP server：95 个干净、3 个 medium、46 个没测成

**正文：**

MCP server 的安装量已经很吓人了：`chrome-devtools-mcp`（每周 370 万次）、`@storybook/mcp`（330 万）、
`@modelcontextprotocol/server-pdf`（270 万）。每一个都是你的客户端会启动、并把工具调用交给它的进程。

这个生态有多糟，已经有好报告了（Spellwarden、米兰理工对 6.9 万个 server 的静态分析、canopii 给 1.15 万个打分）
——它们都停在"打个分"。我想要另一半：某个具体构建在你喂它对抗性输入时到底**干了什么**，以及修法长什么样。

所以做了这个：零依赖的 MCP 客户端，拉起 server、握手、枚举工具，跑六类探针（schema 合规、未知工具协议错误、
路径读/写逃逸、回环 SSRF、金丝雀泄露）。每条发现都带原始 JSON-RPC 报文和最小复现。

当前账本（149 个 server，2026-12-22）：

- **95 个 clean (probed)** —— 包含全部参考实现、`mcp-server-git`，以及 `chrome-devtools-mcp`（370 万/周，38 个工具）。
  其中 28 个是补上它们要的东西之后变 clean 的：`@azure/mcp` 和 `@azure-devops/mcp`（`server start`、org 参数），
  三个只差一个文件或多等一会儿（`@ivotoby/openapi-mcp-server` + OpenAPI spec、`@ui5/mcp-server`、
  `excalidraw-mcp-server` —— 70 秒才过），
  另二十个只差一个 token 或参数 —— `@notionhq/notion-mcp-server`、`@zereight/mcp-gitlab`、`@supabase/mcp-server-supabase`、
  `@xeroapi/xero-mcp-server`、`@currents/mcp`、`@thirdstrandstudio/mcp-figma`、`@browserstack/mcp-server`、
  `@zencoderai/slack-mcp-server`、`@qase/mcp-server`（59 工具）、`@tsmztech/mcp-server-salesforce`（15 工具）、
  `actual-mcp-server`（`--stdio` + 假环境变量）、`@octopusdeploy/mcp-server`（假 server URL + key → 30 工具）、
  `figma-mcp-server`（假 `FIGMA_API_KEY` → 55 工具）、`@winor30/mcp-server-datadog`（假 `DATADOG_API_KEY`/`DATADOG_APP_KEY` → 21 工具）、
  `@shortcut/mcp`（假 `SHORTCUT_API_TOKEN` → 56 工具）、`@runpod/mcp-server`（假 `RUNPOD_API_KEY` → 147 工具）、
  `@esaio/esa-mcp-server`（假 `ESA_ACCESS_TOKEN` → 22 工具）、`@z_ai/mcp-server`（假 `Z_AI_API_KEY` → 8 工具）、
  `@nexus2520/bitbucket-mcp-server`（假 `BITBUCKET_USERNAME` + `BITBUCKET_APP_PASSWORD` → 20 工具）、
  `@nexus2520/jira-mcp-server`（假 `JIRA_EMAIL`/`JIRA_API_TOKEN` → 6 工具）（假值甚至什么都不用就给握手了），再加 `qwen-vision-mcp-server`（假 `DASHSCOPE_API_KEY` → 1 工具）、`twelvelabs-mcp`（用它的 `twelvelabs-mcp-stdio` bin → 24 工具）、`@shopify/dev-mcp`（75 秒超时下 clean，5 工具）。`tiny-http-mcp-server` 在 0.1.138 装不上，poe-code#805 后上游修复，0.1.141 复测 clean（HTTP、仅回环、外来 Origin 被拒）。
- **3 个 finding（medium）** —— `server-pdf` 监听 `0.0.0.0:3001`，`initialize`/`tools/list` 无鉴权即答，
  还带 `Access-Control-Allow-Origin: *`，它自己的日志都在警告这件事。但它确实挡住了白名单外的本地路径和
  明文 http URL，所以是 medium 不是 critical。issue：modelcontextprotocol/ext-apps#912。
  另外两个坏在同一条底层约定上：对不在 `tools/list` 里的工具名发 `tools/call`，返回的是 JSON-RPC **result**，
  错误埋在文本里、没有 `isError: true`，也不是 `-32602` 协议错误——按 `isError` 分支的客户端会读成调用成功。
  `@roychri/mcp-server-asana` 1.8.0（41 工具，5,926/周——issue roychri/mcp-server-asana#69）和
  `bitrix24-tasks-mcp-server` 1.8.0（49 工具，1,225/周——npm 元数据没有仓库地址，没有可提 issue 的地方）。
- **5 个 not a finding（按设计）** —— `desktop-commander` 默认没有目录边界：它是全机器文件 + 终端工具，
  "逃出根目录"不适用。两个是网关：`mcp-proxy`（87.7 万/周）和 `supergateway`（11.7 万/周）默认把
  被包的 stdio server 暴露在所有网卡、入站无鉴权（两者 README 都写明了，并提供 `--host 127.0.0.1` / `--apiKey`）。
  第四个是 `agentation-mcp`：它在 `*:4747` 开了端口、README 却写仅回环，但对非回环请求回 `403`、对外来 `Origin` 也拒绝
  —— 是护栏，不是漏掉的默认值。第五个是 `@llmindset/hf-mcp-server`：stdio 模式下也开了 `*:3000`（本地网页 UI），
  但 Host 白名单把非 localhost/127.0.0.1 的请求一律回 `403`——同样是有护栏，不是漏掉的默认值。
- **46 个没测** —— 15 个要凭据（`mongodb-mcp-server`：3.6.0 根本装不上，npm 依赖缺失，issue
  mongodb-js/mongodb-mcp-server#1794；`axe-mcp-server`、`kubernetes-mcp-server`、`@apify/actors-mcp-server`、
  `@anyproto/anytype-mcp`、`@brave/brave-search-mcp-server`、`slack-mcp-server`、`@sentry/mcp-server`、
  `mcp-server-axiom`、`@hubspot/mcp-server`、`@aventurevc/mcp-server`——默认只走 HTTP、绑回环、无 Bearer key 回 401、
  外来 Origin 回 403——`outline-mcp-server`——默认 HTTP 绑 `127.0.0.1:6060`、要 key——以及 `@upstash/mcp-server`、`backlog-mcp-server`、`@gongrzhe/server-gmail-autoauth-mcp`）；15 个起不来（`mcp-server-sqlite`、`argocd-mcp`、
  `mcps-logger`——不是 MCP server，是 stdio 日志接收器、`@pandacss/mcp` 2.8.0——钉死未发布的
  `@pandacss/config@2.8.0`、`@storybook/mcp` / `@voltagent/mcp-server` / `@vouchington/mcp-server`——没 `bin`，
  是库包、`@unthread-io/mcp-server`、`@iobroker/mcp-server`——没 `bin`、`@trackunit/serverside-mcp-tools`——Iris App SDK 的库、
  `@contentful/mcp-server` 1.24.15——它的 `@contentful/mcp-tools@0.12.71` 钉了 `contentful-export@^8.5.2`，npm 上 8.x 最高只有 8.5.1，issue
  contentful/contentful-mcp-server#675、`@google-cloud/gcloud-mcp`——需要 gcloud CLI、`tiny-stdio-mcp-server` / `@primeuix/mcp` / `@zapier/zapier-sdk-mcp`——没 `bin`，是库）；16 个超时（`@mindstone/mcp-server-office`、`@flexprice/mcp-server`、`podman-mcp-server`、`@smartbear/mcp`、
  `@benborla29/mcp-server-mysql`——答了 `initialize`、不答 `tools/list`、`@superblocksteam/mcp-server`、
  `@contextstream/mcp-server`——启动器要先下载二进制、`@sap/mdk-mcp-server`、`@pandacss/mcp@2.7.0`、
  `@phantom/mcp-server`、`bailian-mcp-server`、`@sigmacomputing/slack-mcp-server`、`@memberjunction/ai-mcp-server`、`@reaatech/media-pipeline-mcp-server`（StreamableHTTP）、`@todoist/mcp`、`@auth0/auth0-mcp-server`）。它们记的是 untested，不是 clean。

想听两句反馈：

1. "clean (probed)" 是不是一个有用的信任单位？还是"没发现问题"太弱、不该公开？
2. 哪个探针是你真被咬过、而我们漏了的？

harness 是约 500 行零依赖 Python，自带一个故意写错的参考 server 和一个修好的双胞胎，你可以先确认探针分得开它们
（5 条 vs 0 条）再信上面任何一个字。一条命令：`python3 check.py --cmd "..."`。

---

## r/mcp

**标题：** 我用六类行为探针查了 149 个 MCP server —— 95 个干净、3 个 medium、46 个没测成

正文同上，末尾加一句："如果你维护某个 server 想进账本，回仓库和启动命令；不管结果干不干净我都会跑完公开。"

---

## 预期质疑

- *"又一个扫描器。"* Corvus 等也在做动态测试；区别在发现**之后**——一条命令复现、最小修法、回归测试、上游 PR。
  账本的价值是每个构建的通过与不通过 + 上游链接，不是分数。
- *"探针太浅。"* 对——就六类，不是完整审计。所以每一行写的是 `clean (probed)` 永远不是 `secure`，
  仓库里也摆着好坏对照的标本。
- *"你谁啊？"* 一个新账号，带着可复现的 harness 和七份已提交的上游报告（ext-apps#912 与修复 PR ext-apps#913、mongodb-mcp-server#1794、poe-code#805、panda#4186、contentful/contentful-mcp-server#675、roychri/mcp-server-asana#69）。
  其中一份已经落地：poe-code#805 立案 11 分钟后被关闭为已完成，`tiny-http-mcp-server@0.1.141` 复测通过——账本保留了修复前后的对照。
  全部 30 秒能重跑，这就是回复。
