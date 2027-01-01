# @trishchuk/kimi-mcp-server 0.2.0 — `bg-kimi` 的 `taskId` 路径穿越：可读、可删、可发信号到状态目录之外（finding low）

**判定：** finding (low)（Node 22.24.0 / Linux 实测）。已提上游 issue：https://github.com/x51xxx/kimi-mcp-server/issues/1 。

## 是什么

- npm `@trishchuk/kimi-mcp-server` 0.2.0，定位"MCP server for Moonshot AI Kimi Code CLI integration"；MIT（Taras Trishchuk）；ESM；bin `kimi-mcp` → `dist/index.js`；engines node >=18.0.0；`mcpName` io.github.x51xxx/kimi-mcp-server。
- 依赖 `@modelcontextprotocol/sdk` ^1.26.0（解析 1.32.3）、`cross-spawn` ^7.0.6、`zod` ^3.25.76、`zod-to-json-schema` ^3.24.6。
- npm 上仅 0.2.0 一个版本，发布于 2026-05-27T08:22:27Z；115 个文件、解包 334,033 B；tarball 81,931 B，sha1 `ddac5ad2a164928c131a25fe5021a5cc6af991ee` = `dist.shasum`，sha256 `416fc79e909ec0d718bd7684493f3aa6cded57199918f73c65bb5ef82209dbfe`；周下载 2026-12-25..31 = **389**（118/75/32/37/36/39/52）。
- 仓库 x51xxx/kimi-mcp-server：公开、1 star、1 fork、默认 `main`、has_issues true、未归档、MIT、创建于 2026-05-27T08:11:11Z、pushed 2026-05-27T08:15:52Z；树 41 个文件（src/*.ts，含 1 个测试）；**无 SECURITY.md**（根目录与 `.github/` 均 404），GitHub 私有漏洞报告关闭；提 issue 前 0 个 open issue。

## 传输面

- **MCP 服务纯 stdio**：`Server("kimi-cli-mcp", "0.2.0")` + `StdioServerTransport`，capabilities 为 tools、prompts、logging、completions（`resources/list` → -32601）。无 HTTP/SSE 传输、不监听、无 socket，因而没有 CORS、Host/Origin、鉴权面。
- **14 个工具全部带 annotation**（14/14：8 个 `readOnlyHint`、5 个 `destructiveHint`、9 个 `openWorldHint`），4 个带 `outputSchema`：`ask-kimi`、`batch-kimi`、`review-changes`、`brainstorm`、`bg-kimi`、`plan-kimi`、`digest-kimi`、`delegate-kimi`、`list-sessions`、`health`、`ping`、`Help`、`version`、`metrics`。`prompts/list` 返回 9 个 prompt。
- 未知工具 → JSON-RPC 错误 `-32603 Unknown tool: …`；参数错误 → `isError: true`"Invalid arguments for ask-kimi: prompt: Required"。
- 所有 Kimi 调用都是 `cross-spawn("kimi", argv, {shell:false})`（git 同样用 argv 数组）。实测：带 `; touch … && $(…)` 和反引号的 prompt 作为**单个 `-p` argv 元素**到达桩 `kimi`（`--print --final-message-only -m kimi-k2-6 --work-dir /tmp/c465_work -p <prompt>`），没有生成任何文件。无 shell 注入。
- 状态目录 `~/.kimi-mcp/bg/`（`<taskId>.json` 元数据、`<taskId>.log` 合并输出，供 `bg-kimi`）和 `~/.kimi-mcp/delegations/index.json`（供 `delegate-kimi`）。落盘的 `taskId` 都由 `randomBytes(6).toString("hex")` 生成。

## Finding（low）— `bg-kimi` 的 `taskId` 未校验直接拼路径

`bg-kimi` 的 `taskId` 是自由字符串（`z.string().optional()`，`src/tools/bg-kimi.tool.ts:57`），直接交给管理器拼 `join(STATE_DIR, `${taskId}.json`)` 与 `join(STATE_DIR, `${taskId}.log`)`（`src/utils/bgTaskManager.ts:66-72`）。`taskId` 里带 `../` 就能逃出 `STATE_DIR`。

实测证据（`probe465.mjs` → `probe_run2.out`；`HOME=/tmp/c465_fakehome`，故 `STATE_DIR=/tmp/c465_fakehome/.kimi-mcp/bg`，受害文件在 `/tmp/c465_victim`，`taskId` 前缀 `../../../c465_victim/`）：

1. **status**，`taskId: "../../../c465_victim/secret"`（`secret.json` = `{"taskId":"victim","state":"completed","pid":999999,"prompt":"VICTIM-PROMPT-465-SECRET","label":"victim-label","startedAt":1}`）→ 返回 `victim`、`state: completed`、`label: victim-label`、`prompt: VICTIM-PROMPT-465-SECRET`（无 `isError`）。
2. **tail**，同一 `taskId`，`secret.log` 内容为 `line1\nVICTIM-SECRET-LOG-465` → 两行原样返回（任意 `.log` 文件最后 5 MB 可读）。
3. **remove**，`taskId: "../../../c465_victim/delme"`（已完成的 `delme.json` + `delme.log`）→ `🗑️ Removed task …`，两个文件都被从 `/tmp/c465_victim` 删除。
4. **stop**，`taskId: "../../../c465_victim/victim2"`、`signal: "SIGKILL"`（`victim2.json` 里带一个 `node -e "setInterval(...)"` 进程的 pid）→ `🛑 Sent SIGKILL to task …`，进程操作前存活、操作后消失（随后 `writeMeta` 在 `/tmp/c465_fakehome/.kimi-mcp/bg/victim2.json` 新建了一个文件）。

正常路径无恙：`action:"start"` 返回 12 位十六进制 `taskId`，对它 `status` 显示 `completed`。

为何要紧：状态目录本应是 `bg-kimi` 唯一会碰的地方。MCP 客户端（或被不可信内容引导的 agent）只要传任意 `taskId`，就得到读原语（任意 `.log` 尾部、任意 `.json` 字段）、删原语（任何 JSON 不含存活 `running` pid 的 `.json`+`.log` 对）和发信号原语（对任意 JSON 里的 `pid` 发 `SIGTERM`/`SIGKILL`）。受限于 `.json`/`.log` 后缀且同用户运行，不是提权。建议修法：工具 schema 改为 `z.string().regex(/^[a-f0-9]{12}$/)`，并在 `metaPath`/`logPath` 做包含校验（解析后 dirname 不是 `STATE_DIR` 就拒绝），补一个 `../../../` 输入的单元测试。

**观察项（未单独上报）：** `review-changes` 把 `commit` 直接传给 `git show --stat --patch <commit>`，没有 `--` 分隔符，调用方传 `--output=<path>` 是合法 git 选项（git 2.34.1 实测 `git show --stat --patch --output=<file> HEAD` 会把 diff 写到 `<file>`）。与 finding 同属调用方可控一类，仅记录。

## 方法备注

- stdio 探针 `tmp/c465/probe465.mjs` → `tmp/c465/probe_run2.out`：Node 22.24.0；MCP SDK 1.32.3 客户端；服务从 `tmp/c465/proj/node_modules/@trishchuk/kimi-mcp-server/dist/index.js` 拉起；env `PATH=/tmp/c465_bin:/opt/nodejs/22/bin:/usr/bin:/bin`、`HOME=/tmp/c465_fakehome`、`KIMI_MCP_CWD=/tmp/c465_work`。
- 桩 `kimi`（`/tmp/c465_bin/kimi`）：把 `{cwd, args}` 追加到 `/tmp/c465_kimi_argv.jsonl`，回应 `--version`/`--help`，其余打印 `FAKE-KIMI-REPLY-465` 并退出 0。因此 `ask-kimi`/`bg-kimi` 的 argv 形态和无 shell 行为是实测的，不需要真实 Kimi CLI 或联网。
- 未测：真实 Kimi CLI / Moonshot API、`delegate-kimi` 对真实仓库的 worktree 流程、`digest-kimi` 对大目录、Node 18/20/24、Windows/macOS。第 1 次运行（`probe_run.out`）相对层级写错（`../../../tmp/c465_victim/…` → `/tmp/tmp/…`）得到 "No task"；第 2 次改为 `../../../c465_victim/…` 即证据所示。
