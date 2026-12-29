# `keycloak-model-context-protocol` 1.1.0：纯 stdio 的 Keycloak 管理 MCP server，0 监听端口、配置缺失快速失败、工具注解齐全（328/周）

**结论。** `keycloak-model-context-protocol` 1.1.0（npm；MIT；**328 次下载**，2026-12-22 至 12-28 当周，2026-12-29 查询；仓库 `ChristophEnglisch/keycloak-model-context-protocol`，49 star，10 fork，3 个 open issue，2026-10-26 最后推送，有 `SECURITY.md`）是一个 Keycloak 管理 MCP server，**只走 stdio**（`@modelcontextprotocol/server/stdio` 的 `serveStdio`，`dist/` 里没有任何 HTTP 监听代码）。缺 `KEYCLOAK_URL` 或凭据时以 `ConfigError` 快速失败；远端 `KEYCLOAK_URL` 用了明文 `http://` 会打 WARN；所有工具都带注解；`KEYCLOAK_MCP_READ_ONLY=true` 时非只读工具全部不注册。clean (probed)，无需上报。

**实测（2026-12-29，vm linux，node v24.24.0，npm 11.21.3，代理已清，`HOME=/tmp/c301/home`，包装在 `/tmp/c301/app`）。**

| 检查 | 观察 |
|---|---|
| 包 | 1.1.0，发布于 2026-10-26T20:33:50Z（共 7 个版本，首版 2025-01-06）；MIT；tarball 59,664 B，sha256 `451e448f81e0578a85a22561787125871235619c1360b16fe8e6f83d958f74e1`，shasum `264135c05ac759e974105fb3c3ae4647056181d4`，解包 291,454 B、61 文件；依赖 `zod ^4.6.7`、`@modelcontextprotocol/server ^2.4.0`、`@keycloak/keycloak-admin-client ^26.8.1`；bin `keycloak-model-context-protocol -> dist/index.js`；engines node >=22；维护者 `christoph2000englisch@gmail.com` |
| 静态传输面（`dist/index.js` 与整个 `dist/`） | 只有 `import { serveStdio } from "@modelcontextprotocol/server/stdio"` → `serveStdio(() => createServer(...))`；无 `http.createServer`、无 `listen(`、无 Express、无 SSE/Streamable HTTP transport，`dist/` 与 README 里都没有 `--port`/`--transport` 开关；README 写明“Works with Claude Desktop, Claude Code, VS Code, Cursor and any stdio MCP client. Requires Node.js 22 or newer.” |
| 静态配置（`dist/config.js`） | zod `EnvSchema`：`KEYCLOAK_URL` 必填 http(s) URL；`KEYCLOAK_CLIENT_ID`/`KEYCLOAK_CLIENT_SECRET`（client_credentials）或 `KEYCLOAK_USERNAME`/`KEYCLOAK_PASSWORD`（password，旧别名 `KEYCLOAK_ADMIN*` 会告警）；另有 `KEYCLOAK_MCP_READ_ONLY`、`KEYCLOAK_MCP_REALMS`、`KEYCLOAK_MCP_ALLOW_MASTER_WRITE`（默认 false）、`KEYCLOAK_MCP_TOOLSETS`（core、groups、roles、clients、sessions、events、security、all）、`KEYCLOAK_MCP_REQUIRE_CONFIRMATION`（默认 true）、超时、日志级别；缺 URL 或凭据 → `ConfigError` → stderr + `process.exit(1)` |
| 无环境变量 | **rc 1**，stderr `Invalid configuration:` / `- KEYCLOAK_URL: is required (base URL of the Keycloak server)`；stdout 为空 |
| `KEYCLOAK_URL=http://example.com`（远端明文 http） | 能启动（EOF 后 rc 0），但打 **WARN**：`KEYCLOAK_URL … plain http:// for the remote host 'example.com'; token and credentials travel unencrypted. Use https://.`——日志行会把关键词打码成 `***`（stderr 可见） |
| `KEYCLOAK_URL=https://example.com` + `KEYCLOAK_MCP_TOOLSETS=all` | 启动并记录全部 7 个 toolset；`KEYCLOAK_URL=http://127.0.0.1:7999` + 用户名密码启动，grantType `password` |
| stdio `initialize` | `protocolVersion 2025-06-18`，`serverInfo keycloak-model-context-protocol 1.1.0`；capabilities `tools(listChanged)`、`completions`、`prompts(listChanged)`、`resources(listChanged)`；`ping` → `{}` |
| **监听端口** | 按 pid 过滤 `ss -ltnpH`：**0**；`/proc/<pid>/fd` 里 socket fd：**0**（三次 stdio 会话均如此） |
| `tools/list` 默认 toolsets | **16 个工具**，全部带 `annotations`（8 个 `readOnlyHint: true`，8 个 `destructiveHint: true`：`user_create`、`user_update`、`user_delete`、`user_send_actions_email`、`user_group_add`、`user_group_remove`、`user_role_assign`、`user_role_revoke`）；只读工具 `realm_list`、`realm_get`、`user_search`、`user_get`、`group_list`、`group_members_list`、`role_list`、`user_roles_list` |
| `tools/list` `KEYCLOAK_MCP_TOOLSETS=all` | **24 个工具**，全部带注解：14 个只读、10 个 destructive；新增 `client_list`、`client_get`、`user_sessions_list`、`user_logout`、`event_list`、`admin_event_list`、`user_brute_force_status`、`user_brute_force_unlock` |
| `tools/list` `all` + `KEYCLOAK_MCP_READ_ONLY=true` | **14 个工具**，全部 `readOnlyHint: true`、0 个 destructive（写/敏感工具不注册） |
| `prompts/list` | 4 个 prompt：`onboard_employee`、`offboard_employee`、`audit_realm_security`、`investigate_failed_logins` |
| `resources/list`、`resources/templates/list` | 1 个静态资源 `keycloak://realms`；模板 `keycloak://realms/{realm}`、`keycloak://realms/{realm}/security-summary` |
| `tools/call realm_list`（Keycloak 不可达） | `isError: true`，`Cannot reach Keycloak at http://127.0.0.1:7999. Check KEYCLOAK_URL, network connectivity and TLS settings.`（不崩溃，stdio 会话继续响应 `ping`） |
| `tools/call user_delete` 打 `master` 且未带 confirm | `isError: true`，`Write operations in the 'master' realm are disabled. Set KEYCLOAK_MCP_ALLOW_MASTER_WRITE=true to allow them.`——护栏在任何出站请求之前触发 |
| `tools/call user_update` 打 `demo`、`confirm:true` 但无字段 | `isError: true`，`Provide at least one field to update.`（不外发） |
| 收尾 | 所有 stdio 子进程正常退出（rc 0）；未开任何监听；`ss` 保持 19 |

**出处。** npm 1.1.0 tarball：`dist/index.js` 只用 `serveStdio`（来自 `@modelcontextprotocol/server/stdio`），`loadConfig()` 包在 try/catch 里，`ConfigError` 写 stderr 后 `process.exit(1)`；`dist/config.js` 的 `EnvSchema` 与 `loadConfig()`（缺凭据/矛盾授权抛 `ConfigError`；非回环明文 `http://` URL 追加警告；只读与 toolset 在此解析）；`dist/guards.js` L25-33（master 域写保护）与 L44-51（`requireConfirmation`：`confirm !== true` 且要求确认时抛 `confirmation_required` 并附预览）；README：stdio 客户端列表、“Every tool that changes data is destructive or sensitive… first call returns a preview and changes nothing”、`KEYCLOAK_MCP_READ_ONLY` / `KEYCLOAK_MCP_REALMS` / master 写保护，威胁模型见 `SECURITY.md` 与 `docs/security.md`。

**备注。** 该 server 只有出站调用（Keycloak token 端点 + Admin REST API），不开任何入站 socket，所以传输面问题（“谁能访问到它”）归结为 MCP 客户端本身。两点小观察，都不是传输面 finding：远端 `KEYCLOAK_URL` 用明文 `http://` 时只打警告仍会启动（文档化取舍，未硬拒）；在 `/tmp/c301/app` 安装生产依赖无需 `--legacy-peer-deps` 折腾，顶层 10 个包（29 MB）。未测：真实 Keycloak 实例（登录、password grant、token 刷新、任何工具成功返回）、可达 Keycloak 下的预览-确认流程、复合角色授予管理权限的检测、启动行之外的日志脱敏、Windows/macOS。

**判定：clean (probed)。** 纯 stdio（0 监听端口，无 HTTP/SSE/Streamable HTTP 代码路径）、配置快速失败、远端明文传输告警、工具 100% 带注解且有可用的只读过滤与 master 域写保护；符合 `transport_surface` 的「纯 stdio，0 监听 → clean」口径。

**证据。** `findings/keycloak-model-context-protocol.transport.txt`；探针脚本 `tmp/c301_probe.py`，输出 `tmp/c301_probe_out.txt`（40 行）、`tmp/c301_probe2_out.txt`（prompts/resources/realm_list）、`tmp/c301_probe3_out.txt`（工具注解与护栏调用）；原始 `tmp/c301_init_resp.json`、`tmp/c301_tools.json`；解包目录 `/tmp/c301/kc/package`，安装副本 `/tmp/c301/app`。