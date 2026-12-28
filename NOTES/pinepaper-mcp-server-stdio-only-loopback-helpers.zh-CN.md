# `@pinepaper.studio/mcp-server` 1.7.15：MCP 只有 stdio，包内每个 HTTP 套接字都是 `127.0.0.1:0` 的临时辅助服务（周 2,762）

**结论。** `@pinepaper.studio/mcp-server` 1.7.15 是 `pinepaper/mcp-server` 的 PinePaper Studio CLI + MCP server（npm；MIT；2026-12-21..27 周下载 2,762；tgz 3,430,901 字节 / 1,463 个文件，解包 18 MB；零依赖；`engines.node >=22.13.0`；bin `pinepaper-mcp` → `dist/cli.js`）。其 MCP server 只走 stdio：运行时 pid 名下没有任何监听套接字，也没有任何 TCP 或 UDP 套接字。包内自带的所有 HTTP 辅助服务都绑 `127.0.0.1:0`（IPv4 回环、临时端口）；工具调用时唯一的网络对端是无头浏览器去访问托管 Studio。判定 **clean (probed)**——不提 issue（且 `SECURITY.md` 本来就要求只通过 GitHub private vulnerability reporting 私下报）。

**实测（2026-12-28，node v22.24.0，vm linux，隔离 `HOME=/tmp/c264/home`、`PINEPAPER_OFFLINE=1`，清代理，cwd `/tmp/c264`；直接解包，无安装步骤——该包零依赖）。**

| 运行 | 观察 |
|---|---|
| 静态：整个 `dist/` | `StdioServerTransport` 出现在 9 个文件（15 处），来自包自带的 `dist/mcp/stdio.js`（103 行，"one JSON-RPC message per line"，单行上限 10 MB）；`StreamableHTTPServerTransport` / `SSEServerTransport` / `.listen(` / `--transport` / `--http` **0** 命中；仅有的 HTTP 服务是 `dist/utils/safe-fetch.js` 里的 `createLoopbackHttpServer` 与 `createPinnedBrowserProxy`，都是 `server.listen(0, '127.0.0.1', …)` |
| CLI `--help` / `--version` | `1.7.15`；"`pinepaper-mcp [options]` Start stdio MCP server (default)"；没有 HTTP/SSE 传输选项；工具包 draw 5 / minimal 20 / core 53 / full 185 / agent 182；CLI 文案写 "189 tools" |
| A：`node dist/cli.js`（默认） | 3 秒后进程存活；其 pid 的 `ss -ltnpH`、`ss -tanpH`、`ss -lunpH` 均为 **0 监听、0 TCP、0 UDP**；stderr "Server starting on stdio transport… / Waiting for tool calls…"；`initialize` 原样回 2025-06-18，`serverInfo` `pinepaper-mcp` `1.7.15+fc542af`；`tools/list` **5** 个工具（`pinepaper_draw`、`pinepaper_set_toolkit`、`pinepaper_agent_batch_execute`、`pinepaper_agent_export`、`pinepaper_export_scene`）；未知工具 → 正常返回里 `success:false`、`error.code "UNKNOWN_TOOL"`（不崩溃）；关 stdin → rc 0，仍 0 套接字；退出后 `ss` 回到基线 19 |
| B：`PINEPAPER_TOOLKIT` | 默认/draw → 5；`minimal` → 20；`core` → 53；`full` → **185**；每次都是 0 监听 |

**为什么判 clean (probed)。** MCP 根本没有传输套接字：SDK 风格 stdio 传输是包里唯一的 MCP 传输，局域网和浏览器都够不着。包里每个 HTTP 服务都经由 `createLoopbackHttpServer` / `createPinnedBrowserProxy` 启动，两者都写死 `listen(0, '127.0.0.1')`：

- **本地 Studio 静态服务**（`dist/browser/local-studio.js`，仅当 `PINEPAPER_STUDIO_DIR` 指向已构建的 Studio 目录）：`127.0.0.1:0`，只允许 GET/HEAD（其余 405），路径限制在 realpath 后的根目录内；无令牌。
- **绘图编辑器服务**（`dist/draw/editor/server.js`）：`127.0.0.1:0`，URL 里带 24 字节随机密钥（`/^\/([\w-]{32})\/…/`）；校验 `Host` 等于自身源、POST 还要求 `Origin` 等于自身源（否则 403）；页面带 nonce CSP。
- **固定 IP 的浏览器代理**（`createPinnedBrowserProxy`，用于无头 Puppeteer 页面隔离）：`127.0.0.1:0`；每个目标都经 `checkUrl()` 解析校验后直连校验过的字面 IP（拒绝回环/私网/元数据地址；拒绝时 403 `x-pinepaper-blocked`）。
- **局域网配对 / 桌面发现**：本包没有。`dist/browser/local-studio.js` 只是**读取**桌面端发现文件（只接受 `127.0.0.1` 或 `[::1]`、token ≥16 字符）并做健康检查；不监听任何对端。
- `dist/browser/bridge.js` 是**浏览器端**的 `postMessage` 处理器，不是服务端：`allowedOrigins` 必填、拒绝通配/空值、只做精确源匹配。

**备注（非缺陷）。** ① 本地 Studio 静态服务需调用方自行开启，对任何能连到 `127.0.0.1:<随机端口>` 的请求不看 `Host`；但它是单个目录下的只读静态文件、端口临时（未做动态探测）。② CLI 文案称 "189 tools"，最大工具包（`full`）实际 185 个（`PINEPAPER_TOOLKIT` 下 185/53/20/5）。③ 未测：任何工具调用时的真实浏览器/Studio 行为（需要无头 Chrome 并出网访问 pinepaper.studio）、`PINEPAPER_STUDIO_DIR` 静态服务、`PINEPAPER_BROWSER_WS` 守护进程复用。

**上游。** 判定 clean，不上报。`SECURITY.md` 只接受 GitHub private vulnerability reporting（`/security/advisories/new`），禁止公开 issue/PR/discussion。未提 issue。

**证据。** `findings/pinepaper-mcp-server.transport.txt`；探针脚本 `/tmp/c264/probe.py`、`/tmp/c264/probe2.py`（临时）；`transport_surface.py` 的 `@pinepaper.studio/mcp-server` 条目（clean，仅备注）。