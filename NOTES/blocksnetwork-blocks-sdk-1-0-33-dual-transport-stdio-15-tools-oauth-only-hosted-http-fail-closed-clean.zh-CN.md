# `@blocks-network/mcp-server` 1.0.33 — clean（已探针）

**结论：** clean（已探针）· **生态：** npm · **工具数：** 15 · **周下载（2026-12-25..31）：** 218 · **仓库：** blocksnetwork/blocks-sdk（公开、148 star、默认分支 `master`）· **发布：** 1.0.33 于 2026-12-15T05:05:37.129Z

## 包信息

- `@blocks-network/mcp-server` 1.0.33，“MCP server for Blocks Network consumer operations”；许可 `SEE LICENSE IN LICENSE`（`LICENSE` 为 Blocks Network 专有 SDK 许可协议，GitHub API 显示 NOASSERTION）；ESM；bin `blocks-mcp` → `dist/index.js`（446 B，带 shebang）。
- `engines.node`：`^22.23.4 || ^24.22.1 || >=26.12.1`（README 说明：旧版 Node 信任 2026 年 10 月密钥泄露的 eMudhra 中间 CA）。
- 依赖：`@blocks-network/sdk ^0.1.60`（实装 0.1.70）、`@modelcontextprotocol/sdk ^1.32.0`（实装 1.32.3）、`zod ^3.25.1`（实装 3.25.76）。
- 共 31 个版本，首发 2026-05-12T19:56:26.858Z；90 个文件、解包 421,817 B；tarball 102,751 B；sha1 `78cd412c530ac110133bab4998182d7586a0e8f9` = shasum，sha256 `a4560e2cbcf817b9fe5ab1c2d97306465a34aaec3c0228045be53d4c6decc8d5`。
- `dist/` 36 个文件（18 个 `.js` + 18 个 `.d.ts`）：`tools.js` 30,771 B、`server.js` 11,429、`http.js` 10,319、`task-client-cache.js` 5,542、`oauth-grant.js` 5,404、`http-deps.js` 4,497、`registry-list.js` 4,033、`hosted-files.js` 3,813、`oauth-resource.js` 3,582、`billing.js` 2,851、`stdio.js` 2,568、`agent-status.js` 1,598、`long-call.js` 1,558、`ids.js` 1,104、`deps.js` 1,084、`credential-org.js` 684、`protocol-headers.js` 488、`index.js` 446。另有 `.env.example`、`Dockerfile`、`.dockerignore`、`LICENSE`、`README.md`。
- 每日下载：18 / 26 / 75 / 27 / 31 / 12 / 29 = **218**。

## 上游与披露状态

- `blocksnetwork/blocks-sdk`：公开、148 star、默认分支 `master`、`has_issues: true`、未归档，创建 2026-04-11T01:02:45Z，pushed 2026-12-15T05:02:10Z，HEAD `b58629ed3baa42e072281276a71d426126bce65a`。
- 根目录有 `SECURITY.md`（522 B）：明确要求安全漏洞**不要**开公开 GitHub issue，改发 security@blocks.ai；无 `.github/SECURITY.md`（404）；PVR `enabled: false`。
- 61 条 issue/PR 中非 PR 仅 3 条：open **#55**（已覆盖 `serverInfo.version` 写死的问题）、open **#53**（文档 Node 版本漂移）、closed #34。无与本次传输面观察重题的 issue。
- 本次未提 issue（无安全缺陷，也无新功能缺陷）。

## 传输面（静态）

**同一二进制两种传输**（`index.js`）：`--http` → `http.js`；否则 `stdio.js`。

### stdio（默认）

- 使用 SDK 的 `StdioServerTransport`；无 HTTP 服务、无 `listen`、无端口、无其他 transport 参数。
- `BLOCKS_MCP_FILE_ROOT`（默认 cwd）限制读写路径：`validateFilePath` 走 `resolve` → `realpathSync` → `relative` 校验；`resolveSavePath` 只做词法 `resolve` + `relative` 校验（不解符号链接）再 `mkdirSync`。写路径若根内已有指向外部的符号链接会被跟随（仅属观察项，未动态验证）。
- 未设 `BLOCKS_API_KEY` 时 stderr 打 `Warning: BLOCKS_API_KEY is not set...`，服务仍启动；TaskClient 按 free/paid 缓存，SIGINT/SIGTERM/关闭时销毁。

### 托管模式（`--http`，MCP Streamable HTTP，无状态）

- `HOST` 默认 **`127.0.0.1`**，`PORT` 默认 `8080`；`PORT` 必须匹配 `/^\d+$/` 且 ≤65535（0 为随机端口）。`Dockerfile` 为容器设 `HOST=0.0.0.0` 与 `--http`（README 已写明，非 root `USER node`）。
- **启动即失败关闭**：必须有 `MCP_RESOURCE_URL` 与 `BLOCKS_BACKEND_URL`。`MCP_RESOURCE_URL` 必须是 https 绝对地址（http 仅允许 localhost/127.0.0.1/[::1]），路径恰为 `/mcp`，无 query/hash/userinfo，且必须与 `${origin}/mcp` 逐字节一致（`:443`、大写主机名会被拒并提示规范写法）。
- **仅接受 OAuth 访问令牌**：每个 `POST /mcp` 必须带 `Authorization: Bearer <JWT 形状>`；服务不验签，而是到 `POST {BLOCKS_BACKEND_URL}/api/v1/auth/agent/consumer-token` 换取短期 consumer token（5 s 超时，带 `Blocks-Protocol-Version: 2026-05-01`），后续只用该 token。`bk_` API key 本地直接拒（零后端请求）；托管模式不读 `BLOCKS_API_KEY` / `BLOCKS_ORG_ID` / `BLOCKS_MCP_FILE_ROOT`。
- 路由：`/mcp` 仅 POST（GET/DELETE → 405 `Allow: POST, OPTIONS`）；`/.well-known/oauth-protected-resource/mcp` 与根路径返回 PRM 元数据（`resource`、`authorization_servers: [origin]`、`scopes_supported: [blocks:mcp, offline_access]`、`bearer_methods_supported: [header]`、`Cache-Control: public, max-age=300`），其他方法 405；`GET|HEAD /healthz` 无鉴权 200 `ok`（README 已写明）；其他路径 404 JSON-RPC 错误。无独立 SSE 流、无 `Mcp-Session-Id`。
- 错误码：无 bearer → 401 + `WWW-Authenticate: Bearer resource_metadata="..."`；`bk_`、非 JWT、过期 JWT、兑换 401 → 401 `error="invalid_token"`；兑换 5xx/网络/响应格式错 → 503 `Retry-After: 5`；兑换 429 → 503 且 `Retry-After` 钳制到 1..60。
- CORS：`Access-Control-Allow-Origin: *`，方法 `POST, OPTIONS`，默认 `Allow-Headers: Authorization, Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id, Last-Event-ID`，`Expose-Headers: WWW-Authenticate, Retry-After`，`Max-Age: 86400`；OPTIONS 会把请求里的 `Access-Control-Request-Headers` 原样回显。因端点只用 bearer、不读 cookie（代码注释说明），无环境凭据可被利用。
- 无 Host/Origin 校验（无 cookie 权威，DNS 重绑定拿不到 Authorization 头）。
- HTTP 下本地路径在联网前即被拒（`filePath`、`savePath`）；内联 `file {name, mimeType, contentBase64}` 由 `decodeInlineFile` 校验（名 ≤512、非 `.`/`..`、禁 `/` `\` 控制/行分隔/双向控制字符；MIME `type/subtype` ≤256；严格标准 base64、非空、解码 ≤ `MCP_HTTP_MAX_FILE_BYTES`）；请求体上限 `4*ceil(max/3) + 1 MiB`，超出 413；单条工具结果文本预算 = `MCP_HTTP_MAX_FILE_BYTES`。
- 输出脱敏：`transport.send` 对每条消息做 `JSON.stringify` → `redactSecrets`（访问令牌 + 已签发 consumer token 列表）→ `JSON.parse`，密钥替换为 `[redacted]`。
- 客户端缓存 `TaskClientCache`：键为 sha256(bearer)，上限 `MCP_TASK_CLIENT_CACHE_MAX` 500，空闲 TTL `MCP_TASK_CLIENT_IDLE_TTL_MS` 600000 ms，记 8 个已签发 grant；SIGTERM/SIGINT 停止接入，`MCP_SHUTDOWN_GRACE_MS` 10000 ms 宽限后关闭连接。
- 工具 15 个（两模式一致）；HTTP 模式 `send_task` 多 `file` 字段，`filePath`/`savePath` 标注拒绝；`MCP_BILLING_TOOLS=false` 时仅 13 个。**15/15 均无 `annotations`（readOnlyHint 等）与 `outputSchema`。**
- 工具描述把第三方 agent 输出与 provider 文本标为不可信数据；ID 校验（`ids.js`）：`taskId` `/^[A-Za-z0-9_-]{1,128}$/`、`agentName` `/^[a-zA-Z0-9_]+$/`、`fileName` 非空 ≤512（仅用于选已列出产物，不进 URL）；查询串用 `URLSearchParams`，provider 过滤值去掉引号后加引号。
- `serverInfo` 两模式均为 `{name: "blocks-network", version: "0.1.60"}` 而 npm 包是 1.0.33——与上游已开的 **#55** 同题，未重复提。

## 动态探针（Node v22.24.0，全新安装，127.0.0.1 本地 mock 后端）

**stdio**（`tmp/c496/probe_stdio.json`）：stdout 10/10 行合法 JSON、0 非 JSON、stderr 0 行、rc 0；未设 `BLOCKS_API_KEY` 时 stderr 有警告但 stdout 仍 10 行 JSON。`initialize` → 协议 2025-06-18、`serverInfo blocks-network 0.1.60`；`tools/list` 15 个、0 annotations、0 outputSchema，stdio 版 `send_task` 无 `file`。`list_agents` 返回 `Agents (1 online of 1 total): echo_agent | Echo | Acme | public | t1`（先 GET `/api/v1/registry/agents?include=full&limit=100` 再 GET `/api/v1/agent-status?agentNames=echo_agent`，均带 `Bearer bk_stdio_key_c496` 与 `Blocks-Protocol-Version: 2026-05-01`）；`check_balance` 用 API key；`taskId "../etc/passwd"` → isError `Invalid taskId: use 1-128 letters, digits, "_" or "-".` 且零后端请求；未知工具 → `-32602 Tool no_such_tool not found`。mock 404 下 `download_artifact(savePath "../escape.txt")` 卡在 SDK 换 token（`consumer-token failed: HTTP 404`）、`send_task(filePath /etc/passwd)` 冒出 SDK 原始 TypeError（`Cannot read properties of undefined (reading 'agentName')`），仅记为观察项。

**托管 HTTP**（`tmp/c496/probe_http.json`，41 项）：`ss` 只见 `LISTEN 127.0.0.1:44061`（默认回环）；`/healthz` 200；PRM 两路径 200 + ACAO `*` + `Cache-Control: public, max-age=300`；PRM POST 405；`/mcp` GET/DELETE 405、未知路径 404；`OPTIONS /mcp`（Origin evil、请求头 `X-Evil, Authorization, Mcp-Protocol-Version`）→ 204、ACAO `*`、Allow-Methods `POST, OPTIONS`、Allow-Headers 原样回显；无认证 401 + 挑战头 + `*`；`bk_live_key_c496` → 401 invalid_token 且**零后端请求**；`not-a-jwt`、`aa.bb.cc`、过期 JWT → 401 invalid_token；合法 JWT 且兑换 200 → 200 `text/event-stream`、`serverInfo blocks-network 0.1.60`、无 `Mcp-Session-Id`；无 `exp` 的 JWT 也放行到交换（由后端裁决）；兑换 401 → 401；兑换 500 → 503 `Retry-After: 5`；兑换 429（Retry-After 7）→ 503 `Retry-After: 7`；坏 JSON → 400 `Parse error: Invalid JSON`；`text/plain` → 415；缺 Accept → 406；协议头 `1999-01-01` → 400 并列出支持版本。`tools/list` HTTP 版 15 个，`send_task` 含 `file` 且 `filePath` 被标注不可用，0 注解/0 outputSchema。本地拒绝（零后端请求）：`filePath`、`file.name "../evil.txt"`、坏 base64、`agentName "bad-name!"`、`taskId "../etc"`、`savePath`、`agentNames []`（-32602）、`search_agent {}`。走 mock 后端：`list_agents` → `Agents (1 online of 2 total)`，后端收到 GET 注册表与 `agent-status?agentNames=echo_agent%2Coff_agent`，均 `Bearer <consumer token>` + `Blocks-Protocol-Version: 2026-05-01`；`includeOffline+limit 1` → `Agents (1 of 2 total)`；`check_balance` → GET `/api/v1/billing/<JWT 里的 orgId>/consumer/balance`（环境变量 `BLOCKS_ORG_ID` 被忽略），mock 回显 consumer token 的位置输出为 `"echo_grant": "[redacted]"`；`request_topup 4.99` → 低于 5 美元报错，`5.005` → 非整分报错，`25` → POST topup 并返回 Stripe 链接文本。

**小上限 / 关闭计费实例**（`tmp/c496/probe_cap.json`，`MCP_HTTP_MAX_FILE_BYTES=1024`、`MCP_BILLING_TOOLS=false`）：1,100,000 B 与 1,049,472 B 请求体 → 413 `Payload Too Large: Request body must not exceed 1049944 bytes`；`tools/list` 13 个（无 `check_balance`/`request_topup`，调用报 `-32602 Tool ... not found`）；内联文件 2000 B → `File "a.txt" is 2000 bytes, over the 1024-byte limit...`；恰好 1024 B 通过校验并打到后端（GET 注册表 → POST `/api/v1/rpc`，mock 404 → `[RPC] HTTP 404`）；stderr 有 `Billing tools off: check_balance and request_topup are not listed`。

**配置快速失败**（`tmp/c496/probe_cfg.json` 加长超时手测；stdout 空、rc 1、stderr `Fatal: ...`）：缺 `MCP_RESOURCE_URL`；缺或纯空白 `BLOCKS_BACKEND_URL`；相对 URL；`http://example.com/mcp`；路径 `/other`；`/mcp/`；`:443`；query；大写主机名；`PORT` `80a`/`70000`/`-1`；`MCP_HTTP_MAX_FILE_BYTES` `abc`/`0`/`999999999`（超 SDK 上限 26214400）；缓存上限 `0`；空闲 TTL `1.5`；宽限 `0`；计费开关 `yes`；`HOST 999.1.1.1`（ENOTFOUND）。空宽限回退默认并启动。`http://[::1]:9/mcp` + `PORT=0` 可启动，实际监听默认 `127.0.0.1:<随机端口>`，日志资源为 `http://[::1]:9/mcp`。

## 观察项（非缺陷，未提 issue）

1. 两模式 15/15 工具都没有 `annotations`（readOnlyHint 等）与 `outputSchema`，只读与写入工具无法被客户端按注解区分，返回纯文本而非 `structuredContent`。
2. `serverInfo.version` 写死 `0.1.60` 与包版本 1.0.33 不一致——与上游 open #55 同题，未重提。
3. CORS `*` 且 OPTIONS 回显任意请求头；因仅 bearer、无 cookie，按设计安全（代码有注释），但带凭据的浏览器请求会被通配符挡住。
4. `/healthz` 无鉴权（已披露），`/mcp` 不校验 Host/Origin（无 cookie 权威可护）。
5. `MCP_RESOURCE_URL` 要求与规范形式逐字节一致，`:443` 或大写主机直接报错而不自动归一。
6. 后端/SDK 错误原文会进工具结果（如 `[RPC] HTTP 404`、`consumer-token failed: HTTP 404 {...}`、`Top-up failed: HTTP 404 — ...`）；stdio 下 mock 404 时 `send_task` 冒出 SDK 原始 TypeError 文本。
7. stdio `resolveSavePath` 仅词法校验，根内已有符号链接可被跟随写出根外；读路径 `validateFilePath` 会解析符号链接。需根目录可写才可利用，仅记录。
8. `Dockerfile` 为镜像设 `HOST=0.0.0.0`（README 已写明，直接运行 `--http` 默认 127.0.0.1），`USER node`，仍强制 `MCP_RESOURCE_URL` + `BLOCKS_BACKEND_URL` + OAuth。
9. 在本批样本里安全工程做得罕见地扎实：启动失败关闭、托管仅 OAuth、`bk_` 本地拒且零后端请求、每条出站消息脱敏、请求体/上传/文本预算、工具描述写明第三方输出不可信、按 token 缓存并带驱逐与关闭宽限、上传路径 realpath 包含校验。

## 证据

- `findings/blocksnetwork__blocks-sdk.transport.txt`
- `tmp/c496/probe_http.json`、`tmp/c496/probe_cap.json`、`tmp/c496/probe_cfg.json`、`tmp/c496/probe_stdio.json` 及 4 个 `probe_*.py`
- `tmp/c496/gh/{repo,pvr,sec,secgh,issues,head}.json`、`tmp/c496/meta/m_blocks-network__mcp-server.json`、`tmp/c496/dl.json`、`tmp/c496/tz.tgz`、`tmp/c496/x/package/`
