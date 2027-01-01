# @salutejs/sdds-mcp 0.3.1 — 启动时无条件设置 `NODE_TLS_REJECT_UNAUTHORIZED=0`，整个进程的 TLS 证书校验被关闭（finding low）

**判定：** finding（low）——在 Node 22.24.0（Linux）实测。上游 `salute-developers/plasma-mcp-server` 没有 `SECURITY.md`，GitHub PVR 关闭，issue 开放（当前 0 个 open，历史上 3 个已关闭 PR），因此按公开 issue 上报：https://github.com/salute-developers/plasma-mcp-server/issues/4

## 基本情况

- npm `@salutejs/sdds-mcp` 0.3.1 ——「MCP server for SDDS」：给编码 agent 提供 Plasma / SDDS 设计系统文档（组件、指南、token、图标）。MIT，ESM，bin `sdds-mcp` → `dist/index.js`；依赖 `@modelcontextprotocol/sdk` ^1.18.0、`zod` ^3.24.1。自 2026-03-11T13:56:54Z 起 13 个版本；0.3.1 发布于 2026-10-20T19:43:16Z；23 个文件、解包 74,350 B；tarball 14,852 B，sha1 `7e82926b…` = `dist.shasum`，sha256 `59ce9b67…`。周下载 2026-12-25..31 = **735**（108/40/31/239/253/35/29）。
- 仓库 `salute-developers/plasma-mcp-server`：公开、3 star、0 fork、`main`、has_issues true、未归档、GitHub API 未识别到 license（npm 写 MIT）、创建 2026-02-18、最后推送 2026-10-20、树 20 项；`src/` 里就是 `dist/` 那 7 个模块。无 `SECURITY.md`（根目录与 `.github/` 均无），PVR 关闭，历史 3 个 issue 全是已关闭的 PR（#1–#3）。

## 传输面

- **纯 stdio**：`new McpServer({name:'mcp-server', version:'1.0.0'})` + `StdioServerTransport`（`dist/server.js`、`dist/index.js`）；无监听、无 HTTP/SSE 传输、无 socket；服务期间 `ss -ltnp` 数量不变。
- 握手前会先联网：`getManifestConfig()` 解析 `--version`（不是 `latest` 时先 `fetch` 一次 `https://plasma.sberdevices.ru/mcp/<lib>/<version>/manifest.json`，404 则回退 `latest`），随后 `createServer()` 拉取 manifest（这里 HTTP 200，约 1.2 秒）。manifest 主机不可达时进程直接退出（exit 1，`mcp-server failed: …`）——没有网络就没有工具。
- `--lib` 白名单 13 个；`--version` 经 `encodeURIComponent` 编进 URL；注册哪些工具由 `manifest.tools` 决定。
- **8 个工具，0/8 带 annotation**：`list_components`、`search_icons`、`get_installation_guide`、`get_nextjs_guide`、`get_functions`、`get_form_guide`、`get_tokens`、`get_component`。无资源、无 prompt（`-32601 Method not found`）；未知工具 → `-32602 Tool … not found`；缺 `name` → `-32602` zod 校验错误。
- 实测（`tmp/c469/proj/probe469.mjs`，默认参数 → plasma-web@latest，假 HOME，`tmp/c469/probe_out.json`）：8 个工具全部正常返回——`list_components` 17,916 字符、`get_component {name:"Button"}` 9,438、`get_tokens` 154,628、`get_form_guide` 37,505、`search_icons {query:"arrow"}` 746、`get_installation_guide` 10,498、`get_nextjs_guide` 2,398、`get_functions` 9,859。`get_component` 传 `../../../../etc/passwd` 或 `<script>…` → `isError`「Component "…" not found. Available: …」（名字只在索引里比对，不参与拼 URL）。`search_icons {query:".*"}` → `[]`。
- 不读写本地文件、无 `child_process`、除继承的 `PATH`/`HOME` 外不读 env；stdout 只有 JSON-RPC，日志走 stderr。

## Finding（low）— `dist/index.js:3` 无条件执行 `process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0'`

上游 `main` 的 `src/index.ts` 与已发布的 `dist/index.js` 第 3 行：

```js
// Отключаем проверку сертов, т.к. в сигме возникают проблемы с самоподписанными сертами.
process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';
```

- 整个进程的所有 TLS 连接都不再校验证书：manifest 拉取、由 manifest 链接拼出的每个知识库索引/文档拉取、SDDS 图标 manifest——以后新增的任何 HTTPS 请求、以及任何子进程（env 会继承）同样受影响。每次启动 Node 都会打印 `Warning: Setting the NODE_TLS_REJECT_UNAUTHORIZED environment variable to '0' makes TLS connections and HTTPS requests insecure by disabling certificate verification.`（`tmp/c469/probe_out.json` → `stderrHead`）。
- 实测确认这种运行时赋值对 Node 内置 `fetch`（Node 22.24.0，undici）确实生效：对自签 127.0.0.1 证书的桩 HTTPS 服务（`tmp/c469/tls/`），不赋值时 `FETCH_FAIL DEPTH_ZERO_SELF_SIGNED_CERT`，把该语句放在首行时 `FETCH_OK 200 {"ok":true}`（`tmp/c469/tls_evidence.txt`）。
- 影响：工具返回的每段内容都是被当作可信资料交给 LLM 的远程文档；网络路径上的攻击者（公共 Wi-Fi、代理）只要能出示 `plasma.sberdevices.ru` 的任意证书，就能改写这些内容——被改过的代码片段，或在工具结果里注入的指令。
- 修复建议：去掉全局覆盖；用 `NODE_EXTRA_CA_CERTS`，或只给需要自签证书的那几个 fetch 传专门的 undici `Agent({connect:{ca}})`；若确实需要不安全模式，做成显式 opt-in 的 env 开关，只作用于这些 fetch。

## 观察项（未上报）

- `serverInfo` 恒为 `{name:'mcp-server', version:'1.0.0'}`，与包版本无关。
- 8/8 工具都没有 `annotations`（无只读提示）。
- 启动即需联网（manifest 在 `server.connect` 之前拉取）；离线主机直接 exit 1。
- `resolveVersion` 在正式拉取前多做一次 manifest `fetch`，响应体被丢弃。
- 仓库树里没有 license 文件，而 package.json 写 MIT。

## 方法备注

- `npm install @salutejs/sdds-mcp@0.3.1 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts`（35 MB 依赖树），Node 22.24.0；`probe469.mjs` = SDK `Client` + `StdioClientTransport`，env 传 `{PATH, HOME}`，`stderr:'pipe'`。
- TLS 验证用 `tmp/c469/tls/{srv.mjs,client_off.mjs,client_on.mjs}`，结果 `tmp/c469/tls_evidence.txt`。
- 未覆盖：非默认 `--lib`/`--version`、真实 MITM 代理、其他 Node 版本。
