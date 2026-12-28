# `@memlab/mcp-server` 2.522.0：180 个工具的堆快照分析 MCP server，纯 stdio（3,921/周）

**结论。** `@memlab/mcp-server` 2.522.0（npm；MIT；查询于 2026-12-29 的最近一周 **3,921 次下载**；仓库 `meta/memlab` 的 `packages/mcp-server` 目录，活跃）是 Meta 的 MemLab 堆快照分析 server。`memlab-mcp` 入口只是 `import '../dist/index.js'`，而 `dist/index.js` 只创建一个 `StdioServerTransport` 并连上 server——没有 HTTP/SSE 传输、没有 `--port`/`--host`/`--transport` 参数、不解析 argv，server 代码里没有任何 `listen()`。用换行分隔的 JSON-RPC 实测：`initialize` 返回 `protocolVersion` `2025-11-25`、`serverInfo` `memlab` `2.522.0`，`tools/list` 返回 180 个 `memlab_*` 工具，同时该进程没有任何监听 socket（`ss` 基线 19 前后不变）。同包的 `memlab-cli` 只有一处 `listen()`，是显式可选启用的 Unix 域套接字（`memlab-cli serve --socket <path>`；必须传路径，无默认值，不走 TCP）。判 clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，已清代理，`HOME=/tmp/c281/home`）。**

| 检查 | 结果 |
|---|---|
| 静态 `bin/memlab-mcp.js` + `dist/index.js` | `bin/memlab-mcp.js` 只有 `import '../dist/index.js'`；`dist/index.js` L12 导入 `StdioServerTransport`，L389 `new StdioServerTransport()`，不解析 argv/env，无 `http`/`net` server；`dist/` 里 grep `StreamableHTTP|SSEServerTransport|StdioServerTransport|.listen(` 只命中这两行 |
| 静态 `bin/memlab-cli.js` | `serve` 必须传 `--socket <path>`；`server.listen(socketPath)` 是用户给的 Unix 域套接字路径，客户端 `net.connect(socketPath)`；无 TCP 端口，退出时删 socket |
| stdio `initialize` | `{"protocolVersion":"2025-11-25","capabilities":{"tools":{"listChanged":true}},"serverInfo":{"name":"memlab","version":"2.522.0"}}` |
| `tools/list` | 180 个工具（`memlab_load_snapshot`、`memlab_snapshot_header`、`memlab_snapshot_summary`、`memlab_largest_objects`、`memlab_get_node` …） |
| 运行中 `ss -ltnpH` | 该 pid 无监听；系统监听基线 19 前后不变 |
| 名字可疑的工具 | `memlab_node_server` 与 `memlab_server_status` 是对已加载快照的分析/健康检查工具（`{limit?, snapshot?}` / `{all?}`），都不开 socket |

**备注。**
- README 写“约 150 个 `memlab_*` 工具”；2.522.0 的 tarball 在 `tools/list` 里注册的是 180 个。
- 该包依赖 `@memlab/core` 与 `@memlab/heap-analysis`（`--ignore-scripts` 下 297 个包、117 MB `node_modules`），建议 `--max-old-space-size=8192`；这些都不影响传输面。
- mcpsmelt 口径的 clean (probed)：对不开任何端口的 server，`probes.py` 没有可触发的检查；不等于安全认证。

**证据。** `findings/memlab-mcp.transport.txt`；解包 `/tmp/c281/package`，安装 `/tmp/c281/inst`；探针输出 `tmp/c281_probe_out.txt`、`tmp/c281_probe2_out.txt`。