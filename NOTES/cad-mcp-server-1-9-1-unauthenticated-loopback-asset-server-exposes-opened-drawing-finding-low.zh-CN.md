# @mlightcad/cad-mcp-server 1.9.1 — stdio CAD 服务拉起无头 Chromium，并在回环地址上跑一个无鉴权静态服务把打开的图纸发出去（finding，low）

**判定：** finding（low）——在 Node 22.24.0（Linux）上实测。MCP 传输本身是纯 stdio、无需密钥；但第一次工具调用时，服务会在 `127.0.0.1:<随机端口>` 起一个 Node `http` 静态服务，用来给 Playwright Chromium 托管 CAD runner 页面。该服务**没有鉴权、不校验 Host/Origin、也不发 CORS 头**，`open_drawing` 传入本地路径后，被打开文件的原始字节就以 `/__mcp_input__/<n>`（n = 1、2……）对外提供。根目录校验写的是 `filePath.startsWith(root)`（不带路径分隔符），所以名字以 `dist-runner` 开头的同级目录可被读出（用原样代码跑出的 `/..%2fdist-runnerX/secret.txt` → 200）。仓库没有 `SECURITY.md` 且 PVR 开启，因此只准备私下草稿，未开公开 issue。

## 基本信息

- npm `@mlightcad/cad-mcp-server` 1.9.1 —— "stdio MCP server for CAD drawings: open_drawing + execute_cad_script (cad-agent-core)"。MIT；ESM；bin `cad-mcp-server` → `dist/cli.js`；engines node >=20；依赖 `@modelcontextprotocol/sdk` ^1.25.0、`playwright` 1.66.0、`zod` ^3.24.0 以及 11 个锁定版本的 `@mlightcad/*` 包。自 2026-10-25T03:29:54Z 起 27 个版本；1.9.1 发布于 2026-12-28T12:45:07Z；33 个文件、解包 20,537,595 B（dist/session.js 15,865 B、dist/catalogTools.js 5,625 B、dist/headlessGpu.js 4,328 B、dist/server.js 1,720 B、dist/cli.js 1,113 B；dist-runner 含 7.8 MB 的 `libredwg-web.wasm`、7.8 MB 的 `index-BHbHHw9k.js`、2.6 MB 的 `viewer-runtime.iife.js` 等）；tarball 5,789,377 B，sha1 `509fe393…` = `dist.shasum`，sha256 `4e45cf9b40cd1c5cfe94d370e52fccdd78c8b8c92736eb2129a9fdcb29b5e5b4`；周下载 2026-12-25..31 = **526**（37/29/120/227/54/27/32；dl_top 旧快照 730）。
- 仓库 `mlightcad/mlightcad`（monorepo，包在 `packages/cad-mcp-server`）：公开、1,405 star、275 fork、`main`、MIT、has_issues true、未归档、created 2025-10-10T12:46:34Z、pushed 2027-01-01T14:23:05Z，9 个 open（3 个 PR + 6 个与 MCP 无关的 issue；MCP 相关的 #416/#803/#804/#1059 均已关闭）；树 3,514 项；无 `SECURITY.md`（根和 `.github/` 都没有），**PVR 开启**；没有现成 issue 涉及该面。

## 传输面

- **MCP 传输仅 stdio**（`dist/cli.js`）：`createCadMcpServer()`（`McpServer` 名 `cad-mcp-server`）配 `StdioServerTransport`；不需要密钥和环境变量；日志只写 stderr，stdout 留给 JSON-RPC。
- **Playwright 会话是懒启动的**：首个 `open_drawing` 或 `execute_cad_script` 调 `CadMcpSession.shared()` 时，先 `startStaticServer(dist-runner)` 再 `launchHeadlessChromium()`（依次试 vulkan/gl/egl/gles，再退 SwiftShader；`visible:true` 或 `CAD_MCP_VISIBLE=1` 时有头窗口）。无头模式在空闲 `CAD_MCP_IDLE_CLOSE_MS`（默认 30 s）后自动关闭；有头模式一直开到 MCP 进程退出。
- **静态资源服务**（`dist/session.js` L145-204）：`http.createServer` + `server.listen(0, '127.0.0.1')`（回环、临时端口）。路由：`GET /__mcp_input__/<n>` 返回挂载的文件（L145-158；绝对路径→递增整数 token 的映射，每个 `open_drawing` 加一项，从不清空）；其余路径拼到 `dist-runner` 根下（L159-176）。无鉴权、不校验 `Host`/`Origin`、无 CORS 头，`OPTIONS` 也回文件正文。`filePath.startsWith(root)`（L161）是纯字符串前缀比较。
- **`open_drawing`**：`path` 可以是本地文件（任何存在的文件，不限扩展名）或 `http(s)` URL；本地文件 `path.resolve` 后以上述 token 挂载，并以 `http://127.0.0.1:<port>/__mcp_input__/<n>` 交给页面。`mode` 为 `read`/`write`（zod 枚举）。
- **写文件**（`writeDxfOutbox` / `writeFileOutbox`，`dist/session.js` L13-57）：每次脚本结束后从页面取出 `window[CAD_MCP_DXF_OUTBOX_KEY]` / `window[CAD_MCP_FILE_OUTBOX_KEY]`，`path.resolve(item.path || fileName)` 后 `mkdir -p` + `writeFile`——绝对路径和 `../` 都照写，而 README 说路径"相对服务进程工作目录"。这是脚本自身（模型写的代码）的输出路径，属能力而非信任边界。

## 工具（SDK 客户端实测）

- `tools/list` → **2 个工具，0/2 带 annotation、无 title**：`open_drawing` {path, mode, visible}（无必填，描述 511 字符）和 `execute_cad_script` {code（必填）, intent（≤200）, visible}（描述 **18,280 字符**，把整份 cad 脚本 API 摘要塞进工具描述）。
- resources / resourceTemplates / prompts → `-32601 Method not found`；未知工具 → `-32602 Tool does-not-exist not found`（isError）；缺 `code`、枚举错（`mode:"evil"`）、类型错（`visible:"yes"`）→ `-32602 Input validation error`。
- 工具错误以 `isError` JSON 文本返回（`{"ok":false,"error":…}` / `{"success":false,"message":"Script execution failed","error":…}`），不会打崩进程。

## 动态探测

- `tmp/c475/proj/probe475.mjs`（SDK 1.32.3 `Client` + `StdioClientTransport`，`stderr: "pipe"`，假 `HOME=/tmp/c475_fakehome`）→ `tmp/c475/probe_nokey.json`：serverInfo `cad-mcp-server` 1.9.1，2 个工具，0 annotation，stderr 仅 1 行 `[cad-mcp-server] listening on stdio (default headless)`。
- `probe_calls.json`（调用表 `/tmp/c475_calls.json`）：本沙箱没有 Playwright 浏览器，每次工具调用都在 `chromium.launch` 快速失败（1–16 ms）：`Executable doesn't exist at /tmp/c475_fakehome/.cache/ms-playwright/chromium_headless_shell-1259/…`，以 `isError` 返回（703–744 字符）；没有打开任何监听（`ss -ltnpH` 一直 19），没有残留 Chromium 进程；stderr 为监听行加每次尝试一行 `[cad-mcp-server] no hardware WebGL; falling back to SwiftShader`。
- **静态服务复现** `tmp/c475/srvtest/t.mjs`：把 `dist/session.js` 里 `contentTypeFor`…`startStaticServer` 原样拷出，用测试根 `tmp/c475/srvtest/dist-runner` 与一个挂载输入运行。结果：URL `http://127.0.0.1:<port>/__mcp_input__/1`；`GET /index.html` 200；`GET /../input.dat` 404、`GET /%2e%2e/input.dat` 404；`GET /..%2fdist-runnerX/secret.txt` **200 `secret-sibling`**（同级前缀绕过）；`GET /__mcp_input__/1` **200 `TOPSECRET-DWG`**，换成 `Origin: https://evil.example`、`Host: evil.example` 仍是 200；`OPTIONS /__mcp_input__/1` 200 带正文；所有响应都没有 `Access-Control-Allow-Origin`；`/__mcp_input__/999` 404。

## 发现（low）

1. **无鉴权的回环静态服务暴露被打开的图纸。** 每次 CAD 会话（首个工具调用即隐式启动，非可选）都在 `127.0.0.1:<临时端口>` 跑 HTTP 服务，对 `GET /__mcp_input__/1`、`2`…… 直接回 `open_drawing` 传入的本地文件原始字节（绝对路径、任意扩展名），无 token、不校验 Host/Origin、无 CORS。本机任意进程或其他本地用户可扫回环端口，在会话存活期内读取正在编辑的图纸（无头：30 s 空闲关闭前，且每次工具调用期间计时器被清掉；有头：直到 MCP 进程退出）。网页跨源读不到响应（无 CORS），但若猜中临时端口，DNS 重绑定可绕过同源策略。建议修法：`mountInput` 改用不可猜的随机会话 token（如 `randomUUID()`）并校验 `Host`/`Origin`，或改用 `page.route()` 提供输入文件。
2. **根目录校验是字符串前缀而非路径边界。** `filePath.startsWith(root)` 会放行 `/../dist-runnerX/...`（path.join 折叠 `..` 后原始前缀仍匹配），任何名字以 `dist-runner` 开头的同级目录都会被读。标准安装下不存在这种同级目录，实际影响很小，但应改为 `path.relative(root, filePath)` 或 `root + path.sep` 比较。

不算发现：在页面里执行任意脚本、脚本 outbox 写文件是该工具公开的用途（代码就是模型写的）；`open_drawing` 拉取 `http(s)` URL 也有文档说明。

## 观察项（未上报）

- README 的 Architecture 只画了 `MCP client --stdio--> cad-mcp-server --Playwright--> Chromium`，完全没有提这个回环静态服务。
- README 称 `saveDxf`/`savePdf`/`saveHtml` 的路径"相对服务进程工作目录"，代码用的是 `path.resolve`，绝对路径和 `../` 都会照写。
- 2/2 工具无 annotation；`execute_cad_script` 描述 18 KB，每次 `tools/list` 都带上。
- 不装 `playwright install chromium` 就跑不起来；缺浏览器时工具错误原文是 Playwright 的安装指引（含用户 `$HOME` 路径）。
- `open_drawing` 会挂载任何可读的本地文件（不限于 DXF/DWG）；配合上面无鉴权路由，该文件在会话期对本机进程可读。
- Chromium 启动参数含 GPU 探测（`--ignore-gpu-blocklist --enable-gpu --enable-webgl --use-angle=…`）与软件回退；包本身未加 `--no-sandbox`。

## 方法备注

- 在 `tmp/c475/proj` 里 `npm install @mlightcad/cad-mcp-server@1.9.1 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts`（222 MB，含 `playwright` 1.66.0 npm 包，未下载浏览器二进制），假 `HOME=/tmp/c475_fakehome`；Node 22.24.0、npm 10.9.9。证据：`tmp/c475/tz.tgz`（5,789,377 B）、`tmp/c475/x/package/`（33 文件）、`tmp/c475/meta/m_mlightcad__cad-mcp-server.json`、`tmp/c475/dl.json`、`tmp/c475/gh/`、`tmp/c475/probe_nokey.json`、`tmp/c475/probe_calls.json`、`tmp/c475/srvtest/t.mjs`。
- 未覆盖：真实 Chromium 会话（本沙箱没有 Playwright 浏览器）——`open_drawing`/`execute_cad_script` 正常路径、有头模式、`CAD_MCP_IDLE_CLOSE_MS` 关闭时机；Node 20/24；Windows/macOS。
