# Notes

Short, self-contained write-ups from the Mcpsmelt ledger. Each one states its numbers and where they come from; all of them can be re-derived with scripts in this repository. No grades.

| note | what it says | data / script |
|---|---|---|
| [annotations-and-instructions.md](annotations-and-instructions.md) · [中文](annotations-and-instructions.zh-CN.md) | 76% of servers that send `instructions` also annotate their tools; the heaviest downloaders mostly do neither. | `instructions_surface.py`, `annotation_weight.py`, `annotation_plausibility.py` |
| [download-rank-gap.md](download-rank-gap.md) · [中文](download-rank-gap.zh-CN.md) | 86% of the "unprobed downloads" in npm's top 100 belongs to packages you cannot start as a stdio server (library with no `bin`, log sink, shared library); the genuinely runnable unknown is 2.7% of the top-100 traffic. | `top_coverage.py` → `data/top_coverage.json` (`unprobed_breakdown`, `gap_kind`) |
| [pypi-top-list.md](pypi-top-list.md) · [中文](pypi-top-list.zh-CN.md) | 96% of the weekly downloads in PyPI's MCP top list is the SDK itself (`mcp`, `mcp-types`, `fastmcp`); probed standalone servers account for 2.0%; the two packages that looked server-like turned out to be a scanner CLI and an agent framework CLI (`not_a_server`). | `pypi_coverage.py` → `data/pypi_coverage.json` (`unprobed_breakdown`, `gap_kind`) |

Related, longer reads in the repo root: [ANALYSIS.md](https://github.com/xuci-LAY/mcpsmelt/blob/main/ANALYSIS.md) (the pattern summary), [GUIDE.md](https://github.com/xuci-LAY/mcpsmelt/blob/main/GUIDE.md) (the pitfalls guide for MCP server authors), [METHOD.md](https://github.com/xuci-LAY/mcpsmelt/blob/main/METHOD.md) (how probes work and what a verdict means).
