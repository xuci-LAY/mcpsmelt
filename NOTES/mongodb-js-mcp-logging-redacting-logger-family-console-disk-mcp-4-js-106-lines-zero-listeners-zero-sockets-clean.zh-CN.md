# `@mongodb-js/mcp-logging` 3.6.0（MongoDB MCP 服务器日志工具：基于 `RedactingLoggerBase` 的 `ConsoleLogger`、`DiskLogger`、`McpLogger`；4 个 JS 文件 / 106 行；零监听、零 socket；clean (probed)）

**结论。** `@mongodb-js/mcp-logging` 3.6.0（npm `latest`；Apache-2.0；仓库 `mongodb-js/mongodb-mcp-server`，源码目录 `packages/logging`——MongoDB MCP 服务器交给其 HTTP runner 的那组 logger）。问题：这个包自己会不会开监听或走网络，每种 logger 输出什么？

**我们做了什么（2027-01-01，VM linux x86_64——每次运行都 unset 了全部代理变量，包括环境自带的 lowercase `no_proxy`；包解压到 `tmp/c417/src/package/`；探针工程 `tmp/c417/proj/` 的 `node_modules` 由 `tmp/c415/proj/node_modules` 硬链接复制而来，后者是从 registry 安装的，包含 `@mongodb-js/mcp-logging` 3.6.0 与 `@mongodb-js/mcp-core` 3.6.0 原样内容（dist/ 与 package.json 对 tarball 做 diff：完全一致）；node v22.24.0；每次探针前后 `ss -ltnpH` 均为 19）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包信息（`tmp/c417/npm.json`、`dl.json`、`pkg.tgz`） | `latest` 3.6.0；自 2026-08-21T10:04:28.771Z 起 22 个版本；3.6.0 为 2026-12-15T17:07:11.056Z；18 个文件，解包 23,880 B；tarball 7,649 B，shasum `5a92fdf49bdcd842f1446b01cf52f6642ac3eb3f`，sha256 `3c367c864b39450df64bd3a67ae98b3e295563c4b3b2bfcb08f70aadea3993a3`，integrity `sha512-fHppgBAFtCT49GlbkaLLHZUoPRhnnbwk1OYGPqICMDrLP70W+fXnk1ejoPt+uUUqgjI99OH0wU3Rc8v7xPb2bQ==`；`"type": "module"`；main `./dist/index.js`；exports 只有 `.`；无 bin；无 engines；`dependencies` 只有 `@mongodb-js/mcp-core` 3.6.0；无 peerDependencies（devDependencies：vitest ^5.1.2、typescript ^5.9.2、`@types/node` ^25.6.0、`@mongodb-js/mcp-types` 3.6.0、`@modelcontextprotocol/core` ^2.3.1）；repository.directory 为 `packages/logging`；周下载 2026-12-24..30 = **482,722**（75354/66190/47849/46012/87828/79803/79686） |
| B | 仓库（`tmp/c417/gh_repo.json`、`tmp/c417/my_issues.json`） | `mongodb-js/mongodb-mcp-server` 公开、未归档、1,178 星、53 个 open issue、`has_issues: true`、Apache-2.0、默认分支 `main`、pushed 2026-12-31T09:04:49Z；我方在该仓库的 issue：#1830（open）与 #1794（closed）——与 410–416 班同一快照，该 monorepo 已有我方 #1830，因此本包不提任何新 issue |
| C | 静态（`tmp/c417/src/package/dist/`，16 个 dist 文件：4 个 JS / 106 行、4 个 `.d.ts`、8 个 `.map`） | 自身 JS **无 `listen(`、无 `createServer`、无 `net.`/`http.`/`https.`、无 `fetch(`、无 `process.env`、无 `child_process`、无 `WebSocket`、无 `eval(`、无 `new Function`、无 `dgram`、无 `XMLHttpRequest`、无 `require(`、无 `import(`**；`index.js`（4 行）重导出 `DiskLogger`、`McpLogger`、`ConsoleLogger`；三个类分别 20 / 37 / 45 行，都继承 `@mongodb-js/mcp-core` 的 `RedactingLoggerBase` |
| D | 实测脱敏（`tmp/c417/proj/probe1.mjs` → `tmp/c417/probe1_out.txt`，rc 0，`probe1_err.txt` 0 B；用 `@mongodb-js/mcp-core` 的 `Keychain({"p@ss":"password"})`） | `import` 耗时 714 ms（连带载入 `mcp-core`），导出 `["ConsoleLogger","DiskLogger","McpLogger"]`；**ConsoleLogger**（`type` 为 `console`）：`info({id:{__value:7}, context:"ctx", message:"hello p@ss", attributes:{a:"1", secret:"p@ss"}})` → `console.error("[INFO] 7 - ctx: hello <password> (a=1, secret=<password>)")`，无 attributes 则无后缀；`noRedaction: true`、`"console"`、`["console","mcp"]` 时 `p@ss` 原样输出，`"disk"` 时仍脱敏——全程 6 次调用 |
| E | 实测 DiskLogger（`probe1.mjs`） | `type` 为 `disk`；级别映射：`info`→`info`、`warning`→`warn`、`error`→`error`、`notice`→`debug`、`debug`→`debug`、`critical`/`alert`/`emergency`→`fatal`；writer 调用形如 `logWriter[level]("MONGODB-MCP", id, context, message, attributes)`，attributes 已脱敏（`{"k":"<password>"}`，缺省为 `undefined`）；`flush()` → `[{"status":"fulfilled"}]`；缺 `logWriter` 时向调用方同步抛 TypeError；writer 抛错会向外传播 |
| F | 实测 McpLogger（`probe1.mjs`） | `type` 为 `mcp`；`options.logLevel` 为 `warning` 时 `info`/`debug` 被跳过，`warning`/`error`/`critical` 以 `server.sendLoggingMessage({level, data:"[context]: message"})` 发出且密钥已脱敏；`attributes` **不会**被转发（payload 只有 level + data）；`isConnected()` 为 false 时丢弃；`flush()` → 3 个 `fulfilled`；若某次 `sendLoggingMessage` reject，`flush()` 里该项为 `rejected`，异常被吞（无 unhandled rejection）并从 `pendingSends` 移除；发送尚未完成时 `flush()` 会等它（`pendingSends` 1 → flush 未完成 → resolve 后为 0）；三个 logger 经 `LoggerBase` 都是 EventEmitter（有 `on`/`emit`） |
| G | 实测副作用（`probe1.mjs`） | 被插桩的 `net.Server.listen` / `http.Server.listen` / `https.Server.listen` / `net.Socket.connect` / `http(s).request` / `dns.lookup` / `dgram.createSocket` / `fs.writeFileSync` 在导入、构造三个 logger、写日志与 `flush()` 全程均为 **0 次**；`process._getActiveHandles()` 为 `[]` |

**来源。**

- `dist/consoleLogger.js`：`logCore` → `console.error("[LEVEL] id - context: message" + 序列化后的 attributes)`。
- `dist/diskLogger.js`：`logCore` → `this.logWriter[mapToMongoDBLogLevel(level)]("MONGODB-MCP", id, context, message, payload.attributes)`；`flush` → `Promise.allSettled([this.logWriter.flush()])`。
- `dist/mcpLogger.js`：`logCore` → `if (!server.isConnected()) return;` 再比较 `MCP_LOG_LEVELS.indexOf(logLevel)` 与 `MCP_LOG_LEVELS.indexOf(level)`；`dispatchLoggingMessage` 把每个 promise 留在 `pendingSends` 里直到 settle，并吞掉发送失败；`flush` → `Promise.allSettled([...pendingSends])`。
- `@mongodb-js/mcp-core` `RedactingLoggerBase.log`：对 `message` 与每个 attribute 值走 `keychain.redact`，除非 `noRedaction` 指名了这个 logger（`true`、`"console"|"disk"|"mcp"` 或它们的数组）。

**备注。**

- (1) 传输面 clean (probed)：一组纯日志辅助类——导入与使用全程零监听、零 socket、零 DNS/HTTP/文件写入；唯一的 I/O 是 `console.error`（ConsoleLogger）或调用方注入的 `logWriter` / `server.sendLoggingMessage`。
- (2) 观察项，未上报（同仓已有我方 #1830；均非服务器传输类发现）：(a) 未知的 `options.logLevel` 字符串不会被拒绝——`MCP_LOG_LEVELS.indexOf("nope")` 为 -1，比所有级别都低，于是这个 logger 反而变成**最啰嗦**的，而不是报错或静默（只有绕过类型约束才会出现）；(b) 构造 `McpLogger` 时不给 `options` 会抛裸 TypeError（`reading 'logLevel'`）；(c) `McpLogger` 发给客户端的消息里丢掉了 `attributes`；(d) 传入的 `server` 对象缺 `sendLoggingMessage`（误用）会产生 unhandled rejection，`pendingSends`/`flush` 都追踪不到它。
- (3) 未验证：真正的 `McpServer` 走 HTTP/stdio 传输（MCP logger 用的是实现了 `isConnected()`/`sendLoggingMessage()` 的桩 server）、磁盘 writer 的具体实现（`LogWriter` 不在本包内）。

**判定：clean (probed)。** 4 个 JS 文件 / 106 行，零 `listen(`、插桩的 socket/DNS/HTTP 调用均为 0；三个小 logger，只负责格式化消息并用注入的 keychain 脱敏；仅观察项，未提 issue（该 monorepo 已有我方 #1830）。
