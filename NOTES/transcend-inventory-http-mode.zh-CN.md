# HTTP 模式是可选的、回环时有 Host 守卫，但 `--host 0.0.0.0` 且不带 `--public-url` 时任何调用方都能拿环境变量里的 API key 跑工具：@transcend-io/mcp-server-inventory（15,516/周）

**结论。** `@transcend-io/mcp-server-inventory` 1.6.1（npm，Transcend；2026-12-20..26 周下载 15,516，共享包 `@transcend-io/mcp-server-base` 5.1.1 为 28,812/周）默认 stdio。可选的 `--transport http` 来自共享 base，三种形态里前两种做得稳：默认回环 `127.0.0.1:3000/mcp` 带 MCP SDK 的 Host 校验；`--public-url` 模式强制 OAuth Bearer introspection 且故障时拒绝放行。问题在第三种组合：`--host 0.0.0.0` + 环境变量 `TRANSCEND_API_KEY` + 不设 `--public-url`——启动只打一行 SDK 警告，之后任何无凭据的 HTTP 调用方都能用运维者的 key 调工具。

**本次实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME`）。** `npm pack` 两个包（`inventory` 31,930 B、`base` 199,719 B），在 `/tmp/c246/` 安装 `1.6.1`，跑 stdio JSON-RPC 与五种 HTTP 组合（`ss -ltnH` 看监听地址；把 `TRANSCEND_API_URL` 指到 `127.0.0.1:4999` 的本地抓包服务看外发凭据）。

| 运行 | 监听 | 无凭据 `initialize` / `tools/list` | 备注 |
|---|---|---|---|
| stdio + 占位 `TRANSCEND_API_KEY` | 无 | 2025-06-18，26 工具 | `serverInfo.version` 1.6.1，26 个都带注解，rc 0 |
| `--transport http`（无 env key） | `127.0.0.1:3000` | 200 + 会话，26 工具 | `Host: evil.example` → 403 `Invalid Host`；异源 `Origin` → 200 无 ACAO；`/health` 200 |
| `--transport http --host 0.0.0.0` | `0.0.0.0:3001` | 从非回环地址 200，26 工具 | stderr 打 MCP SDK 关于 0.0.0.0 无 DNS rebinding 保护的警告 |
| `--host 0.0.0.0` + env `TRANSCEND_API_KEY` | `0.0.0.0:3002` | 200，`tools/call inventory_list_data_silos` 成功 | 抓包显示匿名调用方触发的上游请求带 `Authorization: Bearer <env key>` |
| `--public-url` + 占位 introspection 凭据 | `127.0.0.1:3003` | 401 `WWW-Authenticate: Bearer resource_metadata=...` | 正常返回 PRM 元数据；假 Bearer → 503（introspection 异常时拒绝放行）；`/health` 仍 200 |

**代码位置。** base 暴露 `--transport stdio|http`（默认 stdio）、`--port`、`--host`、`--mcp-path`、`--cors-origin`、`--public-url` 及 `TRANSCEND_HTTP_PORT` / `TRANSCEND_HTTP_HOST`（`dist/index.mjs:6127-6210`）。默认 host 是 `127.0.0.1`，Express 用 MCP SDK 的 `createMcpExpressApp({ host })`，回环下 `Host: evil.example` 被 403。未设 `--public-url` 时不装 bearer 中间件：每请求用 `tryResolveAuth(req.headers)`（cookie + org 头，或 API key 头），并回退到 `process.env.TRANSCEND_API_KEY`（`dist/index.mjs:4485-4514`）。`/health` 注册在 public-url 守卫之前，任何模式下都免鉴权 200（只返回 status/name/version）。不设 `--cors-origin` / `TRANSCEND_MCP_CORS_ORIGINS` 就没有 CORS；设了则 `credentials: true`。

**这是文档写明的设计，不算缺陷。** `transcend-io/tools` 的 `packages/mcp/DEPLOYMENT.md` 写明 public hosted 模式是 opt-in，不设时保持「auth-free session initialization for the sidecar pattern」（L62），把 `TRANSCEND_API_KEY` 环境回退列为第 3 种认证方式，并给了 `TRANSCEND_HTTP_HOST=0.0.0.0` + `-e TRANSCEND_API_KEY=...` 的 Docker 示例；`packages/mcp/README.md` 把「Remote hosting / multi-user deployment」指向 `--transport http`。因此判定 `not a finding (by design)`。

**要避的坑。** 那份 Docker / 多用户配方离「开放租户 key」只差一个参数：绑 `0.0.0.0`、设了 `TRANSCEND_API_KEY`、却没设 `--public-url`（及 introspection client id/secret）时，能连到端口的任何人都能列目录并用你的 key 调任何工具——SDK 的警告只说「DNS rebinding protection」，在容器日志里很容易漏看。要么保留默认回环、放在能按用户注入 API key/cookie 的反向代理后面，要么开启 `--public-url`（只认 OAuth Bearer）；若走 sidecar 模式，别设 `TRANSCEND_API_KEY`，匿名请求就没有可回退的 key。同系列 `@transcend-io/mcp-server-*` 共用这个 base，规则对整个套件适用（base 28,812/周）。

**判定。** 账本 `@transcend-io/mcp-server-inventory` 从 `clean (probed)` 改为 `not a finding (by design)`，并加入 `transport_surface.py`（72 台、9 台按设计）；周下载 116,510 → 15,516，工具 24 → 26（1.6.1）。不提上游 issue：行为有文档，受守卫的模式按说明工作。

**证据。** `findings/transcend-inventory.transport.txt`；探针脚本在 `/tmp/c246/`。
