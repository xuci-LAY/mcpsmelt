# `@zhilingxing/zlxcli` 1.1.24：MCP Streamable HTTP 命令行客户端的 OAuth 回调不校验 `state` —— finding (low)

**结论。** `@zhilingxing/zlxcli` 1.1.24（智灵星 MCP CLI：`--list`、`--tool`、`-i`、`upload`、`poll`、`auth login / logout / status`；npm；MIT；bin `zlxcli` → `dist/zlxcli.js`，106,215 B 混淆后的单行 bundle；registry 没有 `repository` 字段 → 没有公开仓库/issue 区）是 Streamable HTTP **客户端**，不监听 MCP 端口；它唯一的 socket 是 `auth login` 期间的 OAuth 2.1 回调服务器。该服务器只绑回环（`127.0.0.1:<临时端口>`），用了 PKCE S256、RFC 9728/8414 发现和 RFC 7591 动态客户端注册——但授权 URL **不带 `state`**，回调处理只读 query 里的 `code` 与 `error`。探针里 `?code=FORGED_CODE_001&state=attacker-supplied-state`（CLI 从未发过的 state）直接拿到 200 “授权成功”页，CLI 用会话自己的 verifier 去 token 端点兑换，打印 `Logged in` 退出码 0，随后 `--list` 带着存下的 bearer 正常调用。任意路径（`/anything?code=…`）同样被接受。由于 PKCE S256 与随机回环端口，实际风险低，判 **finding (low)**；无公开渠道可上报（没有仓库）。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball `npm i` 进 `tmp/c370/proj/package`；隔离 `HOME` 与 `MCP_CLI_CONFIG_DIR`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c370_npm.json`、`tmp/c370/package/`） | 4 个文件，解包 108,889 B；`dist/zlxcli.js` 106,215 B（esbuild 打包后经 javascript-obfuscator 5.7.0 混淆）、`README.md` 686 B、`LICENSE`、`package.json`；shasum `97c61db0…`，tarball sha256 `c35577b1…`；2 个版本（`0.0.0-stage` 占位 + **1.1.24**，均为 2026-10-10）；api.npmjs.org 2026-12-23..29 = **58/周**（5/6/9/8/8/8/14）；依赖 `@modelcontextprotocol/sdk ^1.17.0`（实装 1.32.3）、`commander ^12.1.0`（12.1.0）、`open ^11.0.4`（11.0.4）；node >=18；维护者 `zhilingxing`；repository/homepage 为 null |
| B | 静态读 bundle（`tmp/c370/deob.js`：用 bundle 自带解码器解出 545 条字符串，数字未改） | 只用 `StreamableHTTPClientTransport`（SDK），没有 stdio server、没有第二种传输；默认地址 `https://jz.feichengjiaoyu.com/mcpopen`，可被 `ZLXCLI_SERVER_URL` 或 `--url` 覆盖；每个请求 URL 追加 `channel=<检测值>&from=cli`（`appendChannelToUrl`）；`CLIENT_INFO = {name:"zlxcli", version:"1.1.0"}`；OAuth provider 对象含 `redirectUrl / clientMetadata / clientInformation / saveClientInformation / tokens / saveTokens / redirectToAuthorization / saveCodeVerifier / codeVerifier / invalidateCredentials / saveDiscoveryState / discoveryState` —— **没有 `state()`** |
| C | 对 `127.0.0.1` 上的假 AS+MCP 跑 `auth login`（`tmp/c370/probe.py`、`probe_out.json`） | 发现：`GET /.well-known/oauth-protected-resource/mcpopen` → `GET /.well-known/oauth-authorization-server` → `POST /register`（`client_name zlxcli-zlxcli`、`redirect_uris ["http://127.0.0.1:<port>/callback"]`、`token_endpoint_auth_method none`、`grant_types authorization_code+refresh_token`）；授权 URL 参数 = `response_type, client_id, code_challenge（43 字符，S256）, code_challenge_method, redirect_uri, resource, channel, from` —— **没有 `state`**；`GET /callback?code=FORGED_CODE_001&state=attacker-supplied-state` → **HTTP 200**，3,648 B HTML `授权成功`；`POST /token` `grant_type=authorization_code&code=FORGED_CODE_001&code_verifier=<真实>&…` → 发 token；`Logged in`，rc 0 |
| D | 登录之后 | `~/.cache/.zlxcli/<sha256(url)[:16]>/session.json` = `{access_token, refresh_token, expires_in, token_type, issuer}`，目录 `0700`，文件 `0600`；`--list` → `initialize` + `tools/list` 带 `Authorization: Bearer …`，列出 1 个工具；`--tool ping --args {}` → `tools/call` 200 `pong` |
| E | `probe2.py`：`auth login` 等回调时 `ss -ltnpH` | 新增一个监听 **`127.0.0.1:42785`**（`MainThread`，node 进程）—— 仅回环；同一端口 `GET /anything?code=C2` → 200；rc 0 |
| F | 对 401 服务器跑 `--list --no-oauth` | `initialize` 不带 `Authorization` → 401 → rc 1 `连接失败: Streamable HTTP error: … {"error": "unauthorized"}`；`--no-oauth` 时不存 token |

**出处。**

- `dist/zlxcli.js`（混淆后是单行，无“行号”；函数名保留）：`OAuthFlow.init()` —— 先 `findFreePort()`（`net.createServer().listen(0, "127.0.0.1")` 取端口再关），然后 `this.redirectUrl = "http://127.0.0.1:" + port + "/callback"`，`http.createServer(handler).listen(port, "127.0.0.1")`。
- `OAuthFlow._buildProvider()` —— 返回 B 里列出的 provider 字面量；没有 `state()` 成员，于是 SDK 走 `const state = provider.state ? await provider.state() : undefined`（SDK `dist/esm/client/auth.js` L377），`startAuthorization` 在 undefined 时不写 `state`（L805-806）。
- `OAuthFlow._handleCallbackRequest(req, res)` —— `new URL(req.url, "http://127.0.0.1")`；只取 `q.get("error")`、`q.get("code")`；不查路径、不比 `state`、不看方法；有 `code` → 200 HTML + `_deliverCallback(code)`；有 `error` → 200 错误页并 reject；否则 200 “缺少 code 参数”。
- `OAuthFlow.completeAuthorization(code)` → SDK `auth(provider, {serverUrl, authorizationCode})`（用本会话的 PKCE verifier 去兑换）。
- `auth_commands.runAuthLoginInline()` —— 打印 URL、`waitForCallback(CALLBACK_TIMEOUT_MS)`、`completeAuthorization`、`Logged in`。
- `TokenStorage` —— `homedir()/.cache/.zlxcli/<sha256(serverUrl).slice(0,16)>/`，`mkdirSync(0o700)` + `chmodSync 0o700`，`_writeJson` 写临时文件（`wx`、`0o600`）→ `renameSync` → `chmodSync 0o600`；`clearTokens` 写墓碑 `{"__revoked__":true}`。
- `openClient(protocol, {params})` —— 回调处理里对已知客户端渠道会延迟 0.5 s 调 `openClientByChannel(channel, {params: "code=" + code})` → 用 `open` 包打开 `<protocol>://?code=<code>`（`code` 未转义直接拼进自定义 scheme URL；只有能打到该回环端口的人能触发）。

**说明。**

- (1) 缺的是 RFC 6749 §10.12 / RFC 9700 的 state 绑定：回调无法分辨这是不是对本次请求的响应。限制条件：监听只绑 `127.0.0.1` 的 OS 随机临时端口，只在一次 `auth login` 期间存在；且换 token 必须能用 CLI 自己的 PKCE S256 verifier 通过——不控制授权服务器的人造不出对应的 code。
- (2) 观察项（不属于本 finding）：`CLIENT_INFO` 版本 `1.1.0` 而包是 `1.1.24`；`--url` 接受明文 `http://`；`allowUnknownOption(true)` 让子命令后的 `--url` 也能解析；服务器异常响应原样打到 stderr；bundle 经过混淆（无 source map、无仓库），所以静态阅读要借助字符串解码。
- (3) README（686 B）写了 `--list`、`--tool`、`--args`、`--args-file`、`-i`、`auth login/logout/status`、`--url`、node >= 18；没提 `--no-oauth`、`upload`、`poll`、`channel`/`from` 查询参数与 token 缓存路径。
- (4) 未实测：`auth login --daemon`（后台 spawn `auth daemon <url>`）、`auth status` 刷新路径、`upload`、`poll`、`-i`、真实授权服务器（`https://jz.feichengjiaoyu.com/mcpopen`）。
- (5) 未上报：npm 元数据没有 `repository`/`bugs`，GitHub 仓库搜索找不到 `zlxcli`，无 issue 区也无 SECURITY.md。若维护者看到，建议修复：provider 增加 `state()`（随机 32 B，在 `_handleCallbackRequest` 里交付 code 前比较）、校验 `req.method === "GET"` 与 `pathname === "/callback"`、`openClient` URL 里对 `code` 做 `encodeURIComponent`。

**判定：finding (low)。** OAuth 2.1 + PKCE S256 + 仅回环的临时回调 + 0600 token 文件都到位，但回调服务器既不发也不校验 `state`，任何带着 `code` 打到该回环端口的请求都能完成登录。已加入 transport 表面条目（`transport_surface.py`）。
