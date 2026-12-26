# readOnlyHint is a self-report, not a fact

This month three client-side bug reports have the same shape: a tool arrives with `readOnlyHint: true` and `destructiveHint: true` together, and the client believes the friendly one.

- `agentscope-ai/agentscope#5044` — MCPTool treats tools with contradictory `readOnlyHint=True` and `destructiveHint=True` as read-only
- `openai/codex#68412` — an untrusted server's `readOnlyHint: true` skips approval
- `pydantic/pydantic-ai#20010` — `is_read_only` ignores `destructiveHint: True`

So we asked the transcripts a narrow question: what does the wire actually carry? 541 servers, 20,334 tools, everything from `tools/list` as already saved under `findings/` (`data/annotation_plausibility.json`).

## The contradiction is not on the wire

| `readOnlyHint` | tools | share |
|---|---:|---:|
| `true` | 6,577 | 32.3% |
| `false` | 5,201 | 25.6% |
| absent | 8,556 | 42.1% |

- **0 tools, on 0 servers, send `readOnlyHint: true` together with `destructiveHint: true`.** When `readOnlyHint` is `true`, `destructiveHint` is explicitly `false` on 4,798 tools and omitted on 1,779.
- The contradictory pair in those reports therefore is not something the sampled servers say. It can still be created after the fact — by a client that fills in default annotations, inherits them from a server config, or merges user settings — which is where those issues live. Our sample is the top-download population, not every MCP server in existence.

That leaves a subtler question: when a tool does say `readOnlyHint: true`, how far should a client trust it?

## The hint against the name

The check is crude and stated as such: take the first word of the tool name, and compare it with a fixed list of read verbs and write/produce verbs.

- Of the 6,577 tools marked `readOnlyHint: true`, **3,116** start with a read verb (`get` 1,510, `list` 1,082, `search` 131, `read` 48 …), **21** start with a write verb, **65** with a produce verb (`generate` 44, `render` 10, `record` 3, `import` 3 …), and 3,375 have noun or product names.
- So **86 tools across 32 servers** are advertised as read-only while named with a write-like first word: `create_share_checked_evidence`, `set_watermark`, `deployPlan`, `clear_cache`, `merge_queue_info`, `apply_edits`, `login-status`.
- The other direction is as common: **249 tools on 44 servers** say `readOnlyHint: false` while the name opens with a read verb (`resolve_claim_contradiction`, `describe_media`, `convert_knowledge_source_to_facts`, `test_channel_connection`).
- And **42.1% of tools carry no `readOnlyHint` at all**, so a client that keys confirmation prompts on the hint has nothing to read for two in five tools.

## What the weight looks like

Join to weekly downloads (`data/annotation_weight.json`, 504 servers with a download figure and a tool list): **258 servers, 88.4% of the download weight, set `readOnlyHint: true` on at least one tool; only 48 set it on every tool** (3.1% of the weight). "Read-only" is usually a statement about some tools on a server, not the server.

## Why this is not a defect report

- Tool names are not a specification. `generate_*` and `render_*` are often pure, and mutating tools can have noun names. Nothing in the flagged set was called; a hint that disagrees with a name is a reason to look, not a finding.
- A hint is a server's self-report about itself. `readOnlyHint: true` is the server asking a client to skip the confirmation dialog; it is exactly the field a careless or over-optimistic author fills in wrong.
- The contradiction count covers the 541 servers that returned a tool list in our probes. It says nothing about servers outside that sample, and nothing about what a particular client does with the fields afterwards — the three issues above are the place to read about that.
- Nothing here is a grade. The 25 findings with evidence live in `LEDGER.md`.

## Reproduce

```bash
python3 annotation_plausibility.py   # -> data/annotation_plausibility.json
python3 annotation_weight.py         # -> data/annotation_weight.json
```

Both read `findings/*.check.json` and `*.raw.jsonl`. Every count above is in the two JSON files.

— [中文版](readonly-hint-is-a-self-report.zh-CN.md) · [ledger](../LEDGER.md) · [analysis](../ANALYSIS.md) · [repo](https://github.com/xuci-LAY/mcpsmelt)
