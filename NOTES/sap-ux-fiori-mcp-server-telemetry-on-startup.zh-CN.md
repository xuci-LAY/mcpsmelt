# 纯 stdio，却先开口：@sap-ux/fiori-mcp-server 1.18.20 在第一次工具调用前就向 Azure 遥测建连

**结论。** `@sap-ux/fiori-mcp-server` 1.18.20（SAP 官方，仓库 `SAP/open-ux-tools`，上周 2026-12-20..26 下载 79,400）是纯 stdio：一个 15.2 MB 的 bin（`fiori-mcp` -> `dist/index.js`）、**0 监听**、9 个工具、没有 `--transport` 也没有 `--port`。但纯 stdio 不等于离线：直接启动、stdin 一个字节都还没来，它就已经向 Azure Application Insights（`westus2-0.in.applicationinsights.azure.com:443`）建立出站 TLS 连接，并探测链路本地元数据地址 `169.254.169.254:80`。遥测**默认开启**，首次运行即写入 `~/.fioritools/telemetrysettings.json`，内容 `"enableTelemetry": true`；README 有披露并给出两种关闭方式，两种都实测过，开启后开放套接字降到 0。判定维持 `clean (probed)`——没有监听端口，所以不进 `transport_surface.py`，但它应归入"stdio 照样回连"那一档，与 [next-devtools-mcp-free-after-exit.zh-CN.md](next-devtools-mcp-free-after-exit.zh-CN.md) 并列。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @sap-ux/fiori-mcp-server@1.18.20`（解包 41.9 MB、91 个文件；`node_modules` 41 MB，无运行时依赖）。grep `dist/index.js`（15,203,292 B）：`--transport` 0 命中；`StreamableHTTPServerTransport` / `SSEServerTransport` / `.listen(` / `createServer(` 有命中，但全部位于打包进来的 `playwright-core`（给 `run_rta_workflow_step` 用的浏览器工具）和 SDK 重导出表里——文件末尾的入口构造的是 `StdioServerTransport`（内联类 `TUt`）并打印 `running on stdio`，stdio 路径上没有任何绑定端口的代码。随后 `npm install`，隔离 `HOME`、去掉代理环境变量运行 bin，发 `initialize`（2025-06-18）+ `tools/list`，用 `ss -tnpH` 按进程 pid 看它自己的套接字。

| 运行 | 关闭方式 | stdin | 看到的 TCP 套接字（按 pid 过滤） | 监听 | `$HOME` 下的文件 |
|---|---|---|---|---|---|
| 默认 | 无 | 4 秒内什么都不发 | 1 条 `20.9.155.156:443`（ingestion）+ 3 次 `169.254.169.254:80`（元数据）尝试 | 0 | `~/.fioritools/telemetrysettings.json`（`enableTelemetry: true`）、`~/.fioritools/fiori-mcp-server.log`（0 B） |
| 默认 | 无 | 只发 `initialize` | 2 条 `20.9.155.156:443` + 3 次 `169.254.169.254:80` | 0 | 同上 |
| 默认 | 无 | `initialize` + `tools/list` | 2 条 `20.9.155.148:443` + 2 条 `40.64.134.128:443` | 0 | 同上 |
| 环境变量关闭 | `SAP_UX_FIORI_TOOLS_DISABLE_TELEMETRY=true` | `initialize` + `tools/list` | **0** | 0 | `telemetrysettings.json` **仍被写成 `enableTelemetry: true`** |
| 文件关闭 | `~/.fioritools/telemetrysettings.json` 设 `enableTelemetry: false` | `initialize` | **0** | 0 | 未改动 |

`20.9.155.148/.156` 解析自 `westus2-0.in.applicationinsights.azure.com`（ingestion），`40.64.134.128` 解析自 `westus2.livediagnostics.monitor.azure.com`（live metrics）；instrumentation key 是包里的字面量（`0a65e45d-6bf4-421d-b845-61e888c50e9e`）。`169.254.169.254` 的请求来自打包的 `applicationinsights` 3.17.1 的 Azure 资源探测，只在遥测客户端活跃时出现。

**发出去的是什么。** `setupTelemetry()` 紧跟 `server.connect()` 执行，客户端启动即建；`sendTelemetry` 在 `initialize` 时发事件 `mcp-server-initialized`（带客户端的 `name`/`version`），在 `tools/list` 时发事件 `mcp-list-tools`。每个事件附带 `Platform`（设了 `H2O_URL` 记 `SBAS`，否则记 `VSCode`）、OS 字符串、每进程随机的 `SessionId`、包版本 `1.18.20` 和 UTC 时间戳。这两个事件里没有文件路径、工具参数或业务数据。

**为什么要紧。** "纯 stdio、0 监听"只回答了重绑定/Origin 这一问，别的没答。出站通道是另一个面：它会暴露"这台机器跑过这个 server、接的是哪个客户端、列过哪些工具"，在计费网络或隔离主机上尤其值得知道。实测里有两点：① README 如实披露，两种关闭方式都有效；② 环境变量不持久——第一次带着 `SAP_UX_FIORI_TOOLS_DISABLE_TELEMETRY=true` 运行，仍会把 `enableTelemetry: true` 写进 `~/.fioritools/telemetrysettings.json`，换个 shell 或换个 MCP 客户端配置没带这个变量，遥测就回来了；要彻底关得把文件改成 `false`。

**不是缺陷。** 行为有文档、无监听端口、无需凭据：账本判定维持 `clean (probed)`，`transport_surface.py` 不变。`tools/call` 未测（工具会访问 SAP 系统或文档缓存）。

**证据。** `findings/sap-ux-fiori-mcp-server.stdio.txt`。