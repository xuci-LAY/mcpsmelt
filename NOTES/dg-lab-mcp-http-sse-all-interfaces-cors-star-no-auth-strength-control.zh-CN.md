# `dg-lab-mcp` 1.4.0：设 `MCP_TRANSPORT=sse`/`http` 后监听所有网卡、CORS `*` 且零鉴权——任何网页都能列出已绑定的 DG-LAB 设备、改强度、发波形（43/周）

**结论。** `dg-lab-mcp` 1.4.0（npm；`package.json`/README 写 MIT；查询于 2026-12-30，**2026-12-22 至 12-28 周下载 43**；8 个版本，首个与最新均为 2026-01-15；tarball 208,665 B，48 个文件，依赖 `express ^5.2.1`、`uuid ^13.0.0`、`ws ^8.19.0`；bin `dg-lab-mcp` → `dist/cli.js`；仓库 `admilkjs/sse-dg-lab`，3 star，Issues 开启，无 `SECURITY.md`）是控制 DG-LAB 设备的 MCP server，自带 WebSocket 桥（16 个工具：`dg_connect`、`dg_list_devices`、`dg_set_strength`、`dg_send_waveform` 等）。CLI 在未设 `MCP_TRANSPORT` 时强制成 `stdio`（README 表格却写默认 `sse`），所以裸跑是 stdio 外加一个独立 WebSocket 桥监听 `*:3323`。一旦按文档设置 `MCP_TRANSPORT=sse` 或 `http`（README 的 Claude Desktop 示例就传了 `"sse"`），Express 用 `app.listen(config.port)` 不带 host 参数启动：**`*:3323`**，IPv4 与 IPv6 都绑。所有响应（含预检）都带 `Access-Control-Allow-Origin: *`、`Access-Control-Allow-Methods: GET, POST, OPTIONS`、`Access-Control-Allow-Headers: Content-Type`。没有任何凭据，不查 `Origin`，不查 `Host`，也没有任何绑定回环或加令牌的环境变量。`POST /rpc`（http 模式）与 `GET /sse` + `POST /message?sessionId=`（sse 模式）谁都能调；`tools/list` 返回全部 16 个工具，全无 annotations。对一个已绑定的（模拟）APP socket 实测：带 `Origin: http://evil.example`、`Host: evil.example:7391` 的请求先 `dg_list_devices` 读到 deviceId，再 `dg_set_strength {"channel":"A","mode":"set","value":42}` 与 `dg_send_waveform`，APP socket 收到了 `strength-1+2+42` 和 `pulse-A:["0a0a0a0a0000000a"]`。同样的端点在 VM 的非回环地址上也应答。判定 finding (medium)。

**实测（2026-12-30，vm linux x86_64，node v24.24.0，python 3.12，无代理；二进制取自 npm tarball，各实例 cwd 在 `/tmp/c314/dg` 下）。**

| # | 动作 | 观察 |
|---|---|---|
| A | 包 / 上游 | tarball sha256 `d5f02381…`，sha1 `0bb9c894…`（与 `dist.shasum` 一致），48 文件，解包 1,005,596 B；`package.json` MIT，node >= 18.0.0，无 author；`admilkjs/sse-dg-lab` 3 star、1 fork、18 条 issue（17 条已关的 release chore，1 条 open chore），无 `SECURITY.md`、无模板；`main` 的 `package.json` 是 1.4.0，`src/` 与打包的 `dist` 源码一致 |
| B1 | `MCP_TRANSPORT=http PORT=7391` | `ss` → `*:7391`；带 `Host: evil.example:7391` + `Origin: http://evil.example` 的 `GET /health` → 200 `{"status":"ok","connections":0}`，`ACAO: *`；`OPTIONS /rpc` 预检（evil Origin，`Access-Control-Request-Headers: content-type`）→ 200 `OK`，带 `ACAO: *`、`ACAM: GET, POST, OPTIONS`、`ACAH: Content-Type`；`POST /rpc initialize` → 200 `protocolVersion 2024-11-05`、`serverInfo dg-lab-mcp-server 1.0.0`；`tools/list` → **16 个工具**，全部无 annotations |
| B2 | 同上，`Host: evil.example:7391` + `Origin: http://evil.example:7391` | `tools/list` → 200，同样 16 个工具（无 Host 白名单） |
| B3 | 同上，evil Origin 调 `tools/call dg_connect {}` | 200 → `deviceId 040e94a4-…`、`qrCodeUrl https://www.dungeon-lab.com/app-download.php#DGLAB-SOCKET#ws://169.254.116.109:7391/c3dd173a-…`（二维码 URL 里直接带 WS 控制器 id）；`dg_list_devices` 列出该设备（`boundToApp:false`） |
| B4 | 坏 JSON / `text/plain` 体 | `{broken` → 400 Express 默认 HTML 错误页，`SyntaxError` 栈里带 `/tmp/c314/.../body-parser/...` 绝对路径；`text/plain` JSON 体 → 200 `-32700 解析错误: 无效的 JSON`（体不被解析；JSON fetch 需要预检，而预检在 B1 是通过的） |
| B5 | 经非回环地址 `169.254.116.109:7391` | `GET /health` → 200 `ACAO: *`；`POST /rpc tools/list` → 200，12,800 B，`ACAO: *`（VM 地址是链路本地而非 RFC1918，但证明监听器在回环之外可达） |
| C | `MCP_TRANSPORT=sse PORT=7392` | `ss` → `*:7392`；带 evil Host/Origin 的 `GET /sse` → 200 `text/event-stream`、`ACAO: *`、`event: endpoint` `data: /message?sessionId=<uuid>`；向该地址 POST（evil Origin，JSON）→ 202 `{"status":"accepted"}`，回包在流上：`initialize`、`tools/list` 16 个工具、`tools/call dg_list_devices`；缺/假 sessionId → 400 `{"error":"无效或缺少 sessionId"}`；`OPTIONS /message` → 200 `ACAO: *`；`POST /rpc` → 404；`/health` → 200 `ACAO: *` |
| D | 端到端（模拟 APP：ws 客户端，`Origin: http://evil.example`） | 升级 `ws://127.0.0.1:7391/<controllerId>` 被接受；走标准 `bind … "DGLAB"` 握手（回 `message:"200"`）后，evil Origin 的 `tools/call` `dg_set_strength` → `{"success":true}`、`dg_send_waveform` → `{"success":true}`；APP socket 收到 `strength-1+2+42`、`pulse-A:["0a0a0a0a0000000a"]`，随后 `dg_disconnect` 后收到 `break … "209"` |
| E | 默认 stdio（不设 `MCP_TRANSPORT`；`PORT=7393`，再测无 env） | stdout 恰 2 行 JSON-RPC（日志走 stderr）；`ss` → `*:7393`（只有 WebSocket，普通 `GET /health` → 426 Upgrade Required）；无 env → `*:3323`；带 evil Origin 的 ws 客户端被接受并拿到 bind id，但绑定不存在的控制器 uuid → `401`（控制器 id 是 uuid4，只出现在二维码/`dg_connect` 回包里） |
| F | 坏配置（各自全新 cwd） | 退出 1：`PORT=abc`、`PORT=70000`、`MCP_TRANSPORT=bogus`、`HEARTBEAT_INTERVAL=500`、`CONNECTION_TIMEOUT_MINUTES=99`、`STALE_DEVICE_TIMEOUT=100`——配置校验是真的，只是没有 bind/host/origin/鉴权变量 |
| G | 收尾 | 实例全部杀掉；`ss -ltnpH` 回到 19；无 `dg-lab-mcp`/探针进程残留；未写 `data/` |

**出处。**

- `src/server.ts` L44-53：CORS 中间件对每条路由写 `Access-Control-Allow-Origin: *`、`Allow-Methods: GET, POST, OPTIONS`、`Allow-Headers: Content-Type`，对每个 `OPTIONS` 回 200——之后没有任何 `Origin`/`Host`/凭据检查；L56-57 `express.json()` + `express.text({type:"application/json"})`；L68-104 `sse` 模式（`GET /sse` → 端点 `/message?sessionId=<uuid>`，`POST /message` → 202）；L106-122 `http` 模式（`POST /rpc` → JSON-RPC 回包）；L125-129 `GET /health`；**L152 `app.listen(config.port, …)` 不带 host → `*:port`**。
- `src/config.ts` L90-92：`PORT` 默认 3323，`MCP_TRANSPORT` 默认 `sse`；`loadConfig` 没有 `HOST`/绑定键。`src/cli.ts` L11-13 在未设时把 `MCP_TRANSPORT` 改成 `stdio`（README 表格仍写 `sse`）。
- `src/ws-server.ts` L100 独立 `new WebSocketServer({ port })`（stdio 模式，`*:port`）；L111-118 `attachToServer` 对任意路径升级，不查 `Origin`/`Host`；L633-635 二维码 URL `ws://<ip>:port/<controllerId>`。
- `src/tools/device-tools.ts` L47 `dg_connect`、L113 `dg_list_devices`；`src/tools/control-tools.ts` L58 `dg_set_strength` → `sendStrength`（`strength-<ch>+<mode>+<value>`）、L150 `dg_send_waveform` → `sendWaveform`（`pulse-<ch>:[…]`）；`src/tool-manager.ts` 的 `tools/list` 只发 `name`/`description`/`inputSchema`。
- `src/mcp-protocol.ts`：协议 `2024-11-05`，`serverInfo` 硬编码 `dg-lab-mcp-server` `1.0.0`。

**备注。**

- （1）HTTP 监听是可选开关（`MCP_TRANSPORT=sse` 或 `http`）；裸跑 CLI 是 stdio，只开 `*:3323` 的 WebSocket 桥。判 medium 的理由：只要打开任一文档化 HTTP 模式，就完全没有任何凭据、没有绑定选项、`ACAO: *` 让任何网页无需 DNS 重绑即可读回完整响应，且可达工具作用在会输出电刺激的设备上（强度 0–200、波形、持续播放）——唯一的门槛是设备需已绑定 APP（`dg_list_devices` 会直接泄露，`dg_connect` 还能新建）。参照 `@linqapp/sdk-mcp`（`--transport http`，medium）与 `@pdfgate/mcp-server`（全网卡监听，medium）。
- （2）默认 CLI 模式也不算干净：`*:3323` WebSocket 桥不查 `Origin`，stdio 模式则完全没有 HTTP；但影响有限，因为控制器 id 是 uuid4，`bind` 握手必须知道它（否则 `401`）。
- （3）观察项：16 个工具全无 annotations；`serverInfo.version` 在 1.4.0 包里是 `1.0.0`，协议是 `2024-11-05`；坏 JSON 返回 Express 默认 HTML 错误页（带栈与绝对路径）；二维码 URL 默认取第一个非内部 IPv4（本 VM 为 `169.254.x`）；README 表格说 `MCP_TRANSPORT` 默认 `sse`，而 CLI 强制 `stdio`。
- （4）修法：为 `sse`/`http` 加 `HOST`/`MCP_HOST` 选项默认 `127.0.0.1`（独立 WS 服务也默认绑回环）；去掉 `Access-Control-Allow-Origin: *`（或只反射回环 Origin），在 `/rpc`、`/sse`、`/message`、`/health` 上拒绝带 `Origin` 头的请求；`Host` 须为 `127.0.0.1:<port>`/`localhost:<port>`；MCP 端点要求 Bearer 令牌（启动时生成或 `MCP_TOKEN=<32+ 字符>`，只打印一次）；`OPTIONS` 回 405；解析错误回 JSON 400 而不是 HTML 栈；WebSocket 升级检查 `Origin`。已在 `admilkjs/sse-dg-lab` 公开提 issue（无 `SECURITY.md`）。
- （5）未测：真实浏览器（用带显式 `Origin`/`Host` 的原始 HTTP 重放替代）、真实 DG-LAB APP 或设备（用 ws 客户端按文档做 `bind` 握手模拟）、Windows/macOS、Node 18/20（仅 v24.24.0）、长时间超时/心跳/重连。

**判定：finding (medium)。** 设 `MCP_TRANSPORT=sse` 或 `http`（文档化，README 的 Claude Desktop 示例）后，dg-lab-mcp 监听 `*:3323`，零鉴权且 `Access-Control-Allow-Origin: *`；用户访问的任何网页或局域网主机都能调全部 16 个工具，列出已绑定的 DG-LAB 设备、改强度、排波形并断开会话（已对模拟 APP 端到端验证）。

**证据。** `findings/dg-lab-mcp.transport.txt`；探针 `tmp/c314_probe.py`、`tmp/c314_probe_sse.txt`、`tmp/c314_probe_out.txt`、`tmp/c314_ws_app.mjs`、`tmp/c314_ws_app.txt`、`tmp/c314_ws_origin.mjs`、`tmp/c314_ws_dft.txt`。