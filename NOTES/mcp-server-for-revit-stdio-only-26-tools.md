# `mcp-server-for-revit` 1.0.0: stdio-only, 26 tools, 0 listeners, and an outbound socket to the Revit plugin on `localhost:8080` (3,251/week)

**Claim.** `mcp-server-for-revit` 1.0.0 (npm; MIT; **3,251 downloads** in the week of 2026-12-21 to 12-27, queried 2026-12-29; repo `mcp-servers-for-revit/mcp-servers-for-revit`, 519 stars, last push 2026-04-05, no SECURITY.md) is an MCP server for Revit. Its only transport is `StdioServerTransport` (no HTTP/SSE, no port/host/transport flags). In a live run it opened no listener, answered `initialize` (`2025-06-18`) and listed 26 tools with non-empty descriptions. It connects outbound as a TCP client to `localhost:8080` (the user's Revit plugin), which is the product's purpose. It also creates a local SQLite file `revit-data.db` inside its own package directory at import. Clean (probed).

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `HOME=/tmp/c284/revit/home`).**

| check | observed |
|---|---|
| static transport (`build/index.js` L1-20) | `new StdioServerTransport()` + `server.connect(transport)`; no `StreamableHTTPServerTransport` / `SSEServerTransport`; grep over `build/`: no `.listen(`, no `0.0.0.0`, no `--transport`/`--port`, no `cors`, no `express(` |
| static outbound (`build/utils/ConnectionManager.js` L18, `SocketClient.js`) | `new RevitClientConnection("localhost", 8080)` → `net.Socket().connect(port, host)` — outbound client only, never listens |
| static local file (`build/database/db.js`) | `new Database(join(__dirname, '..', '..', 'revit-data.db'))` at import → `node_modules/mcp-server-for-revit/revit-data.db` created (observed after the probe); used by `store_project_data`, `store_room_data`, `query_stored_data` |
| install (`npm install` tarball, `--legacy-peer-deps`) | 135 packages in 16 s (native `better-sqlite3` built via prebuild-install) |
| `ss -ltnpH` while running | baseline 19 → 19: the process opens no listener |
| `initialize` (stdio, newline JSON-RPC) | `protocolVersion` `2025-06-18`, `serverInfo` `mcp-server-for-revit` `1.0.0`, capabilities `tools.listChanged` |
| `tools/list` | 26 tools, 0 with empty description: `ai_element_filter`, `analyze_model_statistics`, `color_elements`, `create_dimensions`, `create_grid`, `create_level`, `create_line_based_element`, `create_point_based_element`, `create_room`, `create_structural_framing_system`, `create_surface_based_element`, `delete_element`, `export_room_data`, `get_available_family_types`, `get_current_view_elements`, `get_current_view_info`, `get_material_quantities`, `get_selected_elements`, `operate_element`, `query_stored_data`, `say_hello`, `send_code_to_revit`, `store_project_data`, `store_room_data`, `tag_all_rooms`, `tag_all_walls` |
| stderr | 27 registration lines, 2 warnings (`modify_element.js`, `search_modules.js`: no registration function found) |

**Notes.**
- No HTTP/SSE transport ships, so there is no listen address, auth, Host/Origin check or CORS surface to audit.
- `send_code_to_revit` and `say_hello` forward a command to the Revit plugin over the same outbound socket; without a running plugin they cannot complete — that is the product's function, not a transport gap.
- The SQLite file lands in the package install directory (`node_modules/mcp-server-for-revit/revit-data.db`) rather than a user data dir; noted, not a transport finding.
- Clean (probed) in the mcpsmelt sense: no check in `probes.py` fired; it is not a security certification.

**Evidence.** `findings/revit.transport.txt`; tarball unpacked under `/tmp/c284/revit/package`, installed under `/tmp/c284/revit/inst`; probe script and output `/tmp/c284/revit/probe.py`, `/tmp/c284/revit/probe_out.txt`.
