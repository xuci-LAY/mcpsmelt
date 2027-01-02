# dart-mcp-server 0.2.2 — 纯 stdio、16 个无注解工具的 Dart 公共 API 封装，stdout 干净，但对外宣称的 dart-config: 资源模板读不出来（clean，已实测）

**判定：** clean（probed）—— 在 Node v22.24.0（Linux x86-64）上用发布版 npm tarball + 全新 `npm install --omit=dev --ignore-scripts` 实测，借助 `DART_HOST` 环境变量覆盖对接 127.0.0.1 上的本地 mock Dart API，不触真实 Dart 工作区、真实 token 或外网。

## 是什么

- npm `dart-mcp-server` 0.2.2 —— “The Dart MCP server”（Dart AI 项目管理应用的官方 MCP 服务）。MIT（声明并随包附 `LICENSE`）；ESM；`bin` `dart-mcp-server` → `dist/index.js`；`engines` node >=20；运行依赖 `@modelcontextprotocol/sdk ~1.30.0`、`dart-tools ~0.4.15`、`dotenv ~17.4.2`。
- npm 共 26 个版本；首发 2025-03-05T00:32:36.234Z，0.2.2 发布于 2026-08-24T20:49:06.391Z。5 个文件、解包 47,058 B（dist/index.js 15,422 B、dist/tools.js 21,724 B、README.md 7,347 B、LICENSE 1,061 B、package.json 1,504 B）。tarball 9,443 B，sha256 `07b7a9ec71750c1e8c13939c0e7d033b3b25865fd578d6103561437d97644d14`，sha1 `19ea8c9051fe9ec97cfcbc15545902cf1630d8c4` = `dist.shasum`。
- 周下载 2026-12-25..31 = **271**（17/65/64/31/32/17/45）。
- 仓库 `its-dart/dart-mcp-server`：公开、MIT、129 star、25 fork、`main`、has_issues true、未归档、创建 2025-02-22T02:29:56Z、pushed 2026-09-09T01:39:27Z；tree 含 `index.ts`、`tools.ts`、`Dockerfile`、`admin/README.md`、`bun.lock`、cspell 配置；tag 有 0.2.0/0.2.1/0.2.2 等，0 个 GitHub release；无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、GitHub 私下漏洞报告关闭；历史 24 条 issue/PR 全部已闭、0 open。README 已说明本本地服务被托管版 Dart MCP server 取代。仓库 source 编译产物即发布版 `dist/index.js` 与 `dist/tools.js`。

## 传输面

- **纯 stdio。** `dist/index.js:428` 仅创建 SDK 的 `StdioServerTransport`；无 HTTP/SSE/WebSocket 服务、无 `listen`、无端口、无 `--transport` 参数、无 Express。`Dockerfile` 入口为 `node dist/index.js`。所有网络调用经 `dart-tools` 的 axios 客户端发往 `OpenAPI.BASE = ${process.env.DART_HOST ?? "https://app.dartai.com"}/api/v0/public`，带 `Authorization: Bearer ${process.env.DART_TOKEN}`，两者都在模块加载时读取一次。
- **日志。** `dist/index.js` 仅 3 处 `console.error`（15 行缺 token 提示、430 行就绪横幅 `Dart MCP Server running on stdio`、433 行未处理异常）。`dist/index.js` 与 `dist/tools.js` 中 `console.log/info/debug/warn` 与 `process.stdout` 写入均为零。`dotenv` 以 `loadEnv({ quiet: true })` 加载（14 行），不打印横幅或提示；依赖链 `dart-tools` 中唯一一处 `console.warn` 在取消路径。
- **启动校验。** 16 行读取 `DART_TOKEN`，未设置则向 stderr 打印 `DART_TOKEN environment variable is required` 并 exit 1（实测：rc 1，stdout 0 行）。除非空外不做格式校验。
- **工具（16 个，纯 JSON Schema，0 annotation、0 title、0 outputSchema）。** `get_config`、`create_task`、`list_tasks`、`get_task`、`update_task`、`delete_task`、`create_doc`、`list_docs`、`get_doc`、`update_doc`、`delete_doc`、`add_task_comment`、`list_task_comments`、`get_dartboard`、`get_folder`、`get_view`。低层 `Server` 处理器原样透传参数（`create_task` 传 `{}` 发出 `{"item":{}}`），schema 校验交给 Dart API。
- **资源与提示。** `resources/templates/list` 宣称 `dart-config:`、`dart-task:///{taskId}`、`dart-doc:///{docId}`；`prompts/list` 提供 `Create task`、`Create doc`、`Summarize tasks`，`prompts/get` 渲染为普通用户文本。但 `CONFIG_PROTOCOL` 写作 `"dart-config"`（缺冒号），而 `new URL("dart-config:").protocol` 是 `"dart-config:"`，导致读取对外宣称的 `dart-config:` 模板永远返回 `-32603 Unknown resource: dart-config:` —— 属功能 bug，非安全问题。
- **ID 与路径。** 工具处理器用 `/^[a-zA-Z0-9]{12}$/`（`getIdValidated`）在发请求前拦截非法 ID。`resources/read` 的 `dart-task:`/`dart-doc:` 路径不做该检查，但 SDK 的 URL 构造对路径参数做了 percent 编码（`..%2F..%2Fme` 到达时为 `/tasks/..%252F..%252Fme`），穿越不可利用。无 `eval`、无子进程、不写盘、除 env token 外无凭据。

## 动态实测（127.0.0.1 本地 mock Dart API）

环境：`DART_TOKEN=dart-test-token-123`、`DART_HOST=http://127.0.0.1:<port>`、`HOME=/tmp/c490_home`，全新 `node_modules`（34 MB，SDK 1.32.3、dart-tools 0.4.20、dotenv 17.4.2）。驱动 `tmp/c490/proj/probe.py` + mock `tmp/c490/proj/mock.py`；原始抓取 `tmp/c490/probe_mock.json`、`probe2.json`、`probe_noenv.json`、`mock_requests.json`。

- **probe_mock：** 原始 stdout 33 行 = 33 JSON-RPC + 0 非 JSON，stderr 1 行（就绪横幅），rc −15（响应后由测试框架 terminate）。`initialize` → 协议 2025-03-26，`serverInfo` `dart-mcp` **0.2.2**，能力 `{prompts, resources, tools}`。`tools/list` → 16 工具、0 annotation、0 title、0 outputSchema。`resources/templates/list` → 3 模板；`prompts/list` → 3 提示；`prompts/get` 的 `Create task`、`Summarize tasks` 正常渲染；未知提示 → −32603；`resources/list` → −32601 Method not found；`resources/read` 的 `dart-config:` → −32603 `Unknown resource: dart-config:`；`dart-task:///aaaaaaaaaaaa` 与 `dart-doc:///aaaaaaaaaaaa` → 返回 mock 响应 JSON 文本；`file:///etc/passwd` → −32603 Unknown resource。
- **工具调用：** `get_config`、`list_tasks`、`create_task`、`get_task`、`update_task`、`delete_task`、`add_task_comment`、`list_task_comments`、`list_docs`、`create_doc`、`get_doc`、`update_doc`、`delete_doc`、`get_dartboard`、`get_folder`、`get_view` 全部以文本返回 mock JSON。`get_task {"id":"../../etc"}` → 未发请求即 −32603 `ID must be 12 alphanumeric characters`。`list_task_comments` 发出 `/comments/list?limit=2&task_id=aaaaaaaaaaaa`。未知工具 `no_such_tool` → −32603 `Unknown tool: no_such_tool`。`list_tasks` 传 `arguments: null` → −32603 zod `expected record, received null`。`get_task {"id":"notfoundxxxx"}` → mock 404 表现为 −32603 `API error: 404 {"error":"not found"}`。所有应用层错误都以 JSON-RPC −32603 内部错误返回，而非 `isError` 工具结果。
- **出站请求：** 共 20 条，全部带 `Authorization: Bearer dart-test-token-123`；JSON 请求体带 `Content-Type: application/json`（`{"item":{"title":"Hello","priority":"High"}}`、`{"item":{"id":"aaaaaaaaaaaa","title":"Renamed"}}`、`{"item":{"taskId":"aaaaaaaaaaaa","text":"hi"}}`、`{"item":{"title":"Doc","text":"body"}}`、`{"item":{"id":"aaaaaaaaaaaa","title":"Doc2"}}`，空参 `create_task` 为 `{"item":{}}`）。`list_tasks {"limit":5,"status":"To-do"}` → `GET /tasks/list?limit=5&no_defaults=true&status=To-do`。
- **probe2（穿越与 URI 边界）：** stdout 6 行 = 6 JSON + 0 非 JSON，stderr 1 行；`dart-task:///..%2F..%2Fme` → `GET /tasks/..%252F..%252Fme`；`dart-task://host/aaaaaaaaaaaa` → `GET /tasks/aaaaaaaaaaaa`（host 被忽略）；`"not a url"` → −32603 `Invalid URL`；`dart-config://` → −32603 Unknown resource；`get_task` 带未知多余参数仍成功。
- **probe_noenv**（不设 `DART_TOKEN`）：stdout 0 行，stderr 1 行 `DART_TOKEN environment variable is required`，退出码 1，无崩溃栈。

## 判定

**clean (probed)。** 纯 stdio 的 Dart 公共 API 封装：无监听、无端口、无 CORS 面、无 shell、不写盘，stdout 只有 JSON-RPC，3 处 console 全走 stderr，`dotenv` 静默，缺 token 直接 exit 1，入站 ID 要么正则校验要么 percent 编码。无 SECURITY.md 且 PVR 关闭，无安全缺陷可报 → 未提 issue。

**观察项（非缺陷）：** 对外宣称的 `dart-config:` 资源模板因 `CONFIG_PROTOCOL` 缺冒号而永远读不出来；工具/资源/提示的所有错误以 JSON-RPC −32603 返回而非 `isError` 结果；16 个工具均无 annotation/title/outputSchema，参数不做本地校验直接透传；`dart-tools` 的 axios 调用无超时；README 未文档化 `DART_HOST` 覆盖用法；SDK 范围 `~1.30.0` 解析为 1.32.3、`dart-tools ~0.4.15` 解析为 0.4.20；README 声明本地服务已被托管版取代。
