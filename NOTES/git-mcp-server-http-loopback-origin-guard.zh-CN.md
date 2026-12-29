# `@cyanheads/git-mcp-server` 3.0.5：HTTP 模式只绑 127.0.0.1:3010，Origin 守卫只放回环源、外来 Origin 一律 403（9,526/周）

**结论。** `@cyanheads/git-mcp-server` 3.0.5（npm；Apache-2.0；**9,526 次下载**，2026-12-21 至 12-27 当周，2026-12-29 查询；仓库 `cyanheads/git-mcp-server`，250 star，57 fork，8 个 open issue，2026-12-26 最后推送，无 SECURITY.md）是本地 git 类 MCP server（30 个工具：clone、commit、diff、branch、merge、rebase、cherry-pick、stash、tag、worktree），基于 `@cyanheads/mcp-ts-core`（实解析 0.13.29）。默认传输是 stdio（0 监听，30 个工具全带注解；10 个只读、20 个写仓库）。显式开启 `MCP_TRANSPORT_TYPE=http` 后只监听 **`127.0.0.1`**（默认端口 3010），`MCP_AUTH_MODE` 默认 `none`，但框架的 Origin 守卫会在进入 MCP handler 之前把任何非回环的浏览器 `Origin` 拒成 **403 `Invalid origin. DNS rebinding protection.`**；README 另有一条明确提示：HTTP 容器暴露到回环之外前必须设 `MCP_AUTH_MODE`。clean (probed)，无需上报。

**实测（2026-12-29，vm linux，node v24.24.0，代理已清，`HOME=/tmp/c298/home`，cwd `/tmp/c298/wd`）。**

| 检查 | 观察 |
|---|---|
| 包 | 3.0.5，发布于 2026-12-26T17:52:43Z（85 个版本，首版 2025-04-02）；Apache-2.0；tarball 660,772 B，sha256 `5422755c1efc35b942523db2cbf6a7aa9a306afbeeac364c7207b317f064711c`，shasum `1828c3485f322658d127b67ebb52a68d907a8590`，解包 2,898,822 B，640 文件；依赖 `@cyanheads/mcp-ts-core ^0.13.27`（实解析 0.13.29）、`cross-spawn ^8.0.0`、`pino-pretty ^13.2.0`、`zod ^4.6.7`；bin `git-mcp-server -> dist/index.js`；engines node >=24（或 bun >=1.4.4），PATH 需 git >=2.24 |
| 静态默认值（框架 0.13.29） | `dist/config/index.js` L236–237：`mcpHttpPort` 默认 `3010`，`mcpHttpHost` 默认 `127.0.0.1`；L316 `mcpAuthMode` 默认 `none`；L302 `mcpAllowedOrigins` 未设 |
| 静态 Origin 守卫 | `dist/mcp-server/transports/http/httpTransport.js` L53 `LOOPBACK_ORIGIN_RE` = localhost / 127.0.0.1 / [::1] 任意端口；L305–306 `isAdmittedOrigin`；L364–373 非放行 `Origin` → 403 `{"error":"Invalid origin. DNS rebinding protection."}`；不校验 Host 头（边界是只绑回环） |
| stdio 运行（默认） | rc 0；`initialize` → `protocolVersion 2025-06-18`、`serverInfo git-mcp-server 3.0.5`；stderr `ServerInit` 列出 **30 个工具**（`git_set_working_dir`、`git_status`、`git_wrapup_instructions`、`git_diff`、`git_log`、`git_show`、`git_blame`、`git_reflog`、`git_list_refs`、`git_changelog_analyze`、`git_add`、`git_commit`、`git_restore`、`git_reset`、`git_stash`、`git_clean`、`git_switch`、`git_branch`、`git_tag`、`git_merge`、`git_rebase`、`git_cherry_pick`、`git_revert`、`git_remote`、`git_fetch`、`git_pull`、`git_push`、`git_clone`、`git_init`、`git_worktree`）、1 个 resource `working-directory`、1 个 prompt、1 个 skill；0 监听 |
| http 运行：`MCP_TRANSPORT_TYPE=http MCP_HTTP_PORT=7393` | `ss` 19 → 20：`LISTEN 127.0.0.1:7393`；stderr：`MCP_ALLOWED_ORIGINS is not set — CORS is wildcard for CLI clients; browser Origin headers are restricted to loopback. Set MCP_ALLOWED_ORIGINS for production deployments accepting remote browser origins`、`Authentication is disabled ('none' mode).`、`Authentication is disabled; MCP endpoint is unprotected.`、`HTTP transport listening at http://127.0.0.1:7393/mcp` |
| ├ `GET /healthz` | 200 `{"status":"ok"}`，`access-control-allow-origin: *`，`vary: Origin` |
| ├ `POST /mcp initialize`，`Host: rebind.evil.example`，**无 Origin** | 200 SSE，签发 `mcp-session-id`，`serverInfo git-mcp-server 3.0.5`（不校验 Host；边界是回环绑定） |
| ├ `POST /mcp initialize`，`Origin: http://rebind.evil.example` | **403** `{"error":"Invalid origin. DNS rebinding protection."}`；stderr `Rejected request with invalid Origin header` |
| ├ `POST /mcp initialize`，`Origin: http://localhost:9999` | 200 SSE（回环源放行） |
| ├ `POST /mcp initialize`，`Origin: http://127.0.0.1:9999` | 200（回环源放行） |
| ├ `POST /mcp initialize`，`Origin: https://claude.ai` | **403**（未设 `MCP_ALLOWED_ORIGINS` 时远程浏览器源被拒） |
| ├ `OPTIONS /mcp`，`Origin: http://rebind.evil.example` | 204，`access-control-allow-origin: *`，只给基础 allow-headers（`Content-Type,Authorization,Mcp-Session-Id,MCP-Protocol-Version`）；随后的 POST 即上面的 403 |
| ├ `OPTIONS /mcp`，`Origin: http://localhost:9999` | 204，多给 `Mcp-Method,Mcp-Name,Last-Event-ID` |
| ├ `POST /mcp tools/list`（带会话） | 200 SSE，约 246 KB，**30 个工具**全带 `annotations`（10 个 `readOnlyHint:true`，20 个写工具含 `git_push`、`git_reset`、`git_clean`） |
| ├ `POST /mcp tools/call git_status` `{}` | `isError:true`，结构化错误 `-32007 No git repository could be resolved for this call`（需要 `path` 或先 `git_set_working_dir`） |
| ├ `POST /mcp tools/call git_status` `{"path":"/tmp/c298/repo"}` | 200：分支 `master`、HEAD `aa9f2d2…`、clean true —— 本地只读 git 调用经 HTTP 可用 |
| ├ `POST /mcp tools/call git_log` `{"path":"/tmp/c298/repo","limit":2}` | 200：列出 2 个提交（`second`、`init`） |
| ├ 不带会话 `POST /mcp tools/list` | 400 `Bad Request: Server not initialized` |
| 文件系统 | `HOME` 与 cwd 均未写文件；SIGTERM 后 `ss` 回 19 |

**出处。** npm 3.0.5 tarball（`dist/index.js` 调 `@cyanheads/mcp-ts-core` 的 `createApp`，HTTP 栈在框架包里，caret 范围实解析为 0.13.29）；npm README 写明 `MCP_TRANSPORT_TYPE`（默认 `stdio`，可选 `http`）、`MCP_HTTP_PORT` 3010、`MCP_SESSION_MODE`、`MCP_AUTH_MODE`（`none`/`jwt`/`oauth`，默认 `none`），并就 HTTP 容器写道：“always set `MCP_AUTH_MODE` (`jwt` or `oauth`) before exposing it beyond loopback and set `GIT_BASE_DIR` to confine operations to the mounted repository volume”。npm README 的表格没列 `MCP_HTTP_HOST` 与 `MCP_ALLOWED_ORIGINS`，框架的环境变量 schema 里有。

**备注。** `MCP_AUTH_MODE=none` 是有文档的默认值，端点又只绑回环，所以提供方没加第二道门；挡住浏览器页面的是 Origin 守卫而不是令牌。不带 `Origin` 的本地进程本来就得先能访问 127.0.0.1（拿到的是全套 30 个工具：20 个写工具作用于传入的仓库 path 或 `GIT_BASE_DIR`，这对本地 git server 是设计使然）。不校验 Host 头（与只绑回环的口径一致）。未测：`MCP_AUTH_MODE=jwt`/`oauth`、`MCP_ALLOWED_ORIGINS` 覆盖、`MCP_HTTP_HOST` 绑非回环地址、写工具（`git_commit`、`git_push` 等）、Docker 镜像 `ghcr.io/cyanheads/git-mcp-server`（默认 HTTP + stateless）、Windows/macOS。

**判定：clean (probed)。** 默认只绑回环 + 只放回环源的 Origin 守卫（外来 Origin → 403）+ 有文档的 `MCP_AUTH_MODE` 与暴露到回环之外的安全提示；符合 `transport_surface` 的「回环 HTTP 且校验 Origin → clean」口径。

**证据。** `findings/git-mcp-server.transport.txt`；探针脚本 `tmp/c298_probe.sh`、`tmp/c298_probe2.sh`、`tmp/c298_probe3.sh`，输出 `tmp/c298_probe_out.txt`、`tmp/c298_probe2_out.txt`、`tmp/c298_probe3_out.txt`；解包与依赖安装目录 `/tmp/c298/st/package`。