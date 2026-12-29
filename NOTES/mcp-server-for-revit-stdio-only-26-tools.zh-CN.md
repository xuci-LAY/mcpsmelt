# `mcp-server-for-revit` 1.0.0：纯 stdio、26 个工具、0 个监听端口，出向连本机 `localhost:8080` 的 Revit 插件（3,251/周）

**结论。** `mcp-server-for-revit` 1.0.0（npm；MIT；2026-12-21 至 12-27 一周 **3,251 次下载**，2026-12-29 查询；仓库 `mcp-servers-for-revit/mcp-servers-for-revit`，519 star，最后推送 2026-04-05，无 SECURITY.md）是面向 Revit 的 MCP server。它唯一的传输是 `StdioServerTransport`（没有 HTTP/SSE，没有端口/主机/传输参数）。实测运行期间没有开任何监听端口，`initialize` 返回 `2025-06-18`，列出 26 个工具且描述全部非空。它以 TCP 客户端身份出向连接 `localhost:8080`（用户本机的 Revit 插件），这是产品本身的用途。它还会在 import 时于自身包目录内创建本地 SQLite 文件 `revit-data.db`。Clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，代理已 unset，`HOME=/tmp/c284/revit/home`）。**

| 检查 | 观察 |
|---|---|
| 静态传输（`build/index.js` L1-20） | `new StdioServerTransport()` + `server.connect(transport)`；无 `StreamableHTTPServerTransport` / `SSEServerTransport`；在 `build/` 上 grep：无 `.listen(`、无 `0.0.0.0`、无 `--transport`/`--port`、无 `cors`、无 `express(` |
| 静态出向（`build/utils/ConnectionManager.js` L18、`SocketClient.js`） | `new RevitClientConnection("localhost", 8080)` → `net.Socket().connect(port, host)`——只作出向客户端，从不监听 |
| 静态本地文件（`build/database/db.js`） | import 时 `new Database(join(__dirname, '..', '..', 'revit-data.db'))` → 生成 `node_modules/mcp-server-for-revit/revit-data.db`（探针后观察到）；供 `store_project_data`、`store_room_data`、`query_stored_data` 使用 |
| 安装（`npm install` tarball，`--legacy-peer-deps`） | 135 个包，16 秒（原生 `better-sqlite3` 经 prebuild-install 构建） |
| 运行中 `ss -ltnpH` | 基线 19 → 19：进程未开任何监听 |
| `initialize`（stdio，换行分隔 JSON-RPC） | `protocolVersion` `2025-06-18`，`serverInfo` `mcp-server-for-revit` `1.0.0`，capabilities `tools.listChanged` |
| `tools/list` | 26 个工具，0 个描述为空：`ai_element_filter`、`analyze_model_statistics`、`color_elements`、`create_dimensions`、`create_grid`、`create_level`、`create_line_based_element`、`create_point_based_element`、`create_room`、`create_structural_framing_system`、`create_surface_based_element`、`delete_element`、`export_room_data`、`get_available_family_types`、`get_current_view_elements`、`get_current_view_info`、`get_material_quantities`、`get_selected_elements`、`operate_element`、`query_stored_data`、`say_hello`、`send_code_to_revit`、`store_project_data`、`store_room_data`、`tag_all_rooms`、`tag_all_walls` |
| stderr | 27 行注册日志，2 条警告（`modify_element.js`、`search_modules.js`：未找到注册函数） |

**备注。**
- 不发布任何 HTTP/SSE 传输，因此没有监听地址、鉴权、Host/Origin 校验或 CORS 可审。
- `send_code_to_revit` 与 `say_hello` 经同一条出向连接把命令转给 Revit 插件；没有运行中的插件时无法完成——这是产品功能，不是传输缺口。
- SQLite 文件落在包安装目录（`node_modules/mcp-server-for-revit/revit-data.db`）而不是用户数据目录；记录但不构成传输 finding。
- Clean (probed) 是 mcpsmelt 口径：`probes.py` 没有检查项触发；不代表安全认证。

**证据。** `findings/revit.transport.txt`；tarball 解包在 `/tmp/c284/revit/package`，安装在 `/tmp/c284/revit/inst`；探针脚本与输出 `/tmp/c284/revit/probe.py`、`/tmp/c284/revit/probe_out.txt`。