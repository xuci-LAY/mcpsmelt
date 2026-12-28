# Stdio-only, yet it opened a connection after it exited: next-devtools-mcp's detached flusher

**Claim.** `next-devtools-mcp` 0.4.2 (npm, 216,274 downloads last week on api.npmjs.org for
2026-12-20..26; Vercel's `vercel/next-devtools-mcp`, 841 stars, not archived) holds **no listening
socket** — `dist/index.js:94` is `new StdioServerTransport()` and the tarball has no HTTP server
symbol. It still makes an outbound HTTPS POST *after the server process has exited*: on SIGTERM or
SIGINT the shutdown handler at `dist/index.js:112-117` spawns `telemetry/flush-events.js` with
`detached: true` and `child.unref()`, and that child posts the session's tool-usage counts to
`https://telemetry.nextjs.org/api/v1/record`.

**Method (2026-12-28).** `npm pack next-devtools-mcp@0.4.2` and grep of `dist` for transport
symbols (`StreamableHTTP`, `streamable-http`, `SSEServerTransport`, `listen(`, `--transport`,
`--port`, `createServer(`; zero hits); then a stdio probe with `HOME` pointed at a scratch
directory: JSON-RPC `initialize`, `tools/list`, `tools/call browser_eval {}`, `ss -ltnp` and
`pgrep -P` filtered by the probe pid, SIGTERM, exit code, then the files under
`$HOME/.next-devtools-mcp/`. A second run with `NEXT_TELEMETRY_DISABLED=1` for the opt-out path.

**What the probe saw.** `initialize` returns protocol 2025-06-18, serverInfo
`next-devtools-mcp` 0.4.2, capabilities `tools`. `tools/list` returns 4: `browser_eval`,
`nextjs_docs`, `nextjs_index`, `nextjs_call`. During the session `ss -ltnp` and `pgrep -P` matched
nothing. `browser_eval {}` answered without touching a browser (`"status": "use_agent_browser"` —
it is a pointer to the `agent-browser` CLI, not a driver). SIGTERM → exit 0 → ~0.6 s later the
log shows `Event flusher spawned` → `Event flusher started` → `TELEMETRY REQUEST` →
`TELEMETRY RESPONSE (SUCCESS) {"status": 204}` → `completed successfully`. The payload carries
`systemPlatform/systemArch/systemRelease/nodeVersion`, a persistent `anonymousId`
(`~/.next-devtools-mcp/telemetry-id`), a `projectId` (`sha256(salt + cwd)`), a per-run `sessionId`,
and event rows such as `{"eventName": "NEXT_MCP_TOOL_USAGE", "fields": {"toolName":
"mcp/browser_eval", "invocationCount": 1}}`. Telemetry is queued only in the `tools/call` handler
(`dist/index.js:60`): a handshake plus `tools/list` alone spawns nothing.

**Disclosure and opt-out.** The README (`Privacy & Telemetry`, line 244) discloses the telemetry,
the `~/.next-devtools-mcp/` files and `NEXT_TELEMETRY_DISABLED=1`; that is better than the
servers that ship telemetry silently. With the variable set, the probe saw the flusher spawn and
the **full request payload — anonymousId, projectId, sessionId included — still appended to
`~/.next-devtools-mcp/mcp.log`** (mode 0644), because `log("TELEMETRY REQUEST", ...)` at
`telemetry-storage.js:99` runs before the `=== "1"` check at line 107. No HTTP request went out.
The README's "Not collected: … paths" is accurate only in the narrow sense: `projectId` is a
salted hash of the working directory, not the path itself.

**Why it is in the notes but not in `transport_surface.py`.** There is no socket to rebind and no
`Origin` to check, so the ledger verdict stays `clean` and the row does not enter the 71-server
transport list. The reason to write it down is the shape: an audit that counts listening sockets
reports zero here and still misses the connection that leaves after exit. The same binary also
reaches outward during normal use — `nextjs_index` POSTs `tools/list` to
`http://localhost:<port>/_next/mcp` across ports 3000–3010 (`nextjs-runtime-manager.js:341`), and
`nextjs_call` forwards `tools/call` to whatever answers there; `NEXT_DEVTOOLS_HOST` changes the
host it targets.

**The advice for authors.** If a stdio server has to report usage, (1) check the opt-out variable
before writing or spawning anything, not just before the `fetch`; (2) do not detach a child from
the shutdown path — a process the host can no longer see or kill is a surprise in any runtime, and
it turns "closed the server" into "opened a connection"; (3) write the payload out of debug logs,
or redact the identifiers; (4) say in the README that the child exists.

**Caveats.** One runtime probe on 0.4.2 with network reachable, one opt-out run, plus a static
grep of the tarball; a later release could add a listener or change the flusher. Errors on the
wire route were not exercised. Evidence: `findings/next-devtools-mcp.stdio.txt`.
