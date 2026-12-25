# What `initialize` declares — half the servers advertise nothing but `tools`

The first message of every MCP session is the client's `initialize`, and the server's answer
carries its `protocolVersion` and a `capabilities` map. That map is the server's own statement of
what it offers: tools, resources, prompts, logging, completions, extensions. Across the 544 servers
that answered `initialize` in our transcripts (`data/capability_surface.json`, read from the saved
`initialize` result; declared surface only).

## Protocol version

| answer | servers | share |
|---|---:|---:|
| `2025-06-18` | 506 | 93.0% |
| `2024-11-05` | 36 | 6.6% |
| `2025-03-26` | 2 | 0.4% |

Almost every server answers with the current spec revision. The 36 on `2024-11-05` are the
"never touched since the first public spec" tail.

## What the capability map declares

| capability | servers | share of 544 |
|---|---:|---:|
| `tools` | 544 | 100.0% |
| `resources` | 205 | 37.7% |
| `prompts` | 154 | 28.3% |
| `logging` | 48 | 8.8% |
| `completions` | 32 | 5.9% |
| `extensions` | 31 | 5.7% |
| `experimental` | 17 | 3.1% |

- **289 servers (53.1%) declare `tools` and nothing else.** The median MCP server is a tool
  dispatcher: a name, a schema, a call.
- `resources` and `prompts` are declared by about a third and a quarter respectively — the two
  capability groups the spec spends the most text on are optional extras in practice.
- `extensions` in the wild is mostly two identifiers: `io.modelcontextprotocol/skills` (14 servers)
  and `io.modelcontextprotocol/ui` (14), then `io.modelcontextprotocol/tasks` (6) and one each of
  `openai/settings` and `openai/mentions`.

## Why this is not a defect report

- Capabilities are voluntary. A server that only needs tools should declare only `tools`; a
  missing `resources` block is not a gap, it is an answer.
- The probe harness lists tools and reads the `initialize` result; it does not exercise resources
  or prompts, so this counts **declarations**, not what a capability returns when used.
- Capability maps also grow vendor keys; the spec allows extra fields, and this sample shows 105
  non-standard annotation key uses elsewhere (see the [annotation note](readonly-hint-is-a-self-report.md)).
  Here we only count the groups named in the spec.

## If you author MCP servers

1. Declare only what you implement, and implement what you declare — a `resources` entry with no
   handler is worse than none, because the client will call it and get an error.
2. If your server has not changed its `protocolVersion` since `2024-11-05`, the field is a free
   upgrade: answer with `2025-06-18` after checking what the spec changed since.
3. If most of your value is in resources or prompts, say so in `instructions` too — a client that
   only reads tool names will see a tool-only server.

## Reproduce

```bash
python3 capability_surface.py    # -> data/capability_surface.json
```

Reads `findings/*.raw.jsonl` for the 1,001 check transcripts. Every count above is in
`data/capability_surface.json`.

— [中文版](what-initialize-declares.zh-CN.md) · [ledger](../LEDGER.md) · [analysis](../ANALYSIS.md) · [repo](https://github.com/xuci-LAY/mcpsmelt)
