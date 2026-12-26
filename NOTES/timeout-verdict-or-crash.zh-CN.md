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

写这篇笔记时账本里有 94 行 `timeout`（981 行的 9.6%，717,784 次周下载）；2026-12-26 四轮写回、再加上后来一次传输层改判（`mcp-server`，见本文末尾）之后是 22 行（2.2%，79,495/周）。同样的提醒适用于它们：timeout 是探测结果，不是诊断。有空时会复跑最重的那些；`@smartbear/mcp`（装不上）和 `@phantom/mcp-server`（冷安装慢）就是复跑后结论改变的两个。

## 该拿走什么

- 探针说"超时"，先看进程的退出码和 stderr 最后几行——`uvx` 一行就告诉你"does not provide any executables"。
- 库不是 server。`uvx <名字>` 没有可执行文件时，先翻 README 找它支持的入口，再决定要不要写 timeout。
- 如果你的包从 `mcp.server.fastmcp` 或 `logfire.experimental.*` 导入，且依赖没有上限，对侧下一个大版本就会让每个全新安装都坏掉。

数据：`data/pypi_coverage.json`（`unprobed` 里 `gap_kind: timeout` 的 6 行 / 270,532；`by_verdict.timeout` 仍是 6 / 270,532——这次复跑改的是诊断，不是已发布的数字）。复跑：`uvx <package> </dev/null`，40 秒上限，系统 uv，Python 3.12，Linux x64，2026-12-26；`logfire-mcp 0.9.0` + `logfire 6.3.0` 在全新 venv 里。

## 更新（07:25 UTC）——复跑 npm 里最重的 12 行 `timeout`

换上新 client 之后，把同一个 94 行 `timeout` 桶里最重的 12 个 npm 包（合计 565,113 次周下载）复跑了一遍：窗口 25 秒，外层封顶 70 秒。五个在握手前就以 rc=1 退出，六个到 25 秒仍没有 `initialize` 回复，一个撞到外层封顶。

| 包 | 周下载 | 新结果 | 它说了什么 |
|---|---|---|---|
| `@pandacss/mcp` 2.7.0 | 284,314 | 退出 rc=1 | `ERR_PANDA_CONFIG_NOT_FOUND`：要在工作目录里有 `panda.config.{ts,js,mjs,mts}` |
| `@flightradar24/fr24api-mcp` | 103,544 | 退出 rc=1 | stderr 为空 |
| `@transcend-io/mcp-server-dsr` | 16,320 | 退出 rc=1 | `@transcend-io/mcp-server-base` 里的 `resolveStdioStartupAuth` |
| `bailian-mcp-server` | 12,031 | 退出 rc=1 | `DASHSCOPE_API_KEY environment variable is required` |
| `obsidian-mcp-server` | 9,289 | 退出 rc=1 | `OBSIDIAN_API_KEY`：`Invalid input: expected string, received undefined` |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | 超时（25 秒） | StreamableHTTP 启动器；bin 符号链接让它 exit 0（见 [cli-bin-symlink-exits-zero](cli-bin-symlink-exits-zero.zh-CN.md)） |
| `@smartbear/mcp` | 25,820 | 超时（25 秒） | 安装失败 ETARGET（见 [npx-install-fails-etarget](npx-install-fails-etarget.zh-CN.md)） |
| `@benborla29/mcp-server-mysql` | 24,133 | 超时（25 秒） | 早前答了 `initialize`，但没答 `tools/list` |
| `@lumeo_hq/openbooks-mcp` | 20,144 | 超时（25 秒） | — |
| `mcp-qwen-cli` | 12,836 | 超时（25 秒） | 会拉起 Qwen CLI |
| `@phantom/mcp-server` | 11,844 | 超时（25 秒） | 冷启动慢；包装 Phantom CLI |
| `@kolbo/mcp` | 11,856 | 外层封顶（70 秒） | 这里安装加启动太慢 |

十二个里有五个（425,498 次周下载，占样本 75%）其实是一秒内退出。其中四个在 stderr 上直接说了缺什么——配置文件或 API key；一个什么都没说。注意：本沙箱的 npx 缓存经过前面几轮探测已经热了，所以旧的 35–55 秒窗口里可能有一部分时间耗在冷安装上；在全新机器上，`timeout` 仍可能只是下载慢。

账本行这里没有改；复跑记录在 `data/timeout_reprobe.json`（12 行，565,113 次周下载：exit 5 / 425,498，timeout 6 / 127,759，外层封顶 1 / 11,856）。

## 更新（09:00 UTC）——再复跑 10 行 npm `timeout`：其中 3 个其实一直在正常应答

接着按周下载取同一 94 行桶里第 13–22 名的 10 个 npm 包（合计 53,190 次周下载），用同一个修好的 client：握手窗口 20 秒、外层封顶 66 秒、5 个并发。

| 包 | 周下载 | 新结果 | 它说了什么 |
|---|---|---|---|
| `@auth0/auth0-mcp-server` | 9,225 | 超时（20 秒） | — |
| `@todoist/mcp` | 8,963 | 退出 rc=1 | `npm error could not determine executable to run` |
| `easyeda-mcp-pro` | 7,157 | 超时（20 秒） | — |
| `@socketsecurity/mcp` | 5,635 | 超时（20 秒） | — |
| `@aleph-alpha/lib-mcp` | 4,457 | 超时（20 秒） | — |
| `brightspace-mcp-server` | 4,066 | 超时（20 秒） | — |
| `@codemem/mcp` | 3,649 | 超时（20 秒） | — |
| `@henkey/postgres-mcp-server` | 3,614 | **clean**：握手 + 18 个工具 | `postgresql-mcp-server` 2.0.0；没给连接串时工具返回 `Blocked by PostgreSQL MCP security policy`，但握手正常 |
| `@mermaid-lint/mcp` | 3,325 | **clean**：握手 + 5 个工具 | `@mermaid-lint/mcp` 0.86.2，stderr 为空 |
| `@enfyra/mcp-server` | 3,099 | **clean**：握手 + 1 个工具 | `enfyra-mcp` 0.3.28；stderr 写着 `Auth: Not configured`，照样应答 |

十个里有三个（10,038 次周下载）根本不是超时：装好之后它们在 20 秒窗口内就答了 `initialize` 和 `tools/list`——旧的 40–55 秒那一行是冷 `npx` 安装慢，不是 server 卡死。一个（`@todoist/mcp`）以 rc=1 退出，因为 `npx -y @todoist/mcp` 没有与包同名的可执行文件。六个到 20 秒仍没有 `initialize` 回复。

所以越这么看越一致：一行 `timeout` 至少混着三类——立刻退出（有的在 stderr 说了原因）的包、入口是别的 bin 或需要运行时的包、以及只是比探测窗口慢的冷缓存包。

复跑记录在 `data/timeout_reprobe2.json`（10 行，53,190 次周下载：clean 3 / 10,038，exit 1 / 8,963，timeout 6 / 34,189）。账本行这里没有改。

## 更新（09:30 UTC）——一个包要加 `--serve-mcp`，一个要 Zendesk 凭据，八个就是不应答

接着按周下载取同一 94 行桶里第 23–32 名的 10 个 npm 包（合计 29,885 次周下载；中间跳过了 3 行，因为账本备注里已经写明原因），用同一个修好的 client：握手窗口 20 秒、外层封顶 66 秒、5 个并发。

| 包 | 周下载 | 新结果 | 它说了什么 |
|---|---|---|---|
| `@sontoriyama/mcp-code-mode` | 6,109 | 加 `--serve-mcp` 后 **clean**：握手 + 2 个工具 | `mcp-code-mode` 2.15.0；裸跑 `npx -y @sontoriyama/mcp-code-mode` 会打印用法并以 rc=2 退出——只有传了 `--serve-mcp` 才启动 stdio 代理，约 10 秒完成握手 |
| `@lark-project/mcp` | 2,956 | 退出 rc=0 | stderr 为空 |
| `@codacy/codacy-mcp` | 2,765 | 超时（20 秒） | — |
| `converse-mcp-server` | 2,759 | 超时（20 秒） | — |
| `@ankimcp/anki-mcp-server` | 2,731 | 超时（20 秒） | — |
| `@arabold/docs-mcp-server` | 2,673 | 超时（20 秒） | — |
| `@confluentinc/mcp-confluent` | 2,540 | 超时（20 秒） | — |
| `fetcher-mcp` | 2,534 | 退出 rc=1 | stderr 只有一条 deprecation 警告（`whatwg-encoding@3.1.1`） |
| `puppeteer-mcp-server` | 2,491 | 超时（20 秒） | — |
| `@sshadows/zendesk-mcp-server` | 2,327 | 退出 rc=1 | stderr 打印 Zendesk 环境变量说明（`ZENDESK_SUBDOMAIN`、`ZENDESK_API_TOKEN` 或 OAuth 2.1 各变量） |

又一行标成 `timeout` 的其实是入口写错了：`@sontoriyama/mcp-code-mode` 加上 `--serve-mcp` 才是 MCP server。这是这个桶里一直藏着的第三类“超时”：默认命令根本不是那个 server。另一个（`@sshadows/zendesk-mcp-server`）是缺凭据退出、还在 stderr 说了出来；`@lark-project/mcp` 和 `fetcher-mcp` 退出时没给有用信息。六个到 20 秒仍没有 `initialize` 回复。

复跑记录在 `data/timeout_reprobe3.json`（10 行，29,885 次周下载：clean 1 / 6,109，exit 3 / 7,817，timeout 6 / 15,959）。账本行这里没有改。

## 更新（10:00 UTC）——没有 Polarion 服务器 `polarion-mcp` 照样握手，没有 Podman `podman-mcp-server` 直接 panic

前三批复跑之后，94 行 `timeout` 桶里剩下最重的 10 个 npm 包（合计 30,462 次周下载；`@contextstream/mcp-server` 和 `@sigmacomputing/slack-mcp-server` 跳过，因为账本备注已经写明原因），用同一个修好的 client：握手窗口 20 秒、外层封顶 66 秒、5 个并发。

| 包 | 周下载 | 新结果 | 它说了什么 |
|---|---|---|---|
| `@sap/mdk-mcp-server` | 7,138 | 超时（20 秒） | — |
| `podman-mcp-server` | 6,732 | 退出 rc=2 | Go panic：`no podman implementation available: api (not available), cli (not available)` |
| `@workday/canvas-kit-mcp` | 3,830 | 外层封顶（66 秒） | 这里安装加启动太慢 |
| `@superblocksteam/mcp-server` | 2,165 | 超时（20 秒） | — |
| `polarion-mcp` | 1,992 | **clean**：握手 + 2 个工具 | `polarion-rest-api` 1.12.3；stderr 警告 `API_BASE_URL` 未设（占位地址 `https://polarion.example.com/polarion/rest/v1`）、`BEARER_TOKEN` 未设（不设的话每次工具调用都被拒） |
| `renovate-mcp` | 1,819 | 超时（20 秒） | — |
| `@memberjunction/ai-mcp-server` | 1,757 | 超时（20 秒） | — |
| `@octanejs/mcp-server` | 1,734 | 退出 rc=0 | stderr 为空 |
| `@procedures/mcp-dev-tools` | 1,674 | 超时（20 秒） | — |
| `@mindstone/mcp-server-office` | 1,621 | 退出 rc=0 | stderr 为空 |

`polarion-mcp` 在完全没配环境变量的情况下就完成了握手——工具要到调用时才失败，而 stderr 也明说了。`podman-mcp-server` 是运行时依赖这一类里最干净的样本：一个包着 Go 二进制的 npm 包装，panic 的第一行就写了原因。两个包一声不响地以 rc=0 退出。五个到 20 秒仍没有 `initialize` 回复，一个始终没越过外层封顶。

复跑记录在 `data/timeout_reprobe4.json`（10 行，30,462 次周下载：clean 1 / 1,992，exit 3 / 10,087，timeout 5 / 14,553，外层封顶 1 / 3,830）。账本行这里没有改。

## 更新（10:35 UTC）——`@flexprice/mcp-server` 加 `start` 才吐出 146 个工具，`playwright-mcp-server` 对 `initialize` 回 "Method not found"

第四批复跑之后 94 行 `timeout` 桶里接下来的 10 个 npm 包（合计 12,277 次周下载；跳过 `@contextstream/mcp-server`、`@sigmacomputing/slack-mcp-server` 和 PyPI 的 `ose-knowledge-mcp`），用同一个修好的 client：握手窗口 20 秒、外层封顶 66 秒、5 个并发。

| 包 | 周下载 | 新结果 | 它说了什么 |
|---|---|---|---|
| `mcp-image` | 1,614 | **clean**：握手 + 1 个工具 | `mcp-image-server` 0.21.0，`generate_image`；未知工具调用返回 JSON-RPC error 并写进 stderr，没当成结果返回 |
| `@siemens/ix-mcp-react` | 1,598 | **clean**：握手 + 2 个工具 | `@siemens/ix-mcp-react` 1.0.0，`ix-search` 和 `ix-icon-search` |
| `playwright-mcp-server` | 1,540 | 不是 stdio 上的 MCP | 先打印 `MCP server ready to accept requests`，然后对 `initialize` 回 `-32601 Method not found: The method 'initialize' does not exist`；进程还活着，45 秒内不回 `tools/list` |
| `mcp-mermaid` | 1,247 | 超时（20 秒） | stderr 为空，进程活着 |
| `@flexprice/mcp-server` | 1,228 | 加 `start` 后 **clean**：146 个工具 | 裸跑 rc=0 退出、stderr 为空；`--help` 列出 `mcp start` / `mcp serve`；`npx -y @flexprice/mcp-server start` 在没配任何环境变量下给出 serverInfo `Flexprice` 2.1.61 和 146 个工具 |
| `jira-mcp-server` | 1,198 | 超时（20 秒） | stderr 为空，进程活着 |
| `@dynatrace-oss/dynatrace-managed-mcp-server` | 1,029 | 退出 rc=1 | stderr 为空；`--help` 正常，`--version` 打 1.0.0（npm 最新是 2.0.0） |
| `appium-mcp-server` | 993 | 超时（20 秒） | stderr 为空，进程活着 |
| `prometheus-mcp` | 968 | 加 `stdio` 后 **clean**：10 个工具 | 裸跑打印用法（`stdio` \| `http`）并 rc=1 退出；`npx -y prometheus-mcp stdio` 在没配 Prometheus URL 的情况下给出 serverInfo `prometheus-mcp` 1.1.3 和 10 个工具 |
| `@testingbot/mcp-server` | 862 | 超时（20 秒） | stderr 为空，进程活着 |

"默认命令不是 server"这一句现在在已复跑的 52 行里占了三个：`prometheus-mcp stdio`、`@flexprice/mcp-server start`，以及第三批的 `--serve-mcp`。`@flexprice/mcp-server start` 在没有任何凭据的情况下回了 146 个工具——目前这轮复跑里最长的工具清单；`prometheus-mcp stdio` 回了 10 个。`playwright-mcp-server` 是另一种：它在 stdio 上说 JSON-RPC，却拒绝 `initialize`（`Method not found`），所以永远完不成 MCP 握手。`@dynatrace-oss/dynatrace-managed-mcp-server` 是安静的 rc=1，尽管 `--help` 正常。四个到 20 秒仍没有 `initialize` 回复。

复跑记录在 `data/timeout_reprobe5.json`（10 行，12,277 次周下载：clean 4 / 5,408，exit 1 / 1,029，非 MCP 1 / 1,540，timeout 4 / 4,300）。账本行这里没有改。

## 更新（11:05 UTC）——`@trycompai/mcp-server` 加 `start --transport stdio` 后吐出 491 个工具，`jaeger-mcp-server` 配上 `JAEGER_URL` 就能握手

第五批复跑之后 94 行 `timeout` 桶里接下来的 10 个 npm 包（合计 6,711 次周下载；跳过 `@contextstream/mcp-server`、`@sigmacomputing/slack-mcp-server` 和 PyPI 的 `ose-knowledge-mcp`），用同一个修好的 client：握手窗口 20 秒、外层封顶 66 秒、5 个并发。

| 包 | 周下载 | 新结果 | 它说了什么 |
|---|---|---|---|
| `mssql-mcp-node` | 820 | 超时（20 秒） | stderr 为空，进程活着 |
| `graphlit-mcp-server` | 799 | 超时（20 秒） | stderr 为空，进程活着 |
| `obs-mcp` | 785 | 回完 `tools/list` 后 rc=1 退出（不稳定） | 能回 `initialize`，三次里两次还回了 `tools/list`（125 个工具，`obs-mcp` 1.0.0，协议 2025-06-18），随后以 rc=1 退出并打印 `Disconnected from OBS WebSocket server`——它启动时就去连 OBS WebSocket，这里没有 OBS 在跑；第一次运行自动标出的 `proto.crash_unknown_tool` 作废：退出和 OBS WebSocket 连接失败同时发生，而且有一次在还没调用任何工具前就退出了 |
| `@tirdad/mcp-server` | 762 | 超时（20 秒） | stderr 为空，进程活着 |
| `jaeger-mcp-server` | 758 | 配上 `JAEGER_URL` 后 **clean**：4 个工具 | 裸跑和 `--help` 都是 rc=1 退出、零输出；设 `JAEGER_URL=http://127.0.0.1:16686`（那里什么也没监听）后回 `initialize` + 4 个工具（`get-operations`、`get-services`、`get-trace`、`find-traces`），`jaeger-mcp-server` 0.1.0 |
| `@trycompai/mcp-server` | 625 | 加 `start --transport stdio` 后 **clean**：491 个工具 | 裸跑打印 USAGE（`mcp start [--transport stdio]` ...）并 rc=0 退出；`mcp start --transport stdio` 回 "No command registered for mcp"、rc=251；`npx -y @trycompai/mcp-server start --transport stdio` 在没配任何 API key 的情况下给出 serverInfo `CompAi` 0.7.25、协议 2025-06-18 和 **491 个工具**——这轮复跑里最长的工具清单（此前是 146），而且 491 个工具全都有描述 |
| `joplin-mcp-server` | 587 | 超时（20 秒） | stderr 为空，进程活着 |
| `porkbun-mcp` | 582 | 退出 rc=1 | stderr：`porkbun-mcp startup failed: Missing PORKBUN_API_KEY or PORKBUN_SECRET_KEY environment variable.` |
| `@stellarwp/learndash-mcp-server` | 510 | 退出 rc=1 | 打印 `Launching LearnDash MCP server...` 后退出；npm 警告 EBADENGINE（`@elementor/angie-logger@0.3.2` 要 node >=24.0.0，本机是 v22.24.0）——原因未确认 |
| `mcp-opsgenie` | 483 | 退出 rc=1 | stderr：`ERROR: OPSGENIE_API_KEY environment variable is required` |

"默认命令不是 server"这一句现在在已复跑的 62 行里占了四个：`prometheus-mcp stdio`、`@flexprice/mcp-server start`、第三批的 `--serve-mcp` 参数，以及 `@trycompai/mcp-server start --transport stdio`。最后一个最响亮：491 个工具、个个有描述，在没配任何 API key 的情况下就列出来了——而裸命令只打印一段用法然后 rc=0 退出。`obs-mcp` 则提醒：自动标出的东西只是线索不是判决。那次列出 125 个工具、随后在未知工具探针处死掉，本会被记成 `proto.crash_unknown_tool`；但另外两次运行显示，同样的 `Disconnected from OBS WebSocket server` 退出根本没调用任何工具。有两个退出在一行里点了缺什么变量（`porkbun-mcp`、`mcp-opsgenie`）；`jaeger-mcp-server` 在设 `JAEGER_URL` 之前一声不响地 rc=1 退出。四个到 20 秒仍没有 `initialize` 回复。

复跑记录在 `data/timeout_reprobe6.json`（10 行，6,711 次周下载：clean 2 / 1,383，exit 4 / 2,360，timeout 4 / 2,968）。账本行这里没有改。

## 更新（11:35 UTC）——两个 `timeout` 其实是监听所有网卡的 HTTP server；`mulesoft-mcp-server` 只差一个 `start`

第 6 批之后，94 行 `timeout` 桶里接下来 10 行 npm（3,760 次周下载；跳过 `@contextstream/mcp-server`、`@sigmacomputing/slack-mcp-server` 与 PyPI 行 `ose-knowledge-mcp`），同一套修好的客户端、20 秒握手窗口、66 秒外层封顶、5 并发；补测用 README 写明的子命令或运行时：

| 包 | 周下载 | 新结果 | 说明 |
|---|---|---|---|
| `@devilsdev/rag-mcp-server` | 477 | 退出 rc=1 | npm 安装失败：`notarget @devilsdev/rag-core@4.3.4`——包把 `rag-core`、`rag-eval`、`rag-connectors` 钉在 4.3.4，而 registry 上 `rag-core` 最新只有 4.3.3 |
| `@pebbletek/cribl-mcp` | 430 | 退出 rc=1 | `FATAL: Required environment variable CRIBL_AUTH_TYPE is not set`（README 还要 `CRIBL_BASE_URL` 和 cloud 凭据） |
| `qwksearch-mcp-server` | 420 | `bunx` 下退出 rc=1 | README 要求用 Bun；Bun 1.3.3 装完后崩在 `Cannot find module 'extract-webpage/url-to-content/url-to-content' from .../src/tools/extract-page.ts`；`npx`（node 22.24.0）下 20 秒无 `initialize` |
| `mcp-server` | 392 | stdio 超时——**HTTP 监听 0.0.0.0:4333，无鉴权，CORS `*`** | 根本不是 stdio server：Express 对 `POST /` 无凭据应答 `initialize`（serverInfo `Pluggable MCP Server` 1.0.0，插件 `echo` 与 `helloworld`），带 `Access-Control-Allow-Origin: *`，`tools/list` 回 `-32601 Method not found` |
| `shadcn-mcp` | 381 | stdio 超时——**HTTP 监听 `*`:3176** | README 写明端口 3176 的 Express；只有 `/health` 回 200（`{"status":"healthy","version":"1.2.0"}`，`Access-Control-Allow-Origin: *`），`/`、`/mcp`、`/sse`、`/api`、`/messages`、`/tools` 全 404——没有 MCP 端点 |
| `real-browser-mcp-server` | 376 | 退出 rc=1 | 直接跑也是 rc=1 零输出；包声明 `engines` node >=24.0.0，本机 22.24.0——原因未确认 |
| `@hashicorp/design-system-mcp` | 349 | 超时（20 秒） | stderr 为空，进程活着；README 与 `engines` 都要求 Node.js 24 以上（本机 22.24.0） |
| `@noresponse/mcp` | 337 | 退出 rc=0 | 裸二进制打印 USAGE（`mcp start --transport stdio` ...）后 rc=0；README 写法是 `NORESPONSE_API_KEY=nrk_... npx -y @noresponse/mcp start`，没配 key 时 `start --transport stdio` 一声不响 rc=0 退出 |
| `mulesoft-mcp-server` | 327 | 加 `start` 后 **clean**：21 个工具 | 裸命令打印帮助并 rc=1 退出；`npx -y mulesoft-mcp-server start` 在无凭据下应答 `initialize` + 21 个工具（`mule-mcp` 1.0.0，协议 2025-06-18）：`create_mule_project`、`generate_mule_flow`、`create_mcp_server`、`deploy_mule_application` 等 |
| `@xyd-js/mcp-server` | 271 | 超时（20 秒） | 无 `initialize`，也没开端口；`--help` 同样挂起（30 秒杀掉，rc=124）；README 要求 `<source>` 参数指向 OpenAPI 文件，默认起 HTTP 在 localhost:3000 |

这十个里有两个压根不是 stdio server。`mcp-server`（392 次周下载）起一个 Express 监听 `0.0.0.0:4333`，无凭据应答 `initialize` 且带 `Access-Control-Allow-Origin: *`——和 pdf-server 案同一组三个 transport 标记，而它的 README 自己写着 "CORS enabled" 和 "Will run the server on port 4333"。它是 JSON-RPC 演示而不是 MCP 工具服务器：`tools/list` 回 `-32601`。`shadcn-mcp` 开的是 `*:3176`，只服务 `/health`（里面写 version 1.2.0，而 npm 上版本是 1.0.0）；所有像 MCP 的路径都是 404，所以检查只能报监听地址。两者都不是字面意义上的 `timeout`——stdio 客户端在等，是因为这些服务器根本不读 stdin——它们该进 transport 探针的行，而不是握手失败。

"默认命令不是 server"又添两行：`mulesoft-mcp-server start`（21 个工具），以及 README 给 `@noresponse/mcp` 写的 `start`（随后要 `NORESPONSE_API_KEY`）。已复跑的 72 行里这已占六行。npm 上还冒出新的失败模式：`@devilsdev/rag-mcp-server` 把自己家的 `@devilsdev/rag-*` 钉在 4.3.4，而 registry 只有 4.3.3，`npx` 根本装不上；`qwksearch-mcp-server` 发的是 TypeScript，在它自己要求的 Bun 下崩掉。四行到 20 秒仍无 `initialize`：`mcp-server`、`shadcn-mcp`（都是 HTTP）、`@hashicorp/design-system-mcp`（要 Node 24）、`@xyd-js/mcp-server`（要 source 路径）。

复跑记录在 `data/timeout_reprobe7.json`（10 行，3,760 次周下载：clean 1 / 327，exit 5 / 2,040，timeout 4 / 1,393）。账本行这里没有改。

## 更新（12:20 UTC）——只差 README 里两个参数的 `timeout`：14 个工具，接着对不存在的工具回成功包

第八批用同样的 20 秒窗口、66 秒外层，复跑了 `timeout` 桶里接下来的 10 行 npm（14,871 次周下载）。

| server | 周下载 | 20 秒判定 | 实际发生了什么 |
|---|---|---|---|
| `@contextstream/mcp-server` | 7,187 | **clean**：2 个工具 | `contextstream-mcp` 1.0.217，协议 2025-06-18；stderr 说处于 "limited mode"——设 `CONTEXTSTREAM_API_KEY` 或跑 `contextstream-mcp setup` 之前只有 `init` 和 `account` |
| `npm-search-mcp-server` | 250 | **clean**：1 个工具 | `npm-search-server` 0.1.0，协议 2024-11-05；工具 `search_npm_packages`；stderr "Npm Search MCP server running on stdio" |
| `multicluster-mcp-server` | 132 | **clean**：3 个工具 | `multicluster-mcp-server` 0.1.3，协议 2025-06-18；`clusters`、`connect_cluster`、`kubectl` |
| `@sigmacomputing/slack-mcp-server` | 6,558 | 退出 rc=1 | `Please set SLACK_BOT_TOKEN and SLACK_TEAM_ID environment variables`——needs_credentials |
| `@informatiktirol/anthrop.ops_mcp` | 132 | 退出 rc=1 | `Error: REDMINE_URL environment variable is not set`——needs_credentials |
| `mcp-desktop-automation` | 99 | 退出 rc=1 | stderr 只有 npm 弃用警告（RobotJS 桌面自动化；这台无显示的 Linux 上没有原生绑定） |
| `@push-based/angular-toolkit-mcp` | 93 | **finding**：加齐两个参数后 14 个工具 | 裸跑超时；只给 `--workspaceRoot` 直接崩（`TypeError: Cannot destructure property 'storybookDocsRoot' of 'ds' as it is undefined`）；给 `--workspaceRoot=/tmp/ws --ds.uiRoot=packages/ui` 后应答 `initialize`（`Angular MCP` 0.0.0，协议 2025-06-18）并列出 14 个工具；对不存在的工具名返回的是**成功**结果，内容还套了两层（`content[0].content[0]`，外层 `isError: false`、内层 `isError: true`），而不是 JSON-RPC 错误 -32602——`proto.unknown_tool`，medium |
| `zan-mcp-server` | 212 | 超时（20 秒） | stderr 空，结束时进程还活着；ZAN.top 区块链节点服务 |
| `@oraichain/mcp-server` | 136 | 超时（20 秒） | stderr 空，结束时进程还活着；README 是配合 `tsx` 和 `.env`（`MISTRAL_API_KEY`、`RPC_URL`）跑的测试客户端/服务端示例 |
| `@epicdm/flowstate-mcp` | 72 | 超时（20 秒） | stderr 空，结束时进程还活着 |

这一批多出三行 clean，还有一行完成了握手却没过探针。四行指向同一个教训：默认命令常常不是服务器真正开始跑的地方。`@contextstream/mcp-server`（7,187 次周下载，桶里剩下最大的一行）账本备注说它启动时会下载 Rust 二进制；现版本直接应答 `initialize`，只是跑在受限模式。`@push-based/angular-toolkit-mcp` 要 README 里的两个参数：只给一个，它抛出解构 TypeError 而不是用法提示；两个都给，它交出 14 个工具——紧接着就对不存在的工具名回了成功包。

第八批之后，账本 94 行 `timeout` 已复跑 82 行；剩 12 行（1,515 次周下载）：`ose-knowledge-mcp`（PyPI，1,453，40 秒时仍在运行）、`nushell-mcp`（62）以及十个没有周下载数的 npm 行。记录在 `data/timeout_reprobe8.json`（10 行，14,871 次周下载：clean 3 / 7,569，退出 3 / 6,789，超时 3 / 420，finding 1 / 93）。账本行这里没有改。

## 更新（12:40 UTC）——最后 12 行：整个 timeout 桶跑完了，三个 server 只差 README 写明的参数

第九批收尾：最后 11 个 npm 包一次跑完（20 秒窗口、66 秒外层、4 个并发），再加 1 行 PyPI 用长窗口跑（110 秒；之前 40 秒时它还在运行）。

| server | 周下载 | 20 秒判定 | 实际发生了什么 |
|---|---|---|---|
| `ose-knowledge-mcp` | 1,453 | **clean**：6 个工具（长窗口） | PyPI，走 `uvx`；握手要约 60 秒，40 秒窗口不够；`serverInfo` 报的名字是 `opencrane` 1.28.1，协议 2025-06-18；工具 `search_docs`、`health`、`get_list_members`、`get_table_members`、`get_section`、`get_metadata_schema`；对不存在的工具名回的是带 `isError: true` 的结果，而不是 JSON-RPC 错误 |
| `nushell-mcp` | 62 | **clean**：12 个工具 | `nushell-mcp` 0.2.6，协议 2025-06-18；stderr "nushell-mcp running on stdio (nu unknown at nu)"——没有 `nu` 二进制也照样列出文档与 REPL 工具；工具 `nu_exec`、`nu_doc_search`、`nu_doc_help`、`nu_repl_spawn`、`nu_repl_list`、`nu_repl_kill`、`nu_repl_write`、`nu_repl_read`、`nu_repl_clear`、`nu_repl_status`、`nu_repl_nuke`、`nu_exec_abort` |
| `tradeblocks-mcp` | 无 | **clean**：76 个工具 | 裸跑 rc=1 退出，stderr 空；`--help` 要求一个位置参数（回测文件夹）；`npx -y tradeblocks-mcp /tmp/tb` 完成 `initialize`（`tradeblocks-mcp` 4.8.0，协议 2025-06-18）并列出 76 个工具；stderr "TradeBlocks MCP ready (stdio). Watching: /tmp/tb" |
| `typesense-mcp-server` | 无 | **clean**：4 个工具 | 裸跑 rc=1 退出，stderr 空；它的 `stdio` 脚本跑的是 `node dist/index.js --api-key`；给 `--api-key demo` 后完成 `initialize`（`typesense-mcp-server` 1.0.0，协议 2025-06-18）并列出 4 个工具，stderr 同时在重试 `ECONNREFUSED 127.0.0.1:8108`——列工具不需要真有 Typesense 实例 |
| `siyuan-mcp` | 无 | 退出 rc=0 | 立刻 rc=0 退出，stderr 空，设了 `SIYUAN_URL=http://127.0.0.1:6806 SIYUAN_TOKEN=test` 也一样；README 说 `npx -y siyuan-mcp@latest` 就是启动命令，并列出 `SIYUAN_URL` / `SIYUAN_TOKEN` |
| `toolgate-mcp` | 无 | 不是 MCP server | 退出 rc=0；`--help` 打出来的是一个 CLI（`manifest`、`validate-config`、`validate-manifest`、`audit`），属于把工具处理器包在其他 MCP server 里的中间件库 |
| `mulmocast-mcp` | 无 | 超时（20 秒） | stderr 空，结束时进程还活着；README 配置里列了 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`REPLICATE_API_TOKEN` |
| `ux-axioms-mcp` | 无 | 超时（20 秒） | stderr 空；README 提供 stdio 与 Streamable HTTP 两种模式 |
| `tenex-mcp` | 无 | 超时（20 秒） | stderr 空；README（二进制名还写着旧的 `mcp-code`）说不带参数运行即 stdio MCP 模式，并指向 `~/.mcp-nostr.json` 配置 |
| `zotero-mcp` | 无 | 超时（20 秒） | stderr 空；README 要求 Zotero 桌面程序在运行并开着本地 HTTP 服务 |
| `zola-mcp` | 无 | 超时（20 秒） | stderr 空；README 需要 Zola 婚礼礼物清单账号的 `ZOLA_REFRESH_TOKEN` / `ZOLA_ACCOUNT_ID` / `ZOLA_REGISTRY_ID`，或一个 Chrome 桥接扩展 |
| `video-context-mcp-server` | 无 | 超时（20 秒） | stderr 只有 npm 弃用警告（`node-domexception`、`fluent-ffmpeg`）；README 列了 `GEMINI_API_KEY`、AWS、`ASSEMBLYAI_API_KEY`、`DEEPGRAM_API_KEY`、`GROQ_API_KEY`、`DASHSCOPE_API_KEY` |

四行 clean 里有三行只差包里本来就写明的参数：`tradeblocks-mcp` 的文件夹参数、`typesense-mcp-server` 的 `--api-key`、`ose-knowledge-mcp` 的多等一会儿。另两行是另一种毛病：`typesense-mcp-server` 和 `tradeblocks-mcp` 裸跑都是 rc=1 退出、stderr 全空——用法只在 `--help` 里打印，缺参数时一个字也不说。`siyuan-mcp` 仍是谜：README 白纸黑字写着 `npx -y siyuan-mcp@latest` 是启动命令，可它连设了两个环境变量也一声不吭 rc=0 退出。`toolgate-mcp` 则根本不是 server：它的 `--help` 是给中间件库用的 CLI。

至此账本 94 行 `timeout` 已全部至少复跑过一次（94 行，717,784 次周下载）：clean 19 / 34,341，退出 26 / 464,583，仍超时 44 / 201,541，wrapper 超时 2 / 15,686，非 MCP 2 / 1,540，finding 1 / 93。记录在 `data/timeout_reprobe9.json`（12 行，1,515 次周下载：clean 4 / 1,515，退出 1，超时 6，非 MCP 1）。账本行这里没有改。

## 更新（13:05 UTC）——两行 PyPI import 崩溃挖到底：一个加上 `mcp<2` 就活，一个走到底是一纸弃用声明

本文开头那张表列了 PyPI 的 6 行 `timeout`。`ose-knowledge-mcp`（1,453）用 60 秒窗口跑出来是 clean（见 12:40 UTC 更新）。其余五个一秒内 rc=1 退出：三个没有命令行（`uvx` 说 "does not provide any executables"），两个在 import 阶段就崩。这一轮把这两个一档一档往回钉依赖，看看到底坏在哪。

| 包（PyPI 最新） | 周下载 | 裸跑 `uvx` | 钉住旧主版本后 | 结论 |
|---|---:|---|---|---|
| `mcp-server` 0.1.4 | 17,635 | rc=1：`ModuleNotFoundError: No module named 'mcp.server.fastmcp'` | `uvx --with 'mcp<2' mcp-server` 完成 `initialize`，4 个工具 | **钉住后 clean** |
| `logfire-mcp` 0.9.0 | 41,415 | rc=1：`No module named 'logfire.experimental.query_client'` | `logfire<4` → 缺 `httpx`；再加 `httpx` → `No module named 'mcp.server.fastmcp'`；再加 `mcp<2` → rc=1 打弃用声明 | **已按设计弃用** |
| `databricks-mcp` 0.9.2 | 116,203 | "does not provide any executables" | — | 无命令行 |
| `django-mcp-server` 0.5.7 | 84,775 | "does not provide any executables" | — | 无命令行（Django 应用） |
| `unifi-mcp-shared` 0.7.4 | 9,051 | "does not provide any executables" | — | 无命令行（公共库） |

- `mcp-server` 0.1.4（2025-04-11）只声明了 `mcp>=1.6.0`。在 mcp 2.4.1（2026-12-23）下它死在 import 行："This is mcp 2.x, where FastMCP was renamed to MCPServer"。加上 `mcp<2` 后完成 `initialize`（`Basic Math Calculator` 1.30.0，协议 2025-06-18），列出 4 个工具：`add`、`subtract`、`multiply`、`divide`。没有监听端口。
- `logfire-mcp` 0.9.0（2026-07-13）声明 `logfire>=3.7.1` 和 `mcp[cli]>=1.10.0`，两个都没有上界，两头的主版本更新都打到它：logfire 6.3.0（2026-12-19）删掉了 `logfire.experimental.query_client`；钉到 `logfire<4` 又露出下一个（logfire 3.7.1 在缺 httpx 时报 `httpx is required to use the Logfire query clients`），补上 httpx 又撞上 `mcp.server.fastmcp`。把 `logfire<4`、`httpx`、`mcp<2` 都补齐后，它 rc=1 退出并打印："The logfire-mcp package (the local stdio MCP server) is deprecated and no longer maintained. Use the remote Logfire MCP server instead"。钉依赖这条链的终点是一纸弃用声明，不是 server：这个包是 `by_design`（已弃用），不是缺凭据。
- 另外三行 "no executable" 是库，不是能启动的 server：一个 Databricks 集成、一个 Django 扩展、一个 UniFi 公共库。
- 记录在 `data/pypi_timeout_gaps.json`（6 行，270,532 次周下载：clean 1 / 1,453，钉住后 clean 1 / 17,635，已弃用 1 / 41,415，无命令行 3 / 210,029）。探针日志：`findings/tmp-pin-mcp1.check.json`、`findings/tmp-pin-logfireALL.check.json`。账本和 `data/pypi_coverage.json` 的行这里没有改。

## 更新 —— 第二轮：剩下的 46 行里挑 12 行用 90 秒窗口复跑（5 clean、1 by design、6 仍 timeout）

写回之后账本还剩 46 行 `timeout`。我们把其中最重的 12 个 npm 行放大窗口重跑了一遍——握手 90 秒、外壳上限 175 秒、6 路并行——因为第一轮只等到 20 秒，其中一些 `timeout` 其实是冷安装慢，不是 server 卡死。

| 包 | 周下载 | 90 秒结果 | 说明 |
|---|---:|---|---|
| `@codacy/codacy-mcp` | 2,765 | **clean**：4 个工具 | `codacy-mcp-server` 0.1.0 |
| `@confluentinc/mcp-confluent` | 2,540 | **clean**：6 个工具 | `confluent` 1.6.2 |
| `renovate-mcp` | 1,819 | **clean**：19 个工具 | 3.2.0 |
| `@testingbot/mcp-server` | 862 | **clean**：71 个工具 | 1.5.5 |
| `@workday/canvas-kit-mcp` | 3,830 | **clean**：12 个工具 | 16.3.2——第一轮撞上 66 秒外壳上限的那一行 |
| `puppeteer-mcp-server` | 2,491 | **by design**：8 个工具 | `puppeteer_navigate` 抓取了回环地址（`net.ssrf_localhost`）；打开调用方给的 URL 本来就是浏览器自动化 server 的本职，和 `@agent-infra/mcp-server-browser`、`@raultov/browser-control-mcp` 同一判法 |
| `@aleph-alpha/lib-mcp` | 4,457 | 90 秒仍 timeout | 没有 `initialize` 回复 |
| `@arabold/docs-mcp-server` | 2,673 | 90 秒仍 timeout | 没有 `initialize` 回复 |
| `mcp-mermaid` | 1,247 | 90 秒仍 timeout | 没有 `initialize` 回复 |
| `appium-mcp-server` | 993 | 90 秒仍 timeout | 没有 `initialize` 回复 |
| `easyeda-mcp-pro` | 7,157 | 90 秒仍 timeout | 没有 `initialize` 回复 |
| `@socketsecurity/mcp` | 5,635 | rc=1 退出，stderr 为空 | 在等 `initialize` 时退出；原因未查明，账本里仍记为 `timeout` |

六行改了判定（合计 14,307 周下载：`clean` +5 / 11,816，`by_design` +1 / 2,491）。记录在 `data/timeout_reprobe10.json`。写回后账本剩 40 行 `timeout`（4.1%，202,920/周）、392 行未测（40.0%，7,807,371/周）。

## 更新 —— 第三轮：再用 90 秒窗口跑 12 行（3 clean、5 won't start、1 needs credentials、3 仍 timeout）

第二轮写回之后账本还有 40 行 `timeout`。我们把桶里最重的 12 个 npm 行用 90 秒握手窗口、175 秒外壳上限、6 路并行又跑了一遍（`@sap/mdk-mcp-server`、`@phantom/mcp-server`、`@kolbo/mcp` 是已知死路，跳过）。

| 包 | 周下载 | 90 秒结果 | 说明 |
|---|---:|---|---|
| `mcp-qwen-cli` | 12,836 | **clean**：3 个工具 | `mcp-qwen-cli` 0.4.0 |
| `converse-mcp-server` | 2,759 | **clean**：4 个工具 | `converse-mcp-server` 2.12.0 |
| `@superblocksteam/mcp-server` | 2,165 | **clean**：74 个工具 | `superblocks-mcp` 2.0.188 |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | rc=0 退出 | stderr 只有 npm 提示 → won't start |
| `@smartbear/mcp` | 25,820 | npm 安装失败 | `notarget @amplitude/analytics-core@2.69.0`（ETARGET；上游 issue #829）→ won't start |
| `@auth0/auth0-mcp-server` | 9,225 | rc=1 退出 | 打印 `init --tools ... --client ...` 配置命令 → won't start |
| `brightspace-mcp-server` | 4,066 | rc=1 退出 | stderr 为空 → won't start |
| `@codemem/mcp` | 3,649 | rc=1 退出 | `Database schema is not initialized`（要先初始化本地 SQLite）→ won't start |
| `@benborla29/mcp-server-mysql` | 24,133 | 答了 `initialize`，等 `tools/list` 时 rc=1 退出 | `MySQL MCP Server` 1.0.0；裸跑或给假的 `MYSQL_*` 一样，stderr 为空 —— 多半需要能连上的 MySQL → needs credentials |
| `@lumeo_hq/openbooks-mcp` | 20,144 | 90 秒仍 timeout | npm 已把该包标为弃用（并入 `@lumeo_hq/openbooks`） |
| `@ankimcp/anki-mcp-server` | 2,731 | 90 秒仍 timeout | stderr 为空 |
| `@memberjunction/ai-mcp-server` | 1,757 | 90 秒仍 timeout | stderr 为空 |

九行改了判定（合计 117,635 周下载：`clean` +3 / 17,760，`won't start` +5 / 75,742，`needs_credentials` +1 / 24,133）。记录在 `data/timeout_reprobe11.json`。写回后账本剩 31 行 `timeout`（3.2%，85,285/周）、389 行未测（39.7%，7,789,611/周）。

## 更新 —— 第四轮：再跑 12 行（90 秒窗口：4 clean、3 won't start、1 needs credentials、4 仍 timeout）

第三轮写回后账本有 31 行 `timeout`。对其中尚未复跑过、下载量最高的 12 个 npm 包用同样的 90 秒握手窗口再跑一遍（6 路并行）；四个仍然沉默的用热缓存再跑了一次 60 秒。

| 包 | 周下载 | 90 秒结果 | 说明 |
|---|---:|---|---|
| `@procedures/mcp-dev-tools` | 1,674 | **clean**：154 个工具 | serverInfo `impl-mcp-dev` 1.0.0 |
| `mssql-mcp-node` | 820 | **clean**：11 个工具 | `mssql-mcp-node` 3.0.3，没有 SQL Server 连接也能列出工具 |
| `graphlit-mcp-server` | 799 | **clean**：71 个工具 | `Graphlit MCP Server` 1.0.0 |
| `@hashicorp/design-system-mcp` | 349 | **clean**：6 个工具 | serverInfo `helios-design-system-mcp` 0.2.3 |
| `@tirdad/mcp-server` | 762 | rc=0 退出 | stderr 空，在 `initialize` 之前 → won't start |
| `joplin-mcp-server` | 587 | npm 安装失败 | `notarget somamcp@^2.21.0`（ETARGET）→ won't start |
| `@xyd-js/mcp-server` | 271 | rc=2 退出 | 打印 CLI 用法（`--header`、`--tools`、`--read-only` …），需要传入 API 定义参数 → won't start |
| `@oraichain/mcp-server` | 136 | 启动即崩 | cosmjs `connectComet` 报 `TypeError: Cannot read properties of undefined (reading 'startsWith')`；README 要求 `RPC_URL`（及 `MISTRAL_API_KEY`）→ needs credentials |
| `jira-mcp-server` | 1,198 | 90 秒 + 60 秒热缓存复跑仍 timeout | stderr 空 |
| `mcp-server` | 392 | stdio 90 秒 + 60 秒均 timeout | 进程监听 `0.0.0.0:4333`，HTTP 上无需任何凭据即可答 `initialize` 且 `Access-Control-Allow-Origin: *`（transport medium：bind_all、no_auth、cors_wildcard）—— `findings/mcp-server.check.json` |
| `shadcn-mcp` | 381 | stdio 90 秒 + 60 秒均 timeout | 等待期间监听 `*:3176`（transport medium：bind_all）—— `findings/shadcn-mcp.check.json` |
| `zan-mcp-server` | 212 | 90 秒 + 60 秒均 timeout | stderr 空 |

八行改了判定（合计 5,262 周下载：`clean` +4 / 3,642，`won't start` +3 / 1,620，`needs_credentials` +1 / 136）。记录在 `data/timeout_reprobe12.json`。写回后账本剩 23 行 `timeout`（2.3%，79,887/周）、385 行未测（39.2%，7,785,969/周）。这两个开了 HTTP 端口的暂不计入 finding：stdio 探针没完成握手，transport 审计单独放在 `data/transport_surface.json`。

**更新（2026-12-26 19:45 UTC）—— 其中一个后来还是记成了 finding。** `mcp-server`（npm 0.0.9）没完成 stdio 握手，是因为它本来就不是 stdio server：`npx -y mcp-server` 是一个 Express 应用，开在 `0.0.0.0:4333`，无鉴权、`Access-Control-Allow-Origin: *`、不校验 Host。这跟 `@modelcontextprotocol/server-pdf`（finding，medium）是同一种形态，而它的 README（"Will run the server on port 4333"、"CORS enabled"）并没有提醒会监听所有网卡、也不要求任何凭据。于是把它从 `timeout` 改判为 **finding (medium)**，并向上游报告：[sandy-mount/mcp-server#4](https://github.com/sandy-mount/mcp-server/issues/4)。`shadcn-mcp` 保持 `timeout`：它开了 `*:3176`，但该端口对所有 JSON-RPC 路径一律 404，只记了 bind。`mcp-server` 与 `shadcn-mcp` 已加入 `data/transport_surface.json`（审计 server 17 → 19；按账本判定为 6 finding、8 by_design、4 clean、1 timeout）。账本现有 26 条 finding（16 medium）、22 行 `timeout`（2.2%，79,495/周）、384 行未测（39.1%，7,785,577/周）。
