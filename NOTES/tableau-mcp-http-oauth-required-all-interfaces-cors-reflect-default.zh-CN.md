# `@tableau/mcp-server` 8.2.4：Tableau 官方 MCP server 默认 stdio，HTTP 传输强制要求 OAuth，绑全网卡、默认 CORS 反射任意 Origin、不校验 Host；非 OAuth HTTP 只能靠显式的 DANGEROUSLY_DISABLE_OAUTH 开关并伴随醒目警告启动（8,401/周）

**结论。** `@tableau/mcp-server` 8.2.4 是 Tableau 官方 MCP server（npm；Apache-2.0；2025-09-16 起 61 个版本，8.2.4 于 2026-12-10 发布；18 个文件，解包 17,448,120 B，tarball sha256 `c141893f…`；bin `tableau-mcp-server` → `build/index.js`，node >= 22.7.5；仓库 tableau/tableau-mcp，393 star；SECURITY.md → https://www.sfdc.co/SubmitVuln）。传输默认 stdio，缺少 `SERVER` 就拒绝启动；`TRANSPORT=http` 时缺少 `OAUTH_ISSUER` 也会拒绝启动，除非 `DANGEROUSLY_DISABLE_OAUTH="true"`，此时对 `/tableau-mcp` 强制校验 OAuth Bearer。HTTP 启动后默认绑全网卡（`HTTP_HOST` 默认为空），默认 CORS 配置把任意 `Origin`（含 `null`）原样回显并带 `Access-Control-Allow-Credentials: true`；全文没有 Host 头校验。OAuth 模式下无令牌和伪造令牌都是 401；宽松 CORS 与缺 Host 校验记为观察项，不是鉴权绕过。接受 cookie 的 passthrough 鉴权和 `DANGEROUSLY_DISABLE_OAUTH` 的 PAT 模式都是显式 opt-in，并有文档警告。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c321/app`；在 127.0.0.1:7398 起 mock，对 `/api/*/serverinfo` 和 sign-in 请求返回 `{"serverInfo":{"productVersion":{"value":"2025.1.0","build":"20250101"},"restApiVersion":"3.25"}}`，让启动流程走完）。**

| # | 操作 | 结果 |
|---|---|---|
| 0 | 清空 env 运行 `node build/index.js` | 退出码 1：“The environment variable SERVER is not set”；只设 `TRANSPORT=http` → “OAUTH_ISSUER must be set when TRANSPORT is "http" unless DANGEROUSLY_DISABLE_OAUTH is "true"” |
| A | HTTP + 内嵌 OAuth（`TRANSPORT=http OAUTH_ISSUER=http://127.0.0.1:7391 OAUTH_REDIRECT_URI=…/Callback OAUTH_JWE_PRIVATE_KEY=<rsa pem> AUTH=oauth`） | 监听 `*:3927`（`HTTP_PORT=…` 被忽略：端口变量名是 `PORT`，除非设 `HTTP_PORT_ENV_VAR_NAME`）；无令牌 `POST /tableau-mcp` → **401** + `WWW-Authenticate: Bearer realm="MCP", resource_metadata=…, scope="tableau:mcp:*"`；伪造 Bearer → 401 `invalid_token`；`Accept: text/event-stream` 的 GET 无令牌 → 401 SSE error；`/.well-known/oauth-protected-resource` 与 `/.well-known/oauth-authorization-server` 200；从 `<lan-ip>:3927` 可达（401） |
| B | A + `Origin: https://evil.example` / `Origin: null` | 响应与预检都回显请求 Origin：`Access-Control-Allow-Origin: https://evil.example`（及 `null`）且 **`Access-Control-Allow-Credentials: true`**；预检 204；`Host: evil.example` 被接受（401，不是 421） |
| C | HTTP + `AUTH=passthrough ENABLE_PASSTHROUGH_AUTH=true`（`PORT=7392`） | 监听 `*:7392`；无凭据 → 401 “Missing token: provide an X-Tableau-Auth header or workgroup_session_id cookie”；`Cookie: workgroup_session_id=faketoken123` 与 `X-Tableau-Auth: faketoken123` 都进入令牌校验（对着 mock 返回 401 invalid_token）；`Origin: https://evil.example` 在 401 响应与预检上同样被回显并带 credentials |
| D | HTTP + `AUTH=pat DANGEROUSLY_DISABLE_OAUTH=true`（`PORT=7393`，配了 PAT） | 启动日志打出 ⚠️ “OAuth is disabled! … Non-OAuth HTTP usage is intended only for testing/prototyping …”；监听 `*:7393`；无任何凭据 `initialize` → **200**，从 `<lan-ip>:7393` 也是 200；Origin 回显同 B；`Host: evil.example` 被接受 |
| E | stdio（`AUTH=pat`，mock SERVER） | `tools/list` → 注册了 **18 个工具**（日志：“7 tool(s) were omitted because the RequiresPulse check could not be completed”）；不开监听 |

**出处。**

- `src/index.ts:44-47`（`case 'http'`）：`host: config.httpHost`，注释写着 “Empty by default (all interfaces) so the Docker image and Heroku keep working.”；`src/index.ts:55-66` 在 `!config.oauth.enabled && config.auth !== 'passthrough'` 时打警告。
- `src/config.ts:209-216`：`httpHost` 默认 `''`；端口默认 3927，取自 `HTTP_PORT_ENV_VAR_NAME` 或 `PORT`。
- `src/config.ts:686-690`：`getCorsOriginConfig('')` 返回 `true`；`src/server/express.ts:70-84`：`cors({ origin: config.corsOriginConfig, credentials: true, allowedHeaders: […Authorization, x-tableau-auth, x-tableau-mcp-config…] })`；`express.ts` 里没有任何 Host 头校验。
- `src/config.ts:470-478`：HTTP 没有 `OAUTH_ISSUER` 且未设 `DANGEROUSLY_DISABLE_OAUTH="true"` 就抛错；`src/server/oauth/authMiddleware.ts`：强制 Bearer，401 + `WWW-Authenticate`，带 scope 校验。
- `src/passthroughAuthMiddleware.ts:43-45`：令牌来自 `x-tableau-auth` 头或 `workgroup_session_id` cookie。
- `docs/docs/configuration/mcp-config/http-server.md`：写明 `HTTP_HOST` 默认“empty, which binds all interfaces”、`CORS_ORIGIN_CONFIG` 默认 `true`，以及“Non-OAuth HTTP configurations are intended only for testing/prototyping”的警告；`SECURITY.md` 指向 https://www.sfdc.co/SubmitVuln。

**备注。**

- （1）判定 clean (probed)：默认 stdio；HTTP 没有 OAuth 就 fail closed，有 OAuth 则强制 Bearer 并带 scope 挑战（无令牌/伪造令牌 401，经 LAN IP 也是 401）。非 OAuth 的 HTTP 路径不会误开：必须显式 `DANGEROUSLY_DISABLE_OAUTH="true"`（或 `AUTH=passthrough`），并打日志警告点名风险；两种都在文档里标明是测试/网关模式。
- （2）观察项而非问题：默认 `CORS_ORIGIN_CONFIG` 把任意 Origin（含 `null`）回显并允许 credentials（对 Bearer 调用无影响，但 passthrough 部署若接受 `workgroup_session_id` cookie，跨站页面是否可用取决于该 cookie 的 SameSite）；不校验 Host 头（OAuth 模式下 DNS 重绑定只拿到 401）；HTTP 默认绑全网卡；`HTTP_PORT` 无效，端口变量名是 `PORT`（除非设 `HTTP_PORT_ENV_VAR_NAME`）；OAuth 挑战里的资源地址取自 `OAUTH_RESOURCE_URI`。
- （3）SECURITY.md 要求走 Salesforce 漏洞门户（sfdc.co/SubmitVuln），不是 GitHub；没有可报项，不提 issue。
- （4）未测：对真实 Tableau Server/Cloud 的登录与 OAuth 往返、真实 `workgroup_session_id` cookie、真实服务器上的 `--tools`/特性开关、Tableau Desktop web profile、Windows/macOS、Node 22.7.5–23、8.2.4 之后上游 `main`（b8568600，2026-12-29）。

**判定：clean (probed)。** 默认 stdio；HTTP 要求 OAuth 并强制 Bearer（401 + WWW-Authenticate，伪造令牌被拒）；零鉴权 HTTP 只存在于显式命名的 `DANGEROUSLY_DISABLE_OAUTH` opt-in 且带警告；默认宽松 CORS 与缺 Host 校验记为观察项。

**证据。** `findings/tableau-mcp.transport.txt`；探针 `tmp/c321_probe.py`；输出 `tmp/c321_probe_A.txt`（OAuth 模式）、`tmp/c321_probe_B.txt`（passthrough）、`tmp/c321_probe_C.txt`（DANGEROUSLY_DISABLE_OAUTH）、`tmp/c321_probe_D.txt`（stdio tools/list）；从 `build/index.js.map` 还原的源码在 `/tmp/c321/src/src/`；包 `/tmp/c321/v/pkg/package/`；安装副本 `/tmp/c321/app/node_modules/@tableau/mcp-server/`。