# The npm long tail is stdio: 20 high-download servers, zero HTTP listeners

**Claim.** Twenty standalone npm MCP servers that carry 15,000+ weekly downloads and a
ledger row ship no HTTP listener. None of them appears in `transport_surface.py` because there
was no transport surface to probe beyond stdio.

**Method (2026-12-27).** For each package: `npm pack <pkg>`, unpack, then grep the shipped
`.js`/`.mjs` for server-side HTTP transport symbols — `StreamableHTTPServerTransport`,
`SSEServerTransport`, `WebStandardStreamableHTTPServerTransport`, `express(`, `http.createServer`,
`.listen(` — and separately for a stdio transport constructor (`StdioServerTransport`,
`StdioTransport`, `serveStdio`). Each has a `bin` entry. The last four rows (`tavily-mcp`, `exa-mcp-server`, `chrome-devtools-mcp`,
`@sentry/mcp-server`) were re-checked at runtime on 2026-12-28, and `@mastra/mcp-docs-server` 1.4.3 was added the same day (static grep 0 HTTP hits, runtime `initialize` -> 8 tools, 0 listeners, `findings/mastra-mcp-docs-server.stdio.txt`; it also serves the 2026-07-28 revision when the first stdin line is not `initialize`, see [mastra-mcp-docs-server-two-era-stdio.md](mastra-mcp-docs-server-two-era-stdio.md)), and `@sap-ux/fiori-mcp-server` 1.18.20 was added the same day (runtime `initialize` -> 9 tools, 0 listeners, `findings/sap-ux-fiori-mcp-server.stdio.txt`; it opens outbound Application Insights telemetry at startup by default, see [sap-ux-fiori-mcp-server-telemetry-on-startup.md](sap-ux-fiori-mcp-server-telemetry-on-startup.md)), and `@sveltejs/mcp` 0.1.31 was added the same day (runtime `initialize` -> 4 tools, 0 listeners, `findings/sveltejs-mcp.stdio.txt`; it fetches svelte.dev sections.json at startup and exits 1 when that fetch fails — known upstream sveltejs/ai-tools#87 closed not planned, #82 open — see [sveltejs-mcp-fetches-docs-at-startup.md](sveltejs-mcp-fetches-docs-at-startup.md)), and `@shopify/dev-mcp` 1.19.8 was added the same day (runtime `initialize` -> 5 tools, 0 listeners, `findings/shopify-dev-mcp.stdio.txt`; 0 sockets at startup, one outbound usage POST per tool call, disclosed in README, 3 opt-outs tested -> 0 sockets — see [shopify-dev-mcp-usage-ping-per-tool-call.md](shopify-dev-mcp-usage-ping-per-tool-call.md)), and `@aikidosec/mcp` 1.0.37 was added the same day (runtime `initialize` -> 13 tools, 0 listeners, 0 TCP sockets, `findings/aikidosec-mcp.stdio.txt`; its only `createServer`/`listen` is a 127.0.0.1 ephemeral-port sign-in callback gated on an OS keychain and not started on this VM — see [aikidosec-mcp-loopback-signin-callback.md](aikidosec-mcp-loopback-signin-callback.md)) (npm install, stdio `initialize` + `tools/list`,
`ss -ltnp` -> 0 listeners, stdin EOF -> exit 0; `findings/tavily-mcp.stdio.txt`, `findings/exa-mcp-server.stdio.txt`,
`findings/chrome-devtools-mcp.stdio.txt`, `findings/sentry-mcp.stdio.txt`). `@sentry/mcp-server` is a single-file
4.15 MB bundle whose only transport constructor is `StdioServerTransport`, whose `mcp --help` says "Serve the Sentry MCP
tools over stdio", and which rejects `--transport`/`--port` with exit 252 `No flag registered for --transport`;
with a dummy `SENTRY_AUTH_TOKEN` it answers `initialize` in 0.47 s as `Sentry MCP` 4.9.0 with 86 tools and no listener,
while no token at all exits 10 `Not authenticated`. Its `--mcp-url` flag is only the URL reported in telemetry. `chrome-devtools-mcp` does ship a `node:net`
`createServer(...).listen({path: socketPath})` in `daemon/daemon.js`, but that is a **unix-socket**
daemon used only by its separate `chrome-devtools` CLI bin; the MCP entry (`chrome-devtools-mcp-main.js`)
imports `StdioServerTransport` only and rejects `--transport/--port/--host` as unknown arguments. Weekly downloads are
`api.npmjs.org/downloads/point/last-week/<pkg>` read the same day. This is a static screen of the
published tarball, not a runtime probe.

| package | version | weekly downloads | stdio constructor found | ledger verdict |
|---|---|---:|---|---|
| `chrome-devtools-mcp` | 1.17.0 | 2,973,155 | `StdioServerTransport` | clean (probed) |
| `@processon/mcp-server-processon-node` | 1.0.10 | 1,830,780 | `StdioServerTransport` | clean (probed) |
| `@volcengine/kickart-open-mcp` | 1.3.0 | 355,922 | `StdioServerTransport` | clean (probed) |
| `@pandacss/mcp` | 2.8.0 | 242,684 | `StdioServerTransport` | clean (probed) |
| `@sentry/mcp-server` | 4.9.0 | 209,925 | `StdioServerTransport` | needs credentials (probed; dummy token starts 86 tools) |
| `@netlify/mcp` | 1.23.0 | 156,910 | `serveStdio` | clean (probed) |
| `@flightradar24/fr24api-mcp` | 1.0.2 | 111,267 | `StdioServerTransport` | needs credentials |
| `@azure-devops/mcp` | 2.11.1 | 110,660 | `StdioServerTransport` | clean (probed) |
| `@kubb/mcp` | 5.31.0 | 94,088 | `StdioTransport` | clean (probed) |
| `mcp-server-axiom` | 1.1.0 | 87,906 | `StdioServerTransport` | clean (probed) |
| `@ui5/mcp-server` | 0.3.3 | 50,011 | `StdioServerTransport` | clean (probed) |
| `@eslint/mcp` | 0.3.17 | 44,520 | `StdioServerTransport` | clean (probed) |
| `@google-cloud/gcloud-mcp` | 0.5.3 | 15,952 | `StdioServerTransport` | won't start (needs gcloud) |
| `tavily-mcp` | 0.2.22 | 24,332 | `StdioServerTransport` | clean (probed) |
| `exa-mcp-server` | 3.7.0 | 23,594 | `StdioServerTransport` | clean (probed) |
| `@mastra/mcp-docs-server` | 1.4.3 | 126,970 | `startStdio()` (`@mastra/mcp` 2.x / `@mastra/mcp-legacy` 1.x) | clean (probed) |
| `@sap-ux/fiori-mcp-server` | 1.18.20 | 79,400 | `StdioServerTransport` (inlined; entry logs "running on stdio") | clean (probed) |
| `@sveltejs/mcp` | 0.1.31 | 74,460 | `StdioTransport` (`tmcp`; `listen({ stdio: true })`) | clean (probed) |
| `@shopify/dev-mcp` | 1.19.8 | 74,131 | `StdioServerTransport` | clean (probed) |
| `@aikidosec/mcp` | 1.0.37 | 89,330 | `StdioServerTransport` | clean (probed) |

20 packages, **6,775,997 downloads/week combined**, 0 HTTP listeners. Three of them
(`@volcengine/kickart-open-mcp`, `@netlify/mcp`, `@kubb/mcp`) were already annotated "stdio only"
in the ledger from an earlier run; this pass re-checked them from the tarball and added versions.

**Three big numbers that are not standalone servers.** `@storybook/mcp` 11.1.0 (2,477,671/week),
`@deepseek-ai/dsh-cua-mcp` 0.2.3-alpha.1 (291,888/week) and `@vouchington/mcp-server` 0.3.0
(170,587/week) have no `bin` (the ledger lists them as won't start). They are libraries: the two
with an HTTP story export a handler function the host app mounts (`@tmcp/transport-http`;
`WebStandardStreamableHTTPServerTransport`), dsh-cua-mcp ships a stdio transport for embedding.
Nobody starts them as a listening server, so their downloads say nothing about exposed ports.

**Why it matters.** HTTP/SSE transport is a minority surface. The transport audit is not a
convenience sample: when you take the highest-download standalone npm servers that are still
unmeasured on transport, the shipped code is mostly stdio-only, and the ones that do open a port
are the rows already in `transport_surface.py`. That is also the guide's advice to package
authors: a stdio server has no listening socket and therefore no rebinding or Origin problem to
get wrong.

**Caveats.** Static grep of the published tarball; a listener built by indirection would be
missed, and a future release can add HTTP. Versions and download counts are as of 2026-12-27 (last four rows, `@mastra/mcp-docs-server` and `@sap-ux/fiori-mcp-server` 2026-12-28; `chrome-devtools-mcp` is 2,973,155/wk on api.npmjs.org, its ledger row reads 3,710,601/wk;
`@sentry/mcp-server` is 209,925/wk on api.npmjs.org, its ledger row reads 239,649/wk).
`@unleash/mcp` (8,968/week) is excluded because the tarball pulled (`0.5.0`) did not match the
latest dist-tag (`0.6.7`). `@sap-ux/fiori-mcp-server` listens on nothing but does open outbound Application Insights sockets at startup (see [sap-ux-fiori-mcp-server-telemetry-on-startup.md](sap-ux-fiori-mcp-server-telemetry-on-startup.md)). `@sveltejs/mcp` listens on nothing but fetches svelte.dev's sections.json at startup and exits 1 when that fetch fails (see [sveltejs-mcp-fetches-docs-at-startup.md](sveltejs-mcp-fetches-docs-at-startup.md)). `@shopify/dev-mcp` listens on nothing but sends a usage POST to shopify.dev/mcp/usage on each tool call, disclosed in the README with three working opt-outs (see [shopify-dev-mcp-usage-ping-per-tool-call.md](shopify-dev-mcp-usage-ping-per-tool-call.md)). `@aikidosec/mcp` listens on nothing in the probed configuration but bundles a loopback-only sign-in callback that starts, with a 256-bit state check, only when an OS keychain is present (see [aikidosec-mcp-loopback-signin-callback.md](aikidosec-mcp-loopback-signin-callback.md)).
