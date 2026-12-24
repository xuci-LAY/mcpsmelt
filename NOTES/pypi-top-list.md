# The PyPI "MCP top list" is 96% SDK, not servers

*Data: `data/top-mcp-pypi.csv` (83 packages, pypistats weekly downloads) × `data/ledger.csv`.
Reproduce: `python3 pypi_coverage.py` → `data/pypi_coverage.json`. Checked 2026-12-25.*

We did the same exercise for npm's top 100 (`NOTES/download-rank-gap.md`): line a
download-ranked "MCP server" list up against what was actually probed. On npm the gap was
mostly packages that are not runnable stdio servers. On PyPI the list itself is different in
kind.

## The number that breaks the ranking

The top 83 PyPI packages carrying "MCP" in their download stats total **224,461,200 weekly
downloads**. Four of them account for **215,924,190 (96.2%)**:

| package | weekly downloads | what PyPI says it is |
|---|---:|---|
| `mcp` | 98,231,161 | Model Context Protocol SDK |
| `mcp-types` | 41,061,366 | Model Context Protocol wire types |
| `fastmcp` | 38,542,377 | "the fast, Pythonic way to build MCP servers and clients" |
| `fastmcp-slim` | 38,078,605 | dependency-slim FastMCP |

Plus `uipath-mcp` (10,681, "UiPath MCP SDK"). These are import-time dependencies of clients,
frameworks and other packages. A `pip install` of someone's server pulls `mcp` in; the
download is not a user of an MCP server. **PyPI download counts cannot rank MCP servers at
all** — the ranking measures the SDK's dependency fan-out.

## What is left when the plumbing is removed

| bucket (rule in `pypi_coverage.py`) | packages | weekly downloads | share of total |
|---|---:|---:|---:|
| SDK / wire types | 5 | 215,924,190 | 96.2% |
| frameworks, adapters, instrumentation, libs (summary keywords) | 14 | 3,187,656 | 1.4% |
| probe-able servers we have not probed: `wont_start` 10, `timeout` 6, `needs_credentials` 5 | 21 | 786,911 | 0.35% |
| not stdio MCP servers (`not_a_server` 2: a scanner CLI and an agent framework CLI) | 2 | 48,968 | 0.02% |
| probed standalone servers (`clean` 36, `by_design` 3, `finding` 2) | 41 | 4,513,475 | 2.0% |

Classification is keyword-based on `info.summary` fetched from PyPI (`data/pypi_summaries.json`, the 28 top packages that have no ledger row),
not hand-sorted; the raw strings are in that file so the buckets can be checked. The two packages that looked like servers were checked by hand (wheel `entry_points.txt` +
`uvx <entry> --help`) and are not stdio MCP servers: `cisco-ai-mcp-scanner` (34,133/wk, a
scanner CLI plus a local FastAPI that defaults to 127.0.0.1:8000) and `fast-agent-mcp`
(14,835/wk, an agent framework whose CLI is the bare entry; its `serve` subcommand is opt-in
and defaults to 127.0.0.1). With that, no untested package in the top 83 is a probe-able
server that is merely waiting for a probe.

## Two findings in the top list

- `mysql-mcp-server` (36,011/wk): `tools/call` for an unknown tool name returns a normal result
  (`isError: false`) instead of a JSON-RPC error.
- `nextcloud-mcp-server` (14,337/wk): default `run` opens a Prometheus metrics server on
  `0.0.0.0:9090` with no auth while the MCP side is stdio-only.

## Probed this round

- `mcp-for-blender` (1,877,574/wk, v2.7.0): handshake ok, 14 tools, no new listening port → clean.
- `deep-agentic-core-mcp`: handshake ok, 56 tools, no new listening port → clean.
- `logfire-mcp`, `mcp-server`, `django-mcp-server`, `databricks-mcp`, `unifi-mcp-shared`: no
  `initialize` within 45 s (they need config, credentials or an app), recorded as `timeout`.

## Takeaway

If you are picking MCP servers by PyPI downloads, you are ranking the SDK. What is left after
the SDK and frameworks is 64 packages and roughly **2.4% of the list's weekly downloads**:
41 standalone servers we probed (2.0%) and 21 packages that look like probe-able servers but
did not get a handshake (`wont_start` 10, `timeout` 6, `needs_credentials` 5; together 0.35%,
largest `postgres-mcp` at 166,631/wk). The npm top 100 is still the better ranking source,
with the caveat in `NOTES/download-rank-gap.md`.
