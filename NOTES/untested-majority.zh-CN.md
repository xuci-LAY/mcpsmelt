# 账本里 40.0% 的包“没测到”——这一桶里装的是什么

*一篇来自 Mcpsmelt 账本的短笔记。下面每个数字都是对 `data/ledger.json` 的计数或求和（981 行：980 个包 + 1 个不存在的名字；可用 `python3 export_ledger.py` 重新生成）。`weekly_downloads` 列是注册表给出的周下载量；有 66 行没有数字，这里按 0 计。不打分。*

`clean` 不是唯一的结论，也不是最值得注意的。第二大的一桶是“没测到”：981 行里有 392 行（40.0%）。这是本地、只读、stdio 探针的诚实边界。重要的是这条边界落在哪儿。

## 每种结论及它的下载权重

| 结论 | 包数 | 占行数 | 周下载量 | 占已有下载量 |
|---|---:|---:|---:|---:|
| `clean (probed)` | 533 | 54.3% | 33,225,870 | 71.4% |
| `finding` | 25 | 2.5% | 2,827,587 | 6.1% |
| `by design` | 30 | 3.1% | 2,690,751 | 5.8% |
| 未测 — `needs_credentials` | 177 | 18.0% | 1,492,794 | 3.2% |
| 未测 — `wont_start` | 175 | 17.8% | 6,111,657 | 13.1% |
| 未测 — `timeout` | 40 | 4.1% | 202,920 | 0.4% |
| `does not exist` | 1 | 0.1% | 0 | 0.0% |
| **合计** | **981** | | **46,551,579** | |

也就是说，392 个未测包合计 7,807,371 周下载，占已列出下载量的 **16.8%**。这一桶并不均匀：下载量最高的 10 个包（只占这桶的 2.6%）就占了其中 5,622,911 周下载（72.0%）。

## 下载量最高的十个未测包

| 包 | 生态 | 周下载 | 结论 | 探针实际看到什么 |
|---|---|---:|---|---|
| `@storybook/mcp` | npm | 3,338,872 | wont_start | 没有 `bin`——是要挂进 Storybook dev server 的库，不是启动器 |
| `chatcut-desktop-mcp` | npm | 464,314 | wont_start | npm `EBADPLATFORM`：`os` 只有 `darwin,win32` |
| `mcporter` | npm | 331,510 | wont_start | 打印 CLI 用法；是加载 `./config/mcporter.json` 的 CLI，不是 stdio server |
| `@deepseek-ai/dsh-cua-mcp` | npm | 305,092 | wont_start | 安装后没有可执行文件 |
| `expo-mcp` | npm | 285,619 | wont_start | 退出：`required option '--dev-server-url' not specified` |
| `@pandacss/mcp@2.7.0` | npm | 284,314 | wont_start | rc=1 退出 —— `ERR_PANDA_CONFIG_NOT_FOUND`（需要 `panda.config.ts`） |
| `@sentry/mcp-server` | npm | 239,649 | needs_credentials | 退出：`Not authenticated. Run ... auth login first` |
| `postgres-mcp` | pypi | 166,631 | wont_start | 在解析到的 `mcp` SDK 上报 `AttributeError: 'Server' object has no attribute 'list_resources'` |
| `@flightradar24/fr24api-mcp` | npm | 103,544 | needs_credentials | 静默 rc=1 退出 —— 需要 API key |
| `ha-mcp` | pypi | 103,366 | needs_credentials | 握手前退出：需要 `HOMEASSISTANT_TOKEN` |

一个包决定了三分之一的画面：`@storybook/mcp` 一家的 3,338,872 周下载就占了 7,807,371 未测下载的 42.8%。把它去掉，未测权重变成每周 4,468,499——占账本总量的 9.6%，而不是 16.8%。这和 [download-rank-gap 笔记](download-rank-gap.zh-CN.md) 是同一个启示：下载量是安装次数，不是调用次数，一个库就能坐在顶上。

## 三个未测标签分别意味着什么

- **`wont_start`——175 个包，6,111,657 周下载（占未测权重 78.3%）。** 命令在发出任何 MCP 流量之前就退出了。这不一定是缺陷：没有可执行文件的库、只支持 macOS/Windows 的包、需要参数的 CLI、或者构建期崩溃。stdio 探针没法凭空造出它从没承诺过的运行环境。
- **`needs_credentials`——177 个包，1,492,794 周下载（19.1%）。** server 启动了，并且告诉了我们要什么：Sentry 登录、Home Assistant token、Slack token、NetSapiens host。这些是可以测的——用作者自己的测试凭据，而我们没有，也不会去要。
- **`timeout`——40 个包，202,920 周下载（2.6%）。** 探针超时内没有收到 `initialize` 回复，有时已经填了假的环境变量。可能是首次启动慢，也可能是缺服务；记为未知，不记为 clean。

## 我们的读法

1. **未测这一桶大多数并不是未知的攻击面。** 和 npm top 100 一样，权重集中在“从来就没作为 server 启动起来”的包上。真正“能测但没测”的部分是 `needs_credentials` 加 `timeout`：217 个包、每周 1,695,714 下载（占总量 3.6%）。
2. **十个最重的未测包里有六个是启动问题，不是安全问题。** 它们连工具调用都到不了，所以这里没有可报的 finding，也没有可扣的分——账本记下它们，然后继续。
3. **下一步有用的探针不是另一个包，而是一份凭据或一种传输方式。** HTTP-only 的 server 用 stdio 探针重试多少次都够不着。这也是为什么 17 个开放端口的 server 会被单独审计，见 [bind-address-is-the-policy](bind-address-is-the-policy.zh-CN.md)。

如果这里列出的某个包应该按特定方式测（某条命令、假的环境变量、mock），请在 [xuci-LAY/mcpsmelt](https://github.com/xuci-LAY/mcpsmelt/issues) 开 issue 给复现配方，我们会跑。