# 愿意解释自己的 server 里，76% 也给工具打了标签；下载量最大的那批两样都不做

*Mcpsmelt 账本上的一篇短文。下面每个数字都来自探针已经存下的原始 JSON-RPC 报文，可用仓库里的脚本重算。这里没有评分。*

MCP server 在真正被调用任何工具之前，有两种方式向客户端说点什么。一种是 `initialize` 结果里可选的 `instructions` 字符串——按规范，客户端可以把它加进 system prompt。另一种是每个工具上的 `annotations`（`readOnlyHint`、`destructiveHint` 等），让客户端决定这个调用要不要弹确认。

两种都不是必填。所以我们数了一下：谁愿意写。

## 544 个 server 在握手时说了什么

在探针里完成 `initialize` 的 544 个 server 中（1,001 份报文、980 个 server 的账本，`data/instructions_surface.json`）：

- **198 个（36.4%）发了非空的 `instructions`**，346 个（63.6%）什么都没发。
- 这 198 个的中位长度是 **1,247 字符**；四分之一超过 2,211，十分之一超过 4,492。**16 个在 5,000 字符以上**；最长的 `@mastergo/magic-mcp` 有 **46,436** 字符——大约是我们分析里「这不是什么」那节的七倍。
- 这几乎是一个 2025-06-18 时代才养成的习惯：198 个里 193 个的协议版本是 `2025-06-18`，只有 5 个还在 `2024-11-05`。用旧握手开场的 server 似乎没觉得有必要开始发它。
- 文本读起来像操作说明：198 个里 62 个写了 "do not"（另有 11 个写 "don't"），37 个提到 "confirm"，35 个 "token"，22 个 "credential"，18 个 "prompt"，15 个 "secret"，15 个 "permission"。提到 "security" 的只有 **8 个**，"sensitive" **5 个**，"untrusted" **4 个**，"inject" **4 个**，"privacy" **1 个**。（子串计数，不代表安全评价。）

## 两种习惯是绑在一起的

把同一批报文里的 `instructions` 和工具级注解交叉一下：

| | 至少给 1 个工具打注解 | 一个都不打 |
|---|---:|---:|
| 发 `instructions`（198） | 152（76.8%） | 46（23.2%） |
| 不发（346） | 129（37.3%） | 217（62.7%） |

给模型写了一段话的 server，至少标过一个工具的概率是没写者的两倍多一点（76.8% 对 37.3%）。这是两种自愿行为之间的相关，不是因果——也和 `annotation_weight.py` 的下载量加权结果一致：注解投入集中在有维护者琢磨「客户端会怎么用」的 server 上。

## 下载量讲的是另一个故事

把每个 server 接上周下载量（544 个里 507 个有数字，合计 27.2M/周）：

- 发 `instructions` 的 server 占 **3,902,142/周，14.3%**。
- 不发的占 **23,331,320/周，85.7%**。

差距主要来自一个包：`playwright-mcp` 一个就 13.6M/周（占全部权重的 50.1%），而且它不发 `instructions`。去掉它，占比变成 **28.7%**——对一段出现在 36% server 里的文本来说，仍不到下载量三分之一的权重。有 instructions 的 server 里，流量最高的都是常规面孔（mcp-proxy-for-aws 424,870；@zereight/mcp-gitlab 271,298；mcp-grafana 190,978；@azure/mcp 185,061；@supabase/mcp-server-supabase 179,937）。最长的说明则坐在小包上：46k 字符挂在 2,846/周 的 server 上，23.6k 在 @microsoft/clarity-mcp-server（20,918/周），16.9k 在 infranodus-mcp-server（2,291/周）。

把两份分析放在一起，一句话：**声明式元数据集中在规模较小、自己选择去写的 server 上，而承载了大部分安装量的 server 声明得最少。** 不过两种元数据会分开：`playwright-mcp`（13.6M/周）25 个工具全都带注解——25 个都有 `openWorldHint:true`，18 个 `readOnlyHint:false`/`destructiveHint:true`，另 7 个反过来——它只是从不发 `instructions`。所以 14.3% 这个数字只针对 prompt 层字段；工具提示的加权视图在 `data/annotation_weight.json`。

## 为什么这不是缺陷报告

- `instructions` 是可选的，规范没设长度上限，也没规定内容。不发是合法选择；发 46 KB 也合法，只是客户端把它粘进 system prompt 的话，每一轮对话都要为它付 token。
- 关键词是转小写后的子串计数。它不声称一个好 server 里「该不该出现 security」。
- 下载量是包的周安装量，一个包可以装一次用很多个会话。这里的加权分母 507 个 server 与 `annotation_weight.json` 的 504 个略有不同，因为这份从所有完成 `initialize` 的 server 起算，而不是只看返回了工具列表的。
- 上面没有任何一句说某个 server 不安全。24 个带证据的 findings 在 `LEDGER.md`；这篇短文只谈声明出来的元数据。

## 复现

```bash
python3 instructions_surface.py   # -> data/instructions_surface.json
python3 annotation_weight.py      # -> data/annotation_weight.json
python3 capability_surface.py     # -> data/capability_surface.json
python3 tool_surface.py           # -> data/tool_surface.json
```

所有输入都是 `check.py` 抓到的 `findings/*.raw.jsonl` 行；「server X 发了这段」可以直接在该 slug 的文件里 grep 核对。

— [English](annotations-and-instructions.md) · [账本](../LEDGER.zh-CN.md) · [分析](../ANALYSIS.zh-CN.md) · [仓库](https://github.com/xuci-LAY/mcpsmelt)