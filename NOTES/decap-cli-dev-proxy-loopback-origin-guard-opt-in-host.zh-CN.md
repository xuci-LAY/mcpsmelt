# `@decap/cli` 0.2.1：一个无鉴权的 CMS 开发代理，默认只绑回环、外部 Origin 一律 403，只有你明确让它暴露才暴露（14,845/周）

**结论。** `@decap/cli` 0.2.1（`decap dev`，`npx decap-server` 的继任者）是给 Decap CMS `proxy` 后端用的本地 HTTP 代理，**完全没有鉴权**；`decap mcp` 是另一个纯 stdio 的 MCP server，不开任何端口（npm；MIT；2026-10-08 起 8 个版本，0.2.1 于 2026-12-16 发布；tarball sha256 `9c5c8bf8…`，9 个文件，解包 334,123 B；bin `decap` → `dist/cli.cjs`；依赖 express、cors、joi、zod、@modelcontextprotocol/sdk；仓库 decaporg/decap-cms 的 `packages/decap`，19,519 star，SECURITY.md 只收私下报告）。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c318/app`，仓库目录 `/tmp/c318/repo`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `decap dev --port 7391 --dir /tmp/c318/repo`（不设 `BIND_HOST`、`ORIGIN`） | 日志 "listening on port 7391 (this machine only; pass --host 0.0.0.0 to expose it)"；`ss` → `127.0.0.1:7391` + `[::1]:7391`；LAN 地址 → connection refused |
| B | `POST /api/v1 {"action":"info"}` 配不同 `Origin` | 无 Origin / `http://localhost:5173` / `http://127.0.0.1:3000` / `https://localhost:8443` → 200 `{"repo":"repo","publish_modes":["simple"],"type":"local_fs"}`，ACAO 回显匹配的 Origin；`http://evil.example`、`http://sub.localhost:5173`、`null`、`http://127.0.0.1.evil.example` → **403** `Origin … is not allowed; set ORIGIN to the CMS origin`，无 ACAO |
| C | `Host` 头，无 Origin | `evil.example`、`0.0.0.0:7391`、`127.0.0.1.nip.io:7391` → **403** `Host … is not allowed`；`127.0.0.1:9999`、`localhost`、`[::1]:7391`、`LOCALHOST:7391`、`evil.localhost:7391` → 200 |
| D | 预检 / 错误路径 | `OPTIONS /api/v1` localhost Origin → 204 回显 + `Allow-Methods GET,HEAD,PUT,PATCH,POST,DELETE`；evil Origin → 403；畸形 JSON → 400 Express HTML 栈页（含本机 `node_modules` 路径）；未知 action → 422；form-encoded → 422 `"action" is required`；`GET /` → 404 |
| E | `BIND_HOST=0.0.0.0` 端口 7392，ORIGIN 未设 | 警告 "The proxy has no authentication: anyone who can reach 0.0.0.0:7392 can read and write files in your repository"；LAN `{"action":"info"}` → 200（无鉴权）；外部 `Origin: http://cms.example` → 仍 403；`Host: evil.example` → 200（非回环绑定时 Host 护栏关闭） |
| F | `BIND_HOST=0.0.0.0 ORIGIN=*` 端口 7393 | 只警告无鉴权；任意 `Origin`（evil、`null`、无）→ 200 `ACAO: *`，LAN 同样 |
| G | `decap login` 回调（源码） | `server.listen(0, '127.0.0.1')`；只认 `/callback`；24 字节 `state` 先于 error/code 校验；5 分钟超时；拿到 code 即关闭 |
| H | 清理 | 三个实例全部 kill；`ss -ltnpH` 回到 19 |

**出处。**

- `packages/decap/src/dev/server.ts:55-103`：未设 host → `listen(port,'127.0.0.1')` 加 `::1`；设了 host → `listen(port,host)`，非回环时打印无鉴权警告；README 第 33 行："the server has no authentication, so only pass `0.0.0.0` … on a network you trust"。
- `src/dev/middlewares/common/index.ts:38-75`：`requestGuard` 挂在 `/api/v1` —— Origin 必须缺失、等于 `ORIGIN`、匹配 `/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/`，或 `ORIGIN='*'`；`BIND_HOST` 未设或为回环时 Host 必须是回环名（`localhost`、`*.localhost`、`::1`、`127.x.x.x`）；之后 `cors({origin: allowedOrigin})` + `express.json({limit:'50mb'})`。
- `src/dev/middlewares/localFs|localGit/index.ts`：唯一路由是 `POST /api/v1`，过 joi 校验（`pathTraversal(repoPath)`）。
- `src/mcp.ts:96` 只用 `StdioServerTransport`；`src/login.ts:137-209` 回环回调 + state + PKCE S256。
- `SECURITY.md`（仓库根）要求走私下 advisory、90 天披露。

**备注。**

- （1）判为 by design 而非 clean 或 finding：该代理刻意不做鉴权（本地开发工具），项目文档与运行期警告都写明这一点；同时默认带有真实护栏：只绑回环、Host 白名单、Origin 403、非 `--origin '*'` 时不会出现 `ACAO: *`。
- （2）观察项而非 finding：`ORIGIN=*` 会让 `cors` 回 `ACAO: *` 并放掉 Origin 护栏（显式选择）；`*.localhost` 能过 Host 护栏；`--host 0.0.0.0` 时 Host 护栏按设计关闭；畸形 JSON 泄露 Express 栈页；`X-Powered-By: Express`；`cors` 作用于全路径（未知路径预检 204、无 ACAO）。
- （3）同一个 npm 包还带 `decap mcp`（stdio；工具有注解、无监听）和 `decap login`（127.0.0.1:0、先查 state），都不是 HTTP 面。
- （4）未实测：真实浏览器、`MODE=git` 提交流、`decap login`/`decap mcp` 端到端（需要活的 Decap Turbo 账号）、Windows/macOS、Node 20–22、0.2.1 之后的 `main`。

**判定：not a finding（by design）。** 零配置时 `decap dev` 只监听回环（127.0.0.1 + ::1），任何非回环 `Host` 与外部/`null` `Origin` 一律 403，只回显允许的 Origin；要暴露（`--host`、`--origin '*'`）是显式、有警告、写入文档的选择，`SECURITY.md` 也要求走私下 advisory。

**证据。** `findings/decap-cli.transport.txt`；探针 `tmp/c318_probe.py`，输出 `tmp/c318_probe_A.txt`、`tmp/c318_probe_C.txt`、`tmp/c318_probe_D.txt`；源码从 `*.cjs.map` 还原到 `/tmp/c318/decap_src/`；运行日志 `/tmp/c318/run/{A,C,D}.log`。