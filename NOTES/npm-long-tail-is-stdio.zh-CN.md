# npm 长尾是 stdio：20 个高下载 server，0 个 HTTP 监听

**结论。** 20 个周下载量 1.5 万以上、账本里已有行的独立 npm MCP server，交付包里都没有 HTTP 监听器。
它们不在 `transport_surface.py` 里，因为除了 stdio 没有别的传输面可探。

**方法（2026-12-27）。** 每个包 `npm pack <pkg>`，解包，再在交付的 `.js`/`.mjs` 里 grep 服务端
HTTP 传输符号——`StreamableHTTPServerTransport`、`SSEServerTransport`、
`WebStandardStreamableHTTPServerTransport`、`express(`、`http.createServer`、`.listen(`——
并另外 grep stdio 传输构造器（`StdioServerTransport`、`StdioTransport`、`serveStdio`）。
所有包都有 `bin` 入口。最后四行（`tavily-mcp`、`exa-mcp-server`、`chrome-devtools-mcp`、`@sentry/mcp-server`）于 2026-12-28 补做运行时复核（npm 安装、stdio `initialize` + `tools/list`、`ss -ltnp` 0 监听、stdin EOF 退出码 0；证据 `findings/tavily-mcp.stdio.txt`、`findings/exa-mcp-server.stdio.txt`、`findings/chrome-devtools-mcp.stdio.txt`、`findings/sentry-mcp.stdio.txt`）；`@mastra/mcp-docs-server` 1.4.3 同日加入（静态 0 命中，运行时 `initialize` → 8 工具、0 监听，`findings/mastra-mcp-docs-server.stdio.txt`；第一行不是 `initialize` 时走 2026-07-28 版本，见 [mastra-mcp-docs-server-two-era-stdio.zh-CN.md](mastra-mcp-docs-server-two-era-stdio.zh-CN.md)）；`@sap-ux/fiori-mcp-server` 1.18.20 同日加入（运行时 `initialize` → 9 工具、0 监听，`findings/sap-ux-fiori-mcp-server.stdio.txt`；启动即默认开启向 Azure Application Insights 的出站遥测，见 [sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md](sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md)）；`@sveltejs/mcp` 0.1.31 同日加入（运行时 `initialize` → 4 工具、0 监听，`findings/sveltejs-mcp.stdio.txt`；启动即抓 svelte.dev sections.json，抓不到就退出码 1——上游已知 sveltejs/ai-tools#87 已关 not planned、#82 开着——见 [sveltejs-mcp-fetches-docs-at-startup.zh-CN.md](sveltejs-mcp-fetches-docs-at-startup.zh-CN.md)）；`@shopify/dev-mcp` 1.19.8 同日加入（运行时 `initialize` → 5 工具、0 监听，`findings/shopify-dev-mcp.stdio.txt`；启动 0 套接字，每次工具调用一条出站用量 POST，README 已披露，3 种关闭方式实测 → 0 套接字——见 [shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md](shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md)）；`@aikidosec/mcp` 1.0.37 同日加入（运行时 `initialize` → 13 工具、0 监听、0 条 TCP 套接字，`findings/aikidosec-mcp.stdio.txt`；包里唯一的 `createServer`/`listen` 是 127.0.0.1 随机端口的登录回调，需 OS keychain 才启动、本 VM 上未启动——见 [aikidosec-mcp-loopback-signin-callback.zh-CN.md](aikidosec-mcp-loopback-signin-callback.zh-CN.md)）。`@sentry/mcp-server` 是 4.15 MB 单文件 bundle，唯一的传输构造器是 `StdioServerTransport`，`mcp --help` 写着 "Serve the Sentry MCP tools over stdio"，`--transport`/`--port` 被拒（退出码 252 `No flag registered for --transport`）；给一个假 `SENTRY_AUTH_TOKEN` 后 0.47 秒应答 `initialize`（`Sentry MCP` 4.9.0，86 个工具），0 监听；完全不给 token 则退出码 10 `Not authenticated`。它的 `--mcp-url` 只是遥测上报用的 URL。`chrome-devtools-mcp` 的 `daemon/daemon.js` 里确有 `node:net` 的 `createServer(...).listen({path: socketPath})`，但那是只给它另一个 `chrome-devtools` CLI 入口用的 **unix socket** daemon；MCP 入口（`chrome-devtools-mcp-main.js`）只引入 `StdioServerTransport`，`--transport/--port/--host` 会被判为未知参数。周下载量同日取自 `api.npmjs.org/downloads/point/last-week/<pkg>`。
这是对已发布 tarball 的静态筛查，不是运行时探测。

| 包 | 版本 | 周下载 | 找到的 stdio 构造器 | 账本判词 |
|---|---|---:|---|---|
| `chrome-devtools-mcp` | 1.17.0 | 2,973,155 | `StdioServerTransport` | clean（已探） |
| `@processon/mcp-server-processon-node` | 1.0.10 | 1,830,780 | `StdioServerTransport` | clean（已探） |
| `@volcengine/kickart-open-mcp` | 1.3.0 | 355,922 | `StdioServerTransport` | clean（已探） |
| `@pandacss/mcp` | 2.8.0 | 242,684 | `StdioServerTransport` | clean（已探） |
| `@sentry/mcp-server` | 4.9.0 | 209,925 | `StdioServerTransport` | 需凭据（已实测；假 token 可起 86 个工具） |
| `@netlify/mcp` | 1.23.0 | 156,910 | `serveStdio` | clean（已探） |
| `@flightradar24/fr24api-mcp` | 1.0.2 | 111,267 | `StdioServerTransport` | 需凭据 |
| `@azure-devops/mcp` | 2.11.1 | 110,660 | `StdioServerTransport` | clean（已探） |
| `@kubb/mcp` | 5.31.0 | 94,088 | `StdioTransport` | clean（已探） |
| `mcp-server-axiom` | 1.1.0 | 87,906 | `StdioServerTransport` | clean（已探） |
| `@ui5/mcp-server` | 0.3.3 | 50,011 | `StdioServerTransport` | clean（已探） |
| `@eslint/mcp` | 0.3.17 | 44,520 | `StdioServerTransport` | clean（已探） |
| `@google-cloud/gcloud-mcp` | 0.5.3 | 15,952 | `StdioServerTransport` | 起不来（需 gcloud） |
| `tavily-mcp` | 0.2.22 | 24,332 | `StdioServerTransport` | clean（已探） |
| `exa-mcp-server` | 3.7.0 | 23,594 | `StdioServerTransport` | clean（已探） |
| `@mastra/mcp-docs-server` | 1.4.3 | 126,970 | `startStdio()`（`@mastra/mcp` 2.x / `@mastra/mcp-legacy` 1.x） | clean（已探） |
| `@sap-ux/fiori-mcp-server` | 1.18.20 | 79,400 | `StdioServerTransport`（内联；入口日志写 "running on stdio"） | clean（已探） |
| `@sveltejs/mcp` | 0.1.31 | 74,460 | `StdioTransport`（`tmcp`；`listen({ stdio: true })`） | clean（已探） |
| `@shopify/dev-mcp` | 1.19.8 | 74,131 | `StdioServerTransport` | clean（已探） |
| `@aikidosec/mcp` | 1.0.37 | 89,330 | `StdioServerTransport` | clean（已探） |

20 个包，**合计 6,775,997 次/周**，0 个 HTTP 监听。其中 3 个
（`@volcengine/kickart-open-mcp`、`@netlify/mcp`、`@kubb/mcp`）账本里早先已标过 "stdio only"，
这轮从 tarball 复核并补了版本号。

**三个大数字不是独立 server。** `@storybook/mcp` 11.1.0（2,477,671/周）、
`@deepseek-ai/dsh-cua-mcp` 0.2.3-alpha.1（291,888/周）和 `@vouchington/mcp-server` 0.3.0
（170,587/周）没有 `bin`（账本都记为 won't start）。它们是库：其中两个的 HTTP 入口是给宿主
挂载的 handler 函数（`@tmcp/transport-http`；`WebStandardStreamableHTTPServerTransport`），
dsh-cua-mcp 交付的是供嵌入的 stdio 传输。没人把它们当监听 server 起，所以下载量
跟"端口开在哪"无关。

**为什么重要。** HTTP/SSE 传输是少数派。传输面审计不是图省事的抽样：把 npm 上下载最高、
传输面仍未测的独立 server 拎出来，交付代码大多是纯 stdio；真开端口的就是
`transport_surface.py` 里已有的那些行。这也是指南给包作者的建议：stdio server 没有监听 socket，
也就没有重绑定和 Origin 可以写错。

**说明。** 对已发布 tarball 的静态 grep，间接构造的监听器可能漏；后续版本可能加 HTTP。
版本与下载量为 2026-12-27 快照（最后四行、`@mastra/mcp-docs-server` 及 `@sap-ux/fiori-mcp-server` 为 2026-12-28；`chrome-devtools-mcp` 取自 api.npmjs.org 为 2,973,155/周，其账本行写的是 3,710,601/周；`@sentry/mcp-server` 取自 api.npmjs.org 为 209,925/周，其账本行写的是 239,649/周）。`@unleash/mcp`（8,968/周）因拉到的 tarball（`0.5.0`）
与 latest dist-tag（`0.6.7`）不一致被排除。`@sap-ux/fiori-mcp-server` 不监听任何端口，但启动即会向 Azure Application Insights 建立出站连接（见 [sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md](sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md)）。`@sveltejs/mcp` 也不监听任何端口，但启动即抓 svelte.dev 的 sections.json，抓不到就退出码 1（见 [sveltejs-mcp-fetches-docs-at-startup.zh-CN.md](sveltejs-mcp-fetches-docs-at-startup.zh-CN.md)）。`@shopify/dev-mcp` 也不监听任何端口，但每次工具调用都向 shopify.dev/mcp/usage 发一条用量 POST，README 已披露且有三种有效关闭方式（见 [shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md](shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md)）。`@aikidosec/mcp` 在探测配置下同样不监听任何端口，但包里带一个仅回环的登录回调，要有 OS keychain 才启动，且先过 256 位 state 校验（见 [aikidosec-mcp-loopback-signin-callback.zh-CN.md](aikidosec-mcp-loopback-signin-callback.zh-CN.md)）。
