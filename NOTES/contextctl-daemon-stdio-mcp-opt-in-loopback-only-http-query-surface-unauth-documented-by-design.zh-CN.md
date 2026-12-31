# `@contextctl/daemon` 1.1.3：Contextctl 守护进程 —— MCP 走 stdio，另有一个需显式开启、只绑数字回环、无鉴权的 HTTP 查询面（已在文档中写明）

**结论。** `@contextctl/daemon` 1.1.3（Contextctl CLI、MCP 服务器、HTTP 适配器与运行时组合；npm；MIT；只有 1.1.2 与 1.1.3 两个版本，均为 2026-08-30 发布；261 个文件，解包 1,229,740 B；shasum `58479234…`，tarball sha256 `620fcfbe…`；`bin contextctl` → `bin/contextctl.mjs`；`engines node >=24.18.0 <25`；`type: module`；仓库 `TEAM-SEAM-contextctl/contextctl` 公开、未归档、3 星、`has_issues: true`、有 `SECURITY.md`；周下载 2026-12-23..29 = 24）。判定：**not a finding (by design)** —— 守护进程默认不开任何端口（MCP 只走 stdio），HTTP 面只有在显式设置 `CONTEXTCTL_HTTP_PORT` 时才打开，且拒绝任何非数字回环的绑定地址（包括 `0.0.0.0` 与 `localhost`）；`SECURITY.md` 明确写明该面无鉴权、超出回环需自行加代理。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball `npm i --omit=dev` 进 `tmp/c379/proj/package`；隔离 `HOME=tmp/c379/home`；用 `contextctl install-assets --yes` 安装嵌入模型；仅在 127.0.0.1:38470 起了一个本地假 Qdrant 只为满足必填的 `CONTEXTCTL_QDRANT_URL`——启动期间守护进程对它 0 次请求，HTTP 查询在空目录下完成）**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c379/npm.json`、`tmp/c379/dl.json`、`tmp/c379/src/package/`） | 1.1.3 为最新（2026-08-31T05:14:00Z；1.1.2 为 2026-08-30；创建 2026-08-30）；MIT；261 个文件，解包 1,229,740 B；shasum `584792346776c4be13371f88240257fb3306d9e7`，tarball sha256 `620fcfbe9e27aa182c1208a0e0e54e4532c63ed785974ba87dc5b6972985bc64`；依赖 `@contextctl/ingestion-indexing`、`@contextctl/registry-lifecycle`、`@contextctl/selection-delivery`（均 1.1.3）；`engines node >=24.18.0 <25`；无 npm `scripts`；周下载 24（0/3/2/2/10/2/5） |
| B | `contextctl --version` / `--help` | `contextctl 1.1.3`，rc 0；韩文帮助列出 install-assets / doctor / demo init / source add / ingest / cards approve / query / serve |
| C | 不设 `CONTEXTCTL_QDRANT_URL` 跑 `contextctl serve` | rc 0，stderr `[qdrant_endpoint_required] CONTEXTCTL_QDRANT_URL 이 필요합니다…`，无监听端口（`ss` 19 → 19） |
| D | 不设 `CONTEXTCTL_HTTP_PORT` 跑 `serve`（已设假 Qdrant URL、隔离 `HOME`） | 进程存活，只有 stdio：`ss` **无新监听**（20 → 20，20 含探针自己的假 Qdrant）；stdin 关闭后 rc 0 |
| E | stdio MCP（`tmp/c379/probe.py` → `probe_out.json`） | `initialize` → `serverInfo {name:"contextctl-selection", version:"0.0.0"}`，协议 2025-06-18，capabilities `tools`；`tools/list` → **1** 个工具 `resolve_context`（`{query: string, maxContextCharacters?: number}`） |
| F | `CONTEXTCTL_HTTP_PORT=38461` 跑 `serve`（host 默认 127.0.0.1） | `ss` → `LISTEN 127.0.0.1:38461`（21 行 = 基线 19 + 假 Qdrant + 守护进程）；HTTP 查询面就绪 |
| G | HTTP 路由行为（`tmp/c379/probe.py`） | `GET /` → **404** `{"error":{"code":"not_found","retriable":false}}`；`GET /v1/context/resolve` → **400** `invalid_request`（先匹配路径再看方法）；带 `Origin: https://evil.example` 的 `OPTIONS /v1/context/resolve` → **405** `method_not_allowed`，**无任何 `Access-Control-*` 头**；带 `Host: evil.example:38461`、`Origin: https://evil.example`、请求体 `{"query":"what is contextctl"}` 且**无任何凭据**的 `POST /v1/context/resolve` → **200** 完整解析 JSON（`policy.payloadSchemaVersion 3`、`selection-lexical-v4` 等）；`text/plain` 发 `notjson` → 400 `invalid_request`；发 `[]` → 400 `invalid_request` |
| H | 恶意绑定地址（`tmp/c379/probe2.py` → `probe2_out.json`） | `CONTEXTCTL_HTTP_HOST=0.0.0.0` → rc 8，stderr `CONTEXTCTL_HTTP_HOST must be a numeric loopback address because v1 HTTP has no authentication`；`CONTEXTCTL_HTTP_HOST=localhost` → 同样 rc 8 报错；只设 `CONTEXTCTL_HTTP_HOST=127.0.0.1` 不设 `CONTEXTCTL_HTTP_PORT` → rc 8 `CONTEXTCTL_HTTP_HOST requires CONTEXTCTL_HTTP_PORT` |
| I | `CONTEXTCTL_HTTP_HOST=127.0.0.2 CONTEXTCTL_HTTP_PORT=38463` | `ss` → `127.0.0.2:38463`；带 `Origin: https://evil.example`、无凭据的 `POST /v1/context/resolve` → **200**；用 VM 非回环地址 `169.254.113.178:38463` 连接 → `Connection refused` |
| J | 探针结束后的监听端口 | `ss` 回到 20（停掉假 Qdrant 后回到基线 19）；守护进程收到 SIGTERM 后 rc 0 退出；无残留 node 进程 |

**出处。**

- `dist/main.js` L502-519 `readHttpPort(env)`：未设 `CONTEXTCTL_HTTP_PORT` 就返回 `undefined`（不监听），注释写明“缺省关闭是因为查询面无鉴权：打开它必须是运维人员显式要求，绝不能因为守护进程启动就发生”。L521-536 `readHttpBinding(env)`：默认 `127.0.0.1`，任何不满足 `isLoopbackAddress` 的值都抛 `TypeError("CONTEXTCTL_HTTP_HOST must be a numeric loopback address because v1 HTTP has no authentication")`；故意拒绝主机名（“连 `localhost` 都是本进程之外解析的名字”）。L538-545 `isLoopbackAddress`：`::1` 或严格的 `127.x.y.z` 十进制点分四段。L547-568 `listenHttpServer`：再查一次回环不变量后 `server.listen(port, host)`。L585 `runDaemon`：`readHttpBinding` 在打开数据库和加载模型之前执行。L652-663：只有存在绑定才创建并监听 `createDeliveryHttpServer(runtime.httpHandler, …)`。L704：MCP 走 stdio（`runStdioServer`）；包内没有任何 MCP-over-HTTP 监听（`dist/main.js` 只有一处 `listen(` 调用）。
- `@contextctl/selection-delivery/dist/infrastructure/http/http-query-handler.js` L4 `RESOLVE_PATH = "/v1/context/resolve"`；L22-29：该路径只服务 POST（其它方法 → 405 `method_not_allowed`），其余路径 → 404 `not_found`；请求体必须是带字符串 `query` 的 JSON 对象（否则 400 `invalid_request`）。整个 handler 没有任何鉴权检查，也不看 `Origin`/`Host`；`node-http-server.js`（157 行）只写出带 `content-type: application/json` 的 JSON 响应。
- `SECURITY.md` §Operational security boundaries：“The optional HTTP surface is unauthenticated and restricted to numeric loopback addresses. Put authentication and TLS in a separate proxy if it must be reached across a network.” 配置文档（韩文）：HTTP 面默认关闭，`CONTEXTCTL_HTTP_PORT` 才开启，`CONTEXTCTL_HTTP_HOST` 默认 `127.0.0.1`、只接受数字回环，“v1 HTTP 에는 인증 계층이 없습니다”。
- 上游 `TEAM-SEAM-contextctl/contextctl`：公开、未归档、MIT、3 星、`has_issues: true`、最后推送 2026-09-10T04:12:01Z、1 个 open issue，`SECURITY.md` 指向 GitHub 私密通告。

**说明。**

- (1) 按设计：无鉴权的 HTTP 面需显式开启，启动时限定为数字回环（已实测：`0.0.0.0` 与 `localhost` 被拒、非回环地址不可达），只服务一条只读路由，且 `SECURITY.md` 与配置文档都写明无鉴权。
- (2) 观察项，非缺陷：既不校验 `Host` 也不校验 `Origin`，因此若浏览器被诱导把某个域名解析到 127.0.0.1（DNS 重绑定），可以 POST `/v1/context/resolve` 并读回已批准上下文（handler 并不要求 `Content-Type: application/json`）；没有任何 CORS 头，普通跨源浏览器读取被挡。`serverInfo.version` 写死占位 `0.0.0` 而包版本是 1.1.3。`serve` 启动需要 `CONTEXTCTL_QDRANT_URL` 与约 396 MiB 的本地嵌入模型资产。
- (3) 未实测：真实 Qdrant（探针用的是从未被请求的假服务与空目录）、真实已批准 Card / 检索结果、IPv6 `::1` 上的 HTTP、`query`/`ingest` CLI 命令、v24.24.0 之外的 Node 版本。
- (4) 未上报：判定为 by design。

**判定：not a finding (by design)。** 纯 stdio 的 MCP 服务器（1 个工具 `resolve_context`），可选 HTTP 查询面只绑数字回环（默认 `127.0.0.1`，`0.0.0.0`/`localhost` 启动即拒），文档写明无鉴权、对外须经反向代理；实测缺少 `Host`/`Origin` 校验记为观察项。
