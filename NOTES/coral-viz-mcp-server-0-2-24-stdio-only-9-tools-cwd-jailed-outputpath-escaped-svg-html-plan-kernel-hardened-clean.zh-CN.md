# @coral-viz/mcp-server 0.2.24 — 纯 stdio、9 个工具、clean（已探测）

**结论：clean (probed)。** 只走 **MCP stdio** 的 9 个 Coral 图表工具；无监听端口、无出站请求、无遥测。只有显式传入 `options.outputPath` 时 `coral_render` 才写文件，且写入被限制在当前工作目录内（拒绝符号链接、`.`/`..` 段、保留设备名、覆盖 `.coral` 源文件）。生成的 SVG/HTML 会转义所有标签。`coral-plan/1` 编辑内核拒绝 `__proto__`、`toJSON`、重复 JSON 键、超长响应与过期 revision。9 个探针文件共记录 126 次工具调用，无 finding；未提 issue。

## 包

- npm `@coral-viz/mcp-server` 0.2.24，Apache-2.0，ESM，`engines.node >=24.19.0`，`bin coral-mcp → dist/index.js`（431 B）；`server.json` 注册名 `io.github.coreyt/coral`，transport 仅 `stdio`。
- 56 个文件，解包 504,158 B；tarball 91,632 B，`sha1 11eafcfd4b54ebe478bf9c0f6a36ee5e0bf82966` = `dist.shasum`，`sha256 e93b1130…5adb1a`。
- 18 个版本，首个 2026-09-07T00:47:21Z；0.2.24 发布于 2026-12-30T22:33:00Z。周下载 2026-12-25..31 = **589**（70/64/73/30/27/234/91）。
- 依赖：`@modelcontextprotocol/sdk 1.32.2`、`zod 4.6.7`、`elkjs 0.12.1`、`@graph-ir/core 0.2.5`、`@coral-viz/language 0.2.24`、`@coral-viz/render 0.2.24`；`npm install --ignore-scripts` 装出 148 MB `node_modules`。
- 仓库 `coreyt/coral`：公开，Apache-2.0，0 star，创建 2026-11-25T00:51:43Z，push 2026-12-31T04:51:41Z，`main` 头 `2ce119cb410e`（2026-12-31T04:51:19Z），2,973 个路径，0 issue、0 PR，`has_issues true`，无 discussions，**PVR 开启**，根 `SECURITY.md` 要求私下报告（明确把 SVG/HTML 清洗列为受理范围）。

## 传输面

- `dist/index.js`：`new StdioServerTransport()` + `server.connect`；`dist/server.js` 在 SDK 1.32.2 的 `Server` 上注册 `ListTools`/`CallTool`，按 9 个工具名 `switch`，默认分支返回 `isError: true` 的 `Unknown tool: X`。除 JSON-RPC 外只有 stderr 一行 "Coral MCP Server running on stdio"。
- `initialize`（2025-11-25）→ 协议 2025-11-25，`capabilities {tools:{}}`，`serverInfo coral-mcp-server 0.2.24`。
- 9 个工具：`coral_generate`、`coral_validate`、`coral_check_conformance`、`coral_convert`、`coral_layout`、`coral_render`、`coral_explain`、`coral_plan_snapshot`、`coral_apply_plan`。无 resources/prompts；发布的 `dist/*.js` 中没有 HTTP/SSE/WS、`listen`、`fetch`、`child_process` 或遥测地址。

## 实测（Node v24.24.0）

- **正常路径**：`coral_generate` 生成 2 节点 architecture 源；validate 通过；conformance 为 not-claimed（bounded profile）；convert → GraphIR 4（`modelVerification scope full, complete true`）；ELK 布局；render svg 68,027 B / txt 133 B；explain；`coral_plan_snapshot` 43,672 B 带 revision；`coral_apply_plan` 成功应用（新增 database 节点 + 边 + 改标签）及 unset/空标签。uml-class、erd、uml-state、block、infrastructure、分组 architecture 与 `format: json` 也均可生成、校验、渲染。
- **outputPath 围栏**（临时目录 26 次 render）：`../escape.svg`、`/tmp/abs.svg`、`c:out.svg`、`./x.svg`、`sub/../x.svg`、`sub//x.svg`、`..\\escape.svg`、`sub./out.svg`、`.`、空串、`a.coral`/`a.CORAL`/`a.Coral`、`CON.svg`、`sub/NUL.txt`、已存在目录 `sub`、符号链接文件/目录全部被拒（`mcp.render.output-path.invalid`）。允许 `out.svg`、`sub/dir/out.svg`（在 cwd 内建目录）、`out .svg`、`~/x.svg`（cwd 内字面目录）、`%2e%2e/x.svg`（字面）、反斜杠被归一化为 `/`（仍在 cwd 内）。cwd 外无任何文件出现，符号链接目标未被改动。
- **转义**：恶意标签 `<img src=x onerror=alert(1)>`、`" onmouseover="alert(2)`、`javascript:alert(3)`，边标签 `<svg onload=alert(4)>`，标题 `</title><script>alert(1)</script>` → lowfi SVG、HTML、anemone SVG 中原始 `<img`/`<script`/`<svg onload` 计数均为 0，标签以 `&lt;img src=x</text>` 形式出现。`coral_explain` 在纯文本 markdown 中原样返回标签（非 HTML）。
- **Plan 内核**（17 次 apply）：顶层/嵌套 `__proto__`、`toJSON`、原始 JSON 字符串重复 `value`/`kind` 键、70 KB plan、未知字段、空操作、重复 op id、未知节点类型、错误快照 token、删除有边节点、错误 revision 与坏 JSON 全部返回 `isError:false` + `{ok:false,status:"refused",refusal:{code:…}}`，源文本不变。
- **参数校验**：类型错误、枚举非法、负间距、`columns:1`、`limits.nodes 0/201`、非法 selection kind → Zod/SDK 错误文本，`isError:true`。

## 观察项（非 finding）

- `coral_render` 的 `options.pageWidth` 只有最小值 40、无上限：`pageWidth: 100000000` 在 2.6 s 内产出 100,000,061 字节的 TXT 响应。README 明确写着“不保证字节数、节点数或操作时间”，属已披露而非缺陷，但调用方应自行设上限。
- `options` 内的未知键被 Zod 静默丢弃（如 `options.zzz`）。
- `coral_plan_snapshot` 的 `selection` 填的是 Coral **源码** id（`a`、`b`）而非快照 ref（`n1`）；且仅当整图超出 `limits` 时 selection 才收窄视图，否则返回完整快照并 `selected: []`。
- `coral_generate` 在 `edition: "0.2.8"` + `notation: "uml-sequence"`（0.2.17 时代记法）下仍会生成不带 `@coralVersion` 的 `@diagram uml-sequence` 源，且能通过校验与渲染。

## 证据

`tmp/c501/m/probe2.json`（9 工具全量）、`probe_render.json`（26 个 outputPath 用例）、`probe_xss.json` / `probe_xss2.json`（转义；全文 `xss.svg.txt`、`xss.html.txt`、`xss.ane.svg.txt`、`xss.explain.txt`）、`probe_plan.json`、`probe_plan.py`、`probe3.json`（31 个边界调用）、`probe4.json`（selection/limits）、`probe5.json` / `probe6.json`（各记法）、`probe_stdio.py`、`tools_list.json`、`tmp/c501/dl.json`、`tmp/c501/meta/m_coral-viz__mcp-server.json`、`tmp/c501/m/gh/repo.json`、`tmp/c501/m/gh/SECURITY.md`。
