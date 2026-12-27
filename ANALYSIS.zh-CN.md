# 980 个 MCP server、29 个问题、五种模式

English: [`ANALYSIS.md`](ANALYSIS.md)

**快照时间：2026-12-23。** 这是 20 轮探测后对当前 [`LEDGER.zh-CN.md`](LEDGER.zh-CN.md) 的模式归纳，
不是排行榜，也不是评分。下面每一行都对应仓库里的一个判定、一份原始 JSON-RPC 报文和一条复现命令。

## 现状

| 判定 | server 数 |
|---|---:|
| clean（已探测） | 539 |
| **finding — medium** | **18** |
| **finding — low** | **11** |
| not a finding（按设计） | 30 |
| 未测成（178 需凭据 · 182 起不来 · 22 超时） | 382 |
| 不存在的包行 | 1 |
| **总行数 / 真实 server 数** | **981 / 980** |

- 包按**真实周下载量**从 npm 和 PyPI 拉取（中位数 2,731；账本中有下载量数据的行合计 4,660 万/周；
  前 10 个包占了其中的 66%）。
- 29 个问题所在的包合计 **331 万周下载**；其中 `@modelcontextprotocol/server-pdf`（270 万/周）
  一个就占了 82%。
- 机器可读版本：[`data/ledger.csv`](data/ledger.csv)、[`data/ledger.json`](data/ledger.json)，
  运行 `python3 export_ledger.py` 可重新生成。

## 29 个问题按模式分类

| 模式 | 数量 | 严重级别 | 合计周下载 |
|---|---:|---|---:|
| 1. 未知工具没有返回协议错误，而是返回成功结果 | 13 | 13 个 medium | 53,545 |
| 2. 默认配置下的网络暴露 | 8 | 4 medium、4 low | 3,217,409 |
| 3. 工具描述为空 | 6 | 6 个 low（涉及 79 个工具） | 21,668 |
| 4. inputSchema 不合法 | 1 | 1 个 low（涉及 31 个工具） | 3,906 |
| 5. 被拒的 Origin 直接打崩 server（HTTP 模式） | 1 | 1 个 medium | 12,398 |

### 1. 未知工具返回正常结果 —— 13 个 server

MCP 规范 Tools 一章把**未知工具**归为协议错误（Protocol Errors）：对没有在 `tools/list` 里出现过的
名字调用 `tools/call`，server 应该返回 JSON-RPC `error`（规范示例用 `-32602`，`"Unknown tool: …"`），
而不是一个成功的 `result`。这 13 个 server 返回的却是
`{"jsonrpc":"2.0","id":…,"result":{"content":[{"type":"text","text":"…错误文字…"}]}}`，
**没有 `isError: true`**（其中一个把 `isError` 嵌在非标准的 `toolResult` 字段里）。客户端或 agent
看到的是"调用完成、没有报错"，唯一线索是藏在 content 文本里的一句英文。

| server | 周下载量 | 工具数 | 未知工具名返回什么 |
|---|---:|---:|---|
| `mysql-mcp-server`（PyPI） | 36,011 | 3 | 正常 result，`isError: false` |
| `@roychri/mcp-server-asana` | 5,926 | 41 | result 文本 `{"error":"Unknown tool…"}`，无 `isError`（已报 asana#69） |
| `@edgescaleai/cube-mcp` | 4,764 | 52 | 正常 result，文本 `Unknown tool: …` |
| `notebooklm-mcp` | 2,705 | 20 | result `{success:false,error:"Unknown tool: …"}`，无 `isError` |
| `terraform-mcp-server` | 1,382 | 10 | result 文本 `{"status":"error","error":"Unknown tool: …"}` |
| `bitrix24-tasks-mcp-server` | 1,225 | 49 | result 文本 `{"success":false,…}`，无 `isError` |
| `@aiondadotcom/mcp-ssh` | 470 | 7 | result 文本 `{"error":"Unknown tool: …"}` |
| `@popstas/planfix-mcp-server` | 296 | 22 | result 的 `structuredContent.error: "Handler not found for tool: …"` |
| `openapi-mcp-server` 2.1.0 | 260 | 2 | `{"content":[],"toolResult":{…,"isError":true}}`，错误嵌在非标准 `toolResult` 里 |
| `@noves/noves-mcp-server` | 239 | 9 | result 文本 `Error: Unknown tool: …` |
| `@push-based/angular-toolkit-mcp` | 93 | 14 | result 的 `content` 套了两层：外层 `isError: false`、内层 `isError: true`（`Tool not found: …`）—— 不是协议错误 |
| `sonos-ts-mcp` | 91 | 60 | result 文本 `Unknown tool: …`，无 `isError` |
| `omerta-mcp` 1.6.0 | 83 | 10 | result 文本 `{"error":"unknown_tool","name":…}` |

根因通常是 `default:` 分支把错误字符串格式化进了 tool result，而不是抛错（例如
`omerta-mcp/index.js:790`）。13 个的最小复现相同：发一个 `name` 为
`mcpsmelt_tool_that_does_not_exist` 的 `tools/call`，看返回里有没有 JSON-RPC `error` 对象。

这 13 个里有 4 个没有可用的公开源码仓库（bitrix24-tasks-mcp-server、`@edgescaleai/cube-mcp`
（仓库 404）、`@noves/noves-mcp-server`、`sonos-ts-mcp`），所以没有可提 issue 的上游——
证据保留在 `findings/<slug>.check.json`。

### 2. 默认配置下的网络暴露 —— 8 个 server

这一组的权重最大，因为它的覆盖面是 322 万周下载。

| server | 周下载量 | 默认行为 |
|---|---:|---|
| `@modelcontextprotocol/server-pdf` | 2,703,943 | npm bin 启动一个 **`0.0.0.0:3001`** 的 HTTP server，无鉴权、`Access-Control-Allow-Origin: *`；不带凭据就能 `initialize` / `tools/list` / `tools/call`。已上报，并附"默认只监听回环 + 对外需 token"的补丁：ext-apps#912 / PR #913。 |
| `@cnbcool/mcp-server` | 463,516 | README 写的 bin 是 stdio，但包内还有第二个 bin `cnb-mcp-streamable`（README 未提及）：Express 应用，绑 **`*:3000`**（全网卡），无入站凭据、无 Host/Origin 校验、无 CORS 头：任意网卡 `initialize` → 200、`tools/list` → 40 个工具，`tools/call` 转发到 CNB API（不带 token 时上游 401）。若环境里设了 `API_TOKEN`（README 的 stdio 配置要求设的变量），不带 `Authorization` 头的请求就会用**这个** token 转发上游 —— 用本地抓包监听实测确认。上游在 cnb.cool 不在 GitHub，尚未报告。 |
| `@larksuiteoapi/lark-mcp` | 20,812 | HTTP 模式（`-m streamable`）没有 Host/Origin 校验、没有入站凭据；只绑回环，但可被 DNS rebinding 利用。已报：lark-openapi-mcp#115。 |
| `nextcloud-mcp-server`（PyPI） | 14,337 | MCP 应用本身绑 `127.0.0.1:8000`，但 `run` 命令同时在 **`0.0.0.0:9090`** 开了一个无鉴权的 Prometheus metrics server（19 KB，含每个工具的调用次数）。 |
| `threejs-devtools-mcp` | 9,255 | stdio 模式启动的 devtools bridge 用 `httpServer.listen(port)`（不写 host → 绑所有网卡），无 Host/Origin 校验或 token。已报：threejs-devtools-mcp#11。 |
| `infy-mcp-playwright` | 121 | npm bin 根本不是 stdio MCP server：它跑一个 **`0.0.0.0:3000`** 的无鉴权 Express 应用，`POST /run-test` 会驱动真实浏览器。已报：Infy_mcp_playwright#2。 |
| `mcp-server`（npm，纯 HTTP） | 392 | `npx -y mcp-server` 起一个 **`0.0.0.0:4333`** 的 Express 应用：无鉴权、`Access-Control-Allow-Origin: *`、不校验 Host（外来 `Host` + `Origin` 照样应答）；无凭据 `initialize` 返回 200，`tools/list` → -32601。已报：sandy-mount/mcp-server#4。 |
| `outline-mcp-server` | 5,033 | 默认 HTTP，绑 `127.0.0.1:6060`；配置了 `OUTLINE_API_KEY` 后 `/mcp` 无入站凭据即答 `initialize`，并接受外来 `Host` + `Origin`（无 CORS 头，浏览器读不到回包）；不配 env key 时同一请求 → 500 `API key required`。尚未上报。 |

### 3. 工具描述为空 —— 6 个 server、79 个工具

调用 `server.tool(name, schema, handler)` 时没传 description，模型只能看到名字和参数 schema，
不知道这个工具该在什么时候、为什么调用。

| server | 周下载量 | 描述为空的工具数 |
|---|---:|---:|
| `@fanyangmeng/ghost-mcp` | 9,978 | 全部 42 个 |
| `@rsdoctor/mcp-server` | 6,406 | 15 个中的 1 个（`get_duplicate_packages`） |
| `simple-loki-mcp` | 3,034 | 全部 3 个 |
| `wikipedia-mcp` | 949 | 全部 2 个（已报：wikipedia-mcp#1） |
| `node-red-mcp-server` | 839 | 全部 20 个 |
| `@regle/mcp-server` | 462 | 全部 11 个 |

### 4. inputSchema 不合法 —— 1 个 server、31 个工具

`@lockon0927/playwright-mcp-with-chunk`（3,906/周）：全部 31 个工具返回的
`inputSchema.type` 都是 `null`，而规范要求 `"object"`。它是 playwright-mcp 的二次打包 fork。

### 5. 被拒的 Origin 打崩进程（HTTP 模式）—— 1 个 server

`@ivotoby/openapi-mcp-server` 1.18.0（12,398/周，配好 spec 后 2 个工具）：可选的 `--transport http`
模式监听 `127.0.0.1:3000`（回环、opt-in），`initialize` 无需入站凭据、不返回 CORS 头——但任何带
非回环 `Origin` 的请求（POST，或者只是一个 OPTIONS 预检）在返回 `403 Origin not allowed` 之后，
进程**因未捕获的 `ERR_HTTP_HEADERS_SENT` 退出**。`src/transport/StreamableHttpServerTransport.ts:312`
丢弃了 `this.validateOrigin(req, res)` 的返回值，处理函数继续走 `handlePostRequest()` / 405 分支，
第二次调用 `writeHead`。只带外来 `Host`（无 `Origin`）回 `200`；外来 `Host` + `Origin` 同样崩；
`GET /health` 对任何 Origin 都回 200。没有数据泄露，stdio 模式探针干净（需要 spec），但用户本机
任意网页一个跨源请求就能打死正在跑的 HTTP 模式 server。一行修复：
`if (!this.validateOrigin(req, res)) return`。已报：ivo-toby/mcp-openapi-server#117，证据
`findings/ivotoby-openapi-mcp-server.transport.txt`（9 行矩阵）与 `.guard.py`。

## 工具面的数字

`findings/` 里的 1,001 份探测记录中，**541 个 server 的 `tools/list` 返回了至少 1 个工具——合计
20,334 个工具**（[`data/tool_surface.json`](data/tool_surface.json)，可用 `python3 tool_surface.py`
重算；`check.json` 只存了工具的 `name` 与 `description`，schema 与注解维度的统计来自原始报文，见下一节）。

- 每个 server 的工具数中位数 **15**（p25 6、p75 37、p90 75、p99 311）；最多的是 **966**
  （`velaro-mcp-server`），其后是 725（`apick-mcp`）、620（`elevenlabs-mcp-server`）、584（`spacefast-mcp`）。
- **40 个 server（7.4%）声明了 100 个及以上工具，占全部 20,334 个工具中的 9,721 个（47.8%）**；
  另一端，129 个 server 只有 5 个或更少。
- 描述：**79 个为空（0.4%）**——正是上面模式 3 的那 6 个 server。非空描述长度中位数 **196 字符**
  （p25 82、p75 399）；1,789 个工具（8.8%）短于 40 字符，7,072 个（34.8%）短于 120 字符。
- 3 个 server 内部出现 12 个重名工具。

这意味着什么：`tools/list` 里的每一项，模型都得先读一遍才能选。900 个工具的工具面不一定错
（按 API 端点一比一生成工具的 server 可以理直气壮），但当一个 Agent 表现得"无视"某个 server 时，
这是第一个该看的数字；而重名工具会让模型不知道该选哪一个。

## server 声明了什么：协议、能力与工具提示

来自同一批 1,001 份原始报文里的 `initialize` 响应与完整 `tools/list`
（[`data/capability_surface.json`](data/capability_surface.json)，可用 `python3 capability_surface.py`
重算）：

- **协议版本**：544 个 server 回应了 `initialize` —— 506 个（93.0%）协商到 `2025-06-18`，
  36 个 `2024-11-05`，2 个 `2025-03-26`。
- **能力声明**：`tools` 544（100%）、`resources` 205（37.7%）、`prompts` 154（28.3%）、
  `logging` 48（8.8%）、`completions` 32（5.9%）、`extensions` 31（5.7%——`skills` 14、
  `ui` 14、`tasks` 6）、`experimental` 17（3.1%）。**289 个 server（53.1%）只声明 `tools`。**
- **工具注解（annotations）**：20,334 个工具里 **12,482 个（61.4%）至少带一个注解**，
  7,852 个（38.6%）一个都没有。按 server 算：541 个里 282 个（52.1%）至少注解 1 个工具，
  259 个（47.9%）一个都不注解；272 个（50.3%）至少在 1 个工具上标了 `readOnlyHint: true`，
  51 个（9.4%）在所有工具上都标了。
- **四项提示**：`readOnlyHint` 出现在 11,778 个工具上（57.9%；true 32.3%、false 25.6%），
  42.1% 缺失；`destructiveHint` 出现 10,430 个（51.3%；true 14.4%）；`idempotentHint`
  8,155 个（40.1%）；`openWorldHint` 10,264 个（50.5%）。非标准注解键共用了 105 次
  （`category` 79、`conditions` 6、`riskLevel` 3……）。
- **`inputSchema` 形态**：20,334 个工具全部带 schema；20,191 个（99.3%）`properties` 非空，
  143 个（0.7%）为空；31 个不是 `type: "object"`（即上面模式 4）；7,273 个（35.8%）设了
  `additionalProperties: false`。

这意味着什么：注解是自愿填的，缺了不算缺陷。但 `destructiveHint` 只覆盖一半工具，靠注解来决定
是否弹确认框的 agent 宿主，在另一半上是"盲的"；而"每个工具都标了 `readOnlyHint: true`" 的
server 只有 51 个，所以很难凭整个 server 推断"可以自动放行"。

### 按周下载量加权

下载量是「包」级的数字，所以这里问的是：每周的下载量流向了哪些 server
（[`data/annotation_weight.json`](data/annotation_weight.json)，`python3 annotation_weight.py`；
541 个里有 504 个有下载数字，合计 27,205,576/周；没有数字的 37 个里，14 个至少注解了 1 个工具、
23 个一个都没注）：

- 268 个 server 至少注解 1 个工具，占上述周下载量的 **89.3%**；236 个一个都不注，占 10.7%。
  周下载量中位数：注解的 6,185，不注解的 2,232。
- 至少在 1 个工具上标 `readOnlyHint: true`：258 个 server，占下载量 88.4%；所有工具都标：
  48 个 server，占 3.1%。
- 总量被一个 server 主导：`playwright-mcp`（13.6M/周，占 50.1%）。**把它去掉后：**21.5% 的下载量
  流向完全不注解的 server，76.7% 流向至少有一个 `readOnlyHint: true` 工具的 server，6.3% 流向
  所有工具都标只读的 server。
- 工具加权（假设一个 server 的下载量均匀摊到它的工具上）：**91.4%** 的权重落在带注解的工具上，
  **33.7%** 落在带 `readOnlyHint: true` 的工具上（去掉 `playwright-mcp` 为 84.8% / 38.1%）。
- 周下载量最大的完全不注解 server：`@cnbcool/mcp-server` 463,516（40 个工具）、
  `volcengine-kickart` 377,961（12）、`next-devtools-mcp` 257,099（4）、`agentation-mcp`
  146,500（9）、`launchdarkly-mcp` 128,874（30）。

### 名字和提示对得上吗？

把 `readOnlyHint` 与每个工具名的第一个动词交叉统计
（[`data/annotation_plausibility.json`](data/annotation_plausibility.json)，
`python3 annotation_plausibility.py`；纯启发式，没有调用任何工具）：

- 6,577 个标了 `readOnlyHint: true` 的工具里：3,116 个（47.4%）以读动词开头（`get`、`list`、
  `search`……），21 个（0.3%）以写动词开头（`create`、`set`、`apply`……），65 个（1.0%）以
  产出型动词开头（`generate`、`render`、`draw`……），3,375 个（51.3%）的名字开头根本不是
  可识别的英文动词。
- 21 个写动词开头的基本都能在描述里解释成非变更：`login-status` 只是显示登录状态，
  `merge_queue_info` 读取队列，`deployPlan` 是 dry-run，`apply_edits` 返回编辑后的文档，
  `alert_center_list` 列通知。写动词名字 + `readOnlyHint: true` 值得人去读一眼描述，
  本身不算缺陷。
- 反方向少得多：5,201 个标 `readOnlyHint: false` 的工具里只有 249 个（4.8%）是读动词名字。
  提示偏保守，不算错。
- 这个样本里没出现显式自相矛盾：6,577 个 `readOnlyHint: true` 工具里 **0 个同时标了
  `destructiveHint: true`**（4,798 个显式 false，1,779 个省略；而按规范 `destructiveHint`
  只在 `readOnlyHint` 为 false 时才有意义，省略不构成矛盾）。

这意味着什么：`readOnlyHint` 是 server 自述。声称只读的工具里有一半名字根本不是动词，
个别读起来像写操作的，恰恰是信任提示的宿主会默默放行的那批。名字和提示都是自述，
都不是检查。

### 输入参数 schema 到底说了什么

同样 541 个 server 的顶层 `inputSchema`（20,334 个工具；
[`data/schema_surface.json`](data/schema_surface.json)，`python3 schema_surface.py`；只看声明，
没有调用任何工具）：

- 20,303 个 schema 是 `type: object`，31 个根本没有 `type`。1,584 个工具（7.8%）不声明任何
  参数（另有 143 个连 `properties` 键都没有）。
- 81,041 个顶层参数：`string` 49,485、`boolean` 7,143、`number` 6,798、`integer` 5,131、
  `array` 4,732、`object` 3,581；2,639 个写成 `anyOf`/`oneOf`，869 个写成
  `["string","null"]`。7,507 个（9.3%）带 `default`，6,815 个（8.4%）带 `enum`。
- **13,201 个参数（16.3%）没有描述**，另有 7,896 个（9.7%）描述不足 20 个字符；也就是
  26.0% 的参数只能靠名字猜含义。
- `additionalProperties` 在 12,676 个 schema 上缺省（62.3%），只有 7,273 个（35.8%）写成
  `false`；328 个为 `true`，57 个是子 schema。缺省不等于 server 的校验接受多余字段，
  只是 schema 没说。
- `required` 在 4,816 个工具上缺省，513 个是空列表。3,745 个工具（占声明参数的 18,750 个
  工具中的 20.0%）声明了参数但全部可选，`{}` 就是合法调用。
- 经典的 schema bug 没有出现：没有任何工具把不在 `properties` 里的字段写进 `required`
  （15,005 个带非空 `required` 的工具里 0 个）。
- 最大的 schema 是单个工具干了太多事：`insert_sequence_step`（104 个参数，sequenzy__mcp）、
  `happywan_jobs_create`（80）、`create_property` / `update_property`（各 78）；142 个工具
  （0.7%）顶层参数超过 25 个。

为什么重要：schema 是模型选参数之前真正读到的契约。四分之一的参数除了键名没有说明，
近三分之二的 schema 没回答“能不能多传字段”。这些都不是安全判决——自由透传的 schema
可能是刻意设计——但它就是宿主在发调用前做检查时能拿到的东西。

### 一份 `tools/list` 报文有多大

同样 541 个 server 的保存回包（[`data/list_payload.json`](data/list_payload.json)，
`python3 list_payload.py`；按紧凑 JSON 统计 `tools` 数组字节数，只看声明面）：

- 每个 server 的 `tools` 数组中位 **18.9 KB**（p25 4.8 KB、p75 59.5 KB、p90 146.0 KB、
  最大 2.26 MB）。
- 143 个 server（26.4%）整份工具列表 ≤ 5 KB，207 个（38.3%）≤ 9.6 KB；另一端，82 个
  （15.2%）超过 100 KB，5 个超过 1 MB。
- 中位 server 声明 15 个工具（p25 6、p75 37、p90 75、最多 966）。
- 67,845 条非空参数描述里，中位长度 52 个字符（p25 30、p75 91）；25,914 条（38.2%）
  不超过 40 个字符。

为什么重要：工具定义每次请求都会随上下文发给模型，列表大小是宿主持续付出的成本。它也
给“恢复描述要多花多少”一个参照：给一个 server 补 ~9.6 KB 参数描述，会让本样本里 38%
的 server 的整份工具列表翻倍以上。报文字节数取决于 server 的 JSON 序列化与是否压缩空白；
这里量的是保存下来的回包，不是基准测试。

## 开了端口的 server：71 份传输面

有些 MCP server 不止跑 stdio：它们会顺带起 HTTP、SSE、WebSocket 或 metrics 监听。探针观察到开过端口的 71 个 server，它们的绑定地址与实际接受行为都记在 [`data/transport_surface.json`](data/transport_surface.json)（`python3 transport_surface.py`）。判定对照的是 server 自己说明的行为：写明 `--host 0.0.0.0` 的代理算 by_design；只绑回环却对陌生 `Host` 头正常应答的，算 finding。

- 71 个 server 开过端口：**finding 13、by_design 8、clean 41、needs_credentials 8、timeout 1**（`shadcn-mcp` 开了 `*:3176`，但该端口对 JSON-RPC 一律 404）。
- **71 个里有 52 个不要求任何入站凭据。** 十八个要求凭据：`firecrawl-mcp`、`@launchdarkly/mcp-server`（都只在回环，均 clean）、`mcp-teams`（stdio server，旁开的回环 WebSocket 桥要配对 token——不带 token 的 hello 会被以 `bad token` 关闭）与 `@aventurevc/mcp-server`（回环；要 API key 才能探到工具；外来 `Origin` → 403，是正面样例）与 `@upstash/context7-mcp`（显式 `--transport http` 时绑所有网卡并带 `Access-Control-Allow-Origin: *`，但不带凭据的请求一律 `401` + `WWW-Authenticate: Bearer`；这道门只查有没有——任意非空 Bearer 都能 `initialize` 与 `tools/list`（2 个工具），key 由 Context7 API 在取数据时校验）；`netsapiens-mcp`（显式 `MCP_TRANSPORT=http` 时绑 `0.0.0.0` 并带 `Access-Control-Allow-Origin: *`、无 Host/Origin 校验，但 `/mcp` 的任何方法没有有效 token 都回 `401`，假 Bearer 被拒 `Invalid access token`；只有 `/health` 与 OAuth 发现文档免鉴权）；`@azure/mcp` 4.0.0-beta.14（npm，185,061/周）也是显式 opt-in——`server start --transport http` 只绑 `127.0.0.1:5000` + `[::1]:5000`，不带 Microsoft Entra bearer token 的请求一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`（假 Bearer 同样 `401`；用标准 Kestrel 环境变量 `ASPNETCORE_URLS=http://0.0.0.0:5099` 改绑全网卡后，非回环调用仍 `401`；只有名字就写明危险的 `--dangerously-disable-http-incoming-auth` 能关掉鉴权，关掉后 `initialize` → `200`、`tools/list` → 70 个工具）；`outline-mcp-server` 以 env key 应答、无入站凭据；最后一个 `shadcn-mcp` 的端口从未回应过 MCP 请求，因此两边都没记。最新加入的 finding `@cnbcool/mcp-server` 0.6.7（npm，463,516/周）同样不要求入站凭据：第二个 bin `cnb-mcp-streamable` 绑 `*:3000`，应答 `initialize` 与 40 个工具，并把调用方自己的 bearer token（调用方没带时用服务端自己的 `API_TOKEN` 环境变量）转发给 CNB API。最新加入的 clean 样例 `@trycompai/mcp-server` 0.7.25（npm，625/周）在默认绑定下同样不要求凭据：`mcp-server serve` 只监听 `127.0.0.1:2718`（非回环连接被拒），无凭据即可 `initialize` 与 491 个工具；切到 `--host 0.0.0.0`（或回环上加 `--disable-static-auth`）后每个请求必须带 `apikey` 头（不带 → `401`），这只是查有没有，key 由 CompAi API 校验（假 key → `401 Invalid or expired API key`）。最新加入的 clean 样例 `postgres-mcp` 0.4.0（PyPI，166,631/周）在显式 `--transport streamable-http` 模式下同样不要求凭据：只绑 `127.0.0.1:8000`（非回环连接被拒），无凭据即可 `initialize` 与 `tools/list`（9 个工具），没有真 Postgres 时数据类工具只返回 `isError` 连接失败；外来 `Origin` → `403 Invalid Origin header`，重绑定 `Host` → `421 Invalid Host header`，响应不带 `Access-Control-Allow-Origin`，而且 `--streamable-http-host 0.0.0.0` 改绑全网卡后两项检查仍然生效（非回环 IP 带自己的 `Host` 直连 → `421`；要加名字只能用 `--allowed-hosts`）。 最新加入的 `freee-mcp` 0.43.0（npm，37,750/周）也要求凭据：它的部署 bin `freee-remote-mcp` 用 `PORT` 绑所有网卡，但每个 `/mcp` 请求都必须带用所配 `JWT_SECRET` 按 HS256 签名的 bearer JWT，否则 `401` + `WWW-Authenticate: Bearer resource_metadata=…`（非 HS256 的 token 得到 `500` 而非 `401`——freee/freee-mcp#559）。最新加入的 clean 样例 `backlog-mcp-server` 0.26.1（npm，18,172/周）在默认绑定下同样不要求凭据：`--transport http` 只监听 `127.0.0.1:3333`（非回环连接被拒），随便填 `BACKLOG_DOMAIN`/`BACKLOG_API_KEY` 即可 `initialize` 与 `tools/list`（69 个工具，0 条空描述），外来 `Origin` → `403 Invalid Origin: evil.example`，重绑定 `Host` → `403 Invalid Host: rebind.evil.example`（OPTIONS 预检同样 403），协议一侧正确（未知工具 `-32602`、坏 JSON `400 -32700`、工具失败 `isError:true`）。唯一的缺口是显式 `--http-host 0.0.0.0` 且不带 `--http-allowed-hosts` 时只打一条启动警告，随后外来 `Origin`、重绑定 `Host` 和非回环 IP 都回 `200`。最新加入的 clean 样例 `google-mcp-suite` 3.1.0（npm，28,299/周）在默认绑定下同样不要求凭据：它的 `google-mcp-host` bin 只监听 `127.0.0.1:3401`，另有一个独立的 setup 监听 `127.0.0.1:3402`（非回环连接被拒），`/healthz` 对回环对端回 `204`；`--host 0.0.0.0` 不带 token 直接拒绝启动（`a non-loopback --host requires --token or GOOGLE_MCP_HOST_TOKEN`），带了 token 则每个请求都要 `Authorization: Bearer`（否则 `401`）。没有 Google OAuth client 时走不到握手。最新加入的 `@scavio/mcp-server` 0.147.1（npm，9,950/周）在显式开启的 `TRANSPORT=http` 模式下也要求凭据：无 key → `401` + `WWW-Authenticate`，之后任何非空字符串（`x-api-key`、`Authorization: Bearer` 或查询串 `?api_key=`）都能通过 `initialize` 与 `tools/list`（5 个工具），key 在数据调用时由 Scavio API 校验；它绑 `*:3000`，不校验 Host/Origin，`/mcp` 也没有 `Access-Control-Allow-Origin`；以及 `mcp-atlassian` 0.25.0（PyPI，268,735/周）每个 `/mcp` 请求都要求按请求带 Atlassian 凭据头（`Authorization: Bearer|Token|Basic` 或 `X-Atlassian-*-Token`；不带 → 传输边界 `401`，除非设 `ALLOW_GLOBAL_CRED_FALLBACK=true`），假 Bearer 能过 `initialize` + `tools/list`（98 个工具），由 Atlassian 在第一次工具调用时校验；以及 `mcp-clickhouse` 0.10.0（PyPI，74,870/周）没有鉴权模式就起不来 HTTP（直接 exit 1 `ValueError: Authentication is required for HTTP/SSE transports...`），配了 `CLICKHOUSE_MCP_AUTH_TOKEN` 后每个 `/mcp` 请求都要 `Authorization: Bearer`（不带 → `401` + `WWW-Authenticate: Bearer`）；以及 `awslabs-aws-api-mcp-server` 1.6.2（PyPI，98,078/周）开了 HTTP 也不要求凭据：显式 `AWS_API_MCP_TRANSPORT=streamable-http` 不配 `AUTH_TYPE=no-auth|oauth` 就拒绝启动（exit 1），默认绑 `127.0.0.1`，`AUTH_TYPE=no-auth` 不带凭据即可 `initialize` + `tools/list`（2 个工具：`suggest_aws_commands`、`call_aws`），而 `AUTH_TYPE=oauth` 需要 `AUTH_ISSUER`/`AUTH_JWKS_URI` 与受众，无 token → `401` + `WWW-Authenticate: Bearer`，假 Bearer → `401 invalid_token`；以及最新的 `comfyui-mcp` 1.3.0（npm，69,312/周）在默认回环绑定下不要求凭据，绑非回环主机不配 token 直接拒绝启动（exit 1），配了 `--token`（或 `COMFYUI_MCP_HTTP_TOKEN`）后每个请求没有匹配的 Bearer / X-API-Key 一律 `401`；`@zereight/mcp-gitlab` 3.5.3（npm，271,298/周）带服务端 PAT 开 HTTP 时没配 `STREAMABLE_HTTP_AUTH_TOKEN`（或 `REMOTE_AUTHORIZATION=true` / `GITLAB_MCP_OAUTH=true`）直接拒绝启动，每个没有匹配 bearer 的 `/mcp` 请求一律 `401 Streamable HTTP authentication required`（错 bearer 也是）；其 `REMOTE_AUTHORIZATION` 模式不需要服务端凭据，缺 `Private-Token`/`JOB-TOKEN`/`Authorization` 头或 token 被 GitLab 拒绝一律 401（`GITLAB_ALLOW_UNAUTHENTICATED_TOOL_DISCOVERY=true` 是显式 opt-in，只放行裸 `initialize` + `tools/list`，`tools/call` 仍 401）。最新加入的 `@supabase/mcp-server-supabase` 0.23.0（npm，179,937/周）对每个路径的每个请求同样要 bearer（回环也一样，没有就 `401 missing bearer token`）：不带 `--http-token` 时这个 bearer 就是调用者自己的 Supabase PAT、按请求透传（假 PAT 也能过 `initialize` 与 37 个工具的 `tools/list`，因为目录在本地构建，数据调用才会被上游拒）；带 `--http-token` 时错 token 或直接给 PAT 都回 `401 invalid bearer token`，由服务端用自己的 PAT 调 API；绑非回环 `--bind-address` 不配 `--http-token` 直接拒绝启动（而 `--http-token` 不配服务端 PAT 也拒绝启动）；以及 `@drawio/mcp` 1.15.4（npm，截至 2026-12-26 的 npm 周为 78,082/周；GitHub `jgraph/drawio-mcp`，draw.io 官方 server），它的 MCP 传输仍只管 stdio，但显式开启的 live-editor 桥要求凭据：`/events`、`/reply`、`/activity`、`/state`、`/ping` 都要每次启动新生成的 48 位十六进制 `?token=`（常量时间比较，否则 `403`），而 `GET /` 只送一张不含 token 的静态页。 最新加入的 clean 样例 `excel-mcp-server` 2.6.1（PyPI，41,531/周；账本里它早已是 stdio `clean`，46 个工具）在默认绑定下同样不要求凭据：`excel-mcp-server streamable-http` 是显式 opt-in（默认 stdio；`sse` 被当作非法选项拒掉），只监听 `127.0.0.1:8017`（非回环 → 连接被拒），无凭据即可 `initialize` 与 `tools/list`（46 个工具），同时 SDK 的传输安全层拒重绑定 `Host`（421 Invalid Host header）、外来 `Origin`（403 Invalid Origin header，OPTIONS 同样）和 `text/plain` 请求体（400）；非回环 `--host`（凡不在 127.0.0.1 / localhost / ::1 内，含 127.0.0.2）不配 `EXCEL_MCP_AUTH_TOKEN` 也没加显式的 `--allow-unauthenticated` 就拒绝启动（exit 1），配了 `EXCEL_MCP_AUTH_TOKEN` 则每个请求都要常量时间比较的 Bearer（缺、错、Basic、GET、OPTIONS 一律 `401` + `WWW-Authenticate: Bearer`，回环与局域网一样）——此时 Host/Origin 守卫关闭，只靠这个仅走请求头的 bearer 把门；`--allow-unauthenticated` 绑 `0.0.0.0` 时局域网调用方无凭据、不查 Host/Origin 也能用，文档写明是给前面有代理的场景；任何响应都没有 `Access-Control-*` 头。最新加入的 `@notionhq/notion-mcp-server` 2.7.0（npm，last-week 393,046/周；Notion 官方 server，账本里 stdio 早已 `clean`，24 个工具）每个 `/mcp` 请求同样要凭据：显式 `--transport http` 默认绑 `127.0.0.1:3000`，不配 `--auth-token`/`AUTH_TOKEN` 就启动时随机生成 64 位十六进制 bearer（写进 `/tmp/.notion-mcp-auth-token-<pid>`，0600），不带 → `401`、带错 → `403`；SDK 的 Host/Origin 白名单只在 `--unsafe-disable-auth` 下打开；0 个 `Access-Control-*` 头。证据：`findings/excel-mcp-server.transport.txt`、`.guard.py`。
- 最新一行 `@notionhq/notion-mcp-server` 2.7.0（npm，last-week 2026-12-20..26 为 393,046/周；账本行记 416,373/周、24 个工具，按 stdio 判 `clean`）是「默认就要 bearer」的形态：Notion 官方 server 的 `--transport http` 是显式 opt-in（默认 stdio；`initialize` → `Notion API` 1.0.0，协议 2025-06-18，24 个工具，含 `API-get-user`、`API-post-search`、`API-patch-block-children`；stdin EOF 退出 0），默认绑 `127.0.0.1:3000`（`--port`、`--host`，端点 `/mcp`，另有免鉴权的 `GET /health` → 200 `{"status":"healthy","transport":"http","port":...}`），每个 `/mcp` 请求都要 `Authorization: Bearer`：不带 `--auth-token` / `AUTH_TOKEN` 时启动即生成随机 64 位十六进制 token（`randomBytes(32)`）写进 `/tmp/.notion-mcp-auth-token-<pid>`（权限 0600，SIGTERM 后文件仍留在 /tmp）；不带头 → `401` `-32001 Unauthorized: Missing bearer token`，带错 bearer → `403` `-32002 Forbidden: Invalid bearer token`，外来 Origin 的 `OPTIONS /mcp` 预检 → `401`，任何响应都没有 `Access-Control-*` 头。带对 bearer 后：`initialize` → 200 text/event-stream（serverInfo `Notion API` 1.0.0，协议 2025-06-18，能力 tools），签发 `mcp-session-id`，`notifications/initialized` → 202，`tools/list` → 24 个工具（0 条空描述），`tools/call API-post-search` 真的去调 api.notion.com（假 `NOTION_TOKEN` 以结果里的结构化 401 返回），无 session 的 `GET /mcp` → 400 `Invalid or missing session ID`，`POST /other` → 404。bearer 闸门开着时不查 `Host`/`Origin`：带合法 bearer 时 `Origin: https://evil.example` 与 `Host: rebind.evil` 照样 200，`/health` 对 `Host: rebind.evil` 也无凭据回 200——这里无害，因为每个 `/mcp` 请求都要 bearer、token 每次启动随机、且 0 个 `Access-Control-*` 头，网页既读不到也发不出（预检 → 401）。SDK 的 DNS 重绑定白名单（`enableDnsRebindingProtection`，`allowedHosts`/`allowedOrigins` 由绑定主机加端口生成）只在显式写明的 `--unsafe-disable-auth` 下才打开（会打 `WARNING: --unsafe-disable-auth disables bearer token authentication...` 与 `DNS rebinding protection: Enabled`）：此时 `Origin: https://evil.example` / `null` / `https://localhost:3631` / `http://localhost:9999` → `403 Invalid Origin header`，而 `http://localhost:3631`、`http://127.0.0.1:3631`、`http://[::1]:3631` 放行；`Host: rebind.evil`、`rebind.evil:3631`、`0.0.0.0:3631`、`LOCALHOST:3631` → `403 Invalid Host header`，而 `127.0.0.1`、`127.0.0.1:3631` 放行；带鉴权时 `--host 0.0.0.0` 依然无 bearer 回 `401`。`--transport bogus` → exit 1 `Unsupported transport: bogus. Use 'stdio' or 'http'.`；`--port abc` → `RangeError [ERR_SOCKET_BAD_PORT]` exit 1。记为 clean，未报上游。证据：`findings/notion-mcp-server.transport.txt`。
- 上一行 `@modelcontextprotocol/server-memory` 2.2.4（npm，last-week 207,507/周，取自 api.npmjs.org；账本行没有下载数字，1.x stdio 版早已 `clean`，9 个工具）是第三台同一 2.x SDK 形态的官方参考 server（同一 `@modelcontextprotocol/server` 2.6.0 + `@modelcontextprotocol/node` 2.1.3，2026-12-18 发布）：`--transport streamable-http` 是显式 opt-in（2.x 新增 `dist/http.js`，#576；stdio 仍是默认——stdio `initialize` 0.19 秒，`memory-server` 2.2.4，9 个工具，无监听；`--transport bogus` / 缺值 / `PORT=abc` 均退出 1），默认绑 `127.0.0.1:3001`（`HOST`/`PORT` env，端点 `/mcp`），`HOST=0.0.0.0 PORT=3630` 绑全网卡。每请求 stateless（无 `Mcp-Session-Id`；`GET`/`DELETE /mcp` → 405，`/other` → 404，`/mcp?x=1` 空 body → 400，`server/discover` → -32601）。SDK `localhostOriginValidation()` 只查 `Origin`：外来 `Origin` → 403 `Invalid Origin: evil.example`，`Origin: null` → 403 `Invalid Origin header: null`，localhost/127.0.0.1/`https://localhost`/`HTTP://LOCALHOST:99` → 200，无 `Origin` → 200，外来预检 → 403，回环 OPTIONS → 405 `Allow: POST`；不查 `Host`（单换 `Host: rebind.evil` 在回环与 0.0.0.0 上都 → 200），任何响应无 `Access-Control-*` 头。无任何入站凭据：`initialize` → `memory-server` 2.2.4、protocol 2025-06-18、caps tools + resources（subscribe），`tools/list` 9 个工具（`create_entities`、`create_relations`、`add_observations`、`delete_*`、`read_graph`、`search_nodes`、`open_nodes`），且不带任何请求头时写工具 `create_entities` 就把调用方的实体写进了 `MEMORY_FILE_PATH` 指向的 JSONL（`read_graph` 读回）——对本地知识图谱文件而言是设计使然；能到达放宽的 `0.0.0.0` 绑定的非浏览器客户端拿到同样权限，而任何浏览器 `Origin` 都会被拒。与 `mcp-server-time`、`server-filesystem` 2.6.0、`server-sequential-thinking` 2.2.2 同一 clean 形态，未报缺陷，账本判词仍 `clean`。证据：`findings/server-memory.transport.txt`。
- 上一行 `@modelcontextprotocol/server-sequential-thinking` 2.2.2（npm，账本行 243,866/周 / last-week 187,651/周；官方参考 sequential-thinking server；账本里它在 1.x stdio 上早已 `clean`，1 个工具）与上一行是同一 SDK 形态，因为 2.x 共用 `@modelcontextprotocol/server` + `@modelcontextprotocol/node`：`--transport streamable-http` 是显式 opt-in（2.x 的 `dist/http.js` 新增，#576；默认仍是 stdio，`--transport bogus` 退出码 1），默认绑 `127.0.0.1:3001`（`HOST`/`PORT` 环境变量，端点 `/mcp`；`/other` → 404）。`localhostOriginValidation()` 在回环与 `HOST=0.0.0.0:3631` 上都把外来或 `null` 的 `Origin` 403 掉（`Invalid Origin: evil.example`、`Invalid Origin header: null`，预检同样），localhost 系 `Origin`（`http://localhost:3000`、`http://127.0.0.1:3000`、`HTTP://LOCALHOST:99`）→ 200，不带 `Origin` → 200；不查 `Host`（单换 `Host: rebind.evil` → 200），任何响应都无 CORS 头。没有任何入站凭据：`initialize` → `sequential-thinking-server` 2.2.2，`tools/list` 1 个工具（`sequentialthinking`），`tools/call` 无需任何头即可应答；一个 `SequentialThinkingServer` 被进程内所有请求共享，所以新连接会看到 `thoughtHistoryLength` 为 2（只暴露分支名和长度，不暴露别的客户端的思考正文）。clean，未报缺陷。
- 上一行 `@modelcontextprotocol/server-filesystem` 2.6.0（npm，账本行 1,269,663/周 / last-week 1,199,112/周；官方参考文件系统 server；账本里它在 1.x stdio 版上是 `clean`，14 个工具）是「默认只绑回环、显式 opt-in HTTP」的参考形态：`--transport streamable-http`（2.x 新增，`dist/http.js`，#576；默认仍是 stdio，npm bin 不加这个参数从不监听）默认绑 `127.0.0.1:3001`（`HOST`/`PORT` 环境变量，端点 `/mcp`），不带命令行目录直接拒绝启动（`Streamable HTTP needs the allowed directories on the command line`）。`dist/http.js` 把 SDK 的 `createMcpHandler` 交给 `toNodeHandler(...)` 再包一层 `localhostOriginValidation()`：任何带外来或 `null` `Origin` 的请求 → `403` `{"code":-32000,"message":"Invalid Origin: evil.example"}`（预检也算），回环 `Origin` → `200`，不带 `Origin` → `200`。完全没有入站凭据：`initialize` → `secure-filesystem-server` 2.6.0，`tools/list` 18 个工具，`tools/call write_file` 无凭据就写出了文件、`read_text_file` 又读回来（`/etc/passwd` 被拒 `Access denied`）。没有 `Host` 检查（单换 `Host: rebind.evil` → `200`），但浏览器一定会带外来 `Origin` 并被拒，所以重绑定前提被堵上。`GET`/`DELETE /mcp` → `405`，`/other` → `404`，任何响应都没有 `Access-Control-*` 头（回环 `Origin` 的 OPTIONS → `405 Allow: POST`）。放宽到 `HOST=0.0.0.0:3631` 后 Origin 守卫仍把每个非 localhost `Origin` 403 掉，但不带 `Origin` 的非浏览器局域网客户端每个调用都拿 `200`（写工具也算）——默认只绑回环就是策略，与 `mcp-server-time` 同形。账本判词仍是 `clean`。证据：`findings/server-filesystem.transport.txt`。
- 上一行 `mcp-server-kubernetes` 4.2.5（npm，账本行 13,522/周 / last-week 14,671/周；GitHub `Flux159/mcp-server-kubernetes`，1,622 star；账本里 stdio 早已 `clean`，23 个工具）是「默认就硬的 opt-in」形态：HTTP 必须设 `ENABLE_UNSAFE_STREAMABLE_HTTP_TRANSPORT=1` 或 `ENABLE_UNSAFE_SSE_TRANSPORT=1` 才启动（npm bin 是 `dist/index.js`，否则走 stdio——`initialize` → `kubernetes` 4.2.5，协议 2025-03-26，23 个工具，不开端口）。默认绑 `localhost:3000`（`HOST` 默认 `localhost`、`PORT` 默认 3000），DNS 重绑定防护**默认开**（`DNS_REBINDING_PROTECTION !== 'false'`）：白名单是 `localhost`/`127.0.0.1`/`::1`（带端口与否都算），加上非全网卡绑定的 `HOST`，所以回环绑定与 `HOST=0.0.0.0` 上 `POST /mcp` 带 `Host: rebind.evil:3631` 都是 `403 Invalid Host header`（绑 0.0.0.0 时启动打一条 `NOTE:`，说只接受 localhost Host，直到用 `DNS_REBINDING_ALLOWED_HOST` 点名真实主机名——它会整张替换白名单：`Host: svc.internal` → 200，`svc.internal:3634` → 403，`localhost:3634` → 403）。`0.0.0.0` 上设 `DNS_REBINDING_PROTECTION=false` 才放行重绑定 Host（200），同时打印 `WARNING: ... exposes the MCP server to DNS rebinding attacks from any browser on the network`。入站鉴权是可选 token（`MCP_AUTH_TOKEN`，比对 `X-MCP-AUTH`，`timingSafeEqual`：缺 → `401`，错 → `403`，对 → 200；`/health` 与 `/ready` 不设防，分别回 `{'status':'ok'}` 与 ready + 时间戳）。任何响应都没有 CORS 头，express 默认的 `OPTIONS /mcp` 回 `200 Allow: POST,GET,HEAD,DELETE` 但不带 `Access-Control-Allow-*`，浏览器预检不放行。SSE 模式默认值相同（`GET /sse` → `event: endpoint` + session id；带 localhost Host 的 `POST /messages?sessionId=` → 202，流里回 23 个工具；`Host: rebind.evil` → `403 Invalid Host header`），有一个 SDK 细节记在证据里：SDK 1.32.0 只在 `handlePostMessage` 里校验 Host，所以带重绑定 Host 的 `GET /sse` 仍回 `200 text/event-stream` 并发出 session id——但发不出任何消息。判 clean，未报上游（SECURITY.md 要求走私密 advisory）。证据：`findings/mcp-server-kubernetes.transport.txt`。
- 上一行 `@antv/mcp-server-chart` 0.9.10（npm，账本行 36,900/周 / last-week 41,715/周；GitHub `antvis/mcp-server-chart`；账本原为 stdio `clean`「仅 stdio」，27 个工具）是「通配 CORS 且完全没有守卫」的形态，改判 **finding (low)**：`--transport streamable` 是显式 opt-in（默认 stdio；`--host` 默认 `localhost` → 回环，`--port` 默认 `1122`，端点 `/mcp`；README 第 104–131 行两种传输都写了），应用是一个普通 express server，`cors({origin: "*", exposedHeaders: ["Mcp-Session-Id"]})`，只有一个 `POST /mcp` 路由，每个请求新建无状态 transport。完全没有任何入站凭据（无 token 参数或环境变量、无 OAuth），`Access-Control-Allow-Origin: *` 直接挂在 200 响应上（外来 `Origin` 无凭据即可 `initialize`、`tools/list` 27 个工具、`tools/call generate_pie_chart` → 200 返回远程图表 URL），`https://evil.example` 的预检 → `204` 且 `Allow-Methods GET,HEAD,PUT,PATCH,POST,DELETE`，连回环绑定也没有 `Host`/`Origin` 守卫（`Host: rebind.evil:3631` → `200`）。`--host 0.0.0.0 --port 3632` 无告警绑全网卡，暴露相同；SSE 模式（`--transport sse`，`/sse` + `/messages`）没有 CORS 中间件，但对重绑定 `Host` + 外来 `Origin` 的 `GET /sse` 仍回 `200 text/event-stream`。不读写本地文件（工具只调外部渲染服务），故判 low，形态同 `duckduckgo-mcp-server` 0.8.0。上游已知：`antvis/mcp-server-chart#330`（2026-10-15，同样在 0.9.10 上），被 hustcc 以「符合预期的设计，先暂不处理」closed not_planned；未重复提 issue。证据：`findings/mcp-server-chart.transport.txt`。
- 上一行 `n8n-mcp` 2.109.0（npm，42,355/周；GitHub `czlonkowski/n8n-mcp`；账本里 stdio 早已 `clean`，7 个工具）是「默认要 token、通配 CORS」的形态：HTTP 模式只能靠 `MCP_MODE=http node dist/mcp/index.js` 启动（发布的 npm bin `n8n-mcp` 是 stdio 包装器，强制 `MCP_MODE=stdio`，从不监听）；一开就默认绑 `0.0.0.0:3000`（`HOST`/`PORT` 可改），但缺少非占位符 `AUTH_TOKEN` 时直接 exit 1 拒绝启动（文档里的占位符 token 也拒，6 位短 token 只警告）。`/mcp`、`/sse`、`/messages` 不带 Bearer 一律 `401` + `WWW-Authenticate: Bearer realm=n8n-mcp`，假 Bearer 回 `error=invalid_token`；带对 Bearer 才 `initialize` + `tools/list`（7 个工具，与 stdio 一致）。`GET /` 与 `GET /health` 免鉴权（名称/版本/端点表；状态/版本/uptime）。默认没有 Host/Origin 检查（`N8N_MCP_ALLOWED_HOSTS`/`N8N_MCP_ALLOWED_ORIGINS` 是显式 opt-in；设上后外来 Host/Origin → `403`），且每个响应（含 `401` 和 `204` 预检）都带 `Access-Control-Allow-Origin: *`——但没有 token 的网页只能读到 `/health`，门就是 token。账本判词仍是 `clean`。
- 上一行 `mcp-server-time` 2026.12.25（PyPI，128,768/周；MCP 官方 SDK 参考 server；账本里 stdio 早已 `clean`，3 个工具）是「默认只绑回环、自备 Origin 中间件」的形态：`--transport streamable-http` 是显式 opt-in（默认 stdio；`HOST`/`PORT` 环境变量，默认 `127.0.0.1` 与 `3001`，与 TypeScript 参考 server 相同），把 SDK 的 app 包进 `LocalhostOriginMiddleware`——不论 `HOST` 是什么，只要请求的 `Origin` 主机不是 `localhost`/`127.0.0.1`/`[::1]` 就回 `403 Invalid Origin header`（预检也算），回环绑定上 SDK 再叠加 `421` Host 白名单。`127.0.0.1:3001` 上：重绑定/外来/LAN `Host` → `421`，外来/`null`/`localhost.evil.example` 的 `Origin` → `403`，回环 `Origin` → `200`；无凭据即可 `initialize` + `tools/list`（3 个工具）+ `tools/call get_current_time`/`convert_time`/`get_time_ago`。放宽到 `HOST=0.0.0.0:3637` 时模块自己的 Origin 守卫仍在（所有非 localhost `Origin` → `403`，任何响应都不带 CORS 头），但 SDK 的 Host 检查关掉（docstring 自己写明）——单换 `Host` 得 `200`；浏览器仍被挡，非浏览器的局域网客户端不被挡。账本判词仍是 `clean`。
- 上一行 `office-word-mcp-server` 1.1.11（PyPI，10,584/周；GitHub `GongRzhe/Office-Word-MCP-Server`；账本里 stdio 早已 `clean`，54 个工具）是「HTTP 一开就默认绑全网卡」的形态，改判 **finding (low)**：`MCP_TRANSPORT=streamable-http`（或 `sse`）是环境变量 opt-in（打包的 README 未提及），但一开就默认绑 `0.0.0.0:8000`（`MCP_HOST` 默认 `0.0.0.0`、`MCP_PORT` 8000、`PORT` 可覆盖，`MCP_PATH` 默认 `/mcp`），完全没有任何入站鉴权选项（`initialize` + `tools/list` 54 个工具、0 条空描述；`tools/call get_document_info` 与 `list_available_documents` 无凭据即可应答），而且 FastMCP 4.2.11 的自动 Host/Origin 守卫**关闭**——`_resolve_host_origin_protection_for_run` 只对回环 host 返回 `"auto"`，其余返回 `False`，所以在 `0.0.0.0:3632` 上重绑定 `Host`、`Host: evil.example`、外来 `Origin`、`Origin: null` 与局域网 IP 都得到 `200 initialize`；`MCP_TRANSPORT=sse` 在 `0.0.0.0:3634` 把 `event: endpoint /messages/?session_id=...` 发给任意 `Host` + `Origin` 并接受 `POST`（`202`，initialize 在流上得到应答）。只有 `MCP_HOST=127.0.0.1` 时守卫才在（`Host: rebind.evil` → `421 Misdirected Request`，外来 `Origin`/`null`/预检 → `403 Forbidden Origin`，回环 `Origin` → 200）。任何响应都没有 `Access-Control-*` 头，`OPTIONS` 预检在 `0.0.0.0` 上 → 405（回环上 403），`text/plain` 请求体 → 400，所以普通跨站读拿不到回复（只有 DNS 重绑定前提）；在 `0.0.0.0` 上设 `FASTMCP_HTTP_HOST_ORIGIN_PROTECTION=true` 并配 `FASTMCP_HTTP_ALLOWED_HOSTS` 可把守卫打开。上游仓库已归档只读（2025-12-31 起），未提 issue；账本判词 clean → finding (low)。证据：`findings/office-word-mcp-server.transport.txt`。
- 上一行 `arxiv-mcp-server` 0.8.3（PyPI，12,801/周；账本里 stdio 早已 `clean`，19 个工具）是「配置即失败关闭」的形态：`TRANSPORT=http` 是显式 opt-in（默认 stdio；`HOST` 默认 `127.0.0.1`、`PORT` 8000），`_transport_security_settings()` 总是返回 `TransportSecuritySettings(enable_dns_rebinding_protection=True, ...)`，白名单由 `HOST` + 回环 + `ALLOWED_HOSTS`/`ALLOWED_ORIGINS` 组成。在 `127.0.0.1:3630` 与 `HOST=0.0.0.0:3631` 两种绑定上，重绑定 `Host` → `421 Invalid Host header`，外来 `Origin` 及其预检 → `403 Invalid Origin header`，任何响应都不带 `Access-Control-Allow-Origin`；而 `initialize`、`tools/list`（19 个工具）与 `tools/call list_papers` 不要求任何凭据。唯一不设防的路由是 `GET /healthz`（任意 Host/Origin 都得 200 `ok`；它在 session manager 之外）。`HOST=0.0.0.0` 时白名单里没有机器的局域网名，远程访问要自己配 `ALLOWED_HOSTS`——是失败关闭，不是敞开。
- 上一行 `duckduckgo-mcp-server` 0.8.0（PyPI，22,742/周；GitHub `nickclyde/duckduckgo-mcp-server`；账本原为 stdio `clean`，3 个工具）是「SDK 守卫加通配 CORS」的形态，改判 **finding (low)**：HTTP 需显式开启（`--transport sse` / `streamable-http`，默认 `127.0.0.1:8000`），回环绑定下 MCP 2.4.1 SDK 的守卫有效（`Host: rebind.evil` → `421`，`Origin: http://evil.example` → `403`），但所有响应（含那个 `403`）都带 `Access-Control-Allow-Origin: *`；README 自己给的 `--host 0.0.0.0` 示例（第 117 行）启动无告警，守卫关闭（重绑定 `Host` → `200`、外来 `Origin` → `200` + ACAO `*`），外来预检放行，且没有任何入站鉴权，任意网页都能跨站驱动 `search` / `fetch_content` / `expand_link`（0.0.0.0 含回环）；`/sse` 对任意 `Host`/`Origin` 发 `event: endpoint` 与 session id，`/health` 在任何绑定下都不看 `Host`/`Origin`。上游已有报告：`nickclyde/duckduckgo-mcp-server#89`（open，第三方 2026-12-24；我方 2026-12-25 评论补 2.4.1 回环/0.0.0.0 表）。证据：`findings/duckduckgo-mcp-server.transport.txt`、`.guard.py`（36/36 PASS）。
- 最新一行 `astro-airflow-mcp` 0.9.2（PyPI，12,895/周；账本里 stdio 早已 `clean`，34 个工具）是「FastMCP 3.x 默认守卫 + 本身没有入站鉴权」的形态：`--transport http` 是显式 opt-in（真正的默认是 stdio——不传参数实测走 stdio、不开端口；README 第 166 行说默认 HTTP 已过时），默认绑 `localhost:8000`（`127.0.0.1` 与 `[::1]`；`--host` 默认 `localhost`，`MCP_HOST`/`MCP_PORT`），在这个回环绑定上 FastMCP 3.4.17 的自动 Host/Origin 守卫对重绑定 `Host` 回 `421`、对外来 `Origin` 及其预检回 `403`（无 CORS；裸 OPTIONS 405）。`--host 0.0.0.0` 会无警告绑全网卡且不构建守卫（重绑定 `Host`、外来 `Origin` → 200），而它根本没有入站鉴权开关（`--auth-token`/`--username`/`--password` 是出站 Airflow API 凭据；`AF_READ_ONLY=true` 只在调用时拦写工具），34 个工具无凭据全可用——其中 7 个写工具（`trigger_dag`、`trigger_dag_and_wait`、`delete_dag_run`、`clear_dag_run`、`clear_task_instances`、`pause_dag`、`unpause_dag`）；无凭据 `tools/call get_airflow_version` 已到达 Airflow 适配器。记 clean、未报；与 `analytics-mcp`、`mcp-server-motherduck`、`lean-lsp-mcp` 同形。证据：`findings/astro-airflow-mcp.transport.txt`、`findings/astro-airflow-mcp.guard.py`。
- 上一行 `lean-lsp-mcp` 0.33.0（PyPI，14,125/周；GitHub `oOo0oOo/lean-lsp-mcp`；serverInfo `Lean LSP`；账本里 stdio 早已 `clean`）是「SDK 守卫跟着绑定走、另配可选 bearer」的形态：`--transport streamable-http`/`sse` 是显式 opt-in，缺 `LEAN_PROJECT_PATH` 直接 exit 3 不开端口；默认 `127.0.0.1:8000` 上 MCP 2.2.0 SDK 自动启用 DNS 重绑定防护（重绑定 `Host` → 421，外来 `Origin` → 403，外来预检 → 403，无 `Access-Control-*`，回环上无凭据 `tools/list` 22 个工具）。`--host 0.0.0.0` 关掉守卫（重绑定 `Host` → 200，外来 `Origin` → 200，预检 405），不打任何警告，`tools/list`（22 个工具：`lean_build`、`lean_run_code`、`lean_multi_attempt`、`lean_verify`、`lean_local_search`……）和 `tools/call` 都不需要凭据——无凭据调用 `lean_local_search` 拿到了项目里的命中结果，而 README 写明 build/analysis 工具会执行 Lean 代码、有主机 I/O 副作用。设 `LEAN_LSP_MCP_TOKEN` 后每个请求都要 bearer（没有、错、空 → 401 + `WWW-Authenticate`，OPTIONS/GET 也一样；正确 bearer → 200 + 22 个工具，非回环仍不校验 Host/Origin）。记 clean、未报；与 `analytics-mcp`、`mcp-server-motherduck` 同形。证据：`findings/lean-lsp-mcp.transport.txt`、`findings/lean-lsp-mcp.guard.py`。
- 上一行 `notebooklm-mcp-cli` 0.21.3（PyPI，22,932/周；serverInfo 是 `gemini-notebook-mcp`，不是 npm 上的 `notebooklm-mcp`；账本里 stdio 早已 `clean`，55 个工具）是「拒绝绑定非回环」的形态：默认 stdio，`--transport http`/`sse` 显式 opt-in，只绑 `127.0.0.1`，由 FastMCP 4.2.11 的 `Host`/`Origin` 守卫把守（重绑定 `Host` → 421，外来 `Origin` → 403，外来预检 → 403，无 `Access-Control-*` 头）。显式 `--host 0.0.0.0` 直接 exit 1：`SECURITY ERROR: Refusing to bind to non-loopback address '0.0.0.0'. There is no built-in authentication — binding externally exposes your Google cookies to anyone on the network. To override, set: NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1`，不开任何端口。设了这个环境变量后启动会先打 `UserWarning: SECURITY WARNING: ... There is no built-in authentication`，FastMCP 的守卫同时关掉（重绑定 `Host` → 200，外来 `Origin` → 200，预检 → 405），无凭据即可 `initialize` 与 `tools/list`（55 个工具，含 `save_auth_tokens`）；它的鉴权就是运行机上存着的 Google 会话（`nlm login` / `NOTEBOOKLM_COOKIES`），没有会话时 `tools/call notebook_list` 返回应用层文本 `No authentication found`，且 `isError:false`。判 clean，未上报——默认是默认拒绝，覆盖开关有醒目警告。证据：`findings/notebooklm-mcp-cli.transport.txt`、`findings/notebooklm-mcp-cli.guard.py`。
- 上一行 `analytics-mcp` 1.1.1（PyPI，33,252/周；Google 官方的 Google Analytics MCP Server；账本里 stdio 早已 `clean`，10 个工具）是「SDK 守卫跟着绑定走」的形态：`--transport http` 显式 opt-in，`--host` 默认 `127.0.0.1`（端口 8000），MCP 2.x SDK 在回环上自动启用 DNS 重绑定防护（重绑定 `Host` → 421，外来 `Origin` → 403，外来预检 → 403）。显式传 `--host 0.0.0.0` 就把这道守卫关掉（重绑定 `Host` → 200，外来 `Origin` → 200，没有 `Access-Control-*` 头，非回环 IP 也能连），`initialize` 与 `tools/list`（10 个工具）无凭据即可应答——但每个 `tools/call` 没有 `Authorization: Bearer` 直接拒绝（`Missing OAuth access token`），任意 bearer 都会转发给 Google；多租户路径 `--oauth` 不配 `GOOGLE_OAUTH_CLIENT_ID`/`SECRET` 直接拒绝启动。判 clean，未报上游。证据：`findings/analytics-mcp.transport.txt`、`.guard.py`。
- 上一行 `freecad-mcp` 0.1.35（PyPI，23,126/周；账本里早已是 stdio `clean`）在显式 opt-in 的 `--transport streamable-http` 模式下守卫全在：默认只监听 `127.0.0.1:3581`（`sse` 模式 `127.0.0.1:3584`），回环上不需要凭据即可 `initialize` 与 `tools/list`（23 个工具，含 `execute_code`），重绑定 `Host` → `421 Invalid Host header`、外来 `Origin` → `403 Invalid Origin header`（同源 `http://127.0.0.1:3581` → 200）。`--listen-host 0.0.0.0` 不带 token 启动即退出 2（`Refusing to listen on non-loopback address '0.0.0.0' without a token`），不开任何端口；带 `--listen-token demo` 则绑 `0.0.0.0:3582`，无或错 bearer → `401` + `WWW-Authenticate: Bearer`，且 LAN IP 的 `Host` 仍是 `421`，直到 `--allowed-host <ip>:<port>` 点名（之后带 bearer 的 `Host` 与 `Origin http://<ip>:<port>` 通过，外来 `Origin` → 403）。`0.0.0.0` 加 `--allow-insecure-remote` 会打 WARNING 后无 token 启动，但 LAN `Host` 依旧 421。无 `Access-Control-Allow-Origin`。判 clean，未报上游。证据：`findings/freecad-mcp.transport.txt`、`.guard.py`。
- 最新一行 `mcp-server-appwrite` 3.2.3（PyPI，49,725/周）的 HTTP 也是显式 opt-in（`--transport http`，默认 stdio）：`--host` 默认 `0.0.0.0`（`--port` 默认 8000），启动日志 `Appwrite MCP ready on 0.0.0.0:3580` 没有任何警告，`Host` 与 `Origin` 都不校验（重绑定 `Host` → 同样 401，外来 `Origin` 的预检 → 204 + `Access-Control-Allow-Origin: *`），但所有路径在没有真实 Appwrite OAuth bearer 时一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`（RFC 9728 文档与授权服务器文档可匿名 200），每个响应（含 401 与预检）都带通配 `Access-Control-Allow-Origin: *`；没有 token 选项，工具未枚举。记为 clean，未报上游；小瑕疵：RFC 9728 的 `resource` 写死 `http://localhost:8000/mcp`，换 `--port` 也不变。证据：`findings/mcp-server-appwrite.transport.txt`、`.guard.py`。
- 最新加入的 finding 是 `opensearch-mcp-server-py` 0.12.0（PyPI，22,442/周；GitHub `opensearch-project/opensearch-mcp-server-py`），判 **finding (low)**：需显式开启的 `--transport stream` 默认绑 `127.0.0.1:9900`，但两种绑定都既无入站鉴权也不校验 `Host`/`Origin`——`Host: rebind.evil:3520` → 200、`Origin: http://evil.example` → 200、两项同带 → 200，`GET /sse` 对任意 Host/Origin 回 `event: endpoint` 的 session id（SDK 守卫没接上）；`--host 0.0.0.0`（帮助文案：`expose on all interfaces`）启动无告警，局域网 IP 直接拿到 initialize + 9 个工具 + `tools/call`（`/health` 开放，工具里有 `GenericOpenSearchApiTool`）；无 `Access-Control-*` 头且 `text/plain` → 400，普通跨站读拿不到回复。已报 opensearch-project/opensearch-mcp-server-py#384；账本判词 clean → finding (low)。证据：`findings/opensearch-mcp-server.transport.txt`、`.guard.py`。
- 最新一行 `workspace-mcp` 2.11.2（PyPI，39,115/周；账本里它早已是 stdio `clean`，118 个工具）两种 HTTP 形态都守卫先行：`--transport streamable-http` 是显式 opt-in，没有 MCP 级鉴权的旧通道默认只绑 `127.0.0.1:3530`（`WORKSPACE_MCP_HOST` 可覆盖；非回环 → 连接被拒）——在这个绑定上 FastMCP 4.2.11 的守卫把重绑定 `Host` 回 `421 Misdirected Request`，server 自带的中间件把外来 `Origin`、`Origin: null`、同源的重绑定 `Host`+`Origin` 以及外来预检一律回 `403 Origin not allowed`（只有回环来源放行；`tools/list` → 118 个工具、0 条空描述；没配 Google client 时 `tools/call` 报 `OAuth client credentials not found`）。`WORKSPACE_MCP_HOST=0.0.0.0` 仍把所有外来/null/局域网 IP 的 `Origin` 回 403，Host 校验默认关闭，除非用 `WORKSPACE_MCP_ALLOWED_HOSTS` 点名（其余 → `403 Host not allowed`；通配符启动即被拒）；OAuth 2.1（`MCP_ENABLE_OAUTH21=true` + `GOOGLE_OAUTH_CLIENT_ID`/`SECRET`，缺 client id 直接 exit 1）按设计绑所有网卡，但每个 `/mcp` 请求都要通过 `401` + `WWW-Authenticate: Bearer`。全程 0 个 `Access-Control-*` 头；唯一的小毛病是「默认绑 127.0.0.1」那条启动提示只在 TTY 打印，服务日志里看不到。证据：`findings/workspace-mcp.transport.txt`、`.guard.py`。
- 最新一行 `unifi-network-mcp` 0.64.1（PyPI，20,170/周；账本里它早已是 stdio `clean`，setup 模式 1 个工具）两种 HTTP 形态都保留 SDK 守卫：HTTP 是显式 opt-in（`UNIFI_MCP_HTTP_ENABLED=true`；stdio 仍是主通道，需 `UNIFI_MCP_STDIO_ENABLED=false` 才保住 HTTP 通道），默认绑 `127.0.0.1:3000`（`UNIFI_MCP_HOST`/`UNIFI_MCP_PORT`；非回环 → 连接被拒）。回环绑定上重绑定 `Host` → `421 Invalid Host header`，外来/`null` Origin 与同源重绑定配对 → `403 Invalid Origin header`，外来 Origin 的预检 → 403；SDK `TransportSecuritySettings` 显式构造（allowed_hosts 默认 `localhost,127.0.0.1`，DNS 重绑定防护默认开）。`UNIFI_MCP_HOST=0.0.0.0` 下守卫照旧：局域网 IP 的真实 Host 与重绑定 Host → 421，直到 `UNIFI_MCP_ALLOWED_HOSTS` 点名该 IP（之后局域网直连 → 200）；Origin 白名单仍只认回环，局域网 IP Origin 与外来 Origin 照样 403。可选 bearer（`UNIFI_MCP_HTTP_AUTH_TOKEN`）fail-closed：至少 32 个可打印 ASCII，过短/空值拒绝启动，缺/错 → 401，设了 token 也不解除 Host/Origin 闸门。全程 0 个 `Access-Control-*` 头；无控制器凭据时跑 setup 模式，只列 1 个元工具（`unifi_setup_status`）。记为 clean，未报上游。证据：`findings/unifi-network-mcp.transport.txt`、`.guard.py`。
- 最新加入的 `obsidian-mcp-server` 3.1.5（npm，9,289/周，基于 `@cyanheads/mcp-ts-core` 0.8.18）在显式开启的 `MCP_TRANSPORT_TYPE=http` 模式下不要求入站凭据（`MCP_AUTH_MODE` 未设时默认为 none；账本判词仍是 `needs_credentials`，因为默认 stdio 缺 `OBSIDIAN_API_KEY` 时 exit 1）：探针里只绑 `127.0.0.1:3404`（`MCP_HTTP_HOST` 默认 `127.0.0.1`、`MCP_HTTP_PORT` 默认 3010；非回环 → 连接被拒），无任何 `Authorization` 头即可 `initialize` 并 `tools/list`（12 个工具，0 空描述；命令面板那一对要 `OBSIDIAN_ENABLE_COMMANDS=true` 才出现，共 14 个）。外来 `Origin` → `403 Invalid origin. DNS rebinding protection.`（回环 Origin 放行；绑 `MCP_HTTP_HOST=0.0.0.0` 后仍生效），但不校验 `Host` 头（无 Origin 的重绑 Host → `200`），默认的通配 `Access-Control-Allow-Origin: *` 连 403 响应都带着，且 `MCP_HTTP_HOST=0.0.0.0` 加鉴权关闭只会打印 `Authentication is disabled; MCP endpoint is unprotected`；`MCP_AUTH_MODE=jwt` 不配 `MCP_AUTH_SECRET_KEY` 直接拒绝启动（exit 1），`MCP_ALLOWED_ORIGINS='*'` 会带警告关掉 Origin 守卫。证据：`findings/obsidian-mcp-server.transport.txt`、`.guard.py`。
- 最新加入的 `nx-mcp` 0.25.5（npm，137,472/周，Nx 官方 MCP server）两种传输都是 `clean`：`--transport http` 是显式 opt-in，默认只绑 `127.0.0.1:3405` 与 `[::1]:3405`（非回环 → 连接被拒），自带中间件只放行回环名的 `Host` 与 `Origin`（重绑定 `Host` → `403 Invalid Host`，外来 `Origin` 或 `Origin: null` → `403 Invalid Origin`；外来 Origin 的 `OPTIONS` → 403）。任何响应都不带 CORS 头（200、403、OPTIONS 上 `Access-Control-Allow-Origin` 命中 0 次）。`--host 0.0.0.0` 绑所有网卡并在启动时警告无鉴权，同时去掉 `Host` 校验（bundle 对 `0.0.0.0`/`::` 把 `allowedHostnames` 设为 undefined；重绑定 Host → `200`，无 Origin 的局域网 IP → `200`），但 `Origin` 白名单仍只放行回环（局域网 IP 的 `Origin` → `403`）；`--host <局域网IP>` 时两份白名单都变成回环加该 IP。没有任何凭据选项。没有 Nx 工作区时 `tools/list` 只回 1 个工具（`nx_docs`），`--no-minimal` 时 2 个。证据：`findings/nx-mcp.transport.txt`、`.guard.py`。
- 最新一行 `@supabase/mcp-server-supabase` 0.23.0（npm，179,937/周；GitHub `supabase/mcp`；账本里它早已是 stdio `clean`，0.22.0/0.23.0 报 28 个工具）是「本地开发服务器」的形态：HTTP 靠 `--http` 显式开（`--port` 默认 3111，`--bind-address` 默认 `127.0.0.1`；这几个参数写在 CONTRIBUTING.md 与 `docs/decisions/0004-http-entry-is-a-local-server.md` 里），`--http` 配 `--project-ref` 或 `--read-only` 直接 exit 1（这两项改放 URL：`/mcp?project_ref=...&read_only=true`；`read_only=bogus` → 400），绑非回环 `--bind-address` 不配 `--http-token` 也 exit 1（`A non-loopback --bind-address requires --http-token.`）。每个路径的每个请求（回环也一样）都要 `Authorization: Bearer`：没有就 `401 missing bearer token`（POST、GET、OPTIONS 一样）。不带 `--http-token` 时这个 bearer 被当作调用者自己的 Supabase PAT 透传给上游（无状态，不发 `mcp-session-id`；假 PAT 也能过 `initialize`——supabase 0.23.0，协议 2025-06-18——与 `tools/list` 的 37 个工具、0 个空描述，因为工具目录在本地构建）；带 `--http-token s3cret` 加 `SUPABASE_ACCESS_TOKEN` 时错 token 或直接给 PAT → `401 invalid bearer token`，由服务端用自己的 PAT 调 API。之前先跑 `hostHeaderValidationResponse`：`Host: evil.example:3470` → `403 Invalid Host: evil.example`（带不带 bearer 都一样），`localhost`、`127.0.0.1`、`[::1]` 与 `--allowed-host` 里的名字放行；`--bind-address 0.0.0.0` 时局域网 IP 的真实 `Host` 先吃 `403 Invalid Host`，直到 `--allowed-host <lan-ip>` 点名——写成带端口的 `--allowed-host <lan-ip>:3472` 永远匹配不上，因为只比主机名。不校验 `Origin`（带 bearer 时 `Origin: http://evil.example` 或 `null` 照样 200），但每个请求都要 bearer 且 0 个 `Access-Control-*` 头（OPTIONS → 401），浏览器页面发不出带凭据的跨源请求；GET/DELETE → 405；任何路径（`POST /foo`）背后都是同一道 Host + bearer 门。记为 clean，未报上游。证据：`findings/supabase-mcp-server.transport.txt`、`.guard.py`。
- `mcp-grafana` 2.10.0（PyPI，190,978/周；账本里 stdio 不配 Grafana URL 也判 clean；wheel 里是一个 Go 二进制）是「守卫先行」的形态：`-transport streamable-http` 是显式 opt-in，`-address` 默认就是 `localhost:8000`，所以 HTTP 默认只绑回环（探针里 `127.0.0.1:3415`；非回环 IP 连接被拒）。起作用的是它自带中间件的两个默认值：`-allowed-origins` 默认为空，**任何**带 `Origin` 头的请求都拒（`http://evil.example`、`null` 连 `http://localhost:3000` 都是 `403 forbidden: origin not allowed`）；`-allowed-hosts` 默认是 `-address` 的回环变体，所以重绑定 `Host` → `403 forbidden: host not allowed`。回环且不带 token 时 `initialize` 与 `tools/list` 直接 200（89 个工具，0 空描述；未知工具 → JSON-RPC `-32602`），启动只打一条 WARN：绑在回环、未配调用方鉴权。`-address 0.0.0.0:3416` 会绑全网卡，但日志打 ERROR 级 `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a startup error in a future release`，且默认只放行回环名的 Host 白名单会把局域网客户端的真实 `Host` 回 403（伪造 `Host: localhost:3416` → 200；任何 Origin → 403）。`-server-auth-token s3cret` 之后每个 `/mcp` 请求都要 `Authorization: Bearer`（缺或错 → `401` + `WWW-Authenticate: Bearer`；`/healthz` 不带 token 仍 200）；用 `-allowed-hosts` 加上局域网 IP 后同一道 token 门在那边生效（无 token → 401，带 token → 200，带 token + 外来 Origin → 403，带 token + 重绑定 Host → 403）。任何模式都没有 `Access-Control-*` 响应头；`OPTIONS /mcp` → `405`，`Allow: POST`。判 clean，未报上游。证据：`findings/mcp-grafana.transport.txt`、`.guard.py`。
- 最新一行 `mcp-clickhouse` 0.10.0（PyPI，74,870/周；账本里 stdio 不配 ClickHouse 凭据也判 clean，3 个工具）是「不开鉴权就不启动」的形态：`CLICKHOUSE_MCP_SERVER_TRANSPORT=http` 是显式 opt-in（默认 stdio），而且不配鉴权模式根本起不来 HTTP——没有 `CLICKHOUSE_MCP_AUTH_TOKEN`、没有 `FASTMCP_SERVER_AUTH`、也没设 `CLICKHOUSE_MCP_AUTH_DISABLED=true` → exit 1 `ValueError: Authentication is required for HTTP/SSE transports. Configure exactly one of: ...`。绑定默认 `127.0.0.1`（`CLICKHOUSE_MCP_BIND_PORT` 默认 8000，非回环 IP 连接被拒）；`CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` 在没配 `CLICKHOUSE_MCP_ALLOWED_HOSTS` 时直接拒绝启动（`ValueError: CLICKHOUSE_MCP_ALLOWED_HOSTS must contain the public host name or address when CLICKHOUSE_MCP_BIND_HOST is a wildcard address`）。配 `CLICKHOUSE_MCP_AUTH_TOKEN=s3cret` 后：无 token → `401` + `WWW-Authenticate: Bearer`，错 token → `401 invalid_token`，对 token → `200` SSE `initialize`（mcp-clickhouse 0.10.0，协议 2025-06-18）+ `tools/list` 3 个工具（`list_databases`、`list_tables`、`run_query`；0 条空描述；未知工具 → JSON-RPC 错误对象 `isError: true`）。它自带的 `DNSRebindingProtectionMiddleware` 挂在每个 HTTP/SSE 应用上且默认开启：重绑定 `Host` → `421 Invalid Host header`，`CLICKHOUSE_MCP_ALLOWED_ORIGINS` 为空（默认）时任何带 `Origin` 的请求 → `403 Invalid Origin header`——`http://evil.example`、`null`、`http://localhost:3000` 一样拒，带不带合法 token 都一样；`GET /health` 不受守卫（没配数据库时回 `503 ERROR. ClickHouse connection failed.`）。`CLICKHOUSE_MCP_AUTH_DISABLED=true` 会打 `WARNING: MCP SERVER AUTHENTICATION IS DISABLED ... DO NOT expose to networks.`，回环上无 token 可 `initialize`，但守卫照旧。任何响应都不带 `Access-Control-*` 头；外来 Origin 的 `OPTIONS /mcp` → `403`。证据：`findings/mcp-clickhouse.transport.txt`、`.guard.py`。
- 最新一行 `awslabs-aws-api-mcp-server` 1.6.2（PyPI，98,078/周；账本 stdio 判 `clean`，2 个工具）默认配置算干净，但带一个低危配置缺陷，已报 **awslabs/mcp#5417**。`AWS_API_MCP_TRANSPORT=streamable-http` 是显式 opt-in，不配 `AUTH_TYPE` 就拒绝启动（exit 1）；`AUTH_TYPE=oauth` 缺 `AUTH_ISSUER`/`AUTH_JWKS_URI` 同样 exit 1；默认绑 `127.0.0.1`（`AWS_API_MCP_PORT` 默认 8000，非回环 IP 连接被拒）；`AUTH_TYPE=no-auth` 不带凭据即可 `initialize` + `tools/list`（2 个工具，0 个空描述），未知工具 → `isError:true`。守卫有两层：FastMCP 的 `HostOriginGuardMiddleware` 只在回环绑定上生效（重绑 `Host` → `421 Misdirected Request`，外来 `Origin`/`null` → `403 Forbidden Origin`），包自带的 `HTTPHeaderValidationMiddleware` 在每个绑定上都查，但它把 `Host` 去掉端口、把 `Origin` 重拼成 `scheme://hostname` 后再与原始环境变量字符串比较：`AWS_API_MCP_ALLOWED_ORIGINS=http://localhost:3000` 连自己配置的 `Origin: http://localhost:3000` 都拒（HTTP `200` + JSON-RPC `-32602 Invalid request parameters`，只有 `http://localhost` 能过，且放行该主机任意端口），`ALLOWED_ORIGINS=localhost` 永远匹配不上，`AWS_API_MCP_ALLOWED_HOSTS=127.0.0.1,localhost,<局域网 IP>:3429` 拒绝 `Host: <局域网 IP>:3429`（写裸 IP 才行）。`AWS_API_MCP_HOST=0.0.0.0` 时 FastMCP 那层不启用（默认只护回环绑定），所有真实 `Host`（回环、局域网 IP、重绑）都被拒，伪造 `Host: 0.0.0.0` 却能通过（从非回环 IP 拿到 2 个工具，无凭据），启动时没有任何警告；全程 0 个 `Access-Control-*` 头。证据：`findings/aws-api-mcp-server.transport.txt`、`.guard.py`。
- 最新一行 `mcp-server-motherduck` 1.1.1（PyPI，8,542/周；账本 `clean`，4 个工具；GitHub `motherduckdb/mcp-server-motherduck`）展示的是 FastMCP 4.x 的默认行为：`--transport http` 是显式 opt-in，探针里只绑 `127.0.0.1`（`--host` 默认 `127.0.0.1`，`--port` 默认 8000，环境变量 `MCP_HOST`/`MCP_PORT`；非回环 → 连接被拒），在这个回环绑定上框架的 Host/Origin 守卫把重绑定 `Host` 回 `421 Misdirected Request`、外来 `Origin`/`null` 回 `403 Forbidden Origin`。该 server 调 `mcp.run(transport="http", host=host, port=port, ...)` 时不传 `host_origin_protection`，而 FastMCP 4.2.11 只对回环 host 打开守卫（`fastmcp/server/mixins/transport.py::_resolve_host_origin_protection_for_run` 对回环返回 `"auto"`，其余返回 `False`）：`--host 0.0.0.0`（或只设环境变量 `MCP_HOST=0.0.0.0`——上游 Docker 镜像就是这么配的，motherduckdb/mcp-server-motherduck#133）会绑全网卡，**没有任何警告、没有鉴权、也没有守卫**——从非回环 IP 发重绑定 `Host`、`Host: localhost`、外来 `Origin`、`Origin: null` 都得到 `200 initialize` 与 4 个工具（`execute_query`、`list_databases`、`list_tables`、`list_columns`；0 条空描述；未知工具 → `isError:true`），而且 `execute_query` 能直接跑 SQL：`SELECT 42` → `rows [[42]]`，`CREATE TABLE` + `INSERT` + `SELECT` → `rows [[7]]`（`--db-path :memory: --read-write`，CLI 对 `:memory:` 强制要求 `--read-write`）。`--stateless-http` 仍是回环绑定且两项检查都在；全程 0 个 `Access-Control-*` 头（回环上 OPTIONS → `403`，`0.0.0.0` 上 → `405`）。记为 clean，未报上游（上游 issue 已覆盖 Docker 默认值，我方已在下面评论过一次）。证据：`findings/mcp-server-motherduck.transport.txt`、`.guard.py`。
- 最新一行 `comfyui-mcp` 1.3.0（npm，69,312/周；GitHub `artokun/comfyui-mcp`；账本原本已按 stdio 记为 `clean`，1.1.0 时 41 个工具）是「不满足条件就不启动」的形态：`--http`（`--transport http` / 环境变量 `MCP_TRANSPORT=http`）是显式 opt-in，默认只绑 `127.0.0.1`（`--host` 默认 `127.0.0.1`，`--port` 默认 9100，环境变量 `MCP_HOST`/`MCP_PORT`；非回环 → 连接被拒），无凭据即可 `initialize` 与 `tools/list`（41 个工具，0 条空描述），而 `--host 0.0.0.0` 不带 token 直接拒绝启动（exit 1 `Refusing to start: HTTP MCP transport bound on non-loopback host 0.0.0.0 WITHOUT an auth token`）。token 模式（`--token s3cret` 或环境变量 `COMFYUI_MCP_HTTP_TOKEN`）绑 `0.0.0.0`，日志打 `HTTP MCP auth ENABLED`，任何方法都要 `Authorization: Bearer <token>` 或 `X-API-Key: <token>`（常量时间比较；不带或错 token → `401 Unauthorized: missing or invalid token`，局域网 IP 与回环上都一样）。不带 token 的回环绑定上，任何带 `Origin` 头的请求（连同源）→ `403 Forbidden host or browser origin`，`Host` 必须是 `localhost`/`127.0.0.1`/`[::1]` 加实际端口（重绑定 `Host` 与 `127.0.0.1:9100` → `403`）；源码写明有意为之的取舍：一旦配了 token 就跳过 Origin/Host 校验（合法 Bearer 配 `Origin: http://evil.example`、`Origin: null` 或重绑定 `Host` → `200`）；任何响应都没有 `Access-Control-*` 头。`--allow-unauthenticated-non-loopback` 是显式带 WARN 的放开开关：局域网 IP 无凭据 200 + 41 个工具，但仍拒任何 `Origin`（那里不查 Host）。记为 clean，未报上游。证据：`findings/comfyui-mcp.transport.txt`、`.guard.py`。
- 最新一行 `@zereight/mcp-gitlab` 3.5.3（npm，271,298/周；GitHub `zereight/gitlab-mcp`；账本原本已按 stdio 记为 `clean`，3.4.2 时 40 个工具），是凭据优先的形状：`STREAMABLE_HTTP=true` 显式开（默认 stdio；`HOST` 默认 `127.0.0.1`、`PORT` 默认 3002；`SSE=true` 是已弃用的旧通道，没 `SSE_AUTH_TOKEN` 同样拒绝启动），带服务端 PAT 却不配 `STREAMABLE_HTTP_AUTH_TOKEN` 在配置校验阶段 exit 1，配了静态 token 后每个不带 `Authorization: Bearer s3cret` 的 `/mcp` 请求都回 `401 Streamable HTTP authentication required`（不带和带错 bearer 一样）。带对 bearer 后 `initialize`（zereight-gitlab-mcp-server 3.5.3，协议 2025-06-18）与 `tools/list` 回 40 个工具、0 个空描述；未知工具回 JSON-RPC `-32603` 错误。`/mcp` 中间件拒重绑定 `Host`（`403 Host header is not allowed`）与任何非回环 `Origin` 或 `Origin: null`（`403 Origin header is not allowed`），外来 Origin 的 `OPTIONS` → 403，未知 session → 404，不带 token 的 `/downloads/:type` → 401，0 个 `Access-Control-*` 头。`HOST=0.0.0.0` 无警告绑全网卡，随后在 `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL` 点名之前拒掉局域网 IP 的真实 `Host`（403）；点名之后无 token → 401、bearer → 200、外来 `Origin` → 403（此时也没有 ACAO）。`REMOTE_AUTHORIZATION=true` 不需要服务端凭据：不带头发 `401 Missing Private-Token, JOB-TOKEN, or Authorization header`，假 `Private-Token` 发 `401 Invalid GitLab authentication header`。两处没收口的地方：`/health`、`/metrics.json`、`/metrics` 注册在 `/mcp` 中间件之外，绑 `0.0.0.0` 时局域网里任何人都能 `200` 读到版本、uptime、内存、会话/请求计数与配置布尔值（没有密钥，也没有 CORS 头）；README 的「Remote Authorization Setup」docker 示例写了 `HOST=0.0.0.0` 却没写 `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`，照抄后的远程客户端会拿到 `403 Host header is not allowed`——已报 zereight/gitlab-mcp#1301。
- 最新一行 `@drawio/mcp` 1.15.4（npm，78,082/周；GitHub `jgraph/drawio-mcp`，draw.io 官方 server；账本里它早已是 stdio `clean`，9 个工具）是「stdio 加一个守得住的本地桥」的形态：MCP 传输仍是 stdio（`initialize` → drawio-mcp 1.15.4，协议 2025-06-18），唯一会监听的东西是显式 opt-in 的——`DRAWIO_LIVE_EDITOR=on` 会多出一个 `get_editor_selection` 工具（10 个工具，0 条空描述），并为它起一个本地 HTTP live-editor 桥。host 写死 `127.0.0.1`（非回环 IP → 连接被拒）；端口取 `DRAWIO_LIVE_EDITOR_PORT`（探针里 3480），未设时随机空闲端口（探针里 36129）。`GET /` 送静态编辑页（内嵌 `embed.diagrams.net` 或 `DRAWIO_BASE_URL`），带 `Content-Security-Policy: default-src 'none'; …; frame-src https://embed.diagrams.net; frame-ancestors 'none'`、`X-Frame-Options: DENY`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`Cache-Control: no-store`；页面 HTML 里没有 token（server 启动日志打印、工具结果回传的链接是 `http://127.0.0.1:<端口>/#token=<48 位十六进制>`，token 是每次启动新生成的 `randomBytes(24)`，页面从 URL fragment 里读）。每个请求都必须带 `Host: 127.0.0.1:<端口>` 或 `localhost:<端口>`——重绑定 `Host`、同名错端口、裸 `127.0.0.1` 都是 `403 Forbidden`。API（`/events` SSE、`/reply`、`/activity`、`/state`、`/ping`）要 `?token=`（常量时间比较；无 token、错 token、把 token 放头里 → `403 This link is no longer valid…`；`/ping` → `204`，`/events` → `200 text/event-stream`，未知 session → `404 {"error":"unknown session"}`，对只收 POST 的路径发 GET 或非 JSON → `405`，坏 JSON → `400`），并且对任何非 `http://127.0.0.1:<端口>`/`http://localhost:<端口>` 的 `Origin`（`http://localhost:3000`、`http://evil.example`、`null`）以及任何非 `same-origin` 的 `Sec-Fetch-Site` 回 `403`。带外来 `Origin` 的 `GET /` → `200`（静态页，无数据）；`OPTIONS` 不带 `Origin` → `405`，带外来 `Origin` → `403`；任何响应都没有 `Access-Control-*` 头。`DRAWIO_BASE_URL` 不可用（`ftp://…`）时日志打 `live editor off: …`，不开任何端口，stdio 照常跑（工具会说原因）；桥关闭时什么都不监听，只列 9 个工具。记为 clean，未报上游。证据：`findings/drawio-mcp.transport.txt`、`.guard.py`。
- `mcp-atlassian` 0.25.0（PyPI，268,735/周；账本里 stdio 用假环境变量凭据判 clean）是「按请求带凭据」的形态。HTTP 是显式 opt-in（`--transport streamable-http`），CLI 的 `--host` 默认就是 `0.0.0.0`（端口默认 8000），不带 host 跑起来就绑 `0.0.0.0:3412` 且没有任何警告——但 `/mcp` 对不带 Atlassian 凭据的请求一律拒绝：POST、GET、OPTIONS 都回 `401` `{"error": "Authentication required: no Atlassian credentials were provided."}`，由它自己的中间件在传输边界拦下，而且除非显式设了文档里写明的多用户开关 `ALLOW_GLOBAL_CRED_FALLBACK=true`，绝不会回退到运维自己配的环境变量凭据。凭据按请求传：`Authorization: Bearer|Token|Basic`、`X-Atlassian-*-Token`/`-Url` 头和 `X-Atlassian-Cloud-Id`；`Authorization: Bearer dummy` 就能过 `initialize` 与 `tools/list`（98 个工具，0 条空描述），因为 token 要等第一次工具调用才由 Atlassian 校验。`0.0.0.0` 绑定下 `Host` 与 `Origin` 都不查（`Host: rebind.evil.example` → `200`，`Origin: http://evil.example` 或 `null` → `200`，带 Bearer 头用局域网 IP 也能访问）——FastMCP 3.4.17 默认只对回环绑定打开守卫；`--host 127.0.0.1`（端口 3413）时重绑 `Host` → `421 Misdirected Request`、外来 `Origin` → `403 Forbidden Origin`。设了 `ALLOW_GLOBAL_CRED_FALLBACK=true` 后包里把 FastMCP 切成 `auto` + 本地 Origin 白名单：无凭据 → `200` + 98 个工具，`Origin: http://evil.example` / `null` → `403`，`Origin: http://localhost:3000` → `200`，同源的 `Origin: http://<局域网IP>:3414` 反而 → `403`；这种模式下回环连接上重绑 `Host` → `421`，走局域网 IP 则 → `200`。任何模式下都没有 `Access-Control-*` 响应头。记为 clean（不开开关时 401 那道门成立，守卫生效范围写进注里）；未报上游。证据：`findings/mcp-atlassian.transport.txt`、`.guard.py`。
- 最新一行 `@softeria/ms-365-mcp-server` 0.208.1（npm，110,250/周）是一个守卫生效范围随绑定地址变化的 OAuth server。`--http [address]` 是显式 opt-in（默认 stdio），参数的文档默认值是 `端口 3000 上所有网卡`：`--http 3409` 调 `app.listen(port)` 不写 host，日志打 `Server listening on all interfaces ([::]:3409)` 且没有任何警告，非回环 IP 也能访问。不带 `Authorization` 头的 `/mcp` 请求一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`，但中间件只查有没有：`Bearer bogus` 就能过 `initialize`（Microsoft365MCP 0.208.1，协议 2025-06-18）和 `tools/list`（196 个工具，0 个空描述），第一次数据调用被 Microsoft Graph 拒绝后包装成 `401` challenge（`The access token was rejected by Microsoft Graph`）；`exp` 过期的 JWT 在门口就 `401`。全网卡绑定下 `Host` 与 `Origin` 都不校验（重绑 `Host` → `/health` `200`；外来 `Origin` 配任意 bearer → `200`，用局域网 IP 也一样）；`--http 127.0.0.1:3410`（显式回环 host、无 public URL）会挂上 SDK 的 `Host` 白名单和回环 `Origin` 白名单（`403 Invalid Host` / `Invalid Origin`，含 `Origin: null`，OPTIONS 同样；非回环 → 连接被拒）；`--http 0.0.0.0:3411` 与默认一样。CORS 是固定值 `Access-Control-Allow-Origin: http://localhost:3000`（硬编码默认，`MS365_MCP_CORS_ORIGIN` 可覆盖），每个响应都有，从不是 `*` 也不回显调用方 Origin，`OPTIONS /mcp` 在鉴权之前就 `200`；`/health`、`/` 与 OAuth 发现文档免鉴权，`/register` → `400`（DCR 默认关），`/authorize` → `302` 跳 `login.microsoftonline.com`。记为 clean（文档写明默认绑定的 OAuth server），并在注里指出守卫只在显式回环绑定时生效；未报上游。证据：`findings/ms-365-mcp-server.transport.txt`、`.guard.py`。
- 观察到 Host/Origin 守卫的 37 个（其中 `@ivotoby/openapi-mcp-server` 拒绝 Origin 后直接崩溃；`tiny-http-mcp-server` 0.1.142 只绑回环，Host 白名单 + Origin 白名单，不在白名单里的 `Origin` 一律 403，预检也一样；`mcp-teams` 0.4.0 旁开一个回环 WebSocket 桥，任何 web `Origin` 一律 `401`，非扩展来源的 hello 被以 `bad token` 关闭；最新加入的 `dbt-mcp` 2.10.4（PyPI，21,215/周）在显式 `MCP_TRANSPORT=streamable-http` 模式下只绑回环，SDK 的 DNS 重绑定防护对外来 `Origin` 回 `403`、对重绑定 `Host` 回 `421`；最新加入的 `@trycompai/mcp-server` 0.7.25（npm，625/周）在任何绑定下对外来 `Origin` 回 `403`，在回环绑定上对重绑定 `Host` 回 `403 Invalid Host`（SDK 校验）；改绑 `--host 0.0.0.0` 后保留 Origin 守卫并要求 `apikey` 头，但 Host 校验关闭——启动时会打印警告）；最新加入的 `postgres-mcp` 0.4.0（PyPI，166,631/周）在 `127.0.0.1:8000` 上对外来 `Origin` 回 `403`、对重绑定 `Host` 回 `421`，且 `--streamable-http-host 0.0.0.0` 之后两者依然生效（非回环 IP → `421`）；最新加入的 `backlog-mcp-server` 0.26.1（npm，18,172/周）在默认回环绑定上对外来 `Origin` 与重绑定 `Host` 都回 `403`，一旦传了 `--http-host 0.0.0.0` 又没配 `--http-allowed-hosts` 两项都没了；最新加入的 `google-mcp-suite` 3.1.0（npm，28,299/周）在回环 `google-mcp-host` 绑定上对外来 `Origin` 与重绑定 `Host` 都回 `403`（OPTIONS 预检同样 403），带 token 绑 `0.0.0.0` 后仍查 `Origin`、Host 校验按设计只在回环启用，它的 setup 监听另有自己的 Host 校验、CSP 与同源表单 POST 校验；最新加入的 `comfyui-mcp` 1.3.0（npm，69,312/周）在不带 token 的回环绑定上对任何 `Origin` 与非回环 `Host` 都回 403、绑非回环不配 token 拒绝启动、配了 token 后才跳过校验；最新加入的 `@supabase/mcp-server-supabase` 0.23.0（npm，179,937/周）在鉴权之前对每个路径跑 `hostHeaderValidationResponse`：重绑定 `Host` → `403 Invalid Host: <host>`（带不带 bearer 都一样），回环与 `0.0.0.0` 绑定都生效（绑全网卡时局域网 IP 要 `--allowed-host <lan-ip>` 点名才放行，只比主机名，带端口的条目永远不中）；不校验 `Origin`（带 bearer 时外来 `Origin` 或 `null` 照样 200），但每个请求都要 bearer 且 0 个 `Access-Control-*` 头；最新加入的 `@drawio/mcp` 1.15.4（npm，78,082/周）把显式开启的 live-editor 桥写死在 `127.0.0.1`，每个请求只认 `Host: 127.0.0.1:<端口>` 或 `localhost:<端口>`（重绑定 `Host`、同名错端口或裸主机名 → `403 Forbidden`），API（`/events`、`/reply`、`/activity`、`/state`、`/ping`）只认 `Origin: http://127.0.0.1:<端口>`/`http://localhost:<端口>` 且只认 `Sec-Fetch-Site: same-origin`（`http://localhost:3000`、`http://evil.example`、`null`、`cross-site` → `403`）；没有（或未记录）的 27 个。另一个 clean server `mongodb-mcp-server` 3.6.0（npm，457,477/周）把守卫放在绑定这一步而不是请求头上：显式 `--transport http` 只绑 `127.0.0.1:3000`，`--httpHost 0.0.0.0` 不加 `--dangerousHostBinding` 直接拒绝启动（exit 1），但外来 `Origin` 和重绑定 `Host` 都回 `200`。`@azure/mcp` 4.0.0-beta.14（npm，185,061/周）把守卫换成了鉴权而不是请求头：不校验 Host/Origin（外来 `Origin` 与重绑定 `Host` 由 token 检查应答 `401`，challenge 里还回显调用方的 Host 到 `resource_metadata`），带 `Origin` 的响应带通配 `Access-Control-Allow-Origin: *`，默认回环绑定下每个请求都必须带 bearer token；`mcp-grafana` 2.10.0（PyPI，190,978/周）在默认回环绑定下对重绑定 `Host` 与任何带 `Origin` 头的请求都回 403（默认 Origin 白名单为空），`0.0.0.0` 绑定下局域网 IP 的真实 `Host` 也回 403（加 `-allowed-hosts` 才放行），加 `-server-auth-token` 后每个 `/mcp` 请求都要 `Authorization: Bearer`（否则 401 + `WWW-Authenticate: Bearer`）；`mcp-clickhouse` 0.10.0（PyPI，74,870/周）给每个 HTTP/SSE 应用都挂上自带的 DNS 重绑定中间件：`Host` 不在 `CLICKHOUSE_MCP_ALLOWED_HOSTS` 里 → `421 Invalid Host header`，`CLICKHOUSE_MCP_ALLOWED_ORIGINS` 为空（默认）时任何带 `Origin` 的请求 → `403 Invalid Origin header`；`awslabs-aws-api-mcp-server` 1.6.2（PyPI，98,078/周）在回环默认绑定上叠了 FastMCP 守卫（`421`/`403`）与自带的 `HTTPHeaderValidationMiddleware`（每个 HTTP 绑定都查，不匹配回 HTTP `200` + JSON-RPC `-32602`），端口剥离导致的白名单匹配缺陷已报 awslabs/mcp#5417；最新加入的 `@zereight/mcp-gitlab` 3.5.3（npm，271,298/周）在 `/mcp` 上跑自带的 `requireMcpHostAndOrigin` 中间件：重绑定 `Host` → `403 Host header is not allowed`，非回环 `Origin` 或 `Origin: null` → `403 Origin header is not allowed`（任何端口的 localhost origin 都放行，外来 Origin 的 OPTIONS → 403，0 个 CORS 头），回环与 `HOST=0.0.0.0` 都生效，绑全网卡时只有 `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL` 点名后才接受局域网 IP 的真实 `Host`。
- 11 个传输面 finding 里有九个没有 Host/Origin 守卫，合计 **324 万周下载**——其中 270 万来自 `@modelcontextprotocol/server-pdf`。另外两个：`@ivotoby/openapi-mcp-server`（12,398/周）有 Origin 白名单但不校验 Host，被拒的 Origin 会打崩进程；`duckduckgo-mcp-server` 0.8.0（22,742/周）默认回环绑定时 SDK 守卫有效，而文档给出的 `--host 0.0.0.0` 绑定下守卫关闭、通配 CORS 让任意网页都能驱动工具。
- 上一行 `@modelcontextprotocol/server-everything`，官方参考 server，账本判词 `clean`。2026.8.31 版被记为「测试 server 的 by design」：默认 stdio，但显式 `streamableHttp` 与 `sse` 子命令调 `app.listen(PORT)` 不传 host → `*:3001`，外来 `Origin`、重绑定 `Host`、非回环 IP 一律 200，每个响应带 `Access-Control-Allow-Origin: *`（源码注释 `origin: "*", // use "*" with caution in production`），13 个工具。**2.5.1（2026-12-25）翻转了这个形态**：transport 仍是位置参数（`stdio|sse|streamableHttp`），但绑定默认改为 `127.0.0.1:3001`（`HOST` 环境变量可放宽），两个 HTTP transport 都装上 SDK 的 `localhostOriginValidation()`，外来或 `null` `Origin` → 403（`/mcp`、`/sse`、预检一律），`Host` 仍不查；CORS 不再发 `*`；可选 `MCP_AUTH_TOKENS` 环境变量让每个 `/mcp` 请求都要 bearer（已弃用的 `sse` 模式不读它）；无凭据时 `tools/list` 返回 16 个工具（npm last-week 323,651）。判 clean，未上报。证据：`findings/server-everything.2.5.1.transport.txt`、`findings/server-everything.transport.txt`（2026.8.31 旧记录）。
- 其中 `kubernetes-mcp-server` v0.2.0（npm 包装，59,559/周）和其他行都不一样：它是**为集群内运行设计的** server，监听所有网卡本就是它的用法。HTTP 模式是显式开启（TOML 里写 `port`），默认 `bind_address` 就是 `0.0.0.0`——这是有意为之（issue #1276/#1280 加了该字段和现在启动必打的那条警告：`HTTP server is listening on all interfaces without TLS or authentication, consider setting bind_address to 127.0.0.1, enabling TLS, or enabling OAuth`）。无视这条警告的话：`initialize` 与 `tools/list`（20 个工具）不带凭据就应答，`/healthz`、`/stats`、`/metrics` 同样开放，外来 `Origin` → 200，通过非回环 IP 时连重绑定的 `Host` 也 → 200；只有从回环接受的连接才过 go-sdk 的 Host 校验（`403 Forbidden: invalid Host header`）。协议一侧是干净的：未知工具 → `-32602`，工具出错 → `isError:true`。证据：`findings/kubernetes-mcp-server.transport.txt`、`.guard.py`。
- 最新一行是 `freee-mcp` 0.43.0（npm，37,750/周），它的第二个 bin `freee-remote-mcp` 不是本地桥而是部署型 server：没有 32 位以上的 `JWT_SECRET`、freee OAuth client id/secret 和可连的 Redis 就拒绝启动；起来后以纯 HTTP 绑所有网卡（地址只有一个 `PORT` 可调，没有 `HOST`），每个 `/mcp` 请求都要求用 `JWT_SECRET` 按 HS256 签名的 bearer JWT（无 token → `401` + `WWW-Authenticate: Bearer resource_metadata=…`；RFC 9728 与授权服务器元数据 → `200`；外来 `Origin`、重绑定 `Host` 以及非回环 IP 全部 → `401`；预检 → `204`，外来来源不给 ACAO）。用占位 `JWT_SECRET` 签的 token 可以通过：`initialize` → `200`（serverInfo freee 0.43.0，protocol 2025-06-18），`tools/list` → 15 个工具；未知工具 → `-32602`。一个瑕疵已报 freee/freee-mcp#559：`alg=none` 或 RS256 的 token 得到的是 HTTP `500 server_error` 而不是 `401`（他们之前那次 jose→401 映射的残留）。证据：`findings/freee-mcp.transport.txt`、`.guard.py`。
- 最新一行 `backlog-mcp-server` 0.26.1（npm，18,172/周）是干净的默认样例：HTTP 显式 opt-in（`--transport http`），只绑 `127.0.0.1:3333`，经 `@modelcontextprotocol/hono` 同时校验 Host 与 Origin（外来 `Origin` 或重绑定 `Host` → `403`；`127.0.0.1` Host 与 `http://localhost:3333` Origin 放行；外来 Origin 的 OPTIONS 预检 → `403`；任何响应都不带 `Access-Control-Allow-Origin`）。守卫挂在 `isLocalhostBind` 上，所以显式 `--http-host 0.0.0.0` 且不配 `--http-allowed-hosts`/`--http-allowed-origins` 时只剩一条警告，随后外来 `Origin`、重绑定 `Host`、非回环 IP 都回 `200`（`tools/list` 69 个工具）。记为正面样例，未报上游。证据：`findings/backlog-mcp-server.transport.txt`、`.guard.py`。
- 最新一行 `google-mcp-suite` 3.1.0（npm，28,299/周）是本次审计里默认姿态最强的一家：它的 `google-mcp-host` bin 两个监听都起在 `127.0.0.1`（`google-mcp-host --port 3401 --setup --setup-port 3402`；不需要账号，但没有账号时任何路由都回 `404 Not found: expected /<account>/<service>`），`--host 0.0.0.0` 不带 token 直接退出 1；带 `--token` 时缺 token 或错 token 回 `401`，好 token 加外来 `Origin` 仍是 `403`（重绑定 `Host` 在 `0.0.0.0` 上会过路由，因为 Host 校验按设计只在回环启用）。setup 监听对陌生 Host 回 403，`localhost` 307 跳 `127.0.0.1`，响应带 `Content-Security-Policy: default-src 'none'` 与 `X-Frame-Options: DENY`，缺少同源 `Origin`/`Sec-Fetch-Site` 的表单 POST 回 403；任何响应都没有 `Access-Control-Allow-Origin`。没有 Google OAuth client 时 roster 里的账号只得到 `500 ENOENT client_secret.json` 而不是会话，因此 `tools/list` 没有探到。记为正面样例，未报上游。证据：`findings/google-mcp-suite.transport.txt`、`.guard.py`。
- 最新一行 `@scavio/mcp-server` 0.147.1（npm，9,950/周）是自托管形态的托管网关：默认 stdio，HTTP 靠 `TRANSPORT=http` 显式开（只有 `PORT`，没有 `HOST`），Hono 监听绑 `*:3000`。不带 key 时 `/mcp` 回 `401` + `WWW-Authenticate: Bearer resource_metadata="https://mcp.scavio.dev/.well-known/oauth-protected-resource/mcp"`；带任意非空 key（`Authorization: Bearer`、`x-api-key`，或查询串 `?api_key=`）即 `initialize` `200`（scavio-mcp 0.147.1，协议 2025-06-18）、`tools/list` 5 个工具（0 条空描述），未知工具 → `isError:true` 且文本里是 `-32602`，key 在数据调用时由 Scavio API 校验。没有 Host/Origin 守卫（外来 `Origin`、重绑定 `Host`、非回环 IP 都回 `200`），`/mcp` 也没有 `Access-Control-Allow-Origin`（OPTIONS → `404`）；`GET /` 与 `/health` 无鉴权 `200`，`POST /register`（内存，上限 500）与 OAuth 发现文档带 `Access-Control-Allow-Origin: *`，而 `GET /authorize` → `500 OAuth not configured`。与 `@upstash/context7-mcp` 同一形状，只记录未报上游。证据：`findings/scavio-mcp-server.transport.txt`、`.guard.py`。
- by_design 一组多是本就对外监听的网关/适配器（`mcp-proxy` npm 与 PyPI、`mcpo`、`supergateway`、`markitdown-mcp`、`@llmindset/hf-mcp-server`、`agentation-mcp`、`@letoribo/mcp-graphql-enhanced`）。其中两个仍值得再看一眼：`mcpo` 会带着 `Allow-Credentials: true` 反射任意 Origin；`@letoribo/mcp-graphql-enhanced` 在回环上有 Host/Origin 守卫，但 `PORT` 把它挪到 `0.0.0.0` 后守卫就没了。

为什么重要：监听地址不是全部。这里有两个 server 只绑回环，却照样应答陌生 `Host`；有一个网关绑 `*`，但非回环请求一律 403。要看守卫，不只看地址。

## 下载量前 100：每五个里有一个没测到

把 npm MCP server 按周下载量排序（`data/top-mcp-npm.csv`）再与账本（`data/ledger.csv`）对表
（脚本 `top_coverage.py`，输出 `data/top_coverage.json`），得到一个不留情面的覆盖数字。前 100 名合计
**21,308,037 次周下载**；我们测了其中 **77 个（77.0%）**，按下载量算是 **80.3%**；剩下 **23 个
server、4,192,407 次周下载（19.7%）从未被测过**——不是因为它们干净，而是探针够不着：7 个起不来
（3,602,289/周）、9 个超时（108,133）、6 个要凭据（459,431）、1 个是库、不是 server（22,554）。
单是 `@storybook/mcp` 一个包就有 3,338,872 次周下载，占前 100 流量的 15.7%，落在“起不来”那一格。
测过的 77 个里：73 个 clean、2 个 by_design、2 个 finding——`@modelcontextprotocol/server-pdf`
（2,703,943/周）和 `@roychri/mcp-server-asana`（6,125/周）。老实说：账本里的 clean 只覆盖我们能启动的
那 80%，而剩下的最大缺口在打包和启动，不在探针深度。

## PyPI 的“MCP 热门榜”里 96% 是 SDK，不是 server

同一套对表放到 PyPI（`data/top-mcp-pypi.csv`，83 个包；脚本 `pypi_coverage.py`，输出
`data/pypi_coverage.json`，短文 `NOTES/pypi-top-list.zh-CN.md`），结论换了一种坏法。83 个包合计
**224,461,200 次周下载**，其中 4 个 SDK / 传输类型包就占了 **215,924,190 次（96.2%）**：`mcp`
98,231,161、`mcp-types` 41,061,366、`fastmcp` 38,542,377、`fastmcp-slim` 38,078,605。它们是
import 期依赖——`pip install` 任何人的 server 都会把 `mcp` 拉下来，所以下载量不是用户数。测过的独立
server 有 41 个，4,513,475/周（2.0%）：36 个 clean、3 个 by_design、2 个 finding
（`mysql-mcp-server`、`nextcloud-mcp-server`）。未测的 42 个里：SDK/类型 5 个（215,924,190）、框架与库
14 个（3,187,656）、起不来 10 个（316,065）、超时 6 个（270,532）、要凭据 5 个（200,314），另有
2 个（48,968）经人工核查根本不是 stdio MCP server：`cisco-ai-mcp-scanner` 是扫描器 CLI（外加一个绑在
127.0.0.1:8000 的本地 FastAPI），`fast-agent-mcp` 是 agent 框架 CLI，其 `serve` 子命令需显式启用且默认
127.0.0.1。换句话说，榜单里真正“可测而未测”的只占下载量的 **0.35%**（21 个包，786,911/周）；再去掉 SDK
与框架的依赖扇出，剩下 64 个包，约占榜单下载量的 2.4%。本轮补测：`mcp-for-blender`（1,877,574/周，
14 个工具）与 `deep-agentic-core-mcp`（56 个工具）均为 clean。

为什么重要：按 PyPI 下载量挑 MCP server，排的是 SDK 的依赖扇出，不是 server 使用量。上面的 npm
前 100 仍然是更好的排名来源。

## 给上游发了什么、结果如何

一共提交过 10 条，结果也是记录的一部分：

- **仍开放、0 回复** —— 6 个 issue + 1 个 PR：ext-apps#912（server-pdf 暴露）及 PR #913；
  mcp-server-asana#69（未知工具返回成功）；lark-openapi-mcp#115（DNS rebinding）；
  threejs-devtools-mcp#11（bridge 绑所有网卡）；Infy_mcp_playwright#2（开放 Express API）；
  wikipedia-mcp#1（描述为空）。
- **维护者修复并关闭** —— poe-code#805：`tiny-http-mcp-server@0.1.138` 依赖一个 404 的别名；
  0.1.141 复测干净。
- **由我们主动撤回** —— mongodb-mcp-server#1794、contentful#675、chakra-ui/panda#4186：
  安装失败根因是探测机上的 npm 镜像过期，不是包的问题；每条下面都留了公开更正。

## 复现任意一行

```bash
python3 check.py --name <slug> --cmd "<该 server 的 stdio 启动命令>"
# 原始证据写入 findings/<slug>.check.json 与 findings/<slug>.raw.jsonl
```

每个 finding 的账本备注里写了对应的 `findings/<slug>.check.json`。`data/ledger.csv` 每行一个
server（`server, ecosystem, weekly_downloads, tools, verdict, severity, note`）。

## 给维护者的四条自查

1. 未知工具一律返回 JSON-RPC error（`-32602`），不要返回正常 `result`。
2. 任何 HTTP/SSE/bridge/metrics 监听默认只绑 `127.0.0.1`；要对外先加 token 或 Host 白名单。
3. 每个工具都要有描述；每个 `inputSchema` 都要有 `"type": "object"`。
4. 如果非要在 result 里返回错误，把 `isError: true` 放在顶层。

## 这不是什么

"clean" 只表示 [`probes.py`](probes.py) 里的探针当天没有在这个包上触发——它不是安全认证；
还有 384 个包完全没测成（账本里记为未测成，从不算 clean）。周下载量只是流行度代理，不是用户数；
这份快照会过时。原始报文（包括失败与撤回的记录）都留在仓库里，任何人都可以核对。
