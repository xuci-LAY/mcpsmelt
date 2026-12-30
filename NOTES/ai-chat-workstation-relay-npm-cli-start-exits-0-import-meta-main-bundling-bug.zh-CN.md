# `@mansuf/ai-chat-workstation-relay` 1.2.2（`acw-relay`）：npm 发布的 CLI 从不监听——`start` 静默退出 0、无输出、无 socket；服务启动代码被 `index.ts` 里的 `import.meta.main` 门控，而 `cli.ts` 只做了 import（won't start；已上报 mansuf/ai-chat-workstation#1）（93/周）

**结论。** `@mansuf/ai-chat-workstation-relay` 是 AI Chat Workstation 的「公网 OAuth 2.1 + MCP Streamable HTTP 中继服务器」（npm；MIT；4 个文件、解包 83,965 B，shasum `96d3af5f…`；2026-12-09 起 6 个版本，`1.2.2` 于 2026-12-30T06:08Z 发布，距本探针约 3 小时；bin `acw-relay` 与 `ai-chat-workstation-relay` → `dist/cli.js`；engines `bun >=1.4.0`；依赖 `@modelcontextprotocol/sdk ^1.32.2`、`mysql2 ^3.26.0`、`zod ^4.6.7`；仓库 `mansuf/ai-chat-workstation` 公开、MIT、7 star、1 fork、建于 2026-12-06、最近推送 2026-12-30T06:05Z，有 `SECURITY.md` 与 bug 报告模板）。它的传输面这次**没能实测**，因为**npm 发布的 CLI 根本不会开始监听**：`acw-relay start`（以及不带子命令的 `acw-relay`）什么都不打印、不开任何 socket，约 0.4 秒后以退出码 0 结束。看源码：`packages/mcp-relay/src/cli.ts` 用 `await import("./index.ts")` 启动服务（第 63 行），但 `index.ts` 的启动块只在 `if (import.meta.main) { … installShutdownHandlers(startServer()); }`（第 172 行，调用在第 201 行）里执行。`import.meta.main` 对被 import 的模块是 false，于是什么都不会跑；`Bun.build` 打包时把整块折叠成字面量 `if (false) {}`（打包后 `dist/cli.js` 第 2090 行），发出去的 `dist/cli.js` 里 `Bun.serve` 与 `startServer` 出现 **0** 次。Docker 镜像不受影响，因为它直接跑 `bun packages/mcp-relay/src/index.ts`（`deploy/mcp-relay/Dockerfile` 第 39 行）。npm 上 1.0.0、1.1.0、1.1.1、1.2.1、1.2.2 都是同一套构建方式（`0.0.0-stage` 是空占位包）。

**实测（2026-12-30，VM linux x86_64，bun 1.3.3（engines 写 >=1.4.0；根因在构建产物本身，与运行时版本无关），代理已清；1.2.2 tarball 解包到 `/tmp/c343/src/package`，旧版解包到 `/tmp/c343/v*`；脚本 `tmp/c343/probe1.sh`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | `bun dist/cli.js --help` | rc 0，20 行——CLI 分发正常 |
| B | `bun dist/cli.js migrate`，数据库不可达（`DATABASE_URL=mysql://acw:pw@127.0.0.1:3399/acw`） | rc 1 `connect ECONNREFUSED 127.0.0.1:3399`——分发正常，走到了 DB 路径 |
| C | **完全不设 env** 直接 `bun dist/cli.js start` | rc 0，stdout+stderr 0 字节，0.4 秒——启动期 fail-closed 守卫（`assertSecret("INTERNAL_API_SECRET")`、`assertPublicBaseUrl`、`databaseUrlProblem`）一个都没触发 |
| D | `DATABASE_URL=mysql://acw:pw@127.0.0.1:3399/acw INTERNAL_API_SECRET=<40×a> PUBLIC_BASE_URL=http://127.0.0.1:38125 PORT=38125 bun dist/cli.js start` | 1.5 秒内进程已退出，rc 0，输出 0 字节；`ss -ltnpH` 无 `:38125` 监听；全机监听 19 → 19 |
| E | `bun dist/cli.js`（不带子命令，默认 `start`） | rc 0，输出 0 字节 |
| F | 静态扫描 `dist/cli.js`（2,201 行、81,053 B） | `grep -c 'Bun\.serve'` = 0；`grep -c 'startServer'` = 0；`grep -c 'import\.meta\.main'` = 0；`if (false) {}` 出现在第 1042、2090 行（后者即 `index.ts` 启动块） |
| G | 旧版 tarball 1.0.0 / 1.1.1 / 1.2.1 | 每个都 `Bun.serve` = 0、`import.meta.main` = 0；1.0.0 与 1.2.1 跑 `start` 立刻退回 rc 0、0 字节输出 |

**来源。**

- `packages/mcp-relay/src/cli.ts` 第 63 行：`await import("./index.ts");`（在 `if (command === "start")` 内）。
- `packages/mcp-relay/src/index.ts` 第 172 行：`if (import.meta.main) {`——173–182 行是 `assertSecret`、`assertOptionalCredential`、`assertPublicBaseUrl`、`databaseUrlProblem`；185–201 行是过期状态复位、旧版 skills 迁移以及 `installShutdownHandlers(startServer());`。`startServer()`（第 115 行）包着 `Bun.serve({ port: PORT, hostname: HOST, … })`，`HOST = env("HOST", "127.0.0.1")`、`PORT = envInt("PORT", 8120)`；第 3 行注释写明 “Importing this module never starts listening.”
- `packages/mcp-relay/scripts/build-pkg.ts`：只把 `src/cli.ts` 交给 `Bun.build`，构建后不对产物做冒烟检查。
- `.github/workflows/release.yml`：`publish-npm` 只跑 `build:all`、`stage:npm`、`npm publish`，没有检查 staged 的 relay 是否真能监听（pc-agent 二进制有冒烟测试，relay 没有）。
- 打包后的 `dist/cli.js` 末尾（`src/cli.ts` + `src/index.ts`）是 `MAX_REQUEST_BODY_BYTES = 5 * 1024 * 1024; if (false) {}`——整个启动块在构建期就被消除了。

**说明。**

- （1）这是打包/可用性缺陷，不是漏洞：CLI 是拒绝启动，而不是以不安全的方式启动。因此账本记为 `won't start (not tested)`——监听 socket、OAuth 路由、`/mcp` 鉴权、CORS、Host/Origin 校验在 npm 产物上都没法实测；读源码能看到设计中的控制（默认只绑 `127.0.0.1:8120`、`/mcp` 强制 bearer、OAuth 2.1 + PKCE、`/internal/*` 走 HMAC 且限回环并拒绝带代理头），但未经实测。
- （2）同一根因里唯一沾安全边的地方：启动期的 fail-closed 守卫（`INTERNAL_API_SECRET` 长度/占位值、`PUBLIC_BASE_URL`、`DATABASE_URL`）以及 SIGINT/SIGTERM 优雅关闭在 npm 包里是死代码。该状态下什么都不监听，本身不构成暴露。
- （3）已按仓库的 Bug Report 模板公开提 bug：https://github.com/mansuf/ai-chat-workstation/issues/1 （「[Bug]: acw-relay start silently exits 0 and never listens — npm bundle has no startServer() (1.0.0–1.2.2)」）。`SECURITY.md` 只要求安全漏洞走私密渠道；这是功能缺陷。issue 里说明维护者确认后可提 PR（导出 `main()` 给 `cli.ts` 调用，并在发布工作流加打包冒烟检查）。
- （4）未验证：relay 真正的传输面（没有能起起来的服务，且上游源码依赖工作区包 `@ai-chat-workstation/shared`，本 VM 没装）；Docker 镜像 `mansuf/ai-chat-workstation-relay`；bun >=1.4.0 本身。

**判定：won't start (not tested)。** npm 上 1.0.0 到 1.2.2 的 CLI 都是空转，tarball 起不来服务，传输面未实测。上游报告：mansuf/ai-chat-workstation#1。

**证据。** `findings/ai-chat-workstation-relay.wont-start.txt`；探针 `tmp/c343/probe1.sh` → `tmp/c343/probe1_out.txt`（39 行）；registry 元数据 `tmp/c343_npm.json`；GitHub 仓库 `tmp/c343_gh_repo.json`、tree `tmp/c343_tree.json`、issue 响应 `tmp/c343_issue_resp.json`；上游源码快照 `tmp/c343/gh/`（`packages_mcp-relay_src_cli.ts`、`packages_mcp-relay_src_index.ts`、`packages_mcp-relay_scripts_build-pkg.ts`、`SECURITY.md`、`bug_report.yml`、`release.yml`、`Dockerfile_relay`）；tarball 源码 `tmp/c343/src/`。不在 `transport_surface.py` 中（无 socket）。