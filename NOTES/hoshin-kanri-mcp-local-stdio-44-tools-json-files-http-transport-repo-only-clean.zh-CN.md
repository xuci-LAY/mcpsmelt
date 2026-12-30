# `hoshin-kanri-mcp` 4.10.0：Hoshin Kanri X-Matrix 服务器，本地 JSON 模式——纯 stdio、44 个工具，HTTP 传输未随包发布——clean，无监听端口（129/周）

**结论。** `hoshin-kanri-mcp` 4.10.0（bin `hoshin-kanri-mcp` → `index-local.js`）是 Hoshin Kanri MCP 能力的本地半边：用 `@modelcontextprotocol/server/stdio` 的 `serveStdio`，在 `HOSHIN_DATA_DIR`（默认 `~/hoshin-data`）的纯 JSON 文件上提供 44 个工具、9 个 prompt。生产用 Streamable HTTP 传输（`index-streamable-http.js`，3101 端口、nginx 之后）在 GitHub 仓库里，但不在 npm 包内。包中无 `.listen(`、无 `createServer`、无 `node:http`/`net` 导入，本地入口无 `fetch(`。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install hoshin-kanri-mcp@4.10.0 --registry=https://registry.npmjs.org` 装进 `/tmp/c351/app`，7 个包、26 MB；全新 HOME，未设 `HOSHIN_DATA_DIR`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 静态 grep `index-local.js` + `lib/*.js` | `.listen(` 0、`createServer` 0、`http.createServer` 0、`express` 0、`hono` 0、`StreamableHTTP`/`SSEServerTransport` 0、`node:http`/`node:net`/`node:dgram` 0、`child_process` 0、本地入口 `fetch(` 0；`serveStdio` 1；`@resvg/resvg-js` 仅在 PNG 导出时懒加载，有像素/页数上限 |
| B | stdio 探针（`tmp/c351/probe_out.txt`） | initialize → serverInfo `hoshin-kanri-local` 4.10.0、协议 2025-06-18、caps tools+resources+prompts；`tools/list` → **44 个工具**；`prompts/list` → 9 个 prompt；`resources/list` → `hoshin://agenda` + `ui://hoshin/matrix`；`tools/call no_such_tool` → `isError: true` `Unknown tool: no_such_tool`；`whoami` → 本地模式、dataDir `~/hoshin-data`；`list_matrices` → 0 个矩阵 |
| C | 监听面 | 服务进程空闲及全部调用后拥有 **0** 条 `ss -ltnpH`；全机 19 → 19；stdout 只有 JSON-RPC，banner 走 stderr |
| D | 仓库内 HTTP 传输（仅读源码，未安装） | `app.listen(PORT)` 不指定 host（3101 在 nginx 后）；Origin 白名单 + 回环否则 403，ACAO 回显 Origin；`/mcp` 强制 Bearer（401 + WWW-Authenticate）；body 256 KB、批量 ≤ 20、按 principal/org/总数的 session 上限；无 Host 校验；`/health`、`/mcp/info` 开放 |

**来源。**

- `index-local.js`（45,910 B）：`const dataDir = process.env.HOSHIN_DATA_DIR || path.join(homedir(), 'hoshin-data')`；在 `@modelcontextprotocol/server` 上 `serveStdio`；`report_missing_capability` 只调 `localCapabilityReport(args)`，不发任何网络请求；未知工具返回 `{ error: 'Unknown tool: …' }` 且 `isError: true`。
- `lib/origin.js`、`lib/safe-endpoint.js`、`lib/listen-limits.js` 随包发布但 `index-local.js` 从未导入；它们与仓库里的 `mcp-server/index-streamable-http.js`（51,997 B）共用，README 明写后者"not part of the npm package"。
- `package.json` 的 `scripts.start`/`dev` 指向 `index-streamable-http.js`，该文件不在 tarball 里（`files` 只列 `index-local.js`、`lib/`、`README.md`、`LICENSE`）；bin 与 `start:local` 可用。
- 服务启动时创建 `~/hoshin-data/{config.json, cadences.json, ideas.json, themes.json, matrices/}`，普通 0644 JSON，不存凭据。
- 仓库 `wellknownmcp/hoshin-kanri`：公开、MIT、0 star、创建 2026-07-30、最后推送 2026-12-21、开启 issues、有 SECURITY.md（security@hoshin.app；范围含两种传输、`lib/`、`https://hoshin.app/mcp`、分享页；要求不要做压测/DoS）。

**备注。**

- (1) clean，不是 finding：npm 产物是纯 stdio，无入站 socket、本地入口无出站 fetch、无子进程；未知工具返回 `isError: true`；没有可泄露的凭据。
- (2) 观察项：三个传输防护模块随包发布但本地入口未用；`npm start` 在安装后的包里失败，因为 HTTP 文件是有意不发布的；仓库内 HTTP 服务监听所有网卡（nginx 后）、无 Host 校验，但有 Origin 白名单和强制 Bearer；自 2026-07-07 起 4 个 npm 版本。
- (3) 未上报：已发布包没有可报的缺陷；仓库 SECURITY.md 要求可被利用的问题走邮件而非 issue，对未发布 HTTP 服务的源码审阅发现其宣称的护栏均在位。
- (4) 未测：经 `@resvg/resvg-js` 的 PNG 导出；写工具；托管端点 `https://hoshin.app/mcp`；仓库内 HTTP 传输（未安装）。

**判定：clean (probed)。** 纯 stdio 的本地 JSON 模式，44 个工具 / 9 个 prompt，0 个监听 socket，无出站调用，未知工具返回 `isError: true`。

**证据。** `findings/hoshin-kanri-mcp.stdio.txt`；探针 `tmp/c351/probe.py`、`tmp/c351/probe_out.txt`；registry `tmp/c351_npm.json`；仓库 `tmp/c351_gh_repo.json`、`tmp/c351_tree.json`、`tmp/c351/repo/index-streamable-http.js`；源码快照 `tmp/c351/src/package/`。不在 `transport_surface.py` 中（无 socket）。
