# @coral-viz/mcp-server 0.2.24 — stdio-only, 9 tools, clean (probed)

**Verdict: clean (probed).** Nine bounded Coral diagram tools over **MCP stdio only**; no listener, no port, no network call, no telemetry. `coral_render` writes files only when the caller passes `options.outputPath`, and the write is cwd-jailed with symlink, dot-segment, reserved-name and `.coral`-overwrite refusals. Generated SVG/HTML escape every label. The `coral-plan/1` editing kernel refuses `__proto__`, `toJSON`, duplicate JSON keys, oversized responses and stale revisions. 126 recorded tool calls across 9 probe files, no finding; no issue filed.

## Package

- npm `@coral-viz/mcp-server` 0.2.24, Apache-2.0, ESM, `engines.node >=24.19.0`, `bin coral-mcp → dist/index.js` (431 B); `server.json` registry `io.github.coreyt/coral`, transport `stdio`.
- 56 files, 504,158 B unpacked; tarball 91,632 B, `sha1 11eafcfd4b54ebe478bf9c0f6a36ee5e0bf82966` = `dist.shasum`, `sha256 e93b1130…5adb1a`.
- 18 versions, first 2026-09-07T00:47:21Z; 0.2.24 published 2026-12-30T22:33:00Z. Weekly downloads 2026-12-25..31 = **589** (70/64/73/30/27/234/91).
- deps: `@modelcontextprotocol/sdk 1.32.2`, `zod 4.6.7`, `elkjs 0.12.1`, `@graph-ir/core 0.2.5`, `@coral-viz/language 0.2.24`, `@coral-viz/render 0.2.24`. `npm install --ignore-scripts` pulled 148 MB of `node_modules` (ELK and the render/language libraries).
- Repo `coreyt/coral`: public, Apache-2.0, 0 stars, created 2026-11-25T00:51:43Z, pushed 2026-12-31T04:51:41Z, `main` head `2ce119cb410e` (2026-12-31T04:51:19Z), 2,973 tree paths, 0 issues, 0 PRs, `has_issues true`, no discussions, **PVR enabled**, root `SECURITY.md` (private advisories; SVG/HTML sanitization listed as in scope).

## Transport

- `dist/index.js`: `new StdioServerTransport()` → `server.connect`; `dist/server.js` registers `ListTools` / `CallTool` on `Server` from SDK 1.32.2 and a `switch` over 9 names; default branch returns `isError: true` "Unknown tool: X". Only other stdout writer: none; stderr line "Coral MCP Server running on stdio".
- `initialize` (2025-11-25) → protocol 2025-11-25, `capabilities: {tools:{}}`, `serverInfo coral-mcp-server 0.2.24`.
- 9 tools: `coral_generate`, `coral_validate`, `coral_check_conformance`, `coral_convert`, `coral_layout`, `coral_render`, `coral_explain`, `coral_plan_snapshot`, `coral_apply_plan`. No resources/prompts, no HTTP/SSE/WS code, no `listen`, no `fetch`, no `child_process`, no telemetry endpoint in the shipped `dist/*.js`.

## What was probed (Node v24.24.0)

- **Happy path**: `coral_generate` spec → 2-node architecture source; validate valid; conformance "not-claimed" bounded profile; convert → GraphIR 4 (`modelVerification scope full, complete true`); layout ELK; render svg 68,027 B / txt 133 B; explain; `coral_plan_snapshot` 43,672 B JSON with revision; `coral_apply_plan` applied (add database node + edge + relabel) and unset/empty label edits. Generate/validate/render also pass for uml-class, erd (Chen-cardinality warning), uml-state, block, infrastructure, grouped architecture and `format: json`.
- **outputPath jail** (26 render calls in a scratch cwd): rejected `../escape.svg`, `/tmp/abs.svg`, `c:out.svg`, `./x.svg`, `sub/../x.svg`, `sub//x.svg`, `..\\escape.svg`, `sub./out.svg`, `.`, empty, `a.coral`/`a.CORAL`/`a.Coral`, `CON.svg`, `sub/NUL.txt`, existing dir `sub`, symlink file, symlink dir, all with `mcp.render.output-path.invalid`. Accepted `out.svg`, `sub/dir/out.svg` (mkdir inside cwd), `out .svg`, `~/x.svg` (literal dir inside cwd), `%2e%2e/x.svg` (literal), backslash normalized to `/` inside cwd. No file appeared outside cwd (`/tmp/abs501.svg`, `/tmp/x501.svg`, `/tmp/escape.svg`, `$HOME/x.svg` absent; symlink target untouched).
- **Escaping**: labels `<img src=x onerror=alert(1)>`, `" onmouseover="alert(2)`, `javascript:alert(3)`, edge `<svg onload=alert(4)>`, title `</title><script>alert(1)</script>` → 0 raw `<img`/`<script`/`<svg onload` in lowfi SVG, html and anemone SVG; payload appears as `&lt;img src=x</text>`. `coral_explain` returns the label verbatim in plain-text markdown (no HTML).
- **Plan kernel** (17 apply calls): `__proto__` at top level and nested, `toJSON`, duplicate `value`/`kind` keys in raw JSON strings, 70 KB plan string, unknown fields, empty ops, duplicate op ids, unknown node type, bad snapshot token, incident-node removal, bad revision and malformed JSON all return `isError:false` with `{ok:false,status:"refused",refusal:{code:…}}` and unchanged source.
- **Input validation**: wrong arg types, bad enum values, negative spacing, `columns:1`, `limits.nodes:0/201`, bad selection kind → SDK/Zod error text with `isError:true`.

## Observations (not findings)

- `coral_render` `options.pageWidth` has `minimum: 40` and no maximum: `pageWidth: 100000000` produced a 100,000,061-byte TXT response in 2.6 s. The README explicitly says "the server defines no byte, node-count, or operation-time guarantee", so this is documented rather than a defect, but callers should cap it.
- Unknown keys inside `options` are silently stripped by Zod (e.g. `options.zzz` ignored).
- `coral_plan_snapshot` `selection` ids are Coral **source** ids (`a`, `b`), not snapshot refs (`n1`); selection only narrows the view when the whole diagram exceeds `limits`, otherwise the full snapshot is returned with `selected: []`.
- `coral_generate` accepts `edition: "0.2.8"` together with `notation: "uml-sequence"` (a 0.2.17-era notation) and emits a `@diagram uml-sequence` source without `@coralVersion`; the result validates and renders under the 0.2.24 loader.

## Evidence

`tmp/c501/m/probe2.json` (all 9 tools), `probe_render.json` (26 outputPath cases), `probe_xss.json` / `probe_xss2.json` (escaping; full outputs `xss.svg.txt`, `xss.html.txt`, `xss.ane.svg.txt`, `xss.explain.txt`), `probe_plan.json`, `probe_plan.py`, `probe3.json` (31 edge calls), `probe4.json` (selection/limits), `probe5.json` / `probe6.json` (notations), `probe_stdio.py`, `tools_list.json`, `tmp/c501/dl.json`, `tmp/c501/meta/m_coral-viz__mcp-server.json`, `tmp/c501/m/gh/repo.json`, `tmp/c501/m/gh/SECURITY.md`.
