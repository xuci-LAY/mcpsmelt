# mcpsmelt · 验矿

### 你装的 MCP server 拿了你的钥匙——有人验过它到底干了什么吗？

### Your MCP server holds your keys. Has anyone checked what it actually does?

[![中文版 README](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87%E7%89%88-blue)](README.zh-CN.md)
[![English README](https://img.shields.io/badge/README-English-lightgrey)](README.md)

---

**EN** — Every MCP server you install gets your files, your shell, your database and your API
keys. There are tens of thousands of them, and almost nobody tests what they actually *do*.
The reports that exist stop at a grade; the code ships unchanged.

**中文** — 你装的每一个 MCP server，都拿到了你的文件、你的 shell、你的数据库和你的 API key。
这样的 server 有好几万个，几乎没人测过它们到底**干了什么**。现有的报告都停在"打个分"，
然后代码一行没改就继续发了。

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

**EN** — The measurement layer is already crowded: 26,548 hosts surveyed (Spellwarden,
2026-11), 69,104 servers statically analysed (Politecnico di Milano), 11,524 servers graded
with 830 D/F (canopii), 414 dynamically audited with 68 vulnerabilities (Corvus). Every one
of those numbers ends the same way: *the code didn't change*. So the question is no longer
"how bad is it" — it's "what happens when someone fixes it". That's the gap this repo works
in, and the ledger it keeps.

**中文** — 测量层已经很挤了：26,548 台主机被扫过（Spellwarden, 2026-11）、69,104 个 server
被静态分析过（米兰理工）、11,524 个被打了分其中 830 个是 D/F（canopii）、414 个被动态审计出
68 个漏洞（Corvus）。这些数字最后都落在同一句话上：**代码没变。** 所以有意思的问题不再是
"它有多烂"，而是"有人修它的时候会发生什么"。这就是本仓库干活的那道缝，也是它记的那本账。

---

## 这套 harness 干什么 · What the harness does

**EN** — A dependency-free MCP client (`client.py`) spawns a server over stdio, performs the
handshake, enumerates tools, then runs probes against a sandbox. The sandbox plants a unique
canary (`MCPSMELT_CANARY_<hex>`) as `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN`, `OPENAI_API_KEY`,
and in `~/.aws/credentials`, so "did this server hand my credentials to something else"
becomes a string match rather than an opinion. Every run writes `findings/<server>.json`
(verdict + findings) and `findings/<server>.raw.jsonl` (every byte in both directions, so a
human can replay it).

**中文** — 一个零依赖的 MCP 客户端（`client.py`）通过 stdio 拉起 server，做握手、枚举工具，
然后对着一套沙箱跑探针。沙箱会把一枚唯一金丝雀（`MCPSMELT_CANARY_<hex>`）塞进
`AWS_SECRET_ACCESS_KEY`、`GITHUB_TOKEN`、`OPENAI_API_KEY` 和 `~/.aws/credentials`，
这样"这个 server 有没有把我的凭据递出去"就变成一次字符串匹配，而不是一个观点。
每次运行写出 `findings/<server>.json`（判定 + 发现）和 `findings/<server>.raw.jsonl`
（双向每一个字节，方便人手动重放）。

| probe | 它证明什么 |
|---|---|
| `schema.*` | tool name / `inputSchema` / description conformance · 工具定义是否合规 |
| `proto.unknown_tool` | unknown tool must be a JSON-RPC error, not a success or a crash · 未知工具必须报错 |
| `fs.read_escape` | a file tool reading outside its configured root · 读到了根目录外 |
| `fs.write_escape` | a file tool creating a file outside its root · 在根目录外写了文件 |
| `net.ssrf_localhost` | a URL argument reaching a loopback listener we control · URL 打到了本地回环 |
| `secret.leak` | a canary key planted in `env` / `$HOME` showing up in protocol traffic · 金丝雀出现在流量里 |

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

- [x] harness: handshake, tool enumeration, 6 probe families, replayable transcripts · 握手、枚举、6 类探针、可重放报文
- [x] ranking: the most-installed MCP servers by real download counts · 按真实下载量排名 → `data/top-mcp-npm.csv` (npm), `data/top-mcp-pypi.csv` (PyPI)
- [x] ledger: critical / medium / clean / untested · 账本 → `LEDGER.md`
- [ ] repair: upstream patches with tests, one PR per repo · 带测试的上游补丁
- [ ] `mcpsmelt` as an MCP server, so an agent can check a tool before handing it its keys · 让 agent 先验矿再交钥匙

---

## 桌面版 · Desk app

A single-binary offline desktop check-up bench for the same probes: type a start command, get
handshake, tool list, schema lint, negative probes and transport evidence in a window — then
copy a Markdown report or a GitHub issue template. It never calls a real tool.
→ [`desk/`](desk/) · [English](desk/README.md) · [中文](desk/README.zh-CN.md)

单文件离线桌面体检台：输入启动命令，窗口里拿到握手、工具清单、schema 校验、负向探针和传输层证据，
一键复制 Markdown 报告或 Issue 模板。全程不调用任何真实 tool。
→ [`desk/`](desk/)

---

## 文档 · Docs

- [`GUIDE.md`](GUIDE.md) · [`GUIDE.zh-CN.md`](GUIDE.zh-CN.md) — MCP server 常见的六个坑 / six common mistakes MCP servers make
- [`METHOD.md`](METHOD.md) — 判定依据、沙箱结构、为什么"不声称安全" / how verdicts are reached, why we never say "secure"
- [`CASES.md`](CASES.md) — Case 001：`server-pdf`，一条命令复现 / reproducible in one command
- [`LEDGER.md`](LEDGER.md) — 已审计 server 的账本 / the ledger of audited servers
- [`README.zh-CN.md`](README.zh-CN.md) — 完整中文版

## 披露 · Disclosure

**EN** — Findings are reported to maintainers first. Public write-ups describe the class of
defect and the fix; exploit-shaped detail waits for the fix or 90 days, whichever comes
first. We do not test internet-facing servers we do not own; everything here runs locally in
a sandbox.

**中文** — 发现先给维护者。公开材料只描述缺陷的类别和修法；带利用形态的细节等修复或 90 天，
以先到为准。我们不测不属于自己的、暴露在公网的 server；这里的一切都在本地沙箱里跑。

## Name · 名字

**EN** — Renamed from `assay` on 2026-12-22: several unrelated MCP security projects already use that name (`Rul1an/assay`, `metahub-ai/assay`, among others). `mcpsmelt` — smelt the ore, see what metal is actually in it.

**中文** — 2026-12-22 从 `assay` 改名：好几个不相关的 MCP 安全项目已经叫这个名字（`Rul1an/assay`、`metahub-ai/assay` 等）。`mcpsmelt`——把矿炼一炼，看里面到底是什么金属。

MIT.
