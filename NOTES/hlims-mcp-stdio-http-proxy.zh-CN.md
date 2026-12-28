# `hlims-mcp` 1.0.0：93 行的 stdio↔Streamable HTTP 代理，自己不开任何端口（周 18,610）

**结论（Claim）。** `hlims-mcp` 1.0.0（npm；MIT；2026-12-21..27 周下载 18,610；解包 5,002 B、3 个文件、`src/index.js` 仅 93 行；唯一依赖 `@modelcontextprotocol/sdk ^1.8.0`；`bin` `hlims-mcp` → `src/index.js`；node >=18；**npm 上没有 `repository` 字段**；描述 "HLIMS Agent MCP Server - stdio proxy for remote HLIMS MCP service (硬件中心实验室信息管理系统)"）是放在远程 HLIMS MCP 端点前面的 stdio 代理。它不开入站套接字：进程级的套接字只有它自己发往所配置 `HLIMS_MCP_URL` 的出站 HTTP 客户端连接。

**实测（2026-12-29，node v22.24.0，vm linux，隔离 `HOME=/tmp/c267/home`，清代理变量，cwd `/tmp/c267`）。**

| 运行 | 观察 |
|---|---|
| 静态：`src/index.js`（93 行） | 无 `.listen(` / `createServer` / HTTP 服务 import：本地侧用 MCP SDK 的 `Server` + `StdioServerTransport`，远程侧用 `Client` + `StreamableHTTPClientTransport`；URL 取 `HLIMS_MCP_URL` 或 `argv[2]`，令牌取 `HLIMS_MCP_TOKEN` 或 `argv[3]`（以 `Authorization: Bearer` 发出）；启动时顶层 `await remote.connect(...)`，失败 `process.exit(1)`；原样转发 `tools/list`、`tools/call`、`resources/list`、`resources/read`、`resources/templates/list` |
| A：不给 URL | 退出 **rc 1**；stderr `hlims-mcp: 缺少服务器地址` + 用法；无监听 |
| B：`node src/index.js http://127.0.0.1:9781/mcp`（端口未开） | 退出 **rc 1**；stderr `hlims-mcp: 无法连接 http://127.0.0.1:9781/mcp - fetch failed` |
| C：`HLIMS_MCP_URL=http://127.0.0.1:9782/mcp HLIMS_MCP_TOKEN=probe-token-xyz`，9782 上起假 Streamable HTTP 远端 | 进程存活；该 pid 的 `ss -ltnpH` / `-tanpH` / `-lunpH`：**0 监听、2 TCP（发往 9782 的出站客户端连接）、0 UDP**；本地 `initialize` → `serverInfo` `hlims-mcp` `1.0.0`、`protocolVersion` 原样回 2025-06-18、capabilities `tools` + `resources`；远端看到 `POST /mcp` `initialize`（`protocolVersion` 2025-11-25，clientInfo `hlims-mcp-proxy` 1.0.0）带 `Authorization: Bearer probe-token-xyz`、`notifications/initialized`、一个 SSE `GET /mcp`，然后 `tools/list`；本地 `tools/list` 返回假远端的工具（`hlims_ping`）；关 stdin → rc 0；`ss -ltnpH` 回到 19 |

**判 clean (probed) 的理由。** MCP 一侧纯 stdio；进程从不监听（0 监听 / 0 UDP；那 2 条 TCP 是客户端发往所配置远端的已建立出站连接）。没有 URL 不启动，远端连不上就退出。可选令牌以 Bearer 头转给远端——是出站鉴权，不是入站暴露。工具调用原样转发给远端，访问控制由上游自己做。

**备注（非缺陷）。** ① npm 上没有 `repository` 字段，就算有问题也没有上游 issue 渠道（判定 clean，未报）。② 代理对远端的工具/资源响应不做过滤或描述改写，原样转发。③ `HLIMS_MCP_TOKEN` 可选：不给就匿名连接，由远端决定。④ 未测：真实 HLIMS 服务（README 里默认是 `http://your-server:8020/mcp`）以及任何真实工具调用。

**上游。** 判定 clean，不报；无 `repository` 字段。

**证据。** `findings/hlims-mcp.transport.txt`；探针脚本 `tmp/c267_probe.py`；`transport_surface.py` 条目 `hlims-mcp`（clean，仅备注）。