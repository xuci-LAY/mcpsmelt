# NOTES

Short, self-contained write-ups that each stand on one reproducible number. Every row below
points to the script and JSON that recompute it.

| note | one-line finding | recompute from |
|---|---|---|
| [annotations-and-instructions.md](annotations-and-instructions.md) · [中文](annotations-and-instructions.zh-CN.md) | Download-weighted tool annotations: 46.8% of the 504 servers with a download count annotate zero tools; weighted by tools, 91.4% are annotated and 33.7% of tool calls carry `readOnlyHint: true`. Server-provided `instructions` are short or absent for most servers. | `annotation_weight.py`, `instructions_surface.py`, `schema_surface.py`, `list_payload.py` → matching `data/*.json` |
| [download-rank-gap.md](download-rank-gap.md) · [中文](download-rank-gap.zh-CN.md) | 86% of the "unprobed downloads" in npm's top 100 belongs to packages you cannot start as a stdio server (library with no `bin`, log sink, shared library); the genuinely runnable unknown is 2.7% of the top-100 traffic. | `top_coverage.py` → `data/top_coverage.json` (`unprobed_breakdown`, `gap_kind`) |
| [pypi-top-list.md](pypi-top-list.md) · [中文](pypi-top-list.zh-CN.md) | 96% of the weekly downloads in PyPI's MCP top list is the SDK itself (`mcp`, `mcp-types`, `fastmcp`); probed standalone servers account for 2.0%; the two packages that looked server-like turned out to be a scanner CLI and an agent framework CLI (`not_a_server`). | `pypi_coverage.py` → `data/pypi_coverage.json` (`unprobed_breakdown`, `gap_kind`) |
