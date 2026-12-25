# `initialize` 声明了什么——一半 server 只提供 `tools`

每个 MCP 会话的第一条消息是客户端的 `initialize`，server 的回答里带着它的 `protocolVersion` 和一张 `capabilities` 表。这张表是 server 自己声明提供什么：tools、resources、prompts、logging、completions、extensions。在我们记录里答复了 `initialize` 的 544 个 server 上（`data/capability_surface.json`，读自保存的 `initialize` 结果，只看声明）。

## 协议版本

| 回答 | server 数 | 占比 |
|---|---:|---:|
| `2025-06-18` | 506 | 93.0% |
| `2024-11-05` | 36 | 6.6% |
| `2025-03-26` | 2 | 0.4% |

几乎每个 server 都用当前版本的规范作答。那 36 个停在 `2024-11-05` 的，是"自首个公开规范以来没再动过"的尾巴。

## 能力表声明了什么

| 能力 | server 数 | 占 544 的比例 |
|---|---:|---:|
| `tools` | 544 | 100.0% |
| `resources` | 205 | 37.7% |
| `prompts` | 154 | 28.3% |
| `logging` | 48 | 8.8% |
| `completions` | 32 | 5.9% |
| `extensions` | 31 | 5.7% |
| `experimental` | 17 | 3.1% |

- **289 个 server（53.1%）只声明了 `tools`，别的没有。** 中位的 MCP server 就是一个工具分发器：名字、schema、调用。
- `resources` 和 `prompts` 分别只有约三分之一和四分之一声明——规范花最多篇幅写的两组能力，实践里是可选附加项。
- 野外的 `extensions` 主要是两个标识：`io.modelcontextprotocol/skills`（14 个 server）和 `io.modelcontextprotocol/ui`（14 个），其次是 `io.modelcontextprotocol/tasks`（6 个），以及各 1 个的 `openai/settings`、`openai/mentions`。

## 为什么这不是缺陷报告

- 能力是自愿声明的。只需要工具的 server 就该只声明 `tools`；没有 `resources` 块不是缺口，是一个回答。
- 探针只列工具、读 `initialize` 结果，并不实际调用 resources 或 prompts，所以这里数的是**声明**，不是某项能力被使用时的表现。
- 能力表还会长厂商自有键：规范允许额外字段，本样本别处也有 105 次非标准注解键的用法（见 [注解笔记](readonly-hint-is-a-self-report.zh-CN.md)）。这里只数规范里点名的那几组。

## 如果你在写 MCP server

1. 声明什么就实现什么，实现什么才声明什么——声明了 `resources` 却没有处理函数，比不声明更糟，因为客户端会真的来调用。
2. 如果你的 server 自 `2024-11-05` 后没改过 `protocolVersion`，这个字段是免费升级：核对过规范改动后，改成回答 `2025-06-18`。
3. 如果你的价值主要在 resources 或 prompts，也在 `instructions` 里说清楚——只读工具名的客户端会把它当成纯工具 server。

## 复现

```bash
python3 capability_surface.py    # -> data/capability_surface.json
```

读取 1,001 份检查记录对应的 `findings/*.raw.jsonl`。上面每个计数都在 `data/capability_surface.json` 里。

— [English](what-initialize-declares.md) · [账本](../LEDGER.md) · [分析](../ANALYSIS.md) · [仓库](https://github.com/xuci-LAY/mcpsmelt)
