# @withinfocus/statbotics-mcp-server 2.0.2 — 纯 stdio 的只读 Statbotics REST 封装，12/12 工具带 annotation，日志走 stderr，可选 API key 只发固定主机（clean，已实测）

**判定：** clean（probed）—— 在 Node v22.24.0（Linux）上从 npm 发布 tarball 实测（复用同版本依赖树 `@modelcontextprotocol/server` 2.6.0，`node_modules` 25 MB）。未发现缺陷。服务仅用 stdio（`@modelcontextprotocol/server` 2.6.0 的 `serveStdio`），日志只写 stderr（`console.error`），stdout 除 JSON-RPC 外无输出（原始运行 21/21 行 JSON，0 行非 JSON；stderr 每行都是服务自己的 `[info]`/`[error]` 日志）。12 个只读 GET 工具全部带完整 annotation（readOnlyHint true、destructiveHint false、idempotentHint true、openWorldHint true、title）。对外请求只发往固定主机 `https://api.statbotics.io`，可选密钥从 `STATBOTICS_API_KEY` 读取后只放进 `X-API-Key` 头（未设、空白或未展开的 `${…}` 占位符则不发送，服务照常运行）。`team`、`year` 等数值由 Zod 校验，列表端点查询串用 `URLSearchParams` 构造；`event`、`match` 是普通字符串直接拼进 URL 路径（仅同一主机，列观察项）。

## 基本信息

- npm `@withinfocus/statbotics-mcp-server` 2.0.2 —— “Statbotics MCP Server”。MIT；ESM；`bin` `mcp-server-statbotics` → `dist/index.js`；engines node >=26、pnpm >=12（Node 22 上若安装会报 EBADENGINE 警告，本次无需新装）；10 个版本，2.0.2 发布于 2026-12-23T14:21:40.468Z；47 个文件、解包 133,585 B（`dist/tools.js` 14,363 B、`README.md` 7,688 B / 219 行、`dist/schemas.js` 4,855 B、`dist/index.js` 2,905 B、`dist/utils.js` 2,645 B、`dist/server.js` 1,858 B、`dist/skills.js` 1,736 B、`dist/handlers.js` 1,497 B；`skills/` 下 4 个侦察技能，各含 `SKILL.md` 与 3 个参考文件，共 16 个文件）；tarball 32,478 B，sha1 `bd2392d2…` = `dist.shasum`，sha256 `ec2e9c2a…`。
- 依赖（精确锁定）：`@modelcontextprotocol/server` 2.6.0、`zod` 4.6.7、`shx` 0.4.0（与同作者 `@withinfocus/tba-mcp-server` 2.1.3 的依赖集完全相同，探针直接复用其实装依赖树）。
- 周下载 2026-12-25..31 = **221**（47/41/28/28/24/32/21）。
- 仓库 `withinfocus/statbotics-mcp-server`：公开、MIT、1 star、0 fork、`main`、has_issues true、未归档，创建 2026-03-03T23:59:59Z，最后推送 2026-12-30T07:04:33Z；树 147 项 / 112 blob。根目录无 `SECURITY.md`，`.github/SECURITY.md` 也 404，GitHub PVR `enabled: false`。真实 open issue 为 0：3 个 open 项和最近 100 条 issues/PRs 全部是 PR（版本升级、“Migrate to MCP TypeScript SDK v2”、“Add Claude plugin bundle and marketplace”、“Add Statbotics analytics skills over MCP”）。没有任何 issue/PR 提到 stdout、监听或鉴权。

## 传输面

- **纯 stdio。** 唯一传输是 `serveStdio(() => createServer(version, …), { onerror })`；无 HTTP/SSE/WS 代码、无监听、无端口、无 `--transport` 参数。对 `dist/*.js` 静态扫描：1 处 `fetch(`（在 `utils.js`，发往硬编码的 `https://api.statbotics.io${endpoint}`），`node:http`/`node:https`/`node:net`/`node:tls` 零引用，`process.stdout` 零引用，`console.log`/`console.info`/`console.warn` 零引用，无写盘、无子进程；console 调用只有 `console.error`（`index.js` 6 处、`utils.js` 的 `log()` 1 处），全部走 stderr。原始探针 stdout 21 行、21 行 JSON、0 行非 JSON。
- **入站鉴权：** 无需（stdio）。唯一凭据是可选的 `STATBOTICS_API_KEY`，在 `getApiKey()` 中懒读取；未设、纯空白（`"   "`）或未展开的 `${user_config.statbotics_api_key}` 占位符 → 不发送 `X-API-Key` 头，服务正常启动。遇到 401/403 会在错误信息里提示该环境变量，只记 stderr，并作为 `isError` 工具结果返回。
- **Host / Origin / CORS：** 不适用（无监听）。出站主机硬编码 `api.statbotics.io`。
- **Docker / 清单：** 仓库 `Dockerfile` 是 distroless（`gcr.io/distroless/nodejs26-debian13:nonroot`，`USER 65532:65532`）的 stdio 镜像，无 EXPOSE，`HEALTHCHECK` 跑 `docker/healthcheck.mjs`；`server.json` 声明 transport `stdio` 与一个可选密钥 `STATBOTICS_API_KEY`（`isRequired: false`）；`plugin/.mcp.json` 用 `npx -y @withinfocus/statbotics-mcp-server@2.0.2` 并设 `STATBOTICS_MCP_SKILLS=off`。

## 工具与实测（Node v22.24.0）

- `initialize`（协议 2025-06-18）→ `serverInfo {"name":"Statbotics MCP Server","version":"2.0.2"}`，capabilities 含 `tools` 与 `resources`（`listChanged: true`），扩展 `io.modelcontextprotocol/skills {directoryRead: true}`；`instructions` 为 EPA/预测的简短说明。`tools/list` → **12 个工具，12/12 带 annotation**（样例 `get_year`：`{"readOnlyHint":true,"destructiveHint":false,"idempotentHint":true,"openWorldHint":true,"title":"Get FRC Season Statistics (Single Year)"}`）；12 个 title；名称 `get_year,get_years,get_team,get_teams,get_team_year,get_team_years,get_event,get_events,get_team_event,get_team_events,get_match,get_matches`。
- 工具调用跑在进程内桩 `fetch` 上（`--import` 预加载，把 URL 与请求头记到文件，并返回符合 schema 的固定 JSON）：`get_year {year:2024}` → `/v3/year/2024`；`get_team {team:254}` → `/v3/team/254`；`get_team_year` → `/v3/team_year/254/2024`；`get_team_event` → `/v3/team_event/254/2024flor`；`get_match` → `/v3/match/2024flor_qm20`；列表工具打到 `/v3/years`、`/v3/events?year=2024&country=USA&metric=epa&limit=5`、`/v3/matches?team=254&event=2024flor&elim=false&ascending=false&limit=10&offset=2`。所有请求都恰好带 `Accept: application/json` 与 `X-API-Key: fake-key-abc123`，主机只有 `api.statbotics.io`。未发起真实网络请求，也不存在真实 key。
- 输入校验：`get_team {team:"254; rm -rf /"}` → `isError: true`、`Input validation error: Invalid arguments for tool get_team: team: Invalid input: expected number, received string`；`get_team {team:0}` → `Too small: expected number to be >=1`；`get_events {limit:1001}` → `Too big: expected number to be <=1000`。`get_year` 的 schema 暴露 `year` 为整数 2002..2028。
- 查询串转义：`get_events {country:"USA&limit=99999#x", metric:"a b&c=d"}` → `?country=USA%26limit%3D99999%23x&metric=a+b%26c%3Dd`（URLSearchParams 编码 `&`、`=`、`#` 与空格），筛选值无法注入额外 API 参数。
- `get_event {event:…}`：`EventKeySchema` 与 `MatchKeySchema` 是普通 `z.string()` 无正则，handler 直接拼 `/v3/event/${event}`。实测请求 URL：`/v3/event/2024flor`、`/v3/event/../../v3/team/254`、`/v3/event/2024flor?x=1#frag`、`/v3/event/@evil.example/x`、`/v3/event/https://evil.example/x`。全都仍在 `https://api.statbotics.io`（密钥本来就是发往该源；fetch 会规范化 `..`，且前缀本身带路径），无跨主机逃逸 —— 仅输入校验缺口，记观察项。桩返回结构不匹配（期望对象却给了数组）→ `isError: true` 工具错误 `Error: [...]`，不会抛成 JSON-RPC 错误。
- 未知工具 `nope` → JSON-RPC 错误 `-32602 Tool nope not found`。多余未知参数（`get_team {team:254, extra:"x"}`）被 SDK/Zod 对象剥离，调用成功。
- 失败路径（读 `utils.js`/`handlers.js` 代码，并经同一 `catch` 在探针中实测）：HTTP 错误、网络错误或响应不满足该工具的 Zod schema 都会变成 `isError: true`、以 `Error: ` 开头的文本结果，只记 stderr。

## 观察项（未上报）

- `event`、`match` 键是无约束字符串，直接拼进请求路径；`?`、`#`、`..` 会改变 `api.statbotics.io` 上的请求目标但无法换主机。加固方式是 `encodeURIComponent` 或加键名正则。
- `makeApiRequest` 调 `fetch` 未带 `AbortSignal.timeout`，Statbotics 响应挂起时该工具调用会一直挂住。
- `getApiKey()` 会把任何形如 `${…}` 的值静默当作无 key；无害（不发送 key），但只在代码注释里说明。
- `engines` 声明 node >=26；依赖 SDK 只要求 >=20，2.0.2 在 Node v22.24.0 上运行正常。属版本文案漂移，非缺陷。
- skills 扩展从包自身的 `skills/` 目录加载（由 `import.meta.url` 解析）；内容为静态 Markdown，不写盘。

## 方法说明

- tarball 取自 `registry.npmjs.org`（sha1 与 `dist.shasum` 核对一致），解包后把 `package.json` + `dist/` + `skills/` 放进 `tmp/c484/proj/app`，复用 `tmp/c483` 已安装的同一依赖树（`@modelcontextprotocol/server` 2.6.0 / `zod` 4.6.7 / `shx` 0.4.0，54 个包、25 MB）；三个锁定依赖与 c483 的 package.json 完全一致，无需重新安装。
- 探针：`tmp/c484/proj/p1.mjs`（stdio 原始 JSON-RPC，精简 env + 假 HOME `/tmp/c484_home` + 假 key，`--import proj/fetchmock.mjs` 预加载桩 `fetch`；统计 stdout JSON/非 JSON 行并打印请求日志）、`tmp/c484/proj/p2.mjs`（initialize 完整结果 + 多余参数调用），按 key / 空白 / 占位符 / 未设 四种模式各跑一遍。
