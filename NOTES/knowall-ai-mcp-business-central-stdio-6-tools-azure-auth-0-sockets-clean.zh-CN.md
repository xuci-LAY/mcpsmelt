# `@knowall-ai/mcp-business-central` 0.1.4：带 6 个工具、Azure 鉴权的纯 stdio Business Central 服务器，0 个监听端口 —— clean (probed)

**结论。** `@knowall-ai/mcp-business-central` 0.1.4（npm；MIT；bin `mcp-business-central` → `build/index.js`；上周下载 126 次）是 Microsoft Dynamics 365 Business Central 的**纯 stdio** MCP 服务器。它**不监听任何端口**，没有 HTTP 传输、没有 CORS、没有遥测；只读 6 个 `BC_*` 环境变量，每次工具调用时向 `@azure/identity` 取令牌（默认 `AzureCliCredential`，或 `ClientSecretCredential`），然后对 `BC_URL_SERVER` 发 `fetch` 请求。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball 解包后用 `npm i --omit=dev --ignore-scripts` 装进 `tmp/c376/proj/package`——`prepare` 会跑 `npm run build` 而 devDependencies 未装，所以跳过脚本、直接用预编译的 `build/`；隔离 `HOME=tmp/c376/home`；本机无 `az` CLI）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c376/npm.json`、`tmp/c376/pkg.tgz`） | 0.1.4 发布于 2026-06-04T11:11:18Z；创建 2025-10-24；**5 个版本**（0.1.0–0.1.4）；MIT；`type: module`；shasum `c9b4a47e…`，tarball sha256 `24f80ad5…`；4 个文件，解包 25,605 B（build/index.js 10,299 B、build/business-central-client.js 5,184 B、README.md 9,254 B、package.json 868 B）；node >=18；依赖 `@azure/identity ^4.0.0`（实装 4.14.1）与 `@modelcontextprotocol/sdk 0.6.0`（固定版本，实装 0.6.0）；**无 `repository` / `homepage` 字段**；作者 KnowAll AI，维护者 `bengweeks <ben.weeks@outlook.com>`；README 指向 `github.com/knowall-ai/mcp-business-central`（公开，10 stars，5 个 open issue，未归档，pushed 2026-09-17） |
| B | 静态阅读 `build/index.js`（274 行）+ `build/business-central-client.js`（132 行） | `StdioServerTransport` 是唯一传输；没有 `http.createServer`、`express`、`cors`、`.listen(`、`0.0.0.0`，也没有 `node:http`/`node:net`；环境变量：`BC_URL_SERVER`、`BC_COMPANY`、`BC_AUTH_TYPE`（默认 `azure_cli`）、`BC_TENANT_ID`、`BC_CLIENT_ID`、`BC_CLIENT_SECRET`；缺 `BC_URL_SERVER`/`BC_COMPANY`、`BC_AUTH_TYPE` 非 `azure_cli`/`client_credentials`、或缺 client_credentials 三个变量时都在 stderr 打消息并 rc 1 退出 |
| C | 缺变量 / 错变量 | 完全无 env → rc 1，stderr `Error: BC_URL_SERVER and BC_COMPANY environment variables are required`；`BC_AUTH_TYPE=client_credentials` 缺三个 ID → rc 1 `Error: BC_TENANT_ID, BC_CLIENT_ID, and BC_CLIENT_SECRET are required…`；`BC_AUTH_TYPE=bogus` → rc 1 `Error: BC_AUTH_TYPE must be either "azure_cli" or "client_credentials"` |
| D | `--version` / `--help`（已设 env） | stdout 均无输出，stderr 打 `Business Central MCP server running on stdio`，rc 0（参数被忽略，服务器直接启动） |
| E | 初始化 + `tools/list`，`BC_URL_SERVER=http://127.0.0.1:<假服务>` + `BC_COMPANY="Fake Co"`（`tmp/c376/probe.py` → `probe_out.json`） | `serverInfo {name:"business-central", version:"0.1.0"}`，协议 **2024-11-05**（SDK 0.6.0），capabilities `{tools:{}}`；**6 个工具**：`get_schema`、`list_items`、`get_items_by_field`、`create_item`、`update_item`、`delete_item`；**node 监听 0 个**，stderr 只有启动那一行 |
| F | 对 6 个工具和 1 个不存在工具逐个 `tools/call` | 每次都在 0.00 秒返回 `isError: true`，文本 `Error: Azure CLI could not be found. Please visit https://aka.ms/azure-cli for installation instructions…`（取令牌阶段就失败，未发任何 HTTP）；`no_such_tool` → `isError: true` `Error: Unknown tool: no_such_tool`；**假 Business Central 服务器没有收到任何请求（0 个）** |
| G | 隔离 HOME 下写入的文件 | 无 —— `HOME` 仍为空；stdin 结束约 1 秒后进程 rc 0 退出 |

**出处。**

- `build/business-central-client.js`：`request()` 先 `credential.getToken('https://api.businesscentral.dynamics.com/.default')`，再 `fetch(url, {method, headers: {Authorization: 'Bearer …', 'Content-Type': 'application/json', Accept: 'application/json'}, body})`，目标为 `BC_URL_SERVER`；对 URL/协议不做任何校验。
- URL 拼法：`${serverUrl}/companies?$filter=name eq '${companyName}'`、`${serverUrl}/companies(${companyId})/${resource}`，PATCH/DELETE 带 `If-Match`（`@odata.etag` 或 `*`）；`listItems` 用 `URLSearchParams` 拼 `$filter/$top/$skip`；`getItemsByField` 把 `${field} eq '${value}'` 直接拼进过滤串，不转义单引号。
- `build/index.js`：`new Server({name: 'business-central', version: '0.1.0'}, {capabilities: {tools: {}}})` 挂在 `StdioServerTransport` 上；`version` 写死 `0.1.0` 而包是 0.1.4；所有处理器都把异常包成 `{content: [{type: 'text', text: 'Error: …'}], isError: true}`。

**说明。**

- (1) 传输：纯 stdio，0 个监听端口 —— 不进 transport 表面条目（`transport_surface.py` 未改，仍为 168）。
- (2) 观察项：`serverInfo.version` 报 `0.1.0` 而包是 `0.1.4`；协议版本 `2024-11-05`（因固定 SDK 0.6.0）；`--help`/`--version` 被忽略；`BC_URL_SERVER` 接受明文 `http://` 和任意主机，且 Bearer 令牌会被发过去；`get_items_by_field` 与公司名查询把字符串直接拼进 OData `$filter`，不转义 `'`；从 git 或解包目录安装时 `prepare` 会跑 `npm run build`（需要 devDependencies）；npm 元数据无 `repository` 字段（README 里指向 GitHub 仓库）。
- (3) 未实测：真实 Business Central 租户与真实 Azure AD 令牌（`AzureCliCredential` 需要 `az login`，`client_credentials` 会用真实 app secret 访问 `login.microsoftonline.com`）、真实 OData 响应、PATCH/DELETE 的 `If-Match` 行为。
- (4) 未上报：判定为 clean。

**判定：clean (probed)。** 纯 stdio 的 Business Central MCP 服务器：6 个 CRUD 工具，令牌经 `@azure/identity` 的 Azure CLI 或 client-credentials 获取，出站只去 `BC_URL_SERVER`，0 个监听端口，无遥测，未向 HOME 写文件。
