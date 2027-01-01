# @trishchuk/kimi-mcp-server 0.2.0 — `bg-kimi` `taskId` path traversal: read, delete and signal outside the state dir (finding low)

**Verdict:** finding (low) — probed on Node 22.24.0 (Linux). One upstream issue filed: https://github.com/x51xxx/kimi-mcp-server/issues/1.

## What it is

- npm `@trishchuk/kimi-mcp-server` 0.2.0 — "MCP server for Moonshot AI Kimi Code CLI integration". MIT (Taras Trishchuk), ESM, bin `kimi-mcp` → `dist/index.js`, engines node >=18.0.0, `mcpName` io.github.x51xxx/kimi-mcp-server.
- Deps: `@modelcontextprotocol/sdk` ^1.26.0 (resolved 1.32.3), `cross-spawn` ^7.0.6, `zod` ^3.25.76, `zod-to-json-schema` ^3.24.6.
- Only one version on npm: 0.2.0, published 2026-05-27T08:22:27Z; 115 files, 334,033 B unpacked; tarball 81,931 B, sha1 `ddac5ad2a164928c131a25fe5021a5cc6af991ee` = `dist.shasum`, sha256 `416fc79e909ec0d718bd7684493f3aa6cded57199918f73c65bb5ef82209dbfe`. Weekly downloads 2026-12-25..31 = **389** (118/75/32/37/36/39/52).
- Repo x51xxx/kimi-mcp-server: public, 1 star, 1 fork, default `main`, has_issues true, not archived, MIT, created 2026-05-27T08:11:11Z, pushed 2026-05-27T08:15:52Z; tree 41 files (src/*.ts, one test); **no SECURITY.md** (root and `.github/` both 404), GitHub private vulnerability reporting disabled; 0 open issues before this report.

## Transport surface

- **The MCP server is stdio only**: `Server("kimi-cli-mcp", "0.2.0")` over `StdioServerTransport`, capabilities `tools`, `prompts`, `logging`, `completions` (`resources/list` → -32601). No HTTP/SSE transport, no listener, no socket → no CORS, Host/Origin, or auth surface.
- **14 tools, all annotated** (14/14: 8 `readOnlyHint`, 5 `destructiveHint`, 9 `openWorldHint`), 4 with `outputSchema`: `ask-kimi`, `batch-kimi`, `review-changes`, `brainstorm`, `bg-kimi`, `plan-kimi`, `digest-kimi`, `delegate-kimi`, `list-sessions`, `health`, `ping`, `Help`, `version`, `metrics`. `prompts/list` returns 9 prompts.
- Unknown tool → JSON-RPC error `-32603 Unknown tool: …`; bad arguments → `isError: true` "Invalid arguments for ask-kimi: prompt: Required".
- Every Kimi call is `cross-spawn("kimi", argv, {shell:false})` (and `git` with argv arrays). Live: a prompt containing `; touch … && $(…)` and backticks reached the stub `kimi` as **one literal `-p` argv element** (`--print --final-message-only -m kimi-k2-6 --work-dir /tmp/c465_work -p <prompt>`); no file was created. No shell injection.
- State lives under `~/.kimi-mcp/bg/` (`<taskId>.json` metadata, `<taskId>.log` merged output) for `bg-kimi`, and `~/.kimi-mcp/delegations/index.json` for `delegate-kimi`. `taskId` for these on-disk files is always generated (`randomBytes(6).toString("hex")`).

## Finding (low) — `bg-kimi` `taskId` is joined into paths unvalidated

`bg-kimi` accepts `taskId: z.string().optional()` (`src/tools/bg-kimi.tool.ts:57`) and passes it straight to the manager, which computes `join(STATE_DIR, `${taskId}.json`)` and `join(STATE_DIR, `${taskId}.log`)` (`src/utils/bgTaskManager.ts:66-72`). A `taskId` containing `../` escapes `STATE_DIR`.

Live evidence (`probe465.mjs` → `probe_run2.out`; `HOME=/tmp/c465_fakehome`, so `STATE_DIR=/tmp/c465_fakehome/.kimi-mcp/bg`, victim files in `/tmp/c465_victim`, `taskId` prefix `../../../c465_victim/`):

1. **status** with `taskId: "../../../c465_victim/secret"` (file `secret.json` = `{"taskId":"victim","state":"completed","pid":999999,"prompt":"VICTIM-PROMPT-465-SECRET","label":"victim-label","startedAt":1}`) → returned `victim`, `state: completed`, `label: victim-label`, `prompt: VICTIM-PROMPT-465-SECRET` (no `isError`).
2. **tail** with the same `taskId` and `secret.log` containing `line1\nVICTIM-SECRET-LOG-465` → returned both lines (up to the last 5 MB of any `.log` file).
3. **remove** with `taskId: "../../../c465_victim/delme"` (a completed `delme.json` + `delme.log` pair) → `🗑️ Removed task …`, and both files were unlinked from `/tmp/c465_victim`.
4. **stop** with `taskId: "../../../c465_victim/victim2"`, `signal: "SIGKILL"` (file `victim2.json` carrying the pid of a `node -e "setInterval(...)"` process) → `🛑 Sent SIGKILL to task …`; the process was alive before and gone after. (`writeMeta` then created `/tmp/c465_fakehome/.kimi-mcp/bg/victim2.json`.)

The normal path works: `action:"start"` returned a 12-hex `taskId`, `status` on it reported `completed`.

Why it matters: the state directory is meant to be the only place `bg-kimi` touches. An MCP client — or an agent steered by untrusted content into calling `bg-kimi` with arbitrary arguments — gets a read primitive (tail of any `.log`, fields of any `.json`), an unlink primitive (any `.json`+`.log` pair whose JSON does not say `running` with a live pid) and a signal primitive (`SIGTERM`/`SIGKILL` to the `pid` field of any JSON file). Files are limited to the `.json`/`.log` suffixes and it runs as the same user, so this is not privilege escalation. Suggested fix: `taskId: z.string().regex(/^[a-f0-9]{12}$/)` in the tool schema, plus a containment check in `metaPath`/`logPath` (refuse anything whose resolved dirname is not `STATE_DIR`), and a unit test for `../../../` inputs.

**Observation (not filed separately):** `review-changes` passes `commit` to `git show --stat --patch <commit>` with no `--` separator, so a caller-supplied `commit` of the form `--output=<path>` is a valid git option (verified with git 2.34.1 that `git show --stat --patch --output=<file> HEAD` writes the diff to `<file>`). Same caller-controlled class as the finding; noted only.

## Method notes

- Stdio probe `tmp/c465/probe465.mjs` → `tmp/c465/probe_run2.out`: Node 22.24.0; MCP SDK 1.32.3 client; server spawned from `tmp/c465/proj/node_modules/@trishchuk/kimi-mcp-server/dist/index.js`; env `PATH=/tmp/c465_bin:/opt/nodejs/22/bin:/usr/bin:/bin`, `HOME=/tmp/c465_fakehome`, `KIMI_MCP_CWD=/tmp/c465_work`.
- Stub `kimi` (`/tmp/c465_bin/kimi`): appends `{cwd, args}` to `/tmp/c465_kimi_argv.jsonl`, answers `--version`/`--help`, otherwise prints `FAKE-KIMI-REPLY-465` and exits 0. So `ask-kimi`/`bg-kimi` argv shape and the no-shell behaviour are observed without a real Kimi CLI or network calls.
- Not exercised: real Kimi CLI / Moonshot API, `delegate-kimi` worktree flow against a real repo, `digest-kimi` on large trees, Node 18/20/24, Windows/macOS. Run 1 (`probe_run.out`) used a wrong relative depth (`../../../tmp/c465_victim/…` → `/tmp/tmp/…`) and saw "No task"; run 2 fixed it to `../../../c465_victim/…` and is the evidence cited above.
