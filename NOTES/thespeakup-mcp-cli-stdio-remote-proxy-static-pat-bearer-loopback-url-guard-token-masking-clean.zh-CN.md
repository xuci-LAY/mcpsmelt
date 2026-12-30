# `@thespeakup/mcp-cli` 0.1.1（`mcp-cli`）：SpeakUp 托管 MCP 的 stdio → Streamable HTTP 代理——env 里的静态 `sk_speakup_…` PAT 作 `Authorization: Bearer`、`http://` 仅限回环、stderr 逐行脱敏、拒绝重定向——clean，0 监听（46/周）

**结论。** `@thespeakup/mcp-cli` 0.1.1 是一个小型 stdio 代理，让跑不完 OAuth 的客户端（Claude Desktop）连上 SpeakUp 托管的 `https://mcp.speak-up.pro/mcp`：对客户端说 **stdio** MCP（`StdioServerTransport`），对远端说 **Streamable HTTP**（`StreamableHTTPClientTransport`），凭证是 `SPEAKUP_MCP_TOKEN` 里的长期个人访问令牌（npm；MIT；19 个文件、解包 40,322 B，shasum `3ec42ba1…`；2026-05-27 起 2 个版本，`0.1.1` 于 2026-12-10 发布；bin `mcp-cli` → `dist/index.js`；node >=18.17；唯一依赖 `@modelcontextprotocol/sdk` ^1.29.0，解析为 1.32.3；仓库 TheSpeakUp/speakup-mcp-cli 公开、MIT、0 star、0 open issue；无 `SECURITY.md`）。它是**客户端侧**工具：`dist/` 里 `.listen(`、`createServer`、`http.createServer` 命中 0 次，运行中的代理拥有 **0 个监听 socket**。PAT 不落盘；`SPEAKUP_MCP_URL` 只有当 hostname 字面是回环时才允许 `http://`；每一行 stderr 都过 `maskToken`。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install @thespeakup/mcp-cli@0.1.1 --ignore-scripts` 装到 `/tmp/c342/app`，95 个包；假 Streamable HTTP 远端写在 `tmp/c342/`，监听 127.0.0.1:39411–39414；无真实 PAT）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 配置校验（`probe1.py`，空 stdin） | 无 token → rc 2 `SPEAKUP_MCP_TOKEN is required…`；`sk_speakup_abc` 或 `sk_speakup_` + 31 字符 + `!` → rc 2 malformed（`trim()` 后须匹配 `/^sk_speakup_[A-Za-z0-9_-]{32}$/`）；`ftp://` 与 `file:///etc/passwd` → rc 2 scheme；`not a url` → rc 2；`http://mcp.speak-up.pro/mcp`、`http://localhost.evil.com/mcp`、`http://127.0.0.1@evil.com/mcp`（userinfo → `evil.com`）、`http://[::1]:9/mcp`（hostname 带方括号，`'::1'` 分支永不命中）、`http://[::ffff:127.0.0.1]:9/mcp` → 全部 **rc 2** “refuses non-loopback http://”；`http://127.0.0.1.:9/mcp` 与 `http://0x7f000001:9/mcp` 归一化成 `127.0.0.1` → 放行；`https://127.0.0.1:9/mcp`（端口关闭）能启动、打印三行 INFO、stdin EOF → rc 0。完整 token 从未出现在 stderr |
| B | 对假远端的 stdio 握手（`probe2.py`，127.0.0.1:39411，`SPEAKUP_MCP_DEBUG=1`；stdin：`initialize`、`notifications/initialized`、`tools/list`） | rc 0；远端的 JSON-RPC 结果原样写到 stdout；远端收到 3 次 `POST /mcp`，每次都带 `Authorization: Bearer <完整 PAT>`、`User-Agent: @thespeakup/mcp-cli/0.1.0`、`Accept: application/json, text/event-stream`、`Content-Type: application/json`；stderr 横幅 `starting proxy → http://127.0.0.1:39411/mcp (token sk_speakup_***QWXZ)` + 每条转发消息的 DEBUG 预览；完整 token 在 stderr/stdout：**无** |
| C | 远端回 400，响应体原样回显真实 token（`probe2.py` 第二部分） | stderr `ERROR http: Streamable HTTP error: Error POSTing to endpoint: {…"message": "bad req token=sk_speakup_***QWXZ"}`，随后 `INFO exiting 1 (remote-error)`；rc 1；完整 token 在 stderr：**无**；脱敏形式存在：是 |
| D | 监听面（`probe3.py`） | 代理 pid 在空闲时占 `ss -ltnpH` 0 行、`ss -tanpH` 0 行；全机监听 19 基线 → 结束后 19 |
| E | `SPEAKUP_MCP_URL=http://alice:s3cret@127.0.0.1:9/mcp`（`probe3.py`） | 启动行原样打印含 userinfo 的 URL，token 仍为 `sk_speakup_***ZZZZ` |
| F | 跨源重定向（`probe4.py`）：远端 A（:39413）回 `307 Location: http://127.0.0.1:39414/mcp`，B（:39414）记录请求 | A 收到带 `Bearer …RDIR` 的 POST；**B 什么都没收到**；stderr `Redirect to http://127.0.0.1:39414/mcp not followed (redirectPolicy: 'same-origin')`，rc 1 |

**依据（源码）。**

- `dist/config.js`：`TOKEN_PATTERN = /^sk_speakup_[A-Za-z0-9_-]{32}$/`；`DEFAULT_URL = 'https://mcp.speak-up.pro/mcp'`；`if (url.protocol === 'http:' && !isLoopback(url.hostname)) throw new ConfigError('SPEAKUP_MCP_URL refuses non-loopback http:// …')`；`isLoopback(hostname) { return hostname === 'localhost' || hostname === '127.0.0.1' || hostname === '::1'; }`；`debug = env.SPEAKUP_MCP_DEBUG === '1'`。
- `dist/log.js`：`TOKEN_RE = /sk_speakup_[A-Za-z0-9_-]{32}/g`；`maskToken` → `sk_speakup_***${m.slice(-4)}`；`emit()` 的每一行都过 `maskToken(msg)`；横幅用 `shortMask`（`sk_speakup_***<末4位>`，非前缀 token 则 `sk_speakup_********`）。
- `dist/proxy.js`：`new StreamableHTTPClientTransport(cfg.url, { requestInit: { headers: { Authorization: \`Bearer ${cfg.token}\`, 'User-Agent': USER_AGENT } } })`；`new StdioServerTransport()`；`stdio.onmessage → remote.send(msg)`；`remote.onmessage → stdio.send(msg)`；`remote.onerror → exitOnce('remote-error')` → 退出码 1；`stdio.onclose`/SIGINT/SIGTERM → 退出码 0；关闭时 `remote.close(), stdio.close()` 与 `SHUTDOWN_TIMEOUT_MS = 5000` 赛跑；`USER_AGENT = '@thespeakup/mcp-cli/0.1.0'`。
- `README.md` “Security model”：“The PAT is a bearer credential… The proxy refuses non-loopback `http://` URLs to prevent accidental plaintext token transmission. Use `https://` for any remote endpoint… does not persist the token to disk. It lives in `process.env` only.” 环境变量表：`SPEAKUP_MCP_TOKEN`（必填）、`SPEAKUP_MCP_URL`（默认 `https://mcp.speak-up.pro/mcp`）、`SPEAKUP_MCP_SERVER_NAME`、`SPEAKUP_MCP_DEBUG`。
- 已发布 manifest 无 `postinstall`/`install` 脚本。

**说明。**

- （1）clean，不是 finding：这个包**不开任何端口**——它是常见 MCP 服务端审计的镜像：一个只发一条出站连接的 stdio 服务，目的地是运维自己设的 URL。静态 bearer 唯一可能泄漏的地方就是这个 URL：除字面 `localhost` / `127.0.0.1` 外一律拒绝 `http://`（在 `new URL()` 归一化之后判断，因此 `0x7f000001`、`127.0.0.1.` 按回环放行，而 `localhost.evil.com`、`127.0.0.1@evil.com`、`[::1]`、`[::ffff:127.0.0.1]` 全被拒——fail-closed），所以写错也不会把 PAT 明文发给远端主机。代理不持久化 token，且每一行 stderr 都脱敏，连远端错误体原样回显 token 时也只留下 `sk_speakup_***<末4位>`；SDK 默认 `redirectPolicy: 'same-origin'`，跨源重定向不会被跟随，bearer 不会重放到别的源。
- （2）观察项，不是 finding：`http://[::1]:…` 虽属回环却被拒（`URL.hostname` 返回带方括号的 `[::1]`，`'::1'` 分支是死代码）；0.1.1 里 `User-Agent` 仍写死 `@thespeakup/mcp-cli/0.1.0`；带 userinfo 的 `SPEAKUP_MCP_URL`（`http://alice:s3cret@…`）会在 INFO 启动行原样打印（运维自设，PAT 仍脱敏）；把长期静态 PAT 放 `env` 是文档写明设计（`sk_speakup_…`，校验恰为 43 字符）；托管端点本身的鉴权、Host/Origin 与 CORS 属于 `mcp.speak-up.pro`，不在本包范围，也未探测。
- （3）未测：线上托管端点 `https://mcp.speak-up.pro/mcp`（无 PAT）、除转发假远端 `tools/list` 外的任何工具调用、远端 SSE 流式响应、Windows/macOS 的 Claude Desktop 集成、`npx` 冷启动。
- （4）未上报上游：没发现缺陷，clean 判定；仓库无 `SECURITY.md`，但也没有东西可报。

**判定：clean (probed)。** 只看不听的 stdio 客户端代理：只有一个出站目的地；除非 hostname 是字面回环否则必须是 `https://`（非回环 `http://` fail-closed 拒绝）；PAT 只作 `Authorization: Bearer` 发给该 URL，不落盘，所有日志输出脱敏（`sk_speakup_***<末4位>`），跨源重定向直接拒绝而非跟随。

**证据。** `findings/thespeakup-mcp-cli.stdio.txt`；探针 `tmp/c342/probe1.py` → `tmp/c342/probe1_out.txt`（48 行）、`probe2.py` → `probe2_out.txt`（68 行）、`probe3.py` → `probe3_out.txt`（3 行）、`probe4.py` → `probe4_out.txt`（7 行）；registry 元数据 `tmp/c342_npm.json`；GitHub `tmp/c342_gh_repo.json`；源码快照 `tmp/c342/src/`（`config.js`、`log.js`、`proxy.js`、`index.js`、`README.md`、`package.json`）。不在 `transport_surface.py` 中（无 socket）。