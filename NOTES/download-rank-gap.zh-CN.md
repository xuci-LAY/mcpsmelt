# npm 前 100 里“没测到的下载量”，86% 是根本启动不了 server 的包

*Mcpsmelt 账本上的一篇短文。每个数字都可由 `data/top-mcp-npm.csv`、`data/ledger.csv`、`data/top_coverage.json` 用 `python3 top_coverage.py` 重算。这里没有评分。*

上一篇里我们数了：npm 上 MCP 相关下载量前 100 的包合计 21,308,037 次/周，其中 77 个已被探针测过，覆盖 80.3% 的流量。剩下的 23 个包（每周 4,192,407 次，19.7%）算“覆盖缺口”。乍看是一大片没测的攻击面，其实绝大部分不是攻击面——是 npm 下载量本来的样子。

## 419 万“未测下载”到底是什么

| 包的类别 | 包数 | 周下载 | 占缺口 |
|---|---:|---:|---:|
| 没有 `bin` 的库（不是能跑的 stdio server） | 5 | 3,489,779 | 83.2% |
| 根本不是 server（`mcps-logger`：只打印日志，从不回应 `initialize`） | 1 | 102,313 | 2.4% |
| 共享基础设施库，不是 server（`@transcend-io/mcp-server-base`） | 1 | 22,554 | 0.5% |
| 要先给凭据才开口 | 6 | 459,431 | 11.0% |
| 启动了，超时内没回 `initialize` | 9 | 108,133 | 2.6% |
| 能跑，但需要命令行参数（`argocd-mcp`） | 1 | 10,197 | 0.2% |

也就是说，**缺口里 86.2%（每周 3,614,646 次）是没法从命令行当 server 启动的包**——`npx -y <包名>` 只会回 `could not determine executable to run`，或者能跑但不是 MCP 端点。真正“能跑而我们还不知道里面长什么样”的只有每周 577,761 次（占缺口 13.8%、占前 100 的 2.7%）：6 个要凭据、9 个超时、1 个要参数。

## 最大的一项

`@storybook/mcp` 一家每周 3,338,872 次——占整个前 100 的 15.7%、占缺口的 79.6%。它的描述写着“MCP server that serves knowledge about your components based on your Storybook stories”，依赖里有 `tmcp` 和 `@tmcp/transport-http`，所以它**确实是**个 server——但它是当库发布的，没有 `bin`，是要挂进跑起来的 Storybook dev server 里走 HTTP 的，不是 `npx` 起的。stdio 探针永远够不着它；想测它得先起一个 Storybook。我们把它记作“未经 stdio 探测”，这对我们的方法准确，不代表它的 HTTP 端点安不安全。

关于这个下载数字本身两点说明。其一，一个连 `npx` 都执行不了的包每周 3.34M 下载，提醒我们 npm 下载量统计的是安装（常常是传递依赖的安装），不是调用。其二，按 `annotation_weight.py` 的结论，任何按下载量加权的东西都会被这类包一家带偏三分之一——所以我们才同时报加权和不加权的数。

## 账本这次改了什么

- `top_coverage.json` 里唯一“不在账本内”的 `@transcend-io/mcp-server-base`（22,554/周），本班补测：没有 `bin`，npm 描述是“Shared infrastructure for Transcend MCP Server packages”；带着能让它同门 MCP 包完成握手的假 `TRANSCEND_API_KEY` 去 `npx -y`，60 秒内没等到 `initialize`。归入“库”一栏。
- 这次只是重新归类，总数不变（未测 23 个、4,192,407/周），变的是缺口的成分。

## 给 server 作者的提醒

- 如果这个包是拿来启动的：给它加 `bin`，并让 `npx -y <包名>` 至少打出人能看懂的提示（或者直接说 MCP），而不是 `could not determine executable to run`。前 100 里我们记成 `wont_start` 的 7 个有 5 个就是这个原因。
- 如果这个包是嵌入式（像 `@storybook/mcp`）或共享库（像 `@transcend-io/mcp-server-base`）：README 第一行就写明，嵌入式 server 还要写清 HTTP 端点、监听地址和鉴权。否则一个碰巧每周被下载三百万次的库，会长期霸占所有用 npm 数据拼出来的“最热门 MCP server”榜单——包括那些骂人的榜单。
- 如果你做的是个不会说 MCP 的日志格式化器或代理（`mcps-logger`）：别让名字以 `-logger` 结尾还紧挨着 `mcp`，每周有 10 万次搜“mcp logger”的人落到它头上。
