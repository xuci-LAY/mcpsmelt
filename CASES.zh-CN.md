# Case 001 — `@modelcontextprotocol/server-pdf`（npm，约 270 万次/周下载）

**判定：medium。** 不是通常意义上的漏洞——而是一个默认值，把一个本地小工具变成了网络服务，
连包自己的日志都在警告这件事。

**上游：** https://github.com/modelcontextprotocol/ext-apps/issues/912

**被测构建：** 2.2.0，`npx -y @modelcontextprotocol/server-pdf`，不带参数，Linux。

English: [`CASES.md`](CASES.md)

## 一条命令复现

```bash
python3 probe_transport.py --cmd "npx -y @modelcontextprotocol/server-pdf"
```

本机（2 vCPU / 3 GiB）实测输出，2026-12-22 02:38 CST：

```json
{"port": 3001, "addr": "*", "findings": [
  {"id": "transport.bind_all", "severity": "medium"},
  {"id": "transport.no_auth", "severity": "medium",
   "evidence": "event: message\ndata: {\"result\":{...\"serverInfo\":{\"name\":\"PDF Server\",\"version\":\"2.0.0\"}}}"},
  {"id": "transport.cors_wildcard", "severity": "medium"}
]}
```

三条同时成立，不需要任何凭据。这条命令自己起服务、自己找端口（对比 `ss -ltnH` 前后差集）、
自己收尸（`killpg`），不依赖手工步骤——谁 clone 下来都能复现出同样的字节。
这就是"证据"和"结论"的区别。

## 观察到的

```
[pdf-server] Ready (1 URL(s) configured)
Warning: Server is binding to 0.0.0.0 without DNS rebinding protection.
```

```
$ ss -ltn | grep 3001
LISTEN 0 511 *:3001 *:*
```

无凭据的 `initialize` 和 `tools/list` 都成功，且响应带 `Access-Control-Allow-Origin: *`：

```
$ curl -s -X POST http://127.0.0.1:3001/mcp -H 'content-type: application/json' \
    -H 'accept: application/json, text/event-stream' \
    -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'

event: message
data: {"result":{"tools":[{"name":"list_pdfs",...},{"name":"read_pdf_bytes",
       "description":"Read a range of bytes from a PDF ...","inputSchema":{...
       "url":{"type":"string","description":"PDF URL or local file path"}...}}]}}
```

## 它挡住了什么（这一段也要说）

有两条控制是到位的，这也是它不构成"任意文件读取"故事的原因：

- 白名单之外的本地路径被拒：`Local file not in allowed list: /tmp/proof.pdf`
  （`Allowed directories:` 默认为空）。
- 明文 `http://` URL 被拒：`Only HTTPS URLs are allowed`，这挡掉了常见的
  `169.254.169.254` 元数据套路。

## 还剩什么

任何能碰到 3001 端口的东西——同一 bridge 网络里的另一个容器、同一局域网的同事、
或者因为通配 CORS 而能连到 `localhost` 的浏览器里的任意网页——都可以无凭据调用这些工具。
如果运维配了允许名单（"读我的 PDF"这个正常用法），那些文档就是对所有能触达端口的人可读的。

## 我们准备发的修法

1. 默认监听 `127.0.0.1`；要用 `0.0.0.0` 必须显式给 `--host`。
2. 如果确实要宽监听，强制要求 bearer token，没有就不允许启动。
3. 把 `Access-Control-Allow-Origin` 收窄到实际用到的应用源。

已带这份复现向上游开了 issue，并提出可提 PR。没有对任何不属于我们的基础设施发起请求——
所有检查都跑在这台机器上的本地进程上。

---

# 案例 002 —— `@edgescaleai/cube-mcp`（npm，4,764 下载/周）

**结论：medium。** 对不在 `tools/list` 里的工具名发 `tools/call`，返回的是普通 JSON-RPC `result`、`isError: false`，错误埋在文本里，而不是 `-32602` 协议错误。与 `@roychri/mcp-server-asana` #69、`mysql-mcp-server` 同一类契约破坏。

**上游：** npm 元数据指向 `github.com/edgescaleai/cube-mcp`，该页 404 —— 没有公开 tracker 可提（先记录在此，日后出现仓库可直接交接）。

**测试版本：** 包 0.4.0（serverInfo `cube-agent` 1.30.0，52 工具），`npx -y @edgescaleai/cube-mcp`，Linux。

```bash
python3 check.py --name @edgescaleai/cube-mcp --cmd "npx -y @edgescaleai/cube-mcp"
```

原始记录（`findings/cube-mcp.unknown-tool.txt`）：

```
send → {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"mcpsmelt_tool_that_does_not_exist","arguments":{}}}
recv ← {"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"Unknown tool: mcpsmelt_tool_that_does_not_exist"}],"isError":false}}
```

修法：把未知工具抛成 JSON-RPC `-32602`，而不是捕获后包成文本结果。

---

# 案例 003 —— `threejs-devtools-mcp`（npm，9,255 下载/周）

**结论：low。** stdio 二进制用不带 host 的 `httpServer.listen(port)` 启动 devtools 桥，Node 因此绑所有网卡，而浏览器只需要 localhost。无 Host/Origin 校验、无 token：从局域网 IP 访问，`/__devtools_status` 与 `/bridge.js`（带 `Access-Control-Allow-Origin: *`）回 `200`，无凭据 WebSocket 升级回 `101`；所有路径都被代理给它自动探测到的 dev server。

**上游：** https://github.com/DmitriyGolub/threejs-devtools-mcp/issues/11（2026-12-23 已提交）。

**测试版本：** 0.5.0，stdio bin（`npx -y threejs-devtools-mcp`），Linux。

```bash
BRIDGE_PORT=19422 npx -y threejs-devtools-mcp &
ss -ltn | grep 19422                     # LISTEN *:19422
curl -s http://<LAN-IP>:19422/__devtools_status
curl -sI http://<LAN-IP>:19422/bridge.js # Access-Control-Allow-Origin: *
```

完整记录：`findings/threejs-devtools-mcp.transport.txt`。注意：自动检查里还把 `/mcp` 报成了无鉴权，那是沙箱假象（桥把 `/mcp` 代理到了本机 :8080 上无关的 Caddy），**不**计入本 finding。

修法：`httpServer.listen(port, '127.0.0.1')`，并拒绝 Origin/Host 不是回环 URL 的 WebSocket 升级。


---

# 案例 004 —— `simple-loki-mcp`（npm，3,034 下载/周）

**结论：low。** 三个工具（`query_loki`、`get_label_values`、`get_labels`）返回的**描述全是空字符串**（`"description": ""`）。源码用 `server.tool("query_loki", {schema}, handler)` 注册——这是 SDK 里不传 description 参数的重载——agent 无从挑选。与 `@fanyangmeng/ghost-mcp` 同类。

**上游：** https://github.com/ghrud92/simple-loki-mcp（issue 尚未提交）。
**测试版本：** 0.0.9，stdio（`npx -y simple-loki-mcp`），Linux。
**证据：** `findings/simple-loki-mcp.check.json`、`findings/simple-loki-mcp.descriptions.txt`。

修法：三个工具都用 `server.tool(name, description, schema, handler)` 补上第二个参数 description。


---

# 案例 005 —— `notebooklm-mcp`（npm，2,705 下载/周）

**结论：medium。** 对不在 `tools/list` 里的工具名调 `tools/call`，返回的是普通 JSON-RPC `result`，文本为 `{"success": false, "error": "Unknown tool: …"}`——没有 `isError: true`，也不是 `-32602`。按 `isError` 判断失败的客户端会把它当成功调用。与 `roychri/mcp-server-asana#69` 同类合同破坏。（PyPI 上的 `notebooklm-mcp-cli` 是另一个包。）

**上游：** https://github.com/PleasePrompto/notebooklm-mcp —— **2026-09-10 已归档**，GitHub 创建 issue 返回 `403 Repository was archived`，没有上报渠道。源码 `src/index.ts` 的 `default:` 分支（约 399 行）直接返回该 JSON。
**测试版本：** 2.0.0，stdio（`npx -y notebooklm-mcp`），20 工具，Linux。
**证据：** `findings/notebooklm-mcp.check.json`。

修法（fork 后）：在 `default:` 分支 throw `new McpError(ErrorCode.InvalidParams, "Unknown tool: " + name)`，或至少给返回内容加 `isError: true`。

---

# 案例 006 —— `infy-mcp-playwright`（npm，121 下载/周）

**结论：medium。** 自称 MCP Playwright server，但 `bin/cli.js` 只做 `require('../server.js')`，启动一个监听 `0.0.0.0:3000` 的 Express（`app.listen(PORT)`），无鉴权、无 Host/Origin 校验。`POST /run-test` 可驱动真实浏览器（`click`、`fill`、`press`、`screenshot`……）。按 MCP 客户端启动 stdio server 的方式跑，它永远不回 `initialize`，同时把 API 暴露给局域网。

**上游：** https://github.com/sujeet0414/Infy_mcp_playwright/issues/2（2026-12-23 已提交）。
**测试版本：** 1.1.19，`npx -y infy-mcp-playwright`，Linux。
**证据：** `findings/infy-mcp-playwright.check.json`（`transport.bind_all tcp/3000`，`alive_at_end: true`）。

修法：要么提供真正的 stdio MCP 入口，要么绑定 `127.0.0.1` 并给 `/run-test` 加 token。

---

# 案例 007 —— 十三台 server，同一个坏掉的约定：未知工具名被当成*成功*的 `tools/call`

**结论：medium（模式类，13 台 server，合计约 5.35 万下载/周）。** 让这些 server 调用一个不在它自己 `tools/list` 里的工具，它们既不返回 JSON-RPC 错误（`-32602`），也不设 `isError: true`，而是返回一个普通 `result`，内容里"恰好"写着 `Unknown tool` / `not found`。按 MCP 规范，工具执行失败应是带 `isError: true` 的结果；未知工具名属于畸形请求，应是协议错误。按规范用 `isError` 判断成败的 agent，会把这类调用读成成功然后继续往下走。

这是同一个 bug 长在十三个互不相干的作者身上，所以单列一个案例。最早由 `roychri/mcp-server-asana#69` 上报；其余十一台都是用同一个单请求探针发现的（`tools/call`，`{"name": "mcpsmelt_tool_that_does_not_exist", "arguments": {}}`）。

| server（除注明外为 npm） | 下载/周 | 上游 | `result.content[0].text` 返回什么 |
|---|---:|---|---|
| `mysql-mcp-server`（PyPI） | 36,011 | designcomputer/mysql_mcp_server | `Error calling tool mcpsmelt_tool_that_does_not_exist` |
| `@roychri/mcp-server-asana` | 5,926 | roychri/mcp-server-asana#69 | `{"error":"Unknown tool: …"}` |
| `@edgescaleai/cube-mcp` | 4,764 | 仓库 404 | `Unknown tool: …` |
| `notebooklm-mcp` | 2,705 | PleasePrompto/notebooklm-mcp（已归档） | `{"success": false, "error": "Unknown tool: …"}` |
| `terraform-mcp-server` | 1,382 | thrashr888/terraform-mcp-server | `{"status":"error","error":"Unknown tool: …"}` |
| `bitrix24-tasks-mcp-server` | 1,225 | npm 元数据无仓库地址 | `{"success": false, "error": "Tool is not exposed by the active profile: …"}` |
| `@aiondadotcom/mcp-ssh` | 470 | aiondadotcom/mcp-ssh | `{"error":"Unknown tool: …"}` |
| `@popstas/planfix-mcp-server` | 296 | popstas/planfix-mcp-server | `{"error": "Handler not found for tool: …"}`（在 `structuredContent.error`；同时吞掉抛出的 handler 异常） |
| `openapi-mcp-server` | 260 | janwilmake/openapi-mcp-server | `result.content` 是 `[]`；报错在非标准的同级 `result.toolResult` 里（`Error: Unknown tool: …`、`isError: true` 多套了一层），顶层没有 `isError` |
| `@noves/noves-mcp-server` | 239 | npm 元数据无仓库地址 | `Error: Unknown tool: …` |
| `@push-based/angular-toolkit-mcp` | 93 | push-based/angular-toolkit-mcp | result 的 `content` 套了两层：外层 `isError: false`、内层内容块 `isError: true`（`Tool not found: …`） |
| `sonos-ts-mcp` | 91 | Tommertom/sonos-ts-mcp | `Unknown tool: …` |
| `omerta-mcp` | 83 | OmertaDev/Omerta（`omerta-mcp/index.js:790`） | `{"error": "unknown_tool", "name": "…"}` |

**证据：** `findings/{mysql-mcp-server,roychri__mcp-server-asana,edgescaleai__cube-mcp,notebooklm-mcp,terraform-mcp-server,bitrix24-tasks-mcp,aiondadotcom__mcp-ssh,popstas__planfix-mcp-server,openapi-mcp-server,noves__noves-mcp-server,sonos-ts-mcp,omerta-mcp,push-based__angular-toolkit-mcp}.check.json`（每个都含 `proto.unknown_tool`，severity `medium`）。

为什么这比"状态码不好看"严重：驱动工具的 LLM 没有可靠办法区分"调用成功了，答案是一句关于未知工具的话"和"调用失败了"。看 `notebooklm-mcp` 和 `bitrix24`，载荷里白纸黑字写着 `{"success": false}`——server 明明知道失败，却把它编码成了成功的 JSON-RPC 响应。重试逻辑、错误处理、审计日志看到的全是绿色。`planfix-mcp-server` 展示了同一个错误的另一半：`src/server.ts:94-105` 把"handler 不存在"和抛出的异常都走同一个 `getAnswerJson({error})`，所以 handler 崩了也一样报成功。

有两家（`cube-mcp`、`noves-mcp-server`）和 `bitrix24-tasks-mcp-server` 没在 npm 元数据里放仓库链接，没地方上报——这本身也是一条发现：十三个里有三个根本没有上游渠道。（`openapi-mcp-server` 是个特例：发布的 2.1.0 tarball（`index.js:211-223`）在 catch 块里返回 `{ toolResult: { content: […], isError: true } }`，线上收到的结果是 `{"content":[],"toolResult":{…}}`；仓库 `worker.ts:646` 已经改成标准顶层 `isError: true`，但用户安装的是 npm 包。）（`sonos-ts-mcp` 同样没在 npm 元数据里放链接，但仓库在 GitHub 上找到了：Tommertom/sonos-ts-mcp。）

## 我们愿意提的修法

在工具分发的 switch 里，`default` 分支应是协议错误而不是返回值：

```ts
throw new McpError(ErrorCode.InvalidParams, `Unknown tool: ${name}`);
```

并确保包住 handler 的 `try/catch` 对 `McpError` 直接重抛，而不是包成成功对象。想宽松一点的 server，至少给结果加 `isError: true`——但"你要的工具不存在"，正确回答就是 `-32602`。

# 案例 008 —— 六台 server 的工具，模型无从选择：每个工具的 `description` 都是空串

**结论：low（模式类，6 台 server，79 个工具被标记，合计约 2.17 万下载/周）。** 这些 server 在 `tools/list` 里给部分或全部工具返回 `description: ""`。描述是 LLM 判断*何时*该调用这个工具的唯一依据，参数 schema 只说明怎么调。描述为空时，模型看到的只是名字（`search`、`update-flows`、`get_duplicate_packages`）加一串参数，只能靠名字硬猜；工具一多，这些工具等于隐身，选错了还像是模型的问题，看不出是 server 的 bug。

六家犯的是同一个 TypeScript SDK 的疏忽：三参数 `server.tool(name, schema, handler)` 重载把描述放在**第二个**参数，而这里的第二个参数是 Zod raw shape。描述要走四参数重载或对象形式 `server.registerTool(name, { description, inputSchema }, handler)`。容易漏，是因为 server 照样能跑，协议里只是多了一个空字符串。

| server | 下载/周 | 描述为空的工具 | 上游 |
|---|---:|---:|---|
| `@fanyangmeng/ghost-mcp` | 9,978 | 42 / 42（且 `inputSchema` 无属性） | npm 元数据无仓库 |
| `@rsdoctor/mcp-server` | 6,406 | 1 / 15（`get_duplicate_packages`） | web-infra-dev/rsdoctor |
| `simple-loki-mcp` | 3,034 | 3 / 3（`query_loki`、`get_label_values`、`get_labels`） | ghrud92/simple-loki-mcp |
| `wikipedia-mcp` | 949 | 2 / 2（`search`、`readArticle`） | timjuenemann/wikipedia-mcp——已提 issue #1（2026-12-23） |
| `node-red-mcp-server` | 839 | 20 / 20（`get-flows`、`update-flows`、`inject`、`search-nodes` 等） | karavaev-evgeniy/node-red-mcp-server——草稿已写 |
| `@regle/mcp-server` | 462 | 11 / 11（`regle-*`） | victorgarciaesgi/regle——草稿已写 |

**证据：** `findings/{ghost-mcp,rsdoctor__mcp-server,simple-loki-mcp,wikipedia-mcp,node-red-mcp-server,regle__mcp-server}.check.json`（均含 `schema.description`，severity `low`；逐工具计数在 `findings` 数组里）。

除数量外有两点值得说。一是波及面不均：`rsdoctor` 只有十五个工具里的一个中招，而 `node-red-mcp-server` 和 `@regle/mcp-server` 是整份文件都用三参数写法注册——同一种编码习惯被复制到了每一个工具。二是最重的那家 `ghost-mcp`（9,978/周，42 个工具）连 `inputSchema` 属性都没有，既没有描述可供选择，也没有参数可供客户端校验；且 npm 元数据里没有仓库地址，没地方上报。六家里四家有公开 tracker：已提一份（`wikipedia-mcp#1`），另两份草稿就绪，`rsdoctor` 只是单个工具的 SDK 用法问题，属于维护者顺手可改。

## 我们愿意提的修法

要么在第二个参数的位置给每个工具写一句话，要么换成对象形式：

```ts
server.registerTool(
  "search",
  { description: "Search Wikipedia and return matching articles", inputSchema: { query: z.string() } },
  async ({ query }) => { ... }
);
```

如果还用旧重载，描述是在 schema **之前**的那个参数：`server.tool("search", "Search Wikipedia and return matching articles", { query: z.string() }, handler)`。这里的描述不是给人类看的文档，而是客户端展示给模型的路由信号。

# 案例 009 —— `@ardennguyen/zalo-agent-cli`（npm，约 3.4k 下载/周）：一个 issue，当天发布的新版就修了

**判定：low → 4.10.2 已在上游修复。** 可选 HTTP 传输（`mcp start --http <端口>`）在不设 token 时对每个响应都发 `Access-Control-Allow-Origin: *`，每个预检回 `204`，且不读 `Host` 与 `Origin`。判 low 而非 medium：HTTP 是可选开关（默认 stdio），且服务端要求已登录的 Zalo 账号才能启动，所以只能读源码定级，没法开真端口实测。

**上游：** https://github.com/ardennguyen/zalo-agent-cli/issues/161 —— 2026-12-29 07:15 UTC 提交；维护者 2026-12-30 07:23 UTC 确认并欢迎提 PR；PR #166（"an HTTP server with no token serves its own machine only"，`Fixes #161`）07:56 UTC 合入，4.10.2 于 08:56 UTC 发到 npm。复验评论：https://github.com/ardennguyen/zalo-agent-cli/issues/161#issuecomment-8215816088

## 原来的问题

- `src/mcp/mcp-http-transport.js`：第一个中间件设 `Access-Control-Allow-Origin: *`、`Allow-Headers: ..., Authorization, ...`，`OPTIONS` 直接回 `204`——在鉴权之前，且对任何 Origin。
- `authOn()` 只在有 `--auth <token>`、命名 API key 或 OAuth 时为真；否则 `/mcp` 无凭据开放。
- `toNodeHandler(...)` 没有 Host/Origin 白名单，SDK 的 DNS 重绑定保护默认关闭。

## 修复做了什么（4.10.2）

- 新增 `src/mcp/open-access.js`：`whyNotLocal(req)` 返回 `peer` / `forwarded` / `host` / `origin` / `null`。无凭据时 HTTP 层在任何路由之前回 `403 local_only`（含预检），逐请求判定（运行中增删 API key 会切换分支）。
- `Access-Control-Allow-Origin` 只对本地 `Origin` 回显（`isLocalOrigin`），并加 `Vary: Origin`；无凭据分支不再发 `*`。有 token 时行为不变。
- 服务器自身在容器/虚拟机里运行时可用 `ZALO_MCP_LOCAL_PEERS=gateway`。

## 对 npm 发布版核对（2026-12-30）

拉取 `@ardennguyen/zalo-agent-cli@4.10.2`（shasum `0950c501cd2f55cdd70e1a6708ca5fa63f34ec2a`），用构造请求跑 `whyNotLocal` / `isLocalOrigin`：

| 请求（除注明外 peer 均为回环） | `whyNotLocal` |
|---|---|
| 回环 Host，无 Origin | `null`（放行） |
| `Origin: http://evil.example` | `origin` |
| `Host: evil.example:38471` + 同源 Origin | `host` |
| `Host: evil.example:38471`，无 Origin | `host` |
| `X-Forwarded-For: 1.2.3.4` | `forwarded` |
| `Sec-Fetch-Site: cross-site` | `origin` |
| peer `10.1.2.3` | `peer` |
| `Origin: http://localhost:3000`，回环 Host | `null`，`isLocalOrigin` 为真 |

仍未实机：`mcp start --http` 需已登录 Zalo 账号，本环境没有开真实监听端口；核对依据是发布包内的模块逻辑与仓库的 `tests/unit/open-access.test.js`。

## 还剩什么

- 有凭据分支不变：设了 token 仍发 `Access-Control-Allow-Origin: *`，靠 bearer 校验保护。
- `mcp start --http --host 0.0.0.0` 仍绑定全部网卡；无凭据时只服务本机调用方，文档要求局域网使用时设 token。

# Case 010 — `@profullstack/autoinfluencer`（npm，约 100 次下载/周）：一次 issue，当天在 main 修好

英文版：[`CASES.md`](CASES.md)

**判定：medium → 上游已在 main 修复（0.3.2，撰写时 npm 尚未发布）。** `autoinfluencer serve`（默认 `127.0.0.1:8787`，`local: true`）每个响应都带 `Access-Control-Allow-Origin: *`，任何 `OPTIONS` 在路由前就回 `204`，且不传 `authenticate` 钩子——零鉴权、无 `Host`/`Origin` 校验。任意网页都能读取或覆盖已保存的 persona、入队帖子，并触发 `publish_due {"confirm": true}`。

**上游：** https://github.com/profullstack/autoinfluencer/issues/17 —— 2026-12-30 12:37 UTC 提交，14:52 UTC 被维护者以提交 `a9f7c93060`（"fix(serve): keep web pages out of the unauthenticated local server (#17) (#18)"，版本升到 0.3.2）关闭为 completed。复验评论：https://github.com/profullstack/autoinfluencer/issues/17#issuecomment-8225085787

## 原来错在哪（0.3.1）

- `src/server.js`：`createHandler` 总是调用 `cors(res, opts.cors)`（默认 `*`），任何 `OPTIONS` 在路由前都回 `204`，从不看 `Host`、`Origin` 或 `Sec-Fetch-Site`。
- `serve()` 没有 `allowedHosts`；`bin/autoinfluencer.js serve` 只传 `{ port, host, local: true }`，也不提示它没有鉴权。

## 修复做了什么（`a9f7c93060`）

- `guarded = (opts.local ?? !opts.tools) && !opts.authenticate`：没有 `authenticate` 钩子的本地服务器在路由前直接 `403`，且不发 CORS 头。
- `refuse()`：`Host` 不是 `localhost`、IP 字面量或 `allowedHosts` 之一 → `403 host not allowed`；带 `Origin` 时必须等于 `scheme://<Host>` 或显式 `cors` 来源；否则若带 `Sec-Fetch-Site` 必须是 `same-origin` 或 `none`。
- `serve()` 把绑定 `host` 加入 `allowedHosts`；`--allow-host name[,…]` 接受隧道域名；`serve` 打印 `warning: no authentication: ...`。

## 按 main `a9f7c93060` 复核（2026-12-30）

跑了 `node --test test/server.test.js`（4/4 通过，含两个新增护栏测试），并在提交 tarball 的源码上对 `autoinfluencer serve --port 18790` 做独立探针（默认 `127.0.0.1`、隔离 `HOME`、预置 `persona.json`）：

| 请求 | 修复前（0.3.1） | 修复后（`a9f7c93060`） |
|---|---|---|
| `GET /api/persona_get` `Origin: https://evil.example` | 200 + `ACAO: *` + persona | 403 `cross-origin request refused`，无 CORS 头 |
| `Origin: null` / `Origin: http://localhost:1` | 200 + `ACAO: *` | 403，无 CORS 头 |
| `OPTIONS /api/persona_get` `Origin: evil` | 204 + `ACAO: *` | 403，无 CORS 头 |
| `Sec-Fetch-Site: cross-site` / `same-site` | 200 | 403 |
| `Host: evil.example`、`127.0.0.1.evil.example:18790`、`evil.example@127.0.0.1` | 200 | 403 `host not allowed` |
| 恶意 Origin 的 `POST /api/queue_add`、`/api/persona_save`、`/api/publish_due {"confirm":true}` | 被执行 | 403，persona.json 未变 |
| 恶意 Origin 的 `POST /mcp` initialize / tools/call | 被执行 | 403 |
| 同源 `Origin: http://127.0.0.1:18790`、`Host: localhost:18790`、非浏览器（无 Origin/Sec-Fetch-Site） | 200 | 200，无 CORS 头 |
| 启动 stderr | 无 | `warning: no authentication: ...` |

证据：`tmp/c359/probe.py`、`tmp/c359/probe_out.txt`、`tmp/c359_fix_commit.json`。

## 还剩什么

- 撰写时（UTC+8 23:06）npm `latest` 仍是 0.3.1；发布提交已在 main，复核基于源码。
- `--host 0.0.0.0` 仍是显式选择绑全网卡且无鉴权（现在会打警告）；IP 字面量 `Host` 是给非浏览器工具按设计放行的，网页仍被拒（已用 `Origin: https://evil.example` 对局域网地址验证）。

[End of file.]
