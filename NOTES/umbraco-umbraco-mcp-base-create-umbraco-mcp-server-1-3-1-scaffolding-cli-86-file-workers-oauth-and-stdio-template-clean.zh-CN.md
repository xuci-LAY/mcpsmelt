# @umbraco-cms/create-umbraco-mcp-server 1.3.1 — 交互式脚手架 CLI，生成 Cloudflare Workers OAuth + stdio 的 Umbraco MCP 模板（clean，已实测）

**判定：** clean（probed）—— 属于 CLI 工具链，本身不是运行中的 MCP 服务。在 Node v22.24.0（Linux x86-64）上用发布版 npm tarball + 全新 `npm install --omit=dev --ignore-scripts`（1.5 MB node_modules）实测，并静态审阅其随包的 86 个模板文件。

## 是什么

- npm `@umbraco-cms/create-umbraco-mcp-server` 1.3.1 —— “Create a new Umbraco MCP server project”（Umbraco HQ）。MIT；ESM；`bin` `create-umbraco-mcp-server` → `dist/index.js`；`engines` node >=22；运行依赖仅 `prompts ^2.4.2`、`picocolors ^1.1.1`。
- 共 57 个版本，首发 2026-02-19T15:06:59.538Z，1.3.1 发布于 2026-12-29T11:34:23.404Z。`dist.unpackedSize` 586,998 B，86 个文件（约 100 KB 的打包 `dist/index.js` 加 `dist/template/`）。tarball 142,771 B，sha256 `ae96186b23a502595c6e5a2f3af8563ca609e2d40fe34068a4ddde711cdf50d6`，sha1 `4ae35790b2141ffda16982b7f5ca5589622e9c21` = `dist.shasum`。
- 周下载 2026-12-25..31 = **530**（15/20/67/111/250/49/18）。
- 仓库 `umbraco/Umbraco-MCP-Base`：公开、MIT、2 star、3 fork、`main`、has_issues true、未归档、创建 2026-01-15T15:31:47Z、pushed 2027-01-01T13:00:35Z；11 条 open（5 个依赖/功能 PR，6 个 issue，如同意页换用户登录失效、请求增加 X-Umbraco-Mcp 头）；无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、GitHub 私下漏洞报告关闭。

## 随包内容

- **CLI 行为：** `--version` 打印 `1.3.1` 后退出 0。没有 `--help`：任何其他调用直接进入 `prompts` 交互流程（`What is your project name?`，默认 `My-Umbraco-MCP`）。stdin 关闭时（`< /dev/null`）只打印该提示（stdout 126 B、stderr 0 B），退出 0 且不写任何文件。建项目与建 Umbraco 实例交给 `psw` .NET CLI（`execFileSync("psw", [... , "--no-interaction", "--auto-run"])`）与 `dotnet tool install`，需要 .NET SDK 与 nuget.org 网络。
- **生成的模板（86 个文件）：** 双模式 Umbraco 插件 MCP 服务项目。`src/index.ts` 是 stdio 入口（`@modelcontextprotocol/sdk` 的 `StdioServerTransport`，工具集合来自 `@umbraco-cms/mcp-server-sdk`）；`src/worker.ts` 是 Cloudflare Workers 入口，用 `agents/mcp` 的 `McpAgent`、`McpServer` 与 `@cloudflare/workers-oauth-provider` 的 `OAuthProvider` 提供带 OAuth 的 Streamable HTTP，并配 `@umbraco-cms/mcp-hosted` 辅助函数。`src/auth/auth-policies.ts` 实现按 Umbraco 分区与用户组过滤工具的权限策略。`.env.example` 说明 `UMBRACO_CLIENT_ID/SECRET`、`UMBRACO_READONLY`、工具包含/排除列表，并提醒 `NODE_TLS_REJECT_UNAUTHORIZED=0` 仅限本地（远程地址设了会拒绝启动）。`.dev.vars.example` 带 `ENABLE_INFO_ENDPOINT=true` 与 64 位十六进制占位 `COOKIE_ENCRYPTION_KEY`（需开发者替换）。模板 TypeScript 中没有绑定 `0.0.0.0`、调用 `listen(` 或设置 `Access-Control-Allow-Origin`；`src/config/server-config.ts` 里出现的 `console.log` 仅在注释中。
- **`scripts/tunnels.sh`（仅开发用辅助脚本）：** 起两条 `cloudflared tunnel --url` Quick Tunnel —— 一条指向本地 Umbraco（因自签开发证书带 `--no-tls-verify`），一条指向 `http://localhost:8787` 的 Wrangler worker —— 然后把 `.dev.vars` 里的 `UMBRACO_BASE_URL` 改成 Umbraco 隧道地址，若设了 `UMBRACO_PROJECT_DIR` 还把 worker 隧道地址追加进 `appsettings.local.json` 的 `HostedMcp:Clients:0:Origins`。脚本文档明确写明用于本地开发联调远程 MCP 客户端；用的是 BSD 风格 `sed -i ''`，在 GNU sed 系统上不会改写 `.dev.vars`。

## 判定

**clean (probed)。** 该包是脚手架 CLI，仅两个极小依赖、自身无服务监听；无 TTY 时打印提示后干净退出；生成的模板是结构规范的 stdio + Cloudflare Workers OAuth 项目，带显式只读/工具过滤选项与本地 TLS 注意事项。无 SECURITY.md 且 PVR 关闭，无缺陷可报 → 未提 issue。

**观察项（非缺陷）：** 没有 `--help`（未知参数直接进入交互提示）；完整非交互建项目依赖外部 `psw`/`dotnet` 工具链；随包的开发辅助脚本 `scripts/tunnels.sh` 会把本地 Umbraco 与 worker 通过公开 Quick Tunnel 地址暴露并改写 OAuth 来源白名单（文档明示仅开发用；用 macOS/BSD 的 `sed -i ''`）；`.dev.vars.example` 带明显的占位 cookie 加密密钥；`prompts` 拉入常规传递依赖树（1.5 MB）。
