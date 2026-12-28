# stdio 两个工具，外加一个隐藏的 macOS 回环中继：@qwen-code/node-repl-mcp 0.33.2

**结论。** `@qwen-code/node-repl-mcp` 0.33.2（QwenLM/open-computer-use 的 `packages/node-repl`；2026-12-20..26 周下载 287,740，账本 L317 原记 84,119）是 stdio MCP server：bin `node-repl-mcp` → `dist/index.js`，只有 `StdioServerTransport`；`initialize` 回 `2025-06-18`，serverInfo `node-repl` 0.33.2，能力只有 `tools`（listChanged true），`tools/list` 返回 **2 个工具**（`js`、`js_reset`）。跑完 `initialize`、`tools/list`、`tools/call js`、`tools/call js_reset`，server 开 **0 个监听**、**自身 0 条 TCP 套接字**、`$HOME` 无写入；stderr 为空，关 stdin 退出码 0。包里确实带 HTTP server，但只藏在未在 README 记载的子命令 `node-repl-mcp desktop-relay <install|uninstall|status|disconnect|agent>` 下，且仅 macOS/launchd 可用（Linux 上 `install` 打印“supports macOS only for now”并 rc 1）。它的回环 agent（`127.0.0.1:47821`）写死 `Host` 头（只认 `127.0.0.1:47821` / `localhost:47821`，否则 421），对任意网页 Origin 回显 CORS 并带 `access-control-allow-private-network: true`，每个 `/connect` 都必须经 `osascript` 弹窗点 Allow（默认按钮 Deny、60 秒超时、弹窗跑不起来就拒绝）。判定维持 `clean (probed)`，不进 `transport_surface.py`（默认 server 不开任何套接字）。

**我们做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @qwen-code/node-repl-mcp@0.33.2`（解包 939,251 B；`npm install` 97 MB / 19 s；依赖 `@modelcontextprotocol/sdk ^1.30.0`、`@qwen-code/cua-sdk 0.33.2`、`ws`、`tree-sitter-wasms`、`web-tree-sitter`、`zod`）。grep `dist/`：`StreamableHTTPServerTransport` 0、`SSEServerTransport` 0、`StdioServerTransport` 1，`http.createServer` + `.listen(` 各 1 处且都在 `dist/desktop-relay/runtime.js`。随后隔离 `HOME`、去代理、stdin/stdout JSON-RPC，`ss -ltnpH` / `ss -tnpH` 按 server pid 及子进程过滤（50 ms 轮询）。

| 面 | 怎么触达 | 实测 |
|---|---|---|
| stdio server | `node-repl-mcp` | 0 监听、0 自身 TCP、2 工具，`tools/call js {"code":"1+1"}` 返回 12,219 字符的 Computer Use 运行时文档，`js_reset` 正常，rc 0，`$HOME` 无写入 |
| `desktop-relay status` | 子命令 | `Not registered...`，rc 0 |
| `desktop-relay install` | 子命令 | “supports macOS only for now”，rc 1，不创建任何目录 |
| 回环 agent `127.0.0.1:47821` | 在 Linux 上模拟 launchd 传入的套接字 | `Host: 127.0.0.1:47821` + `Origin: https://evil.example` → 200 `{"ok":true,"version":"0.33.2"}`（不含会话信息）；外来 `Host` → 421 `bad_host`；`OPTIONS /connect` → 204 并回显 ACAO；无 Origin 的 `POST /connect` → 403 `origin_required`；带 Origin → 403 `denied`（Linux 无 `osascript`，失败即拒）；`POST /disconnect` → 409 `not_connected` |

**要点。** ① 中继是“用户同意才开”的远程控制桥：点 Allow 后远端 Qwen Code 会话可在该 Mac 上跑代码、看/控屏幕；因此任意网页最多只能让同意弹窗冒出来，弹窗里写明页面 origin 与会话 daemon 主机。② `/status` 只对发起中继的那个 Origin 显示 `active`。③ 另一个回环套接字 `127.0.0.1:47822` 只是互斥锁，连上即被销毁。④ 只有 `process.argv[2] === 'desktop-relay'` 才懒加载中继，普通 server 从不 import `ws`。不是 finding：用户不点 Allow 就没有缺陷可被利用。

**证据。** `findings/qwen-node-repl-mcp.stdio.txt`；探针脚本 `/tmp/c240/{probe.py,probe2.py,relay_sim.py}`（未保留）。
