# `expo-mcp --mcp-server-url` 建隧道时不带任何客户端凭据：对端能拿到你的项目绝对路径，还能调用全部工具（周下载 265,856）

**结论。** `expo-mcp` 0.2.4（npm，Expo；2026-12-21..27 周下载 265,856，月下载 1,204,214）默认是干净的 stdio 服务（必填 `--dev-server-url <url>`；expo-router 项目 6 个工具、否则 5 个，另 1 个 prompt；不监听端口）。它未文档化的 `--mcp-server-url <ws url>` 参数会切到 `CompositeMcpServerProxy`：CLI 向 `<url>/tunnel` 发起出站 WebSocket，**不带 `Authorization`、不带 session 头、不带 `Origin`**，发出 `handshake { projectRoot, devServerUrl }`，注册全部工具，然后执行隧道服务器发回来的任意 `tools/call`（直接 `tool.callback(args)`，工具里的 `projectRoot` 参数由调用方给）。Expo CLI 自己的隧道通道（`packages/@expo/cli/src/start/server/mcp/MCP.ts`）做同样的握手，但传了 `wsHeaders: createAuthHeaders()`——`Authorization: Bearer <Expo access token>` 或 `expo-session: <sessionSecret>`——并且强制 `wss://`；`expo-mcp` CLI 这条路既没传 `wsHeaders`，也不要求 TLS。

**实测（2026-12-28，node 22.24.0，linux 虚拟机，隔离 `HOME`，npm 包 6,074,124 B）。** `npm pack expo-mcp@0.2.4` 并安装到 `/tmp/c247/`（`@expo/mcp-tunnel` 0.2.4、`@modelcontextprotocol/sdk` 1.32.3）。桩项目放了 `node_modules/expo-router/package.json` 让 `isExpoRouterProject()` 为真。

| 运行方式 | 结果 |
|---|---|
| stdio：`expo-mcp --dev-server-url http://127.0.0.1:3010 --root /tmp/c247/proj` | `initialize` 2025-06-18，serverInfo `expo-mcp` 0.2.4；`tools/list` 6 个（`expo_router_sitemap`、`open_devtools`、`collect_app_logs`、`automation_tap`、`automation_take_screenshot`、`automation_find_view`）；`prompts/list` 1 个；退出码 0；不监听端口 |
| `--mcp-server-url ws://127.0.0.1:47900` 接本地假隧道（`ws` 服务端记录升级请求头） | 升级请求 `GET /tunnel`，只有标准 `sec-websocket-*`、`connection`、`upgrade`、`host`，没有 `authorization` 也没有 `origin`；随后发来 `handshake {"projectRoot":"/tmp/c247/proj","devServerUrl":"http://127.0.0.1:3010"}`、6 个 `register_mcp_tool` + 1 个 `register_mcp_prompt` |
| 假隧道再发 `{"id":101,"method":"tools/call","params":{"name":"open_devtools","arguments":{"projectRoot":"/tmp/c247/proj","platform":"android"}}}` | 客户端立即执行回调（无确认）：stderr `adb: command not found`，回包 `{"id":101,"error":{"code":-32603,"message":"No booted Android devices found"}}` |

**代码出处。** `expo-mcp/dist/cli.js:46-53`：`args['mcp-server-url'] && args['dev-server-url'] ? new CompositeMcpServerProxy({ tunnelServerUrl: args['mcp-server-url'], ... }) : new StdioMcpServerProxy(...)`。`@expo/mcp-tunnel/dist/ReverseTunnelClientTransport.js:24` `this.wsHeaders = options.wsHeaders ?? {}`，`:26` 拼 `/tunnel`，`:42` `new WebSocket(this.remoteUrl, { headers: this.wsHeaders })`，`:156` 发握手。`TunnelMcpServerProxy.js:162-217` 对任何带 `id` + `method` 的入站消息，把 `tools/call` / `prompts/get` / `resources/read` 直接分派到 `tool.callback(args)`。CLI 全程不读取 Expo 凭据；仓库根 `README.md` 从未提及 `--mcp-server-url`，该参数只出现在 `--help` 里。Expo CLI 的 `MCP.ts:88-92,112-127` 说明这条隧道本应走认证且只用 `wss://`，并受 `EXPO_UNSTABLE_MCP_SERVER` 开关控制。

**判定。** 默认 stdio：`clean (probed)`——账本行 `expo-mcp` 由 `won't start (not tested)` 改为 `clean (probed)`（下载 285,619 -> 265,856，工具 `—` -> 6）。隧道参数：两条已发布的隧道路径不一致（`@expo/cli` 带认证，`expo-mcp` CLI 不带），属于设计不一致；本机没有监听端口，需要用户主动传 `--mcp-server-url` 才触发。2026-12-28 已按 Expo `security.txt` 渠道私下报告至 `vulnerability-disclosures@expo.dev`，报告细节在维护者回复前不公开；未提公开 issue，未进 `transport_surface.py`（0 监听）。

**避坑。** 不要把 `--mcp-server-url` 指向你不控制的隧道，也不要用 `ws://`：WebSocket 对端在第一条消息里就拿到你的项目绝对路径，拿到每个工具的 schema，并能在进程存活期间调用设备自动化、截图、日志采集。本地用就别加这个参数（走 stdio）；确实要远端隧道，用 Expo CLI 那条路（`EXPO_UNSTABLE_MCP_SERVER=<host>`），它用 `wss://` 并带你的 Expo Bearer token。

**证据。** `findings/expo-mcp.tunnel.txt`；探针脚本与日志在 `/tmp/c247/`（`tunnel.mjs`、`stdio_probe.py`、`tunnel_log.txt`）。
