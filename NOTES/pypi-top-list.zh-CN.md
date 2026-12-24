# PyPI 的“MCP 热门榜”里 96% 是 SDK，不是 server

*数据：`data/top-mcp-pypi.csv`（83 个包，pypistats 周下载量）× `data/ledger.csv`。
复算：`python3 pypi_coverage.py` → `data/pypi_coverage.json`。核对日期 2026-12-25。*

npm 下载量前 100 的对账做过一次（`NOTES/download-rank-gap.zh-CN.md`）：缺口主要是根本不能
以 stdio 启动的包。PyPI 的榜单则是另一种性质的问题。

## 让排名失效的那个数

PyPI 上带 MCP 标签的下载量前 83 个包，周下载合计 **224,461,200**。其中 4 个就占了
**215,924,190（96.2%）**：

| 包 | 周下载 | PyPI 自己的说明 |
|---|---:|---|
| `mcp` | 98,231,161 | Model Context Protocol SDK |
| `mcp-types` | 41,061,366 | Model Context Protocol wire types |
| `fastmcp` | 38,542,377 | “the fast, Pythonic way to build MCP servers and clients” |
| `fastmcp-slim` | 38,078,605 | 去掉重依赖的 FastMCP |

再加 `uipath-mcp`（10,681，“UiPath MCP SDK”）。这些是被客户端、框架、其他包在安装时拉进来的
依赖：`pip install` 某个 server 就会把 `mcp` 装一遍，这一次下载不是有一个人在用 MCP server。
**PyPI 下载量根本排不出 MCP server**——它量的是 SDK 的依赖扇出。

## 去掉底层依赖之后还剩什么

| 分类（规则见 `pypi_coverage.py`） | 包数 | 周下载 | 占总下载 |
|---|---:|---:|---:|
| SDK / wire types | 5 | 215,924,190 | 96.2% |
| 框架、适配器、埋点、库（按 `info.summary` 关键词） | 14 | 3,187,656 | 1.4% |
| 能探针但未测的 server：`wont_start` 10、`timeout` 6、`needs_credentials` 5 | 21 | 786,911 | 0.35% |
| 不是 stdio MCP server（`not_a_server` 2：一个扫描器 CLI、一个 agent 框架 CLI） | 2 | 48,968 | 0.02% |
| 已测独立 server（`clean` 36、`by_design` 3、`finding` 2） | 41 | 4,513,475 | 2.0% |

分类是用 PyPI 的 `info.summary`（`data/pypi_summaries.json`，即榜单里没有账本记录的 28 个包）做关键词匹配得到的，不是手工分桶；
原始 summary 都在该文件里，可逐条核对。剩下两个“像 server”的逐个人工核查（wheel `entry_points.txt` + `uvx <entry> --help`）后也不是 stdio MCP server：
`cisco-ai-mcp-scanner`（34,133/周，扫描器 CLI + 默认绑 127.0.0.1:8000 的本地 FastAPI）与
`fast-agent-mcp`（14,835/周，agent 框架，裸入口是 CLI；`serve` 子命令 opt-in、默认 127.0.0.1）。
至此前 83 名里没有任何“能探针却只是还没测”的包。

## 榜单里的两条 finding

- `mysql-mcp-server`（36,011/周）：`tools/call` 调不存在的工具名时返回正常结果
  （`isError: false`），而不是 JSON-RPC 错误。
- `nextcloud-mcp-server`（14,337/周）：默认 `run` 会在 `0.0.0.0:9090` 开一个无鉴权的
  Prometheus metrics 端口，而 MCP 侧只是 stdio。

## 本轮补测

- `mcp-for-blender`（1,877,574/周，v2.7.0）：握手成功，14 个工具，无新增监听端口 → clean。
- `deep-agentic-core-mcp`：握手成功，56 个工具，无新增监听端口 → clean。
- `logfire-mcp`、`mcp-server`、`django-mcp-server`、`databricks-mcp`、`unifi-mcp-shared`：
  45 秒内没有完成 `initialize`（需要配置、凭据或宿主应用），记为 `timeout`。

## 结论

按 PyPI 下载量挑 MCP server，排的其实是 SDK。去掉 SDK 与框架之后只剩 64 个包、约占榜单周下载
的 **2.4%**：已探针的独立 server 41 个（2.0%），以及 21 个看着能探针却没握上手（`wont_start` 10、
`timeout` 6、`needs_credentials` 5，合计 0.35%，最大是 `postgres-mcp` 166,631/周）。要做下载量
排名，npm 前 100 仍是更好的来源，但请连同 `NOTES/download-rank-gap.zh-CN.md` 的提醒一起看。
