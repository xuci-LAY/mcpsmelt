# `@kerneldreams/mcp` 0.1.0（`nr-mcp`）：默认只绑回环，`/mcp`、`/agent`、`/agent/<session>` 强制 Bearer（timingSafeEqual、只认请求头），`/c/<secret>/mcp` 需 32 位以上路径密钥，文件与 exec 工具都过 roots 守卫——不校验 Origin/Host，clean（20/周）

**结论依据.** `@kerneldreams/mcp` 0.1.0（`nr-mcp`）是 KernelDreams agent 栈的机器端：一个进程在 `POST /mcp`（JSON 应答）上提供 `read`、`ls`、`find`、`grep`、`write`、`edit`、`apply_patch`、`exec`、`process` 九个 MCP 工具，另有 `GET /agent` SSE + `POST /agent/<session>` 的主机代理通道，以及可选的、给不能带请求头的客户端用的 `POST /c/<secret>/mcp`（npm；MIT；共 2 个版本，`0.1.0` 于 2026-11-17 发布；25 个文件、解包 67,154 B，shasum `6e3858bd…`；bin `nr-mcp` → `dist/cli.js`；依赖 `@kerneldreams/chat-store`、`@kerneldreams/host-agent`、`@kerneldreams/tools` 0.1.0；仓库 KernelDreams/kd 公开、MIT、0 star、0 open issue、2026-11-17 创建、无 SECURITY.md）。`nr-mcp init` 写入 `~/.config/nr-mcp/config.md`（权限 `0600`），token 是新的 `randomBytes(32)` base64url；`nr-mcp serve` 默认监听 `127.0.0.1:7890`（`$listen` 在配置里）。token 只从 `Authorization: Bearer` 读，`timingSafeEqual` 比较；connector 路径密钥强制 ≥ 32 字符，同样用 `timingSafeEqual` 比较，没配 `$connector` 就没有该路由（404）。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；registry tarball 装到 `/tmp/c338/app`，`--ignore-scripts`；`HOME=/tmp/c338/home node dist/cli.js init --name=probe --roots=/tmp/c338/home/work --port=39810 --listen=127.0.0.1` 后 `serve`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `nr-mcp init` 后 `serve` | 配置文件 `-rw-------`（364 B），token 长度 43；启动日志 `probe: http://127.0.0.1:39810 · корни /tmp/c338/home/work · тулы read, ls, find, grep, write, edit, apply_patch, exec, process · коннектор /c/***/mcp`（无密钥明文）；`ss` → **只有 `127.0.0.1:39810`** |
| B | `GET /health`（无鉴权；另加 `Host: evil.example:39810`、`?x=1`） | **200** `{"ok":true,"host":"probe","platform":"linux","arch":"x64","version":"0.1.0","tools":[...9 个工具名...]}`；`/health/` → 404 |
| C | `POST /mcp` initialize 无鉴权 / 错 bearer / 小写 `bearer` / `Bearer Bearer <token>` / `Basic <token>` / 只在 `?token=<token>` | 一律 **401** `{"error":"unauthorized"}` |
| D | `POST /mcp` initialize `Bearer <token>` | **200** JSON，`mcp-session-id`（UUID），`serverInfo nr-mcp 0.1.0`，协议 `2025-06-18`，instructions 写明 roots；`notifications/initialized` → **202** |
| E | `tools/list`（鉴权） | **200**，**9 个工具**：read、ls、find、grep、write、edit、apply_patch、exec、process（完整 inputSchema） |
| F | `tools/call read` `/tmp/c338/outside/secret.txt`、`../../outside/secret.txt`、`link.txt`（外指软链），`ls /etc`，`write` 写外面，`exec workdir=/tmp/c338/outside`，`apply_patch` `+++ ../../outside/p.txt` | 每个越界都 **200 `isError:true`** "outside the roots of probe"；`read a.txt`、`grep hello`、`exec "echo hi && ls"` 正常；未知工具 → `isError` |
| G | `POST /mcp` 鉴权 + `Origin: http://evil.example`；鉴权 + `Host: evil.example:39810` | **200** `{"result":{}}` —— 不校验 Origin/Host（但不因此接受任何凭据，仍要 bearer） |
| H | `OPTIONS /mcp` Origin evil，无鉴权 / 带鉴权 | **401** / **405** `allow: POST, DELETE` —— 全程无任何 CORS 头，浏览器预检失败 |
| I | `GET`、`PUT /mcp` 带鉴权；坏 JSON；空 body | **405** `allow: POST, DELETE`；**400** `-32700 Parse error` |
| J | 批量 `[initialize, ping]`（鉴权） | **200** JSON 数组 + `mcp-session-id` |
| K | `GET /agent` 无鉴权；带鉴权 | **401**；**200** `text/event-stream`，首个事件 `hello` `{version 0.2.0, os, arch, node, home, realHome, caps, roots, session, host}`（home/roots 仅鉴权后可见） |
| L | `POST /agent/<sid>` 带鉴权 `ping` / 坏 op / 无鉴权 / 未知 sid / 流关闭后 | **200** `{ok:true}` / **200** `{ok:false, not_supported}` / **401** / **404** / **404**（`no agent session`） |
| M | `POST /c/<错误>/mcp`；`POST /c/<正确>/mcp` initialize + `tools/list`；`GET /c/<正确>/mcp`；`/c/<正确>/mcp/`、`/c/<正确>%2fmcp`、`/c/../mcp` | **404**；**200** + **200**（同一套 MCP，不带 bearer）；**405**；均 **404** |
| N | `POST /mcp` 仅查询串 `?token=<token>` | **401** —— 不从 query 读 token |
| O | `DELETE /mcp` 带鉴权 + sid / 无鉴权；`DELETE /c/<正确>/mcp` | **200** / **401** / **200** |
| P | `POST /health`、`/health/`、`/HEALTH`、`/`、`/nope`、`/mcp/../health`、`/agent/` | **404** `{"error":"not_found"}`；`/MCP`、`//mcp`、`/mcp/` → **404** |

**源码位置.**

- `dist/config.js:54-80`：`$token` 必填（空则报错），`$policy` 只允许 `auto`，`$connector` 若存在须 ≥ 32 字符，`$listen` 默认 `'127.0.0.1'`，`$port` 默认 7890，roots 默认 `[home]`；`configTemplate` 以 `0600` 写入（`dist/cli.js:49`）。
- `dist/server.js:23-29` `sameToken` = 长度 + `timingSafeEqual(Buffer('Bearer ' + token))`；`samePath` 同法比 connector；`:34` `safeUrl` 在日志里把 `/c/<secret>` 打码。
- `dist/server.js:148-160`：`/health` 在鉴权前（仅 GET）；随后 `authed = sameToken(req.headers.authorization, cfg.token)`；`/mcp` → authed ? mcp : 401；`/c/<secret>/mcp` → `samePath` 否则 404；`/agent` GET 与 `/agent/<session>` POST → 不 authed 就 401；其余 404。
- `dist/server.js:76-90` `mcp()`：GET → 405，DELETE 杀掉该会话进程，仅 POST；`readBody` 上限 64 MB；允许批量；`session = sid ?? (initializing ? randomUUID() : 'mcp')`；应答为 `application/json`（Streamable HTTP 允许）。
- `dist/mcp.js:10-18` `outside()` 只看 `path` 与 `workdir`；但每次文件访问都经 `guardFs`（`dist/roots.js:57-77`），对每个路径跑 `guard.check`（resolve + 现存前缀 realpath）——read/ls/write/apply_patch 以及 exec 的 workdir 均实测生效；`exec` 本身在 root 内开 shell 且 `$deny: []` 属设计（"страховка, не защита"，`dist/config.js:9`）。
- `README.md` 路由表：`/health` 免 token、`/mcp` bearer、`/agent` bearer、`/c/<secret>/mcp` connector 密钥、`DELETE` 杀会话进程；配置文档写明在隧道后才用 `$listen: 0.0.0.0`。

**说明.**

- (1) Clean，非缺陷：默认回环；token 只认 `Authorization: Bearer` 且 `timingSafeEqual`；`/mcp`、`/agent`、`/agent/<session>` 失败关闭 401（包括 OPTIONS 和无鉴权裸 `GET /mcp`）；connector 路由未配置即不存在，错密钥/编码/穿越变体均 404；roots 守卫挡住绝对路径、`..`、软链与 patch 逃逸；无任何 CORS 头且预检失败（401/405）。
- (2) 观察项，非缺陷：无 Origin/Host 校验、无 DNS 重绑定保护（浏览器不带通过预检就发不出 `Authorization: Bearer`，text/plain POST 也是 401，故只影响已持凭据的客户端）；无鉴权 `GET /health` 暴露主机名、平台、架构、版本和工具名列表（文档写明）；Node 会去掉请求头值尾部空白，所以 `Bearer <token> ` 可通过；`exec` 在 root 内是完整 shell 且 `$deny: []`、无审批（`policy: auto`）——bearer 本身就是整机权限，属设计；`$listen: 0.0.0.0` 启动无告警；`DELETE /mcp` 会杀会话进程；非 initialize 且不带会话时共用字面会话 id `mcp`。
- (3) 未测：`$hub`、`$stdio_<name>` 子 MCP、`runz` 工具、`$deny` 掩码、`$listen: 0.0.0.0`、bun 单文件二进制、Windows/macOS、`/c/` 前真实隧道/Access 网关。
- (4) 未上报：无缺陷、判 clean；仓库无 SECURITY.md、无 open issue。

**判定：clean (probed).** `nr-mcp` 默认绑 `127.0.0.1:7890`，除文档写明的免鉴权 `GET /health` 外，每条路由不带请求头 bearer（或 connector 路径密钥）都失败关闭；roots 守卫在绝对路径、相对路径、软链和 patch 逃逸上均生效。

**证据.** `findings/kerneldreams-mcp.transport.txt`；探针 `tmp/c338/probe.py` → `tmp/c338/probe_out.txt`、`tmp/c338/probe2.py` → `tmp/c338/probe2_out.txt`；服务日志 `tmp/c338/srv.out`、`tmp/c338/srv.err`；安装副本 `/tmp/c338/app/node_modules/@kerneldreams/mcp/`；registry 元数据 `tmp/c338_npm.json`；GitHub `tmp/c338_gh_repo.json`、`tmp/c338_gh_root.json`。