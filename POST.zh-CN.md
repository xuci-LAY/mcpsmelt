# 发布稿（尚未发出）· Launch draft (zh-CN)

在没有第一个外部引用之前先别发——新账号只有一次机会。顺序：issue → 维护者回应 → 第一个引用 → 再发。
英文版：[`POST.md`](POST.md)

---

## Show HN

**标题：** Show HN: Mcpsmelt —— 我用行为探针查了 406 个 MCP server：247 个干净、5 个 medium + 4 个 low、136 个没测成

**正文：**

MCP server 的安装量已经很吓人了：`chrome-devtools-mcp`（每周 370 万次）、`@storybook/mcp`（330 万）、
`@modelcontextprotocol/server-pdf`（270 万）。每一个都是你的客户端会启动、并把工具调用交给它的进程。

这个生态有多糟，已经有好报告了（Spellwarden、米兰理工对 6.9 万个 server 的静态分析、canopii 给 1.15 万个打分）
——它们都停在"打个分"。我想要另一半：某个具体构建在你喂它对抗性输入时到底**干了什么**，以及修法长什么样。

所以做了这个：零依赖的 MCP 客户端，拉起 server、握手、枚举工具，跑六类探针（schema 合规、未知工具协议错误、
路径读/写逃逸、回环 SSRF、金丝雀泄露）。每条发现都带原始 JSON-RPC 报文和最小复现。

当前账本（406 个 server，2026-12-23）：

- **247 个 clean (probed)** —— 包含全部参考实现、`mcp-server-git`、`mcp-server-time`，以及 `chrome-devtools-mcp`（370 万/周，38 个工具）。最新一批——来自 npm registry 文本搜索的第三份名录，26 个 server——测得 `@playwright/mcp`（1362 万/周，25 工具）、`@bytebase/dbhub`（86.7 万/周，2 工具）、`firecrawl-mcp`（17.7 万/周，26）、`@netlify/mcp`（13.3 万/周，12）、`@launchdarkly/mcp-server`（13.3 万/周，30）、`@kubb/mcp`（10.8 万/周，8）、`@volcengine/kickart-open-mcp`（37.8 万/周，12）、`@hypic/retouchpro-mcp`（11.9 万/周，31）clean，以及 11 个 `@transcend-io/*` 子包在假 `TRANSCEND_API_KEY` 下 clean。
  其中 39 个是补上它们要的东西之后变 clean 的：`@azure/mcp` 和 `@azure-devops/mcp`（`server start`、org 参数），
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
  随后一批 npm 新包（68 个，2k–44k/周）又添了 40 行 clean：11 个补上缺的那一步就干净了（`@postman/postman-mcp-server` + 假 `POSTMAN_API_KEY` → 42 工具、`@velaro/mcp-server` + 假 `VELARO_MCP_KEY` → 966、`@cmssy/mcp-server` → 163、`@kintone/mcp-server` → 21、`datadog-mcp-server --apiKey --appKey` → 10、`@amap/amap-maps-mcp-server` → 12、`canvas-mcp-server` → 54、`@delorenj/mcp-server-trello` → 57、`@suthio/redash-mcp` → 67、`aicourse-mcp-server` → 1、`@microsoft/workiq mcp` → 3），29 个只靠 `npx -y` 就过了（`@spacefast/mcp` 584 工具、`loopctl-mcp-server` 降级静态仍有 340、`@avallon-labs/mcp` 255、`@porkbunllc/mcp-server` 169、`@pptx-viewer-mcp` 74、`@myspec/mcp-server` 62、`@debugmcp/mcp-debugger` 29、`@antv/mcp-server-chart` 27、`@statelyai/mcp` 25）。对同一份文本搜索名录做了第四轮，新增 45 个（28 clean），大多只靠 `npx -y`：`opencode-mcp`（67 工具）、`bambu-printer-mcp`（75）、`comfyui-mcp`（41）、`@cloudbase/cloudbase-mcp`（40）、`@usejunior/docx-mcp`（34）、`appium-mcp`（32）、`@metamask/device-mcp`（29）、`aiterm-mcp`（28）、`@codescene/codehealth-mcp`（28）、`@pecot/workflow-mcp`（21）、`ssh-mcp`（16）、`@google-cloud/storage-mcp`（15）、`@coding-solo/godot-mcp`（14）、`obsidian-mcp`（12，`serve --vault <dir>`）、`korean-law-mcp`（10）、`@cyanheads/pubmed-mcp-server`（9）、`@google-cloud/cloud-run-mcp`（8）、`n8n-mcp`（7）、`@qwen-code/node-repl-mcp`（2）、`@sylphlab/pdf-reader-mcp`（1）。第五轮扫同一份名录又入账 65 个 server，其中 30 个只靠 `npx -y` 就 clean：`creatosaurus-apollo-mcp`（143 工具）、`health-plus-mcp`（72）、`@pacedyn/mcp`（51）、`@salesforce/b2c-dx-mcp`（44）、`figma-console-mcp`（30）、`@browserless.io/mcp`（23）、`@taptap/maker`（22）、`document-mcp`（21）、`@primer/mcp`（20）、`@wdio/mcp`（18）、`@productbrain/mcp`（16）、`@google-cloud/observability-mcp`（13）、`@microsoft/postgres-mcp`（13，要 `run` 子命令）、`@codedroid/mcp`（11）、`@discourse/mcp`（9）、`mcp-local-rag`（9）、`@vibe/mcp`（9）、`@primevue/mcp`（8）、`mcp-gemini-app`（7）、`time-mcp`（6）、`@maildev/mcp`（5）、`gemini-mcp-tool`（5）、`@baseline-ui/mcp`（4）、`ag-mcp`（4）、`@infineon/design-system-mcp`（4）、`notion-mcp-server`（3）、`@mushi-mushi/mcp`（3）、`@react-aria/mcp`（3）、`sample-aws-pricing-calculator-mcp`（10）。
- **5 个 finding（medium）+ 4 个 low** —— `server-pdf` 监听 `0.0.0.0:3001`，`initialize`/`tools/list` 无鉴权即答，
  还带 `Access-Control-Allow-Origin: *`，它自己的日志都在警告这件事。但它确实挡住了白名单外的本地路径和
  明文 http URL，所以是 medium 不是 critical。issue：modelcontextprotocol/ext-apps#912。
  另外两个坏在同一条底层约定上：对不在 `tools/list` 里的工具名发 `tools/call`，返回的是 JSON-RPC **result**，
  错误埋在文本里、没有 `isError: true`，也不是 `-32602` 协议错误——按 `isError` 分支的客户端会读成调用成功。
  `@roychri/mcp-server-asana` 1.8.0（41 工具，5,926/周——issue roychri/mcp-server-asana#69）和
  `bitrix24-tasks-mcp-server` 1.8.0（49 工具，1,225/周——npm 元数据没有仓库地址，没有可提 issue 的地方）。
  low 的那个：`@fanyangmeng/ghost-mcp` 0.2.0（42 工具，9,978/周）**42 个工具的描述全是空字符串**、也没有 inputSchema，agent 无从挑选（`finding (low)`）；npm 元数据里同样没有仓库地址。第一轮 PyPI 又添两个：`mysql-mcp-server` 0.5.0（36,011/周）坏在同一条未知工具契约上（对不存在的工具发 `tools/call` → 普通 result、`isError: false`）；`nextcloud-mcp-server` 0.276.0（14,337/周）默认在 `0.0.0.0:9090` 起 Prometheus metrics server 且无鉴权（19 KB 指标，非回环网卡也能访问），而它的 MCP 应用本身正确绑 `127.0.0.1:8000`——`finding (low)`，函数自己的 docstring 还说专用端口是“防止指标外泄”。最新一批又添一个 low：`@larksuiteoapi/lark-mcp` 0.5.1（20,812/周，飞书/Lark 官方 server）。它显式 opt-in 的 `-m streamable` HTTP 模式只绑 `127.0.0.1`、也不发 CORS 头，但不校验 `Host`/`Origin`、也没有入站凭据：`initialize` 与 `tools/list`（19 工具，含 `im_v1_message_create`、`docx_v1_document_rawContent`）对 `Host: rebind.evil.example` + `Origin: http://rebind.evil.example` 回 `200`，DNS rebinding 页面可借已配置应用凭据驱动它。默认 stdio 模式是 clean 的。第五轮又添两个：`@edgescaleai/cube-mcp` 0.4.0（52 工具，4,764/周）对未知工具名返回普通 result、`isError: false`（medium；npm 仓库 `edgescaleai/cube-mcp` 在 GitHub 是 404，没有公开 tracker 可提）；`threejs-devtools-mcp` 0.5.0（69 工具，9,255/周）的 stdio 模式用不带 host 的 `httpServer.listen(port)` 启动 devtools 桥，于是绑 `*` 且无 Host/Origin 校验——从局域网 IP 访问 `/devtools_status` 与 `/bridge.js`（带 `Access-Control-Allow-Origin: *`）回 `200`，无凭据 WebSocket 升级回 `101`（low）。
- **14 个 not a finding（按设计）** —— `desktop-commander` 默认没有目录边界：它是全机器文件 + 终端工具，
  "逃出根目录"不适用。两个是网关：`mcp-proxy`（87.7 万/周）和 `supergateway`（11.7 万/周）默认把
  被包的 stdio server 暴露在所有网卡、入站无鉴权（两者 README 都写明了，并提供 `--host 127.0.0.1` / `--apiKey`）。
  第四个是 `agentation-mcp`：它在 `*:4747` 开了端口、README 却写仅回环，但对非回环请求回 `403`、对外来 `Origin` 也拒绝
  —— 是护栏，不是漏掉的默认值。第五个是 `@llmindset/hf-mcp-server`：stdio 模式下也开了 `*:3000`（本地网页 UI），
  但 Host 白名单把非 localhost/127.0.0.1 的请求一律回 `403`——同样是有护栏，不是漏掉的默认值。新一批里还有三个是同一件事的另一面：`@ironbee-ai/devtools`（devtools server：`content_save-as-pdf` 在调用者给的路径下写了 PDF、`navigation_go-to` 抓了回环 URL）、`@mearl/mcp-server`（`browser_send_request`）和 `a11y-mcp-server`（`test_accessibility`）——浏览器自动化/无障碍工具，干的正是它们写明的活。PyPI 侧还有两个：`markitdown-mcp`（`convert_to_markdown` 取了回环 URL，但把给它的任意 URI 转成 markdown 本来就是它写明的职责；`--http` 模式默认绑 `127.0.0.1`）和 PyPI 的 `mcp-proxy`（与 npm 那个是不同项目：默认绑 `127.0.0.1`、默认不开 CORS、可选 bearer token）。第十一个是 `mcpo`（13.4 万/周）：默认绑 `127.0.0.1:8000`，但 `--cors-allow-origins` 默认 `*` 且 `allow_credentials=True`，任意网页的 `Origin` 都被回显、跨源 `POST` 工具路由无 key 返回 200——README 写明了 `*` 默认，`SECURITY.md` 说未设 `--api-key` 时 API 对能访问到的人开放，所以记为按设计（建议加 `--api-key` 并固定 `--cors-allow-origins`）。第十二个是 `@letoribo/mcp-graphql-enhanced`（6 万/周）：`introspect-schema` 抓回环 URL 是因为内省传入的 endpoint URL 本就是它的活（mutation 默认关闭）；它 opt-in 的 HTTP 模式是护栏——绑回环、外来 `Host`/`Origin` → `403`，`PORT` 导致绑 `0.0.0.0` 时启动大声警告无鉴权。第五轮又两条：`@sellable/mcp`（230 工具；`load_csv_*` 读取调用方传入的 CSV 路径并回显表头）与 `@yoonion/mimi-seed-mcp`（248 工具；`naver_check_page` 抓取传入的 URL）。
- **136 个没测** —— 58 个要凭据（`axe-mcp-server`、`kubernetes-mcp-server`、`@apify/actors-mcp-server`、`@anyproto/anytype-mcp`、`@brave/brave-search-mcp-server`、`slack-mcp-server`、`@sentry/mcp-server`、`mcp-server-axiom`、`@hubspot/mcp-server`、`@aventurevc/mcp-server`——默认只走 HTTP、绑回环、无 Bearer key 回 401、外来 Origin 回 403；`outline-mcp-server`——默认 HTTP 绑 `127.0.0.1:6060`、要 key；`@upstash/mcp-server`、`backlog-mcp-server`、`@gongrzhe/server-gmail-autoauth-mcp`；`freee-mcp`（要先 `freee-mcp configure`）、`@cocal/google-calendar-mcp`（要 `gcp-oauth.keys.json`）、`@dopplerhq/mcp-server`、`@battlegrid/mcp-server`、`@typeroll/mcp-server`（假 key 被客户端校验拒掉）、`@structured-world/gitlab-mcp`——握手成功但没有 GitLab 实例时 0 工具；`ha-mcp`（要 `HOMEASSISTANT_TOKEN`）、`elevenlabs-mcp`（要 `ELEVENLABS_API_KEY`）、`falcon-mcp`、`pagerduty-mcp`、`mcp-gee-sweet`、`netsapiens-mcp`、`@imgly/codesign-mcp`、`@transcend-io/mcp-server-inventory`、`mcp-vision-server`、`@tacticlaunch/mcp-linear`、`resend-mcp`、`@tiberriver256/mcp-server-azure-devops`、`@taiga-ai/mcp-server`、`@atlassian-dc-mcp/jira`、`@trustao/qwen-image-edit-mcp`、`@thevgergroup/apollo-io-mcp`、`bitbucket-mcp`、`coderabbitai-mcp`、`post-engineer-mcp`、`@kud/mcp-jenkins`、`@mondaydotcomorg/monday-api-mcp`）；46 个起不来（`mcp-server-sqlite`、`argocd-mcp`、`mcps-logger`——不是 MCP server，是 stdio 日志接收器、`@storybook/mcp` / `@voltagent/mcp-server` / `@vouchington/mcp-server`——没 `bin`，是库、`@unthread-io/mcp-server`、`@iobroker/mcp-server`——没 `bin`、`@trackunit/serverside-mcp-tools`——Iris App SDK 的库、`@google-cloud/gcloud-mcp`——需要 gcloud CLI、`tiny-stdio-mcp-server` / `@primeuix/mcp` / `@zapier/zapier-sdk-mcp` / `@goke/mcp` / `@specprism/mcp-server` / `@tinycloud/mcp` / `@theia/ai-mcp-server`——没 `bin`、`@pecot/visual-mcp`——拒绝 Node 22.24.0，要 ≥ 24.22.1、`ai-hist`——启动即 `Bus error`、`@hasna/todos`——只打印任务 CLI 手册、没有 MCP 命令、`docusaurus-plugin-mcp-server`——构建期插件、`@microsoft/dataverse`——CLI，要 `dataverse mcp <url>`、`mcp-server-diff`——缺 `--config` 或 `--base`/`--target` 就退出、`cclsp`——缺 `CCLSP_CONFIG_PATH` 就退出、`@cloudflare/mcp-server-cloudflare`——缺 wrangler 配置就退出、`postgres-mcp` / `serper-mcp-server`——按 `mcp` 1.x SDK 写的，`uvx` 解析到 2.x 后报 `AttributeError`、`office-powerpoint-mcp-server` / `mcp-google-sheets`——`No module named 'mcp.server.fastmcp'`、`chroma-mcp`——pydantic `ImportError`、`windows-mcp`——要 `pywin32`、`arcade-mcp-server`——没有可执行文件、`github-mcp-extensions`——第 6 个 `mcp.server.fastmcp` 导入失败、`awslabs-mcp-lambda-handler`——入口导入了不存在的模块、`ha-mcp-dev`——预发布约束 `uvx` 解析不了、`expo-mcp`——要 `--dev-server-url`、`chatcut-desktop-mcp`——npm `EBADPLATFORM`，仅 macOS/Windows、`@univerjs-pro/sheets-mcp`——没 `bin`，是库）；32 个超时（`@mindstone/mcp-server-office`、`@flexprice/mcp-server`、`podman-mcp-server`、`@smartbear/mcp`、`@benborla29/mcp-server-mysql`——答了 `initialize`、不答 `tools/list`、`@superblocksteam/mcp-server`、`@contextstream/mcp-server`——启动器要先下载二进制、`@sap/mdk-mcp-server`、`@pandacss/mcp@2.7.0`、`@phantom/mcp-server`、`bailian-mcp-server`、`@sigmacomputing/slack-mcp-server`、`@memberjunction/ai-mcp-server`、`@reaatech/media-pipeline-mcp-server`（StreamableHTTP）、`@todoist/mcp`、`@auth0/auth0-mcp-server`、`puppeteer-mcp-server`、`@sshadows/zendesk-mcp-server`、`@confluentinc/mcp-confluent`、`@arabold/docs-mcp-server`、`converse-mcp-server`、`brightspace-mcp-server`、`ose-knowledge-mcp`——首次启动拉 torch、`@transcend-io/mcp-server-dsr`、`@flightradar24/fr24api-mcp`、`easyeda-mcp-pro`）。它们记的是 untested，不是 clean。

关于我们自己的一个错：今天早些时候我们报过三个“打包断裂”（`mongodb-js/mongodb-mcp-server#1794`、`contentful/contentful-mcp-server#675`、`chakra-ui/panda#4186`）。三个全是**我们探针机的 npm 镜像滞后**（`registry.npmmirror.com` 没同步三个包版本，而 `registry.npmjs.org` 上它们已经发了好几天）。我们已在公开评论里全部撤回，改用 `registry.npmjs.org` 复测，三个 server 现在都在 clean 名单里（分别 27、88、12 工具）。探针脚本里也留了一条关于所用 npm 源的备注。

想听两句反馈：

1. "clean (probed)" 是不是一个有用的信任单位？还是"没发现问题"太弱、不该公开？
2. 哪个探针是你真被咬过、而我们漏了的？

harness 是约 500 行零依赖 Python，自带一个故意写错的参考 server 和一个修好的双胞胎，你可以先确认探针分得开它们
（5 条 vs 0 条）再信上面任何一个字。一条命令：`python3 check.py --cmd "..."`。

---

## r/mcp

**标题：** 我用六类行为探针查了 406 个 MCP server —— 247 个干净、5 个 medium + 4 个 low、136 个没测成

正文同上，末尾加一句："如果你维护某个 server 想进账本，回仓库和启动命令；不管结果干不干净我都会跑完公开。"

---

## 预期质疑

- *"又一个扫描器。"* Corvus 等也在做动态测试；区别在发现**之后**——一条命令复现、最小修法、回归测试、上游 PR。
  账本的价值是每个构建的通过与不通过 + 上游链接，不是分数。
- *"探针太浅。"* 对——就六类，不是完整审计。所以每一行写的是 `clean (probed)` 永远不是 `secure`，
  仓库里也摆着好坏对照的标本。
- *"你谁啊？"* 一个新账号，带着可复现的 harness 和四份仍站得住的上下游报告：ext-apps#912（server-pdf）与修复 PR ext-apps#913、roychri/mcp-server-asana#69、poe-code#805（立案 11 分钟后关闭为已完成，`tiny-http-mcp-server@0.1.141` 复测通过，账本保留了修复前后）。同一天我们另报的三个（mongodb#1794、panda#4186、contentful#675）查明是我们自己的 npm 镜像滞后——我们在公开评论里认了、撤回了、切到 `registry.npmjs.org` 复测，三个都 clean。全部 30 秒能重跑，这就是回复。
