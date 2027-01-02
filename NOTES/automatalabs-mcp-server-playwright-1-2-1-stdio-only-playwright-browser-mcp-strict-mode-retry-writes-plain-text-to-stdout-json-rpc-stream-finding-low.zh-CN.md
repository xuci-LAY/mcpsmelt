# @automatalabs/mcp-server-playwright 1.2.1 — 纯 stdio 的 Playwright 浏览器 MCP；严格模式重试时向 stdout 打纯文本，破坏 JSON-RPC 帧（finding，low）

**判定：** finding（low）—— 在 Node v22.24.0（Linux）上从 npm tarball 实测。该包是纯 stdio 服务（仅 `StdioServerTransport`，无监听端口、无网络面），用 Playwright Firefox 驱动浏览器，提供 10 个工具。缺陷：7 个交互工具的 strict-mode 重试分支调用 `console.log("Strict mode violation, retrying on first element...")`，把一行纯文本写到 **stdout**——即 stdio JSON-RPC 通道。复现结果：两次工具调用期间 stdout 共 7 行，其中 2 行不是 JSON。包内锁定的旧客户端 `@modelcontextprotocol/sdk@0.5.0` 会静默丢弃该行，更严格的客户端未必。仓库无 SECURITY.md、PVR 关闭 → 已提公开 issue。

## 它是什么

- npm `@automatalabs/mcp-server-playwright` 1.2.1 —— "MCP server for browser automation using Playwright"（Automata Labs）。MIT、ESM（`"type": "module"`）、`bin` `mcp-server-playwright` → `dist/index.js`，无 `main`、无 `engines`。依赖：`@modelcontextprotocol/sdk` **0.5.0**（锁死）、`playwright ^1.48.0`（当前解析为 1.66.1）、`yargs ^17.7.2`。共 16 个版本；首发 2024-12-02T08:13:15Z，1.2.1 发布于 2025-01-24T07:04:32Z。4 个文件，`dist.unpackedSize` 34,584 B；tarball 6,385 B，sha1 `ddeef42f7a6cde9a412eea12189861363b4c96c9` = `dist.shasum`，sha256 `5e24b4df6ffb379dc7c468f7e3e57967c62c3ef86384fa0de93900d4bea888d1`。周下载 2026-12-25..31 = **486**（139/79/51/56/55/63/43）。10 个工具。
- 仓库 `Automata-Labs-team/MCP-Server-Playwright`（npm `repository`）在 GitHub 上重定向到 `VikashLoomba/MCP-Server-Playwright`：公开、MIT、296★、53 fork、`main`、has_issues true、未归档、创建 2024-12-02T08:15:20Z、最后推送 2025-06-05T21:48:28Z，树内 16 项（根目录单个 `index.ts` 22,734 B，另有 `Dockerfile`/`smithery.yaml`/`package.json`）。无 `SECURITY.md`（根/.github 均 404），**PVR enabled=false**。19 条 issues/PR、11 条 open（多为徽章/合并类 PR）；open 的 PR #23 仅刷新依赖。没有一条覆盖本报告。`main` 分支的 `index.ts` 与已发布的 `dist/index.js` 带有相同的 7 处 `console.log`、相同的 `headless: false` 启动与相同的 `args.fullPage === 'true'` 判断。

## 传输面（静态，`dist/index.js`）

- **传输**：仅 `new StdioServerTransport()`。无 HTTP/SSE 代码、无端口、无 `--transport` 参数。`install` 子命令（仅 win32/darwin）把 Claude Desktop 配置里的 `mcpServers.playwright` 改写为 `npx -y @automatalabs/mcp-server-playwright`；Linux 上打印 `Unsupported platform: linux` 并退出 1。yargs `.strict()` 拒绝未知参数。
- **工具（10 个，全部无 annotation）**：`browser_navigate`（任意 `url`，含 `file://`）、`browser_screenshot`、`browser_click`、`browser_click_text`、`browser_fill`、`browser_select`、`browser_select_text`、`browser_hover`、`browser_hover_text`、`browser_evaluate`（页面上下文里 `eval(script)`，属浏览器自动化工具的设计功能）。截图的 `name` 只作 `Map` 键（`screenshots`），从不拼文件系统路径。`browser_fill` 会把输入值回显在结果文本里（`Filled <selector> with: <value>`）。
- **浏览器生命周期**（`ensureBrowser`）：`playwright.firefox.launch({ headless: false })` —— 有头 Firefox；包不附带也不下载浏览器二进制。`page.on("console", ...)` 在**每次**工具调用都会重新挂载（写在了 `if (!page)` 守卫之外），监听器随调用次数倍增；`consoleLogs` 数组与 `screenshots` 映射在内存里无上限增长。
- **调用期间写 stdout 的位置**：`browser_click`（223 行）、`browser_click_text`（265）、`browser_fill`（307）、`browser_select`（349）、`browser_select_text`（391）、`browser_hover`（433）、`browser_hover_text`（475）的 catch 分支里各有同一句 `console.log("Strict mode violation, retrying on first element...")` —— 上游 `index.ts` 第 245/287/328/369/410/451/492 行。其余日志都是 `console.error`。

## 动态实测（Node v22.24.0，`npm install --omit=dev` 装 tarball，node_modules 28 MB，未下载 Playwright 浏览器二进制）

- **运行 1 —— 未装浏览器，JSON-RPC 客户端脚本**（`tmp/c480/proj/p1.mjs`，抓原始 stdout）：`initialize` → `{"name":"automatalabs/playwright","version":"0.1.0"}`，capabilities 为 `resources` + `tools`；`tools/list` → 10 个工具、0 个带 annotations；`tools/call browser_click` 与一个不存在的工具名都返回 JSON-RPC error `-32603` `browserType.launch: Executable doesn't exist at …/.cache/ms-playwright/firefox-1589/firefox/firefox`（启动发生在 `ensureBrowser()`、位于各工具的 `try/catch` 之前，所以所有浏览器工具都以协议错误而非 `isError: true` 工具结果失败）。`install` 子命令在 Linux → `Unsupported platform: linux`，rc 1。
- **运行 2 —— 用桩替换 Playwright 使其抛 `strict mode violation`**（以进入重试分支）：原始 stdout 共 **7 行，5 行合法 JSON，2 行非 JSON**：`RAW "Strict mode violation, retrying on first element..."`（×2）。重试后的 `browser_click` 成功（`Clicked: .btn`，`isError: false`）；`browser_navigate file:///etc/hostname` 成功（`isError: false`）；`browser_hover` 因桩缺方法返回 `isError: true`。
- **运行 3 —— 用官方 `@modelcontextprotocol/sdk@0.5.0` 的 `Client` + `StdioClientTransport`**（即包自身锁定的 SDK）：连接成功、`callTool browser_click` 成功、`listTools` 10 个 —— 0.5.0 客户端静默吞掉了这行杂讯。MCP stdio 传输规范要求 stdout 只能输出 JSON-RPC 消息；其他/更严格的客户端可能报解析错误或读取失败。

## 缺陷（low）与观察项

1. **严格模式重试用 `console.log` 写 stdout（JSON-RPC 通道）**，涉及 7 个工具。修法：把重试提示改成 `console.error`（stderr）或 stderr 日志器，可选只记一次；每处一行，不改行为。
2. 观察项（非主报告）：`fullPage === 'true'` 把布尔字段与字符串比较，`fullPage: true` 永远被当作 false；`page.on("console")` 每次调用重复挂载；`consoleLogs`/`screenshots` 内存无上限；启动失败与未知工具以 `-32603` 而非 `isError` 呈现；10 个工具全无 annotation；`install` 会直接覆盖已有的 `mcpServers.playwright` 条目；`headless: false` 需要显示设备（上游 issue #6 提到 macOS 上的 Xvfb 崩溃）。
3. 公开 issue：https://github.com/VikashLoomba/MCP-Server-Playwright/issues/26 （2027-01-02 通过会重定向的 `Automata-Labs-team` 名称提交；匿名 HTML 200；提交时 0 评论）。已在 issue 中表示可按需提 `console.log` → `console.error` 并带小测试的 PR。
