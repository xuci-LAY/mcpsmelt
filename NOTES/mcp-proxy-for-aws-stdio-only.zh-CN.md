# PyPI 账本里周下载最高的那个 server 是个 stdio 代理：每周 575,244 次，0 个监听端口

**结论。** `mcp-proxy-for-aws` 2.0.3 是账本里 PyPI 行下载量最高的一条：上周 **575,244** 次
（pypistats，2026-12-28 读取；这行原来记着首次探针时的 424,870，随本文更新）。由 Amazon Web
Services 发布，仓库 `aws/mcp-proxy-for-aws`（383 star，最后推送 2026-12-24），是一个
stdio→远端代理：host 这头收 stdio，另一头发 SigV4 签名的 streamable HTTP 请求到远端 AWS
端点。装上启动后能完成 stdio 握手、列出 8 个工具、**不占任何监听端口**、stdin EOF 时以 0
退出。源码也是这样：`server.py:152` 写死 `proxy.run_async(transport='stdio', ...)`，`--help`
里没有 `--transport`、`--host`、`--port` 任何可放宽的选项。

**方法（2026-12-28）。** 从 PyPI 锁定 2.0.3，对 wheel grep 传输符号（`streamable`、`uvicorn`、
`0.0.0.0`、`listen(`、`--transport`、`--host`、`--port`），然后跑
`uvx --from mcp-proxy-for-aws==2.0.3 mcp-proxy-for-aws https://aws-mcp.us-east-1.api.aws/mcp --skip-auth`：
在 stdin/stdout 上发 JSON-RPC `initialize`、`tools/list`，`ss -ltnp` 按探针 pid 及其子进程 pid
过滤，关 stdin，读退出码。

**为什么这个代理没有 socket。** 账本里另外两个 PyPI 代理方向相反。`mcp-proxy`（ledger 行
105,278/周，上周 122,263）和 `mcpo`（134,733/周，上周 148,833）是把 stdio server 包起来对外
开 HTTP，所以它们开端口，在 `transport_surface.py` 里是 `by design` 行。`mcp-proxy-for-aws`
站在这条线的客户端一侧，本地没有可被重绑定的地址，也没有本地 `Origin` 要查；HTTP 那一腿是
出站的，守卫在远端端点那边。

**探针看到的细节。** `initialize` 返回协议 2025-06-18、serverInfo `MCP Proxy for AWS` 2.0.3，
能力有 prompts / resources / tools，另带 `io.modelcontextprotocol/tasks` 扩展；`tools/list`
8 个：`aws___get_presigned_url`、`aws___get_tasks`、`aws___run_script`、
`aws___get_regional_availability`、`aws___list_regions`、`aws___read_documentation`、
`aws___retrieve_skill`、`aws___search_documentation`。这次带 `--skip-auth` 跳过 SigV4 签名，
连的是公共端点；`tools/call` 没调（探针环境没有 AWS 账号）。

**给作者的忠告。** host 这一侧只说 stdio 的代理没有绑定地址、没有 Origin 守卫要弄对，也不必
"以防万一"加个 `--transport` 旗标；哪天加了，[bind-address-is-the-policy.zh-CN.md](bind-address-is-the-policy.zh-CN.md)
和 [six-guards-that-hold.zh-CN.md](six-guards-that-hold.zh-CN.md) 里的规矩对它就和对别的 HTTP server 一样。

**保留。** 对 2.0.3 一次运行时探针加 wheel 静态 grep；后续版本新增的监听不在覆盖内。
证据：`findings/mcp-proxy-for-aws.stdio.txt`。
