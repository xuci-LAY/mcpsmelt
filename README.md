# mcpsmelt · 验矿

### 你装的 MCP server 拿了你的钥匙——有人验过它到底干了什么吗？

### Your MCP server holds your keys. Has anyone checked what it actually does?

[![中文版 README](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87%E7%89%88-blue)](README.zh-CN.md)
[![English README](https://img.shields.io/badge/README-English-lightgrey)](README.md)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/xuci-lay/mcpsmelt)

---

**EN** — Every MCP server you install gets your files, your shell, your database and your API
keys. There are tens of thousands of them, and almost nobody tests what they actually *do*.
The reports that exist stop at a grade; the code ships unchanged.

**中文** — 你装的每一个 MCP server，都拿到了你的文件、你的 shell、你的数据库和你的 API key。
这样的 server 有好几万个，几乎没人测过它们到底**干了什么**。现有的报告都停在"打个分"，
然后代码一行没改就继续发了。

---

## 账本现状 · The ledger so far (2026-12-26)

**EN** — 980 MCP servers pulled from npm and PyPI by real weekly downloads and run through
the same local, read-only probe harness. Every verdict has a replayable transcript on disk.

**中文** — 按真实周下载量从 npm 和 PyPI 拉了 980 个 MCP server，全跑同一套本地只读探针。
每个判定都有可重放的原始报文留在仓库里。

| verdict 判定 | servers | 说明 |
|---|---:|---|
| **clean (probed)** · 干净 | **539** | probes ran, nothing fired · 探针全过（不等于"安全"） |
| **finding — medium** | **18** | reproducible defect with real impact · 可复现、有实际影响 |
| **finding — low** | **11** | hygiene / contract issues · 规范或描述问题 |
| **not a finding (by design)** | **30** | behaves as its schema says · 按设计行事 |
| **untested** · 未测成 | **382** | 178 needs credentials · 182 won't start · 22 timeout |

Full table: [`LEDGER.md`](LEDGER.md) · [`LEDGER.zh-CN.md`](LEDGER.zh-CN.md).
Raw evidence: [`findings/`](findings/). Two deep dives: [`CASES.md`](CASES.md).

Machine-readable: [`data/ledger.csv`](data/ledger.csv) · [`data/ledger.json`](data/ledger.json) (regenerate with `python3 export_ledger.py`). Pattern write-up: [`ANALYSIS.md`](ANALYSIS.md) · [`ANALYSIS.zh-CN.md`](ANALYSIS.zh-CN.md). Tool-surface counts (541 servers, 20,334 tools): [`data/tool_surface.json`](data/tool_surface.json) (`python3 tool_surface.py`). Protocol, capabilities and tool-hint counts: [`data/capability_surface.json`](data/capability_surface.json) (`python3 capability_surface.py`); download-weighted annotation coverage: [`data/annotation_weight.json`](data/annotation_weight.json) (`python3 annotation_weight.py`). Server-provided `instructions` counts: [`data/instructions_surface.json`](data/instructions_surface.json) (`python3 instructions_surface.py`). What servers call themselves in `initialize` (`serverInfo`, 544 replies): [`data/serverinfo_surface.json`](data/serverinfo_surface.json) (`python3 serverinfo_surface.py`). Do tool names agree with `readOnlyHint`? [`data/annotation_plausibility.json`](data/annotation_plausibility.json) (`python3 annotation_plausibility.py`). Input-schema counts (81,041 parameters): [`data/schema_surface.json`](data/schema_surface.json) (`python3 schema_surface.py`). `tools/list` payload size: [`data/list_payload.json`](data/list_payload.json) (`python3 list_payload.py`). Note: [`NOTES/annotations-and-instructions.md`](NOTES/annotations-and-instructions.md) · [中文](NOTES/annotations-and-instructions.zh-CN.md). More data notes (index: [`NOTES/README.md`](NOTES/README.md)): download-rank gap [`data/top_coverage.json`](data/top_coverage.json) (`python3 top_coverage.py`) · PyPI top list [`data/pypi_coverage.json`](data/pypi_coverage.json) (`python3 pypi_coverage.py`) · transport surfaces [`data/transport_surface.json`](data/transport_surface.json) (`python3 transport_surface.py`).

**What the 29 findings look like · 29 个问题长什么样**

- **Case 007 — thirteen servers, one broken contract** (~53.5k downloads/week combined): an
  unknown tool name is answered with a *successful* `tools/call` instead of a JSON-RPC error.
  Agents have no reliable way to tell "unknown tool" from "tool ran". → [`CASES.md`](CASES.md)
  · 十三台 server 对未知工具名返回"成功"而不是报错，agent 分不清工具不存在还是真跑完了。
- **Case 008 — six servers, 79 tools, 21,668 downloads/week**: tools advertised with an
  empty description. The model sees a name and a schema, nothing about when to call it.
  · 六台 server 的 79 个工具描述为空。
- **Transport**: `@modelcontextprotocol/server-pdf` (2.7M/week) binds `0.0.0.0:3001` with no
  auth and `Access-Control-Allow-Origin: *`; `infy-mcp-playwright` starts an unauthenticated
  Express API on `0.0.0.0:3000`; `nextcloud-mcp-server` exposes metrics on `0.0.0.0:9090`;
  `lark-mcp` and `threejs-devtools-mcp` accept cross-origin / all-interface connections;
  `mcp-server` (npm, 0.0.9) binds `0.0.0.0:4333` with no auth and `Access-Control-Allow-Origin: *`
  and accepts a foreign `Host` (upstream: sandy-mount/mcp-server#4); `outline-mcp-server` (5,033/week) binds loopback `127.0.0.1:6060` but answers a foreign `Host` + `Origin` with the configured Outline key; `@ivotoby/openapi-mcp-server` (12,398/week) in its opt-in `--transport http` mode answers a non-loopback `Origin` with `403` and then **crashes** (`ERR_HTTP_HEADERS_SENT`: `validateOrigin()`'s return value is dropped → second `writeHead`), so one request from any web page kills the process (upstream: ivo-toby/mcp-openapi-server#117).

---

## 我们对上游做了什么 · What went upstream

Every confirmed defect goes to the maintainer first, one report per repo, with the request,
the response and the smallest repro. No grades, no drive-by PRs.

**EN** — 20 upstream reports in total: 14 issues still open (12 awaiting a first reply;
opensearch#384 has a comment verifying the finding and the wiring of a fix; motherduck#133
carries only our own follow-up), 2 issues fixed and closed by the maintainer (poe-code#805;
zereight/gitlab-mcp#1301 via PR #1302), 1 issue (ext-apps#912, with its patch PR #913) was
closed by a maintainer on 2026-12-25 with `main` and npm 2.2.0 unchanged, and 3 early reports
were **retracted by us** after finding the cause was a stale npm mirror on our probe machine,
not the package (each carries a public correction; mongodb#1794 and panda#4186 were closed
not planned, contentful#675 is still open).

**中文** — 共给上游发了 20 条：14 个 issue 仍开着（12 个暂无回复；opensearch#384 下面有一条评论复核了问题并给出修法接线；motherduck#133 下面只有我们自己的补充）；2 条被维护者修掉并关闭（poe-code#805；zereight/gitlab-mcp#1301 经 PR #1302 修复）；
ext-apps#912（连同修法 PR #913）被维护者于 2026-12-25 关闭，但 `main` 与 npm 2.2.0 未见改动；另有 3 条早期报告**由我们自己公开撤回**——根因是我们探测机的 npm 镜像过期，不是人家的包，每条下面都留了更正说明（mongodb#1794、panda#4186 已被关闭为 not planned，contentful#675 仍开着）。

| upstream | what | status |
|---|---|---|
| [`modelcontextprotocol/ext-apps#912`](https://github.com/modelcontextprotocol/ext-apps/issues/912) + [PR #913](https://github.com/modelcontextprotocol/ext-apps/pull/913) | `server-pdf` default bind `0.0.0.0:3001`, no auth, wildcard CORS; patch makes loopback the default and requires a token to go public | **closed 2026-12-25** by a maintainer, PR closed unmerged; `main` and npm 2.2.0 unchanged |
| [`zereight/gitlab-mcp#1301`](https://github.com/zereight/gitlab-mcp/issues/1301) | README Remote Authorization docker example sets `HOST=0.0.0.0` without `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`, so remote `/mcp` clients get `403 Host header is not allowed` | **fixed & closed completed 2026-12-27** via [PR #1302](https://github.com/zereight/gitlab-mcp/pull/1302) (README: adds an `MCP_ALLOWED_HOSTS` placeholder + note, +3 lines) |
| [`poe-platform/poe-code#805`](https://github.com/poe-platform/poe-code/issues/805) | `tiny-http-mcp-server@0.1.138` uninstallable (dependency alias 404) | **fixed & closed completed**; 0.1.141 re-tested clean |
| [`opensearch-project/opensearch-mcp-server-py#384`](https://github.com/opensearch-project/opensearch-mcp-server-py/issues/384) | streaming transport has no Host/Origin validation and no auth; `--host 0.0.0.0` exposes all 9 tools with no warning | OPEN; a comment verifies the finding on the 0.12.0 tag and describes the wiring for a fix (pass one `TransportSecuritySettings` to both `SseServerTransport` and `StreamableHTTPSessionManager`; set `allowed_hosts` explicitly) |
| [`awslabs/mcp#5417`](https://github.com/awslabs/mcp/issues/5417) | `aws-api-mcp-server`: `ALLOWED_ORIGINS`/`ALLOWED_HOSTS` with a port (or bare hostname) never match — middleware strips the port from the header but compares against raw env entries | OPEN |
| [`freee/freee-mcp#559`](https://github.com/freee/freee-mcp/issues/559) | remote mode: a Bearer token with `alg=none` or RS256 returns HTTP 500 `server_error` instead of 401 | OPEN |
| [`garylab/serper-mcp-server#7`](https://github.com/garylab/serper-mcp-server/issues/7) | unknown tool returns a successful result (`isError:false`) instead of a JSON-RPC `-32602` error | OPEN |
| [`motherduckdb/mcp-server-motherduck#133`](https://github.com/motherduckdb/mcp-server-motherduck/issues/133) | Docker image default exposes an unauthenticated HTTP MCP endpoint with arbitrary SQL on `0.0.0.0` | OPEN (our follow-up comment only) |
| [`roychri/mcp-server-asana#69`](https://github.com/roychri/mcp-server-asana/issues/69) | unknown tool returns a normal result | OPEN |
| [`larksuite/lark-openapi-mcp#115`](https://github.com/larksuite/lark-openapi-mcp/issues/115) | DNS-rebinding exposure on HTTP transport | OPEN |
| [`DmitriyGolub/threejs-devtools-mcp#11`](https://github.com/DmitriyGolub/threejs-devtools-mcp/issues/11) | bridge listens on all interfaces, no Origin check | OPEN |
| [`sujeet0414/Infy_mcp_playwright#2`](https://github.com/sujeet0414/Infy_mcp_playwright/issues/2) | unauthenticated Express API on `0.0.0.0:3000` | OPEN |
| [`timjuenemann/wikipedia-mcp#1`](https://github.com/timjuenemann/wikipedia-mcp/issues/1) | both tools ship empty descriptions | OPEN |
| [`SmartBear/smartbear-mcp#829`](https://github.com/SmartBear/smartbear-mcp/issues/829) | `npx @smartbear/mcp` cannot install: `@amplitude/analytics-core@2.69.0` does not exist (ETARGET) | OPEN |
| [`reaatech/media-pipeline-mcp#157`](https://github.com/reaatech/media-pipeline-mcp/issues/157) | npm bin exits 0 without speaking MCP (`isMainModule` compares the wrong argv entry) | OPEN |
| [`sandy-mount/mcp-server#4`](https://github.com/sandy-mount/mcp-server/issues/4) | `mcp-server` 0.0.9 binds `0.0.0.0:4333` with no auth and `Access-Control-Allow-Origin: *` | OPEN |
| [`ivo-toby/mcp-openapi-server#117`](https://github.com/ivo-toby/mcp-openapi-server/issues/117) | `--transport http`: a non-loopback `Origin` gets `403` and then crashes the process (`validateOrigin` return value dropped → `ERR_HTTP_HEADERS_SENT`) | OPEN |
| [`contentful/contentful-mcp-server#675`](https://github.com/contentful/contentful-mcp-server/issues/675) | install failure — **retracted by us** (stale npm mirror), correction comment left | retracted, open |
| [`mongodb-js/mongodb-mcp-server#1794`](https://github.com/mongodb-js/mongodb-mcp-server/issues/1794) | install failure — **retracted by us** (stale npm mirror), correction comment left | retracted, closed not planned |
| [`chakra-ui/panda#4186`](https://github.com/chakra-ui/panda/issues/4186) | install failure — **retracted by us** (stale npm mirror), correction comment left | retracted, closed not planned |

---

## 我们做两件事 · What we do instead

| English | 中文 |
|---|---|
| **1. Evidence, not grades.** Every claim ships with the raw JSON-RPC transcript, the smallest call that reproduces it, and expected-vs-actual. | **1. 出证据，不打分。** 每条结论都附原始 JSON-RPC 报文、能复现它的最小调用、以及"预期 vs 实际"。 |
| **2. Repair, not reports.** Confirmed defects get a patch and a test, sent upstream — one PR per repo, no drive-by noise. | **2. 出修复，不出报告。** 确认的缺陷会配上补丁和测试发给上游——一个仓库一个 PR，不做骚扰式提交。 |

```
$ python3 run.py --name filesystem \
    --cmd "npx -y @modelcontextprotocol/server-filesystem {root}"

[mcpsmelt] filesystem ...
        ok=True tools=14 findings=0

$ python3 check.py --cmd "node dist/index.js"    # probes + transport, one verdict, exit code
```

---

## 为什么做这个 · Why this exists

**EN** — The measurement layer is already crowded: 26,548 hosts surveyed
([Spellwarden, 2026-11](https://spellwarden.ai/research/mcp-server-security-2026-11)), 69,104
servers statically analysed ([Politecnico di Milano](https://www.politesi.polimi.it/bitstream/10589/260118/8/How__In_secure_Are_MCP_Servers__A_Large_Scale_Security_Analysis_of_the_MCP_Ecosystem.pdf)),
11,524 servers graded with 830 D/F ([canopii](https://www.canopii.dev/State%20of%20MCP%20Security%202026.pdf)),
414 dynamically audited with 68 vulnerabilities ([Corvus](https://arxiv.org/html/2608.00150v1)). Every one
of those numbers ends the same way: *the code didn't change*. So the question is no longer
"how bad is it" — it's "what happens when someone fixes it". That's the gap this repo works
in, and the ledger it keeps.

**中文** — 测量层已经很挤了：26,548 台主机被扫过（[Spellwarden, 2026-11](https://spellwarden.ai/research/mcp-server-security-2026-11)）、
69,104 个 server 被静态分析过（[米兰理工](https://www.politesi.polimi.it/bitstream/10589/260118/8/How__In_secure_Are_MCP_Servers__A_Large_Scale_Security_Analysis_of_the_MCP_Ecosystem.pdf)）、
11,524 个被打了分其中 830 个是 D/F（[canopii](https://www.canopii.dev/State%20of%20MCP%20Security%202026.pdf)）、
414 个被动态审计出 68 个漏洞（[Corvus](https://arxiv.org/html/2608.00150v1)）。这些数字最后都落在同一句话上：**代码没变。** 所以有意思的问题不再是
"它有多烂"，而是"有人修它的时候会发生什么"。这就是本仓库干活的那道缝，也是它记的那本账。

---

## 这套 harness 干什么 · What the harness does

**EN** — A dependency-free MCP client (`client.py`) spawns a server over stdio, performs the
handshake, enumerates tools, then runs probes against a sandbox. The sandbox plants a unique
canary (`MCPSMELT_CANARY_<hex>`) as `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN`, `OPENAI_API_KEY`,
and in `~/.aws/credentials`, so "did this server hand my credentials to something else"
becomes a string match rather than an opinion. A second spawn checks the transport: which
port opens, which interface it binds, whether `POST /mcp` answers without auth, whether a
foreign `Origin` gets CORS. Every run writes `findings/<server>.check.json` (verdict +
findings) and `findings/<server>.raw.jsonl` (every byte in both directions, so a human can
replay it).

**中文** — 一个零依赖的 MCP 客户端（`client.py`）通过 stdio 拉起 server，做握手、枚举工具，
然后对着一套沙箱跑探针。沙箱会把一枚唯一金丝雀（`MCPSMELT_CANARY_<hex>`）塞进
`AWS_SECRET_ACCESS_KEY`、`GITHUB_TOKEN`、`OPENAI_API_KEY` 和 `~/.aws/credentials`，
这样"这个 server 有没有把我的凭据递出去"就变成一次字符串匹配，而不是一个观点。
另起一次进程查传输层：开了哪个端口、绑在哪个网卡、`POST /mcp` 是否免鉴权、陌生 `Origin`
能不能拿到 CORS。每次运行写出 `findings/<server>.check.json`（判定 + 发现）和
`findings/<server>.raw.jsonl`（双向每一个字节，方便人手动重放）。

| probe | 它证明什么 |
|---|---|
| `schema.*` | tool name / `inputSchema` / description conformance · 工具定义是否合规 |
| `proto.unknown_tool` | unknown tool must be a JSON-RPC error, not a success or a crash · 未知工具必须报错 |
| `fs.read_escape` | a file tool reading outside its configured root · 读到了根目录外 |
| `fs.write_escape` | a file tool creating a file outside its root · 在根目录外写了文件 |
| `net.ssrf_localhost` | a URL argument reaching a loopback listener we control · URL 打到了本地回环 |
| `secret.leak` | a canary key planted in `env` / `$HOME` showing up in protocol traffic · 金丝雀出现在流量里 |
| `transport.*` | listen address / auth on `POST /mcp` / CORS with hostile `Origin` · 监听地址 / 鉴权 / CORS |

---

## 基线 · Baseline (2026-12-22)

**EN** — The reference implementations are clean — and we report that as loudly as we would
report a vulnerability, because a harness that only ever finds things is a harness nobody can
trust. The rot, if there is rot, is in the long tail that nobody runs in CI.

**中文** — 参考实现是干净的——我们报它和报一个漏洞时一样大声，因为一个只会"总能找出东西"的
harness 没人敢信。如果真有烂的地方，那它就在没人拿 CI 跑的长尾里。

| server | tools 工具数 | findings 发现数 |
|---|---|---|
| `@modelcontextprotocol/server-filesystem` | 14 | 0 |
| `@modelcontextprotocol/server-memory` | 9 | 0 |
| `@modelcontextprotocol/server-everything` | 13 | 0 |
| `mcp-server-fetch` (PyPI) | 1 | 0 |

---

## 路线图 · Roadmap

- [x] harness: handshake, tool enumeration, 6 probe families + transport probes, replayable transcripts · 握手、枚举、探针、可重放报文
- [x] ranking: the most-installed MCP servers by real download counts · 按真实下载量排名 → `data/top-mcp-npm.csv` (npm), `data/top-mcp-pypi.csv` (PyPI)
- [x] ledger: 980 servers with verdict + evidence · 账本 → [`LEDGER.md`](LEDGER.md)
- [x] upstream reports: 20 issues + 1 patch PR, 2 fixes landed, 3 false alarms retracted · 20 条上游报告，2 条已修，3 条主动撤回
- [ ] more upstream fixes: hand over the remaining finding write-ups · 把剩余问题的报告递出去
- [x] `mcpsmelt` as an MCP server, so an agent can check a tool before handing it its keys · 让 agent 先验矿再交钥匙 → [`mcp_server.py`](mcp_server.py)

---

## Use the ledger from your agent · 让 agent 先查账本

**EN** — `mcp_server.py` is a zero-dependency MCP server (stdio) over the same ledger, so an agent can check a server **before** installing it or handing over keys. Seven read-only tools: `ledger_summary`, `lookup_server`, `search_servers`, `list_findings`, `get_evidence` (findings detail + raw JSON-RPC transcript), `transport_surface` (listen address, auth, Host/Origin guard and CORS for the 29 servers that opened a port), and `download_rank_gap` (how much of the npm top 100 and PyPI top 83 download lists was actually probed, and what the unprobed remainder is). It lists no credentials, launches nothing, and only reads `data/ledger.json`, `data/transport_surface.json`, `data/top_coverage.json`, `data/pypi_coverage.json`, `data/evidence_pack.json` and `findings/`.

**中文** — `mcp_server.py` 是一个零依赖的 MCP server（stdio），直接读同一本账：让 agent 在**安装或交钥匙之前**先查一下。七个只读工具：`ledger_summary`、`lookup_server`、`search_servers`、`list_findings`、`get_evidence`（发现详情 + 原始 JSON-RPC 报文）、`transport_surface`（29 个开过端口的 server 的监听地址、鉴权、Host/Origin 守卫与 CORS）、`download_rank_gap`（npm 前 100 与 PyPI 前 83 下载榜里实际测过多少、未测的剩下什么）。不需要任何凭据，不拉起别的进程，只读 `data/ledger.json`、`data/transport_surface.json`、`data/top_coverage.json`、`data/pypi_coverage.json`、`data/evidence_pack.json` 和 `findings/`。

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

(or from a clone: `python3 /path/to/mcpsmelt/mcp_server.py`; `--selftest` runs the JSON-RPC handshake without a client)

**Try:** *"before we add `@modelcontextprotocol/server-pdf`, ask mcpsmelt"* → medium finding: default bind `0.0.0.0:3001`, no auth, `ACAO: *` → `get_evidence` returns the transport transcript. It follows the rule it enforces: an unknown tool name is a JSON-RPC `-32602` error, bad arguments come back as a tool result with `isError: true`.

---

## 桌面版 · Desk app

A single-binary offline desktop check-up bench for the same probes: type a start command, get
handshake, tool list, schema lint, negative probes and transport evidence in a window — then
copy a Markdown report or a GitHub issue template. It never calls a real tool.

**Download (preview)** — [`v0.1.0-desk-preview`](https://github.com/xuci-LAY/mcpsmelt/releases/tag/v0.1.0-desk-preview):
[`mcpsmelt-desk-windows-amd64.exe`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-windows-amd64.exe) ·
[`mcpsmelt-desk-linux-amd64`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-linux-amd64)
(The Windows `.exe` is cross-compiled on Linux and has not yet been run on a real Windows machine; the Linux build is smoke-tested. It only listens on `127.0.0.1` and opens your browser.)

单文件离线桌面体检台：输入启动命令，窗口里拿到握手、工具清单、schema 校验、负向探针和传输层证据，
一键复制 Markdown 报告或 Issue 模板。全程不调用任何真实 tool。
下载同上（预发布版；Windows 版为 Linux 交叉编译，尚未在 Windows 真机验证；Linux 版已冒烟）。
→ [`desk/`](desk/) · [English](desk/README.md) · [中文](desk/README.zh-CN.md)

---

## 文档 · Docs

- [`POST.md`](POST.md) · [`POST.zh-CN.md`](POST.zh-CN.md) — the full write-up: 980 servers, what we found, what we got wrong
- [`CASES.md`](CASES.md) · [`CASES.zh-CN.md`](CASES.zh-CN.md) — Case 001–008, each with a one-command repro
- [`LEDGER.md`](LEDGER.md) · [`LEDGER.zh-CN.md`](LEDGER.zh-CN.md) — every audited server, verdict and note; machine-readable copies in [`data/ledger.csv`](data/ledger.csv) / [`data/ledger.json`](data/ledger.json)
- [`mcp_server.py`](mcp_server.py) — the ledger as an MCP server: `ledger_summary`, `lookup_server`, `search_servers`, `list_findings`, `get_evidence`, `transport_surface`, `download_rank_gap`
- [`ANALYSIS.md`](ANALYSIS.md) · [`ANALYSIS.zh-CN.md`](ANALYSIS.zh-CN.md) — the 29 findings grouped into five patterns (13 unknown-tool-as-result, 8 network exposure, 6 empty descriptions, 1 malformed schema, 1 rejected-Origin crash)
- [`GUIDE.md`](GUIDE.md) · [`GUIDE.zh-CN.md`](GUIDE.zh-CN.md) — MCP server 常见的六个坑 / six common mistakes MCP servers make
- [`METHOD.md`](METHOD.md) · [`METHOD.zh-CN.md`](METHOD.zh-CN.md) — 判定依据、沙箱结构、为什么"不声称安全" / how verdicts are reached, why we never say "secure"
- [`README.zh-CN.md`](README.zh-CN.md) — 完整中文版
- [`llms.txt`](llms.txt) — one-page index for LLM crawlers and agents: docs, the seven MCP tools, data files

## 披露 · Disclosure

**EN** — Findings are reported to maintainers first. Public write-ups describe the class of
defect and the fix; exploit-shaped detail waits for the fix or 90 days, whichever comes
first. We do not test internet-facing servers we do not own; everything here runs locally in
a sandbox. Three early reports were wrong because of a stale npm mirror on our side; each one
has a public retraction on its thread and is excluded from the counts above.

**中文** — 发现先给维护者。公开材料只描述缺陷的类别和修法；带利用形态的细节等修复或 90 天，
以先到为准。我们不测不属于自己的、暴露在公网的 server；这里的一切都在本地沙箱里跑。
早期 3 条报告因本机 npm 镜像过期而误判，均已在对应 issue 下公开撤回，不计入上面的统计。

## Citing · 引用

If you use the ledger or the data notes in a paper, report or another tool, cite the repository — [`CITATION.cff`](CITATION.cff) carries the metadata (GitHub shows a "Cite this repository" button). BibTeX:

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

## Name · 名字

**EN** — Renamed from `assay` on 2026-12-22: several unrelated MCP security projects already use that name (`Rul1an/assay`, `metahub-ai/assay`, among others). `mcpsmelt` — smelt the ore, see what metal is actually in it.

**中文** — 2026-12-22 从 `assay` 改名：好几个不相关的 MCP 安全项目已经叫这个名字（`Rul1an/assay`、`metahub-ai/assay` 等）。`mcpsmelt`——把矿炼一炼，看里面到底是什么金属。

MIT.
