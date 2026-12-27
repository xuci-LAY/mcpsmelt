# 无鉴权是演示，不是默认

2026-12-20，同一天里两个项目提了同一种文档需求：

- `pydantic/pydantic-ai#18856` — “docs(mcp): add public zero-auth Streamable HTTP server example in MCP Client / Capability docs”
- `openclaw/openclaw#228854` — “[Feature]: Add live zero-auth Remote MCP example to docs/tools/mcp.md”

这两个要求都合理：读者想在文档里看到最小的、能跑起来的 streamable HTTP server。风险在于读者抄走的是什么。无鉴权示例绑在回环地址上并设了防护时没问题；一旦被当成部署配方粘贴，它就和账本里记为 finding 的那些 server 长得一模一样。

## 开出端口的 42 个 server 是什么样

`data/transport_surface.json` 为账本里每个在探测中开出端口的 server 记一行，含监听地址、入站鉴权、Host/Origin 防护与 CORS。按该文件计数：

| 属性 | server 数 |
|---|---|
| 不要求入站凭据 | 30 / 42（有一个端口从未回应 MCP） |
| 设有 Host/Origin 防护 | 17 / 42（其中一个拒了 Origin 后直接崩溃；`kubernetes-mcp-server` 只在回环 accept 上查 Host，非回环不查，故不计入；`backlog-mcp-server` 在默认回环绑定上两项都查，但 `--http-host 0.0.0.0` 且不配白名单时两项都丢；`google-mcp-suite` 在回环 `google-mcp-host` 绑定上两项都查，带 token 绑 `0.0.0.0` 后只保留 Origin 检查；`nx-mcp` 0.25.5 在默认回环绑定上两项都查，`--host 0.0.0.0` 后保留 Origin、去掉 Host；`@softeria/ms-365-mcp-server` 0.208.1 只在 `--http` 写明回环 host 时两项都查，文档默认的全网卡绑定两项都不查，故不计入；`mcp-atlassian` 0.25.0 只在回环绑定或设了 ALLOW_GLOBAL_CRED_FALLBACK 时才挂 FastMCP 守卫，默认全网卡绑定不查，故不计入） |
| 无防护或未记录 | 25 / 42 |

四行数据能看出无鉴权示例在真实世界里会变成什么——三个失败的，一个值得抄的：

- `@modelcontextprotocol/server-pdf` 2.2.0：默认 `0.0.0.0:3001`，`Access-Control-Allow-Origin: *`，无鉴权的 `initialize` 返回 200。npm 周下载量 2,703,943。issue：`modelcontextprotocol/ext-apps#912`。
- `@larksuiteoapi/lark-mcp`：绑在 `127.0.0.1`，但外来 `Host` + `Origin` 仍返回 200 与 19 个工具。issue：`larksuite/lark-openapi-mcp#115`。
- `@letoribo/mcp-graphql-enhanced`：在 `127.0.0.1` 上外来 `Host` 或 `Origin` 返回 403；一旦用 `PORT` 把监听改成 `0.0.0.0`，防护就没了（启动时有警告）。
- `@aventurevc/mcp-server` 0.8.690（值得抄的那个）：默认 `127.0.0.1:3333`，无 API key → `401` 且带 `WWW-Authenticate: Bearer`，外来 `Origin` → `403`（`A self-hosted MCP transport accepts loopback browser origins only.`），响应无 `Access-Control-Allow-Origin`，`--host 0.0.0.0` 是显式 opt-in 参数。
- `mcp-teams` 0.4.0（第二个值得抄的）：stdio server 旁开一个回环 WebSocket 桥 `ws://127.0.0.1:47393`（启动时自己打印出来）；任何 web `Origin`（回环也好、外网也好）→ `401 Unauthorized`，只有不带 Origin 的本地进程或 `chrome-extension://<id>` 来源能拿到 `101` + challenge，不带配对 token 的 hello 被以 `bad token` 关闭，普通 `GET /` → `426`，非回环网卡拒连；仓库的 `dist/bridge.js` 还带 HMAC 配对证明。
- `tiny-http-mcp-server` 0.1.142（clean；之前报过的安装缺陷 `poe-code#805` 已被上游修掉）：只绑 `127.0.0.1:3000/mcp`，无入站凭据，普通请求没有 CORS 头；外来 `Host` → `403 host_not_allowed`，**任何**不在白名单里的 `Origin`（连 `http://localhost:8080` 也算）→ `403 origin_not_allowed`，预检 → `403`。不过外来 `Host` + `Origin` 的 403 响应里仍会回显调用方的 `Origin` 到 `Access-Control-Allow-Origin`，所以它是护栏样例，不是标准答案。
- `@upstash/context7-mcp` 4.9.20（只查有没有，不等于设了边界）：显式 `--transport http`（默认 stdio）时绑所有网卡（`app.listen(port)` 不写 host），包括 `401` 在内的每个响应都带 `Access-Control-Allow-Origin: *`，从不校验 `Host` 与 `Origin`；凭据门只要求某个非空 Bearer / `X-API-Key` 字符串存在，所以任何网页都能跨源拿到 `initialize` 与 `tools/list`（2 个工具；预检 → `200`，允许 `Authorization`）。真正取数据时 key 要由 Context7 API 校验（`ctx7sk…`），否则工具报错，所以不算 finding，只是一个弱默认。它还会在 `127.0.0.1:9464` 开 Prometheus metrics。
- `dbt-mcp` 2.10.4（第三个值得抄的，PyPI，21,215/周）：`MCP_TRANSPORT=streamable-http` 是显式 opt-in（默认 stdio），只绑回环 `127.0.0.1:8000`——非回环地址直接连接被拒；默认开启 Python SDK 的 DNS 重绑定防护：外来 `Origin` → `403 Invalid Origin header`（预检同样 403），重绑定 `Host` → `421 Misdirected Request`，不返回 `Access-Control-Allow-Origin`。端点本身没有入站鉴权（无凭据即可 `initialize` 和 `tools/list`（39 个工具）），边界就是回环绑定。注意 host/port 是写死的 FastMCP 默认值，`FASTMCP_HOST` / `FASTMCP_PORT` 不生效。
- `mongodb-mcp-server` 3.6.0（clean；npm 457,477/周——边界就是绑定地址）：`--transport http` 是显式 opt-in（默认 stdio），只绑 `127.0.0.1:3000`；`--httpHost 0.0.0.0` 不加 `--dangerousHostBinding` 就**拒绝启动**（exit 1，并说明风险）。它不校验 `Host`/`Origin`（外来 `Origin`、重绑定 `Host`、OPTIONS 预检均 `200`），也不发 `Access-Control-Allow-Origin`；无凭据即可 `initialize` 和 `tools/list`（27 个工具），可选 `--httpHeaders` 加自定义请求头校验。值得抄的是拒绝启动，头部守卫还得自己加。
- `@azure/mcp` 4.0.0-beta.14（第五个值得抄的，npm 185,061/周——默认就要鉴权）：`server start --transport http` 是显式 opt-in（默认 stdio），只听 `127.0.0.1:5000` + `[::1]:5000`。不带 Microsoft Entra bearer token 的请求一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`，假 Bearer 同样 `401`；OAuth 受保护资源元数据文档免 token 返回 `200`。它不校验 `Host`/`Origin`（`401` 来自 token 检查，并在 `resource_metadata` 里回显调用方的 Host），带 `Origin` 的响应发 `Access-Control-Allow-Origin: *`。标准 Kestrel 环境变量 `ASPNETCORE_URLS=http://0.0.0.0:5099` 能把它改绑到全网卡且不做拒绝，非回环调用依然 `401`；想要无鉴权 HTTP 端点只有名字就写明危险的 `--dangerously-disable-http-incoming-auth` 一个开关（随后 `initialize` `200`、`tools/list` 70 个工具）。
- `@cnbcool/mcp-server` 0.6.7（第六种失败形态；npm 463,516/周）：README 写的 bin 是 stdio，但包里还有第二个 bin `cnb-mcp-streamable`——Express 应用，绑 `*:3000`（全网卡），入站什么都不查：`initialize` → 200、`tools/list` → 40 个工具，外来 `Origin` 与重绑定 `Host` 都是 200，无 CORS 头；`tools/call` 转发到 CNB API，不带 token 时上游 401。若环境里设了 `API_TOKEN`（README 的 stdio 配置要求设的变量），任何不带 `Authorization` 头的请求都会用这个 token 转发上游（本地抓包监听已实测）。上游在 cnb.cool，不在 GitHub；尚未报告。
- `@trycompai/mcp-server` 0.7.25（目前守卫最完整的形态——和 azure 的默认鉴权合起来看；npm 625/周）：`mcp-server serve` 是显式 opt-in（默认子命令 `start` 是 stdio），只监听 `127.0.0.1:2718`——非回环连接被拒。回环上 SDK 的 Host 校验对重绑定 `Host` 回 `403 Invalid Host`，任何绑定下外来 `Origin` 都回 `403 Origin not allowed`；回环浏览器来源（`http://localhost:5173`）会被回显到 `Access-Control-Allow-Origin`，预检 → `204`。`--host 0.0.0.0` 绑所有网卡，此后不带 `apikey` 头的 POST 一律 `401 An apikey request header is required`（Origin 守卫仍在；SDK Host 校验关闭，启动时打印警告）；回环上加 `--disable-static-auth` 也会强制要求该头。CLI 的 `--apikey` 只借给回环客户端，请求头只查有没有（任意非空值都能过 `initialize`），key 由 CompAi API 校验——假 key 在 `tools/call` 时返回 `401 Invalid or expired API key`。
- `postgres-mcp` 0.4.0（目前最完整的守卫形态；PyPI，166,631/周）：`--transport streamable-http` 是显式 opt-in（默认 stdio），只绑 `127.0.0.1:8000`——非回环请求连接被拒；先重试连库约 31 秒，然后无凭据即可 `initialize` 与 `tools/list`（9 个工具；没有真 Postgres 时数据类工具返回 `isError` 连接失败）。外来 `Origin` → `403 Invalid Origin header`（预检同样 403），重绑定 `Host` → `421 Invalid Host header`，不带 `Access-Control-Allow-Origin`。与 SDK 默认几行的区别是：`--streamable-http-host 0.0.0.0` 把绑定放宽到全网卡后**两项守卫都还在**——非回环 IP 带自己的 `Host` 仍 `421`，回环名任意端口 `200`；要加主机名只能用 `--allowed-hosts`。

- `@modelcontextprotocol/server-everything` 2026.8.31（官方参考 server；npm，300,865/周）是反例：默认 stdio，但显式的 `streamableHttp` 与 `sse` 子命令绑 `*:3001`（`app.listen(PORT)` 不传 host），无入站凭据即可应答，每个响应都带 `Access-Control-Allow-Origin: *`，外来 `Origin`、重绑定 `Host`、非回环 IP 一律 `200`。它是测试 server，源码自己写着 `use "*" with caution in production`——这正是本文说的照抄风险。

- `obsidian-mcp-server` 3.1.5（npm，9,289/周；框架给出的干净默认）：`MCP_TRANSPORT_TYPE=http` 是显式开启，探针里只绑 `127.0.0.1:3404`（非回环 → 连接被拒）；`MCP_AUTH_MODE` 未设时不要求凭据即可 `initialize` 与 `tools/list`（12 个工具），而外来 `Origin` → `403 Invalid origin. DNS rebinding protection.`（回环 Origin 放行，`MCP_HTTP_HOST=0.0.0.0` 下仍生效）。仍缺的：不校验 `Host`（重绑 Host → `200`）、默认 `Access-Control-Allow-Origin: *` 连 403 都带、显式 `MCP_HTTP_HOST=0.0.0.0` 时鉴权关闭只打日志。

- `@softeria/ms-365-mcp-server` 0.208.1（npm，110,250/周；账本里 stdio 判词 clean）：`--http` 是显式 opt-in，参数的文档默认值是端口 3000 上所有网卡——不带 host 的写法绑 `*:3000`，日志打 `Server listening on all interfaces`，没有警告。它算是 OAuth 形态里做得比较对的：不带 `Authorization` 头的 `/mcp` 请求一律 `401` + `WWW-Authenticate: Bearer resource_metadata=...`，OAuth 发现文档在 `/.well-known/*`，CORS 是固定的 `http://localhost:3000`（从不是 `*`）。两个坑：bearer 门只查有没有（任意非 JWT 字符串都能过 `initialize` 与 `tools/list`；Microsoft Graph 拒绝第一次数据调用后，server 把它包装成 `401` challenge）；`Host` + `Origin` 白名单只在 `--http` 写明回环 host 时挂上——默认全网卡绑定两项都不查（外来 `Origin` 配任意 bearer → `200`，重绑 `Host` 访问 `/health` → `200`）。因为 `/mcp` 仍然要求 bearer 头，这不构成 finding；它适合作为「不能只绑回环时」的参照：有意绑全网卡的 OAuth server 也应保留 Host/Origin 守卫，而这家只在回环时才保留。
- `mcp-atlassian` 0.25.0（PyPI，268,735/周；账本里 stdio 判词 clean；「按请求带凭据」形态）：`--transport streamable-http` 是显式 opt-in，CLI 的 `--host` 默认就是 `0.0.0.0`（端口默认 8000），不带 host 跑起来就绑 `0.0.0.0:3412` 且没有警告——但 `/mcp` 上任何不带 Atlassian 凭据的请求都在传输边界被回 `401` `{"error": "Authentication required: no Atlassian credentials were provided."}`（POST、GET、OPTIONS 都一样），只有显式设了 `ALLOW_GLOBAL_CRED_FALLBACK=true` 才会回退到运维的环境变量凭据。凭据按请求带（`Authorization: Bearer|Token|Basic`、`X-Atlassian-*-Token`/`-Url`、`X-Atlassian-Cloud-Id`）：`Bearer dummy` 能过 `initialize` 与 `tools/list`（98 个工具，0 条空描述），token 由 Atlassian 在第一次工具调用时校验。`0.0.0.0` 绑定下 `Host` 与 `Origin` 都不查（FastMCP 3.4.17 默认只对回环绑定开守卫）；`--host 127.0.0.1 --port 3413` 时重绑 Host → `421 Misdirected Request`、外来 Origin → `403 Forbidden Origin`；设了 `ALLOW_GLOBAL_CRED_FALLBACK=true` 后守卫变成 `auto` + 本地 Origin 白名单（Origin 为 evil/null → `403`，`http://localhost:3000` → `200`，同源 IP → `403`）。任何模式都没有 `Access-Control-*` 头。判 clean：默认绑定下 401 那道门成立。
- `mcp-grafana` 2.10.0（PyPI，190,978/周；wheel 里是 Go 二进制；账本 stdio 判 clean；「守卫先行」形态）：`-transport streamable-http` 显式 opt-in，`-address` 默认 `localhost:8000` 只绑回环（非回环连接被拒）；自带中间件默认只放行 `-address` 的回环 Host（重绑定 `Host` → `403 forbidden: host not allowed`），Origin 白名单默认为空（任何 `Origin`，连 `http://localhost:3000` 和 `null` 都是 `403 forbidden: origin not allowed`）；回环且无 token 时 `initialize` 与 `tools/list` 200（89 个工具，0 空描述），只打一条 WARN；`-address 0.0.0.0:3416` 绑全网卡但打 ERROR 级 `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a startup error in a future release`，回环专用 Host 白名单仍把局域网真实 `Host` 回 403（伪造 `Host: localhost:3416` → 200；任何 Origin → 403）；`-server-auth-token` 后每个 `/mcp` 请求都要求 `Authorization: Bearer`（缺失/错误 → 401 + `WWW-Authenticate: Bearer`）；任何模式都没有 CORS 头，`OPTIONS /mcp` → 405 `Allow: POST`。


## 如果你要写那个示例

不改变示例能说明的问题，但让它安全：

1. 片段里绑 `127.0.0.1`，不要写 `0.0.0.0`。
2. 打开 SDK 的 DNS 重绑定防护，并显式给允许的 hosts 与 origins 列表（Python SDK 里是 `TransportSecuritySettings`，经 transport security 设置传入；代码路径见 `NOTES/bind-address-is-the-policy.md`）。
3. 如果确实需要绑非回环地址，先要求入站 bearer token —— 42 个里只有 11 个这么做（把 `mcp-teams` 的桥 token 也算上）：`firecrawl-mcp` 与 `@launchdarkly/mcp-server` 在账本里是 `clean`，`@aventurevc/mcp-server` 还对外来 `Origin` 回 403，`@upstash/context7-mcp` 要求带凭据头（只查有没有），但仍然绑所有网卡并带 `Access-Control-Allow-Origin: *`，`netsapiens-mcp` 则在其显式 `MCP_TRANSPORT=http` 模式下对每个 `/mcp` 调用校验真 token，同时绑 `0.0.0.0` 并带通配 CORS，`@azure/mcp` 默认在 `127.0.0.1:5000` 上就要求真 Entra bearer token，`ASPNETCORE_URLS` 放大绑定后依然如此，`freee-mcp` 0.43.0 的部署 bin `freee-remote-mcp` 用 `PORT` 绑所有网卡但每个 `/mcp` 请求都要求 HS256 bearer JWT（`alg=none`/RS256 的 token 回 `500` 而不是 `401`——freee/freee-mcp#559）。
4. 如果就是要做**远程**的、无鉴权的在线示例，请标明：拿到 URL 的任何人都能调用每个工具，仅供阅读，不要照此部署。

同一条规则也适用于把 `--host 0.0.0.0` 写成“让另一台机器连上来的便捷方式”的 README：这个参数改的是策略，不是网络细节。

数据：`data/transport_surface.json`（用 `python3 transport_surface.py` 可重算）；逐项证据路径见各行与 `NOTES/bind-address-is-the-policy.md`。
