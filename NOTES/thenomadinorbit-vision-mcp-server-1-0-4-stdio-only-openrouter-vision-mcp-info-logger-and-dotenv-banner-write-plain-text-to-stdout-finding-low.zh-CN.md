# @thenomadinorbit/vision-mcp-server 1.0.4 — 纯 stdio 的 OpenRouter 视觉 MCP；INFO 日志与 dotenv 横幅把纯文本写到 stdout，污染 JSON-RPC 流（finding，low）

**判定：** finding (low) — Node v22.24.0（Linux）下基于 npm tarball 实测。该包是纯 stdio MCP 服务（仅 `StdioServerTransport`，无监听、无 HTTP 面），提供 2 个工具（`analyze_image`、`list_models`）。缺陷：内置 `Logger` 把 DEBUG/INFO/WARN 分别交给 `console.debug`/`console.info`/`console.warn`，且只要 `NODE_ENV !== 'production'` 就默认开启；同时 `dotenv` 17 以横幅模式加载。正常运行时（未设 `NODE_ENV`），原始 stdout 共 **17 行：6 行 JSON-RPC 消息 + 11 行纯文本**（1 行 dotenv 横幅 + 5 行启动 INFO + 5 行每次调用 INFO）。MCP stdio 规范要求 stdout 只能输出 JSON-RPC 消息。已提公开 issue（仓库无 SECURITY.md、PVR 关；README 的安全章节直接指向公开 issue）。

## 基本情况

- npm `@thenomadinorbit/vision-mcp-server` 1.0.4 ——“MCP server for AI vision analysis via OpenRouter”。MIT，ESM，`main` `build/main.js`，`bin` `vision-mcp` → `./build/main.js`，engines node >=18。依赖 `dotenv ^17.2.2`、`node-fetch ^3.3.2`、`sharp ^0.34.4`；**peerDependencies** `@modelcontextprotocol/sdk ^1.18.0`（不是普通依赖，只因 npm 7+ 自动安装 peer 才有 SDK，今日解析到 1.32.3）。5 个版本；1.0.4 发布于 2025-10-07T21:16:21.629Z；`build/` 下 14 个编译 JS（整洁架构目录），解包 80,307 B，tarball 20,649 B，sha256 `0ee3a9ce…`，shasum `e4f71ae1…`（与 tarball sha1 一致）。周下载 2026-12-25..31 = **433**（50/51/42/71/102/70/47）。
- 仓库：npm `repository` 写 `TheNomadInOrbit/vision-mcp-server`，GitHub API 实际为 `TheNomadInOrbit/Vision-MCP-Server`（改名）。公开、MIT、19 star、2 fork、main、has_issues true、未归档，创建 2025-09-29T21:03:27Z，推送 2025-10-09T22:43:40Z；22 个 blob（`src/` TypeScript、`.env.example`、README、CHANGELOG）。无 `SECURITY.md`（根/.github 均 404）、PVR `enabled: false`、0 issue / 0 PR。上游 `src/infrastructure/utils/Logger.ts`、`src/infrastructure/config/AppConfig.ts` 与发布 build 一致（同样 `console.info`、同样 `dotenv` `config()`），`main` 的 package.json 也是 1.0.4。

## 传输面（静态，`build/`）

- **传输**：仅 `McpServer.start()` 里的 `new StdioServerTransport()`。无 HTTP/SSE/WS 代码、无监听、无端口、无 `--transport` 参数。`main.js` 有 `import 'dotenv/config'`，`AppConfig.js` 模块加载时又调用 `dotenv.config()`。
- **工具（2 个，0 个 annotation）**：`analyze_image`（必填 `source`：文件路径或 http/https URL；可选 `model`、`prompt`）和 `list_models`（无参数）。`analyze_image` 由 `ImageProcessor` 读文件或 `node-fetch` 拉 URL，经 `sharp` 校验、缩放、base64 后 POST 到 `${OPENROUTER_BASE_URL}/chat/completions`（`Authorization: Bearer ${OPENROUTER_API_KEY}`，默认 base `https://openrouter.ai/api/v1`，默认模型 `anthropic/claude-3.5-sonnet`）。未知工具名走 `default: throw new Error(...)`。
- **无 key 即退出**：未设 `OPENROUTER_API_KEY` 时 `ConfigManager.validateConfig()` 在 import 阶段抛错 → 进程 exit 1，stderr 打栈（stdout 仅有 dotenv 横幅）。
- **日志**：`Logger.logToConsole` 把 DEBUG→`console.debug`、INFO→`console.info`、WARN→`console.warn`、ERROR→`console.error`；默认 `LOG_LEVEL=info`、`enableConsole = NODE_ENV !== 'production'`（`AppConfig.js`）。因此所有 INFO 都进 **stdout**。启动 5 行：`Application initialized successfully`、`Starting Vision MCP Server...`、`Starting MCP server...`、`MCP server started successfully`、`Vision MCP Server is running on stdio`；每次调用还有 `Tool called: <name>`、`Processing vision request`、`Starting vision analysis with model: <model>`、`Vision analysis completed successfully`。README 还把这些启动日志当作正常终端输出展示。
- **dotenv 17 横幅**：`dotenv.config()` 未加 `quiet: true` 时用 `console.log` 打印 `◇ injected env (0) from .env // tip: …` → stdout，**即使 `NODE_ENV=production` 也在**。

## 动态实测（Node v22.24.0，Linux，`HOME=/tmp/c481_home`，env -i PATH，`npm install --omit=dev` 56 MB，含 sharp 0.34.5 与 SDK 1.32.3）

- **`tmp/c481/probe_out1.txt`** —— 不设 `OPENROUTER_API_KEY`：stdout 1 行、0 行 JSON（`◇ injected env (0) from .env // tip: …`）；stderr 报 `OPENROUTER_API_KEY environment variable is required`，exit 1。
- **`tmp/c481/probe_out2.txt`** —— `OPENROUTER_API_KEY=sk-or-dummy`，管道上发原始 JSON-RPC：**STDOUT_LINES 17，json 6，nonjson 11**（1 行 dotenv 横幅 + 10 行 INFO）。`initialize` → serverInfo `vision-mcp-server` 2.0.0、capabilities `tools`；`tools/list` → 2 工具、0 annotation；`tools/call list_models` → `{"available_models": [], "default_model": "anthropic/claude-3.5-sonnet", "total_count": 0}`；未知工具 `nope` → JSON-RPC error `-32603` `Unknown tool: nope`；`analyze_image {"/x":1}` → `isError: true` `Source parameter is required and must be a string`；`analyze_image /etc/hostname` → `isError: true` `Vision analysis failed: Unexpected error during vision analysis`。stderr 正常收到 3 行 ERROR（`console.error` 没问题）。
- **`tmp/c481/probe_out3.txt`** —— 官方 SDK 1.32.3 `Client` + `StdioClientTransport`：CONNECTED、`listTools` 2 工具、`callTool` 正常，但 transport 抛了 **7 次 `TRANSPORT_ONERROR SyntaxError`**（先 `Unexpected token '◇'…`，再 `Unexpected non-whitespace character after JSON at position 4` ×6）——客户端行解析器把每行日志都当坏 JSON。它容忍并继续；更严格或更旧的客户端未必。
- **`tmp/c481/probe_out4.txt`** —— `NODE_ENV=production`：**STDOUT_LINES 4，json 3，nonjson 1**（只剩 dotenv 横幅）。即 `NODE_ENV=production` 只去掉日志行，去不掉 dotenv 横幅。

## 判定（finding，low）

- 纯文本行被写到 **stdout**（JSON-RPC 通道）：默认配置每次启动必现，每次工具调用再加行。不是保密或网络问题，属协议卫生/互操作缺陷（纯 stdio，无对外可达监听）。触发：默认启动（未设 `NODE_ENV`）、任何 INFO 级日志（启动 5 行、每次调用至少 1 行；DEBUG 还会把图片来源路径写到 stdout）、以及生产模式下仍存在的 dotenv 横幅。
- 修复：日志改走 stderr（所有级别用 `console.error` 或 stderr 流）；`dotenv.config({ quiet: true })` 且只加载一次（或 `DOTENV_CONFIG_QUIET=true`）；补一条断言 stdout 只有 JSON-RPC 行的测试。

## 观察项（非判定依据）

- `list_models` 硬编码返回 `models: []`（`total_count: 0`），而工具描述写的是“Get list of available AI vision models”。
- `analyze_image` 的 URL `source` 用 `node-fetch` 直接拉取，不限制主机/IP（localhost、link-local、RFC1918 均可），无请求超时，无流式大小上限——整个响应先缓冲进内存，之后 `validateImage` 才检查 `maxSizeBytes`（默认 10 MB）；`source` 也可为任意可读图片文件路径，图片字节随后发往 `OPENROUTER_BASE_URL`。对 URL/文件视觉工具属设计功能，但值得写入文档。
- 无效图片文件最终报 `Unexpected error during vision analysis`，因为 `AnalyzeImageUseCase` 只重抛 `ImageProcessingError`/`ImageAnalysisError`，`InvalidImageError` 被包成通用错误。
- `serverInfo.version` 是 `2.0.0` 而包版本是 1.0.4；两个工具均无 annotation；未知工具返回 `-32603` 而非 `isError`。
- SDK 只声明为 `peerDependency`（`^1.18.0`），pnpm strict、yarn PnP、`--legacy-peer-deps` 等安装方式可能拿不到 SDK。

证据：`tmp/c481/tz.tgz`、`tmp/c481/x/package/`、`tmp/c481/meta/`、`tmp/c481/dl.json`、`tmp/c481/gh/`、`tmp/c481/probe_out1.txt`–`probe_out4.txt`、`tmp/c481/proj/{p1.mjs,p1b.mjs,p2.mjs}`、`findings/thenomadinorbit__vision-mcp-server.transport.txt`。
