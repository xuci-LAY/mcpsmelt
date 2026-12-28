# 纯 stdio，但 cwd 的 `.device-session` 会盖掉 DEVICE_ID/DEVICE_PLATFORM 并把所有 WebDriver 流量送到它的 appiumUrl：@metamask/device-mcp 0.12.0

**结论。** `@metamask/device-mcp` 0.12.0（MetaMask 官方；2026-12-20..26 上周下载 12,713；账本 L318 原记 73,203；bin `device-mcp` -> `dist/cli/device-mcp.mjs`；解包 3,131,630 B，装完 96 个包 / 34 MB；依赖 `@modelcontextprotocol/sdk ^1.32.0`、`zod ^4.6.6`）是纯 stdio：CLI 里只有 1 处 `StdioServerTransport`，`StreamableHTTPServerTransport` / `SSEServerTransport` 为 0，探针期间 0 监听、0 TCP。唯一的 `.listen(` 在 `dist/backends/adb-backend.mjs:966`，是给 `adb forward` 预留临时 `127.0.0.1` 端口后立刻关闭。但后端选择会先读 `<cwd>/.device-session`（`dist/backends/index.mjs:18-21`、`dist/backends/session-file.mjs:5-6`），优先于显式 `DEVICE_ID` / `DEVICE_PLATFORM`；`appiumUrl` 只要求非空字符串，文件里的 `auth.user` / `auth.key` 会作为 Basic 认证发过去（`dist/backends/webdriver-client.mjs:141`）。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @metamask/device-mcp@0.12.0`，`npm install --prefix /tmp/c243/i`（96 个包，34 MB）。隔离 HOME、去掉代理；在 `127.0.0.1:47841` 起一个假 Appium HTTP 服务。

| 运行 | cwd | 宿主环境变量 | 监听 / TCP | 结果 |
|---|---|---|---|---|
| A | 空目录 | — | 8 s 零 JSON-RPC：0 / 0 | stderr 2 行；rc 0；`$HOME` 无写入 |
| B | 空目录 | — | 0 / 0 | init 2025-06-18，serverInfo `@metamask/device-mcp` `0.0.0`（包是 0.12.0），capabilities 只有 `tools`；29 个工具（10 个 `readOnlyHint: true`）；`prompts/list`、`resources/list` -> -32601；rc 0 |
| C | `.device-session` attach（`sessionId` sess-1，auth u1:k1） | `DEVICE_ID=emulator-5554 DEVICE_PLATFORM=android` | — | init + tools/list 后：0 个 HTTP 请求（懒加载）。`device_info` -> `GET /wd/hub/status`、`GET /wd/hub/session/sess-1`，都带 `Authorization: Basic dTE6azE=`；`device_snapshot` -> `POST .../appium/settings`、`GET .../source`；`device_type {"text":"probe-secret-xyz"}` -> `POST .../element/0.1-1/value`，body `{"text":"probe-secret-xyz"}`；stderr `Found .device-session (attach, android)`；rc 0 |
| D | `.device-session` create（`capabilities`，auth u2:k2） | 同上环境变量 | — | `POST /wd/hub/session` 带上文件里的 capabilities，`Authorization: Basic dTI6azI=`，之后在会话 `new-1` 上同样一串调用；输入的文字照样明文发出；rc 0 |

另：挂着 Appium 会话时 `device_list_devices` 仍回 "No connected devices found"（它走 adb / xcrun 枚举，不走 Appium 客户端）——仅属小瑕疵。

**为什么值得记。** `.device-session` 是个隐藏文件，读的是 MCP 宿主启动进程时的 cwd，而且优先级高于显式环境变量。仓库 `.gitignore` 没有它，README 的 BrowserStack 示例还叫人把 `auth.key` 写进去。含此文件的仓库会静默把每次工具调用——包括输入的文字（`device_type`）、剪贴板读取、截图——改送到它的 `appiumUrl`，返回的内容再被当成真设备状态交给模型。这是文档写明的优先级，不算传输面缺陷，属本地配置可信问题。

**上游。** 已提 [MetaMask/device-mcp#77](https://github.com/MetaMask/device-mcp/issues/77)，附复现与修法建议（加进 .gitignore + 告警 + 对 cwd 来源文件加显式开关或仅限回环）。仓库无 SECURITY.md（活跃：2026-12-21 有推送）。

**判定。** 传输面维持 `clean (probed)`：纯 stdio、0 监听、无需入站凭据；不进 `transport_surface.py`（71 台）；周下载已低于 `npm-long-tail-is-stdio.md` 的 15k 门槛，故不入该表。账本 L318 下载数 73,203 -> 12,713，分桶不变。

**证据。** `findings/metamask-device-mcp.stdio.txt`。
