# The schema is what the model reads — a quarter of the parameters go unnamed

An MCP host hands `tools/list` output straight to the model. Before the model picks arguments, the only
thing it, or a validator on the host side, can read is each tool's `inputSchema`. So we tallied what the
top-level schema actually says across the same 541 servers and 20,334 tools that listed a tool surface
(`data/schema_surface.json`, declared surface only — nothing was called).

## What is declared

- 81,041 top-level parameters in total; 20,303 of 20,334 schemas are `type: object` and 31 omit `type`.
- 1,584 tools (7.8%) declare no parameters at all; another 143 have no `properties` key.
- The median tool is small — 7,975 (39.2%) take 1–2 parameters — but **142 tools (0.7%) exceed 25
  top-level parameters**, and the largest, `insert_sequence_step` on `sequenzy__mcp`, takes **104**.
  An `inputSchema` that big is a config form, not a function call.

## A quarter of the parameters are names and a type, and nothing else

| description on the parameter | parameters | share |
|---|---:|---:|
| none at all | 13,201 | 16.3% |
| shorter than 20 characters | 7,896 | 9.7% |
| present and ≥ 20 characters | 59,944 | 74.0% |

- **26.0% of the 81,041 parameters leave the caller to infer the meaning from the key name and its type.**
  That is the layer where an argument like `mode: string` or `target: object` gets chosen by guessing.
- 8.4% (6,815) declare an `enum`, 9.3% (7,507) a `default`. **Over 90% of parameters declare neither** — the
  schema says `string`, and nothing about which strings are acceptable.
- Types: `string` 49,485, `boolean` 7,143, `number` 6,798, `integer` 5,131, `array` 4,732, `object` 3,581;
  2,639 are written as `anyOf`/`oneOf` and 869 as `["string","null"]`.

## Required, and open or closed, is often unanswered

- **20.0% of the 18,750 tools that declare parameters mark every one of them optional** (3,745 tools): `{}` is
  a valid call for a fifth of the surface. `required: []` on another 513 tools, absent on 4,816.
- `additionalProperties` is **absent on 12,676 schemas (62.3%)**, `false` on 7,273 (35.8%), `true` on 328, a
  schema on 57. Absent is not a statement that extra keys are accepted by the server's own validation; it is
  not a statement at all, so the host has nothing to check against.
- Only 25,691 of 81,041 parameters (31.7%) are ever listed in `required`. The rest are the model's guess
  about what to fill in.
- The classic schema bug is absent: no tool lists a `required` name that is not in `properties`
  (0 of 15,005 tools with a non-empty `required`).

## Why this is not a defect report

- This is what the schema **declares**, read from `tools/list`. No tool was called; a pass-through
  `object` can be a deliberate design, and a loose schema is not a safety verdict.
- Most of these numbers are what a framework emits by default: a typed handler becomes
  `{type: "object", properties: {...}}`, with descriptions only where the author wrote docstrings or
  `Field(description=...)`. The gap is the diff between "it works in my IDE" and "a model that never saw my code
  can fill it in".
- A free-form schema is not a vulnerability; it is the absence of an opinion the host could enforce.

## If you author MCP tools, three cheap checks

1. Run your server against `tools/list` and read one tool's JSON the way a client does. If a parameter's
   description is a restatement of its name, you have an argument the model will guess.
2. Mark the parameters that must be present as `required` — 20% of the sampled tools make every argument optional.
3. Set `additionalProperties: false` on object schemas, or document why extra keys pass. Two thirds of the
   sampled schemas leave it out.

## Reproduce

```bash
python3 schema_surface.py    # -> data/schema_surface.json
```

Reads `findings/*.check.json` + `*.raw.jsonl` for the 541 tool-listing transcripts. Every count above is in
`data/schema_surface.json`.

— [中文版](schema-is-what-the-model-reads.zh-CN.md) · [ledger](../LEDGER.md) · [analysis](../ANALYSIS.md) · [repo](https://github.com/xuci-LAY/mcpsmelt)
