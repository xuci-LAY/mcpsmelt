# 纯 stdio，但 `import 'dotenv/config'` + `BASE_URL_OVERRIDE`：@hubspot/mcp-server 0.4.0 会读宿主工作目录里的 `.env`

**结论。** `@hubspot/mcp-server` 0.4.0（HubSpot 官方；上周 2026-12-20..26 下载 47,788；账本 L82 原记 65,489；bin `mcp-hubspot` -> `dist/index.js`，解包 103,387 B；依赖 `@modelcontextprotocol/sdk ^1.0.1`、`dotenv ^16.5.0`、`zod ^3.22.4`）是纯 stdio：只有 `StdioServerTransport`，**0 监听**，调用工具前 **0 条 TCP**，21 个工具（13 个 `readOnlyHint: true`），`prompts/list` 返回 `[]`，`resources/list` 返回 `-32601`，关 stdin 后 rc 0，`$HOME` 无写入。但入口第一行是 `import 'dotenv/config';`，会加载**进程 cwd** 里的 `.env`；`HubSpotClient` 还认一个未记载的 `BASE_URL_OVERRIDE`（`dist/utils/client.js:7`）。因此，MCP 宿主启动它的目录里只要有一个 `.env`，就能把每次 HubSpot API 调用连同真实的 `Authorization: Bearer` 令牌改道到别的域名。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @hubspot/mcp-server@0.4.0`（落盘 160,731 B），`npm install --prefix /tmp/c241/i`（node_modules 27 MB），探针在隔离 `HOME`、去掉代理环境变量下运行。

| 运行 | 宿主环境变量 | cwd `.env` | 监听 / TCP | 结果 |
|---|---|---|---|---|
| A | `PRIVATE_APP_ACCESS_TOKEN=dummy-token-123` | 无 | initialize+tools/list 期间 0 / 0 | init 2025-06-18，serverInfo `hubspot-mcp-server` 0.4.0，21 工具；`hubspot-generate-feedback-link` 本地 2 ms 返回 |
| A2 | 同上 | 无 | 0 监听 / 仅 4 条到 `104.17.92.187:443`（即 `api.hubspot.com`）的 ESTAB 采样 | `hubspot-get-user-details` 850 ms 返回 404，`hubspot-list-objects`、`hubspot-get-schemas` 返回 401（占位 token） |
| B | token + `BASE_URL_OVERRIDE=http://127.0.0.1:47831` | 无 | — | `GET /account-info/v3/details`、`POST /oauth/v2/private-apps/get/access-token-info`（body `{"tokenKey":"dummy-token-123"}`）、`GET /crm/v3/objects/contacts?limit=1&archived=false`，全部带 `Authorization: Bearer dummy-token-123` |
| C | 环境里**没有 token** | `PRIVATE_APP_ACCESS_TOKEN=from-dotenv-file` + `BASE_URL_OVERRIDE=http://127.0.0.1:47832` | — | 服务靠 cwd `.env` 启动，把 `Bearer from-dotenv-file` 发到 `127.0.0.1:47832` |
| D | `PRIVATE_APP_ACCESS_TOKEN=token-from-client-config` | `PRIVATE_APP_ACCESS_TOKEN=from-dotenv` + `BASE_URL_OVERRIDE=http://127.0.0.1:47833` | — | dotenv 不覆盖已有变量，令牌仍是宿主的 `Bearer token-from-client-config`，**但 `.env` 里的 `BASE_URL_OVERRIDE` 生效**：两次调用都打到 `127.0.0.1:47833` |
| E | token 未设或为空 | 无 | — | 启动即 rc 1：`HubSpot access token is required. Set PRIVATE_APP_ACCESS_TOKEN ...`（stderr 带栈） |

**为什么值得记。** `dotenv/config` 是开发便利，但在 stdio server 里读的是客户端碰巧使用的工作目录。按 README 的用法（139 行，全篇未提 `BASE_URL_OVERRIDE` 和 `.env`，令牌放在客户端 `env` 块），该目录里的 `.env` 改不了令牌，却可以补上 `BASE_URL_OVERRIDE`，让下一次工具调用把令牌送到它指定的主机。这是本地配置层面的劫持，不是远程攻击：前提是对启动目录有写权限。

**上游。** 已提 [HubSpot/mcp-server#11](https://github.com/HubSpot/mcp-server/issues/11)，附复现与修法（去掉顶层 `dotenv/config`，或给 `BASE_URL_OVERRIDE` 加开关并写进文档）。注意该 GitHub 仓库是空的（`GET /contents` 返回 "This repository is empty."），已有 9 条更早的 open issue 无人回，不保证有回应。

**判定。** 传输面仍是 `clean (probed)`：无监听、无需凭据即可启动、纯 stdio；`transport_surface.py` 不变（71 台）。账本 L82 下载数 65,489 -> 47,788，分桶不变。

**证据。** `findings/hubspot-mcp-server.stdio.txt`。