# Changelog

Only changes that touch published numbers or what `mcpsmelt-mcp` returns are listed. Every
row says what changed and why the totals did not move when they did not. Data is regenerated
by the scripts next to it; nothing here is hand-edited.

## 0.1.1 — 2026-12-25

- **`data/pypi_coverage.json` — verdict for 7 override packages, in `unprobed` and `by_verdict`.**
  They were recorded as `not_in_ledger` while `gap_kind` already said `timeout` (5:
  `logfire-mcp`, `mcp-server`, `django-mcp-server`, `databricks-mcp`, `unifi-mcp-shared`)
  or `not_a_server` (2: `cisco-ai-mcp-scanner`, `fast-agent-mcp`). A package that was looked
  at and did not yield a server is not "not in the ledger". `pypi_coverage.py` now writes
  the actual outcome in both places. `by_verdict`: `not_in_ledger` 26 / 219,429,893 →
  19 / 219,111,846; `timeout` 1 / 1,453 → 6 / 270,532; `not_a_server` new 2 / 48,968.
  `probed_*`, `unprobed_breakdown` and every total are unchanged (top 83 = 224,461,200/week;
  probed 41 / 49.4% / 2.0% of downloads).
- **`data/top_coverage.json` — verdict for `@transcend-io/mcp-server-base` (22,554/week).**
  Same issue: `not_in_ledger` next to `gap_kind: library_no_bin`. `top_coverage.py` now maps
  it to `not_a_server`. `by_verdict` changes from `not_in_ledger: 1 / 22,554` to
  `not_a_server: 1 / 22,554`; `probed_*`, `unprobed` count and `unprobed_breakdown` are
  unchanged (top 100 = 21,308,037/week; probed 77 / 77.0% / 80.3% of downloads; unprobed 23).
- **`mcp_server.py` — `download_rank_gap`** now prints `(verdict: timeout)` instead of
  `(ledger: timeout)` for unprobed rows, matching what the field actually is.
- **Packaging** — `pyproject.toml` version follows `serverInfo` (0.1.1).

## 0.1.0

- `mcpsmelt-mcp` as a read-only stdio server with seven tools: `ledger_summary`,
  `lookup_server`, `search_servers`, `list_findings`, `get_evidence`, `transport_surface`,
  `download_rank_gap`.
- Wheel ships `data/ledger.json`, `data/transport_surface.json`, `data/top_coverage.json`,
  `data/pypi_coverage.json`, `data/evidence_pack.json` and `findings/`; `--selftest` covers
  the JSON-RPC handshake without a client.
