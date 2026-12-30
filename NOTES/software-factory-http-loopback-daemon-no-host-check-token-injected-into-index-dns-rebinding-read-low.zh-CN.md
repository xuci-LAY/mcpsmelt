# `@5102a/software-factory` 0.11.0：回环守护进程校验 Origin 却从不校验 Host——DNS 重绑定可读所有免鉴权 GET API，以及被注入 `/` 的守护令牌（118/周）

**结论。** `@5102a/software-factory` 0.11.0（npm；Apache-2.0；**周下载 118**，2026-12-21 至 12-27，`tmp/c329/scan.json`；仓库 `5102a/personal-hq` 的 `apps/software-factory` 目录，0 star，2026-12-29 归档为只读）提供 `sf serve` / `sf daemon start`：一个 HTTP + WebSocket 控制守护进程（另有 `POST /mcp` 上的 Streamable HTTP MCP），默认 `127.0.0.1:18920`，每次启动随机生成 48 位十六进制令牌。写操作由该 bearer 令牌**外加**回环 `Origin` 校验保护；读操作完全不鉴权，而 `Host` 头从未被检查：任意 `Host: evil.example:<port>` 访问所有免鉴权的 `GET /api/v1/*` 与 `GET /` 都返回 200，后者会把 `<meta name="sf-daemon-token" content="<令牌>">` 注入 `index.html`。DNS 重绑定页面与 `http://<自己的域名>:18920` 同源，`GET` 不带 `Origin`，因此既能读 API 数据也能读到令牌；但它仍无法从浏览器写：所有非 GET 都带页面的非回环 `Origin`，得到 403。

**实测（2026-12-30，vm linux x86_64，node v24.24.0，清空代理，`HOME=/tmp/c344/home`，cwd `/tmp/c344`；`npm i @5102a/software-factory@0.11.0 --ignore-scripts` 到 `/tmp/c344/app`，3 个包）。**

| 检查 | 观察 |
|---|---|
| 包 | 0.11.0，2026-12-17T08:25:06Z 发布（12 个版本，首个 `0.0.0-stage` 2026-12-13）；Apache-2.0；423 个文件、解包 4,876,141 B，shasum `f6ed5da4a8d814c6468f76f8ccc85bc0f21b08b7`；维护者 `5102a`；bin `sf -> dist/src/cli.js`；engines node >=22；依赖 `ws`、`yaml` |
| 仓库 | `5102a/personal-hq`（`apps/software-factory` 目录），Apache-2.0，0 star，创建 2026-12-13，最后推送 2026-12-29T14:34:32Z，**已归档**；SECURITY.md：2026-12-29（UTC+8）起停止维护、不再受理报告、请勿公开披露漏洞细节 |
| 静态守卫 | `dist/src/server/index.js` L59-70 `isAllowedLoopbackOrigin`（主机名属 127.0.0.1 / localhost / ::1 且端口 === actualPort）；L112-123 `checkWriteAuth` = Origin 校验→403，再 bearer / `x-sf-token` timingSafeEqual→401；L228-236 对 `/api/*` 与 `/mcp` 同样校验 Origin；L169-181 WS 升级校验 Origin；**`headers.host` 0 处命中** |
| 静态令牌 | L94 `token = opts?.token ?? crypto.randomBytes(24).toString("hex")`；L1784 对到达 `serveWebStatic`（L1766）的任意 GET 往 `index.html` 注入 `<meta name="sf-daemon-token" content="${token}">` |
| A：`sf serve --host 127.0.0.1 --port 38441 --home /tmp/c344/home` | `ss` → `127.0.0.1:38441`（监听数 19 → 20）；写出含 48 位令牌的 `daemon.json` |
| ├ 无 Origin `GET /api/v1/health` | 200 `{"ok":true,"service":"software-factory","version":"0.11.0",…}` |
| ├ `Host: evil.example:38441` `GET /` | 200，56,708 B，含 `<meta name="sf-daemon-token" …>`，真令牌命中 1 次 |
| ├ `Host: evil.example:38441`、无 Origin `GET /api/v1/factories` | 200，`defaultFactoryId`、`factories[0].rootDir=/tmp/c344/home/factories/software-dev` |
| ├ `Origin: http://evil.example:38441` `GET /api/v1/factories` | 403 `{"error":"Cross-origin access denied"}` |
| ├ 无令牌 `POST /api/v1/factories` | 401 `Missing or invalid daemon token. Read ~/.software-factory/daemon.json.` |
| ├ 带令牌 + `Origin: http://evil.example:38441` `POST /mcp` initialize | 403 `Cross-origin access denied`；无 Origin 仅 bearer → 200，协议 2024-11-05，`software-factory 0.11.0` |
| ├ 带令牌、`Host: evil.example:38443`、无 Origin `POST /mcp` tools/list（`probe3.sh`） | 200，**69 个工具**（`sf_list_presets`、`sf_factory_create`、`sf_flow_preview`、`sf_workorder_create` 等） |
| ├ WS `GET /api/v1/ws` 升级，`Origin: http://evil.example:38441` | `HTTP/1.1 403 Forbidden`；预检 OPTIONS → 403，全服务无 `Access-Control-*` 头 |
| ├ 要令牌的 GET `GET /api/v1/factories?discover=1` | 无令牌 → 401；bearer + `Host: evil.example` → 200（从 `/` 读到的令牌同样能开 `?discover=1`） |
| ├ 其他免鉴权 GET（`Host: evil.example`） | `/api/v1/global/overview` 200（3,822 B）、`/api/v1/agent-pool` 200 |
| B：`sf serve --host 0.0.0.0 --port 38442`（`probe2.sh`） | `ss` → `0.0.0.0:38442`；**stderr 为空、无任何警告**；经 eth0 用 `Host: evil.example` 取 `/api/v1/health`、`/`（56,708 B，含令牌 meta）均 200 |
| 清理 | 每个服务均 SIGTERM；`ss` 回到 19 |

**出处。** npm 0.11.0 tarball → `dist/src/server/index.js` L59-70、L94、L112-123、L169-181、L228-236、L1766-1790、L1796-1801；`dist/src/cli.js` L170-171、L1459、L1507。上游 `main` `apps/software-factory/src/server/index.ts`（sha `972a74b0…`，2,225 行）结构相同（`isAllowedLoopbackOrigin` L135、`randomBytes(24)` L243、Origin 校验 L302/L377/L474），同样没有 Host 检查。README 第 32 行：“默认绑定 `127.0.0.1:18920`，写操作强制校验动态 Bearer Token（`~/.software-factory/daemon.json`）与同源保护”。

**备注。** （1）判定同时适用于已发布 0.11.0 与 `main`；仓库已只读归档，SECURITY.md 明确不再受理报告、请勿公开披露漏洞细节，故未对外发送任何内容（也没有草稿——没有可用渠道）。（2）重绑定页面能拿到：只读 API 数据 + 令牌；但令牌无法从浏览器解锁写操作——页面发出的任何 POST 都带非回环 `Origin`→403；不带 `Origin` 的 curl 配上偷来的令牌能过 `checkWriteAuth`，但浏览器无法省略 `Origin`。（3）观察项（非本条缺陷）：`--host 0.0.0.0` 绑定全网卡且无警告，任何局域网客户端都能读全部免鉴权 GET（以及带令牌的 `/`）；令牌明文存于 `~/.software-factory/daemon.json` 是文档化设计。（4）该包不纯粹是 MCP server——`/mcp` 只是它众多路由之一并附带大型 REST 控制面板——因此计入传输面审计（160 个 server），而非 stdio MCP 工具包。

**判定：finding (low)**——`@5102a/software-factory` 0.11.0 回环守护进程对写操作有令牌 + Origin 校验，但不校验 Host：DNS 重绑定可读免鉴权 GET API 与注入 `/` 的守护令牌。上游已归档，未上报。

**证据。** `findings/software-factory.transport.txt`；`tmp/c344/probe1.sh` → `probe1_out.txt`、`probe2.sh` → `probe2_out.txt`、`probe3.sh` → `probe3_out.txt`；静态 `tmp/c344/src_sf/package/`、`tmp/c344/gh/server_index.ts`、`tmp/c344_gh_repo.json`、`tmp/c344/npm_*.json`。