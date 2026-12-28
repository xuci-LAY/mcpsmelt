# 纯 stdio 也联网：@sveltejs/mcp 0.1.31 启动即抓 svelte.dev，抓不到就退出码 1

**结论。** `@sveltejs/mcp` 0.1.31（Svelte 官方，仓库 `sveltejs/ai-tools` 的 `packages/mcp-stdio` 目录，上周 2026-12-20..26 下载 74,460）是纯 stdio：bin `svelte-mcp` -> `dist/index.mjs`，默认命令 `__mcp` 执行 `new StdioTransport(server).listen({ stdio: true })`（tmcp）——**0 监听**、4 个工具、没有 `--transport`、没有 `node:http`。但直接启动、stdin 一个字节都还没来，它就会向 `https://svelte.dev/docs/experimental/sections.json`（Vercel `76.76.21.123:443`）发一次 HTTPS GET：`setup_resources(server)` 写在模块顶层，其 `list_sections()` 会 `await get_sections()` -> `fetch_with_timeout(url, 10000)`。这个 fetch 一旦失败（断网、DNS 被拦、公司代理），没有任何地方接住这个 rejection：Node 打出 `TypeError: fetch failed` 并以退出码 1 结束——有时 `initialize` 回复已写出，有时还没写。上游已知：sveltejs/ai-tools#87 以 *not planned* 关闭（维护者原话："if the fetch fails it will error out"），#82（要一个完全本地版）仍开着。没有重复提 issue。账本判词维持 `clean (probed)`，不进 `transport_surface.py`（0 监听）。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @sveltejs/mcp@0.1.31`（tarball 7.66 MB，解包 40.5 MB；依赖 `eslint ^9.36.0`、`sade 1.8.1`、`tmcp ^1.20.0`；`npm install` 95 个包、13 秒）。grep `dist/`：`StreamableHTTPServerTransport` 0、`SSEServerTransport` 0、`StdioServerTransport` 0、`node:http` 0、`createServer(` 0、`--transport` 0、`express(` 0；`dist/index.mjs` 末尾是 `cli.command("__mcp", "", { default: true })` -> `new StdioTransport(server).listen({ stdio: true })`。`dist/handlers-*.mjs` 里打包进来的 URL 字面量只有 svelte.dev 的 sections 文件；第 328598-328600 行是顶层 `setup_tools(server); setup_resources(server); setup_prompts(server);`，`list_sections(server)`（`Svelte-Doc-Section` 资源模板）第一句就是 `await get_sections()`。随后 `npm install`，隔离 `HOME`、去掉代理环境变量，跑 stdio JSON-RPC，用 `ss -ltnpH` / `ss -tnpH` 按 pid 看套接字。

| 运行 | stdin | 看到的 TCP 套接字（按 pid 过滤） | 监听 | 退出码 | `$HOME` 下文件 |
|---|---|---|---|---|---|
| 默认 | 2.5 秒内什么都不发 | 1 条 `76.76.21.123:443`（`svelte.dev`） | 0 | 0 | 无 |
| 默认 | `initialize` + `tools/list` | 1 条 `76.76.21.123:443` | 0 | 0 | 无 |
| 用 `--import` 把 fetch 换成直接拒绝的桩 | `initialize` + `tools/list` | — | 0 | **1**，没写出任何回复 | 无 |
| 把主机名改成 `svelte.invalid`（真实 `ENOTFOUND`） | `initialize` | — | 0 | **1**，`initialize` 回复先写出 | 无 |

`initialize`（2025-06-18）-> protocolVersion 2025-06-18，serverInfo `Svelte MCP` **0.0.1**（包里写死，npm 上是 0.1.31），`websiteUrl https://mcp.svelte.dev`，capabilities tools/prompts/resources/completions；`tools/list` -> 4 个：`get-documentation`、`list-sections`、`playground-link`、`svelte-autofixer`。

**发出去的是什么。** 对文档目录索引的一次 GET（就是文档站自己提供的那个文件）。没有工具参数、没有客户端信息、没有请求体；`$HOME` 下什么都没写。

**为什么要紧。** "纯 stdio、0 监听"只回答了重绑定/Origin 这一问，别的没答。启动时抓一次网就成了硬依赖：在没有出网的主机上（隔离 CI、公司网络封锁——#82 的提报人就是 `ENOTFOUND svelte.dev`），进程启动后立刻以未捕获的 `TypeError: fetch failed` 死掉。修法很小——`setup_resources` 接住错误、回退成空目录——维护者已经表态不支离线；这里记下来是为了指南里一条：**启动时抓网的 server 应当容忍失败**，与 [sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md](sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md)（启动即开套接字但还能跑）、[next-devtools-mcp-free-after-exit.zh-CN.md](next-devtools-mcp-free-after-exit.zh-CN.md)（退出后回连）并列。

**不是缺陷。** 无监听端口、无需凭据、上游已承认为已知限制：账本判词维持 `clean (probed)`，`transport_surface.py` 不变。`tools/call` 未测。

**证据。** `findings/sveltejs-mcp.stdio.txt`。
