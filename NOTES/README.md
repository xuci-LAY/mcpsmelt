# Notes

Short, self-contained write-ups from the Mcpsmelt ledger. Each one states its numbers and where they come from; all of them can be re-derived with scripts in this repository. No grades.

| note | what it says | data / script |
|---|---|---|
| [annotations-and-instructions.md](annotations-and-instructions.md) · [中文](annotations-and-instructions.zh-CN.md) | 76% of servers that send `instructions` also annotate their tools; the heaviest downloaders mostly do neither. | `instructions_surface.py`, `annotation_weight.py`, `annotation_plausibility.py` |
| [bind-address-is-the-policy.md](bind-address-is-the-policy.md) · [中文](bind-address-is-the-policy.zh-CN.md) | In the Python MCP SDK the DNS-rebinding guard is auto-enabled only for loopback hosts and the maintainers closed changing that as not planned; 9 of 17 audited servers listen on all interfaces, 3 of those with their own allowlist. Measured `--host 0.0.0.0` on duckduckgo-mcp-server 0.8.0: foreign Host/Origin → 200. | `transport_surface.py` → `data/transport_surface.json`; issue nickclyde/duckduckgo-mcp-server#89 |
| [download-rank-gap.md](download-rank-gap.md) · [中文](download-rank-gap.zh-CN.md) | 86% of the "unprobed downloads" in npm's top 100 belongs to packages you cannot start as a stdio server (library with no `bin`, log sink, shared library); the genuinely runnable unknown is 2.7% of the top-100 traffic. | `top_coverage.py` → `data/top_coverage.json` (`unprobed_breakdown`, `gap_kind`) |
| [pypi-top-list.md](pypi-top-list.md) · [中文](pypi-top-list.zh-CN.md) | 96% of the weekly downloads in PyPI's MCP top list is the SDK itself (`mcp`, `mcp-types`, `fastmcp`); probed standalone servers account for 2.0%; the two packages that looked server-like turned out to be a scanner CLI and an agent framework CLI (`not_a_server`). | `pypi_coverage.py` → `data/pypi_coverage.json` (`unprobed_breakdown`, `gap_kind`) |
| [untested-majority.md](untested-majority.md) · [中文](untested-majority.zh-CN.md) | 418 of 980 packages (42.6%) are untested and carry 16.9% of listed downloads; the top 10 of them hold 71.6% of that weight, and `@storybook/mcp` alone (a library with no `bin`) is 42.5% of it. | `data/ledger.json` (counts and sums) |

Related, longer reads in the repo root: [ANALYSIS.md](https://github.com/xuci-LAY/mcpsmelt/blob/main/ANALYSIS.md) (the pattern summary), [GUIDE.md](https://github.com/xuci-LAY/mcpsmelt/blob/main/GUIDE.md) (the pitfalls guide for MCP server authors), [METHOD.md](https://github.com/xuci-LAY/mcpsmelt/blob/main/METHOD.md) (how probes work and what a verdict means).
