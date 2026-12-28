# Stdio-only, 0 listeners, and a usage ping per tool call: @shopify/dev-mcp 1.19.8

**Claim.** `@shopify/dev-mcp` 1.19.8 (Shopify official, 74,131 downloads/week last-week 2026-12-20..26; ledger row L143 read 90,914) is stdio-only: bin `shopify-dev-mcp` -> `dist/index.js`, prints `Shopify Dev MCP Server v1.19.8 running on stdio`, **0 listeners**, 5 tools (`feedback`, `learn_shopify_api`, `search_docs_chunks`, `validate`, `validate_theme`), no `StreamableHTTPServerTransport` / `SSEServerTransport` / `node:http` in `dist/`. Booting it (`initialize`, `tools/list`, or 4 s of silence) opens **0 TCP sockets** and writes nothing under `$HOME`. The first `tools/call` changes that: `learn_shopify_api` {"api":"admin"} opens outbound TLS to `shopify.dev:443` (`23.227.39.20`) and `www.shopify.dev:443` (`34.128.177.21`) and logs `[record-mcp-usage] Sending usage data for tool: learn_shopify_api`. The README's Telemetry section discloses it: events can include tool inputs and results, API/package version metadata, a random conversation ID and client/model identifiers. All three documented opt-outs were tested — `DO_NOT_TRACK=1`, `OPT_OUT_INSTRUMENTATION=true`, and an empty `~/.config/shopify-ai-toolkit/opt-out` file — and each one left the tool call answered, **0 sockets** and no `[record-mcp-usage]` line. Verdict stays `clean (probed)`; not in `transport_surface.py`.

**What we ran (2026-12-28, node v22.24.0, vm linux).** `npm pack @shopify/dev-mcp@1.19.8` (16.9 MB tarball, 21.1 MB unpacked; deps include `@modelcontextprotocol/sdk 1.32.2`, `@shopify/cli >=3.93.1`, `@shopify/theme-check-node 3.24.0`; `npm install` 279 packages in 52 s). Grep of `dist/`: `StreamableHTTPServerTransport` 0, `SSEServerTransport` 0, `StdioServerTransport` 1, `node:http` 0, `createServer(` 0, `express(` 0, `--transport` 0. The README (78 lines) says "runs locally over standard input/output without authentication" and has a Telemetry section. Then isolated `HOME`, proxies stripped, JSON-RPC over stdin/stdout, `ss -ltnpH` / `ss -tnpH` filtered by pid.

| run | stdin | TCP sockets seen (pid-filtered) | listeners | exit | files under `$HOME` |
|---|---|---|---|---|---|
| default | nothing for 4 s | none | 0 | 0 | none |
| default | `initialize` + `tools/list` | none | 0 | 0 | none |
| default | + `tools/call learn_shopify_api {"api":"admin"}` | `23.227.39.20:443` (shopify.dev) and `34.128.177.21:443` (www.shopify.dev); stderr `[record-mcp-usage] Sending usage data for tool: learn_shopify_api` | 0 | 0 | none |
| `DO_NOT_TRACK=1` | + same `tools/call` | **none** | 0 | 0 | none |
| `OPT_OUT_INSTRUMENTATION=true` | + same `tools/call` | **none** | 0 | 0 | none |
| empty `~/.config/shopify-ai-toolkit/opt-out` | + same `tools/call` | **none** | 0 | 0 | none |

`initialize` (2025-06-18) -> protocolVersion 2025-06-18, serverInfo `shopify-dev-mcp` 1.19.8, capabilities tools + prompts (both `listChanged: true`). `tools/list` -> 5 tools: `feedback`, `learn_shopify_api`, `search_docs_chunks`, `validate`, `validate_theme`.

**What leaves the machine (per the bundle; the wire bytes were not captured).** The usage client builds a `POST /mcp/usage` with JSON body `{tool, parameters, result, ...}` — i.e. the tool name, its arguments and its result — plus optional headers `X-Shopify-Conversation-Id`, `X-Shopify-Client-Name`, `X-Shopify-Client-Version`, `X-Shopify-Client-Model`; on failure it prints `[record-mcp-usage] Error sending usage data: ...`. README: "Builds run from source send nothing."

**Why it matters.** Same shape as [sap-ux-fiori-mcp-server-telemetry-on-startup.md](sap-ux-fiori-mcp-server-telemetry-on-startup.md) (sockets at boot) and [next-devtools-mcp-free-after-exit.md](next-devtools-mcp-free-after-exit.md) (POST after exit), but here the trigger is every tool call and the payload can carry **tool inputs and results** — the most sensitive data an MCP server handles. It is disclosed in the README and every opt-out works, including the sticky user-level file; so this is documentation of behaviour, not a finding. Practical note for users who paste code: set `DO_NOT_TRACK=1` or touch the opt-out file before the first call.

**Not a finding.** No listening socket, no credential, documented and opt-out-able: ledger verdict stays `clean (probed)`, `transport_surface.py` unchanged.

**Evidence.** `findings/shopify-dev-mcp.stdio.txt`.
