# doubao-vision-mcp-server 1.1.1 —— 纯 stdio 的 4 工具火山方舟封装，缺 key 直接退出 1，无 annotation（clean，已实测）

**判定：** clean (probed) —— 在 Node v22.24.0（Linux）上用 npm 发布包实测，依赖真实 `@modelcontextprotocol/sdk` 1.32.3（复用 c481 的 node_modules），桩 `fetch` 经 `--import` 预加载，未发起真实网络请求。

## 是什么

- npm `doubao-vision-mcp-server` 1.1.1 —— 火山方舟（Volcengine Ark）豆包视觉理解 + Seedream 图像生成 + Seedance 视频生成。MIT（写在 package.json；GitHub 仓库无 LICENSE 文件，API license 为 null）；ESM；`bin` `doubao-vision-mcp-server` → `src/index.js`；engines node >=18；唯一依赖 `@modelcontextprotocol/sdk ^1.9.0`。
- npm 上共 4 个版本，1.1.1 发布于 2026-08-08T06:43:57.202Z；5 个文件、解包 20,565 B（src/index.js 13,101 B、README.md 6,242 B / 219 行、package.json 702 B、version.json 141 B、.github/workflows/publish.yml）；tarball 7,020 B，sha256 `40f4c9d2…`，sha1 `ff3ee8f8…` = dist.shasum。
- 周下载 2026-12-25..31 = **653**（93/84/96/89/84/108/99）。
- 仓库 `kira4094/doubao-vision-mcp-server`：公开、0 star、0 fork、0 open issue、main、has_issues true、未归档、创建 2026-06-18T05:08:11Z、推送 2026-08-08T06:43:44Z；10 个 tree 项 / 7 个 blob；无根 SECURITY.md（404）、无 .github/SECURITY.md（404）、PVR 关闭；历史上 0 条 issue/PR。仓库内容与 npm 包一致；唯一 workflow 是打 tag 触发 `npm publish --provenance`。

## 传输面

- **纯 stdio。** 唯一传输为 SDK 的 `StdioServerTransport`；无 HTTP/SSE/WS 代码、无 listen、无端口、无 --transport 参数；导入只有 SDK server/stdio/types、fs.readFileSync/existsSync、path.isAbsolute。
- **启动门禁：** 顶层读取 `ARK_API_KEY`，缺失（undefined 或空串）时向 stderr 打印 `❌ ARK_API_KEY environment variable is required` 并以 1 退出，尚未连接，stdout 0 字节；纯空白（`"   "`）为真值会通过门禁（观察项）。
- **日志与 stdout 纪律：** 全文 0 处 console.log / console.info / console.warn / process.stdout；仅 2 处 console.error（缺 key 与连接后 ready 横幅）。工具处理函数只返回文本结果，异常被 catch 后转成 `isError: true` 文本，不会抛到传输层。
- **出站网络：** 唯一助手 `arkFetch(path, body, method)` 用全局 fetch 发往 `BASE_URL = DOUBAO_BASE_URL || https://ark.cn-beijing.volces.com/api/v3`，带 `Authorization: Bearer ARK_API_KEY` 与 JSON 头；只有运维显式设置 DOUBAO_BASE_URL 才会换主机（实测 override 主机同样收到 Bearer 头——观察项，环境变量由运维掌控）；fetch 无超时。
- **入站鉴权：** 无需（stdio）；除 ARK_API_KEY 外无任何凭据、无写盘。
- **本地文件：** `resolveImageSource(image)` 对 http/https 原样作为 image_url.url；否则按 cwd 解析（接受绝对路径）、existsSync 后 readFileSync 整文件，按扩展名定 MIME（png/jpg/jpeg/gif/webp/bmp，默认 image/png）并转 `data:<mime>;base64,…`。无大小上限、无扩展名白名单、无目录限制（观察项；传本地路径正是官方功能）。
- 无写盘、无子进程、无 eval/动态导入。

## 工具与实测（Node v22.24.0）

- 原始 JSON-RPC（`tmp/c485/proj/p1.mjs`，假 key，HOME=/tmp/c485_home，桩 fetch 来自 proj/fetchmock.mjs）：**stdout 15 行、15 行 JSON、0 行非 JSON**；stderr 1 行 ready 横幅。initialize → serverInfo `doubao-vision-mcp-server` 写死 `1.0.0`（包为 1.1.1，观察项），capabilities `{"tools":{}}`；tools/list → 4 个工具、**0 annotation、0 title**。
- 工具：`doubao_vision_understand`（必填 image、prompt；可选 detail 枚举、max_tokens、temperature）、`doubao_seedream_generate`（必填 prompt；可选 image、size、ratio 8 枚举、n）、`doubao_seedance_generate`（必填 prompt；可选 image、resolution、duration）、`doubao_seedance_query`（必填 task_id）。schema 为手写 JSON Schema，不用 zod，服务端不做类型/范围校验，原样写入请求体。
- 成功路径：视觉 URL → POST /chat/completions（model doubao-seed-2-0-mini-260428，content 含 text 与 image_url）返回文本与用量行；视觉本地文件 → 同一路由，image_url.url 为 `data:image/png;base64,…`（fetch 日志已核实，落盘时掩码）；文件不存在 → isError `Image file not found`；缺 prompt → isError `Missing required parameters: image and prompt`；Seedream 文生图 → POST /images/generations（model doubao-seedream-5-0-lite-260128）；带 image → 自动换 model doubao-seededit-3-0-i2i-250628 并加 response_format url；Seedance 提交 → POST /contents/generations/tasks 返回 task_id 与 queued；Seedance 轮询 → GET /contents/generations/tasks/cgt-20260102-abc 返回 succeeded、progress 100% 与视频 URL。
- 注入与编码：`doubao_seedance_query task_id = "abc/../x?y=1#z"` → 请求 URL 为 `…/tasks/abc%2F..%2Fx%3Fy%3D1%23z`（encodeURIComponent），仍在方舟主机；image 只进 JSON body，服务端不去抓取；缺 task_id → isError `Missing required parameter: task_id`；未知工具 → isError `❌ Error: Unknown tool: no_such_tool`（是 isError，不是 -32602，格式合法）。
- 错误分支：第二次原始运行设 `DOUBAO_BASE_URL=https://override.example/fail401/v3`（桩回 401）→ 每个调用 isError `Ark API error (401): ...`；stdout 仍 15/15 JSON、stderr 1 行，9 个请求全部发往 override.example 且带 Bearer 头（仅桩，无真实网络）。
- SDK 客户端运行（`tmp/c485/proj/p2.mjs`，真 SDK 1.32.3 Client + StdioClientTransport）：无 key → 退出码 1、stdout 0 字节、stderr 1 行；空白 key → 退出码 0、stdout 0 字节；有 key → CONNECTED，listTools 4 工具 0 annotation，callTool 正常，未知工具 isError，**0 次传输错误**。

## 判定与观察

- **clean (probed)。** 无监听、无 HTTP 面、无 stdout 污染、缺 key 启动即退 1、未知工具与 API 失败均为 isError、task_id 已 encodeURIComponent、出站主机固定（除非运维改 DOUBAO_BASE_URL）。仓库无 SECURITY.md 且 PVR 关闭，但无缺陷可报，未提 issue。
- 观察项：4 工具 0 annotation/0 title；serverInfo 写死 1.0.0；纯空白 key 可过启动检查；DOUBAO_BASE_URL（环境变量）会收到 Bearer key；本地图片路径可读任意可读文件且无大小上限并 base64 上传方舟；fetch 无超时；max_tokens/temperature/n/duration 无服务端校验；SDK 版本区间 ^1.9.0 未锁。

## 方法注记

- tarball 取自 registry.npmjs.org（sha1 已核对 dist.shasum），解包至 tmp/c485/x/package；src/ 与 package.json 复制到 tmp/c485/proj/app，叠加 c481 复用的 SDK 1.32.3 node_modules（未重新 npm install）。探针：p1.mjs（原始 JSON-RPC，13 次调用）、p2.mjs（SDK 客户端，三种 key 模式）、fetchmock.mjs（记录方法/URL/鉴权头，body 掩码）。证据：findings/kira4094__doubao-vision-mcp-server.transport.txt、tmp/c485/probe_out1.txt、probe_out2.txt、probe_out3.txt、fetchlog1.jsonl、fetchlog2.jsonl、fetchlog3.jsonl、meta/、gh/、dl.json。
