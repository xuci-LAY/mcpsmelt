# 发布稿（尚未发出）· Launch draft (zh-CN)

在没有第一个外部引用之前先别发——新账号只有一次机会。顺序：issue → 维护者回应 → 第一个引用 → 再发。
英文版：[`POST.md`](POST.md)

---

## Show HN

**标题：** Show HN: Mcpsmelt —— 我用行为探针查了 77 个 MCP server：49 个干净、1 个 medium、23 个没测成

**正文：**

MCP server 的安装量已经很吓人了：`chrome-devtools-mcp`（每周 370 万次）、`@storybook/mcp`（330 万）、
`@modelcontextprotocol/server-pdf`（270 万）。每一个都是你的客户端会启动、并把工具调用交给它的进程。

这个生态有多糟，已经有好报告了（Spellwarden、米兰理工对 6.9 万个 server 的静态分析、canopii 给 1.15 万个打分）
——它们都停在"打个分"。我想要另一半：某个具体构建在你喂它对抗性输入时到底**干了什么**，以及修法长什么样。

所以做了这个：零依赖的 MCP 客户端，拉起 server、握手、枚举工具，跑六类探针（schema 合规、未知工具协议错误、
路径读/写逃逸、回环 SSRF、金丝雀泄露）。每条发现都带原始 JSON-RPC 报文和最小复现。

当前账本（77 个 server，2026-12-22）：

- **49 个 clean (probed)** —— 包含全部参考实现、`mcp-server-git`，以及 `chrome-devtools-mcp`（370 万/周，38 个工具）。
  其中 14 个是补上它们要的东西之后变 clean 的：`@azure/mcp` 和 `@azure-devops/mcp`（`server start`、org 参数），
  两个只差一个文件或多等一会儿（`@ivotoby/openapi-mcp-server` + OpenAPI spec、`@ui5/mcp-server`），
  另十个只差一个 token 或参数 —— `@notionhq/notion-mcp-server`、`@zereight/mcp-gitlab`、`@supabase/mcp-server-supabase`、
  `@xeroapi/xero-mcp-server`、`@currents/mcp`、`@thirdstrandstudio/mcp-figma`、`@browserstack/mcp-server`、
  `@zencoderai/slack-mcp-server`、`@qase/mcp-server`（59 工具）、`@tsmztech/mcp-server-salesforce`（15 工具）（假值甚至什么都不用就给握手了）。
- **1 个 finding（medium）** —— `server-pdf` 监听 `0.0.0.0:3001`，`initialize`/`tools/list` 无鉴权即答，
  还带 `Access-Control-Allow-Origin: *`，它自己的日志都在警告这件事。但它确实挡住了白名单外的本地路径和
  明文 http URL，所以是 medium 不是 critical。issue：modelcontextprotocol/ext-apps#912。
- **4 个 not a finding（按设计）** —— `desktop-commander` 默认没有目录边界：它是全机器文件 + 终端工具，
  "逃出根目录"不适用。两个是网关：`mcp-proxy`（87.7 万/周）和 `supergateway`（11.7 万/周）默认把
  被包的 stdio server 暴露在所有网卡、入站无鉴权（两者 README 都写明了，并提供 `--host 127.0.0.1` / `--apiKey`）。
  第四个是 `agentation-mcp`：它在 `*:4747` 开了端口、README 却写仅回环，但对非回环请求回 `403`、对外来 `Origin` 也拒绝
  —— 是护栏，不是漏掉的默认值。
- **23 个没测** —— `mongodb-mcp-server`（3.6.0 根本装不上：npm 依赖缺失，issue
  mongodb-js/mongodb-mcp-server#1794）、`tiny-http-mcp-server`（0.1.138 装不上：依赖别名指向一个不存在的 npm scope）、
  `mcp-server-sqlite`（在当前 `mcp` 下起不来）、`axe-mcp-server`（退出：要 `AXE_API_KEY`）；`kubernetes-mcp-server` 和 `@apify/actors-mcp-server`（前者要 kubeconfig、后者要 `APIFY_TOKEN` 才肯握手）；`podman-mcp-server`（超时；要 Podman 运行时）、`@anyproto/anytype-mcp`（需要运行中的 Anytype API）、`argocd-mcp`（要传 argocd 地址参数）、`@brave/brave-search-mcp-server`（要 `BRAVE_API_KEY`）、`slack-mcp-server`（要 Slack token）、`mcps-logger`（不是 MCP server，是 stdio 日志接收器）、`@pandacss/mcp`（2.8.0 装不上：钉死了 `@pandacss/config@2.8.0`，而这个版本根本没发布；2.7.0 装得上但握不上手）、`@sentry/mcp-server`（要 `auth login`）、`@storybook/mcp` / `@voltagent/mcp-server` / `@vouchington/mcp-server`（没有 `bin` —— 库包，`npx` 无可执行文件），以及另外 4 个即使补了能猜到的假 token 重试、55–95 秒内仍握不上手的：`mcp-server-axiom`（要 `AXIOM_TOKEN`）、`@hubspot/mcp-server`（要 `PRIVATE_APP_ACCESS_TOKEN`）、`@smartbear/mcp`、`@benborla29/mcp-server-mysql`（答了 `initialize`，没答 `tools/list`）。
  它们记的是 untested，不是 clean。`@aventurevc/mcp-server` 默认只走 HTTP：绑 `127.0.0.1:3333`，不带 Bearer key 回 401、外来 `Origin` 回 403——要凭据。

想听两句反馈：

1. "clean (probed)" 是不是一个有用的信任单位？还是"没发现问题"太弱、不该公开？
2. 哪个探针是你真被咬过、而我们漏了的？

harness 是约 500 行零依赖 Python，自带一个故意写错的参考 server 和一个修好的双胞胎，你可以先确认探针分得开它们
（5 条 vs 0 条）再信上面任何一个字。一条命令：`python3 check.py --cmd "..."`。

---

## r/mcp

**标题：** 我用六类行为探针查了 77 个 MCP server —— 49 个干净、1 个 medium、23 个没测成

正文同上，末尾加一句："如果你维护某个 server 想进账本，回仓库和启动命令；不管结果干不干净我都会跑完公开。"

---

## 预期质疑

- *"又一个扫描器。"* Corvus 等也在做动态测试；区别在发现**之后**——一条命令复现、最小修法、回归测试、上游 PR。
  账本的价值是每个构建的通过与不通过 + 上游链接，不是分数。
- *"探针太浅。"* 对——就六类，不是完整审计。所以每一行写的是 `clean (probed)` 永远不是 `secure`，
  仓库里也摆着好坏对照的标本。
- *"你谁啊？"* 一个新账号，带着可复现的 harness 和五份已提交的上游报告（ext-apps#912 与修复 PR ext-apps#913、mongodb-mcp-server#1794、poe-code#805、panda#4186）。
  其中一份已经落地：poe-code#805 立案 11 分钟后被关闭为已完成，`tiny-http-mcp-server@0.1.141` 复测通过——账本保留了修复前后的对照。
  全部 30 秒能重跑，这就是回复。
