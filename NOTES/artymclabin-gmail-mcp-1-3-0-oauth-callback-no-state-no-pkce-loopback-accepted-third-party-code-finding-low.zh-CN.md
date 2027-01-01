# @artymclabin/gmail-mcp 1.3.0 — `auth` 子命令的 OAuth 回调既无 `state` 也无 PKCE（finding low）

**判定：** finding (low)（Node 22.24.0 / Linux 实测）。已提上游 issue：https://github.com/ArtyMcLabin/Gmail-MCP-Server/issues/71 。

## 是什么

- npm `@artymclabin/gmail-mcp` 1.3.0，定位"精简版 Gmail MCP，带自动授权，是 GongRzhe/Gmail-MCP-Server 的持续维护分支"；MIT，作者 Arty McLabin；ESM；bin `gmail-mcp` → `./dist/index.js`；engines node >=20；`mcpName` io.github.ArtyMcLabin/Gmail-MCP-Server。
- 依赖 `@modelcontextprotocol/sdk` ^1.27.1（解析 1.32.3）、`googleapis` ^129.0.0、`google-auth-library` ^9.4.1（9.15.1）、`nodemailer` ^10.6.1（10.6.11）、`open` ^10.0.0、`zod` ^4.6.7 等；自 2026-07-10 起 6 个版本，最新 1.3.0 发布于 2026-12-31T12:13:47Z；17 个文件、解包 182,088 B，tarball 41,523 B，sha256 `4e0f7fe3…`，shasum `4def0478…` = `dist.shasum`；周下载 2026-12-25..31 = **1338**（35/54/207/165/239/121/517）。
- 仓库 ArtyMcLabin/Gmail-MCP-Server：公开、262 star、68 fork、默认 `main`、has_issues true、未归档、MIT、pushed 2026-12-31T12:16:56Z；**无 SECURITY.md**（根目录与 `.github/` 均 404），GitHub 私密漏洞上报关闭；此前 2 个 open issue（Docker 支持 #45、默认格式 #61）；本周刚修完"任意文件写入" #57 → PR #66。

## 传输面

- **MCP 服务本体是纯 stdio**：`Server("gmail", "1.0.0")` + `StdioServerTransport`，capabilities 仅 tools（`prompts/list`、`resources/list` 均 -32601）；无 HTTP/SSE 传输，服务时不监听任何端口。
- 配置：`GMAIL_OAUTH_PATH`、`GMAIL_CREDENTIALS_PATH`（默认 `~/.gmail-mcp/` 下两个 json）、`GMAIL_MCP_TOOL_PREFIX` 或 `--tool-prefix`；子命令 `auth`、`doctor`。凭据文件 0600、配置目录 0700；cwd 下有 `gcp-oauth.keys.json` 会被拷进配置目录（文档已写明）。
- 无 OAuth key 时仍正常启动并列工具，任何 `tools/call` 返回 `isError: true`"Gmail is not connected: OAuth keys file not found …"（PR #67 有意为之，便于目录站内省 `tools/list`）；未知工具、scope 不足的工具返回纯文本错误（不带 `isError` 标志）。
- 默认 scope（`gmail.modify`、`gmail.settings.basic`）下暴露 **30 个工具**；`delete_email`、`batch_delete_emails` 需 `gmail.full`，默认隐藏（永久删除需显式授权）。**30/30 全部带 MCP annotation**（11 个 `readOnlyHint`、9 个 `destructiveHint`），0 个 `outputSchema`。
- `download_attachment` 有写盘约束：文件名 `path.basename` 清洗（200 字节上限）+ 解析后必须落在 `savePath` 内（实测 `filename: "../../tmp/c464_evil.txt"` → 存为 `savePath/c464_evil.txt`；元数据文件名 `../../evil.txt` → `savePath/evil.txt`）。`download_email` 写 `${messageId}.${format}` 到 `savePath`，没有单独的包含校验，但只有 Gmail 先接受该 message id 才会写盘，实际拿不到穿越输入。
- `read_email`、`download_attachment`、`download_email`、`get_thread` 均标 `readOnlyHint: true`，其中两个会写盘（观察项）。

## Finding（low）—— `auth` 子命令的本地 OAuth 回调不校验 `state`、也不用 PKCE

`auth` 等待浏览器跳回期间在 `127.0.0.1` 和 `::1` 上起一次性 HTTP 监听（端口取自回调 URL，默认 3000，路径 `/oauth2callback`）。`onRequest` 只要 URL 以该路径开头且带 `code` 参数就接受，从不与本次运行生成的值比对。

实测（`probe_auth464.mjs` → `auth_probe.out`；真实 `dist/index.js auth http://localhost:8464/oauth2callback`，桩 OAuth keys，token 端点由 `https.request` 钩子伪造）：

1. 打印的授权 URL 查询键只有 `access_type, prompt, scope, response_type, client_id, redirect_uri` —— **没有 `state`，也没有 `code_challenge` / `code_challenge_method`**（google-auth-library 9.15.1 的 `generateAuthUrl` 不会自带 `state`）。
2. 监听地址：`127.0.0.1:8464` 与 `[::1]:8464`。
3. 另一个进程直接 `GET /oauth2callback?code=THIRD-PARTY-CODE-464`（本次运行从未请求过的 code）→ `200 Authentication successful! You can close this window.`；服务端向 `https://oauth2.googleapis.com/token` 发出 POST，body 为 `client_id=…&code_verifier=&code=THIRD-PARTY-CODE-464&grant_type=authorization_code&redirect_uri=…&client_secret=…`；`credentials.json` 被从原有的 `ORIGINAL-ACCESS`/`ORIGINAL-REFRESH` 改写为兑换结果；stdout 打印 `Credentials written to …` 与 `Authentication completed successfully`，退出码 0。
4. 单独一个 `GET /oauth2callback`（无 code）→ `400 No code provided`，auth 进程退出码 1，stderr 为 `Server error: Error: No code provided`；请求任何其他路径则**完全不回应**（客户端超时）。

影响：默认流程监听仅回环，但 `auth` 运行期间机器上任何进程、或浏览器里任意网页（`<img src="http://localhost:3000/oauth2callback">`）都能打到它。文档里的"Cloud Server Authentication"（`auth https://<域名>/oauth2callback` 经反向代理转本地 3000，见 `docs/installation.md`）下，客户端整个同意窗口内该域名对公网可达。没有 `state`，本次运行没发起的回调与真实回调无法区分：若投递的 code 是为同一 OAuth client 签发的（攻击者用自己的 Google 账号同意），服务器会存下那个账号的 token；其他 code 则登录失败。没有用真实 Google 账号把"存入错误账号 token"端到端跑通，实测到的是回调接受非本次请求的 code 并改写凭据文件。修复建议：每次运行生成随机 `state` 并在回调校验（不匹配回 400 且继续等真实回调），可选 PKCE（`generateCodeVerifierAsync` + `getToken` 带 codeVerifier），非回调路径回 404 而不是挂起连接。

## 方法备注

- stdio 探针 `probe_stdio464.mjs` → `probe_run.out`：Node 22.24.0、最小 env、`HOME=/tmp/c464_fakehome`；`netlog_pass2.mjs` 同时钩 `fetch` 与 `node:http(s).request`（googleapis 走 node-fetch → `https.request`），非回环请求记 URL/方法/头/体并回 `{}`（或对 `/messages/msg1`、`/attachments/` 回罐装载荷）。
- A 无 key：initialize 协议 2025-11-25、serverInfo gmail 1.0.0；列出 30 工具；`read_email` isError true；未知工具纯文本错误；prompts/resources -32601；零外发请求。
- B 桩 key + 桩凭据：`read_email {messageId:"msg1"}` → `GET https://gmail.googleapis.com/gmail/v1/users/me/messages/msg1?format=full`，头 `Authorization: Bearer fake-access-464`；下载附件 → `GET …/messages/msg1/attachments/att-1`。
- 未测：真实 Google 授权与 Gmail API、`doctor` 对真实 Google、Node 20/24、Windows/macOS、Docker。
