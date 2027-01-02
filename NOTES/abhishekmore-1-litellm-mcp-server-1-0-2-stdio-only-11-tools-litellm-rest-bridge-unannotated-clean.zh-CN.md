# litellm-mcp-server 1.0.2 — 纯 stdio、11 个无注解工具的 LiteLLM REST 桥，stdout 干净（clean，已实测）

**判定：** clean（probed）—— 在 Node v22.24.0（Linux x86-64）上用发布版 npm tarball + 全新 `npm install --omit=dev --ignore-scripts` 实测，对接 127.0.0.1 上的本地 mock LiteLLM HTTP 服务，不触真实 LiteLLM 实例、真实 key 或外网。

## 是什么

- npm `litellm-mcp-server` 1.0.2 —— “LiteLLM 的 MCP 服务器桥”。MIT（声明并随包附 `LICENSE`）；ESM；`bin` `litellm-mcp-server` → `./litellm-mcp-server.js`；唯一运行依赖 `@modelcontextprotocol/sdk ^1.27.1`（解析为 1.32.3）；无 `engines` 字段。
- npm 共 3 个版本（1.0.0、1.0.1、1.0.2）；首发 2026-03-02T21:48:46.468Z，1.0.2 发布于 2026-03-02T22:25:09.098Z。4 个文件、解包 23,223 B（litellm-mcp-server.js 18,502 B、README.md 2,933 B、LICENSE 1,070 B、package.json 718 B）。tarball 5,176 B，sha256 `a7a6ab95ff9a22d205d72bedc539efc9bb79d0fc2024a7143557c693de74624b`，sha1 `952c59917ac722d6df4d108c723a2048c40151a2` = `dist.shasum`。
- 周下载 2026-12-25..31 = **333**（40/57/35/46/77/44/34）。
- 仓库 `AbhishekMore-1/litellm-proxy-mcp`：公开、MIT、6 star、0 fork、`main`、has_issues true、未归档、创建 2026-03-02T19:50:59Z、pushed 2026-03-02T22:20:59Z；15 条 tree 条目（单文件服务、`test/server.test.js`、AGENTS.md、npm 发布工作流）；tag v1.0.2 与 1 个 release；无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、GitHub 私下漏洞报告关闭；历史 0 条 issue/PR。仓库与 npm 包为同一单文件。

## 传输面

- **纯 stdio。** `litellm-mcp-server.js:450` 只创建 SDK 的 `StdioServerTransport`；无 HTTP/SSE/WS 服务、无 `listen`、无端口、无 `--transport` 参数、无 Express 或其他网络导入。唯一网络调用是第 37 行的全局 `fetch`，请求 `${LITELLM_BASE_URL}${endpoint}`，带 env 读出的 `Authorization: Bearer ${LITELLM_API_KEY}`。
- **日志。** 仅两处 `console.error`（第 452 行就绪 banner `LiteLLM MCP Server running on stdio`、第 471 行 `main()` 致命错误）。全文 `console.log/info/warn/debug` 与 `process.stdout` 写入均为零。
- **env 配置，启动不校验。** `LITELLM_BASE_URL`、`LITELLM_API_KEY` 在模块加载时各读一次（12–13 行），默认空串；启动不检查：两者全空时服务照常启动并列出全部工具，错误只在首次工具调用时以 `isError: true` 文本出现（`Failed to connect to LiteLLM: Failed to parse URL from /models`）。
- **工具（11 个，纯 JSON Schema，0 annotation、0 `title`、0 `outputSchema`）。** `chat_completion`、`completion`、`list_models`、`health_check`、`create_embedding`、`model_info`、`create_image`、`create_speech`、`rerank`、`key_generate`、`key_info`；处理器把参数转发到固定 LiteLLM 端点。
- **参数处理。** `model_info` 用 `encodeURIComponent` 编码 model（383 行）；`key_info` 用 `encodeURIComponent` 编码 `?key=`（428 行）；`key_generate` 只复制已定义的参数。SDK 低层 `Server` 处理器不做 inputSchema 校验，空 `{}` 的 `chat_completion` 会被原样转发为 `{}`（由上游 LiteLLM 拒绝）。
- **响应与错误。** JSON 响应格式化输出为文本；`audio/*`、`image/*` 包裹为 `{_binary:true, contentType, base64}`；其他类型原样文本。非 2xx 抛 `LiteLLM API error (status): body`；未知工具抛 `Unknown tool: …`；全部被捕获并以 `isError: true` 返回。无 eval、无子进程、不写盘、除 env key 外不保存凭据。

## 动态实测（127.0.0.1 上的 mock LiteLLM）

环境：`LITELLM_BASE_URL=http://127.0.0.1:<port>`、`LITELLM_API_KEY=sk-test-key-123`、`HOME=/tmp/c489_home`，全新 `node_modules`（29 MB，SDK 1.32.3）。驱动 `tmp/c489/proj/probe.py` + mock `tmp/c489/proj/mock.py`；原始记录 `tmp/c489/probe_mock.json`、`probe_noenv.json`、`mock_requests.json`。

- **probe_mock**：stdout 14 行 = 14 JSON-RPC + 0 非 JSON，stderr 1 行 banner，响应后由测试框架终止（rc −15）。`initialize` 协议 2025-03-26，`serverInfo` `litellm-mcp-server` **1.0.0**（写死，包为 1.0.2），能力仅 `{tools:{}}`。`tools/list` 11 个工具、0 annotation、0 title、0 outputSchema。`resources/list`、`prompts/list` 返回 JSON-RPC −32601 Method not found。
- **工具调用**：`list_models`、`health_check`、`chat_completion`、`model_info`、`key_info`（无 key 与 `sk/a?b=c`）、`create_speech`、`key_generate` 全部成功。`model_info` 传 `a/b?x=1&y=2` 到达 mock 为 `GET /model/info?model=a%2Fb%3Fx%3D1%26y%3D2`；`key_info` 为 `GET /key/info?key=sk%2Fa%3Fb%3Dc`。`create_speech` 的 audio/mpeg 字节以 `{_binary:true, contentType:"audio/mpeg", base64:"UklGRjAw…"}` 返回。未知工具 `no_such_tool` → `isError:true` `Error: Unknown tool: no_such_tool`。空参数 `chat_completion {}` 以 body `{}` 转发到 `/chat/completions` 并拿到 mock 的 200（本地未校验）。
- **出站请求**：共 9 条，全部带 `Authorization: Bearer sk-test-key-123` 与 `Content-Type: application/json`；路径为 `/models`、`/health`、`/chat/completions`、`/model/info?model=…`、`/key/info`、`/key/info?key=…`、`/audio/speech`、`/key/generate`、`/chat/completions`。
- **probe_noenv**（未设两个 env）：stdout 4 行 = 4 JSON + 0 非 JSON，stderr 1 行；服务启动并列出 11 个工具；`list_models`、`chat_completion` 返回 `isError:true` `Error: Failed to connect to LiteLLM: Failed to parse URL from /models`（及 `/chat/completions`）；进程不崩。

## 判定

**clean (probed)。** 单文件 stdio 桥：无监听、无 shell、不写盘、stdout 只有 JSON-RPC、两处 console 均走 stderr、参数值用 `encodeURIComponent` 编码。无 SECURITY.md 且 PVR 关闭，无可报缺陷 → 未提 issue。

**观察项（非缺陷）：** serverInfo 写死 1.0.0 与包 1.0.2 不一致；启动不校验 env（配错误仅首次工具调用暴露）；11 个工具均无 annotation/title/outputSchema；低层处理器不做参数 schema 校验；`fetch` 无超时/abort，LiteLLM 挂起会挂住工具调用；`key_info` 把虚拟 key 放查询串（LiteLLM API 设计）；上游错误正文原样回显给模型；`stream: true` 的 SSE 会作为一个文本块返回；依赖范围 `^1.27.1` 未锁死。
