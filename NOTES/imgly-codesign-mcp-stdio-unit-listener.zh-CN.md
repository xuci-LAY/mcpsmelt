# `@imgly/codesign-mcp stdio` 无需账号即可握手，但 MCP 客户端退出后会留下脱离父进程的 CoDesign 守护进程与回环引擎单元端口（周下载 102,951）

**结论。** `@imgly/codesign-mcp` 0.9.0（npm，IMG.LY；2026-12-21..27 周下载 102,951，月下载 367,893）是 stdio MCP server（`codesign-mcp stdio`），无需登录即可握手并列出 17 个工具；直接运行 `codesign-mcp` 只打印用法并退出（exit 2），账本原先的 `needs credentials` 就是这么来的。会话期间客户端会拉起脱离父进程的 `main.js server star` 守护进程，以及每个设计一个 `unit --kind design` 工作进程；每个 unit 打开两个系统分配的回环（127.0.0.1）HTTP 端口。stdio 客户端关闭 stdin 并以 rc 0 退出后，守护进程（被 pid 1 收养）和 unit 仍继续监听这些端口。

**我们跑的命令（2026-12-28，node 22.24.0，vm linux，隔离 `HOME`，npm 安装 289 个包，tarball 11,185,205 B）。** 探针关闭遥测环境（`IMGLY_TELEMETRY=off IMGLY_ERROR_REPORTING=off IMGLY_PLUGIN_TELEMETRY=off`），去掉代理变量。

| 运行 | 观察 |
|---|---|
| `codesign-mcp stdio` → `initialize` | 协议 2025-06-18，serverInfo `codesign` 0.9.0，无需账号/token |
| `tools/list` | 17 个工具：edit、preview、import、open、export、designs、scorecard、rename、checklist、view、asset_search、asset_add、asset_generate、diagnostics、login、logout、read_skill_resource |
| 会话中 `ss -ltnpH` | 设计 `unit` 持有两个 `127.0.0.1:<随机>` 监听（如 43053、45017），父进程 `server star` |
| 客户端关闭 stdin，rc 0 | 守护进程 `server star`（ppid 1）+ `unit --kind design` 仍在运行，仍监听 127.0.0.1:36227 与 127.0.0.1:33495 |
| unit 端口带 `Host: evil.example` | 403 `forbidden`（host-guard.js 白名单 127.0.0.1 / localhost / [::1]） |
| `http://<非回环IP>:<端口>/` | 连接被拒（只绑 127.0.0.1） |

**来源。** `@imgly/codesign-server/dist/services/viewer/listener.js`：`opts.host ?? '127.0.0.1'`、`app.use(hostGuard)`、`app.listen(opts.port ?? 0, host)`。`host-guard.js` 只放行回环 Host，并在会修改状态的写路由上拒绝外来 Origin（`originGuard` 用于 `POST /api/login/start`、`POST /api/design/:id/export/mp4`）。README：`IMGLY_ENGINE_IDLE_TIMEOUT` 默认 300 秒，`IMGLY_MAX_ENGINES` 默认 4。

**判定。** `clean (probed)`——账本行 `@imgly/codesign-mcp` 由 `needs credentials (not tested)` 更新（下载 85,980 → 102,951，工具 `—` → 17）。仅有的监听是回环上的 view 编辑器/引擎单元端口，带 Host 白名单；没有绑定到非回环地址。账本未写的一点是残留规模：脱离的守护进程会比客户端活得更久直到空闲超时，短时间内拉起多个 MCP 客户端的机器会积累 `server star` 与 unit 进程。

**要避开的坑。** 用脚本跑 `codesign-mcp stdio`（CI、一次性 agent）时，MCP 客户端退出不是终点：被收养的 `server star` 守护进程及其设计 unit 会带着回环 HTTP 端口继续跑到 `IMGLY_ENGINE_IDLE_TIMEOUT`（300 秒）。另外用量数据默认开启（每次工具调用一条事件）；用 `IMGLY_TELEMETRY=off` 或 `cdsn telemetry off` 关闭。

**证据。** `findings/codesign-mcp.stdio.txt`；探针脚本与日志在 `/tmp/c249c/`（`stdio_probe.py`、`probe1.txt`）。
