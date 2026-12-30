# `@likec4/mcp` 1.62.0：显式 `--http` 默认绑 `0.0.0.0:33335`、无鉴权、CORS `*`；`--allowed-origins` 与 `--auth-issuer` 都是可选的护栏（1,963/周）

**结论。** `@likec4/mcp` 1.62.0 是 LikeC4 架构模型 MCP server（npm；MIT；2025-04-16 起 56 个版本，1.62.0 于 2026-12-16 发布；60 个文件、解包 6,242,060 B、tarball 1,725,594 B；bin `likec4-mcp` → `bin/likec4-mcp.mjs` → `dist/cli.mjs`；仓库 likec4/likec4，6,668 star；无 SECURITY.md）。默认走 stdio（22 个工具，21 个带 `readOnlyHint: true`；`apply-semantic-layout` 无注解，会往工作区写视图快照）。加 `--http`（或只加 `--port <n>`）会切到 Hono/`@hono/mcp` 的 Streamable HTTP 服务：`hostname: '0.0.0.0'` 写死（没有 `--host` 参数），默认端口 33335；默认对所有 Origin 回 `Access-Control-Allow-Origin: *`；不给 `--auth-issuer`/`--auth-resource` 就不要凭据；不校验 Host 头。`--allowed-origins` 会启用 Origin 白名单（伪造 Origin 在含 `/health` 与预检在内的所有路由都 403），但套接字仍绑全网卡、Host 仍不校验。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm registry tarball 装进 `/tmp/c330/app`；临时 LikeC4 工作区 `/tmp/c330/ws`，只有一个 `model.c4`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `node bin/likec4-mcp.mjs /tmp/c330/ws`（默认） | 日志 "LikeC4 MCP Server running on stdio"；`initialize` → `serverInfo` `LikeC4` 1.62.0、`protocolVersion 2025-06-18`；`tools/list` → **22 个工具**；不开任何监听 |
| B | `--http --port 39421 /tmp/c330/ws` | 日志 "MCP server ready at http://0.0.0.0:39421/mcp"；`ss` → `0.0.0.0:39421`；`GET /health` → 200 `{"status":"ok"}` 且 `access-control-allow-origin: *`；`POST /mcp` initialize → 200 SSE；带 `Origin: https://evil.example` 的 `OPTIONS /mcp` → 204，`ACAO: *`、`allow-headers: Content-Type,Authorization,mcp-session-id,…` |
| C | 同服务，伪造浏览器头 | `POST /mcp` initialize 同时带 `Origin: https://evil.example` 与 `Host: evil.example:39421` → **200**；`GET /health` 带伪造 Origin → 200；从局域网 `<lan-ip>:39421`（无 Origin）`/health` → 200、initialize → **200** |
| D | HTTP `tools/list`，无凭据，`Origin: https://evil.example`、`Host: evil.example:39431`（同参数另跑一次，端口 39431） | **200**，22 个工具，含 `apply-semantic-layout`（`--read-only` 默认 false）；未带会话头也照样应答 |
| E | `--http --port 39422 --allowed-origins https://ok.example` | `ss` → `0.0.0.0:39422`；伪造 Origin 的 initialize、`/health`、预检 → **403** `{"code":-32000,"message":"Origin not allowed."}`（无 CORS 头）；`Origin: https://ok.example` → 200 且 `ACAO: https://ok.example`；**不带 Origin 但 `Host: evil.example:39422` → 200**；局域网地址不带 Origin → 200 |
| F | `--port 39424 /tmp/c330/ws`（不加 `--http`） | 同样是绑 `0.0.0.0:39424` 的 HTTP 服务——只写 `--port` 就离开 stdio |
| G | `--http --port 39423 --auth-issuer https://issuer.example`（缺 `--auth-resource`） | 退出码 1："--auth-issuer requires --auth-resource, the public URL of the MCP endpoint" |

**出处。**

- `packages/mcp/src/server/StreamableLikeC4MCPServer.ts:144-148`：`serve({ fetch: app.fetch, hostname: '0.0.0.0', port })`——绑定地址是字面量，没有任何选项能改；`:198` 打印 `ready at http://0.0.0.0:{port}/mcp`。
- `StreamableLikeC4MCPServer.ts:20-34`：JSDoc 明写 `allowedOrigins` "default any origin"、`auth` "default no authentication"。
- `StreamableLikeC4MCPServer.ts:40-61`：只有设了 `allowedOrigins` 才挂 Origin 中间件，伪造 Origin 在进 transport 前 403，不带 Origin 的请求按设计放行。`:63-70`：`cors({ origin: allowedOrigins ? [...allowedOrigins] : '*' , allowHeaders: [...,'Authorization','mcp-session-id','mcp-protocol-version'] })`。
- `StreamableLikeC4MCPServer.ts:90-92`：`new StreamableHTTPTransport({ eventStore })`（`@hono/mcp`），没传 Host/DNS 重绑定相关选项；`:73` `/health` 常开；`:75-84` 只有设了 `auth` 才在 `/mcp` 上 `bearerAuth`（JWKS 验签、iss、aud、exp）。
- `packages/mcp/src/cli.ts:14-35,97-122`：参数有 `--stdio`（默认）、`--http`、`--port`（33335）、`--allowed-origins`、`--auth-issuer/--auth-resource/--auth-audience/--auth-client-ids/--auth-scopes`、`--read-only`（默认 false，`apply-semantic-layout` 仍在）；`useStdio = args.stdio || (!args.http && !args.port)` → 只写 `--port` 就选 HTTP；全文件没有 `--host`。
- `packages/mcp/README.md`（1.62.0）：写明 `--allowed-origins` "(default: any)"、`--auth-issuer` "require an OAuth access token … on the http server"、`--read-only` "do not register the tools that write to the workspace (apply-semantic-layout)"；没提绑 `0.0.0.0`。
- 上游 PR：likec4/likec4#3680（2026-12-12 合并）"restrict the browser origins of the http server"——"Without the flag nothing changes"，场景是内网共享工作区、无鉴权、只给 CLI agent 用；#3708（2026-12-16 合并）"require an oauth access token on the http server"——"`likec4 mcp --http` has no authentication: shared on a network, anyone who reaches it can query the model"。测试 `packages/mcp/src/__tests__/allowed-origins.spec.ts:13` "accepts any origin by default"。

**备注。**

- （1）判定 by design：放开的默认值（任意 Origin、无鉴权、不校验 Host）在选项 JSDoc、README 帮助文本和引入这些护栏的两个已合并 PR 里都写明是可选项（`Without the flag nothing changes`）。与项目文档不矛盾，因此不提 issue。
- （2）观察项而非问题：绑定写死 `0.0.0.0`、没有 `--host`/`--hostname`，`--http` 没法只绑回环；README 参数表没写绑全网卡（启动日志有写）；只写 `--port` 也会起 HTTP；开了 OAuth 后 `/health` 仍公开；设了 `--allowed-origins` 后，不带 Origin 的非浏览器局域网客户端仍能进；`--read-only` 默认关，`apply-semantic-layout`（写视图快照）可达。
- （3）likec4/likec4 无 SECURITY.md（contents 查询 404）；无需上报。
- （4）未测：HTTP 上的真实工具调用（只用 HTTP 读了 `tools/list`，没调写工具）；对真实 OIDC issuer 的 `--auth-issuer`（只测了缺 `--auth-resource` 的报错路径）；`likec4` 主 CLI 自己的 `mcp --http`；Windows/macOS；Node 20–22；1.62.0 之后的上游 `main`（2026-12-28）。

**判定：not a finding (by design)。** 无鉴权的全网卡 HTTP 模式是显式开启、文档写明的（"default: any"，OAuth 可选），Origin 白名单与 OAuth 是维护者在 #3680/#3708 里作为可选开关加的；残留的 `0.0.0.0` 写死、缺 `--host` 属于观察项，不是缺陷。

**证据。** `findings/likec4-mcp.transport.txt`；探针 `tmp/c330/probe.py`；输出 `tmp/c330/probe_out.txt`；stdio 记录 `tmp/c330/stdio.out`、`tmp/c330/stdio.err`；服务日志 `tmp/c330/{b,c,d,e,f}.{out,err}`；上游源码存档 `tmp/c330_StreamableLikeC4MCPServer.ts`、`tmp/c330_cli.ts`、`tmp/c330_allowed-origins.spec.ts`、`tmp/c330_apply.ts`；包 `tmp/c330/mcp-1.62.0.tgz`；安装副本 `/tmp/c330/app/node_modules/@likec4/mcp/`。