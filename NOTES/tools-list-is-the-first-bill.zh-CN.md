# 工具清单是第一笔账单——5 个 server 的 `tools/list` 超过 1 MB

模型要挑工具，得先把整份目录交给它。宿主每开一个会话调一次 `tools/list`，之后每轮都把工具定义再送给模型。在同样那 541 个列出了工具面的 server（20,334 个工具）里，`tools` 数组压成紧凑 JSON 后从几 KB 到 2.26 MB 不等（`data/list_payload.json`、`data/tool_surface.json`——只看声明，什么都没调用）。

## 一份目录有多重

| `tools/list` 载荷（紧凑 JSON） | 字节数 |
|---|---:|
| p25 | 4,780 |
| 中位数 | 18,882 |
| p75 | 59,505 |
| 均值 | 67,681 |
| p90 | 145,984 |
| 最大（sempiternal-mcp） | 2,264,974 |

- 中位数的 server **15 个工具 18.9 KB**，是正常大小。
- **82 个 server（15.2%）超过 100 KB，5 个超过 1 MB：**`sempiternal-mcp` 2.26 MB / 143 个工具、`sequenzy__mcp` 1.46 MB / 359、`apick-mcp` 1.10 MB / 725、`spacefast-mcp` 1.07 MB / 584、`@softeria/ms-365-mcp-server` 1.05 MB / 203。
- 小的一端很便宜：187 个 server（34.6%）在 8 KiB 以内，共 1,004 个工具；343 个（63.4%）在 32 KiB 以内，共 4,044 个工具。**账都集中在少数几份清单上。**

## 工具也集中在那几份清单里

- 每个 server 的工具数：p25 为 6，中位数 15，p75 为 37，p90 为 75，p99 为 311，最大 966（`velaro-mcp-server`）。
- **40 个 server（7.4%）声明了 100 个以上工具，合计 9,721 个工具——占全部 20,334 个的 47.8%。**
- 另一头，129 个 server（23.8%）声明 5 个或更少。
- 数量榜前排：`velaro-mcp-server` 966、`apick-mcp` 725、`angelogiacco__elevenlabs-mcp-server` 620、`spacefast-mcp` 584、`sequenzy__mcp` 359、`loopctl-mcp-server` 340、`doit` 311、`aibtc__mcp-server` 306、`anychat-ai__mcp` 288、`avallon-labs-mcp` 255。
- 3 个 server 里出现 12 个重复的工具名——同一份清单里两个工具同名，模型没法区分。

## 字节花在哪

- 只有 79 个工具（0.39%）的描述为空，分布在 6 个 server：`ghost-mcp`、`node-red-mcp-server`、`regle__mcp-server`、`rsdoctor__mcp-server`、`simple-loki-mcp`、`wikipedia-mcp`。
- 非空工具描述：中位数 196 个字符（p25 82，p75 399）；1,789 个工具不足 40 个字符，7,072 个不足 120 个。
- 参数描述：67,845 条非空字符串，中位数 52 个字符（p25 30，p75 91，p90 160）；25,914 条不超过 40 个字符。
- 所以大清单的重量来自描述文字加 schema 结构——光 schema 一侧就有 81,041 个顶层参数（见 [schema 笔记](schema-is-what-the-model-reads.zh-CN.md)）。清单变大是因为工具多，不是因为单个工具格外啰嗦。

## 为什么这不是缺陷报告

- 这里数的是 `tools/list` **声明**了什么。没有调用任何工具，清单大也不是缺陷：包了 700 个接口的 server 完全可以合理地暴露 725 个工具，从 OpenAPI 文档生成的清单本来就会带着整个接口面。
- 也不等于模型一定看到全部：宿主可以过滤、用协议的游标分页或按需加载工具。这个数字是"什么都不做"的宿主必须一次性接住的量。
- 字节数取决于 server 自己的 JSON 编码器（紧凑还是带缩进空白）；体积是成本代理，不是质量或安全评分。

## 如果你在写 MCP 工具

1. 量一下自己的清单：跑起 server，调 `tools/list`，把 `tools` 数组压成紧凑 JSON。超过 32 KiB 就问一句：是不是每个工具都必须在默认会话里列出来。
2. 如果工具是从 API 描述生成的，宁可给一个精选子集或分组 server，而不是每个接口一个工具；这个样本里 40 个 server 就占了全部工具的一半。
3. 同一份清单里的重复工具名是免费的修复——这个样本里有 3 个 server 中招。

## 复现

```bash
python3 list_payload.py    # -> data/list_payload.json
python3 tool_surface.py    # -> data/tool_surface.json
```

读取 541 份 `tools/list` 记录对应的 `findings/*.check.json` + `*.raw.jsonl`。上面每个计数都在两个 JSON 文件里。

— [English](tools-list-is-the-first-bill.md) · [账本](../LEDGER.md) · [分析](../ANALYSIS.md) · [仓库](https://github.com/xuci-LAY/mcpsmelt)
