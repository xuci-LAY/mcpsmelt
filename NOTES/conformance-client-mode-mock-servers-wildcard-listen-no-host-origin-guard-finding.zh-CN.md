# `@modelcontextprotocol/conformance` 0.2.0：官方 MCP 一致性测试框架 —— client 模式的 mock server 用 `listen(0)` 不带 host 监听全部网卡，且不校验 `Host`/`Origin`（finding，low）

**结论。** `@modelcontextprotocol/conformance` 0.2.0（官方 Model Context Protocol 一致性测试框架；npm；MIT；2025-11-11 起 28 个版本，0.2.0 发布于 2026-12-17T14:49:32Z；6 个文件，解包 1,037,476 B；shasum `d442cd74…`，tarball sha256 `b7e1852a…`；`bin` `conformance` → `dist/index.js`；`type: module`；依赖 `express ^5.1.0`、`@modelcontextprotocol/sdk ^1.29.0`、`ajv`、`ajv-formats`、`jose`、`undici`、`@octokit/rest`、`commander`、`eventsource-parser`、`yaml`、`zod`；仓库 `modelcontextprotocol/conformance` 公开、未归档、165 星、148 fork、247 个 open issue、`has_issues: true`、无 `SECURITY.md`；周下载 2026-12-23..29 = 445,819）。判定：**finding (low)** —— `client` 模式下测试框架用 `.listen(0)` 不带 host 参数启动 mock MCP server，Node 因此绑定到通配地址（`*:<port>`）；mock server 不检查 `Host` 或 `Origin`（无重绑定防护、无 CORS 头、无鉴权）。client 运行期间，发往宿主机非回环地址的请求会被 mock MCP server（`auth/*` 场景下还有 mock 授权服务器）应答。唯一绑定回环的是 OAuth 回调服务器（`listen(port, "127.0.0.1")`）。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，取消代理；发布 tarball 解到 `tmp/c382/src/package/`，`npm i --omit=dev --ignore-scripts` 到 `tmp/c382/proj/package`；隔离 `HOME=tmp/c382/home`）**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c382/npm.json`、`tmp/c382/dl.json`、`tmp/c382/src/package/`、`tmp/c382/pkg.tgz`） | 0.2.0 为最新（2026-12-17T14:49:32.703Z），2025-11-11 起 28 个版本；MIT；6 个文件，解包 1,037,476 B；shasum `d442cd748b1bd8a16a4d1871300359e5b015a475`，tarball sha256 `b7e1852a896cf6ce56eda0e0c539f1f090b3044dfbe6dedfe0ddae0c5efa81ef`；`bin` `conformance` → `dist/index.js`（打包单文件 983,791 B，2,817 行）；依赖 `@modelcontextprotocol/sdk ^1.29.0`、`@octokit/rest ^22.0.0`、`ajv ^8.20.0`、`ajv-formats ^3.0.1`、`commander ^14.0.2`、`eventsource-parser ^3.0.8`、`express ^5.1.0`、`jose ^6.1.2`、`undici ^7.25.0`、`yaml ^2.8.2`、`zod ^4.3.6`；周下载 445,819（85,135/77,248/63,459/51,138/49,906/57,818/61,116） |
| B | 仓库信息（`tmp/c382_gh_repo.json`、`tmp/c382_issues.json`） | `modelcontextprotocol/conformance` 公开、未归档、165 星、148 fork、247 个 open issue、最后推送 2026-12-29T09:39:21Z、`has_issues: true`、`SECURITY.md` 返回 404；近期 issue 多为非成员的场景提案；按 `listen`、`bind host`、`127.0.0.1`、`0.0.0.0`、`loopback mock` 搜索，未见关于测试框架自身监听绑定的 issue |
| C | 静态监听清点（对 `tmp/c382/src/package/dist/index.js` 做 grep） | 共 **11 处 `.listen(`，其中 10 处不带 host**（`listen(0)`，L1671 ×4、L1688 ×4、L2710、L2744），1 处绑定回环（`listen(e, "127.0.0.1", …)`，OAuth 回调服务器，L2725）；`Access-Control` 0 处；字面 `0.0.0.0` 0 处；无遥测库（sentry/posthog/mixpanel/segment 均为 0）；包内出站地址是文档链接和测试夹具 |
| D | CLI（`HOME=tmp/c382/home node dist/index.js --help`、`client --help`、`list`；输出见 `tmp/c382/cli_help.out`） | rc 0：命令有 `client`、`server`、`authorization`、`tier-check`、`new-sep`、`sdk`、`traceability`、`list`；`client --help` 有 `--command`、`--scenario`、`--suite`、`--timeout`、`--spec-version`、`--force`、`--requirements` —— **没有 `--host` 或绑定选项**；`list` 列出 server、client、authorization-server 三类场景（含 `dns-rebinding-protection`、`http-header-validation`） |
| E | `node dist/index.js client --command ./dummy_client.sh --scenario initialize --timeout 20000`（dummy client 睡 8 秒；`tmp/c382/probe_bind.py` → `tmp/c382/probe_bind_out.json`） | 子进程拿到 `http://localhost:37933`；运行期间 `ss -ltnpH` 出现新监听 **`*:37933`**（属主为 runner 进程 pid 1578），即通配而非回环；退出前后 `ss` 行数 19 → 19（无残留） |
| F | `POST http://<宿主机非回环地址>:45807/mcp` `initialize`，带外部 `Host` 和外部 `Origin` 头（`tmp/c382/probe_lan.py` → `tmp/c382/probe_lan_out.json`） | **200** `{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","serverInfo":{"name":"test-server","version":"1.0.0"},"capabilities":{}}}`；响应头只有 `Content-Type: application/json`（无 `Access-Control-*`、无 `WWW-Authenticate`）；同端口 `GET /` → 400 |
| G | `node dist/index.js client --command ./dummy_client.sh --scenario auth/metadata-default --timeout 20000`（`tmp/c382/probe_auth.py` → `tmp/c382/probe_auth_out.json`） | 同时出现两个通配监听 `*:38793` 与 `*:43071`（mock MCP 资源服务器 + mock 授权服务器）；退出后 `ss` 19 → 19 |
| H | 每次运行前后 `ss -ltnpH` | 19 → 19；无残留 |

`ss` 对通配绑定（`0.0.0.0` / `::`）显示 `*:<port>`；F 的请求发往宿主机的一个非回环地址并得到应答，说明 socket 确实监听在所有网卡上。

**出处。**

- `dist/index.js` L1671 与 L1688：场景 mock 形如 `this.server = http.createServer((req, res) => this.handleRequest(req, res)); … this.server.listen(0, () => { … serverUrl: `http://localhost:${port}` })` —— 共 8 处（initialize、tools_call、sse-retry、request-metadata 及 SEP-2322 client 场景）。
- `dist/index.js` L2710 与 L2744：Express 类 mock，`this.httpServer = this.app.listen(0)`（elicitation-sep1034-client-defaults、sep-2322 request-state）与 `n.listen(0)`（MRTR mock 应用），以及 auth 场景的 mock 授权服务器（`this.app.listen(0)`，base URL `http://localhost:<port>`）。
- `dist/index.js` L2725：唯一回环监听 —— OAuth 回调服务器 `t.listen(e, "127.0.0.1", …)`，服务 `/callback`。
- mock 请求处理函数都不读 `Host` 或 `Origin`（包内的 `Host`/`Origin` 检查属于 `dns-rebinding-protection`、`http-header-validation` 等 **server 侧**场景，测的是被测服务器，不是测试框架自己的 mock）。
- CLI：`client` 命令把 mock server URL 追加到子命令后启动（`Executing client: <command> http://localhost:<port>`），绑回环就够用。

**说明。**

- (1) finding（low）：client 场景运行期间 mock server 对同网段其他主机可达 —— 每场景 `--timeout` 默认 30 秒，客户端卡死时服务器会一直存活（参见上游 issue #598）。局域网内任何人都能驱动 mock MCP server（initialize、tools/list、tools/call，针对合成数据）和 mock 授权服务器（令牌端点）。mock 里没有真实凭据或用户数据，只有合成场景数据。子进程在本机启动并拿到 `http://localhost:<port>`，绑回环不会破坏任何功能。
- (2) 观察项，不属于本 finding：OAuth 回调服务器的 `/callback` 在 HTTP 处理里不校验 `state`，直接回 200 "OK. You can close this page."（测试随后用捕获到的 URL 断言 `state` —— 对测试框架来说没问题）；`authorization` 模式的 `-p` 端口同样绑定 `127.0.0.1`（L2725）；打包文件无遥测；仓库没有 `SECURITY.md`，因此按公开 tracker 起草了 issue（`tmp/c382_issue_body.md`）。
- (3) 上报状态：2026-12-31 在该仓库用 GitHub 创建 issue API 收到 `403 Blocked`（最小标题/正文的探测请求同样被拒，而本账号自己仓库的 issue 创建仍正常）—— 疑似短时间集中提 issue 触发了账号级垃圾内容拦截；留待后续班次重试；截至本笔记未提交任何 issue。
- (4) 未实测：`server` 模式打真实 MCP 服务器；`authorization` 模式打真实授权服务器；`tier-check` / `traceability` / `new-sep` / `sdk` 命令；GitHub Action 封装；v24.24.0 之外的 Node 版本。

**判定：finding (low)。** 官方 MCP 一致性测试框架在 client 模式下把 mock MCP server（以及 auth 场景的 mock 授权服务器）用 `.listen(0)` 不带 host 绑到全部网卡，而它自己的场景正是为了让 MCP server 拒绝外部 `Host`/`Origin`；mock 在非回环地址上无鉴权、无 CORS 头地回应 `initialize`；OAuth 回调服务器是唯一绑定回环的监听。
