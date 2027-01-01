# `@frontmcp/protocol` 1.15.14（FrontMCP 面向 `@modelcontextprotocol/sdk` 的内部再导出层：223 个导出、2 个纯函数、零监听；clean (probed)）

**命题。** `@frontmcp/protocol` 1.15.14（npm `latest`；描述为“Internal FrontMCP package: the single re-export point for @modelcontextprotocol/sdk types, server, client and transports”，周下载 3,345，Apache-2.0，要求 Node >= 24）。问题：一个专职转发 MCP server 与传输类的包——它自己有没有会监听、读环境变量或开 socket 的运行时代码？它导出的东西有没有任何默认绑定的东西？

**实测（2027-01-01，VM linux x86_64，node v24.24.0，npm 11.21.3——探针用 `env -i` 清空全部代理变量；tarball 解包到 `tmp/c437/x/package/`；探针工程 `tmp/c437/proj/` 用 `npm install @frontmcp/protocol@1.15.14 --registry=https://registry.npmjs.org/` 装入 100 个包、30 MB；`ss -ltnpH` 探针前中后均为 19）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c437/meta.json`、`dl.json`、`proto.tgz`） | `latest` 1.15.14，发布于 2026-12-31T18:04:38Z，自 2026-03-16T18:09:11Z 起 133 个版本；license Apache-2.0；`"type": "commonjs"`，`main ./index.js`，`exports` 为 `.`（import `./esm/index.mjs`、require `./index.js`）、`./client`、`./package.json`；**无 `bin`、无 `scripts`**；`engines: node >=24.0.0`；依赖 `@modelcontextprotocol/sdk` **1.32.3**，peer `@frontmcp/lazy-zod` 1.15.14；仓库 `github.com/agentfront/frontmcp` 目录 `libs/protocol`；**55 个文件，解包 102,216 B**（30 个 js+mjs、22 个 d.ts、LICENSE、README 35 行）；tarball 19,451 B，sha256 `ba0c0194…`，shasum `beb32647…`；带 GitHub Actions OIDC 的 npm provenance 签名；周下载 2026-12-24..30 = **3,345**（213 / 239 / 140 / 912 / 1,275 / 316 / 250） |
| B | 静态——有没有监听（`tmp/c437/x/package`，30 个 js+mjs 文件） | **`listen(` 0，`createServer` 0，`Bun.serve` 0，`0.0.0.0` 0，`127.0.0.1` 0，`localhost` 0，`hostname` 0，`process.env` 0，`child_process` 0，`spawn(` 0，`eval(` 0，`fetch(` 0，`Bearer` 0，`Authorization` 0，`Access-Control` 0，`cors` 0，`WebSocket` 0，`fs.` 0，`setRequestHandler` 0，`registerTool` 0。** `StreamableHTTPServerTransport` 48、`WebStandardStreamableHTTPServerTransport` 24、`StdioServerTransport` 20、`InMemoryTransport` 7 只是导出表/类型引用。`require()`/`from` 到达的模块：`@modelcontextprotocol/sdk/*` 子路径、`@frontmcp/lazy-zod`、包自己的 `#` 导入，以及 **`node-server-types.js` 里的 node `"http"`——仅用于把 `ServerResponse` 与 `IncomingMessage` 作为类型别名再导出**（不创建、不绑定任何东西） |
| C | 静态——自有代码（`index.js` 14,611 B 单行，`esm/index.mjs` 12,248 B） | 恰好**两个函数声明**：`isProtocol20260728(version){return version===PROTOCOL_2026_07_28}` 与 `readDeclaredProtocolVersion(body){… params?._meta?.[MCP_20260728_META.protocolVersion]; return typeof declared==="string"?declared:void 0}`。其余是常量（`PROTOCOL_2026_07_28="2026-07-28"`，`MCP_20260728_META` 的键 `io.modelcontextprotocol/{protocolVersion,clientInfo,clientCapabilities,logLevel,serverInfo,subscriptionId}`，`MCP_20260728_ERROR_CODES={headerMismatch:-32020,missingRequiredClientCapability:-32021,unsupportedProtocolVersion:-32022}`，`EVENTS_EXTENSION_ID="io.modelcontextprotocol/events"`，`EVENTS_METHODS={list:"events/list",subscribe:"events/subscribe",unsubscribe:"events/unsubscribe",poll:"events/poll",stream:"events/stream"}`，`MCP_SUBSCRIPTION_ID_HEADER="X-MCP-Subscription-Id"`，`MCP_WEBHOOK_RECEIVER_WELL_KNOWN_PATH="/.well-known/mcp-webhook-receiver.json"`——只是字符串，本包没有服务该路径的代码）和约 91 个基于 `@frontmcp/lazy-zod` 的 `internalZ` 构建的 events 扩展 zod schema。ESM 惰性包装通过 `process.getBuiltinModule("module").createRequire(...)` 取 require（所以要求 Node >= 24） |
| D | 实测——安装与导入（`tmp/c437/proj/probe1.mjs` → `tmp/c437/probe1.out` 12 行，rc 0） | 官方 registry 下 `npm install`：“added 100 packages in 39s”（sdk 1.32.3、lazy-zod 1.15.14、zod 4.6.7）。**`ss -ltnpH` 19 → 19，差值 0。** `import('@frontmcp/protocol')` → **223 个导出键**，CJS `require` 同为 223 个。`PROTOCOL_2026_07_28` = `2026-07-28`；`isProtocol20260728` 对 `[PROTOCOL_2026_07_28, '2025-11-25', undefined, '2026-07-28', 20260728]` → `true | false | false | true | false`；`readDeclaredProtocolVersion` 对字符串 meta 值、不匹配的键、数字值、`null`、`{}` → `["2026-07-28", null, null, null, null]`。再导出的类是 **SDK 类本身的同一对象**：`StreamableHTTPServerTransport ===`、`WebStandardStreamableHTTPServerTransport ===`、`McpServer === sdk.Server` 全为 `true`；类形态导出共 10 个。`new McpServer({name:'probe-c437',version:'0.0.0'})` 与 `new StreamableHTTPServerTransport({sessionIdGenerator: undefined})` 正常构造（有 `handleRequest` 函数），不开任何东西 |
| E | 实测——浏览器替身、客户端子路径（`probe1.out` + `probe2.out` 7 行，rc 0） | 子路径 `./browser-mcp-streamable-http.js` 不在 `exports` 里（公开不可达）；按文件路径直接 require 后，其构造函数抛 `StreamableHTTPServerTransport is not available in browser environments`，与 README 一致。`browser-mcp-server.js` 载入 `{AjvJsonSchemaValidator, Server}`；`node-stdio-server.js` 载入 `{StdioServerTransport}`；`import('@frontmcp/protocol/client')` → 4 个键（`Client`、`StreamableHTTPClientTransport` 等）。`scripts` 为 null，`bin` undefined；两次探针 `ss` 均 19 → 19。探针 stderr（282 B / 188 B）是 node 包装脚本的噪音：`ln: failed to create symbolic link '/tmp/c437_fakehome/.fnm_shell'`（因假 HOME 目录不存在），无 JS 报错 |

**来源。**

- README：“This is an internal package, published only so those packages can depend on it. Don't import it from application code”——`@frontmcp/sdk` 依赖它；源码在 `agentfront/frontmcp` 的 `libs/protocol`。
- 1.15.14 带的是 MCP 协议修订 `2026-07-28` 的类型（所捆 SDK 1.29 时代的类型不覆盖）加 `events/*` 扩展 schema，并把 SDK 的 server 与传输类原样再导出。
- 安装备注：VM 默认 npm registry 是镜像，当时尚未同步 `@frontmcp/lazy-zod@1.15.14`（比 `@frontmcp/protocol` 1.15.14 晚 38 秒发布），所以那里 `npm install` 报 `ETARGET`；换 `registry.npmjs.org` 正常解析。属镜像滞后，不是包缺陷。

**备注。**

- （1）**clean，未提 issue。** 没有监听代码、没有环境变量、没有 socket：本包只转发 SDK 的类；应用最终监听哪个端口是应用自己（如 `@frontmcp/sdk` 的 express 宿主）建的，不在这里。
- （2）`readDeclaredProtocolVersion` 只要 `_meta` 值是字符串就原样返回，不校验是否属于已知列表；`isProtocol20260728` 是精确比较——两者都是供 FrontMCP 按请求选协议修订的纯函数，怎么用这个值由下游决定。
- （3）`MCP_WEBHOOK_RECEIVER_WELL_KNOWN_PATH` 与 `MCP_SUBSCRIPTION_ID_HEADER` 是 2026-07-28 events 扩展的导出常量；本包没有任何代码去服务这个路径。
- （4）未测：真正监听的 `@frontmcp/sdk` HTTP 宿主（`@frontmcp/host-express`），以及真实浏览器/workerd 打包经 `imports` 映射解析替身。

**判定：clean (probed)。** tools 0。证据：`findings/agentfront__protocol.transport.txt`、`tmp/c437/proj/probe1.mjs`、`tmp/c437/probe1.out`、`tmp/c437/proj/probe2.mjs`、`tmp/c437/probe2.out`。

[文件结束]
