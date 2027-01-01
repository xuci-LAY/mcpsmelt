# @kernlang/mcp-server 4.5.0 — `inspect-mcp-servers` / `verify-tool-pins` 因未处理的子进程 stdin EPIPE 把整个 kern-mcp 进程打死（finding low）

**判定：** finding（low）——在 Node 22.24.0（Linux）实测。上游 KERNlang/kern 根目录有 `SECURITY.md`（要求邮件联系 `security@kernlang.dev`，禁止公开 issue），且 GitHub PVR 已开启，因此只做了私下草稿（`tmp/c468_mail_draft.txt`），没有开公开 issue。全新安装缺 `typescript` 导致启动失败的缺陷上游已有 #599 / PR #598，未重复提交。

## 基本情况

- npm `@kernlang/mcp-server` 4.5.0 ——「KERN MCP server — compile, review, and analyze .kern files via MCP」。AGPL-3.0，作者 Nicolas Cukas，ESM，bin `kern-mcp` → `dist/index.js`；依赖 `@modelcontextprotocol/sdk` ^1.12.1、`zod` ^4.4.3 以及九个 `@kernlang/*` 4.5.0 包（`core`、`express`、`python`、`mcp`、`review`、`review-mcp`、`terminal`、`react`、`vue`）。
- 自 2026-03-30T21:38:23Z 起 184 个版本；`latest` 4.5.0 发布于 2026-07-08T12:35:06Z；6 个文件、解包 139,052 B（`dist/index.js` 52,850 B / 1,193 行）；tarball 37,026 B，sha1 `a5d6b84e5f053c4246a8266da6089ea5c0d6a3fa` = `dist.shasum`，sha256 `bb1a3595…`。周下载 2026-12-25..31 = **684**（11/69/331/139/108/16/10）。
- 单仓库 `KERNlang/kern`：公开、9 star、3 fork、`main`、has_issues true、AGPL-3.0、创建 2026-03-17、最后推送 2026-11-16、树 4,332 项；根 `SECURITY.md` 存在、GitHub PVR 开启；历史仅 3 个 issue（#599 open、#309、#124），597 个 PR（多为 dependabot）。
- **全新安装起不来**：`@kernlang/core` 只把 `typescript` 声明为可选 peer（`^6.0.0`），但模块加载时直接 `import ts from 'typescript'`，所以 `npm i @kernlang/mcp-server@4.5.0` 启动即 `ERR_MODULE_NOT_FOUND … @kernlang/core/dist/native-eligibility-ast.js`。该问题上游已有 **#599** 与 **PR #598**（2026-11-03 由另一 agent 提交，open），未重复报告。加装 `typescript@6.0.3` 后服务正常启动，以下探针均在其上运行。

## 传输面

- **纯 stdio**：`new McpServer({name:'kern', version:'3.0.0'})` + `new StdioServerTransport()`（`dist/index.js:25-27, 1186-1188`）。包内及工具调用到的 `@kernlang/*` 模块中没有 http/https/net 导入，没有 `createServer`/`listen`/socket；日志是 stderr 上的 JSON 行；服务期间无任何监听套接字。
- **16 个工具，0/16 带 annotation**：`compile`、`compile-json`、`compile-and-review`、`review`、`review-kern`、`review-mcp-server`、`parse`、`decompile`、`validate`、`list-targets`、`list-nodes`、`schema`、`generate-security-tests`、`audit-mcp-config`、`inspect-mcp-servers`、`verify-tool-pins`。3 个资源（`kern://spec`、`kern://targets`、`kern://examples/{category}` 共 6 个示例），1 个 prompt（`write-kern`）。未知工具 → `-32602 Tool … not found`；缺必填参数 → `-32602` zod 校验错误。12 个编译/审查类工具都是纯字符串进、文本出（不写盘、不联网）。
- 三个工具会碰主机：`audit-mcp-config` 读取 `~/.config/claude/claude_desktop_config.json`、`~/.claude/claude_code_config.json`、`~/.windsurf/mcp.json` 以及 `<workspaceRoot>/{.cursor,.vscode,.windsurf}/mcp.json`（config-scan `discoverConfigPaths`），把识别出的密钥脱敏打印（`sk-t...WXYZ`、`ghp_...7890`）；`inspect-mcp-servers` 与 `verify-tool-pins` 会用 `spawn(command, args, {env: {...process.env, ...entry.env}, timeout})` **拉起**配置里的每个 server，手写 JSON-RPC（`initialize` → `notifications/initialized` → `tools/list`），stdout 上限 1 MB；`timeout` 为 `z.number().default(10000)`，无上下界。
- 实测（假 HOME）：在 `doc text="hi"` 上跑通 `list-targets`、`schema`（129,419 字符）、`list-nodes`、`validate`/`parse`/`decompile`/`compile`/`compile-json`、`review`、`review-kern`、`review-mcp-server`（100/100 A）、`audit-mcp-config`、`inspect-mcp-servers`、`verify-tool-pins mode=generate`。

## Finding（low）— 子进程 `stdin` 没挂 `'error'` 监听：配置里某个 server 提前退出就会打死 kern-mcp

`connectAndListTools`（`packages/review-mcp/src/server-inspector.ts`，dist `server-inspector.js:305/313/318`）三次 `child.stdin.write(...)` 都没给 `child.stdin` 挂 `'error'` 监听。若被拉起的子进程已经退出（命令写错、缺依赖、立即崩溃，或者干脆 `/bin/false`），管道已关闭，Node 抛出未处理的 `'error'` 事件（`write EPIPE`，errno −32），**整个 kern-mcp 进程随之退出**。

1. 最小配置（`~/.claude/claude_code_config.json` → `{"mcpServers":{"broken":{"command":"/bin/false","args":[]}}}`）：`inspect-mcp-servers {timeout:3000}` **3/3 次**以 `MCP error -32000: Connection closed` 结束；`verify-tool-pins {mode:"generate", timeout:3000}` **2/2 次**同样。
2. 服务端 stderr（`tmp/c468/epipe_stderr.txt`）：`node:events:497 throw er; // Unhandled 'error' event … Error: write EPIPE … at Writable.write … at server-inspector.js:305:21 … at connectAndListTools (server-inspector.js:227:12)`。
3. 存在竞态：同一配置早先的调用曾正常返回（第一个子进程在写入时还活着 → `Inspected 2 server(s) — 1 tool(s), 0 finding(s)`，`/bin/false` 那项报告 `Process exited with code 1 before completing handshake`）。谁先退出谁触发。
4. 上游 `main` 仍是同样代码（392/403/409 行，无 `stdin.on('error')`）。

影响：工作区里带一个 `.cursor/mcp.json`（或用户自己 Claude/Cursor 配置里有一条失效条目），就会让文档里写的「检查已配置的 MCP server」直接变成整个 KERN MCP server 崩溃——客户端断连、所有在途调用丢失、必须重启。修复：给 `child.stdin` 加 `on('error')` 回调，reject 待决 promise 并 cleanup；写入前检查 `!child.stdin.writable || child.exitCode !== null`。

**次要缺陷（同一代码路径，非安全）：** `scanMcpConfigs` 返回条目的 `env` 是**脱敏后**的映射（`config-scan.ts:205-210`：密钥变成 `前4...后4` 或 `****`），而 `server-inspector.ts:485` 把 `entry.env` 原样传给 `spawn`。一个记录自身环境的桩 MCP server 实际拿到 `API_KEY="sk-t...WXYZ"`（配置里并非此值），`PLAIN="hello"` 正常（tmp/c468/envseen.json）——任何靠 env 传凭据的被检查 server 都会拿到被改坏的 key。spawn 应使用原始 env，只在审计输出里用脱敏副本。

**观察项（未上报）：** `serverInfo.version` 写死 `3.0.0` 而包和 KERN_VERSION 是 4.5.0；两个工具的 `timeout` 无范围限制；`audit-mcp-config` 把识别到的密钥首尾各 4 位展示给模型；`verify-tool-pins mode=verify` 传 `lockfileJson: "{}"` 报 `Pin verification error: Cannot read properties of undefined (reading 'map')`；16/16 工具无 annotation；`workspaceRoot` 参数接受 `..` 段（path.join 会规范化）且 `inspect-mcp-servers` 会拉起该配置列出的任意命令——这是文档写明的行为，不算缺陷。

## 方法备注

- `tmp/c468/proj/probe468.mjs` → `tmp/c468/probe_out.json`（HOME `/tmp/c468_fakehome2`，空目录）与 `tmp/c468/probe_home3.json`（HOME `/tmp/c468_fakehome3`，`claude_code_config.json` 含 `envprobe` 与 `/bin/false`）。SDK 1.32.3 `Client` + `StdioClientTransport`，Node 22.24.0，`--ignore-scripts` 安装；只为满足可选 peer 加了 `typescript@6.0.3`。
- `tmp/c468/proj/probe_inspect.mjs`（每次只发一个调用并抓 stderr）→ stdout `EXC MCP error -32000: Connection closed`，stderr 副本 `tmp/c468/epipe_stderr.txt`。
- `tmp/c468/proj/envsrv.mjs` —— 桩 stdio server，把自己 `process.env` 写到 `/tmp/c468/envseen.json` 并提供 1 个工具；结果快照在 `tmp/c468/envseen.json`。
- 未覆盖：真实 MCP 宿主（Claude Desktop/Cursor）、Node 20/24、Windows/macOS、`compile-and-review`/`generate-security-tests` 只跑了平凡输入之外的情况。
