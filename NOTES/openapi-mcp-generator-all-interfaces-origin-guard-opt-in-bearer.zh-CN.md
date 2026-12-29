# `openapi-mcp-generator` 5.1.0：生成的 MCP server 监听全网卡却在日志里写 “localhost”、响应带 CORS `*`——靠常开的 Origin 护栏与可选的 bearer 鉴权兜底（15,247/周）

**结论。** `openapi-mcp-generator` 是生成器 CLI 而不是 MCP server：把 OpenAPI 3.x 文档变成 `stdio`、`web`（SSE）、`streamable-http` 或 `cloudflare-worker` 项目（npm；MIT；**15,247 次下载**，2026-12-22 至 12-28 当周，2026-12-30 查询；2025-03-09 起 21 个版本，5.1.0 于 2026-12-29 发布；tarball 656,358 B，81 个文件，node >= 22.19；仓库 `harsha-iiiv/openapi-mcp-generator`，654 star，根目录有 `SECURITY.md`，只收私下报告，已有两条历史公告）。它生成的 Node HTTP server 调用 `serve({ fetch, port })` 不带 hostname → 监听 `*:port`，所有响应都带 `Access-Control-Allow-Origin: *`，并用常开的 Origin 校验保护 `/mcp`（或 `/sse` + `/api/messages`）；bearer 令牌需显式 `--inbound-auth bearer` 开启，未配置令牌时 fail-closed（`503`）。按其 `SECURITY.md` 自己的说法这就是设计如此，故记为 **not a finding (by design)**。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，取消代理；生成器取自 npm tarball，三个项目在 `/tmp/c315/gen/run` 下用 `tsc` 构建，mock 上游在 127.0.0.1:7399）。**

| # | 动作 | 结果 |
|---|---|---|
| A | tarball / 上游 | sha256 `05648802…`，sha1 `d586bf9f…`（= `dist.shasum`），81 个文件；`dist/` 含 `generator/{streamable-http,web-server,inbound-auth,playground,server-code,cloudflare-worker}.js`；仓库 654 star、94 fork、1 个 open issue（#107，维护者自提），2026-12-29 推送；`SECURITY.md`：只收私下 advisory，写明 “HTTP transports are public unless generated with `--inbound-auth bearer`” |
| B | 用 3 个操作的 demo spec（`GET/POST /pets`、`DELETE /pets/{id}`、apiKey 头）生成 `-t streamable-http -p 7391` | rc 0；生成器打印：“Warning: this HTTP server will accept requests without authentication and will call the upstream API with the credentials you configure. Pass `--inbound-auth bearer` …”；产出 `src/index.ts`、`src/streamable-http.ts`、`public/` playground、`.env.example`（列出 `MCP_AUTH_TOKEN`、`MCP_ALLOWED_ORIGINS`、`MCP_PLAYGROUND`） |
| C | 以 `API_KEY_APIKEY=testkey-c315` 运行 | `ss` → `*:7391`；日志写 “running at http://localhost:7391”；`GET /health` 200 `{"status":"OK",…}` 且 `ACAO: *`；`/playground.config.json` 200 `inboundAuth: "none"`；`GET /mcp` 405；`OPTIONS /mcp`（evil Origin）204 `ACAO: *`、`Allow-Methods: GET,HEAD,PUT,POST,DELETE,PATCH,QUERY`、`Allow-Headers` 反射（`content-type,authorization`） |
| D | 不同 `Origin` 的 `POST /mcp initialize` | evil → **403** `-32000 Forbidden: origin not allowed`；`null` → 403；`http://127.0.0.1.evil.example` → 403；`http://localhost.evil.example` → 403；`http://localhost:9999`、`http://127.0.0.1:9999`、`http://[::1]:9999` 与无 `Origin` → 200 SSE `protocolVersion 2025-03-26`；无 Origin 时 `Host: evil.example` → 200（不校验 Host）；无状态（无 `mcp-session-id`） |
| E | `tools/list`、`tools/call`（无 Origin） | 3 个工具全部带 annotations（`listPets` readOnlyHint；`createPet` 四个提示；`deletePet` destructiveHint+idempotentHint）；`tools/call listPets {"limit":1}` → 200，上游收到 `GET /pets?limit=1` 与 `X-API-Key: testkey-c315`；带 evil Origin（JSON 或 `text/plain`）的同一调用 → 403；`POST /mcp/`、`/mcp/x` → 404；`DELETE /mcp` evil → 403、无 Origin → 405；`../package.json` 与 `..%2fpackage.json` → 404 |
| F | 经 VM 非回环地址 `169.254.114.222:7391` | `/health` 200、`initialize` 200、`tools/call createPet` → 200，上游收到带服务端 `X-API-Key` 的 `POST /pets`（证明监听在回环之外也有应答；该地址是链路本地地址） |
| G | `-t streamable-http -p 7392 --inbound-auth bearer`，不设令牌 | `ss` → `*:7392`；日志警告 “MCP_AUTH_TOKEN is not set: MCP requests will be refused with 503”；所有 `POST /mcp` → **503** `-32001`；`/health` 200；evil Origin 仍 403 |
| H | 同上但 `MCP_AUTH_TOKEN=SECRET-c315` | 无头 / 错令牌 / 空 / `Basic` / 前缀 `SECRET-c31` / 两个令牌 → **401** 且 `WWW-Authenticate: Bearer realm="mcp"`；`Bearer SECRET-c315`（含 `bearer`、多余空格、尾部空格）→ 200；evil Origin + 正确令牌 → 403；`/health` 与 playground config 200 |
| I | `-t web -p 7393`（SSE） | `ss` → `*:7393`；`GET /sse` 无 Origin / localhost Origin → 200 `text/event-stream`；evil Origin → 403；预检 → 204 `ACAO: *`；`POST /api/messages` 无会话 → 400、evil Origin → 403、未知会话 → 404 |
| J | 清理 | 三个生成 server 与 mock 上游全部杀掉；`ss -ltnpH` 回到 19 |

**出处。**

- `src/generator/streamable-http.ts` → 生成的 `setupStreamableHttpServer`：`app.use('*', cors({ exposeHeaders: … }))`、`app.use('/mcp', originGuard)`、`app.get('/health')`、`app.all('/mcp', mcpHandler.fetch)`，以及不带 `hostname` 的 `serve({ fetch: app.fetch, port })`——`@hono/node-server` 2.2.0 会调用 `server.listen(port, undefined)`，即全网卡；启动日志打印 `http://localhost:${info.port}`。`src/generator/web-server.ts` 对 `/sse` 与 `/api/messages` 是同一套路。
- `src/generator/inbound-auth.ts`：`createOriginGuard()`——`loopbackHosts = ['localhost','127.0.0.1','[::1]','::1']` 加精确匹配的 `MCP_ALLOWED_ORIGINS`，仅在请求带 `Origin` 头时校验（`null`/畸形 → 403）；`requireInboundAuth()`——令牌取自 `MCP_AUTH_TOKENS`/`MCP_AUTH_TOKEN`，SHA-256 + `timingSafeEqual`，未配置返回 `503`，否则 `401`，`/health` 公开。
- `dist/index.js` CLI：`-t/--transport`、`-p/--port`、`--inbound-auth none|bearer`、`--header-passthrough`、`--toolguard`、`--force` 等——没有 `--host`/`--bind` 选项；无鉴权警告只在 `inboundAuth !== 'bearer'` 且 spec 声明了 `securitySchemes` 时打印。
- `SECURITY.md`（仓库根目录）：“HTTP transports are public unless generated with `--inbound-auth bearer`”；范围外：“Deployments that ignore the documented guidance, for example exposing an HTTP transport publicly without `--inbound-auth` while it holds upstream credentials.”

**备注。**

- （1）定为 by design 而非 clean 也非 finding：生成器文档写明 HTTP 传输对外公开，spec 带安全方案时生成期会警告，生成的 server 常开 Origin 护栏，且实测挡住了所有跨源浏览器形态（恶意域名、`null`、伪装回环后缀的域名）；`--inbound-auth bearer` 按文档工作（未配令牌 503、401 带 challenge、逐请求校验、令牌不写入生成文件）。
- （2）观察项而非缺陷：没有只绑回环的选项；运行日志写 `http://localhost:<port>` 而 `ss` 显示 `*:port`；警告取决于 spec 是否声明 `securitySchemes`（没声明的 spec 不警告，但代理照样局域网可达）；403 响应和 playground 也带 `Access-Control-Allow-Origin: *`；不校验 `Host`（挡 DNS 重绑定靠 Origin 护栏）；任意端口的回环 Origin 都被信任。
- （3）playground 对任何人于 `/` 提供（静态文件，CSP `default-src 'none'`），`/health` 匿名返回 server 名与版本号。
- （4）未测：真实浏览器、cloudflare-worker 目标、`--toolguard`、`--header-passthrough`、`--custom-auth`、OAuth2 流程、stdio 目标、生成的 MCP 2026-07-28 代际路径、Windows/macOS、恰好 Node 22.19（只测 v24.24.0）。

**判定：not a finding (by design)。** 生成的 HTTP server 绑 `*:port`、带 `Access-Control-Allow-Origin: *`、默认不做入站鉴权，但项目文档写明 HTTP 传输对外公开、需 `--inbound-auth bearer` 才加锁，生成期会警告，并在 MCP 路由上拒绝非回环的浏览器 Origin。用户想要“只监听本机”目前没有开关——这是加固建议（加 `--host` 并如实打印地址），不是漏洞。`SECURITY.md` 要求私下报告，但没有发现范围内的问题，故无需报告。

**证据。** `findings/openapi-mcp-generator.transport.txt`；探针 `tmp/c315_probe.py`、`tmp/c315_probe_out.txt`、`tmp/c315_probe_b_notoken.txt`、`tmp/c315_probe_b_token.txt`、`tmp/c315_probe_c_web.txt`、`tmp/c315_probe_lan.txt`。