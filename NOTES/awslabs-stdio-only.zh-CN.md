# 四个 AWS Labs 的 MCP server 只走 stdio：每周 133,489 次下载，0 个监听端口

**结论。** AWS Labs 的 `awslabs/*` 命名空间里有四个 PyPI server，周下载量 13,764 到 63,466，账本判词
都是 `clean (probed)`。装上启动后，每一个都能完成 stdio 握手、列出工具、stdin EOF 时以 0 退出，并且
不占任何监听端口。它们都不在 `transport_surface.py` 里——除了 stdio，没有别的传输面可探。

**方法（2026-12-28）。** 把锁定版本装进全新的 Python 3.13 venv；对 wheel 静态 grep 传输符号
（`transport`、`streamable`、`uvicorn`、`0.0.0.0`、`--host`、`HOST`/`PORT`、`Origin`、`CORS`、
`run(transport`）；然后不带参数启动控制台脚本：在 stdin/stdout 上发 JSON-RPC `initialize`、
`notifications/initialized`、`tools/list`，`ss -ltnp` 按子进程 pid 过滤，关 stdin，读退出码。
周下载量取账本行里的数（2026-12-28 读取）。

| 包 | 版本 | 周下载 | 工具数 | `main()` 调用 | 用的库 | 账本判词 |
|---|---|---:|---:|---|---|---|
| `awslabs-aws-documentation-mcp-server` | 1.2.8 | 63,466 | 5 | `mcp.run()` | SDK `MCPServer` | clean（已探） |
| `awslabs-aws-iac-mcp-server` | 1.0.27 | 29,847 | 9 | `mcp.run()` | `fastmcp.FastMCP` 3.4.17 | clean（已探） |
| `awslabs-redshift-mcp-server` | 0.1.6 | 26,412 | 9 | `mcp.run()` | SDK `MCPServer`（mcp 2.4.1） | clean（已探） |
| `awslabs-billing-cost-management-mcp-server` | 0.0.49 | 13,764 | 50 | `mcp.run()` | `fastmcp.FastMCP` 4.2.11 | clean（已探） |

4 个 server，**合计 133,489 次/周**，0 个监听端口。每个 `main()` 调 `run()` 都不带传输参数，SDK 默认就是
`stdio`（`MCPServer.run(self, transport = 'stdio', **kwargs)`）；也没有哪个环境变量能切传输。
`awslabs-redshift-mcp-server` 另试过 `--transport streamable-http --host 0.0.0.0 --port 3638`：参数被无视，
仍然只做 stdio 握手，什么端口都不开。

**探针看到的细节。** `awslabs-aws-documentation-mcp-server` 和 `awslabs-redshift-mcp-server` 的
`serverInfo.version` 是空串；另外两个报的是库版本（`3.4.17`、`4.2.11`）不是包版本——和
`astro-airflow-mcp` 上见过的 FastMCP 自报家门一样。`awslabs-redshift-mcp-server` 在没设 AWS 凭据时
调 `tools/call list_clusters` 返回 `isError: true` "Unable to locate credentials"（只探工具面，没账号也调不了别的）。
`awslabs-aws-iac-mcp-server` 的 `initialize` 要等约 9 秒（先建只读代理），其余三个几秒就答。

**这是这一家的默认姿势，不是铁律。** 同一命名空间的 `awslabs-aws-api-mcp-server` 1.6.2 就带
`AWS_API_MCP_TRANSPORT=streamable-http`（opt-in，默认 `127.0.0.1:3425`），是 `transport_surface.py` 里的一行。
所以给作者的忠告不变：只走 stdio 的 server 没有监听端口，也就没有重绑定或 Origin 能弄错的问题；
要加 HTTP，防护得自己配。

**保留。** 以上是对上述版本的 wheel 静态 grep 加每个一次运行时探针；以后版本新增的监听或绕路建的监听不在覆盖内。
证据：`findings/awslabs-aws-documentation-mcp-server.stdio.txt`、
`findings/awslabs-aws-iac-mcp-server.stdio.txt`、
`findings/awslabs-redshift-mcp-server.stdio.txt`、
`findings/awslabs-billing-cost-management-mcp-server.stdio.txt`。
