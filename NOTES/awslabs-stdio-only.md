# Four AWS Labs MCP servers are stdio-only: 133,489 downloads a week, no listener

**Claim.** Four PyPI servers published under the AWS Labs `awslabs/*` namespace carry 13,764 to
63,466 weekly downloads and a `clean (probed)` ledger row. Installed and started, each one answers
the stdio handshake, lists its tools, exits 0 on stdin EOF, and holds no listening socket. None of
them is in `transport_surface.py`, because there is no transport surface to probe beyond stdio.

**Method (2026-12-28).** Pinned version into a fresh Python 3.13 venv, static grep of the wheel for
transport symbols (`transport`, `streamable`, `uvicorn`, `0.0.0.0`, `--host`, `HOST`/`PORT`,
`Origin`, `CORS`, `run(transport`), then run the console script with no arguments: JSON-RPC
`initialize`, `notifications/initialized`, `tools/list` over stdin/stdout, `ss -ltnp` filtered by
the child pid, close stdin, read the exit code. Weekly downloads are the ledger rows' numbers
(read 2026-12-28).

| package | version | weekly downloads | tools | `main()` calls | library | ledger verdict |
|---|---|---:|---:|---|---|---|
| `awslabs-aws-documentation-mcp-server` | 1.2.8 | 63,466 | 5 | `mcp.run()` | SDK `MCPServer` | clean (probed) |
| `awslabs-aws-iac-mcp-server` | 1.0.27 | 29,847 | 9 | `mcp.run()` | `fastmcp.FastMCP` 3.4.17 | clean (probed) |
| `awslabs-redshift-mcp-server` | 0.1.6 | 26,412 | 9 | `mcp.run()` | SDK `MCPServer` (mcp 2.4.1) | clean (probed) |
| `awslabs-billing-cost-management-mcp-server` | 0.0.49 | 13,764 | 50 | `mcp.run()` | `fastmcp.FastMCP` 4.2.11 | clean (probed) |

4 servers, **133,489 downloads/week combined**, 0 listening sockets. Every `main()` calls `run()`
with no transport argument, and the SDK default is `stdio` (`MCPServer.run(self, transport =
'stdio', **kwargs)`); no environment variable selects a transport. `awslabs-redshift-mcp-server`
was also started with `--transport streamable-http --host 0.0.0.0 --port 3638`: the flags are
ignored, it still does the stdio handshake and opens nothing.

**What the probes saw.** `awslabs-aws-documentation-mcp-server` and
`awslabs-redshift-mcp-server` report an empty `serverInfo.version`; the other two report the
library's version (`3.4.17` and `4.2.11`), not the package version — the same FastMCP self-report
seen on `astro-airflow-mcp`. `awslabs-redshift-mcp-server` answers `tools/call list_clusters` with
`isError: true` "Unable to locate credentials" when no AWS credentials are set (tool surface only,
nothing to call without an account). `awslabs-aws-iac-mcp-server` takes ~9 s to `initialize`
(it builds a read-only proxy first); the other three answer in a few seconds.

**This is the family default, not a rule.** `awslabs-aws-api-mcp-server` 1.6.2 (same namespace)
does expose `AWS_API_MCP_TRANSPORT=streamable-http` (opt-in, default `127.0.0.1:3425`) and is a
`transport_surface.py` row. So the advice for an author stands: a stdio-only server has no
listening socket and therefore no rebinding or Origin problem to get wrong; if you add HTTP,
the guard is on you to configure.

**Caveats.** Static grep of the wheel plus one runtime probe per server on the versions above;
a listener added in a future release or reached by indirection would not be seen. Evidence:
`findings/awslabs-aws-documentation-mcp-server.stdio.txt`,
`findings/awslabs-aws-iac-mcp-server.stdio.txt`,
`findings/awslabs-redshift-mcp-server.stdio.txt`,
`findings/awslabs-billing-cost-management-mcp-server.stdio.txt`.
