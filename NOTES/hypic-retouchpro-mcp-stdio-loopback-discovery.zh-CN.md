# 纯 stdio、启动 0 套接字、发现文件锁死 127.0.0.1：醒图 @hypic/retouchpro-mcp（262,639/周）

**结论。** `@hypic/retouchpro-mcp`（npm；描述「醒图本地 MCP 连接器」；`latest` 0.3.4、`next` 0.6.0；2026-12-20..26 `last_week` 262,639，首次入账时为 119,387）是纯 stdio 的 MCP server，0 依赖：`bin/retouchpro-mcp.cjs` 仅 57 字节，`require` 一个 1.5 MB 打包的 `runtime/discovery.cjs`。两个版本在 `initialize`、`tools/list`、`tools/call retouch_status` 全程 0 监听、0 TCP、0 外发请求。它是字节跳动醒图（Hipic / RetouchPro）桌面版随附的连接器；README 仅支持 Windows x64 与 macOS。

**实测（2026-12-28，node 22.24.0，vm linux，隔离 `HOME`）。** `npm pack @hypic/retouchpro-mcp@0.3.4`（tgz 364,249 B）与 `@0.6.0`（370,710 B），解包到 `/tmp/c245/`，经 stdio JSON-RPC 驱动（`initialize`、`notifications/initialized`、`tools/list`、`tools/call retouch_status`、`tools/call retouch_begin_workflow`），前后用 `ss -ltnH` / `ss -tnp` 对比，并设 `HTTPS_PROXY`/`HTTP_PROXY` 指向记录 CONNECT 的本地代理。

| 版本 | `initialize` | 工具数 | 监听 / TCP | 代理记录外发 | `$HOME` 下写入 |
|---|---|---|---|---|---|
| 0.3.4（`latest`） | 2025-06-18，`serverInfo.version` 0.3.4 | 31 | 0 / 0 | 0 | `Library/Application Support/RetouchPro/agent/mcp-activity.jsonl`（0600） |
| 0.6.0（`next`） | 2025-06-18，`serverInfo.version` 0.6.0 | 33 | 0 / 0 | 0 | 同上 |

**静态面。** 打包代码里只有一种传输符号：`StdioServerTransport`；没有 `StreamableHTTPServerTransport`、`SSEServerTransport`、`createServer`、`.listen(`、`0.0.0.0`。工具带 `annotations`（`readOnlyHint` / `destructiveHint` / `idempotentHint` / `openWorldHint`）：0.6.0 有 33 个工具（比 0.3.4 的 31 个多 `retouch_open_download_website` 与 `retouch_search_panel_items`）；18 个标 `readOnlyHint: true`，5 个标 `destructiveHint: true`（`retouch_install_client`、`retouch_set_parameters`、`retouch_history`、`retouch_export`、`retouch_submit_operation`），其余 10 个 `readOnlyHint: false` 且 `destructiveHint: false`。`serverInfo` 版本与包版本一致（没有 SDK 版本混淆）。

**怎么找到 App——值得抄的部分。** MCP 进程本身不监听；是桌面 App 在回环上监听，并写一份连接记录到 `%APPDATA%\RetouchPro\agent\connection.json`（Windows）或 `~/Library/Application Support/RetouchPro/agent/connection.json`（macOS；可用 `RETOUCH_DISCOVERY_FILE` / `RETOUCH_DISCOVERY_APP_NAME` 覆盖，另有 macOS App Store 容器兜底）。连接器信任该记录前逐项校验：`schema === 1`、`product`、`status === "ready"`、`protocolMajor`、64 位十六进制 `token`、非空 `serviceId` / `appInstanceId`、整数 `pid` 与 `ownerPid`，且解析后的 URL 必须是 `http:`、`hostname === "127.0.0.1"`、路径为 `/`、无 search/hash/用户名/密码。发往该回环端口的请求带 `Authorization: Bearer <token>` 与 `X-Retouch-Service-Id`，fetch 设 `redirect: "error"`；workflow 调用另带 `X-Retouch-Binding` / `X-Retouch-Execution`。`ownerPid` 不匹配直接 `INSTANCE_MISMATCH`，不去连别的实例。这和本账本里的发现（如 `server-pdf` 绑 `0.0.0.0` 且无鉴权）正好相反：本地监听在 App 一侧，客户端只认字面 `127.0.0.1` + 被校验过的记录。

**其他观察（非缺陷）。**
- 在 Linux 上 server 仍会回 `initialize` 与 `tools/list`（所以工具清单可见），再调 `retouch_status` / `retouch_begin_workflow` 返回 `{"ok": false, "client": {"status": "unsupported_platform", "platform": "linux"}, "error": {"code": "unsupported_platform", "completion": "not_started", ...}}` 并给出让模型停下的 `next_action`；退出码 0。
- 在 Linux 上也会写 `~/Library/Application Support/RetouchPro/agent/mcp-activity.jsonl`（权限 0600），因为非 `win32` 一律用 macOS 路径。里面只记了 `host_notification`（`notifications/initialized`）——`tools/call` 里传入的 `host_conversation_id` 没有写进文件。
- 包内两条 HTTPS 端点用于安装/设置拉取（`https://www.retouchpics.com/service/settings/v3?device_platform=pc&caller_name=retouchpro_mcp`）与交付内容上传（`https://api.retouchpics.com/api/v1/upload/create_delivery_content`），在 Linux 上均未触及。安装包有校验（Windows NSIS `publisherThumbprint` `3C7D49BC04F7110257D356D9CF44CDFC50BCE5E5`，macOS `teamId` `X2JNK7LY8J`），安装路径里出现 `sha256` / `createHash`。
- Windows/macOS 的平台行为（拉起 App、安装器、真实修图）在本 Linux VM 上无法验证。

**判定。** 传输面仍 `clean (probed)`；不进 `transport_surface.py`（71 台）。账本 L294 `@hypic/retouchpro-mcp`：周下载 119,387 -> 262,639（api.npmjs.org last-week 2026-12-20..26），工具 31（`latest` 0.3.4；`next` 0.6.0 为 33），备注改为纯 stdio + 回环发现。无上游 issue：没有需要报告的问题。

**证据。** `findings/hypic-retouchpro-mcp.stdio.txt`；tgz 与探针脚本在 `/tmp/c245/`。
