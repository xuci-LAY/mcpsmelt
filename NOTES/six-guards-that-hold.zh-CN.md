# 六个站得住的守卫

`data/transport_surface.json` 里在探测期间开过端口的 50 台 server 中，25 台有 `Host`/`Origin` 守卫，15 台要求入站凭据。大多数两样都没有：50 台里 34 台不要求入站凭据，25 台没有守卫或没有记录。

其中六个 clean 行值得放在一起读：每一家都关上了一扇失败样例留着的门。它们合计约 68.3 万下载/周（683,073）。下面按模式逐条写：探针实际看到了什么，以及它仍然没做什么。可以照抄的是模式，不是整个 server。

| # | 模式 | server（版本） | 周下载 | 证据 |
|---|---|---|---|---|
| 1 | 只绑回环 + 用 SDK 自带的 DNS 重绑守卫 | `dbt-mcp` 2.10.4（PyPI） | 21,215 | `findings/dbt-mcp.transport.txt`、`.guard.py` |
| 2 | 没有显式的危险开关就拒绝非回环绑定 | `mongodb-mcp-server` 3.6.0（npm） | 457,477 | `findings/mongodb-mcp-server.transport.txt`、`.guard.py` |
| 3 | 默认就要求鉴权，绑定放宽后仍然开着 | `@azure/mcp` 4.0.0-beta.14（npm） | 185,061 | `findings/azure-mcp.transport.txt`、`.guard.py` |
| 4 | 回环默认 + 必须带 Bearer + 只放行回环浏览器 `Origin` 的白名单 | `@aventurevc/mcp-server` 0.8.690（npm） | 16,946 | `findings/aventurevc-mcp-server.transport.txt` |
| 5 | 在 `--host 0.0.0.0` 之下仍然生效的 `Origin` 白名单 + 绑宽后必带的请求头 | `@trycompai/mcp-server` 0.7.25（npm） | 625 | `findings/trycompai-mcp-server.transport.txt`、`.guard.py` |
| 6 | 回环桥自带配对令牌和浏览器来源白名单 | `mcp-teams` 0.4.0（npm） | 1,749 | `findings/mcp-teams.transport.txt`、`.guard.py` |

这篇写完之后新增：**`postgres-mcp` 0.4.0**（PyPI，166,631/周）是最新的 clean 行，也是目前最完整的守卫形态——`--transport streamable-http` 是显式 opt-in，只绑 `127.0.0.1:8000`；外来 `Origin` → `403 Invalid Origin header`，重绑定 `Host` → `421 Invalid Host header`，无 CORS 头，无入站凭据（`initialize` + `tools/list` 9 个工具）；而且 `--streamable-http-host 0.0.0.0` 改绑全网卡后**两项守卫仍然生效**（非回环 IP 带自己的 `Host` → `421`；要加名字只能用 `--allowed-hosts`）。这正是下面六家没有合在一处的那一点：绑宽之后 Host 白名单还开着。证据：`findings/postgres-mcp.transport.txt`、`.guard.py`。反例是官方参考 server：`@modelcontextprotocol/server-everything` 2026.8.31（npm，300,865/周）在显式 `streamableHttp`/`sse` 模式下绑 `*:3001`，`Access-Control-Allow-Origin: *`、无鉴权、任意 `Host`（`findings/server-everything.transport.txt`）。

后来新增：**`obsidian-mcp-server` 3.1.5**（npm，9,289/周）是另一个干净默认：`MCP_TRANSPORT_TYPE=http` 显式开启，探针里只绑 `127.0.0.1:3404`；`MCP_AUTH_MODE` 未设时不要求凭据即可 `initialize` 与 `tools/list`（12 个工具），外来 `Origin` → `403 Invalid origin. DNS rebinding protection.`（只放行回环，`MCP_HTTP_HOST=0.0.0.0` 下仍生效），`MCP_ALLOWED_ORIGINS` 可替换回退白名单。仍缺：不校验 `Host`（无 Origin 的重绑 Host → `200`）、通配 `Access-Control-Allow-Origin: *` 连 403 都带、`MCP_HTTP_HOST=0.0.0.0` 时鉴权关闭只打日志。证据：`findings/obsidian-mcp-server.transport.txt`、`.guard.py`。

后来新增：**`nx-mcp` 0.25.5**（npm，137,472/周）两种传输都是 clean：`--transport http` 显式开启，默认只绑 `127.0.0.1:3405` + `[::1]:3405`，自带中间件只放行回环名的 `Host` 与 `Origin`（重绑定 Host → `403 Invalid Host`，外来 Origin → `403 Invalid Origin`），且完全不发 CORS 头。`--host 0.0.0.0` 会警告无鉴权、去掉 Host 校验并保留只放行回环的 Origin 白名单；`--host <IP>` 时两份白名单为回环加该 IP。证据：`findings/nx-mcp.transport.txt`、`.guard.py`。

后来新增：**`mcp-atlassian` 0.25.0**（PyPI，268,735/周）是「按请求带凭据」的近邻：`--transport streamable-http` 是显式 opt-in，不带 host 就跑 `0.0.0.0:3412` 且没有警告，但 `/mcp` 上任何不带 Atlassian 凭据的请求（POST、GET、OPTIONS）都在传输边界被自己的中间件回 `401` `{"error": "Authentication required: no Atlassian credentials were provided."}`；凭据按请求带（`Authorization: Bearer|Token|Basic`、`X-Atlassian-*-Token`），假 Bearer 能过 `initialize` + `tools/list`（98 个工具），由 Atlassian 在第一次工具调用时校验。Host/Origin：`0.0.0.0` 绑定下不查；`--host 127.0.0.1` 时重绑 Host → `421 Misdirected Request`、外来 Origin → `403 Forbidden Origin`（FastMCP 3.4.17 的 `auto` 守卫）；`ALLOW_GLOBAL_CRED_FALLBACK=true` 会把它切成 `auto` + 本地 Origin 白名单。没有 CORS 头。
后来新增：**`mcp-grafana` 2.10.0**（PyPI，190,978/周；wheel 里是 Go 二进制）是「守卫先行」的近邻：`-transport streamable-http` 显式 opt-in，`-address` 默认 `localhost:8000` 只绑回环（非回环连接被拒）。起作用的是它自带中间件的两个默认值：`-allowed-origins` 为空，任何带 `Origin` 头的请求都拒（`http://evil.example`、`null`、连 `http://localhost:3000` 都是 `403 forbidden: origin not allowed`）；`-allowed-hosts` 默认是 `-address` 的回环变体，重绑定 `Host` → `403 forbidden: host not allowed`。回环且无 token 时 `initialize` + `tools/list` 200（89 个工具，0 空描述；未知工具 → JSON-RPC `-32602`），只打一条 WARN。`-address 0.0.0.0` 绑全网卡但打 ERROR 级 `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a startup error in a future release`，回环专用 Host 白名单把局域网客户端的真实 `Host` 回 403（伪造 `Host: localhost` → 200；任何 Origin → 403）。`-server-auth-token` 后每个 `/mcp` 请求都要求 `Authorization: Bearer`（否则 401 + `WWW-Authenticate: Bearer`；`/healthz` 不带 token 仍 200）。任何模式都没有 CORS 头；`OPTIONS /mcp` → `405 Allow: POST`。
后来新增：**`mcp-clickhouse` 0.10.0**（PyPI，74,870/周）是「不开鉴权就不启动」的近邻：`CLICKHOUSE_MCP_SERVER_TRANSPORT=http` 是显式 opt-in，没设 `CLICKHOUSE_MCP_AUTH_TOKEN`、`FASTMCP_SERVER_AUTH` 或 `CLICKHOUSE_MCP_AUTH_DISABLED=true` 就 exit 1 `ValueError: Authentication is required for HTTP/SSE transports. Configure exactly one of: ...`；绑定默认 `127.0.0.1`，`CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` 没配 `CLICKHOUSE_MCP_ALLOWED_HOSTS` 点名公网 host 就拒绝启动。配了静态 token 后每个 `/mcp` 请求都要 `Authorization: Bearer`（否则 `401` + `WWW-Authenticate: Bearer`；带上可 `initialize` + `tools/list` 3 个工具），自带的 `DNSRebindingProtectionMiddleware` 挂在每个 HTTP/SSE 应用上：重绑定 `Host` → `421 Invalid Host header`，`CLICKHOUSE_MCP_ALLOWED_ORIGINS` 为空（默认）时任何带 `Origin` 的请求 → `403 Invalid Origin header`。没有 CORS 头。证据：`findings/mcp-clickhouse.transport.txt`、`.guard.py`。

后来新增：**`awslabs-aws-api-mcp-server` 1.6.2**（PyPI，98,078/周）是「两层守卫」的近邻：HTTP 是显式 opt-in，不配 `AUTH_TYPE` 拒绝启动（exit 1），默认绑 `127.0.0.1`，`AUTH_TYPE=no-auth` 不带凭据即可 `initialize` + `tools/list`（2 个工具），`AUTH_TYPE=oauth` 对无 token 回 `401` + `WWW-Authenticate: Bearer`、错 token 回 `401 invalid_token`。FastMCP 那层守回环绑定（421 / 403）；包自带的 `HTTPHeaderValidationMiddleware` 在每个绑定上都查，但不匹配时回 HTTP `200` + JSON-RPC `-32602`，且拿去掉端口的头部与原始环境变量字符串比较——带端口的 `ALLOWED_ORIGINS` 条目连自己的 Origin 都拒；`AWS_API_MCP_HOST=0.0.0.0` 时 FastMCP 那层关闭，真实 Host 全拒而伪造 `Host: 0.0.0.0` 能过（awslabs/mcp#5417）。全程无 CORS 头。

后来新增：**`@softeria/ms-365-mcp-server` 0.208.1**（npm，110,250/周）是 OAuth 形态的近邻：`--http` 是显式 opt-in，不带 `Authorization` 头的 `/mcp` 请求一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`，CORS 是固定的 `http://localhost:3000`（从不是 `*`）。它没进这份名单的原因是守卫：`Host` 与 `Origin` 白名单只在 `--http` 写明回环 host 时才挂上（`403 Invalid Host` / `Invalid Origin`，含 `Origin: null`）；文档默认（`--http 3000`，全网卡）两项都不查、也没有警告；bearer 门本身只查有没有——任意非 JWT 字符串都能过 `initialize` 与 `tools/list`（196 个工具），第一次数据调用由 Microsoft Graph 拒绝并包装成 `401` challenge。证据：`findings/ms-365-mcp-server.transport.txt`、`.guard.py`。

## 1. `dbt-mcp` —— 回环 + SDK 守卫

`MCP_TRANSPORT=streamable-http` 是选开的（默认 stdio）。监听 `127.0.0.1:8000`，从非回环网卡请求直接连接被拒。外来 `Origin` → `403 Invalid Origin header`（OPTIONS 预检同样 403），重绑 `Host` → `421 Misdirected Request`，响应不带 `Access-Control-Allow-Origin`。无凭据也能 `initialize` 和 `tools/list`（39 个工具）——边界就是回环绑定。

照抄什么：用 SDK 的 HTTP 传输时别关它的 DNS 重绑保护，host 留在回环。注意 host 和 port 是写死的 FastMCP 默认值（`FASTMCP_HOST` / `FASTMCP_PORT` 不生效），想绑宽只能改代码，不是改环境变量。

## 2. `mongodb-mcp-server` —— 绑定地址就是策略

`--transport http` 选开；监听 `127.0.0.1:3000`。`--httpHost 0.0.0.0` 不带 `--dangerousHostBinding` 会直接 exit 1 并解释风险。它不校验 `Host`/`Origin`（外来 `Origin`、重绑 `Host`、OPTIONS 预检都 200），也不发 CORS 头；无凭据 `initialize` + `tools/list`（27 个工具）。

照抄什么：拒绝启动比一个没人写的检查更便宜。要和请求头守卫（见第 5 条）一起用，因为光有这个开关，绑宽之后门是开的。

## 3. `@azure/mcp` —— 跟着绑定走的鉴权

`server start --transport http` 选开，只听 `127.0.0.1:5000` + `[::1]:5000`。无 token 的 POST → `401` + `WWW-Authenticate: Bearer resource_metadata=...`；假 Bearer 也 `401`；受保护资源元数据文档无 token 时返回 `200`。设 `ASPNETCORE_URLS=http://0.0.0.0:5099` 会把绑定放宽到全部网卡且不拒绝——此时非回环 POST 依然 `401`。唯一的零认证路径是名字写明危险的 `--dangerously-disable-http-incoming-auth`。

照抄什么：把凭据检查放在每一个请求上，而不是放在"是不是远程"的分支里，这样绑宽不会把它关掉。仍然缺的：没有 `Host`/`Origin` 检查，带 `Origin` 的响应上有 `Access-Control-Allow-Origin: *`。

## 4. `@aventurevc/mcp-server` —— 回环上同时有令牌和 Origin 白名单

默认 `127.0.0.1:3333`。无凭据（或只带 `X-API-Key`）→ `401` + `WWW-Authenticate: Bearer`；假 key 过了本地这一关，倒在上游校验（`503`）。外来 `Origin` → `403`（"accepts loopback browser origins only"）；只换外来 `Host` → 在任何 MCP 处理之前就 `401`；不发 CORS 头，`OPTIONS` 返回 `405`。`--host 0.0.0.0` 是有文档的选开参数；server 读完凭据环境变量后会把它自己删掉。

照抄什么：面向浏览器的 `Origin` 白名单能限制哪些本机页面碰得到这个端口。六个里只有它同时做到"回环默认 + 强制凭据 + Origin 白名单"（账本判 `needs_credentials`，因为工具面需要真 key 才探得到）。

## 5. `@trycompai/mcp-server` —— 在 `--host 0.0.0.0` 下还站得住的守卫

`mcp-server serve` 选开（默认子命令是 stdio），监听 `127.0.0.1:2718`。回环绑定下 SDK 的 Host 检查对重绑 `Host` 回 `403 Invalid Host`，外来 `Origin` 在任何绑定下都是 `403 Origin not allowed`；回环浏览器来源（`http://localhost:5173`）会在 `Access-Control-Allow-Origin` 里回显，预检 `204`。`--host 0.0.0.0` 绑全网卡，`Origin` 守卫保留，SDK 的 Host 检查关闭（启动时打警告），此后每个不带 `apikey` 头的 POST → `401 An apikey request header is required`。`--disable-static-auth` 让回环也强制同一个头。CLI 的 `--apikey` 只借给回环客户端；请求头只查"有没有"，假 key 由 CompAi API 在 `tools/call` 时回 `401 Invalid or expired API key`。

照抄什么：`Origin` 白名单写在自己的中间件里，所以它不依赖绑定地址。仍然缺的：请求头只看有没有（值由上游校验），绑到 `0.0.0.0` 后没有 Host 检查。

## 6. `mcp-teams` —— 不是一个 Web 端点的桥

一个 stdio server，同时开一条回环 WebSocket 桥 `ws://127.0.0.1:47393`，启动时打印出来。任何网页 `Origin`（回环与否）在升级时都 `401 Unauthorized`；重绑 `Host` + `Origin` 也是 `401`。只有不带 `Origin` 的本地进程或 `chrome-extension://<id>` 来源能拿到 `101` + challenge nonce，hello 不带配对令牌会被以 `bad token` 关闭。普通 `GET /` → `426 Upgrade Required`；非回环网卡被拒。

照抄什么：浏览器扩展连你的 server，也还是浏览器。把你支持的扩展来源放进白名单，并且要求配对令牌 + HMAC 证明，而不是只靠"端口在回环上"。

## 六个都还得自己补的地方

每一家都有下一任作者该补上的缺口：

- 第 1、2 家在回环上没有入站凭据，第 2 家完全没有 `Host`/`Origin` 检查。
- 第 3 家没有 `Host`/`Origin` 检查，带 `Origin` 的响应上有通配 `Access-Control-Allow-Origin`。
- 第 4 家的 key 由上游校验，本地不校验。
- 第 5 家的 `apikey` 头只查有没有，绑宽后丢掉 Host 检查。
- 第 6 家守的是桥；走 stdio 时什么都不要求。

把上面全盖住的最小组合：默认只绑回环、SDK 的 Host/Origin 守卫开着、没有显式开关就拒绝绑宽、一旦绑宽每个请求都要求真令牌、浏览器 `Origin` 在自己的代码里做白名单。目前最接近这个组合的单台 server 是 `@trycompai/mcp-server`。

## 拿五个请求查一遍自己的 server

把端口指向你的 HTTP 传输，逐条看回答：

1. 从非回环网卡 POST 到 MCP 路径 → 连接被拒，或 `401`。
2. `curl -H "Host: rebind.evil.example:PORT"` → `403` 或 `421`。
3. `curl -H "Origin: http://evil.example"` → `403`；`curl -X OPTIONS -H "Origin: http://evil.example"` → `403` 或不带 `Access-Control-Allow-Origin`。
4. 不带凭据 POST → `401` 且带 `WWW-Authenticate: Bearer ...`（如果你的绑定比回环宽）。
5. 不带凭据 POST，看 `tools/list` 返回什么——那就是一个本机网页能摸到的东西。

数据：`data/transport_surface.json`（用 `python3 transport_surface.py` 重生成）；每台的 transcript 和重放脚本在 `findings/`。延伸阅读：[`zero-auth-is-a-demo.zh-CN.md`](zero-auth-is-a-demo.zh-CN.md)、[`bind-address-is-the-policy.zh-CN.md`](bind-address-is-the-policy.zh-CN.md)。