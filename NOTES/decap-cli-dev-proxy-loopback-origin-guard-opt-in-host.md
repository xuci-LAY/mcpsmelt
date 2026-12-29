# `@decap/cli` 0.2.1: an unauthenticated CMS dev proxy that stays on loopback by default, refuses foreign Origins with 403, and only exposes itself when told to (14,845/week)

**Claim.** `@decap/cli` 0.2.1 (`decap dev`, the successor of `npx decap-server`) is a local HTTP proxy for the Decap CMS `proxy` backend with **no authentication at all**; `decap mcp` is a separate stdio-only MCP server that opens no port (npm; MIT; 8 versions since 2026-10-08, 0.2.1 published 2026-12-16; tarball sha256 `9c5c8bf8…`, 9 files, 334,123 B unpacked; bin `decap` → `dist/cli.cjs`; deps express, cors, joi, zod, @modelcontextprotocol/sdk; repo decaporg/decap-cms `packages/decap`, 19,519 stars, SECURITY.md private advisories only).

**What we ran (2026-12-30, VM linux x86_64, node v24.24.0, python 3.12, proxies unset; package installed from the npm tarball into `/tmp/c318/app`, repo dir `/tmp/c318/repo`).**

| # | action | result |
|---|---|---|
| A | `decap dev --port 7391 --dir /tmp/c318/repo` (no `BIND_HOST`, no `ORIGIN`) | log "listening on port 7391 (this machine only; pass --host 0.0.0.0 to expose it)"; `ss` → `127.0.0.1:7391` + `[::1]:7391`; LAN address → connection refused |
| B | `POST /api/v1 {"action":"info"}` with different `Origin` | no Origin / `http://localhost:5173` / `http://127.0.0.1:3000` / `https://localhost:8443` → 200 `{"repo":"repo","publish_modes":["simple"],"type":"local_fs"}`, matching Origin echoed in ACAO; `http://evil.example`, `http://sub.localhost:5173`, `null`, `http://127.0.0.1.evil.example` → **403** `Origin … is not allowed; set ORIGIN to the CMS origin`, no ACAO |
| C | `Host` header, no Origin | `evil.example`, `0.0.0.0:7391`, `127.0.0.1.nip.io:7391` → **403** `Host … is not allowed`; `127.0.0.1:9999`, `localhost`, `[::1]:7391`, `LOCALHOST:7391`, `evil.localhost:7391` → 200 |
| D | preflight / errors | `OPTIONS /api/v1` localhost Origin → 204 echo + `Allow-Methods GET,HEAD,PUT,PATCH,POST,DELETE`; evil Origin → 403; malformed JSON → 400 Express HTML stack page (local `node_modules` paths); unknown action → 422; form-encoded → 422 `"action" is required`; `GET /` → 404 |
| E | `BIND_HOST=0.0.0.0` port 7392, ORIGIN unset | warn "The proxy has no authentication: anyone who can reach 0.0.0.0:7392 can read and write files in your repository"; LAN `{"action":"info"}` → 200 (no auth); foreign `Origin: http://cms.example` → still 403; `Host: evil.example` → 200 (Host guard off off-loopback) |
| F | `BIND_HOST=0.0.0.0 ORIGIN=*` port 7393 | warn only about no auth; every `Origin` (evil, `null`, none) → 200 `ACAO: *`, also over LAN |
| G | `decap login` callback (source) | `server.listen(0, '127.0.0.1')`; only `/callback`; 24-byte `state` checked before error/code; 5-min timeout; server closed on code |
| H | cleanup | all three instances killed; `ss -ltnpH` back to 19 |

**Where it comes from.**

- `packages/decap/src/dev/server.ts:55-103`: host unset → `listen(port,'127.0.0.1')` plus `::1`; host set → `listen(port,host)` and, when not loopback, the no-authentication warning; README line 33: "the server has no authentication, so only pass `0.0.0.0` … on a network you trust".
- `src/dev/middlewares/common/index.ts:38-75`: `requestGuard` on `/api/v1` — Origin must be absent, `ORIGIN` exact, match `/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/`, or `ORIGIN='*'`; Host must be loopback (`localhost`, `*.localhost`, `::1`, `127.x.x.x`) while `BIND_HOST` is unset or loopback; then `cors({origin: allowedOrigin})` + `express.json({limit:'50mb'})`.
- `src/dev/middlewares/localFs|localGit/index.ts`: the only route is `POST /api/v1` behind joi validation (`pathTraversal(repoPath)`).
- `src/mcp.ts:96` `StdioServerTransport` only; `src/login.ts:137-209` loopback callback with state + PKCE S256.
- `SECURITY.md` (repo root) asks for private GitHub advisories and a 90-day timeline.

**Notes.**

- (1) Rated by design, not clean and not a finding: the proxy is intentionally unauthenticated (a local dev tool for the CMS), and the project documents that plus the exposure warning. It also carries real guards by default: loopback bind, Host allowlist, Origin 403, no `ACAO: *` unless `--origin '*'` is passed.
- (2) Observations, not findings: `ORIGIN=*` makes `cors` answer `ACAO: *` and drops the Origin guard (explicit opt-in); `*.localhost` names pass the Host guard; with `--host 0.0.0.0` the Host guard is off by design; malformed JSON leaks an Express stack page; `X-Powered-By: Express`; `cors` is app-wide (preflight on unknown paths 204, no ACAO).
- (3) The same npm package also ships `decap mcp` (stdio; tools annotated, no listener) and `decap login` (127.0.0.1:0, state first). Neither is an HTTP surface.
- (4) Not exercised: real browser, `MODE=git` commit flow, `decap login`/`decap mcp` end-to-end (need a live Decap Turbo account), Windows/macOS, Node 20–22, upstream `main` after 0.2.1.

**Verdict: not a finding (by design).** With zero configuration `decap dev` listens on loopback only (127.0.0.1 + ::1), answers 403 to any non-loopback `Host` and to any foreign or `null` `Origin`, and echoes only allowed origins; exposing it (`--host`, `--origin '*'`) is an explicit, warned, documented choice, and `SECURITY.md` routes reports to private advisories.

**Evidence.** `findings/decap-cli.transport.txt`; probe `tmp/c318_probe.py`, outputs `tmp/c318_probe_A.txt`, `tmp/c318_probe_C.txt`, `tmp/c318_probe_D.txt`; source restored from `*.cjs.map` into `/tmp/c318/decap_src/`; run logs `/tmp/c318/run/{A,C,D}.log`.