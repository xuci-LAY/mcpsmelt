# The tool list is the first bill — 5 servers send over 1 MB of `tools/list`

Before a model can pick a tool it has to be handed the whole catalogue. A host calls `tools/list`
once per session and sends the definitions to the model on every turn. Across the same 541 servers
that listed a tool surface (20,334 tools), the compact JSON of the `tools` array ranges from a few
kilobytes to 2.26 MB (`data/list_payload.json`, `data/tool_surface.json` — declared surface only,
nothing was called).

## What the catalogue weighs

| `tools/list` payload, compact JSON | bytes |
|---|---:|
| p25 | 4,780 |
| median | 18,882 |
| p75 | 59,505 |
| mean | 67,681 |
| p90 | 145,984 |
| max (sempiternal-mcp) | 2,264,974 |

- The median server costs **18.9 KB for 15 tools** — a normal size.
- **82 servers (15.2%) exceed 100 KB; 5 exceed 1 MB:** `sempiternal-mcp` 2.26 MB / 143 tools,
  `sequenzy__mcp` 1.46 MB / 359, `apick-mcp` 1.10 MB / 725, `spacefast-mcp` 1.07 MB / 584,
  `@softeria/ms-365-mcp-server` 1.05 MB / 203.
- The small end is cheap: 187 servers (34.6%) fit in 8 KiB and carry 1,004 tools; 343 servers
  (63.4%) fit in 32 KiB and carry 4,044 tools. **The bill is concentrated in a few lists.**

## Tools cluster in those lists

- Tools per server: p25 6, median 15, p75 37, p90 75, p99 311, max 966 (`velaro-mcp-server`).
- **40 servers (7.4%) declare 100 or more tools and hold 9,721 tools — 47.8% of all 20,334.**
- At the other end, 129 servers (23.8%) declare 5 or fewer.
- The top of the count list: `velaro-mcp-server` 966, `apick-mcp` 725,
  `angelogiacco__elevenlabs-mcp-server` 620, `spacefast-mcp` 584, `sequenzy__mcp` 359,
  `loopctl-mcp-server` 340, `doit` 311, `aibtc__mcp-server` 306, `anychat-ai__mcp` 288,
  `avallon-labs-mcp` 255.
- 12 duplicate tool names appear across 3 servers — two tools with the same name in one list, which
  gives the model no way to tell them apart.

## Where the bytes are

- Only 79 tools (0.39%) have an empty description, on 6 servers: `ghost-mcp`, `node-red-mcp-server`,
  `regle__mcp-server`, `rsdoctor__mcp-server`, `simple-loki-mcp`, `wikipedia-mcp`.
- Non-empty tool descriptions: median 196 characters (p25 82, p75 399); 1,789 tools are under 40
  characters and 7,072 under 120.
- Parameter descriptions: 67,845 non-empty strings, median 52 characters (p25 30, p75 91, p90 160);
  25,914 are 40 characters or shorter.
- So the weight of a large list is description text plus schema structure — the schema side alone is
  81,041 top-level parameters ([schema note](schema-is-what-the-model-reads.md)). A list grows because
  it has many tools, not because one tool is unusually verbose.

## Why this is not a defect report

- This counts what `tools/list` **declares**. No tool was called, and a big list is not a defect: a
  server fronting a 700-endpoint API may legitimately expose 725 tools, and one that is generated
  from an OpenAPI document will carry the whole surface.
- It is also not what the model always sees: hosts can filter, paginate with the protocol's cursor,
  or load tools on demand. The number is the burst a host that does none of that has to hold.
- Bytes depend on the server's own JSON encoder (compact vs pretty-printed whitespace); size is a
  cost proxy, not a quality or safety score.

## If you author MCP tools

1. Measure your own list: run your server, call `tools/list`, and compact-JSON the `tools` array. If it
   is over 32 KiB, ask whether every tool has to be listed by default in one session.
2. If the tools are generated from an API description, ship a curated subset or grouped servers rather
   than one tool per endpoint; 40 servers in this sample carry half of all tools.
3. A duplicated tool name inside one list is free to fix — 3 servers in this sample ship one.

## Reproduce

```bash
python3 list_payload.py    # -> data/list_payload.json
python3 tool_surface.py    # -> data/tool_surface.json
```

Reads `findings/*.check.json` + `*.raw.jsonl` for the 541 tool-listing transcripts. Every count above
is in the two JSON files.

— [中文版](tools-list-is-the-first-bill.zh-CN.md) · [ledger](../LEDGER.md) · [analysis](../ANALYSIS.md) · [repo](https://github.com/xuci-LAY/mcpsmelt)
