# `@phren/cli` 0.4.17：MCP 只有 stdio（进程不持有任何套接字），可选 web UI 只听回环且要每轮令牌（周 7,133）

**结论。** `@phren/cli` 0.4.17 是 `alaarab/phren` 的「AI agent 知识层」CLI + MCP server（npm；MIT；2026-12-21..27 周下载 7,133；tgz 6.68 MB / 1,476 个文件；`engines.node >=22.19.0`；bin `phren`）。其 MCP server（`phren <phrenPath>` 或 `phren mcp`）只走 stdio：运行时 pid 名下没有任何监听套接字、没有任何 TCP 套接字。可选的 `phren web-ui` 绑 `127.0.0.1`，未带日志里打印的每轮 `?_auth=<uuid>` 令牌一律 401。判定 **clean (probed)**——不提 issue（且 `SECURITY.md` 本来就要求私下报 security@alaarab.com）。

**实测（2026-12-28，node v22.24.0，vm linux，隔离 `HOME=/tmp/c263/home`、`PHREN_PATH=/tmp/c263/phren`，清代理，cwd `/tmp/c263`；先跑 `init --preset manual --mode shared -y`，只写入隔离 HOME 之内）。**

| 运行 | 观察 |
|---|---|
| 静态：整个 `dist/` | `StdioServerTransport` 出现在 `main.js`、`mcp/plugin-mode.js`、`computers/mcp.js`、`short-lived/main.js`；`StreamableHTTPServerTransport`/`SSEServerTransport` **0** 命中；`ui/server.js` 是 `listen(port, "127.0.0.1")`；手机桥 `listen(socketPath())` 是 UNIX 套接字；`pair.js` 的 `listen(port)` 是独立的局域网配对流程（配对码 + 电脑端确认） |
| A：`node dist/index.js /tmp/c263/phren` | 3 秒后进程存活；其 pid 的 `ss -ltnpH` 与 `ss -tanpH` 都是 **0** 监听、**0** TCP；stderr `phren-mcp running (...) · profile core · 9 tools`；`initialize` 回 2025-06-18，`serverInfo` `phren-mcp` 0.4.17；`tools/list` 9 个工具（`search_knowledge`、`get_memory_detail`、`get_project_summary`、`add_finding`、`revise_finding`、`list_issues`、`get_issue`、`session`、`phren_admin`）；未知工具 → `isError:true`、`-32602` |
| B：按客户端名切 profile | `claude-code` / `codex` → 4 个工具（lean）；`cursor` / `copilot-cli` / 未知 → 9 个（core）；`PHREN_MCP_PROFILE=full` → **68**，`=small` → 2；npm 描述称 81 个实现工具 |
| C：`web-ui --port 8891 --no-open` | `ss` 只有 `127.0.0.1:8891`；日志打印 `?_auth=<uuid>`；无令牌 `GET /`、`/api/graph`、`/api/health` → 401；`GET /health` → 404；`GET /?_auth=<uuid>` → 200，带 `Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-…'`；未认证 `POST /api/graph` → 404 |

**为什么判 clean (probed)。** MCP 根本没有传输套接字：纯 stdio，局域网和浏览器都够不着。日常会开的那一个监听（`web-ui`）写死 `127.0.0.1`，要每轮 UUID 令牌，认证后的页面带 nonce CSP。`SECURITY.md` 禁止公开 issue，并给出 security@alaarab.com。

**备注（非缺陷）。** ① `pair` 的局域网 HTTP 服务按设计绑全网卡（手机要连它）；源码里有配对码本身不授权密钥、必须电脑端确认、错码过多锁定。② 工具数随 profile 变化（4 / 9 / 68），README 的 81 没达到。③ 未测：68 个工具的行为、带有效会话的 web-ui 变更接口/CSRF。

**上游。** 判定 clean，不上报。`SECURITY.md` 要求私下邮件（security@alaarab.com），邮箱不可用，无内容可发。未提 issue。

**证据。** `findings/phren-cli.transport.txt`；探针脚本 `/tmp/c263/probe.py`、`/tmp/c263/probe2.py`、`/tmp/c263/probe3.py`（临时）；`transport_surface.py` 的 `@phren/cli` 条目（clean，仅备注）。