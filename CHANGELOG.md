# Changelog

Only changes that touch published numbers or what `mcpsmelt-mcp` returns are listed. Every
row says what changed and why the totals did not move when they did not. Data is regenerated
by the scripts next to it; nothing here is hand-edited.

## Unreleased — 2026-12-26

- **`client.py` — a dead server is now reported as `server exited while waiting for <method> (rc=N)`
  instead of `timeout waiting for <method>`.** `StdioClient.request()` used to block in
  `queue.Queue.get()` until the whole deadline and then raise a timeout without re-checking the
  process. A package that never starts a server (`uvx django-mcp-server` → `Package
  django-mcp-server does not provide any executables.`, rc=1) was therefore recorded as
  `timeout` after the full wait. The wait now polls in 0.25 s slices, drains any already-queued
  reply, and raises as soon as the process is gone. Same command now returns in 0.5 s with
  `rc=1`; a server that answers `initialize` and then exits still answers correctly. No
  published number changes here.

- **`data/timeout_reprobe*.json` — all 94 ledger `timeout` rows re-run and written out.**
  The rows (717,784 downloads/week) were re-run 2026-12-26 with the fast-exit client, in nine
  batches: 19 clean, 26 exited non-zero, 44 still time out, 2 hit the wrapper cap, 2 are not
  MCP servers and 1 is a finding. Files: `timeout_reprobe.json` and `timeout_reprobe2.json`
  … `timeout_reprobe9.json`. Ledger verdicts are not changed by these files, so the ledger's
  `timeout` count (94) and all `by_verdict` numbers stand as published.
- **`data/pypi_timeout_gaps.json` — the six PyPI `timeout` gaps re-probed.** One is clean on a
  60 s window (`ose-knowledge-mcp`), one completes `initialize` with `mcp<2` pinned
  (`mcp-server` 0.1.4, 4 tools), one exits rc=1 with a deprecation notice (`logfire-mcp`
  0.9.0) and three ship no executable (`databricks-mcp`, `django-mcp-server`,
  `unifi-mcp-shared`). `data/pypi_coverage.json` totals and verdicts are unchanged.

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
