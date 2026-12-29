# `@mozilla/firefox-mcp` 0.11.2：纯 stdio 的 Firefox 浏览器自动化 MCP server，拉起的 geckodriver 与 Firefox 子进程只绑 127.0.0.1；唯一触发的探针是 agent 让浏览器打开的回环 URL（3,403/周）

**结论。** `@mozilla/firefox-mcp` 0.11.2 是 Mozilla 官方用 Firefox 浏览和调试网页的 MCP server（npm；MIT OR Apache-2.0；2026-11-18 起 5 个版本，0.11.2 于 2026-12-04 发布；tarball sha256 `1610f703…`，15 个文件，解包 1,198,066 B；bin `firefox-mcp` → `dist/index.js`；仓库 mozilla/firefox-mcp，717 star；SECURITY.md 要求经 Bugzilla 报告）。它只通过 stdio 讲 MCP——没有 HTTP/SSE/Streamable HTTP 模式，也没有 `--port` 或 `--host` 参数。它拉起的子进程（geckodriver 0.37.1 和 Firefox 162.0.2）只监听 `127.0.0.1`，Firefox 还带 `--remote-allow-hosts localhost`。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c320/app`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `node dist/index.js`（默认参数，清空相关 env） | 日志 "Firefox MCP server running on stdio"；`initialize` → `protocolVersion 2025-03-26`、`serverInfo` `@mozilla/firefox-mcp` 0.11.2；`tools/list` → **37 个工具**，35 个有注解（`readOnlyHint`），2 个无注解（`clear_downloads`、`set_download_behavior`）；前后 `ss` 均为 19 个监听 |
| B | `--connect-existing --marionette-port 7395` 调 `tools/call new_page` | `isError: true` —— "No Marionette listener on 127.0.0.1:7395 (connect ECONNREFUSED 127.0.0.1:7395)…"；不开任何监听 |
| C | `tools/call get_firefox_info`（默认模式） | Selenium Manager 启动浏览器：`geckodriver --port=46471 --websocket-port=44415`，随后 `firefox --marionette --remote-debugging-port 44415 --remote-allow-hosts localhost -no-remote -profile /tmp/rust_mozprofile…` |
| D | Firefox 运行期间看 `ss` / 可达性 | `127.0.0.1:46471` geckodriver、`127.0.0.1:44415` firefox-bin BiDi、`127.0.0.1:39739` firefox-bin Marionette；LAN IP `169.254.114.126:46471` → connection refused；仅 selenium 选空闲端口时有一个不足 1 秒的 `*:<port>` node 套接字；清理后回到 19 个监听 |
| E | `--headless`，`tools/call new_page {"url":"http://127.0.0.1:7395/c320-canary"}`，本地 127.0.0.1:7395 起 HTTP 记录服务 | 返回 "new page [1] → http://127.0.0.1:7395/c320-canary"；HTTP 服务记录到 `GET /c320-canary` 与 `GET /favicon.ico` —— 探针触发：`net.ssrf_localhost`；`list_pages` 显示 about:blank 与金丝雀页两页 |

**出处。**

- `dist/index.js:26218`：`new StdioServerTransport()` 是 1.12 MB tsup 包里唯一的 MCP 传输——`dist/index.js` 全文没有 `http.createServer`，也没有 `StreamableHTTPServerTransport` / `SSEServerTransport` / `WebSocketServer` / `.listen()`。
- `dist/index.js:30426-30590`：yargs 选项覆盖 Firefox 启动（`--firefox-path`、`--headless`、`--viewport`、`--profile`、`--firefox-arg`、`--pref`、`--env`、`--log-file`）、连接（`--connect-existing`、`--marionette-port` 默认 2828）、预设/工具（`--tool-preset` 默认 `basic`、`--tools`、`--enable-script`、`--enable-privileged-context`、`--unrestricted-save-paths`）、Android；没有 transport/port/host 选项。
- `dist/index.js:22282,22302,22308,22421-22436`：Marionette 探测只连 `127.0.0.1:<port>`（`netConnect({ host: "127.0.0.1", port })`）。
- README：给 Claude/Codex 的 stdio 客户端配置，`--connect-existing` 需 `firefox --marionette --remote-debugging-port`；SECURITY.md 写明提示注入、工具预设，以及 `evaluate_script` 就在默认 `basic` 预设里。

**备注。**

- （1）判定 by design：唯一触发的探针是 `new_page` 抓取回环 URL——这本就是浏览器自动化 server 的职责，与账本里已有的 `@mozilla/firefox-devtools-mcp` 行（37 工具，not a finding）同类。无传输面问题：MCP server 自己不开端口，子进程的 WebDriver/BiDi/Marionette 端点只在回环。
- （2）观察项而非问题：37 个工具里 2 个无注解（`clear_downloads`、`set_download_behavior`）；`evaluate_script` 在默认 `basic` 预设启用（已有文档）；启动时 selenium 选空闲端口会有不足 1 秒的 `*:<port>` 套接字；包内还带 `scripts/demo-server.js`，那是手动演示用的静态页 fixture（不是 bin），`server.listen(3456)` 未指定 host——它不是 MCP server，也没有接入 MCP server。
- （3）SECURITY.md 要求走 Bugzilla 报告；这里没有可报项，不提 issue。
- （4）未测：完整浏览工具集、对真实 Firefox 的 `--connect-existing`、Android/ADB 模式、扩展安装、特权模块、Windows/macOS、Node 20–22、0.11.2 之后上游 `main`（cd3bc802，2026-12-14）。

**判定：not a finding (by design)。** 纯 stdio MCP server（无 `--transport`/`--port`/`--host`）；它拉起的 geckodriver 与 Firefox 子进程只绑 `127.0.0.1` 且带 `--remote-allow-hosts localhost`；唯一触发的探针是浏览器工具自己打开的回环 URL。

**证据。** `findings/firefox-mcp.transport.txt`；探针 `tmp/c320_probe.py`、`tmp/c320_probe_tool.py`、`tmp/c320_probe_gecko.py`、`tmp/c320_probe_loopback.py`；输出 `tmp/c320_probe_A.txt`、`tmp/c320_probe_B1.txt`、`tmp/c320_probe_B2.txt`、`tmp/c320_probe_C.txt`、`tmp/c320_probe_D.txt`；包 `/tmp/c320/v/pkg/package/`；安装副本 `/tmp/c320/app/node_modules/@mozilla/firefox-mcp/`。