# `@gonrocca/cortexmem` 1.4.0：回环 HTTP API 对每个响应发 `Access-Control-Allow-Origin: *` 且鉴权默认关——任意网页可跨源读写记忆库（16/周）

**结论。** `@gonrocca/cortexmem` 1.4.0（npm；MIT；**周下载 16**，2026-12-21 至 12-27，`tmp/c329/scan.json`；维护者 `gonrocca`；"Cortex — local-first persistent memory for AI coding agents (MCP server + HTTP API, SQLite, hybrid FTS5 + local embeddings)"）带一个 HTTP API，用 `memoria serve` 启动（`bin/memoria.mjs` L45-49 → `src/http-server.mjs`）。默认绑定 `127.0.0.1:7437`（`MEMORIA_HOST`，L223-224），网络侧确实如文档所说只监听回环。但每个响应（包括 `OPTIONS` 预检）都带 `Access-Control-Allow-Origin: *`、`Access-Control-Allow-Methods: GET, POST, PATCH, DELETE, OPTIONS` 和 `Access-Control-Allow-Headers: Content-Type, Authorization, X-Workspace-Id, X-User-Id`（L251-254）；鉴权是可选项：只有设置了 `MEMORIA_AUTH_TOKEN` 才开启 bearer 校验（`src/auth.mjs`：`if (!expected) return true;`）。未设 token 时 `resolveWorkspace` 对回环套接字回落到 workspace 1（`auth.mjs` L46）。`src/*.mjs` 全文不读取 `Host` 和 `Origin`。作者在 `auth.mjs` 的注释里假设"浏览器不能设置请求头"——但通配 CORS 加 `Allow-Headers` 让预检直接通过，而 `GET /api/memories/export` 根本不需要自定义头。结果：只要用户跑着 `memoria serve`，他访问的任何网页都能不带凭据跨源读取整个记忆库，并写入或删除记录。

**实测（2026-12-30，vm linux x86_64，node v24.24.0，清空代理，`HOME=/tmp/c346/home`，`MEMORIA_DATA_DIR=/tmp/c346/home/.memoria`；`npm i @gonrocca/cortexmem@1.4.0` 到 `/tmp/c346/app`，134 个包；`tmp/c346/probe1.sh` → `tmp/c346/probe1_out.txt`）。**

| 检查 | 观察 |
|---|---|
| 包 | 1.4.0，2026-10-06T13:15:46Z 发布（共 2 个版本：1.3.0、1.4.0）；MIT；33 个文件，解包 447,868 B；shasum `050352147068fcc07b86801b79b780987fb9d3da`（tarball sha1 一致）；bin `cortexmem`/`memoria` → `./bin/memoria.mjs`；engines node >=20；依赖 `@modelcontextprotocol/sdk ^1.12.1`、`better-sqlite3 ^12.10.0`；16/周 |
| 仓库 | npm 元数据的仓库与 issues 地址 `github.com/gonzalonicolasr/cortexmem` 在 GitHub 返回 **404**（用户存在，42 个公开仓库，其中没有 cortexmem）；`SECURITY.md` 404；主页 `https://cortexmem.com` → 200。无公开追踪地址：未上报；私下邮件草稿在 `tmp/c346_mail_draft.txt`（未发） |
| 静态 | `http-server.mjs` L223-224 `const host = process.env.MEMORIA_HOST \|\| '127.0.0.1'; server.listen(port, host)`；L251-254 每个响应设 CORS 头；L255 `OPTIONS → 204` 在鉴权 L259 之前；`auth.mjs` `checkAuthToken` 在 `MEMORIA_AUTH_TOKEN` 未设时放行，`resolveWorkspace` 对回环回落到 workspace 1；`src/*.mjs` 无 Host/Origin 读取 |
| 监听 | `ss` 19 → 20；`LISTEN 127.0.0.1:38461`（仅回环） |
| `GET /api/health`，带 `Origin: http://evil.example`、`Host: evil.example:38461` | 200，`ACAO: *` |
| `OPTIONS /api/memories`，外部 Origin，`Access-Control-Request-Headers: content-type, x-workspace-id` | 204，`ACAO: *`，`Allow-Methods: GET, POST, PATCH, DELETE, OPTIONS`，`Allow-Headers: Content-Type, Authorization, X-Workspace-Id, X-User-Id` |
| `GET /api/stats`，外部 Origin + 外部 Host，无 `X-Workspace-Id`、无凭据 | 200，`ACAO: *`，workspace 1 统计 JSON |
| `POST /api/memories`，外部 Origin + 外部 Host，无凭据 | 200，`ACAO: *`，`{"id":1,"action":"created",...}`——记录已写入 |
| `GET /api/memories/recent?limit=3` 与 `/api/memories/export`，外部 Origin | 200，`ACAO: *`，刚写入的记录 / 完整导出流 |
| `MEMORIA_AUTH_TOKEN=secret-probe-346`（换 38462 重启） | `OPTIONS` 仍 204 `ACAO: *`；不带 bearer 的 `GET /api/stats` → 401 `Unauthorized` |
| 清理 | SIGTERM；`ss` 回到 19 |

**来源。** npm 1.4.0 `src/http-server.mjs` L251-255（CORS 头 + 鉴权前的 `OPTIONS`）、L259-261（`checkAuthToken`）、L298-560（路由表）；`src/auth.mjs` L8-23（`checkAuthToken`）、L25-62（`isLoopback`、`resolveWorkspace`）；`bin/memoria.mjs` L45-49（`serve`）。文档：`docs/http-api.md`（"`X-Workspace-Id` is trusted as-is ... Do not expose the port directly"；`Authorization` "only if `MEMORIA_AUTH_TOKEN` is set"）、`docs/self-hosting.md` L61-68（"Security model"——绑 127.0.0.1、设 `MEMORIA_AUTH_TOKEN`、前面加反向代理）、`README.md` L167-168。均未提及 CORS 或浏览器来源访问。

**说明。** (1) 文档的威胁模型只考虑网络暴露；回环绑定守住了这一层，但 `ACAO: *` 加上允许 `X-Workspace-Id`/`Content-Type` 的预检，让任意网页（或 DNS 重绑定）绕过回环边界；`GET` 读取连预检都不需要。(2) 可跨源读取：`/api/memories/export`、`/api/memories/recent`、`/api/memories/search`、`/api/memories/:id`、`/api/context`、`/api/stats`、`/api/graph`、`/api/projects`、`/api/sessions/recent`、`/api/metrics`。可写（核对过路由表，未逐一实发）：`POST /api/memories`、`PATCH`/`DELETE /api/memories/:id`、`POST /api/forget`、`POST /api/decay`、`POST /api/sessions/:id/end`、`POST /api/projects/describe`、`POST /api/prompts`。记忆库里存的是编码 agent 保存的项目笔记、bug 修复、决策、偏好、路径与配置片段。(3) 设了 `MEMORIA_AUTH_TOKEN` 后读写路径返回 401；`OPTIONS` 仍在鉴权前返回 204 与 `ACAO: *`。(4) 未测：`MEMORIA_SEMANTIC_SEARCH`、`X-Cortex-Limits`/`x-cortex-admin-token` 路由、stdio MCP 传输。(5) 无公开追踪地址（仓库 404）：未发任何内容；草稿见 `tmp/c346_mail_draft.txt`。

**判定：finding (medium)**——`@gonrocca/cortexmem` 1.4.0 的 HTTP API 只绑回环，但对每个响应发 `Access-Control-Allow-Origin: *` 且鉴权默认关，任意网页可跨源读写记忆库。

**证据。** `findings/cortexmem.transport.txt`；`tmp/c346/probe1.sh` → `tmp/c346/probe1_out.txt`；静态源码 `tmp/c346/src/`；npm 元数据 `tmp/c346_npm.json`；仓库元数据 `tmp/c346_gh_repo.json`；候选池 `tmp/c329/scan.json`。
