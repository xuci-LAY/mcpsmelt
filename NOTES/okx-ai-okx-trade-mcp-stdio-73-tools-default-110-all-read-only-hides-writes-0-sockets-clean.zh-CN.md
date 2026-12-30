# `@okx_ai/okx-trade-mcp` 1.5.3：纯 stdio 的 OKX 交易 MCP 服务器（默认 73 个工具，`--modules all --read-only` 110 个，0 个监听端口）—— clean (probed)

**结论。** `@okx_ai/okx-trade-mcp` 1.5.3（OKX 官方交易 MCP 服务器；npm；MIT；bin `okx-trade-mcp` → `dist/index.js`；8 个文件，解包 1,732,529 B，其中 1.1 MB 的 `index.js.map` 带完整源码；上周下载 1,747 次）是**纯 stdio** 的 MCP 服务器：**不监听任何端口**，没有 HTTP/SSE 传输或相关参数，凭据只来自环境变量或 `~/.okx/config.toml`，`--read-only` 下所有写工具从 `tools/list` 中移除，审计日志写入 `~/.okx/logs/` 且敏感键名自动打码。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball `npm i --omit=dev` 进 `tmp/c373/proj/package`，用 `OKX_PILOT_BINARY_PATH=/bin/true OKX_AUTH_BIN=/bin/true` 跳过 postinstall 二进下载；`OKX_API_BASE_URL` 指向 `http://127.0.0.1:<临时端口>` 上的假 OKX v5 API；隔离 `HOME=tmp/c373/home`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c373/npm_okx.json`、`tmp/c373/okx/package/`） | 1.5.3 发布于 2026-12-17T02:49:21Z；创建 2026-03-06；**120 个版本**；MIT；shasum `9c8f9ad2…`，tarball sha256 `3aee806b…`；node >=18；依赖 `@modelcontextprotocol/sdk ^1.26.0`（实装 1.32.3）、`undici ^6.0.0`、`smol-toml ^1.3.4`、`yauzl ^3.2.1`；npm 元数据**没有 `repository` 字段**；维护者中有两个 `@okg.com` 邮箱 |
| B | 静态阅读（`dist/index.js` + `index.js.map` 还原 85 个源文件到 `tmp/c373/okx_src/`） | `src/index.ts` 只引入 `StdioServerTransport`，`server.connect(transport)`（L163-164）；没有 `--transport`/`--port`/`cors`，无 SSE/Streamable HTTP 代码；唯一的 `listen(` 是 Windows 下给 `okx-auth` 令牌传递用的命名管道 `\\.\pipe\okx-auth-<random>` |
| C | `--version` / `--help` | `1.5.3 (73490267)`；帮助列出 `--modules`、`--profile`、`--site`、`--read-only`、`--demo`、`--live`、`--no-log`、`--log-level` 及环境变量 `OKX_API_KEY/OKX_SECRET_KEY/OKX_PASSPHRASE/OKX_SITE/OKX_API_BASE_URL/OKX_TIMEOUT_MS`；没有任何传输/主机/端口选项 |
| D | `--modules market` 无凭据（`tmp/c373/probe.py` → `probe_out.json`） | `serverInfo {name:"okx-trade-mcp", version:"1.5.3"}`，协议 2025-06-18，capabilities `{tools:{}}`；**21 个工具**（`market_get_ticker` … `system_get_capabilities`）；`market_get_ticker {instId:"BTC-USDT"}` → `GET /api/v5/market/ticker?instId=BTC-USDT`，User-Agent `okx-trade-mcp/1.5.3`，无 OK-ACCESS 头 |
| E | 默认参数、无凭据 | initialize 正常；**73 个工具**（38 个 `readOnlyHint: true`），含写工具 `spot_place_order`、`swap_close_position`、`account_transfer` 等；`account_get_balance` / `spot_place_order` → 文本 JSON `"error": true, "type": "AuthenticationError", "message": "okx-auth returned empty token.", "suggestion": "Run `okx auth login` …"`，`capabilities.readOnly: false, hasAuth: false` |
| F | 假凭据（`OKX_API_KEY=FAKEKEY123 OKX_SECRET_KEY=FAKESECRET OKX_PASSPHRASE=FAKEPASS`）+ `account_get_balance {}` | `GET /api/v5/account/balance`，带 `OK-ACCESS-KEY: FAKEKEY123`、`OK-ACCESS-SIGN`（base64 HMAC，前缀 `TrJn5WAFZKSZE31r`）、`OK-ACCESS-TIMESTAMP`、`OK-ACCESS-PASSPHRASE: FAKEPASS`；secret key 未出现在响应、stderr 或日志中 |
| G | 未知工具 `no_such_tool` | 返回**工具结果**（非 JSON-RPC 错误），文本 JSON `"error": true, "type": "OkxApiError", "code": "TOOL_NOT_AVAILABLE", "message": "Tool \"no_such_tool\" is not available in this server session."`；所有见到的工具错误（E、G）都**没有 `isError: true`** |
| H | `--read-only --modules all` + 假凭据（`tmp/c373/probe2.py` → `probe2_out.json`） | **110 个工具**，没有一个匹配 `place_`、`cancel`、`amend`、`transfer`、`set_leverage`、`close_position` —— 写工具直接从 `tools/list` 移除，不只是拒绝执行 |
| I | 服务器运行时的监听端口（`ss -ltnpH`） | 只有基线 19 + 探针自己的假 HTTP 服务；**node 监听 0 个**；stdin 关闭后 rc 0 退出 |
| J | 隔离 `HOME` 下服务器写入的文件 | `~/.okx/update-check.json`（npm registry 版本检查：`{"@okx_ai/okx-trade-mcp":{"latestVersion":null,"checkedAt":…,"failed":true}}`）、`~/.okx/pilot-cache.json`（`{"127.0.0.1":{"mode":"direct",…}}`）、`~/.okx/logs/trade-2026-12-30.log`（2 行 JSON：tool、durationMs、params、result；文件里**没有** `FAKE*` 凭据） |
| K | npm 页面 / 仓库 | npm 元数据无 `repository`，README 指向 monorepo 内的 `../../README.zh-CN.md`；维护者 `zhangzb2007`、`mark.z`（yongzhe.zhang@okg.com）、`mychaint`、`oker_steve`（shaolong.wang@okg.com）、`ydh1000`。从 tarball 找不到公开 GitHub 仓库，无可上报对象 |

**出处。**

- `src/index.ts` L2、L162-164：`import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";` → `const server = createServer(config, logger); const transport = new StdioServerTransport(); await server.connect(transport);`（`createServer` 是 `src/server.ts` 里的 MCP `Server` 工厂，不是 `http.createServer`）。
- `src/index.ts` L143：`checkForUpdates("@okx_ai/okx-trade-mcp", SERVER_VERSION);` → `core/src/utils/update-check.ts`：`fetch` 请求 `https://registry.npmjs.org/<pkg>`（或 `npm_config_registry` / `.npmrc`），3 秒超时，24 小时缓存写 `~/.okx/update-check.json`，失败负缓存 1 小时；只读版本号。
- `scripts/postinstall.js`（10,303 B，`npm install` 时运行）：先往 stderr 打中英双语“切勿在 Agent 对话中发送 API Key”提示，然后 best-effort 从 `https://{static.jingyunyilian.com, static.okx.com, static.coinall.ltd}/upgradeapp/tools/{pilot,oauth}/<platform>/…` 下载两个原生二进制到 `~/.okx/bin/{okx-pilot,okx-auth}`；每个文件的大小 + SHA-256 对照**同一 CDN** 提供的 `checksum.json` 校验；拒绝 HTTPS→HTTP 跳转；设了 `OKX_PILOT_BINARY_PATH` / `OKX_AUTH_BIN` 就跳过；任何失败都不阻塞 `npm install`。
- `core/src/auth/update-check.ts` + `installer.ts`：运行时 `ensureAuthBinaryLatest()` 再次拉取该 CDN 的 checksum（2 小时缓存），SHA 不同就重装 `okx-auth`；`binary.ts` 用 `spawn("okx-auth", ["token"])` 并通过管道/stdout 读令牌。
- `core/src/utils/logger.ts` L14、L89、L125：`TradeLogger` 把 `{timestamp, level, tool, durationMs, params, result}` 逐行追加到 `~/.okx/logs/trade-YYYY-MM-DD.log`（保留 30 天，默认**开启**，`--no-log` 关闭）；键名匹配 `/apiKey|secretKey|passphrase|password|secret/i` 的值替换为 `[REDACTED]`。
- `core/src/config.ts` L172-176：base URL 优先级 `OKX_API_BASE_URL` → toml `base_url` → site 表（`www/eea/us/tr.okx.com`）；校验只要求以 `http://` 或 `https://` 开头。
- `core/src/pilot/manager.ts`：“pilot” 是通过 `undici` `Agent` 自定义 `lookup` 把域名解析到 OKX 代理节点 IP 的加速路径（节点列表来自 `okx-pilot` 二进制）；不打开本地端口。

**说明。**

- (1) 传输：纯 stdio，0 个 socket —— 不进 transport 表面条目（`transport_surface.py` 未改，仍为 168）。
- (2) 观察项：工具级错误（缺凭据、未知工具）以 `content` 文本 JSON `"error": true` 返回且**不带 `isError: true`**；未知工具返回工具结果而非 JSON-RPC `-32602`；`OKX_API_BASE_URL` 接受明文 `http://`；无凭据时默认模块仍列出 73 个工具（含写工具），调用时报 `AuthenticationError`、`hasAuth: false`；审计日志默认开启，完整记录工具参数与结果（含余额）30 天；`npm install` 会下载两个原生二进制（校验锚定在同一 CDN，仅 HTTPS）；启动时向 npm registry 做一次版本检查；tarball 附带 1.1 MB 的 source map（含完整 `sourcesContent`）。
- (3) 未实测：真实 OKX 账户与线上 API（1.5.3 默认的 `www.okx.com` 端点被本地假服务替代）、下载的 `okx-auth` 二进制的 `okx auth login` OAuth 流程、`okx-pilot` 代理解析、WebSocket 私有频道、bot/earn/skills 模块的调用（只列了工具）。
- (4) 未上报：判定为 clean；从包里没有识别出公开的 issue 跟踪地址。

**判定：clean (probed)。** 纯 stdio 的 OKX 交易 MCP 服务器：无凭据时 21 个行情工具，默认 73 个工具，`--modules all` 110 个且 `--read-only` 下无写工具；凭据来自环境变量/toml；出站只去配置的 OKX API 地址；0 个监听端口；无遥测。
