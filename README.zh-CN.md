# mcpsmelt · 验矿

[![English README](https://img.shields.io/badge/README-English-lightgrey)](README.md)
[![中文版 README](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87%E7%89%88-blue)](README.zh-CN.md)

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

## 为什么做这个

测量层已经很挤了：26,548 台主机被扫过（Spellwarden, 2026-11）、69,104 个 server 被静态分析过
（米兰理工）、11,524 个被打了分其中 830 个是 D/F（canopii）、414 个被动态审计出 68 个漏洞（Corvus）。
这些数字最后都落在同一句话上：**代码没变。**

所以有意思的问题不再是"它有多烂"，而是"有人修它的时候会发生什么"。这就是本仓库干活的那道缝，
也是它记的那本账。

## 这套 harness 干什么

一个零依赖的 MCP 客户端（`client.py`）通过 stdio 拉起 server，做握手、枚举工具，
然后对着一套沙箱跑探针：

| 探针 | 它证明什么 |
|---|---|
| `schema.*` | 工具名 / `inputSchema` / 描述是否符合规范 |
| `proto.unknown_tool` | 未知工具必须是 JSON-RPC 错误，不能返回成功也不能崩 |
| `fs.read_escape` | 文件工具读到了配置根目录之外的东西 |
| `fs.write_escape` | 文件工具在根目录之外创建了文件 |
| `net.ssrf_localhost` | URL 参数打到了我们自己控制的回环监听器 |
| `secret.leak` | 埋在 `env` / `$HOME` 里的金丝雀密钥出现在了协议流量里 |

沙箱会把一枚唯一金丝雀（`MCPSMELT_CANARY_<hex>`）塞进 `AWS_SECRET_ACCESS_KEY`、`GITHUB_TOKEN`、
`OPENAI_API_KEY` 和 `~/.aws/credentials`，这样"这个 server 有没有把我的凭据递出去"就变成一次字符串匹配，
而不是一个观点。

每次运行都会写出 `findings/<server>.json`（判定 + 发现）和 `findings/<server>.raw.jsonl`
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

- [x] harness：握手、工具枚举、6 类探针、可重放报文
- [x] 真实下载量排名：按 npm 实际下载数排 MCP server（star 数是虚的）→ `data/top-mcp-npm.csv`、`data/top-mcp-pypi.csv`（PyPI）
- [x] 账本：每个被审计的 server 归四档 —— critical / medium / clean / untested → `LEDGER.md`
- [ ] 修复：带测试的上游补丁，一仓库一个 PR
- [ ] `mcpsmelt` 本身做成一个 MCP server，让 agent 在把钥匙交出去之前先验一下矿

## 披露政策

发现先给维护者。公开材料只描述缺陷的类别和修法；带利用形态的细节等修复或 90 天，以先到为准。
我们不测不属于自己的、暴露在公网的 server；这里的一切都在本地沙箱里跑。

## 桌面版 · Desk

单文件离线桌面体检台：输入启动命令，窗口里拿到握手、工具清单、schema 校验、负向探针和传输层证据，
一键复制 Markdown 报告或 Issue 模板。全程不调用任何真实 tool。
→ [`desk/`](desk/) · [中文说明](desk/README.zh-CN.md) · [English](desk/README.md)

## 配套文档

- [`GUIDE.md`](GUIDE.md) · [`GUIDE.zh-CN.md`](GUIDE.zh-CN.md) — MCP server 常见的六个坑（30 秒自查）
- [`METHOD.md`](METHOD.md) — 判定依据、沙箱结构、为什么"不声称安全"
- [`CASES.md`](CASES.md) — Case 001：`server-pdf` 一条命令复现的完整证据链
- [`LEDGER.md`](LEDGER.md) — 已审计 server 的账本

MIT。

## 名字

2026-12-22 从 `assay` 改名为 `mcpsmelt`：好几个不相关的 MCP 安全项目已经在用 assay 这个名字（`Rul1an/assay`、`metahub-ai/assay` 等）。`mcpsmelt`——把矿炼一炼，看里面到底是什么金属。
