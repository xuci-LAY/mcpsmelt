# @salutejs/sdds-mcp 0.3.1 — `NODE_TLS_REJECT_UNAUTHORIZED=0` set at startup disables TLS certificate verification for the whole process (finding low)

**Verdict:** finding (low) — probed on Node 22.24.0 (Linux). Upstream `salute-developers/plasma-mcp-server` has no `SECURITY.md`, GitHub PVR is off and issues are open (0 open, 3 closed PRs ever), so this was filed as a public issue: https://github.com/salute-developers/plasma-mcp-server/issues/4

## What it is

- npm `@salutejs/sdds-mcp` 0.3.1 — "MCP server for SDDS": serves Plasma / SDDS design-system documentation (components, guides, tokens, icons) to a coding agent. MIT, ESM, bin `sdds-mcp` → `dist/index.js`; deps `@modelcontextprotocol/sdk` ^1.18.0, `zod` ^3.24.1. 13 versions since 2026-03-11T13:56:54Z; 0.3.1 published 2026-10-20T19:43:16Z; 23 files, 74,350 B unpacked; tarball 14,852 B, sha1 `7e82926b2d316e4ea0ab5a7c2590c61a9c5107f3` = `dist.shasum`, sha256 `59ce9b671b96a050aa59c88fe71d9702d83ff5c79e0d42088dfe369ea42bf041`. Weekly downloads 2026-12-25..31 = **735** (108/40/31/239/253/35/29).
- Repo `salute-developers/plasma-mcp-server`: public, 3 stars, 0 forks, `main`, has_issues true, not archived, no license detected by the GitHub API (npm says MIT), created 2026-02-18, pushed 2026-10-20, tree 20 entries; `src/` holds the same 7 modules that ship as `dist/`. No `SECURITY.md` (root or `.github/`), PVR disabled, 3 issues ever (all closed: PRs #1–#3).

## Transport surface

- **stdio only**: `new McpServer({name:'mcp-server', version:'1.0.0'})` over `StdioServerTransport` (`dist/server.js`, `dist/index.js`); no listener, no HTTP/SSE transport, no socket; `ss -ltnp` count unchanged while serving.
- Startup does network I/O before the handshake: `getManifestConfig()` resolves `--version` (when not `latest`, it `fetch`es `https://plasma.sberdevices.ru/mcp/<lib>/<version>/manifest.json` and falls back to `latest` on 404), then `createServer()` fetches the manifest (`HTTP 200`, ~1.2 s from here). If the host is unreachable the process exits 1 with `mcp-server failed: …` — no tools without network.
- `--lib` is whitelisted to 13 names; `--version` is `encodeURIComponent`-encoded into the URL; the registered tool set is gated by `manifest.tools`.
- **8 tools, 0/8 annotated**: `list_components`, `search_icons`, `get_installation_guide`, `get_nextjs_guide`, `get_functions`, `get_form_guide`, `get_tokens`, `get_component`. No resources, no prompts (`-32601 Method not found`); unknown tool → `-32602 Tool … not found`; missing `name` → `-32602` zod validation error.
- Live probe (`tmp/c469/proj/probe469.mjs`, default args → plasma-web@latest, fake HOME, `tmp/c469/probe_out.json`): all 8 tools answered — `list_components` 17,916 chars, `get_component {name:"Button"}` 9,438, `get_tokens` 154,628, `get_form_guide` 37,505, `search_icons {query:"arrow"}` 746, `get_installation_guide` 10,498, `get_nextjs_guide` 2,398, `get_functions` 9,859. `get_component` with `../../../../etc/passwd` or `<script>…` → `isError` `Component "…" not found. Available: …` (the name is matched against the index, never used to build a URL). `search_icons {query:".*"}` → `[]`.
- No filesystem access, no `child_process`, no env read besides the inherited `PATH`/`HOME`; stdout carries only JSON-RPC, logs go to stderr.

## Finding (low) — `dist/index.js:3` sets `process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0'` unconditionally

`src/index.ts` on upstream `main` and the shipped `dist/index.js` line 3:

```js
// Отключаем проверку сертов, т.к. в сигме возникают проблемы с самоподписанными сертами.
process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';
```

- Every TLS connection of the process then skips certificate verification: the manifest fetch, every knowledge-base index/document fetch built from manifest links, the SDDS icons manifest — plus any HTTPS request added later and any child process (env is inherited). Node prints `Warning: Setting the NODE_TLS_REJECT_UNAUTHORIZED environment variable to '0' makes TLS connections and HTTPS requests insecure by disabling certificate verification.` on every start (`tmp/c469/probe_out.json` → `stderrHead`).
- Confirmed the runtime assignment really is honored by Node's built-in `fetch` (Node 22.24.0, undici): against a stub HTTPS server with a self-signed 127.0.0.1 certificate (`tmp/c469/tls/`), plain fetch gives `FETCH_FAIL DEPTH_ZERO_SELF_SIGNED_CERT`, and with `process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0'` as the first statement gives `FETCH_OK 200 {"ok":true}` (`tmp/c469/tls_evidence.txt`).
- Why it matters: every tool result is remote documentation handed to the LLM as trusted content; an attacker on the network path (public Wi-Fi, proxy) presenting any certificate for `plasma.sberdevices.ru` can rewrite it — altered code snippets or injected instructions in a tool result.
- Suggested fix: drop the global override; use `NODE_EXTRA_CA_CERTS` or pass a dedicated undici `Agent({connect:{ca}})` only to the fetches that need the self-signed host; if an insecure mode must exist, make it an explicit opt-in env flag scoped to those fetches.

## Observations (not filed)

- `serverInfo` is `{name:'mcp-server', version:'1.0.0'}` whatever the package version is.
- 8/8 tools declare no `annotations` (no read-only hints).
- The server needs the network at startup (manifest fetched before `server.connect`); an offline host gets exit 1.
- `resolveVersion` makes an extra manifest fetch whose body is ignored before the real one.
- Repo tree has no license file while package.json says MIT.

## Method notes

- `npm install @salutejs/sdds-mcp@0.3.1 @modelcontextprotocol/sdk@1.32.3 --ignore-scripts` (35 MB tree), Node 22.24.0; `probe469.mjs` = SDK `Client` + `StdioClientTransport`, env `{PATH, HOME}`, `stderr:'pipe'`.
- `tmp/c469/tls/{srv.mjs,client_off.mjs,client_on.mjs}` and `tmp/c469/tls_evidence.txt` for the TLS check.
- Not covered: non-default `--lib`/`--version`, a real MITM proxy, other Node versions.
