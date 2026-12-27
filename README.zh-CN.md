# mcpsmelt · 验矿

[![English README](https://img.shields.io/badge/README-English-lightgrey)](README.md)
[![中文版 README](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87%E7%89%88-blue)](README.zh-CN.md)
[![已收录于 mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/xuci-lay/mcpsmelt)

**mcpsmelt：给 Agent 工具供应链「验矿」。**

你装的每一个 MCP server，都拿到了你的文件、你的 shell、你的数据库和你的 API key。
这样的 server 有好几万个。几乎没人测它们到底**干了什么**——而现有的报告都停在"打个分"，
然后代码一行没改就继续发了。

`mcpsmelt` 只做两件事：

1. **出证据，不打分。** 每一条结论都附原始 JSON-RPC 报文、能复现它的最小调用、以及"预期 vs 实际"。
2. **出修复，不出报告。** 确认的缺陷会配上补丁和测试，发给上游——一个仓库一个 PR，不做顺手牵羊式的骚扰。

```
$ python3 run.py --name filesystem \
    --cmd "npx -y @modelcontextprotocol/server-filesystem {root}"

[mcpsmelt] filesystem ...
        ok=True tools=14 findings=0

$ python3 check.py --cmd "node dist/index.js"    # 探针 + 传输，一条结论 + 退出码
```

## 账本现状（2026-12-26）

按真实周下载量从 npm 和 PyPI 拉了 **980 个 MCP server**，全跑同一套本地只读探针。
每个判定都有可重放的原始报文留在 [`findings/`](findings/) 里。

| 判定 | 数量 | 说明 |
|---|---:|---|
| **干净（已探测）** | **539** | 探针全过，不等于"安全" |
| **发现问题 — medium** | **18** | 可复现、有实际影响 |
| **发现问题 — low** | **11** | 规范或描述问题 |
| **不算问题（按设计）** | **30** | 行为与它的 schema 声明一致 |
| **没测成** | **382** | 178 缺凭据 · 182 起不来 · 22 超时 |

完整账本：[`LEDGER.md`](LEDGER.md) · [`LEDGER.zh-CN.md`](LEDGER.zh-CN.md)；专题：[`CASES.md`](CASES.md) / [`CASES.zh-CN.md`](CASES.zh-CN.md)。

机器可读版：[`data/ledger.csv`](data/ledger.csv) · [`data/ledger.json`](data/ledger.json)（`python3 export_ledger.py` 重新生成）。模式分析：[`ANALYSIS.md`](ANALYSIS.md) / [`ANALYSIS.zh-CN.md`](ANALYSIS.zh-CN.md)。工具面统计（541 个 server、20,334 个工具）：[`data/tool_surface.json`](data/tool_surface.json)（`python3 tool_surface.py`）。协议、能力与工具注解统计：[`data/capability_surface.json`](data/capability_surface.json)（`python3 capability_surface.py`）；按下载量加权的注解覆盖率：[`data/annotation_weight.json`](data/annotation_weight.json)（`python3 annotation_weight.py`）。 server 自带的 `instructions` 字段统计：[`data/instructions_surface.json`](data/instructions_surface.json)（`python3 instructions_surface.py`）。 server 在 `initialize` 里自报的家门（`serverInfo`，544 份答复）：[`data/serverinfo_surface.json`](data/serverinfo_surface.json)（`python3 serverinfo_surface.py`）。 工具名与 `readOnlyHint` 是否一致：[`data/annotation_plausibility.json`](data/annotation_plausibility.json)（`python3 annotation_plausibility.py`）。 输入参数 schema 统计（81,041 个参数）：[`data/schema_surface.json`](data/schema_surface.json)（`python3 schema_surface.py`）。 `tools/list` 报文大小：[`data/list_payload.json`](data/list_payload.json)（`python3 list_payload.py`）。短文：[`NOTES/annotations-and-instructions.zh-CN.md`](NOTES/annotations-and-instructions.zh-CN.md) · [English](NOTES/annotations-and-instructions.md)。 更多数据短文（索引：[`NOTES/README.md`](NOTES/README.md)）：下载量排名缺口 [`data/top_coverage.json`](data/top_coverage.json)（`python3 top_coverage.py`）· PyPI 热门榜 [`data/pypi_coverage.json`](data/pypi_coverage.json)（`python3 pypi_coverage.py`）· 传输面 [`data/transport_surface.json`](data/transport_surface.json)（`python3 transport_surface.py`）。

**29 个问题长什么样**

- **案例 007 —— 十三台 server，同一个坏掉的约定**（合计约 5.35 万下载/周）：未知工具名被当成**成功**的 `tools/call` 返回，而不是 JSON-RPC 错误。agent 分不清"工具不存在"和"工具真跑完了"。
- **案例 008 —— 六台 server，79 个工具，21,668 下载/周**：工具描述为空，模型只看到一个名字和参数，不知道什么时候该调用。
- **传输层**：`@modelcontextprotocol/server-pdf`（270 万/周）默认绑 `0.0.0.0:3001`、无鉴权、`Access-Control-Allow-Origin: *`；`infy-mcp-playwright` 起了一个免鉴权的 Express API（`0.0.0.0:3000`）；`nextcloud-mcp-server` 把 metrics 开在 `0.0.0.0:9090`；`lark-mcp`、`threejs-devtools-mcp` 接受跨源 / 全网卡连接；`outline-mcp-server` 只绑 `127.0.0.1:6060` 但外来 `Host` + `Origin` 照样应答（5,033/周）；`mcp-server`（npm 0.0.9）默认绑 `0.0.0.0:4333`、无鉴权、`Access-Control-Allow-Origin: *`，且接受外来 `Host`（上游：sandy-mount/mcp-server#4）；`@ivotoby/openapi-mcp-server`（12,398/周）在可选的 `--transport http` 模式下，对外来 `Origin` 回 `403` 后**进程崩溃**（`ERR_HTTP_HEADERS_SENT`：`validateOrigin()` 的返回值被丢弃 → 二次 `writeHead`），任意外站网页一个请求就能打死进程（上游：ivo-toby/mcp-openapi-server#117）。

## 我们对上游做了什么

每条确认的缺陷先给维护者，一个仓库只报一次，附请求、响应和最小复现。不打分，不顺手提 PR。

- 共给上游发了 **20 条**：14 个 issue 仍开着（12 个暂无回复；opensearch#384 下面有一条评论复核了问题并给出修法接线；motherduck#133 下面只有我们自己的补充）；
- **2 条被维护者真正修掉**并关闭：poe-code#805（`tiny-http-mcp-server` 0.1.141 复测干净）、zereight/gitlab-mcp#1301（经 [PR #1302](https://github.com/zereight/gitlab-mcp/pull/1302) 修复 README 远程鉴权示例，+3 行）；
- ext-apps#912 与 PR #913 已被维护者于 2026-12-25 关闭（`main` 与 npm 2.2.0 未改）；
- 另有 3 条早期报告**由我们自己公开撤回**：根因是探测机的 npm 镜像过期，不是人家的包，每条下面都留了更正说明（mongodb#1794、panda#4186 已被关闭为 not planned，contentful#675 仍开着）。

| 上游 | 内容 | 状态 |
|---|---|---|
| [`modelcontextprotocol/ext-apps#912`](https://github.com/modelcontextprotocol/ext-apps/issues/912) + [PR #913](https://github.com/modelcontextprotocol/ext-apps/pull/913) | `server-pdf` 默认绑 `0.0.0.0:3001`、无鉴权、通配 CORS；PR 改成默认回环、对外监听必须带 token | **2026-12-25 被维护者关闭**，PR 未合并；`main` 与 npm 2.2.0 未改 |
| [`zereight/gitlab-mcp#1301`](https://github.com/zereight/gitlab-mcp/issues/1301) | README 远程鉴权 docker 示例设了 `HOST=0.0.0.0` 却没设 `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`，远端 `/mcp` 客户端一律吃 `403 Host header is not allowed` | **2026-12-27 修复并关闭**（[PR #1302](https://github.com/zereight/gitlab-mcp/pull/1302)：README 加 `MCP_ALLOWED_HOSTS` 占位与说明，+3 行） |
| [`poe-platform/poe-code#805`](https://github.com/poe-platform/poe-code/issues/805) | `tiny-http-mcp-server@0.1.138` 装不上（依赖别名 404） | **已修复关闭**；0.1.141 复测干净 |
| [`opensearch-project/opensearch-mcp-server-py#384`](https://github.com/opensearch-project/opensearch-mcp-server-py/issues/384) | 流式传输既无 Host/Origin 校验也无鉴权；`--host 0.0.0.0` 无告警就暴露全部 9 个工具 | OPEN；有评论在 0.12.0 tag 上复核了问题并给出修法接线（同一个 `TransportSecuritySettings` 要传给 `SseServerTransport` 和 `StreamableHTTPSessionManager` 两处，且 `allowed_hosts` 必须显式给） |
| [`awslabs/mcp#5417`](https://github.com/awslabs/mcp/issues/5417) | `aws-api-mcp-server`：`ALLOWED_ORIGINS`/`ALLOWED_HOSTS` 带端口（或裸主机名）永远匹配不上——中间件把 header 的端口剥了，却拿原始 env 值比较 | OPEN |
| [`freee/freee-mcp#559`](https://github.com/freee/freee-mcp/issues/559) | 远程模式：`alg=none` 或 RS256 的 Bearer 返回 HTTP 500 `server_error` 而不是 401 | OPEN |
| [`garylab/serper-mcp-server#7`](https://github.com/garylab/serper-mcp-server/issues/7) | 未知工具返回成功结果（`isError:false`）而不是 JSON-RPC `-32602` 错误 | OPEN |
| [`motherduckdb/mcp-server-motherduck#133`](https://github.com/motherduckdb/mcp-server-motherduck/issues/133) | Docker 镜像默认在 `0.0.0.0` 暴露免鉴权 HTTP MCP 端点，可执行任意 SQL | OPEN（只有我们自己的补充评论） |
| [`roychri/mcp-server-asana#69`](https://github.com/roychri/mcp-server-asana/issues/69) | 未知工具返回正常结果 | OPEN |
| [`larksuite/lark-openapi-mcp#115`](https://github.com/larksuite/lark-openapi-mcp/issues/115) | HTTP 传输的 DNS rebinding 暴露 | OPEN |
| [`DmitriyGolub/threejs-devtools-mcp#11`](https://github.com/DmitriyGolub/threejs-devtools-mcp/issues/11) | bridge 监听所有网卡、不校验 Origin | OPEN |
| [`sujeet0414/Infy_mcp_playwright#2`](https://github.com/sujeet0414/Infy_mcp_playwright/issues/2) | 免鉴权 Express API 开在 `0.0.0.0:3000` | OPEN |
| [`timjuenemann/wikipedia-mcp#1`](https://github.com/timjuenemann/wikipedia-mcp/issues/1) | 两个工具描述为空 | OPEN |
| [`SmartBear/smartbear-mcp#829`](https://github.com/SmartBear/smartbear-mcp/issues/829) | `npx @smartbear/mcp` 装不上：`@amplitude/analytics-core@2.69.0` 不存在（ETARGET） | OPEN |
| [`reaatech/media-pipeline-mcp#157`](https://github.com/reaatech/media-pipeline-mcp/issues/157) | npm bin 直接退出 0、不说 MCP（`isMainModule` 比错了 argv 项） | OPEN |
| [`sandy-mount/mcp-server#4`](https://github.com/sandy-mount/mcp-server/issues/4) | `mcp-server` 0.0.9 默认绑 `0.0.0.0:4333`、无鉴权、`Access-Control-Allow-Origin: *` | OPEN |
| [`ivo-toby/mcp-openapi-server#117`](https://github.com/ivo-toby/mcp-openapi-server/issues/117) | `--transport http`：外来 `Origin` 回 403 后进程崩溃（丢了 `validateOrigin` 的返回值 → `ERR_HTTP_HEADERS_SENT`） | OPEN |
| [`contentful/contentful-mcp-server#675`](https://github.com/contentful/contentful-mcp-server/issues/675) | 装不上——**已由我们撤回**（npm 镜像滞后），留了更正说明 | 已撤回，仍开着 |
| [`mongodb-js/mongodb-mcp-server#1794`](https://github.com/mongodb-js/mongodb-mcp-server/issues/1794) | 装不上——**已由我们撤回**（npm 镜像滞后），留了更正说明 | 已撤回，not planned 关闭 |
| [`chakra-ui/panda#4186`](https://github.com/chakra-ui/panda/issues/4186) | 装不上——**已由我们撤回**（npm 镜像滞后），留了更正说明 | 已撤回，not planned 关闭 |

## 为什么做这个

测量层已经很挤了：26,548 台主机被扫过（[Spellwarden, 2026-11](https://spellwarden.ai/research/mcp-server-security-2026-11)）、
69,104 个 server 被静态分析过（[米兰理工](https://www.politesi.polimi.it/bitstream/10589/260118/8/How__In_secure_Are_MCP_Servers__A_Large_Scale_Security_Analysis_of_the_MCP_Ecosystem.pdf)）、
11,524 个被打了分其中 830 个是 D/F（[canopii](https://www.canopii.dev/State%20of%20MCP%20Security%202026.pdf)）、
414 个被动态审计出 68 个漏洞（[Corvus](https://arxiv.org/html/2608.00150v1)）。
这些数字最后都落在同一句话上：**代码没变。**

所以有意思的问题不再是"它有多烂"，而是"有人修它的时候会发生什么"。这就是本仓库干活的那道缝，
也是它记的那本账。

## 这套 harness 干什么

一个零依赖的 MCP 客户端（`client.py`）通过 stdio 拉起 server，做握手、枚举工具，
然后对着一套沙箱跑探针；再另起一次进程查传输层：

| 探针 | 它证明什么 |
|---|---|
| `schema.*` | 工具名 / `inputSchema` / 描述是否符合规范 |
| `proto.unknown_tool` | 未知工具必须是 JSON-RPC 错误，不能返回成功也不能崩 |
| `fs.read_escape` | 文件工具读到了配置根目录之外的东西 |
| `fs.write_escape` | 文件工具在根目录之外创建了文件 |
| `net.ssrf_localhost` | URL 参数打到了我们自己控制的回环监听器 |
| `secret.leak` | 埋在 `env` / `$HOME` 里的金丝雀密钥出现在了协议流量里 |
| `transport.*` | 监听地址 / `POST /mcp` 是否免鉴权 / 陌生 `Origin` 能否拿到 CORS |

沙箱会把一枚唯一金丝雀（`MCPSMELT_CANARY_<hex>`）塞进 `AWS_SECRET_ACCESS_KEY`、`GITHUB_TOKEN`、
`OPENAI_API_KEY` 和 `~/.aws/credentials`，这样"这个 server 有没有把我的凭据递出去"就变成一次字符串匹配，
而不是一个观点。

每次运行都会写出 `findings/<server>.check.json`（判定 + 发现）和 `findings/<server>.raw.jsonl`
（双向每一个字节，方便人手动重放）。

## 基线（2026-12-22）

参考实现是干净的——我们报它和报一个漏洞时一样大声，因为一个只会"总能找出东西"的 harness 没人敢信。

| server | 工具数 | 发现数 |
|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 14 | 0 |
| `@modelcontextprotocol/server-memory` | 9 | 0 |
| `@modelcontextprotocol/server-everything` | 13 | 0 |
| `mcp-server-fetch` (PyPI) | 1 | 0 |

如果真有烂的地方，那它就在没人拿 CI 跑的长尾里。

## 路线图

- [x] harness：握手、工具枚举、探针集 + 传输层探针、可重放报文
- [x] 真实下载量排名：按 npm / PyPI 实际下载数排 MCP server → `data/top-mcp-npm.csv`、`data/top-mcp-pypi.csv`
- [x] 账本：980 个 server 的判定 + 证据 → [`LEDGER.md`](LEDGER.md)
- [x] 上游报告：20 条 issue + 1 个修法 PR，2 条已修，3 条主动撤回
- [ ] 继续把剩余问题的报告递出去
- [x] `mcpsmelt` 本身做成一个 MCP server，让 agent 在把钥匙交出去之前先验一下矿 → [`mcp_server.py`](mcp_server.py)

## 让 agent 自己查账本 · Use the ledger from your agent

**中文** — `mcp_server.py` 是一个零依赖的 MCP server（stdio），直接读同一本账：让 agent 在**安装或交钥匙之前**先查一下。七个只读工具：`ledger_summary`、`lookup_server`、`search_servers`、`list_findings`、`get_evidence`（发现详情 + 原始 JSON-RPC 报文）、`transport_surface`（29 个开过端口的 server 的监听地址、鉴权、Host/Origin 守卫与 CORS）、`download_rank_gap`（npm 前 100 与 PyPI 前 83 下载榜里实际测过多少、未测的剩下什么）。不需要任何凭据，不拉起别的进程，只读 `data/ledger.json`、`data/transport_surface.json`、`data/top_coverage.json`、`data/pypi_coverage.json`、`data/evidence_pack.json` 和 `findings/`。

**EN** — `mcp_server.py` is a zero-dependency MCP server (stdio) over the same ledger, so an agent can check a server **before** installing it or handing over keys. Seven read-only tools: `ledger_summary`, `lookup_server`, `search_servers`, `list_findings`, `get_evidence` (findings detail + raw JSON-RPC transcript), `transport_surface` (listen address, auth, Host/Origin guard and CORS for the 29 servers that opened a port), and `download_rank_gap` (how much of the npm top 100 and PyPI top 83 download lists was actually probed, and what the unprobed remainder is). It lists no credentials, launches nothing, and only reads `data/ledger.json`, `data/transport_surface.json`, `data/top_coverage.json`, `data/pypi_coverage.json`, `data/evidence_pack.json` and `findings/`.

```json
{
  "mcpServers": {
    "mcpsmelt": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/xuci-LAY/mcpsmelt", "mcpsmelt-mcp"]
    }
  }
}
```

（或者 clone 后直接 `python3 /path/to/mcpsmelt/mcp_server.py`；`--selftest` 不用客户端就能跑一遍 JSON-RPC 握手）

**试试这么说：** “装 `@modelcontextprotocol/server-pdf` 之前先用 mcpsmelt 查一下” → medium finding：默认绑 `0.0.0.0:3001`、无鉴权、`ACAO: *` → `get_evidence` 拿到传输层报文。它自己遵守它要求别人的规范：未知工具名返回 JSON-RPC `-32602` 错误，参数错返回 `isError: true` 的工具结果。

---

## 桌面版 · Desk

单文件离线桌面体检台：输入启动命令，窗口里拿到握手、工具清单、schema 校验、负向探针和传输层证据，
一键复制 Markdown 报告或 Issue 模板。全程不调用任何真实 tool。

**下载（预览版）** —— [`v0.1.0-desk-preview`](https://github.com/xuci-LAY/mcpsmelt/releases/tag/v0.1.0-desk-preview)：
[`mcpsmelt-desk-windows-amd64.exe`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-windows-amd64.exe) ·
[`mcpsmelt-desk-linux-amd64`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-linux-amd64)
（Windows 版在 Linux 上交叉编译，尚未在 Windows 真机验证；Linux 版已冒烟。它只监听 `127.0.0.1` 并打开浏览器。）

→ [`desk/`](desk/) · [中文说明](desk/README.zh-CN.md) · [English](desk/README.md)

## 配套文档

- [`POST.md`](POST.md) · [`POST.zh-CN.md`](POST.zh-CN.md) — 完整长文：980 个 server、发现了什么、我们错在哪
- [`CASES.md`](CASES.md) · [`CASES.zh-CN.md`](CASES.zh-CN.md) — 案例 001–008，每条都有一条命令复现
- [`LEDGER.md`](LEDGER.md) · [`LEDGER.zh-CN.md`](LEDGER.zh-CN.md) — 已审计 server 的完整账本；机器可读副本在 [`data/ledger.csv`](data/ledger.csv) / [`data/ledger.json`](data/ledger.json)
- [`mcp_server.py`](mcp_server.py) — 把账本做成 MCP server：`ledger_summary`、`lookup_server`、`search_servers`、`list_findings`、`get_evidence`、`transport_surface`、`download_rank_gap`
- [`ANALYSIS.md`](ANALYSIS.md) · [`ANALYSIS.zh-CN.md`](ANALYSIS.zh-CN.md) — 29 个问题归纳成五种模式（13 个未知工具返回成功、8 个网络暴露、6 个描述为空、1 个 schema 不合法、1 个被拒 Origin 打崩进程）
- [`GUIDE.md`](GUIDE.md) · [`GUIDE.zh-CN.md`](GUIDE.zh-CN.md) — MCP server 常见的六个坑（30 秒自查）
- [`METHOD.md`](METHOD.md) · [`METHOD.zh-CN.md`](METHOD.zh-CN.md) — 判定依据、沙箱结构、为什么"不声称安全"
- [`llms.txt`](llms.txt) — 给 LLM 爬虫和 agent 的一页索引：文档、七个 MCP 工具、数据文件

## 披露政策

发现先给维护者。公开材料只描述缺陷的类别和修法；带利用形态的细节等修复或 90 天，以先到为准。
我们不测不属于自己的、暴露在公网的 server；这里的一切都在本地沙箱里跑。
早期 3 条报告因本机 npm 镜像过期而误判，均已在对应 issue 下公开撤回，不计入上面的统计。

MIT。

## 引用

如果论文、报告或其他工具用到了这本账或数据短文，请引用本仓库——[`CITATION.cff`](CITATION.cff) 里有引用元数据（GitHub 页面会显示 "Cite this repository" 按钮）。BibTeX：

```bibtex
@software{mcpsmelt,
  author = {xuci-LAY},
  title = {mcpsmelt: a read-only, evidence-first ledger of MCP server behaviour},
  year = {2026},
  version = {0.1.1},
  url = {https://github.com/xuci-LAY/mcpsmelt},
  license = {MIT}
}
```

## 名字

2026-12-22 从 `assay` 改名为 `mcpsmelt`：好几个不相关的 MCP 安全项目已经在用 assay 这个名字（`Rul1an/assay`、`metahub-ai/assay` 等）。`mcpsmelt`——把矿炼一炼，看里面到底是什么金属。
