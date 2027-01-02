# @withinfocus/tba-mcp-server 2.1.3 — 纯 stdio 的只读 The Blue Alliance REST 封装，89/89 工具带 annotation，日志走 stderr，缺 key 即失败（clean，已实测）

**判定：** clean（probed）—— 在 Node v22.24.0（Linux）上从 npm 发布 tarball 安装真实依赖树实测（`npm install --omit=dev`，`node_modules` 25 MB）。未发现缺陷。服务仅用 stdio（`@modelcontextprotocol/server` 2.6.0 的 `serveStdio`），日志只写 stderr（`console.error`），stdout 除 JSON-RPC 外无任何输出（原始运行 10/10 行 JSON，0 行非 JSON；stderr 每行都是服务自己的 `[info]`/`[error]` 日志）。89 个只读 GET 工具全部带完整 annotation（readOnlyHint true、destructiveHint false、idempotentHint true、openWorldHint true、title）。对外请求只发往固定主机 `https://www.thebluealliance.com/api/v3`，密钥只从 `TBA_API_KEY` 读取并放进 `X-TBA-Auth-Key` 头；缺 key 或空 key → 退出码 1 且 stdout 0 B。`team_key` 有正则约束（`^frc\d+$`），不合法直接 `isError: true` 拒绝；`event_key` 等键输入是普通字符串，直接拼进 URL 路径（仅限同一主机，列观察项）。

## 基本信息

- npm `@withinfocus/tba-mcp-server` 2.1.3 —— “The Blue Alliance MCP Server”。MIT；ESM；`bin` `mcp-server-tba` → `dist/index.js`；engines node >=26、pnpm >=12（Node 22 上 npm 报 EBADENGINE 警告，安装 rc 0）；26 个版本（2025-08-16T21:35:26.229Z 起），2.1.3 发布于 2026-12-23T14:18:57.285Z；53 个文件、解包 330,660 B（`dist/tools.js` 60,207 B、`dist/schemas.js` 31,655 B、`dist/index.js` 3,296 B、`dist/utils.js` 2,386 B、`dist/skills.js` 1,752 B、`dist/server.js` 1,748 B、`dist/handlers.js` 1,493 B，README 247 行，`skills/` 下 4 个侦察技能）；tarball 60,370 B，sha1 `b4935dcf…` = `dist.shasum`，sha256 `effb517c…`。
- 依赖（精确锁定）：`@modelcontextprotocol/server` 2.6.0（engines node >=20）、`zod` 4.6.7、`shx` 0.4.0；实装 54 个包，25 MB。
- 周下载 2026-12-25..31 = **282**（42/44/26/41/84/26/19）。
- 仓库 `withinfocus/tba-mcp-server`：公开、MIT、2 star、0 fork、`main`、has_issues true、未归档，创建 2025-07-27T17:45:59Z，最后推送 2026-12-30T07:04:05Z；树 161 项 / 126 blob。根目录无 `SECURITY.md`，`.github/SECURITY.md` 也 404，GitHub PVR `enabled: false`。真实 open issue 为 0：3 个 open 项都是 dependabot PR（#246–#248），最近 100 条 issues/PRs 全部是 PR（版本升级、“Migrate to MCP TypeScript SDK v2” #212、“Add scouting skills over MCP” #215、“Add tools for remaining TBA API v3 endpoints” #213）。没有任何 issue/PR 提到 stdout、监听或鉴权。

## 传输面

- **纯 stdio。** 唯一传输是 `serveStdio(() => createServer(version, …), { onerror })`；无 HTTP/SSE/WS 代码、无监听、无端口、无 `--transport` 参数。对 `dist/*.js` 静态扫描：1 处 `fetch(`（在 `utils.js`，发往硬编码的 `https://www.thebluealliance.com/api/v3${endpoint}`），`node:http`/`node:https`/`node:net`/`node:tls` 零引用，`process.stdout` 零引用，`console.log`/`console.info`/`console.warn` 零引用；console 调用只有 9 处 `console.error`（`index.js` 6 处、`utils.js` 3 处），全部走 stderr。原始探针 stdout 10 行、10 行 JSON、0 行非 JSON。
- **入站鉴权：** 无需（stdio）。唯一凭据是 `TBA_API_KEY`，在 `getApiKey()` 中懒读取。未设置 → `[error] TBA_API_KEY environment variable is required but not set…`，退出码 1，stdout 0 B；纯空白（`"   "`）→ `…is set but empty…`，退出码 1，stdout 0 B；堆栈只进 stderr。
- **Host / Origin / CORS：** 不适用（无监听）。
- **Docker / 清单：** 仓库 `Dockerfile` 是 distroless（`gcr.io/distroless/nodejs26-debian13:nonroot`，`USER 65532:65532`）的 stdio 镜像，无 EXPOSE；`docker/healthcheck.mjs` 以 stdio 启动 `dist/index.js` 发 `initialize`；`server.json` 注册项声明 transport `stdio` 与一个必填密钥 `TBA_API_KEY`；`plugin/.mcp.json` 用 `npx -y @withinfocus/tba-mcp-server@2.1.3`。

## 工具与实测（Node v22.24.0）

- `initialize`（协议 2025-06-18）→ `serverInfo {"name":"The Blue Alliance MCP Server","version":"2.1.3"}`，capabilities 含 `tools` 与 `resources`（`listChanged: true`），扩展 `io.modelcontextprotocol/skills {directoryRead: true}`；`instructions` 为简短侦察说明。`tools/list` → **89 个工具，89/89 带 annotation**（样例 `get_team`：`{"readOnlyHint":true,"destructiveHint":false,"idempotentHint":true,"openWorldHint":true,"title":"Get FRC Team Profile"}`）；89 个 title。
- 工具调用跑在进程内桩 `fetch` 上（`--import` 预加载，把 URL 与请求头记到文件，并返回符合 schema 的固定 JSON）：`get_status` → `/status`；`get_team {team_key:"frc254"}` → `/team/frc254`；每个请求都恰好携带 `X-TBA-Auth-Key: fake-key-abc123` 和 `Accept: application/json`，目标 `www.thebluealliance.com`。未发起真实网络请求，也不存在真实 key。
- `get_team {team_key:"frc254; rm -rf /"}` → `isError: true`、`Input validation error: Invalid arguments for tool get_team: team_key: Team key must be in format frcXXXX`（Zod `^frc\d+$` 在构造 URL 之前拦截）。
- `get_event {event_key:…}`：`event_key`、`match_key`、`district_key`、`media_tag` 的 schema 是普通 `z.string()` 无正则，handler 直接拼 `/event/${event_key}`。实测请求 URL：`…/api/v3/event/2025casj`、`…/api/v3/event/../../status`、`…/api/v3/event/2025casj?x=1#frag`、`…/api/v3/event/@evil.example/x`。全都仍在 `https://www.thebluealliance.com`（密钥本来就是发往该源；fetch 会规范化 `..`），无跨主机逃逸 —— 仅输入校验缺口，记观察项。桩返回结构不匹配 → `isError: true` 工具错误 `Error: [...]`，不会抛成 JSON-RPC 错误。
- 未知工具 `nope` → JSON-RPC 错误 `-32602 Tool nope not found`。多余未知参数（`get_team {team_key:"frc254", extra:"x"}`）被 SDK/Zod 对象剥离，调用成功。
- 失败路径（读 `utils.js`/`handlers.js` 代码，并经同一 `catch` 在探针中实测）：HTTP 错误、网络错误或响应不满足该工具的 Zod schema 都会变成 `isError: true`、以 `Error: ` 开头的文本结果，只记 stderr；探针里桩负载不匹配正是这样返回，从未抛成 JSON-RPC 错误。

## 观察项（未上报）

- 除 `team_key` 与 `district_abbreviation` 外的键输入是无约束字符串，直接拼进请求路径；`?`、`#`、`..` 会改变 `www.thebluealliance.com` 上的请求目标但无法换主机。加固方式是 `encodeURIComponent` 或照 `TeamKeySchema` 加正则。
- `makeApiRequest` 调 `fetch` 未带 `AbortSignal.timeout`，TBA 响应挂起时该工具调用会一直挂住（代码无超时）。
- `engines` 声明 node >=26（README 也写“需要 Node.js 26 或更高”）；依赖 SDK 只要求 >=20，本次在 Node v22.24.0 上发布的 2.1.3 运行正常。属版本/文案漂移，非缺陷。
- skills 扩展从包自身的 `skills/` 目录加载（由 `import.meta.url` 解析，不依赖工作目录）；技能内容是静态 Markdown，工具不写盘。

## 方法说明

- tarball 取自 `registry.npmjs.org`（sha1 与 `dist.shasum` 核对一致），解包后把 `package.json`+`dist/`+`skills/` 复制进 `tmp/c483/proj/app`，`npm install --omit=dev --no-audit --no-fund --registry=https://registry.npmjs.org/` → 25 MB `node_modules`（54 个包、SDK server 2.6.0），rc 0（仅 EBADENGINE 警告）。
- 探针：`tmp/c483/proj/p1.mjs`（stdio 原始 JSON-RPC，精简 env + 假 HOME `/tmp/c483_home` + 假 key，`--import proj/fetchmock.mjs` 预加载桩 `fetch`；统计 stdout JSON/非 JSON 行并打印请求日志）、`tmp/c483/proj/p2.mjs`（initialize 完整结果 + 多余参数调用）。缺 key / 空 key 运行：`tmp/c483/nokey_{out,err,rc}.txt`、`emptykey_{out,err,rc}.txt`。
