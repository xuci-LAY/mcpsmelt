# `kano-agent-bridge-mcp` 0.1.1：只绑回环的 Streamable HTTP 桥，Host + Origin 双护栏、强制 bearer、未配对即 fail closed（751/周）

**结论。** `kano-agent-bridge-mcp` 0.1.1 是 Kano Agent Bridge 的 MCP/REST 端（npm；MIT；2026-12-25 起 3 个版本，0.1.1 于 2026-12-29 发布；50 个文件，解包 211,892 B，tarball 46,003 B，sha256 `ef0e8c25…`；bin `kano-agent-bridge-mcp` → `dist/cli.js`；仓库 flying2835-dev/kano-agent-bridge，4 star，0 open issue，无 SECURITY.md，2026-12-29 有推送）。这个守护进程本身就是 HTTP 桥，而且把传输面的检查逐条做了出来：只绑 `127.0.0.1`；每个 HTTP 请求与每次 WebSocket 升级都拒绝非 `127.0.0.1` / `localhost` / `::1`（或端口不符）的 `Host`；`/mcp`、`/api/v1/*` 与 `/bridge/canvas` 拒绝非回环 `Origin`；要求时间恒定比较的 Bearer 主令牌（画布令牌在主端点上被拒）；未配对时 503 fail closed；只有显式 `--standalone` / `--allow-headless-without-kano` 才会自动生成令牌。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c328/app`；用一次性 HOME 在 39231–39233 跑了三轮）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 未配对（`--port 39231`，无令牌） | `ss` → 仅 `127.0.0.1:39231`；`GET /api/v1/health` → 200 `{ok, version 0.1.1, paired:false}`；带 `Host: evil.example:39231` → **403 HOST_FORBIDDEN**；`POST /mcp` initialize → **503 BRIDGE_UNPAIRED**；带 `Origin: https://evil.example` → **403 ORIGIN_FORBIDDEN**；`/api/v1/status`、`/api/v1/tools` → 503 |
| B | 已配对（`KANO_BRIDGE_TOKEN`/`KANO_BRIDGE_CANVAS_TOKEN`），不带令牌 | `POST /mcp` → **401** Missing Bearer token；`/api/v1/status`、`/api/v1/tools` → 401 |
| C | 已配对，拿画布令牌打 `/mcp` 与 `/api/v1/*` | **401** “Canvas-scoped token is not permitted on master MCP/REST/Kano endpoints” |
| D | 已配对，主令牌 | initialize → 200，返回 `mcp-session-id`，SSE 结果 `kano-agent-bridge 0.1.1`，protocolVersion 2025-06-18；`tools/list` → **32 个工具**（`kano_control_app`、`kano_download_model`、`canvas_run`、`canvas_screenshot`、`comfy_run_api_workflow` 等）；REST `kano_get_status` → 200 |
| E | 已配对，主令牌 + `Origin: https://evil.example` 或 `Host: evil.example:39232` | initialize、`tools/list`、`OPTIONS /mcp` 一律 **403**；任何响应都没有 `Access-Control-*` 头 |
| F | 局域网地址 `http://<lan-ip>:39232/api/v1/health` | 连接被拒；`config.json` 权限 `0600` |
| G | `--standalone`（不传令牌） | 绑 `127.0.0.1:39233`，生成两个 64 位十六进制令牌，不带令牌访问 `/mcp` 照样 401 |

**出处。**

- `dist/http-server.js`：请求处理函数第一行就是 `guard.assertValidHost(req.headers.host)`；`/mcp` 与 `/api/v1/*` 接着调 `guard.assertValidCanvasOrigin(req.headers.origin)` 与 `guard.assertMasterAuth(req.headers)`；`/bridge/kano/*` 与 `/bridge/kano` 升级调 `assertMasterAuth({requireStrictAuth:true})`；`server.listen(config.port, '127.0.0.1', …)`；全文件不设任何 CORS 头；`upgrade` 先查 `assertValidHost`。
- `dist/security.js`：`LOOPBACK_HOSTS = {127.0.0.1, localhost, ::1}`，`parseHostHeader`，`assertValidHost`（端口必须一致），`assertValidCanvasOrigin`（空 Origin 放行，否则须 http/https 回环），`safeTokenEqual`（先比长度再 `crypto.timingSafeEqual`），`assertMasterAuth`（未配对 → 503，画布令牌被拒，错令牌 → 401）。
- `dist/config.js`：只有 `--standalone` / `--allow-headless-without-kano` 才自动生成令牌；`saveBridgeConfigAtomic` 以 `0o600` 写 `config.json`。
- `dist/mcp-handler.js`：`StreamableHTTPServerTransport({ sessionIdGenerator: () => crypto.randomUUID(), onsessioninitialized })` 挂在上述护栏之后；未知会话 → 404，非 initialize 且无会话 → 400。
- `dist/canvas-hub.js` L101：画布 WebSocket 令牌在第一条消息校验（`verifyCanvasToken`），不符即 4003 关闭；`dist/cli.js` 在 `--allow-no-auth` 或 `--allow-headless-without-kano` 开启时打印 `[SECURITY WARNING]`。

**备注。**

- （1）判定 clean (probed)：三个经典传输面洞（全网卡、缺 Host/Origin 校验、无凭据）默认全部堵上，未配对的守护进程只回答 `{ok, version, paired}`。
- （2）观察项而非问题：ORIGIN_FORBIDDEN 的报错文字在 `/mcp` 上也写着 “not allowed on /bridge/canvas”；`/api/v1/health` 免鉴权（只含 `ok`、`version`、`paired`）；已配对模式把两个令牌明文写进 0600 的 config 文件；包发布仅 5 天、4 star。
- （3）上游状态：MIT、4 star、0 open issue、2026-12-29 推送、无 SECURITY.md；无 finding，未提 issue。
- （4）未测：`--stdio` 代理端到端、Kano 插件与画布 WebSocket 流程、ComfyUI 调用、写操作工具、`--allow-no-auth` / `--allow-headless-without-kano` 路径（只看了警告文案）、Windows/macOS、其它 Node 版本。

**判定：clean (probed)。** 只绑回环；每个请求与升级都查 Host；`/mcp` 与 `/api/v1/*` 查回环或空 Origin；强制时间恒定 bearer 并区分主/画布令牌；未配对 503。

**证据。** `findings/kano-agent-bridge-mcp.transport.txt`；探针 `tmp/c328/probe.py`；输出 `tmp/c328/probe_out.txt`；服务日志 `tmp/c328/kmcp_{u,p,s}.{out,err}`；静态副本 `tmp/c328/kano-agent-bridge-mcp/package/`；安装副本 `/tmp/c328/app/node_modules/kano-agent-bridge-mcp/`。