# 76% of servers that bother to explain themselves also label their tools. The big downloaders mostly do neither.

*A short note from the Mcpsmelt ledger. Every number below is computed from the raw JSON-RPC transcripts the probes already store and can be re-derived with the scripts in this repository. Nothing here is a grade.*

There are two ways an MCP server can tell the client something before a single tool is called. One is the optional `instructions` string in the `initialize` result — free text the spec says clients may add to the system prompt. The other is per-tool `annotations` (`readOnlyHint`, `destructiveHint` and friends), which let a client decide whether a call needs a confirmation prompt.

Neither is mandatory. So we counted who bothers.

## What 544 servers declare at connect time

Of 544 servers that completed `initialize` in our probes (1,001 transcripts, 980-server ledger, `data/instructions_surface.json`):

- **198 (36.4%) send a non-empty `instructions` string.** 346 (63.6%) send nothing.
- For those 198, the median length is **1,247 characters**; a quarter are over 2,211, a tenth over 4,492. **16 servers send 5,000 characters or more**; the longest, `@mastergo/magic-mcp`, sends **46,436** — about seven times the whole "what this is not" section of our analysis.
- The field is almost entirely a 2025-06-18-era habit: 193 of the 198 are on protocol `2025-06-18`, 5 on `2024-11-05`. Servers still opening with the older handshake apparently see no reason to start.
- The text reads like operating instructions: 62 of 198 say "do not" (or "don't", 11 more), 37 mention "confirm", 35 "token", 22 "credential", 18 "prompt", 15 "secret", 15 "permission". Only **8 mention "security"**, **5 "sensitive"**, **4 "untrusted"**, **4 "inject"**, **1 "privacy"**. (Substring counts, not a safety judgement.)

## The two habits travel together

Cross the `instructions` field with tool-level annotations from the same transcripts:

| | annotate ≥1 tool | annotate no tool |
|---|---:|---:|
| send `instructions` (198) | 152 (76.8%) | 46 (23.2%) |
| send none (346) | 129 (37.3%) | 217 (62.7%) |

A server that writes a paragraph for the model is a little over twice as likely to have labelled at least one tool (76.8% vs 37.3%). That is a correlation between two voluntary practices, not proof of anything causal — and it is consistent with the download-weighted picture from `annotation_weight.py`: annotation effort clusters on servers maintained by someone who is thinking about how a client will use them.

## The download weight says the opposite of the effort

Join each server to its weekly npm/PyPI downloads (507 of 544 have a number, 27.2M/week total):

- Servers that send `instructions` carry **3,902,142 downloads/week — 14.3%** of the weight.
- Servers that send none carry **23,331,320 — 85.7%**.

That gap is mostly one package: `playwright-mcp` alone is 13.6M/week (50.1% of all weight) and sends no `instructions`. Remove it and the share becomes **28.7%** — still under a third of downloads for text that ships in 36% of servers. Among the servers with instructions, the top of the traffic is ordinary (mcp-proxy-for-aws 424,870; @zereight/mcp-gitlab 271,298; mcp-grafana 190,978; @azure/mcp 185,061; @supabase/mcp-server-supabase 179,937). The longest instruction blocks sit on small packages: 46k chars on a 2,846/week server, 23.6k on @microsoft/clarity-mcp-server (20,918/week), 16.9k on infranodus-mcp-server (2,291/week).

Put the two analyses together and the summary is one sentence: **declared metadata is concentrated on the smaller, self-selected servers, while the servers carrying most of the install volume declare the least.** The two kinds of metadata come apart, though: `playwright-mcp` (13.6M/week) does annotate every one of its 25 tools — `openWorldHint:true` on all 25, `readOnlyHint:false`/`destructiveHint:true` on 18 and `true`/`false` on the other 7 — it just never sends an `instructions` string. So the 14.3% figure is specifically about the prompt-level field, not about tool hints; the tool-hint weighted view is in `data/annotation_weight.json`.

## Why this is not a defect report

- `instructions` is optional, unbounded by the spec, and has no required content. Not sending one is a valid choice; sending 46 KB is valid too, though a client that pastes it into the system prompt pays for it on every conversation.
- The keyword counts are substring matches on lowercased text. They are not a claim that "security" appears or doesn't in a good server.
- Downloads are per-package weekly figures; a package can be installed once and used for many sessions. The 507-server weighted denominator here is slightly different from the 504 in `annotation_weight.json` because this file starts from every server that completed `initialize`, not only those that returned a tool list.
- Nothing above says a server is unsafe. The 26 findings with evidence live in `LEDGER.md`; this note is about declared metadata only.

## Reproduce

```bash
python3 instructions_surface.py   # -> data/instructions_surface.json
python3 annotation_weight.py      # -> data/annotation_weight.json
python3 capability_surface.py     # -> data/capability_surface.json
python3 tool_surface.py           # -> data/tool_surface.json
```

Every input is a `findings/*.raw.jsonl` line captured by `check.py`; the claim "server X sent this" can be checked by grepping that file for its slug.

— [中文版](annotations-and-instructions.zh-CN.md) · [ledger](../LEDGER.md) · [analysis](../ANALYSIS.md) · [repo](https://github.com/xuci-LAY/mcpsmelt)