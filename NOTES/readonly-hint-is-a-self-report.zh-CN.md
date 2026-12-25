# readOnlyHint 是自述，不是事实

这个月有三条客户端侧的 bug 报告形状相同：工具同时带着 `readOnlyHint: true` 和 `destructiveHint: true` 到达，客户端信了那个讨好人的。

- `agentscope-ai/agentscope#5044` — MCPTool 把 `readOnlyHint=True` 与 `destructiveHint=True` 互相矛盾的工具当成只读
- `openai/codex#68412` — 不可信 server 的 `readOnlyHint: true` 跳过了审批
- `pydantic/pydantic-ai#20010` — `is_read_only` 忽略了 `destructiveHint: True`

于是我们向原始报文问了一个很窄的问题：线上实际带的是什么呢？541 个 server、20,334 个工具，全部来自 `findings/` 里已存的 `tools/list`（`data/annotation_plausibility.json`）。

## 矛盾不在报文里

| `readOnlyHint` | 工具数 | 占比 |
|---|---:|---:|
| `true` | 6,577 | 32.3% |
| `false` | 5,201 | 25.6% |
| 缺失 | 8,556 | 42.1% |

- **0 个工具、0 个 server 同时发出 `readOnlyHint: true` 与 `destructiveHint: true`。** `readOnlyHint` 为 `true` 时，`destructiveHint` 在 4,798 个工具上是显式的 `false`，在 1,779 个工具上省略。
- 所以那几条报告里的矛盾组合并不是抽样 server 说出来的。它仍可能在之后被造出来——客户端补默认注解、从 server 配置继承，或合并用户设置——那些 issue 谈的正是这一层。我们的样本是下载量最高的一批，不是全部 MCP server。

剩下的问题更微妙：当一个工具确实写了 `readOnlyHint: true`，客户端该信到什么程度？

## 拿 hint 对名字

这个检查很粗，也说在前头：取工具名的第一个词，与固定的读动词表和写/产生动词表对照。

- 在标了 `readOnlyHint: true` 的 6,577 个工具里，**3,116** 个以读动词开头（`get` 1,510、`list` 1,082、`search` 131、`read` 48 …），**21** 个以写动词开头，**65** 个以产生动词开头（`generate` 44、`render` 10、`record` 3、`import` 3 …），3,375 个是名词或产品名。
- 也就是说 **32 个 server 的 86 个工具**被标为只读，名字却以写类动词开头：`create_share_checked_evidence`、`set_watermark`、`deployPlan`、`clear_cache`、`merge_queue_info`、`apply_edits`、`login-status`。
- 反方向一样常见：**44 个 server 的 249 个工具**写着 `readOnlyHint: false`，名字却以读动词开头（`resolve_claim_contradiction`、`describe_media`、`convert_knowledge_source_to_facts`、`test_channel_connection`）。
- 而且 **42.1% 的工具完全没有 `readOnlyHint`**——靠这个注解决定是否弹确认框的客户端，每五个工具里就有两个无字可读。

## 按下载量看

接上周下载量（`data/annotation_weight.json`，504 个既有下载数又列出工具的 server）：**258 个 server（占下载权重的 88.4%）在至少一个工具上标了 `readOnlyHint: true`，只有 48 个在所有工具上都标了**（占 3.1% 权重）。“只读”通常说的是 server 上的某些工具，不是整个 server。

## 为什么这不是缺陷报告

- 工具名不是规范。`generate_*`、`render_*` 常常是纯函数，会改状态的工具也可能起名词名。被标出的集合里没有一个被真正调用过；hint 与名字不一致只是值得看一眼的理由，不是 finding。
- hint 是 server 对自身的自述。`readOnlyHint: true` 是 server 请求客户端跳过确认框——恰恰是最容易被粗心或过度乐观的作者填错的字段。
- 矛盾计数只覆盖探测中返回了工具列表的 541 个 server，不涉及样本之外的 server，也不涉及某个客户端之后怎么处理这些字段——那要去看上面三条 issue。
- 这里没有任何评分。带证据的 24 条 finding 在 `LEDGER.md`。

## 复现

```bash
python3 annotation_plausibility.py   # -> data/annotation_plausibility.json
python3 annotation_weight.py         # -> data/annotation_weight.json
```

两者都读取 `findings/*.check.json` 与 `*.raw.jsonl`。上面每个计数都在那两个 JSON 文件里。

— [English](readonly-hint-is-a-self-report.md) · [账本](../LEDGER.md) · [分析](../ANALYSIS.md) · [仓库](https://github.com/xuci-LAY/mcpsmelt)
