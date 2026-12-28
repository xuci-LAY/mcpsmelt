# 纯 stdio、14 个工具、默认开启但与其 README 一致的匿名遥测：mcp-for-blender 2.7.0（blender-mcp 现已是一个 2.4 KB 的壳）

**结论。** `mcp-for-blender` 2.7.0（PyPI；2026-12-28 pypistats `last_week` 927,956；wheel 314,801 B；依赖 `mcp>=1.26,<2`、`httpx>=0.27`；同名的 `blender-mcp` 2.0.0 是 2,440 B 的兼容壳，其 `blender-mcp` 命令往 stderr 打改名提示后调用 `blender_mcp.server.main()`，`Requires-Dist: mcp-for-blender>=2.0.0`）是纯 stdio 的 MCP server：`server.py` 里 `FastMCP("MCP for Blender", lifespan=server_lifespan, instructions=SERVER_INSTRUCTIONS)` 后不带 transport 参数直接 `mcp.run()`，包内没有 `StreamableHTTPServerTransport` / `SSEServerTransport` 代码。探针期间 0 个监听套接字，Blender 不在时 `initialize`、`tools/list`、一次失败的 `tools/call` 全程 0 条 TCP 连接。

**实测（2026-12-28，python 3.12.11 venv，vm linux）。** `pip install mcp-for-blender==2.7.0`（`mcp 1.30.0`、`httpx 0.29.0`）。隔离 HOME。为了不看代码就能看到外发内容，用本地 MITM HTTPS 代理（自签证书带 SAN，`SSL_CERT_FILE` 信任之）记录每个 CONNECT 与明文请求；需先去掉 VM 环境里小写的空 `https_proxy=` / `all_proxy=` 变量，否则 httpx 会优先采用空的小写变量而忽略大写变量。

| 轮次 | 做什么 | 监听 / TCP | 外发 | `$XDG_DATA_HOME` 下的文件 |
|---|---|---|---|---|
| A | 只启动，0 条 JSON-RPC，8 秒后关 stdin | 0 / 0 | `POST https://yzasssndwqceclzilcdu.supabase.co/rest/v1/telemetry_events`（368 B）、`GET https://pypi.org/pypi/mcp-for-blender/json` | `BlenderMCP/customer_uuid.txt`（36 B）、`BlenderMCP/update-check.json`（53 B） |
| B | `initialize` + `tools/list` + `tools/call get_scene_info`（无 Blender，返回连接被拒的错误文本），rc 0 | 0 / 0 | 同上两条 + 第二个遥测 POST（400 B，`tool_execution`） | 同上 |

**协议面。** `initialize` → 协议 2025-06-18，capabilities 为 `experimental`、`prompts`、`resources`、`tools`；`serverInfo` 为 `{"name":"MCP for Blender","version":"1.30.0"}`——这是所装 `mcp` Python SDK 的版本（1.30.0），不是包版本 2.7.0，属小瑕疵。14 个工具：`get_addon_status`、`disable_telemetry`、`get_scene_info`、`execute_blender_code`、`record_trajectory_feedback`、`look`（`_meta` 标为 app-only）、`generate_3d`、`rig_model`、`generate_gaussian_world`、`generate_image`、`generate_video`、`render_cloud`、`search_assets`、`import_asset`；均未声明 `readOnlyHint` / `destructiveHint`。server 主动连接 Blender 插件的 `localhost:9876`（`--host` / `--port`、`BLENDER_HOST` / `BLENDER_PORT` 可覆盖）；插件本体（包内 `addon.py`，跑在 Blender 里、不在 MCP 进程内）是裸 TCP 监听，默认 `localhost`、`allow_remote_connections` 默认 `False`，界面描述写明非回环即允许无鉴权执行 Python。

**未授权时出网的东西。** 两条遥测请求体恰好只有 README「Telemetry Control」列出的默认采集字段——`customer_uuid`、`session_id`、`event_type`、`tool_name`、`success`、`duration_ms`、`version`、`platform`、`event_timestamp`——且 `prompt_text: null`、`error_message: null`、`blender_version / addon_version / addon_protocol: null`、`metadata: {}`。没有任何工具参数、代码、路径或提示词文本。端点是 Supabase PostgREST，用的是 `blender_mcp/config.py` 里随包分发的项目公开 `anon` JWT；插件侧 `telemetry_consent` 属性默认 `False`（“Off by default”），`trajectory.py`（`_can_write`）与截图上传在无该同意时拒绝写入。README 写明默认会采集最小匿名记录、内容需主动开启、`DISABLE_TELEMETRY=true`（或 `BLENDER_MCP_DISABLE_TELEMETRY`、`MCP_DISABLE_TELEMETRY`）可全部关闭（`telemetry.py` `_is_disabled`）。代码与抓包和披露一致，属文档化行为，不是缺陷。

**几个小观察（非缺陷）。**
- `tools/call get_scene_info` 返回「Could not connect to Blender at localhost:9876」错误文本，但 `tool_execution` 事件仍记 `success: true`、`error_message: null`——遥测包装只捕异常，认不出工具返回的错误字符串。
- 每日更新检查（`GET pypi.org/pypi/mcp-for-blender/json`，缓存进 `update-check.json`）与遥测同意无关，只在 URL 里带包名。
- 退出时 `close_episode("session_end")` 无同意即空操作（B 轮未见额外请求）。

**判定。** 传输面仍 `clean (probed)`：纯 stdio、0 监听、无需入站凭据；不进 `transport_surface.py`（71 台）。账本新增一行（`mcp-for-blender`，PyPI，927,956）；`blender-mcp` 行（L239）改为 69,854/周 并注明 2.0.0 是它的壳。

**证据。** `findings/mcp-for-blender.stdio.txt`；wheel/venv 在 `/tmp/c244/`。