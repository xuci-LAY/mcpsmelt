# PyPI's busiest server row is a stdio proxy: 575,244 downloads a week, no listener

**Claim.** `mcp-proxy-for-aws` 2.0.3 is the highest-download PyPI row in the ledger: **575,244**
downloads last week (pypistats, fetched 2026-12-28; the row carried 424,870 from its first probe
and is updated with this note). Published by Amazon Web Services from `aws/mcp-proxy-for-aws`
(383 stars, last push 2026-12-24), it is a stdio-to-remote proxy: stdio in from the host, a
SigV4-signed streamable HTTP request out to a remote AWS endpoint. Installed and started, it
answers the stdio handshake, lists 8 tools, holds **no listening socket**, and exits 0 on stdin
EOF. Source says the same: `server.py:152` calls
`proxy.run_async(transport='stdio', ...)` with the transport hard-coded, and `--help` has no
`--transport`, `--host` or `--port` option to widen it.

**Method (2026-12-28).** Pinned 2.0.3 from PyPI, grep of the wheel for transport symbols
(`streamable`, `uvicorn`, `0.0.0.0`, `listen(`, `--transport`, `--host`, `--port`), then
`uvx --from mcp-proxy-for-aws==2.0.3 mcp-proxy-for-aws https://aws-mcp.us-east-1.api.aws/mcp --skip-auth`:
JSON-RPC `initialize`, `tools/list` over stdin/stdout, `ss -ltnp` filtered by the probe pid and
its child pid, stdin closed, exit code read.

**Why this proxy has no socket.** The other two PyPI proxies in the ledger run the other way.
`mcp-proxy` (ledger row 105,278/week, 122,263 last week) and `mcpo` (134,733/week, 148,833 last
week) wrap stdio servers and expose HTTP, so they open a port and are `by design` rows in
`transport_surface.py`. `mcp-proxy-for-aws` sits on the client side of that line, so there is
nothing local to rebind and no local `Origin` to check. The HTTP leg is outbound; its guard is
the remote endpoint's.

**What the probe saw.** `initialize` returns protocol 2025-06-18, serverInfo `MCP Proxy for AWS`
2.0.3, capabilities prompts / resources / tools plus the `io.modelcontextprotocol/tasks`
extension. `tools/list` returns 8: `aws___get_presigned_url`, `aws___get_tasks`,
`aws___run_script`, `aws___get_regional_availability`, `aws___list_regions`,
`aws___read_documentation`, `aws___retrieve_skill`, `aws___search_documentation`. The run with
`--skip-auth` skips SigV4 signing and talks to the public endpoint; `tools/call` was not exercised
(no AWS account in this probe).

**The advice for authors.** A proxy that only speaks stdio on the host side has no bind address
and no Origin guard to get wrong, and should not grow a `--transport` flag "just in case". The
day it does, the rules in [bind-address-is-the-policy.md](bind-address-is-the-policy.md) and
[six-guards-that-hold.md](six-guards-that-hold.md) apply to it like any other HTTP server.

**Caveats.** One runtime probe on 2.0.3 plus a static grep of the wheel; a listener added in a
later release would not be seen. Evidence: `findings/mcp-proxy-for-aws.stdio.txt`.
