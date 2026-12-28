# `@memlab/mcp-server` 2.522.0: 180-tool heap-analysis MCP server is stdio-only (3,921/week)

**Claim.** `@memlab/mcp-server` 2.522.0 (npm; MIT; **3,921 downloads** in the last week, queried 2026-12-29; repo `meta/memlab`, directory `packages/mcp-server`, active) is Meta's MemLab heap-snapshot analysis server. The `memlab-mcp` binary imports `dist/index.js`, which creates exactly one `StdioServerTransport` and connects it to the server — no HTTP or SSE transport, no `--port`/`--host`/`--transport` flags, no argv parsing, and no `listen()` anywhere in the server code. Probed over newline JSON-RPC: `initialize` answers `protocolVersion` `2025-11-25`, `serverInfo` `memlab` `2.522.0`, and `tools/list` returns 180 `memlab_*` tools while the process owns zero listening sockets (`ss` baseline 19 unchanged). The companion `memlab-cli` has one `listen()` and it is an explicit opt-in Unix domain socket (`memlab-cli serve --socket <path>`; path required, no default, no TCP). Clean (probed).

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `HOME=/tmp/c281/home`).**

| check | observed |
|---|---|
| static `bin/memlab-mcp.js` + `dist/index.js` | `bin/memlab-mcp.js` only does `import '../dist/index.js'`; `dist/index.js` L12 imports `StdioServerTransport`, L389 `new StdioServerTransport()`, no argv/env parsing, no `http`/`net` server; grep of `dist/` for `StreamableHTTP|SSEServerTransport|StdioServerTransport|.listen(` hits only those two lines |
| static `bin/memlab-cli.js` | `--socket <path>` is mandatory for `serve`; `server.listen(socketPath)` on a Unix domain socket path the user supplies; client uses `net.connect(socketPath)`; no TCP port, socket unlinked on exit |
| `initialize` over stdio | `{"protocolVersion":"2025-11-25","capabilities":{"tools":{"listChanged":true}},"serverInfo":{"name":"memlab","version":"2.522.0"}}` |
| `tools/list` | 180 tools (`memlab_load_snapshot`, `memlab_snapshot_header`, `memlab_snapshot_summary`, `memlab_largest_objects`, `memlab_get_node`, …) |
| `ss -ltnpH` while running | no listener owned by the server pid; system listener baseline 19 before and after |
| suspicious names | `memlab_node_server` and `memlab_server_status` are analysis/health tools over a loaded snapshot (`{limit?, snapshot?}` / `{all?}`); neither opens a socket |

**Notes.**
- README says "about 150 `memlab_*` tools"; the 2.522.0 tarball registers 180 in `tools/list`.
- The package pulls `@memlab/core` and `@memlab/heap-analysis` (297 packages, 117 MB `node_modules` with `--ignore-scripts`) and recommends `--max-old-space-size=8192`; none of that changes the transport surface.
- Clean (probed) in the mcpsmelt sense: no `probes.py` check fires for a server that opens nothing; it is not a security certification.

**Evidence.** `findings/memlab-mcp.transport.txt`; tarball unpacked under `/tmp/c281/package`, install under `/tmp/c281/inst`; probe output `/tmp/c281_probe_out.txt`, `/tmp/c281_probe2_out.txt` (in `tmp/`).
