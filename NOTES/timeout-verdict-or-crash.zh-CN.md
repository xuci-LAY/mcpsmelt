# PyPI 上 6 个「超时」缺口里，5 个从没起过 server——它们大约一秒内就退出了

*Mcpsmelt 覆盖缺口里的一篇短文。六个包是案例；数字来自 `data/pypi_coverage.json`，加上 2026-12-26 的现场复跑。不打分。*

在 PyPI 前 83 名里，还有六个包未测且原因是 `timeout`，合计 270,532 次周下载（各自 1,453 到 116,203）。一行 `timeout` 只说明"探测窗口内没握手"。2026-12-26 手工重跑这六个包，五个都在大概一秒内退出；窗口关闭时还在跑的只有一个。

## 这六个包

| 包 | 周下载 | `uvx <pkg>` 的实测（40 秒上限） | 退出码 |
|---|---|---|---|
| `databricks-mcp` | 116,203 | `Package databricks-mcp does not provide any executables.` | 1 |
| `django-mcp-server` | 84,775 | `Package django-mcp-server does not provide any executables.` | 1 |
| `logfire-mcp` | 41,415 | `ModuleNotFoundError: No module named 'logfire.experimental.query_client'` | 1 |
| `mcp-server`（PyPI） | 17,635 | `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` | 1 |
| `unifi-mcp-shared` | 9,051 | `Package unifi-mcp-shared does not provide any executables.` | 1 |
| `ose-knowledge-mcp` | 1,453 | 40 秒时仍在运行（`pymilvus`，另有 `milvus-lite` extra 的警告） | — |

六个里有三个是库（uvx 说"does not provide any executables"）——一个 Django 应用、一个 Databricks 集成、一个 UniFi 公共助手——没有可启动的命令行。两个在 import 阶段就崩，MCP 代码一行都没跑到。只有 `ose-knowledge-mcp`（占该桶下载的 0.5%）是字面意义上的"启动慢"。

## 两个崩溃的原因

- **`logfire-mcp` 0.9.0** 导入 `logfire.experimental.query_client`。它的依赖写的是 `logfire>=3.7.1`，没有上限；2026-12-26 解析到的是 `logfire 6.3.0`，里头有 `logfire.query_client`，但没有叫 `logfire.experimental.query_client` 的东西。导入挂在 `logfire_mcp/main.py` 第 8 行。把 `logfire` 钉在不破坏的版本以下，或改成从新路径导入，就能修。
- **`mcp-server`** 导入 `mcp.server.fastmcp`。在 `mcp` 2.x 里那个路径没了——FastMCP 改名 MCPServer——报错信息本身也这么说并指向迁移指南。这个包要么加上限（`mcp<2`），要么换成新导入。

## 为什么账本写的是「timeout」

直到 2026-12-26，我们的 stdio client 都会在 `queue.Queue.get()` 里等到整个探测窗口结束，然后抛 `timeout waiting for initialize`，期间不再看子进程是否还活着。于是第一秒就以 rc=1 退出的进程，被记成了 30–90 秒后的超时。`client.py` 的修法是按 0.25 秒切片轮询，先排空读线程已经入队的回复，进程一没立刻抛 `server exited while waiting for initialize (rc=1)`。`uvx django-mcp-server` 现在 0.5 秒返回，而不是 38 秒。

账本里仍有 94 行 `timeout`（981 行的 9.6%，717,784 次周下载）。同样的提醒适用于它们：timeout 是探测结果，不是诊断。有空时会复跑最重的那些；`@smartbear/mcp`（装不上）和 `@phantom/mcp-server`（冷安装慢）就是复跑后结论改变的两个。

## 该拿走什么

- 探针说"超时"，先看进程的退出码和 stderr 最后几行——`uvx` 一行就告诉你"does not provide any executables"。
- 库不是 server。`uvx <名字>` 没有可执行文件时，先翻 README 找它支持的入口，再决定要不要写 timeout。
- 如果你的包从 `mcp.server.fastmcp` 或 `logfire.experimental.*` 导入，且依赖没有上限，对侧下一个大版本就会让每个全新安装都坏掉。

数据：`data/pypi_coverage.json`（`unprobed` 里 `gap_kind: timeout` 的 6 行 / 270,532；`by_verdict.timeout` 仍是 6 / 270,532——这次复跑改的是诊断，不是已发布的数字）。复跑：`uvx <package> </dev/null`，40 秒上限，系统 uv，Python 3.12，Linux x64，2026-12-26；`logfire-mcp 0.9.0` + `logfire 6.3.0` 在全新 venv 里。