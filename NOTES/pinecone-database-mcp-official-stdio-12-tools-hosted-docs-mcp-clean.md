# `@pinecone-database/mcp` 0.4.0 (`pinecone-mcp`): official Pinecone MCP server — stdio only, 12 tools, hosted docs MCP over outbound HTTPS — clean, no socket (10,675/week)

**Claim.** `@pinecone-database/mcp` 0.4.0 is Pinecone's official MCP server: `StdioServerTransport` only, 12 tools — `search-docs` (calls Pinecone's hosted docs MCP `https://prod-1-data.ke.pinecone.io/mcp/assistants/pinecone-docs` as an outbound Streamable HTTP client) plus 11 database tools (`list-indexes`, `describe-index`, `describe-index-stats`, `create-document-index`, `create-index-for-model`, `upsert-documents`, `upsert-records`, `search-document-index`, `search-records`, `rerank-documents`, `cascading-search`) that need `PINECONE_API_KEY`. npm; Apache-2.0; 21 versions since 0.1.2, `0.4.0` published 2026-10-29; 55 files / 79,790 B unpacked, shasum `d2cde3d7…`; bin `pinecone-mcp` → `dist/index.js`; node >=22.0.0; 3 deps (`@modelcontextprotocol/sdk` ^1.25.3, `@pinecone-database/pinecone` ^9.1.0, `zod` ^4.3.6); repo pinecone-io/pinecone-mcp public, Apache-2.0, 72 stars, 39 open issues, has `SECURITY.md`.

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; `npm install @pinecone-database/mcp@0.4.0` into `/tmp/c348/app`, 100 packages; no real `PINECONE_API_KEY`).**

| # | action | result |
|---|---|---|
| A | static grep of `dist/**/*.js` | `.listen(` 0, `createServer` 0, `http.createServer` 0, `express` 0, `StreamableHTTPServerTransport` 0; `StreamableHTTPClientTransport` 1 (docs client only), `StdioServerTransport` 1; `child_process`/`exec`/`eval` 0 |
| B | stdio handshake + `tools/list` + unknown tool + missing key (`tmp/c348/probe_out.txt`) | serverInfo `pinecone-mcp` 0.4.0, instructions 1170 chars; 12 tools listed; `tools/call no_such_tool` → `isError:true`, text `MCP error -32602: Tool no_such_tool not found`; `tools/call list-indexes` without key → `isError:true` fixed guidance "Do not retry. Ask the user to create an API key at https://app.pinecone.io…" — no crash |
| C | listening surface (`tmp/c348/probe2_out.txt`) | server pid owns **0** `ss -ltnpH` lines and 0 `ss -tanpH` lines while idle; VM-wide listeners 19 baseline → 19 after |
| D | `tools/call search-docs {query:'x'}` | reached the real hosted docs MCP over outbound HTTPS to `prod-1-data.ke.pinecone.io:443`, returned `{"file_name":"pinecone-docs.md","content":…}` as text; no inbound socket opened |
| E | stderr | only `Warning: PINECONE_API_KEY environment variable is not set…` + `Pinecone MCP Server running on stdio`; no key material anywhere |

**Where it comes from.**

- `dist/index.js`: `setupServer()` → `new StdioServerTransport()` → `server.connect(transport)`.
- `dist/server.js`: `new McpServer({name:'pinecone-mcp', version: PINECONE_MCP_VERSION}, {instructions})`; `addDocsTools(server)`; `addDatabaseTools(server)`.
- `dist/constants.js`: `DOCS_MCP_URL = 'https://prod-1-data.ke.pinecone.io/mcp/assistants/pinecone-docs'`; `export const { PINECONE_API_KEY } = process.env;` (the only env read).
- `dist/tools/docs/search-docs.js`: lazy `StreamableHTTPClientTransport(new URL(DOCS_MCP_URL))` + `Client('pinecone-docs', version)` → `callTool('get_context')`; any error becomes `isError` text with a retry hint, promise reset so next call reconnects.
- `dist/tools/database/common/pinecone-client.js`: `if (!PINECONE_API_KEY) throw new Error('PINECONE_API_KEY environment variable is not set… Do not retry…')`; else `new Pinecone({ apiKey: PINECONE_API_KEY, sourceTag: 'pinecone-mcp@' + version })`.
- `dist/tools/common/format-error.js` + `dist/error.js`: `z.setErrorMap(errorMap)` gives -32602 guidance for bad input; `formatError` maps known Pinecone error classes to `e.message + "\n\nNext step: …"` (no secrets).
- `dist/version.js`: reads `../package.json`, falls back to `'unknown'` on error.
- Published manifest: no `install`/`postinstall` script; `files: [dist, !dist/**/*.test.js, …]`.

**Notes.**

- (1) Clean, not a finding: the package opens **no port**; the only listener-free stdio server with meaningful outbound traffic. 11 of 12 tools are thin wrappers around `@pinecone-database/pinecone` and were only exercised up to the "no key" guard (no Pinecone account); `search-docs` was exercised live against the hosted docs endpoint.
- (2) Observations, not findings: `engines` node >=22.0.0; 21 published versions with 3 `-dev` tags; 39 open issues on the repo; `SECURITY.md` requires private reports to `security@pinecone.io` / GitHub advisories — nothing to report.
- (3) Not exercised: real database calls with a valid key; HTTP/SSE transports do not exist in this package; npx cold start.

**Verdict: clean (probed).** Stdio-only, 0 listening sockets, fixed outbound docs endpoint + Pinecone API via SDK, missing key fails closed with fixed guidance, unknown tool returns `isError` with `MCP error -32602`, no secret logged.

**Evidence.** `findings/pinecone-database-mcp.stdio.txt`; probes `tmp/c348/probe_out.txt`, `tmp/c348/probe2_out.txt`; registry `tmp/c348_npm.json`; GitHub `tmp/c348_gh_repo.json`, `tmp/c348_tree.json`; source snapshot `tmp/c348/src/package/`. Not in `transport_surface.py` (no socket).
