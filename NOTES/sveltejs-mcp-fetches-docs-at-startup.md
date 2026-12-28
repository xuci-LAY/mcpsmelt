# Stdio-only and still online: @sveltejs/mcp 0.1.31 fetches svelte.dev at startup, and exits 1 when that fetch fails

**Claim.** `@sveltejs/mcp` 0.1.31 (Svelte official, repo `sveltejs/ai-tools`, dir `packages/mcp-stdio`, 74,460 downloads/week last-week 2026-12-20..26) is stdio-only: bin `svelte-mcp` -> `dist/index.mjs`, default command `__mcp` does `new StdioTransport(server).listen({ stdio: true })` (tmcp) — **0 listeners**, 4 tools, no `--transport`, no `node:http`. Yet a plain start issues an outbound HTTPS GET to `https://svelte.dev/docs/experimental/sections.json` (Vercel `76.76.21.123:443`) before a single byte on stdin: `setup_resources(server)` runs at module top level and its `list_sections()` awaits `get_sections()` -> `fetch_with_timeout(url, 10000)`. If that fetch fails (offline, DNS blocked, corporate proxy), nothing catches the rejection: Node prints `TypeError: fetch failed` and exits 1 — sometimes after the `initialize` reply, sometimes before it. Known upstream: sveltejs/ai-tools#87 was closed as *not planned* (maintainer: "if the fetch fails it will error out"), #82 (a completely local version) is open. No new issue was filed. Verdict stays `clean (probed)`; not in `transport_surface.py` (0 listening sockets).

**What we ran (2026-12-28, node v22.24.0, vm linux).** `npm pack @sveltejs/mcp@0.1.31` (7.66 MB tarball, 40.5 MB unpacked; deps `eslint ^9.36.0`, `sade 1.8.1`, `tmcp ^1.20.0`; `npm install` 95 packages in 13 s). Grep of `dist/`: `StreamableHTTPServerTransport` 0, `SSEServerTransport` 0, `StdioServerTransport` 0, `node:http` 0, `createServer(` 0, `--transport` 0, `express(` 0; `dist/index.mjs` ends in `cli.command("__mcp", "", { default: true })` -> `new StdioTransport(server).listen({ stdio: true })`. In `dist/handlers-*.mjs` the only bundled URL literal is the svelte.dev sections file; lines 328598-328600 are top-level `setup_tools(server); setup_resources(server); setup_prompts(server);`, and `list_sections(server)` (the `Svelte-Doc-Section` resource template) starts with `await get_sections()`. Then `npm install`, isolated `HOME`, proxies stripped, stdio JSON-RPC, `ss -ltnpH` / `ss -tnpH` filtered by pid.

| run | stdin | TCP sockets seen (pid-filtered) | listeners | exit | files under `$HOME` |
|---|---|---|---|---|---|
| default | nothing for 2.5 s | 1x `76.76.21.123:443` (`svelte.dev`) | 0 | 0 | none |
| default | `initialize` + `tools/list` | 1x `76.76.21.123:443` | 0 | 0 | none |
| fetch replaced by a rejecting stub (`--import`) | `initialize` + `tools/list` | — | 0 | **1**, no reply written | none |
| host rewritten to `svelte.invalid` (real `ENOTFOUND`) | `initialize` | — | 0 | **1**, `initialize` reply written first | none |

`initialize` (2025-06-18) -> protocolVersion 2025-06-18, serverInfo `Svelte MCP` **0.0.1** (hard-coded in the bundle although npm says 0.1.31), `websiteUrl https://mcp.svelte.dev`, capabilities tools/prompts/resources/completions; `tools/list` -> 4: `get-documentation`, `list-sections`, `playground-link`, `svelte-autofixer`.

**What leaves the machine.** One GET for the docs section index (the same file the docs site serves). No tool arguments, no client info, no body; nothing is written under `$HOME`.

**Why it matters.** "Stdio-only, 0 listeners" answers the rebinding/Origin question and nothing more. A fetch at boot turns into a hard dependency: on a host without egress (air-gapped CI, corporate block — the reporter of #82 hits `ENOTFOUND svelte.dev`), the process dies with an uncaught `TypeError: fetch failed` right after startup. The fix is small — `setup_resources` should catch and fall back to an empty section list — and the maintainers already said offline is unsupported; this note records it for the guide's rule "a server that fetches at startup should tolerate failure", next to [sap-ux-fiori-mcp-server-telemetry-on-startup.md](sap-ux-fiori-mcp-server-telemetry-on-startup.md) (which opens sockets at boot but keeps running) and [next-devtools-mcp-free-after-exit.md](next-devtools-mcp-free-after-exit.md) (which phones home at exit).

**Not a finding.** No listening socket, no credential, documented by upstream as a known limitation: ledger verdict stays `clean (probed)`, `transport_surface.py` unchanged. `tools/call` was not exercised.

**Evidence.** `findings/sveltejs-mcp.stdio.txt`.
