# `page-recorder-mcp` 1.13.1：本地 Chrome 桥接默认只绑 127.0.0.1:17321，校验 Host + Origin + Sec-Fetch-Site，未设 token 拒绝绑非回环（377/周）

**结论。** `page-recorder-mcp` 1.13.1（npm；MIT；**377 次下载**，2026-12-21 至 12-27 当周，2026-12-29 查询；仓库 `mrsxs/page-recorder-mcp`，2 star，0 fork，1 个 open issue，2026-12-24 最后推送，无 SECURITY.md；零运行时依赖）是 Chrome 扩展录制器加一个本地 Node 桥接（`bridge/server.js`），对外提供 **MCP Streamable HTTP（`/mcp`）和 REST API（`/api/...`）**，让 AI 工具用用户已登录的浏览器会话回放录制步骤或直接调用录到的 fetch/XHR 接口。桥接默认只绑 **`127.0.0.1:17321`**，并在进入路由之前校验 `Host` 头（防 DNS 重绑定）、`Origin` 头（只放回环 `http(s)` 源或受信任的 `chrome-extension://` id）和 `Sec-Fetch-Site: cross-site`，且不设任何 CORS 头。`--host` 给非回环地址时**不设 `--token` 就拒绝启动**；设了 `--token` 后所有 HTTP/MCP 请求都要带 `Authorization: Bearer`（或 `?token=`），否则 403。clean (probed)，无需上报。

**实测（2026-12-29，vm linux，node v24.24.0，代理已清，`HOME=/tmp/c299/home`，`PR_BRIDGE_DIR=/tmp/c299/state`，`PR_AUTO_UPDATE=0`）。**

| 检查 | 观察 |
|---|---|
| 包 | 1.13.1，发布于 2026-12-24T03:52:37Z（20 个版本，首版 2026-11-19）；MIT；tarball 448,373 B，sha256 `556cac01b15ce2db85e70ff5755bb75f41a34a1d60848bbc4445916c44cc7d0b`，shasum `496434e81bba64bfc430488395485dab3ee65fc4`，解包 1,318,891 B；**零依赖**；bin `page-recorder-mcp -> bridge/server.js`；engines node >=18；维护者 `song3100880856@gmail.com` |
| 静态默认值（`bridge/server.js`） | `HOST` 默认 `127.0.0.1`，`PORT` 默认 `17321`，`TOKEN` 默认空；`if (!IS_LOOPBACK_HOST && !TOKEN) { stderr("监听 … 会暴露给本机以外的设备，必须同时设置 --token"); exit(2) }`；`hostAllowed()`（L2443）要求端口一致、主机名是 `127.0.0.1`/`localhost`/`::1` 或 `HOST`（绑 `0.0.0.0` 时认本机网卡 IP）；`allowed()`（L2422）拒外来 `Origin`、拒 `Sec-Fetch-Site: cross-site`，设了 `TOKEN` 时要求 `Bearer` 或 `?token=`；`/mcp` 与 `/api/packages` 导入需要 token；`ctx.canWrite = IS_LOOPBACK_HOST && (fromStdio(req) \|\| !!TOKEN)`；`/api/ext`、`/api/owners` 需要每进程随机 secret（0600 写入 `bridge-<port>.json`）；WS `/ext` 升级要求 `chrome-extension://` 源、Host 放行、且扩展安装目录核对通过；响应带 `x-content-type-options: nosniff` 与 `cross-origin-resource-policy: same-origin`，无 ACAO |
| `--host 0.0.0.0` 不带 token | **rc 2** 退出，stderr：`监听 0.0.0.0 会暴露给本机以外的设备，必须同时设置 --token（或 PR_BRIDGE_TOKEN）`；没有任何监听 |
| 默认启动 `--port 7391` | `ss` 19 → 20：`LISTEN 127.0.0.1:7391`；stderr `已启动：http://127.0.0.1:7391 （MCP: /mcp，REST: /api，扩展: ws://127.0.0.1:7391/ext）`；`bridge-7391.json`（pid/version/secret，权限 0600）只在运行时存在，退出即删 |
| ├ `GET /api/status`（无 Origin） | 200 `{"ok":true,"name":"page-recorder-bridge","version":"1.13.1",…,"endpoints":{…}}`；响应头 `x-content-type-options: nosniff`、`cross-origin-resource-policy: same-origin`，**没有** `access-control-allow-origin` |
| ├ `Host:` 头 | `evil.example:7391` → **403** `forbidden host`；`evil.example` → 403；`127.0.0.1:9999` → 403（端口不对）；`127.0.0.1:7391` / `localhost:7391` / `127.0.0.1` / `[::1]:7391` → 200 |
| ├ `Origin:` 头 | `http://evil.example` → **403** `forbidden`；`https://claude.ai` → 403；`http://127.0.0.1.evil.example` → 403；`null` → 403；`chrome-extension://abcdefghijklmnopabcdefghijklmnop`（未安装/未受信任的 id）→ 403；`http://localhost:9999` / `http://127.0.0.1:9999` / `https://127.0.0.1` → 200 |
| ├ `Sec-Fetch-Site` | `cross-site`（无 Origin）→ **403**；`cross-site` + `Origin: http://localhost:9999` → 403；`same-origin` / `same-site` / `none` → 200 |
| ├ `OPTIONS /mcp` 带外来 `Origin` | **403** `forbidden`（不放行预检）；带回环 Origin → 405 `allow: POST`；`GET /mcp` → 405 |
| ├ `POST /mcp initialize`（无 Origin） | 200 JSON，`protocolVersion 2025-06-18`，`serverInfo page-recorder 1.13.1`；`tools/list` → **12 个工具**（`list_recordings`、`search_apis`、`get_recording`、`run_recording`、`call_api`、`read_result`、`get_script`、`save_api_docs`、`set_step_wait`、`merge_recordings`、`export_package`、`import_package`），均无 `annotations` |
| ├ `POST /mcp` 带外来 `Origin` / `Host: rebind.evil.example[:7391]` | **403** `forbidden` / **403** `forbidden host` / 403 |
| ├ `POST /api/packages`（导入）不带 token | **403** `导入录制包只接受带 token 的 HTTP 请求：启动桥接服务时加 --token <口令>…`；`POST /api/ext` → 403（需 stdio 口令） |
| ├ `GET /api/recordings/foo/script` 带 `Sec-Fetch-Dest: script` | **403** `forbidden script inclusion`（防 XSSI） |
| ├ `POST /api/recordings/foo/run` 带外来 Origin | 403 `forbidden`；不带 Origin 时请求到达 handler 后等待浏览器扩展（探针里没连扩展 → 6 秒内无响应；代码 `EXT_WAIT_MS = 35000`） |
| ├ WS `GET /ext` 升级 | `Origin: http://evil.example` → 403；`Origin: http://localhost:9999` → 403；`Origin: chrome-extension://abcdefghijklmnopabcdefghijklmnop` → 101 接受，随后桥接核对扩展安装目录，记日志 `没认扩展 abcdefghijklmnopabcdefghijklmnop…` 并关闭连接 |
| token 模式 `--port 7392 --token SECRET123` | 无凭据 → 403 `{"ok":false,"error":"forbidden","name":"page-recorder-bridge"}`；Bearer 错 → 403；`Authorization: Bearer SECRET123` → 200；`?token=SECRET123` → 200；`/mcp` initialize 无凭据 → 403，带 Bearer → 200；无 token 带回环 Origin → 403；`SECRET123` 不出现在 stderr |
| 全网卡 + token `--port 7393 --host 0.0.0.0 --token SECRET123` | `LISTEN 0.0.0.0:7393`；`Host: rebind.evil.example:7393`（带 Bearer）→ **403** `forbidden host`；`Host: <内网IP>:7393` + Bearer → 200；同请求不带 Bearer → 403 `forbidden`；直连 `http://<内网IP>:7393/` + Bearer → 200；外来 Origin + Bearer → 403 |
| stdio `--stdio --no-daemon --port 7395` | `initialize` `2025-06-18`，`serverInfo page-recorder 1.13.1`；`tools/list` 同为 **12 个工具**；stderr 显示该进程同时在所选端口上提供回环 HTTP（`--no-daemon` 模式）；默认 `--stdio` 会按 `--help` 所述在后台起一个回环桥接 |
| 收尾 | 所有监听已杀；`ss` 回 19；无残留 `bridge/server.js` 进程 |

**出处。** npm 1.13.1 tarball `bridge/server.js` L157-175（默认值 + L172 拒绝无 token 绑非回环）、L2422-2441（`allowed()`）、L2443-2453（`hostAllowed()`）、L2455-2459（`fromStdio`）、L2467-2470（`route` 先跑 `hostAllowed` 再跑 `allowed`，先于任何路由）、L2534（导入需 token）、L2608-2612（WS 升级校验）、L2516-2531（`/api/owners`、`/api/ext` 需 stdio 口令）、L2548（`Sec-Fetch-Dest: script` 守卫）。README 安全段：“服务只监听 `127.0.0.1`。带 `Origin` 头的跨站请求会被拒绝…需要更严格的控制时，设置 `--token xxx`…用 `--host` 监听本机以外的地址时必须设置 token，否则服务拒绝启动”；`--token` 在回环上是可选的；README 还说明桥接只放行 Page Recorder 扩展（核对安装目录），除非给了 `--token`/`--extension-id`。

**备注。** 默认回环无 token 时，本机任何能访问 127.0.0.1:17321 的进程都能调用 REST/MCP 路由（但仍须过 Host 校验，且因 Origin/Sec-Fetch-Site 校验与无 CORS 头，网页进不来）；维护者写明了这一点并提供 `--token` 作为更严格的控制，`--host` 绑非回环则硬性要求 token。除 `Authorization` 头外也接受 `?token=` 查询参数（便于扩展 WS 地址；若有人用在 HTTP 上可能进 URL 日志）。12 个工具没有 `annotations`（仅供参考）。未测：真实 Chrome 扩展端到端（`run_recording`、`call_api`、`read_result`、带 token 的 `export_package`/`import_package`）、局域网共享监听（`lan.js`，端口 17322，仅在扩展弹窗开启）、数据上报中心服务、自动更新、Windows/macOS。

**判定：clean (probed)。** 默认只绑回环 + Host 白名单（防 DNS 重绑定）+ 回环/受信任扩展 Origin 校验 + 拒 `Sec-Fetch-Site: cross-site` + 无 CORS 头 + 绑非回环必须有 token + token 模式全路由生效；符合 `transport_surface` 的「127.0.0.1 + 路由前 Host 白名单 + 可选 bearer → clean」口径。

**证据。** `findings/page-recorder-mcp.transport.txt`；探针脚本 `tmp/c299_probe.sh`、`tmp/c299_probe2.sh`，输出 `tmp/c299_probe_out.txt`、`tmp/c299_probe2_out.txt`；解包目录 `/tmp/c299/c/page/package`。