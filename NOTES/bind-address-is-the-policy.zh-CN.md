# 监听地址就是安全策略

*数据：`data/transport_surface.json`（71 个 server，记录在 `findings/`）；2026-12-25 对
`mcp==2.4.1` 的实测（`uvx duckduckgo-mcp-server`，0.8.0）。账本侧用 `python3 transport_surface.py` 复算。*

在 Python MCP SDK 里，DNS-rebinding 防护**只在 host 为回环地址时**默认打开。同一个 SDK、同一个
函数，换成 `--host 0.0.0.0` 启动，Host/Origin 检查就完全关闭；SDK 维护者已把"改这个默认"的请求
以 not planned 关闭。对一个通过 HTTP 跑的 MCP server 来说，监听地址就是安全决策。

## 1. SDK 到底做了什么（mcp 2.4.1）

- `mcp/server/lowlevel/server.py`，`streamable_http_app(host="127.0.0.1")`：

  ```python
  if transport_security is None and host in ("127.0.0.1", "localhost", "::1"):
      transport_security = TransportSecuritySettings(
          enable_dns_rebinding_protection=True,
          allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*"],
          allowed_origins=["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"],
      )
  ```

  FastMCP 的 `streamable_http_app()` 与 `sse_app()` 在 `mcpserver/server.py` 里是同一段。
- `mcp/server/transport_security.py` 第 87 行：
  `self.settings = settings or TransportSecuritySettings(enable_dns_rebinding_protection=False)`。
  host 不是回环、又没人传 settings，就没有任何检查。（`TransportSecuritySettings` 自己的
  `enable_dns_rebinding_protection` 默认是 `True`，是中间件兜底把它关掉的。）

所以这不是 SDK 的 bug：`modelcontextprotocol/python-sdk#3562` 要求非回环绑定时更安全，被以
not planned 关闭（关闭评论 2026-10-06）。维护者的理由：回环默认受保护、带真实域名的请求会拿
`421`，而 `0.0.0.0` "没有可以拿来建 allowlist 的域名"；文档说传非 localhost 的 `host=` 时要自己传
`transport_security=`。

漏洞在上一层：server 包加了个 `--host` 参数或 README 里的 `0.0.0.0` 配方，把值透传下去但不传
settings。于是"不带参数"看着受保护，实际没有。

## 2. 实测：duckduckgo-mcp-server 0.8.0

2026-12-25，`uvx duckduckgo-mcp-server`（0.8.0，解析到 `mcp==2.4.1`），对 `/mcp` POST `initialize`，
不传任何 transport-security 参数：

| 启动参数 | Host | Origin | 结果 |
|---|---|---|---|
| `--host 127.0.0.1 --port 7071` | `127.0.0.1:7071` | 无 | 200，JSON-RPC initialize |
| `--host 127.0.0.1 --port 7071` | `evil.example:7071` | 无 | **421** Invalid Host header |
| `--host 127.0.0.1 --port 7071` | `127.0.0.1:7071` | `http://evil.example` | **403** Invalid Origin header |
| `--host 127.0.0.1 --port 7071` | `192.168.1.5:7071` | 无 | **421** |
| `--host 0.0.0.0 --port 7072` | `evil.example` | 无 | **200**，initialize 成功 |
| `--host 0.0.0.0 --port 7072` | `evil.example` | `http://evil.example` | **200**，initialize 成功 |
| `--host 0.0.0.0 --port 7072` | 局域网地址 `:7072` | 无 | **200** |

`--host 0.0.0.0` 正是该包自己文档里暴露 HTTP 传输的方式。`_build_transport_security()` 在无参数时返回
`None`，回环自动启用那段根本不触发。代码位置与两张表见
[nickclyde/duckduckgo-mcp-server#89](https://github.com/nickclyde/duckduckgo-mcp-server/issues/89#issuecomment-8057268247)；
原报告看的是 lockfile 里的 `mcp==2.1.1`，那时回环默认也没保护——在 2.4.1 上回环那一半成立，
`0.0.0.0` 这一半不成立。

## 3. `transport_surface` 里 71 个 server 的同一形状

来自 `data/transport_surface.json`（每行都有落盘的记录，不是读 README）：

| 项目 | server 数 | 是哪些 |
|---|---:|---|
| 某种模式下监听所有网卡 | 37 / 71 | 15 个默认如此（`mcp-atlassian` 默认 `--transport streamable-http` 不带 `--host` 就绑 `0.0.0.0:3412`，`@softeria/ms-365-mcp-server` 不带 host 的 `--http` 绑 `*:3000`（`@modelcontextprotocol/server-everything` 自 2.5.1 起默认 `127.0.0.1:3001`，`HOST=0.0.0.0` 才放宽）/`sse` 模式下的 `*:3001`、`mcp-server` `0.0.0.0:4333`、`shadcn-mcp` `*:3176` 与 `@cnbcool/mcp-server` `*:3000`——第二个 bin `cnb-mcp-streamable` 是绑全网卡的 Express 应用）；`@bytebase/dbhub` 与 `@upstash/context7-mcp` 用 `--transport http`，`mcp-server-motherduck` 用 `--host 0.0.0.0` 或环境变量 `MCP_HOST=0.0.0.0`（该绑定上守卫关闭），`netsapiens-mcp` 用 `MCP_TRANSPORT=http` 显式开，`@azure/mcp` 用标准 Kestrel 环境变量 `ASPNETCORE_URLS` 覆盖掉回环默认值，`@trycompai/mcp-server` 用 `--host 0.0.0.0`（此时强制要求 `apikey` 请求头，并保留 Origin 白名单）、`postgres-mcp` 用 `--streamable-http-host 0.0.0.0`（Host 与 Origin 白名单都保留），`kubernetes-mcp-server` 用 TOML 里的 `port`（默认 `bind_address` 就是 `0.0.0.0`；写 `bind_address = "127.0.0.1"` 就只绑回环）、`freee-mcp` 的远程 bin `freee-remote-mcp` 用 `PORT`（没有 host 变量，要求 bearer JWT）、`@scavio/mcp-server` 用 `TRANSPORT=http`（Hono `serve({port})` 不指定 host，绑 `*:3000`），`obsidian-mcp-server` 经 `MCP_HTTP_HOST=0.0.0.0`（默认回环 `127.0.0.1`；鉴权仍关闭，Origin 守卫仍生效），`nx-mcp` 经 `--host 0.0.0.0`（默认回环 `127.0.0.1` + `[::1]`；无鉴权，Host 校验被去掉，Origin 守卫仍只放行回环），`mcp-grafana` 经 `-address 0.0.0.0`（默认回环 `localhost:8000`；自带的白名单仍是只放行回环，局域网 IP 的真实 `Host` → 403，除非 `-allowed-hosts` 点名；任何 `Origin` → 403），`mcp-clickhouse` 经 `CLICKHOUSE_MCP_BIND_HOST=0.0.0.0`（默认回环 `127.0.0.1`；没配 `CLICKHOUSE_MCP_ALLOWED_HOSTS` 点名公网 host 就拒绝启动，守卫照旧生效；`@zereight/mcp-gitlab` 经 `HOST=0.0.0.0`（默认回环 `127.0.0.1`；不在白名单的 `Host` 一律 403，直到 `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL` 点名；Origin 守卫照旧生效），`@supabase/mcp-server-supabase` 经 `--bind-address 0.0.0.0`（默认回环 `127.0.0.1`；不配 `--http-token` 拒绝启动，局域网 IP 的真实 `Host` 要 `--allowed-host <ip>` 点名才放行——只比主机名），`awslabs-aws-api-mcp-server` 经 `AWS_API_MCP_HOST=0.0.0.0`（默认回环，启动无警告；默认 `ALLOWED_HOSTS` 就是 `0.0.0.0` 本身，这个绑定上只剩它自带的中间件在查）），`workspace-mcp` 2.11.2 经 `WORKSPACE_MCP_HOST=0.0.0.0`（无鉴权旧 HTTP 通道默认回环 `127.0.0.1`；这个绑定上 Origin 守卫仍在，外来/null/局域网 IP 的 Origin 一律 403，Host 校验默认关，除非用 `WORKSPACE_MCP_ALLOWED_HOSTS` 点名；OAuth 2.1 模式默认绑所有网卡但每个请求都要 Bearer 401） |
| 设了 `PORT` 就切到 `0.0.0.0` | 另 1 个 | `@letoribo/mcp-graphql-enhanced`（默认 `127.0.0.1`） |
| 在这些绑定上自己做了 Host/Origin 白名单 | 37 个里只有 16 个 | `agentation-mcp`（非回环→403）、`@llmindset/hf-mcp-server`（Host 白名单→403）、`@bytebase/dbhub`（外来 Host/Origin→403）、`@trycompai/mcp-server`（任何绑定下外来 Origin→403；`0.0.0.0` 绑定上还要求 `apikey` 头）、`postgres-mcp`（外来 Origin→403，重绑定 Host→421，`0.0.0.0` 下两者仍然生效；不加 `--allowed-hosts` 时只认回环名）、`obsidian-mcp-server`（只放行回环 Origin，可用 `MCP_ALLOWED_ORIGINS` 配置，绑 `MCP_HTTP_HOST=0.0.0.0` 后仍生效；不校验 `Host`），`nx-mcp`（默认绑定上回环 `Host` + `Origin` 白名单；`--host 0.0.0.0` 后去掉 `Host` 校验、只保留回环 `Origin` 白名单；`--host <IP>` 时两份都变成回环加该 IP）；`@softeria/ms-365-mcp-server` 不计入：它的 Host + Origin 白名单只在 `--http` 写明回环 host 时挂上，文档默认的全网卡绑定没有；`mcp-grafana` 计入（自带 Host 白名单 = `-address` 的回环变体、Origin 白名单默认为空，在 `-address 0.0.0.0` 上两项照样生效：局域网真实 `Host` → 403、任何 `Origin` → 403；`-allowed-hosts` 可点名放行；`-server-auth-token` 再加一道必带的 bearer）；`mcp-clickhouse` 计入（自带 Host/Origin 中间件，默认就开：`421 Invalid Host header` / `403 Invalid Origin header`；`CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` 时只有配了 `CLICKHOUSE_MCP_ALLOWED_HOSTS` 才启动，Host 不在表里 → 421，Origin 白名单默认为空 → 任何 Origin → 403，表项按完整 host:port 匹配）；`awslabs-aws-api-mcp-server` 计入（每个绑定都跑自带的 Host/Origin 中间件，不匹配回 HTTP 200 + -32602；带端口的条目匹配不上、裸主机名才行——awslabs/mcp#5417；`0.0.0.0` 下默认列表 `0.0.0.0` 拒真实局域网 Host，却放行伪造的 `Host: 0.0.0.0`）；`mcp-atlassian` 也不计入：不带 host 的 `--transport streamable-http` 绑全网卡且无守卫（FastMCP 的 `auto` 守卫只在回环绑定或设了 `ALLOW_GLOBAL_CRED_FALLBACK` 时才开） `comfyui-mcp` 1.3.0（npm，69,312/周）：`--host 0.0.0.0` 不带 token 直接拒绝启动（exit 1）；带 token 时每个请求都要 Bearer / X-API-Key（否则 `401`），Origin/Host 校验按设计关闭；显式 `--allow-unauthenticated-non-loopback` 只打 WARN、不查 Host，任何 Origin 仍 403；`@zereight/mcp-gitlab` 3.5.3：Host 白名单 = 回环 + `MCP_ALLOWED_HOSTS` + `MCP_SERVER_URL`，Origin 白名单 = 回环 origin + `MCP_ALLOWED_ORIGINS`，绑 `HOST=0.0.0.0` 时两者照旧生效；`@supabase/mcp-server-supabase` 0.23.0：Host 白名单 = `localhost` / `127.0.0.1` / `[::1]` + `--allowed-host` 点名的名字（只比主机名），绑 `--bind-address 0.0.0.0` 时照旧生效；不查 Origin，0 个 CORS 头；`workspace-mcp` 2.11.2（自带 Origin 中间件在每个绑定上把外来/null/局域网 IP 来源与外来预检回 403 `Origin not allowed`；回环默认绑定上 FastMCP 的 HostOriginGuardMiddleware 对重绑定 Host 再回 421；`WORKSPACE_MCP_HOST=0.0.0.0` 时 Host 校验默认关，除非 `WORKSPACE_MCP_ALLOWED_HOSTS` 点名，其余 → 403 `Host not allowed`，通配符启动即被拒；OAuth 2.1 显式 opt-in（`MCP_ENABLE_OAUTH21=true` + `GOOGLE_OAUTH_CLIENT_ID`，缺则 exit 1）绑所有网卡，无有效 bearer 一律 `401` + `WWW-Authenticate: Bearer`） |
| 全网卡且无防护记录 | 19 个 | `@modelcontextprotocol/server-pdf`、`@cnbcool/mcp-server`（第二个 bin `cnb-mcp-streamable`）、`nextcloud-mcp-server`（metrics 端口）、`threejs-devtools-mcp`、`infy-mcp-playwright`、`mcp-server` → 账本 **finding**；`mcp-proxy`（npm）、`supergateway` → `by_design` 网关；`shadcn-mcp` → `timeout`（端口对 JSON-RPC 一律 404）；`mcp-server-motherduck` → `clean`（默认回环有守卫；显式 `--host 0.0.0.0` / `MCP_HOST=0.0.0.0` 时绑全网卡，无守卫、无鉴权、无警告）、`@upstash/context7-mcp` → `clean`（要求带凭据头，只查有没有，`ACAO: *`）、`netsapiens-mcp` → `needs_credentials`（每个 `/mcp` 调用都校验真 token，`ACAO: *`）、`@azure/mcp` → `clean`（默认只绑回环；`ASPNETCORE_URLS` 放大到全网卡后每个请求仍要求真 Entra bearer token → `401`，`ACAO: *`）；`@modelcontextprotocol/server-everything` → 账本 `clean`，测试 server 属 by_design（显式 `streamableHttp`/`sse` 模式绑 `*:3001`，`ACAO: *`、无鉴权、任意 Host）；`kubernetes-mcp-server` → `needs_credentials`（TOML 里设 `port` 才开，默认 `0.0.0.0`、无鉴权、只在回环 accept 上查 Host，启动打 WARN）；`freee-mcp` → `needs_credentials`（部署 bin，用 `PORT` 绑全网卡，每个 `/mcp` 请求都要求 HS256 bearer JWT，这层之下不需要 Host/Origin 守卫）、`@softeria/ms-365-mcp-server` → `clean`（`/mcp` 要求 Authorization bearer 头；Host/Origin 守卫只在显式回环 `--http` host 下生效；CORS 是固定的 `http://localhost:3000`，不是 `*`）、`mcp-atlassian` → `clean`（`/mcp` 要求按请求带 Atlassian 凭据，不带就 401；无 CORS 头；Host/Origin 守卫只在回环绑定下生效）、`opensearch-mcp-server-py` → **finding (low)**（需显式开启的 `--transport stream` 默认 127.0.0.1，但两种绑定都没有 Host/Origin 守卫，`--host 0.0.0.0` 启动无告警；opensearch-project/opensearch-mcp-server-py#384） |
| 在我们跑的模式里要求入站凭据 | 18 / 71 | `firecrawl-mcp`、`@launchdarkly/mcp-server`、`@aventurevc/mcp-server`、`mcp-teams`（旁开的回环 WebSocket 桥要配对 token，stdio 侧不要求）、`@upstash/context7-mcp`（只查有没有的 Bearer / `X-API-Key`）、`netsapiens-mcp`（每个 `/mcp` 调用校验真 token）、`@azure/mcp`（每个请求校验真 bearer token；`--dangerously-disable-http-incoming-auth` 可关）、`freee-mcp` 的远程 bin（每个请求校验真 HS256 bearer token）、`@scavio/mcp-server`（只查有没有的 `x-api-key` / `Authorization: Bearer` / `?api_key=` 查询串）（其余 34 个不要求；最后一个端口 `shadcn-mcp` 从未回应 MCP 请求）、`@softeria/ms-365-mcp-server`（`/mcp` 只查有没有 Bearer：任意非 JWT 字符串能过 `initialize`/`tools/list`，第一次数据调用被 Microsoft Graph 拒绝并包装成 401 challenge）、`mcp-atlassian`（每个 `/mcp` 请求都要求按请求带 Atlassian 凭据 → 传输边界 401；假 Bearer 能过 `initialize` + `tools/list`，由 Atlassian 在第一次工具调用时校验；`ALLOW_GLOBAL_CRED_FALLBACK=true` 可关），`mcp-clickhouse`（没有鉴权模式就起不来 HTTP；配了 `CLICKHOUSE_MCP_AUTH_TOKEN` 后每个 `/mcp` 请求都要 `Authorization: Bearer`，否则 `401` + `WWW-Authenticate: Bearer`），`@zereight/mcp-gitlab` 3.5.3（每个 `/mcp` 请求都要静态 bearer，否则 `401`；带服务端 PAT 却不配 `STREAMABLE_HTTP_AUTH_TOKEN` 拒绝启动；`REMOTE_AUTHORIZATION=true` 要按请求带 `Private-Token`/`JOB-TOKEN`/`Authorization`，不带或被拒都是 `401`），`@supabase/mcp-server-supabase` 0.23.0（每个路径的每个请求都要 `Authorization: Bearer`，否则 `401`；绑非回环 `--bind-address` 不配 `--http-token` 直接拒绝启动，而 `--http-token` 本身又要服务端 PAT；不带 `--http-token` 时 bearer 就是调用者透传的 PAT），`@drawio/mcp` 1.15.4（显式开启的回环 live-editor 桥每个 API 调用都要当次启动新生成的 `?token=`，没有就 `403`；stdio 的 MCP 侧不要求） |

两行数据把开关演示在同一个包里：

- `@letoribo/mcp-graphql-enhanced`：默认 `127.0.0.1` 时外来 Host/Origin → 403；设了 `PORT` 就绑
  `0.0.0.0`，防护不再生效（启动时有警告）。
- `@playwright/mcp`、`firecrawl-mcp`、`@launchdarkly/mcp-server`：默认回环；外来 Host → 403
  （playwright）、白名单环境变量 `FIRECRAWL_MCP_ALLOWED_HOSTS`（firecrawl）、非回环 SSE 必须
  `--auth-token`（launchdarkly）。`larksuiteoapi/lark-mcp` 只绑回环却仍接受外来 Host/Origin
  （它不是 Python SDK 的 server）。
- `dbt-mcp` 2.10.4（PyPI，21,215/周）：显式 `MCP_TRANSPORT=streamable-http` 只绑
  `127.0.0.1:8000`（非回环：连接被拒），SDK 的 DNS 重绑定防护开着：外来 `Origin` → 403，
  重绑定 `Host` → 421，无 CORS 头，无入站鉴权。
- `mongodb-mcp-server` 3.6.0（npm，457,477/周）：显式 `--transport http` 只绑 `127.0.0.1:3000`（非回环：连接被拒），`--httpHost 0.0.0.0` 未加 `--dangerousHostBinding` 直接拒绝启动（exit 1）；
  没有 Host/Origin 校验（外来 `Origin` 与重绑定 `Host` 均 `200`）、无 CORS 头、无入站鉴权（`tools/list` 27 个工具）。
- `@azure/mcp` 4.0.0-beta.14（npm，185,061/周）：显式 `server start --transport http` 只绑 `127.0.0.1:5000` + `[::1]:5000`，不带 Microsoft Entra token 的请求一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`（假 Bearer → `401`；不校验 Host/Origin，带 `Origin` 的响应有 `Access-Control-Allow-Origin: *`）；标准 Kestrel 环境变量 `ASPNETCORE_URLS=http://0.0.0.0:5099` 能覆盖回环绑定且不做拒绝，非回环调用仍然 `401`；`--dangerously-disable-http-incoming-auth` 才关掉鉴权（随后 `initialize` `200`、`tools/list` 70 个工具）。
- `@cnbcool/mcp-server` 0.6.7（npm，463,516/周）：README 写的 `cnb-mcp-stdio` 是 stdio；第二个 bin `cnb-mcp-streamable` 调 `app.listen(3000)` 不写 host → `*:3000`，无入站凭据（initialize + 40 个工具）、无 Host/Origin 校验、无 CORS 头（`APP_PORT` 只改端口）。若环境里设了 `API_TOKEN`（README 的 stdio 配置），不带 `Authorization` 头的请求就会用这个 token 转发上游——绑定地址又一次成了全部策略。
- `@trycompai/mcp-server` 0.7.25（npm，625/周）：显式 `mcp-server serve` 只监听 `127.0.0.1:2718`（非回环：连接被拒），SDK 的 Host 校验开着（重绑定 `Host` → `403 Invalid Host`），Origin 白名单只允许回环（外来 `Origin` → `403 Origin not allowed`，回环 `Origin` 会回显到 `Access-Control-Allow-Origin`）；`--host 0.0.0.0` 绑所有网卡，保留 Origin 白名单，开启强制 `apikey` 请求头（不带 → `401`），并关掉 SDK Host 校验（启动时打印警告）；CLI 的 `--apikey` 只借给回环客户端。
- `postgres-mcp` 0.4.0（PyPI，166,631/周）：显式 `--transport streamable-http` 只绑 `127.0.0.1:8000`（非回环：连接被拒），并显式开着 SDK 的 DNS 重绑定守卫：外来 `Origin` → `403 Invalid Origin header`，重绑定 `Host` → `421 Invalid Host header`，无 CORS 头，无入站鉴权（`initialize` + `tools/list` 9 个工具）。与裸 SDK 默认不同的是 `--streamable-http-host 0.0.0.0` 绑全网卡后两项检查仍开着——非回环 IP 带自己的 `Host` → `421`，回环名任意端口 → `200`；加名字要用 `--allowed-hosts`。

- `@modelcontextprotocol/server-everything` 2026.8.31（npm，300,865/周）曾属于「默认绑全网卡」那一类：显式 `streamableHttp` 与 `sse` 子命令调用 `app.listen(PORT)` 不传 host → `*:3001`；无入站凭据，每个响应带 `Access-Control-Allow-Origin: *`，外来 `Origin` 与重绑定 `Host` 一律 `200`。**2.5.1（2026-12-25）已修**：默认绑 `127.0.0.1:3001`（`HOST` 环境变量放宽），SDK 的 `localhostOriginValidation()` 在外来或 `null` `Origin` 时对 `/mcp`、`/sse`、预检回 `403`（`Host` 仍不查），CORS 不再发 `*`，可选 `MCP_AUTH_TOKENS` 让每个 `/mcp` 请求带 bearer。

## 4. 如果你要发布 HTTP 传输

1. 默认 `127.0.0.1`，不要把 `0.0.0.0` 的命令当快速开始贴出来。
2. 接受 `--host` 的话，值不是回环时显式构造 `TransportSecuritySettings`，或者没有
   `--allowed-hosts` 就拒绝启动。别把"没传参数"当成"SDK 默认会保护我"。
3. 启动日志里打出绑定地址和 Host/Origin 防护开没开。
4. 前面有检查 `Host` 的代理，就显式关掉检查并写清楚。