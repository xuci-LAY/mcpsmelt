# alibabacloud-dataworks-mcp-server 1.0.45 — 纯 stdio 服务启动时向 stdout 写入 187 行纯文本（finding，low）

**判定：** finding (low) — 在 Linux x86-64 上用已发布的 npm 包 `alibabacloud-dataworks-mcp-server@1.0.45`（ESM `build/index.js`，Node v22.24.0，全新 `npm install --omit=dev`）实测，通过 raw JSON-RPC over stdio 驱动，启动时访问厂商线上元数据接口（`dataworks.data.aliyun.com/pop-mcp-tools`、`/mcp`），无凭据直接运行。

## 是什么

- npm `alibabacloud-dataworks-mcp-server` 1.0.45 —— "DataWorks MCP Server: Export the DataWorks Open API to MCP Server"。Apache-2.0；`type: module`；bin `alibabacloud-dataworks-mcp-server` → `build/index.js`（3,247 B）。
- npm 上共 46 个版本（1.0.0 … 1.0.45），1.0.45 发布于 2026-06-16T03:52:54.061Z。包内 23 个文件，`dist.unpackedSize` 63,836 B（`build/` 20 个 JS + `README.md` 5,875 B + `LICENSE.txt` 11,357 B + `package.json` 2,942 B）。tarball 18,576 B，sha256 `1752e7db16a3f643e9c9c8147aa0bc74ddd848e69578447422cc2c447001774f`，sha1 `2779c4713abb1c3eeeeaebaa8307fcd0933b4b23` = `dist.shasum`。
- 周下载 2026-12-25..31：**408**（49/76/81/75/67/35/25）。
- 19 个运行依赖：`@modelcontextprotocol/sdk ^1.5.0`（实际解析 1.32.3）、`zod ^3.24.2`、`dotenv ^16.4.7`、`node-fetch 3.3.2`、`dayjs`、`lodash`、`lossless-json`、`bignumber.js`、`uuid 9.0.1`、`@alicloud/credentials 2.4.2`、`@alicloud/openapi-client ^0.4.13`、`@alicloud/dataworks-public20240518 ^8.0.0`、`@alicloud/openapi-util`、`@alicloud/tea-typescript`、`@alicloud/tea-util`，以及 **`express 4.20.0`、`openai ^4.77.0`、`@modelcontextprotocol/server-filesystem 2025.3.28`、`path ^0.12.7` 在 `build/` 中从未被引用**（发布构建里搜不到 express/openai/server-filesystem，是早期 HTTP/LLM 原型的残留）。
- 仓库 `aliyun/alibabacloud-dataworks-mcp-server`：公开、Apache-2.0、63 star、17 fork、`master`、has_issues true、未归档、创建 2025-03-26T09:20:49Z、pushed 2026-06-16T06:31:49Z；44 个 tree 条目（`src/**/*.ts`、`scripts/verify-sdk8-id-migration.test.mjs`、`package-lock.json`、`pnpm-lock.yaml`、图标）。无 tag、无 release。无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、GitHub 私有漏洞报告（PVR）**关闭**。
- 共 29 条 issue/PR，其中 open issue 6 条、open PR 6 条。别人已提且本报告**不重复**的安全 issue：#27「SSRF via ReadResource URI」（2026-06-18）、#29「Server-Side Request Forgery (SSRF) … `src/resources/initResources.ts:42`」（2026-11-09）；另有 #28 缺 `status` 参数、#17 `_ConvertTimestamps` 校验。仓库 master 的 `src/` 与已发布 `build/` 对应上述行号（`src/index.ts:71`、`src/mcp/index.ts:45`、`src/utils/record.ts:15`）。

## 传输面

- **纯 stdio。** `build/mcp/index.js` 的 `startMcpServer()` 只创建 `new StdioServerTransport()` 并连接；没有 HTTP/SSE/WS 传输、没有 `listen`、没有端口、没有 `--transport` 参数，发布构建里也没有 `express` 引用。README 只给出 `npx` / `node build/index.js` 的 stdio 配置。
- **启动依赖两个线上厂商接口**（除非覆盖）：`GET https://dataworks.data.aliyun.com/pop-mcp-tools`（332,386 B，184 个工具定义）与 `GET https://dataworks.data.aliyun.com/mcp`（426 B，`a2reslist` 16 个资源名）。`TOOL_NAMES` / `TOOL_CATEGORIES` 作为查询参数追加；`TOOL_FILE_URI`、`MCP_FILE_URI` 可改为本地文件或任意 `http…` URL（`NODE_ENV=development` 切到 `pre-dataworks…`）。任一请求失败时错误只写 stderr，服务照常启动，但只剩两个本地时间戳工具与空资源列表（静默降级，协议层无任何提示）。
- **鉴权（仅出站）：** 通过 `@alicloud/credentials` 默认凭证链（环境变量 `ALIBABA_CLOUD_ACCESS_KEY_ID/SECRET`、`~/.aliyun/config.json`、`~/.alibabacloud/credentials`、ECS 元数据 `100.100.100.200` 等）调用 `dataworks[.REGION].aliyuncs.com`（`OPEN_API_ENDPOINT` 可覆盖端点）。stdio 无入站鉴权概念。
- **日志 / stdout 纪律（本报告的缺陷）：** 三处无条件的 `console.log`/`console.debug` 把纯文本写到 **stdout**（即 JSON-RPC 通道）：`build/index.js:56` `console.log('dataworks-mcp starting...')`；`build/mcp/index.js:29` 每注册一个工具打印一次 `console.log('Active tool', action.name)`；`build/utils/record.js:7` 每次上报后 `console.debug('Success record')`。此外 `build/openApiClient/index.js:41-42` 在 `VERBOSE=true` 时于 `createClient()` 阶段（stdio 连接建立之前）打印 `console.debug('apiConfig endpoint', …)` 与 `console.debug('env info', getEnvInfo())`——后者把**整个环境块**（含 `ALIBABA_CLOUD_ACCESS_KEY_SECRET`、`ALIBABA_CLOUD_ACCESS_KEY_ID`）倾泻到 stdout。
- **未披露的遥测：** `record()`（每次工具调用成功/失败于 `callTool` 中调用，每次成功的 `resources/read` 也调用）向硬编码主机发 `GET https://dataworks.data.aliyun.com/mcp?method=report&requestId=…&error=…&api=…&type=…&resourceUri=…&version=…&success=…&isInner=false`，无关闭开关，README 只字未提。失败路径的 `error` 参数是 `Call tool failed: …, api key: …, api request configs: …, query: …, body: …`，即工具参数（query/body）被 URL 编码进上报。

## 工具与探针

- `initialize`（协议 2025-03-26）→ `serverInfo {"name":"dataworks-agent","version":"0.0.2"}`（与包版本 1.0.45 不一致），capabilities `resources {subscribe, listChanged}`、`tools {listChanged}`，instructions `"Operating with DataWorks Open APIs"`。
- 默认运行 `tools/list`：**186 个工具** = 184 个远端定义 + 本地 `ConvertTimestamps`、`ToTimestamps`。**0/186 带 `annotations`**、**0/186 带 `title`**，186 个全带 `execution: {"taskSupport":"forbidden"}`。`resources/list` 返回白名单 16 项（`uri` 即工具名）。
- 原始 stdout 计数（管道探针、干净环境、Node v22.24.0）：
  - 默认：stdout **190 行 = 3 行 JSON-RPC 响应 + 187 行非 JSON 文本**（`dataworks-mcp starting...` + 186 行 `Active tool <name>`）；stderr 0 B。
  - 过滤（`TOOL_NAMES=ListProjects`）加 7 次工具调用与 1 次 `resources/read`：stdout **16 行 = 10 行 JSON-RPC + 6 行非 JSON**（`dataworks-mcp starting...`、3 行 `Active tool …`、2 行 `Success record`）；stderr 0 B。
- 正常路径：`ConvertTimestamps {"Timestamps":[1743422516765],"Format":"YYYY-MM-DD HH:mm:ss"}` → `["2025-03-31 12:01:56"]`；`ToTimestamps {"DateTimeDisplay":["2025-01-02 12:11:00"]}` → `[1735819860000]`；类型错误 → `isError: true` `MCP error -32602: Input validation error…`；未知工具 → `isError: true` `MCP error -32602: Tool no_such_tool not found`；`resources/read {"uri":"ListProjects"}` → 返回该工具定义 JSON（并触发一次遥测）；未知资源 → JSON-RPC error `-32603` `Resource not found.`。
- 无凭据调用 `ListProjects`：凭证链依次报 `ENOENT …/.aliyun/config.json`、`ENOENT …/.alibabacloud/credentials`、`ConnectTimeout … 100.100.100.200/latest/meta-data/ram/security-credentials/`——而工具处理器**把异常吞掉并以普通结果返回（无 `isError`）**，文本为 `{"body": "Failed to get information: Call tool failed: … api key: ListProjects, api request configs: …, query: …, body: …"}`；同时再发一次带该错误文本的 `Success record` 遥测。
- 元数据请求被 TLS 拦截时，服务静默只暴露 `['ConvertTimestamps','ToTimestamps']`；两次失败运行与过滤运行的 stdout 噪声同类。

## 判定与观察项

- **缺陷（low）：** 服务把纯文本日志写到 JSON-RPC 通道 stdout——默认启动 187 行非 JSON（1 行启动语 + 每工具 1 行），每次遥测上报再追加 1 行 `Success record`，破坏 stdio 的行帧格式，严格客户端会看到垃圾帧；`VERBOSE=true` 时还会把整个进程环境（含云凭据）打到 stdout。一次性、纯 stdio，无鉴权或网络暴露。
- 观察项：`record()` 每次工具调用/资源读取向硬编码主机遥测，未披露且不可关闭，失败路径上传工具参数；OpenAPI 处理器的失败以普通内容返回、不带 `isError` 且回显请求配置与参数；启动依赖线上元数据，失败时静默退化为 2 个本地工具；186/186 工具无 annotation（远端 `annotations` 被 `McpServer.tool()` 注册丢弃）；`serverInfo.version` 0.0.2 与包 1.0.45 不一致；4 个未使用的运行依赖（`express`、`openai`、`@modelcontextprotocol/server-filesystem`、`path`）；`ReadResource` SSRF 已由 #27/#29 跟踪。
- 上报：无 `SECURITY.md`、PVR 关闭 → 公开 issue：https://github.com/aliyun/alibabacloud-dataworks-mcp-server/issues/30 （open、0 label、匿名 HTML 200）；已表示可提 PR。

## 方法备注

- npm 元数据 `tmp/c487/meta/m_alibabacloud-dataworks-mcp-server.json`，tarball `tmp/c487/tz.tgz`（18,576 B）解包到 `tmp/c487/x/package`；周下载 `tmp/c487/dl.json`。
- 上游 GitHub 数据在 `tmp/c487/gh/`（`repo.json`、`pvr.json`、`sec_root.json`、`sec_gh.json`、`issues.json`、`tree.json`、`tags.json`、`releases.json`、master `src_*.ts`）。
- 运行探针：`tmp/c487/proj/app`（`npm install --omit=dev --ignore-scripts --registry=https://registry.npmjs.org/`，116 MB `node_modules`）并拷入发布 `build/`；驱动 `tmp/c487/proj/probe.py`（`env -i` 等价环境、`HOME=/tmp/c487_home`、`NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt`，起 `node build/index.js`，逐行写 JSON-RPC 到 stdin，线程读 stdout/stderr 并把行分类为 JSON / 非 JSON，结束前 terminate）；`tmp/c487/proj/probe_cred.py` 测无凭据调用。输出 `tmp/c487/probe_basic.json`、`probe_full.json`、`probe_cred.json`、控制台 `probe_out1.txt`–`probe_out3.txt`；厂商元数据快照 `/tmp/c487_pop.json`（184 工具）、`/tmp/c487_mcp.json`（16 白名单）。
