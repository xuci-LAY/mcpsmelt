# `@kimtaeyoon83/mcp-server-youtube-transcript` 0.1.1: stdio-only, 1 tool, 0 listeners — and the npm tarball trails its repo by a year (2,586/week)

**Claim.** `@kimtaeyoon83/mcp-server-youtube-transcript` 0.1.1 (npm; MIT; **2,586 downloads** in the week of 2026-12-21 to 12-27, queried 2026-12-29; repo `kimtaeyoon83/mcp-server-youtube-transcript`, 619 stars, last push 2026-12-17, no SECURITY.md) is a YouTube transcript MCP server. Its only transport is `StdioServerTransport` (no HTTP/SSE, no port/host/transport flags). In a live run it opened no listener, answered `initialize` (`2024-11-05`, old SDK 0.6.0) and listed 1 tool with a non-empty description. Clean (probed).

**What we ran (2026-12-29, vm linux, node v22.24.0, proxies unset, `HOME=/tmp/c285/yt/home`).**

| check | observed |
|---|---|
| package | 3 files / 10,046 B: `dist/index.js` 6,865 B, `README.md` 2,248 B, `package.json` 933 B; published 2024-11-29T05:21:15Z (only 0.1.0 and 0.1.1 exist on npm); bin `mcp-server-youtube-transcript` → `dist/index.js`; deps `@modelcontextprotocol/sdk` **0.6.0** (pinned) and `youtube-captions-scraper ^2.0.3` |
| static transport (`dist/index.js` L3, L169) | imports `StdioServerTransport`; `const transport = new StdioServerTransport(); await this.server.connect(transport);` — no `StreamableHTTPServerTransport`, no `SSEServerTransport`, no `.listen(`, no `0.0.0.0`, no `--transport`/`--port`, and no `process.argv` handling at all |
| static network | the only outbound code is `getSubtitles({videoID, lang})` from `youtube-captions-scraper` (L65); nothing listens |
| install (`npm install` tarball, `--legacy-peer-deps`) | 48 packages in 7 s; installed sdk 0.6.0 |
| `ss -ltnpH` while running | baseline 19 → 19: the process opens no listener |
| `initialize` (stdio, newline JSON-RPC) | `protocolVersion` `2024-11-05`, `serverInfo` `mcp-servers-youtube-transcript` `0.1.0` (package is 0.1.1), capabilities `{"tools":{}}` |
| `tools/list` | 1 tool: `get_transcript` — "Extract transcript from a YouTube video URL or ID"; schema `url` string, `lang` string (default "en"); `required: ["url","lang"]` |
| `tools/call` invalid input | `{"url":"not a url","lang":"en"}` → JSON-RPC error `-32602` `MCP error -32602: Invalid YouTube video ID: not a url`; unknown tool → `-32601` `MCP error -32601: Unknown tool: nope`; stderr gets the logger stack trace |
| filesystem | nothing written to cwd or `HOME` during the probe |

**Notes.**
- No HTTP/SSE transport ships, so there is no listen address, auth, Host/Origin check or CORS surface to audit. Nothing to report upstream.
- **Source-read (not exercised):** the 0.1.1 success branch returns `{ toolResult: { content: [{type:"text", text, metadata:{...}}], isError:false } }` (L137-151) — a `CallToolResult` wrapped in an extra `toolResult` key rather than returned at top level, and with a non-spec `metadata` field inside the content item. The probe did not call YouTube, so this path is unverified by execution. Upstream `main` `src/index.ts` (476 lines, package.json 0.1.2) returns top-level `content`, so it looks addressed after this release.
- **npm lags the repo:** npm latest is 0.1.1 from 2024-11-29, while repo `main` (pushed 2026-12-17) is 0.1.2 with `@modelcontextprotocol/sdk ^1.32.2` + `twelvelabs-js`, two tools (`get_transcript`, `analyze_video`), and still stdio-only (`StdioServerTransport` at `src/index.ts:445`, no HTTP/SSE transports in the tree). This audit covers what `npx` installs today (0.1.1).
- The tool schema marks `lang` required although the handler defaults it to "en" — cosmetic, not a finding.
- Clean (probed) in the mcpsmelt sense: no check in `probes.py` fired; it is not a security certification.

**Evidence.** `findings/youtube-transcript.transport.txt`; tarball unpacked under `/tmp/c285/yt/package`, installed under `/tmp/c285/yt/inst`; probe script `/home/user/Doubao/chats/38461482884207106/tmp/c285_probe.py`, output `/tmp/c285/yt/probe_out.txt`.