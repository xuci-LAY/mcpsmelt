# `mcp-gateway-lite` 0.2.0：HTTP 网关绑 0.0.0.0:8610，但不给 `MCP_BEARER_TOKEN` 就拒绝启动，未列入白名单的 Origin 一律 403，另带可选 Host 白名单 —— clean（280/周）

**结论依据.** `mcp-gateway-lite` 0.2.0 是面向 Postgres、Redis、ClickHouse 的多适配器 Streamable HTTP MCP 网关（npm；MIT；2026-04-06 起共 3 个版本，0.2.0 于 2026-12-23 发布；25 个文件、解包 66,170 B，shasum `cf66fc94…`；bin `mcp-gateway-lite` → `dist/main.js`，Node ≥ 22；依赖 `fastify ^5.12.10`、`@fastify/rate-limit ^11.3.1`、`@modelcontextprotocol/sdk ^1.32.3`、`pg`、`redis ^6.4.0`、`@clickhouse/client`、`zod ^4.6.7`、`yaml`、`pino`、`prom-client`；仓库 heonny/mcp-gateway-lite 公开、MIT、0 star、0 open issue、2026-12-23 推送；仓库内 `SECURITY.md` 要求私下报告、不要公开提 issue）。配置是一份 YAML（`--config ./config.yml`）；`config.example.yml` 与 zod schema 的默认值是 `server.host: 0.0.0.0`、`server.port: 8610`、`auth.enabled: true`、`security.allowedHosts: []`、`security.allowedOrigins: []`、`auth.protectMetrics: true`、`auth.protectHealth: false`。按这些默认值时，没给 token 进程直接退出并报 `Required environment variable 'MCP_BEARER_TOKEN' is not set.`；给了 token 后 `POST /mcp/<adapter>` 走 `Authorization: Bearer`，带 `Origin` 头且不在 `allowedOrigins` 里的请求一律 403（连 `/health` 都是，`Origin: http://evil.example` → 403），`/metrics` 也要 bearer，`/health` 只有带有效 bearer 才给详细内容。Host 校验默认关闭只是因为 `allowedHosts` 为空；一旦设置（README L184、SECURITY.md "Hardening Notes"），外来 `Host` 返回 403。README 把默认 `0.0.0.0` 绑定定位为放在反向代理或可信网络边界之后，并写明浏览器/DNS 重绑防护主要靠 bearer token + Origin 白名单。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；包从 npm registry tarball 装到 `/tmp/c335/app`；探针 `tmp/c335/probe.py`、`tmp/c335/probe2.py`，输出 `tmp/c335/probe_out.txt`、`tmp/c335/probe2_out.txt`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 用 `config.example.yml`（端口改为 39610）启动，不设 `MCP_BEARER_TOKEN` | 进程退出 **rc=1**：`Error: Required environment variable 'MCP_BEARER_TOKEN' is not set.`（loadConfig.js:54-61） |
| B | 同配置加 `MCP_BEARER_TOKEN=probe-secret-123` 和假的后端环境变量 | 启动；`ss` → **`0.0.0.0:39610`**（全网卡，与文档一致）；日志 `host 0.0.0.0 port 39610 endpoint /mcp` |
| C | `POST /mcp/postgres` initialize，不带 `Authorization` | **401** `{"error":"Unauthorized","message":"A valid bearer token is required."}` |
| D | 同上，`Authorization: Bearer nope`，以及小写 `bearer probe-secret-123` | 均 **401** |
| E | `POST /mcp/%70ostgres` initialize，错 bearer（百分号编码路径，即 SECURITY.md 提到的 0.1.x 绕过类） | **401** —— 编码路径同样经过鉴权 |
| F | `POST /mcp/postgres` initialize，有效 bearer，无 `Origin` | **200** `text/event-stream`，`serverInfo` `mcp-gateway-lite-postgres` `0.2.0`，`protocolVersion` `2025-06-18` |
| G | 同上加 `Origin: http://evil.example`（带有效 bearer） | **403** `{"error":"Forbidden","message":"Origin is not allowed."}` |
| H | 同上加 `Origin: null` | **403** `Origin is not allowed.` |
| I | `OPTIONS /mcp/postgres` 带 `Origin: http://evil.example`，不带鉴权 | **403** `Origin is not allowed.` —— 任何响应都没有 `Access-Control-Allow-*` 头 |
| J | `GET /metrics` 无鉴权 / 有效 bearer | **401** / **200** Prometheus 文本（当时 9,918 B） |
| K | `GET /mcp/postgres` 带 bearer、`POST /nope` 带 bearer | 均 **404** `{"error":"Not Found"}`（只注册了 `POST /{endpoint}/{adapter}`） |
| L | 默认配置，无 Origin，有效 bearer，`Host: evil.example:39610` | **200** SSE —— `allowedHosts: []` 时跳过 Host 校验（README L184 有写） |
| M | 连续 128 次 `GET /health` | 114× 200，14× **429** `Rate limit exceeded, retry in 50 seconds`，`retry-after: 50`，`x-ratelimit-limit: 120` |
| N | 第二个实例（端口 39611，仅 redis 适配器，假本地 Redis 在 127.0.0.1:6390），默认配置 | `GET /health` 无鉴权、错 bearer → **200** 摘要 `{ok, service, adapters:{redis:{ok:true}}}`；有效 bearer → **200** 159 B，含 `latencyMs`、`details:{ping:"PONG",dbSize:7,db:0}`；`GET /health` + `Origin: http://evil.example` → **403** |
| O | 默认配置下 `POST /mcp/redis` 有效 bearer | **200** SSE；`tools/list` → 1 个工具 `command`，描述 "Execute an allowlisted read-only Redis command." |
| P | 第三个实例（端口 39612），`allowedHosts: ["127.0.0.1:39612","ok.example"]`、`allowedOrigins: ["https://ok.example"]` | `Host: evil.example` → **403** `Host is not allowed.`，`/health`（带不带 bearer 都 403）、`/mcp/redis`（即使有效 bearer、无 Origin）、`/metrics` 均如此；`Host: ok.example:39612` → 200 SSE；`Origin: https://ok.example` + 有效 bearer → **200** SSE；`Origin: http://evil.example` → **403**；无 Origin + bearer → **200** |
| Q | 第四个实例（端口 39613），`auth.enabled: false`（显式关闭） | 绑 0.0.0.0 启动且日志**无任何警告**；无鉴权 `POST /mcp/redis` initialize → **200** SSE；无鉴权 `GET /metrics` → **200** |

**出处.**

- `dist/config/schema.js:44` `host: z.string().min(1).default("0.0.0.0")`；`:51-54` `auth.enabled: true`、`tokenEnv: "MCP_BEARER_TOKEN"`、`protectMetrics: true`、`protectHealth: false`；`:60-61` `allowedHosts: []`、`allowedOrigins: []`；`:62-63` 限速开启、120/分。`config.example.yml:2,9,11-12,21-22` 与默认值一致，`:18-20` 注释写明 `allowedHosts` 为空即跳过 Host 校验、未列入的 `Origin` 一律拒绝。
- `dist/config/loadConfig.js:54-61` `validateAuthSecrets` → `resolveEnvValue(config.auth.tokenEnv)` 在开启鉴权却缺环境变量时抛 `Required environment variable 'MCP_BEARER_TOKEN' is not set.`；`:67` 在监听之前调用。`dist/main.js:46-52` `app.listen({ host: config.server.host, port: config.server.port })`。
- `dist/server/buildServer.js:15-26` `isHostAllowed`：`allowedHosts` 为空返回 `true`，否则小写化后的 `Host`（或其去掉 `:port` 的主机名）必须等于某一项；`:80-90` `onRequest` 钩子先 Host → 403，再 `Origin !== undefined && !allowedOrigins.includes(origin)` → 403，对所有路由生效；`:77-79` `requireAuth`；`:113-117` `protectHealth` 为 false 时 `/health` 公开，并由 `authenticator.isAuthorized(request)` 决定返回摘要还是详细体；`:119-127` `/metrics` 受 `protectMetrics` 保护；`:129` `app.post(routePath, { onRequest: requireAuth }, …)` —— 鉴权按路由挂，Fastify 解码后的百分号路径照样命中；`:153` `new StreamableHTTPServerTransport({})`（无状态、无 session id、未传 DNS 重绑定选项）；`:159-161` 其它路径 404。
- `dist/auth/apiKey.js:4` `startsWith("Bearer ")`（大小写敏感）；`:9-13` SHA-256 后 `timingSafeEqual`；`:17-20` `!options.enabled` 即放行。
- `README.en.md:184-185` 写明 Host/Origin 行为（"An empty `security.allowedHosts` skips the `Host` check…"、"A request with an `Origin` header gets a 403 unless the origin is in `security.allowedOrigins`"）；`:192-202` "Bearer token auth is enabled by default"，`/mcp/*` 受保护、`/metrics` 受保护、`/health` 公开但每适配器详情要 token；`:281` "Put the gateway behind a reverse proxy or trusted network boundary"；`:284` 指向 `SECURITY.md`（不在 npm tarball 里，仓库里有）。`SECURITY.md` 的 "Supported Use" 同样写面向可信内部系统 / 网络控制 / 强 bearer token，并写 "Upgrade to 0.2.0 or later. Earlier versions accept unauthenticated requests on percent-encoded paths."

**说明.**

- (1) Clean，不是 finding：默认配置对 MCP 面是失败关闭的 —— 没 bearer token 进程不启动，`POST /mcp/{adapter}` 与 `/metrics` 没它都是 401（百分号编码路径也是 401），token 比较是对 SHA-256 摘要做常量时间比较，带 `Origin` 且不在白名单一律 403（跨站或 DNS 重绑定页面在 `onRequest` 钩子、鉴权之前就被挡，且从不发 CORS 头）；配置了 `allowedHosts` 后外来 `Host` 连 `/health`、`/metrics` 都 403。`0.0.0.0` 是文档写明的反向代理后默认绑定；`/health` 无 token 只暴露 `{ok, service, adapters: {name: {ok}}}`。
- (2) 观察项，不是 finding：`allowedHosts: []` 时，同源重绑定页面的普通 GET（`Host` 为攻击者域名、GET 不带 `Origin`）最多只能读到摘要 `/health`，其中没有数据，而 POST/MCP 路径既必须带 token 也必带 `Origin`；`auth.enabled: false` 是显式关闭，绑 0.0.0.0 且无警告（测试 Q）；默认全网卡绑定启动日志也没有警告（测试 B）；`StreamableHTTPServerTransport({})` 为无状态（无 session id）；npm tarball 不含 README 链接的 `SECURITY.md`；限速是每实例内存全局 120/分。
- (3) 未测：真实 Postgres/ClickHouse/Redis（这里的 Redis 是本地 RESP 桩，只回 PING/DBSIZE；真实 `tools/call` 只走白名单命令）、`X-Forwarded-For`/反向代理部署、混合大小写或带尾点的 `allowedHosts` 项、Windows/macOS、恰好 Node 22（实际跑在 24.24.0）、恰好 SDK 1.32.3（按安装解析版本）。
- (4) 未向上游报告：没有发现缺陷；且 `SECURITY.md` 要求私下报告。

**判定：clean (probed).** 默认配置不给 bearer token 就拒绝启动，`POST /mcp/{adapter}` 与 `/metrics` 都鉴权，任何未列入白名单的 `Origin` 都 403，Host 白名单按文档生效；`0.0.0.0` 绑定是文档写明的部署模型（反向代理 / 可信网络）。

**证据.** `findings/mcp-gateway-lite.transport.txt`；探针 `tmp/c335/probe.py`、`tmp/c335/probe2.py`，输出 `tmp/c335/probe_out.txt`、`tmp/c335/probe2_out.txt`，假 Redis `tmp/c335/fake_redis.py`，服务日志 `tmp/c335/run1.out`、`tmp/c335/srv.err`、`tmp/c335/srv2.err`、`tmp/c335/srv3.err`、`tmp/c335/srv4.err`；安装副本 `/tmp/c335/app/node_modules/mcp-gateway-lite/`；仓库元数据 `tmp/c335_gh_repo.json`。