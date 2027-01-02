# bookstack-mcp-server 2.1.1 — HTTP MCP 服务加固到位（强制 timing-safe bearer、fail-closed、无 CORS），但只带 `x-bookstack-url` 的覆盖会把运维方的 env `BOOKSTACK_API_TOKEN` 发给调用方指定的主机（finding，low）

**判定：** finding（low）——在 Bun 1.3.3（Linux）上探测。默认传输是 Streamable HTTP（`POST /message`），入站 bearer（`MCP_AUTH_TOKEN`）强制、SHA-256 后 `timingSafeEqual`、鉴权在解析 body 之前、没配 token 拒绝启动；无 CORS 头；zod 严格校验；`file_path` 上传有 realpath 包含检查；stdio 需显式开启且 stdout 干净。缺陷在按请求覆盖凭据的逻辑：`x-bookstack-url` 与 `x-bookstack-token` 各自独立回退到环境变量，因此调用方**只**发 `x-bookstack-url` 时，服务端就会带着运维方的 `BOOKSTACK_API_TOKEN` 向调用方指定的任意 http(s) 主机发 BookStack API 请求。本地监听端实测收到 `Authorization: Token <env token>`。无 SECURITY.md、PVR 关闭 → 已公开提 issue。

## 包信息

- npm `bookstack-mcp-server` 2.1.1——"MCP server providing comprehensive access to BookStack knowledge management"。MIT，发布于 2026-10-25T18:44:52Z（首发 2025-07-04T12:29:50Z；共 4 个版本 1.0.0 / 2.0.0 / 2.1.0 / 2.1.1）。`bin` 与 `main` 都指向 `src/server.ts`（直接发 TypeScript 源码，要求 Bun ≥ 1.1.0，不支持 Node）；依赖 `zod` 4.4.3、`axios` 1.18.1、`dotenv` 17.4.2、`express` 5.2.1、`winston` 3.19.0、`@modelcontextprotocol/sdk` 1.29.0；35 个文件、解包 590,167 B；tarball 162,642 B，sha1 `ffedd750e9aefa0c8b2fd70cdfc63586fc005768` = `dist.shasum`，sha256 `1a78349e1560ef7d15af9bba9cb7640ec3d3ce1925ff07aa52690710ac23fce0`。周下载 2026-12-25..31 = **348**（31/28/35/58/69/92/35）。59 个工具、11 个 resource。
- 仓库 `pnocera/bookstack-mcp-server`：公开、111 star、32 fork、`main`、MIT、has_issues true、未归档、创建 2025-07-04T11:04:26Z、推送 2026-10-25T18:43:24Z，树 87 个 blob（`docs/`、`tests/` 不在 npm tarball 里）；无 `SECURITY.md`（根/.github 均 404）、**PVR enabled=false**。27 条 issue/PR，其中 6 条 open（#29 open PR 单次上传 URL、#28 open PR 按 book/chapter 搜索工具、#18、#15 集成测试 flake、#14 trimmedMinLengthPattern、#13 限流桶裁剪）；没有一条覆盖本报告。

## 传输面（静态，`src/server.ts` 41,027 B）

- **传输选择**：`MCP_TRANSPORT` 未设或不是精确值 `stdio` → 启 HTTP（`startHttpServer`）；`stdio` → `StdioServerTransport`。即 HTTP 是默认。
- **路由**（`createHttpApp`）：`GET /` 返回名称/版本/端点（不含配置）；`GET /health` 免鉴权就绪检查，会用运维方 token 真的向上游发一次 `GET /system`（有 TTL 缓存、陈旧上限、等待者上限，出错只返回固定文案不回显配置）；`POST /message` → `requireBearerAuth` → `express.json({limit: HTTP_BODY_LIMIT，默认 70 MiB})` → JSON-RPC 处理；其余路径 JSON 404。
- **入站鉴权**（`requireBearerAuth`）：`Authorization: Bearer <MCP_AUTH_TOKEN>`，方案名大小写不敏感；两边先 SHA-256 再 `timingSafeEqual`；失败 → 401 + `WWW-Authenticate: Bearer realm="bookstack-mcp"`。未配置 token 时 `createHttpApp` 直接抛 `MISSING_AUTH_TOKEN_MESSAGE`（fail closed）。鉴权是 `/message` 的第一个 handler，在 body 解析之前。
- **按请求覆盖**（`src/server.ts` 905-914）：`x-bookstack-url` 与 `x-bookstack-token` 头；`baseUrl: bookstackUrl || config.bookstack.baseUrl`，`apiToken: bookstackToken || config.bookstack.apiToken`。覆盖用的 URL 会经 `canonicalBaseUrl()`（只允许 http/https、禁 userinfo、禁 query/fragment），被拒绝时返回通用 500。没有白名单、不要求覆盖地址走 https、两个头也不成对校验。
- **监听套接字**：`app.listen(port)`（不带 host 参数）→ 全网卡；没有 `SERVER_HOST` 配置项。`SERVER_PORT` 默认 3000。
- **CORS / Origin / Host**：没有 CORS 中间件，任何响应都没有 `Access-Control-Allow-Origin`；从不读 Host/Origin。SDK `StreamableHTTPServerTransport({enableJsonResponse: true})` 无状态模式（无 session id）。
- **出站**：axios，`baseURL: canonicalBaseUrl(...)`，头 `Authorization: Token <apiToken>`（BookStack token 形如 `id:secret`）；有面向 BookStack 的出站限流器。
- **上传守卫**（`readGuardedUploadFile`）：仅 `MCP_TRANSPORT=stdio` 时 `file_path` 可读任意路径；HTTP 下未设 `BOOKSTACK_UPLOAD_ROOT` 直接拒绝，设了则 root 与目标都 `realpath()` 解析后按带尾分隔符的前缀做包含判断（同名前缀兄弟目录绕不过去）。
- **工具**：books/pages/chapters/shelves/search/users/roles/system/permissions/recycle-bin/attachments/images/meta 共 59 个工具 + 11 个 resource。zod schema 严格（`additionalProperties: false`、integer id 且 `minimum: 1`、`format`/`sort` 枚举）；**59 个工具全部没有 annotation**；未知工具 → JSON-RPC `-32603`。

## 缺陷（动态，Bun 1.3.3）

- 探测环境：`bun src/server.ts`，`MCP_AUTH_TOKEN=testtoken123`、`BOOKSTACK_BASE_URL=http://127.0.0.1:9412/api`、`BOOKSTACK_API_TOKEN=tokid:toksecret`、`SERVER_PORT=9411`；`127.0.0.1:9412` 上放一个记录请求的 mock BookStack。
- 不配 `MCP_AUTH_TOKEN` 启动：退出码 1，stderr 为 `Failed to start HTTP transport: MCP_AUTH_TOKEN is not set. …`，stdout 0 字节，没有任何监听。
- 配上 token 后：`ss -ltnpH` → `LISTEN 0 512 *:9411 *:*`（bun）——全网卡。`GET /` → 200 JSON（name、2.1.1、endpoints）；`GET /health` → 200 `{"status":"healthy","checks":[bookstack_connection,tools_loaded 59,resources_loaded 11],…}`。
- `POST /message` 无 bearer 或 bearer 错误 → 401 + `WWW-Authenticate: Bearer realm="bookstack-mcp"`；带正确 bearer → 200 `application/json`，`initialize` 返回 `protocolVersion 2025-03-26`、`serverInfo bookstack-mcp-server 2.1.1`。
- 认证后的 initialize 带 `Origin: http://evil.example` 或 `Host: evil.example` → 仍 200，响应里**没有** `Access-Control-Allow-Origin`；`OPTIONS /message` → 404 JSON 且无 CORS 头；`GET /message` → 404。由于入站凭据是必须的 `Authorization: Bearer`（不是 cookie）且无 CORS，这两个头改不了任何结果。
- `tools/list` → 59 个工具，`annotations` 全为空对象；`resources/list` → 11。校验：`id:"1; DROP"`、缺 `id`、多余键 `zz`、`id:-5`、`format:"../x"` → 均 `-32602` 且带结构化 `validation_error`。未知工具 → `-32603 Unknown tool: does-not-exist`。
- **只带 URL 的覆盖**：`tools/call bookstack_books_list {count:1}` 加 `x-bookstack-url: http://127.0.0.1:9412/attacker-api`、不带 `x-bookstack-token` → 200，mock 记录到 `GET /attacker-api/books?count=1&offset=0&sort=name`，头为 `Authorization: Token tokid:toksecret`——运维方环境变量里的 token 被明文 http 发到了调用方指定的主机。
- **只带 token 的覆盖**：`x-bookstack-token: evilid:evilsecret` → mock 记录到对已配置 `/api` 的 `Authorization: Token evilid:evilsecret`（env token 没发）。非法覆盖（`http://user:pw@host/api`、`http://host/api?x=1`）→ 通用 500，不泄露。
- **危害**：持有 `MCP_AUTH_TOKEN` 的是客户端（n8n、网关、MCP 代理、团队共享密钥），它们被期望去调 59 个工具；原始 `BOOKSTACK_API_TOKEN` 应留在服务端。能设请求头的客户端可把 token 原样拿走，直接打 BookStack API 绕过工具面（评论、导入、zip 导出等），且轮换 `MCP_AUTH_TOKEN` 后仍有效。同一个头还是指向任意内网的 SSRF 面，不带 token 头时还附带运维 token。README、`docs/setup-guide.md`、`docs/api-reference.md` 写了两个头各自回退环境变量，但没写“换主机就会把环境 token 带过去”；`tests/transport/http.test.ts` 只断言非法 `x-bookstack-url` 会被拒。
- **建议修法**：`x-bookstack-url` 出现而 `x-bookstack-token` 缺失时直接 400 拒绝，或仅当覆盖的 origin 与已配置 origin 相同才回退 env token；另外非配置 origin 可选要求 https。（次要观察：`docker-compose.yml` 已刻意发布 `127.0.0.1:3000:3000` 当第二层，代码侧可加 `SERVER_HOST` 默认 `127.0.0.1`。）
- **stdio**：`MCP_TRANSPORT=stdio` 不需要 `MCP_AUTH_TOKEN`；stdout 恰好两行 JSON-RPC（initialize、tools/list），日志走 stderr，无 dotenv banner。

## 观察项（不算缺陷）

- 59 个工具全部无 annotation/title（只读与破坏性操作对机器不可区分）。
- 未知工具走 `-32603`（抛异常），不是 `-32602`/`isError`。
- `GET /health` 免鉴权，缓存过期时会用运维 token 向 BookStack 发一次 `GET /system`（有 TTL 与等待者上限，仅轻微免鉴权放大面）。
- 错误路径把服务端自己的堆栈写进 stderr 日志（仅运维侧，不返回给调用方）。
- `HTTP_BODY_LIMIT` 默认 70 MiB，且在鉴权之后才解析。
- README 快速开始直接跑 HTTP 传输监听 `*:PORT`，未提绑定地址。

## 方法备注

- npm 元数据 `tmp/c477/meta/m_bookstack-mcp-server.json`、tarball `tmp/c477/tz.tgz`、解包 `tmp/c477/x/package/`、下载 `tmp/c477/dl.json`（2026-12-25..31，7 天合计 348）。
- GitHub：`tmp/c477/gh/{repo.json,tree.json,issues.json,up_Dockerfile.txt,up_docker-compose.yml.txt,up_.dockerignore.txt,up_.github_workflows_ci.yml.txt,up_tests_http.test.ts.txt}`；`private-vulnerability-reporting` → `{"enabled": false}`；SECURITY.md 根/.github 均 404。
- 探测工程 `tmp/c477/proj/`（`bun install`，195 MB `node_modules`：按锁定的 SDK 1.29.0、express 5.2.1、axios 1.18.1），mock `tmp/c477/proj/mock_bs.py`，证据 `tmp/c477/probe_out.txt`、`tmp/c477/proj/srv.err`、`tmp/c477/proj/tools_list.json`、`tmp/c477/stdio_out.txt`；issue 正文 `tmp/c477/issue_body.md`，创建响应 `tmp/c477/issue_created.json`。
- 未覆盖：真实 BookStack 实例、Docker 镜像实跑、非 Linux 的 Bun、Node（包本身不支持）。
