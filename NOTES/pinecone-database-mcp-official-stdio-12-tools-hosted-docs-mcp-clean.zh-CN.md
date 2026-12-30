# `@pinecone-database/mcp` 0.4.0（`pinecone-mcp`）：Pinecone 官方 MCP server——纯 stdio、12 个工具、文档工具走出站 HTTPS 到托管 docs MCP——clean，无监听端口（10,675/周）

**结论。** `@pinecone-database/mcp` 0.4.0 是 Pinecone 官方 MCP server：只用 `StdioServerTransport`，共 12 个工具——`search-docs`（作为出站 Streamable HTTP 客户端调用 Pinecone 托管文档 MCP `https://prod-1-data.ke.pinecone.io/mcp/assistants/pinecone-docs`）加 11 个数据库工具（`list-indexes`、`describe-index`、`describe-index-stats`、`create-document-index`、`create-index-for-model`、`upsert-documents`、`upsert-records`、`search-document-index`、`search-records`、`rerank-documents`、`cascading-search`），需要 `PINECONE_API_KEY`。npm；Apache-2.0；自 0.1.2 起 21 个版本，`0.4.0` 发布于 2026-10-29；55 个文件 / 解包 79,790 B，shasum `d2cde3d7…`；bin `pinecone-mcp` → `dist/index.js`；node >=22.0.0；3 个依赖（`@modelcontextprotocol/sdk` ^1.25.3、`@pinecone-database/pinecone` ^9.1.0、`zod` ^4.3.6）；仓库 pinecone-io/pinecone-mcp 公开、Apache-2.0、72 star、39 open issue、有 `SECURITY.md`。

**跑了什么（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install @pinecone-database/mcp@0.4.0` 装进 `/tmp/c348/app`，100 个包；无真实 `PINECONE_API_KEY`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 静态 grep `dist/**/*.js` | `.listen(` 0、`createServer` 0、`http.createServer` 0、`express` 0、`StreamableHTTPServerTransport` 0；`StreamableHTTPClientTransport` 1（仅文档客户端）、`StdioServerTransport` 1；`child_process`/`exec`/`eval` 0 |
| B | stdio 握手 + `tools/list` + 未知工具 + 缺 key（`tmp/c348/probe_out.txt`） | serverInfo `pinecone-mcp` 0.4.0，instructions 1170 字符；列出 12 个工具；`tools/call no_such_tool` → `isError:true`，文本 `MCP error -32602: Tool no_such_tool not found`；缺 key 调 `list-indexes` → `isError:true` 固定提示 “Do not retry. Ask the user to create an API key at https://app.pinecone.io…”——不崩溃 |
| C | 监听面（`tmp/c348/probe2_out.txt`） | 服务进程空闲时拥有 **0** 条 `ss -ltnpH`、0 条 `ss -tanpH`；全机监听基线 19 → 19 |
| D | `tools/call search-docs {query:'x'}` | 经出站 HTTPS 到 `prod-1-data.ke.pinecone.io:443` 的真实托管 docs MCP，返回文本 `{"file_name":"pinecone-docs.md","content":…}`；未开任何入站端口 |
| E | stderr | 只有 `Warning: PINECONE_API_KEY environment variable is not set…` 与 `Pinecone MCP Server running on stdio`；无任何密钥材料 |

**来源。**

- `dist/index.js`：`setupServer()` → `new StdioServerTransport()` → `server.connect(transport)`。
- `dist/server.js`：`new McpServer({name:'pinecone-mcp', version: PINECONE_MCP_VERSION}, {instructions})`；`addDocsTools(server)`；`addDatabaseTools(server)`。
- `dist/constants.js`：`DOCS_MCP_URL = 'https://prod-1-data.ke.pinecone.io/mcp/assistants/pinecone-docs'`；`export const { PINECONE_API_KEY } = process.env;`（全包唯一读 env 处）。
- `dist/tools/docs/search-docs.js`：惰性创建 `StreamableHTTPClientTransport(new URL(DOCS_MCP_URL))` + `Client('pinecone-docs', version)` → `callTool('get_context')`；任何异常转成带重试提示的 `isError` 文本，失败后重置 promise 下次重连。
- `dist/tools/database/common/pinecone-client.js`：`if (!PINECONE_API_KEY) throw new Error('PINECONE_API_KEY environment variable is not set… Do not retry…')`；否则 `new Pinecone({ apiKey: PINECONE_API_KEY, sourceTag: 'pinecone-mcp@' + version })`。
- `dist/tools/common/format-error.js` + `dist/error.js`：`z.setErrorMap(errorMap)` 给错误输入 -32602 指引；`formatError` 把已知 Pinecone 错误类映射为 `e.message + "\n\nNext step: …"`（不含密钥）。
- `dist/version.js`：读 `../package.json`，失败回退 `'unknown'`。
- 发布清单无 `install`/`postinstall` 脚本；`files: [dist, !dist/**/*.test.js, …]`。

**备注。**

- (1) clean，不是 finding：该包**不开端口**；只做 stdio。12 个工具里 11 个是 `@pinecone-database/pinecone` 的薄封装，只验证到“缺 key 拦截”这一层（无 Pinecone 账号）；`search-docs` 对真实托管文档端点实测通过。
- (2) 观察项（非缺陷）：`engines` node >=22.0.0；共 21 个已发布版本含 3 个 `-dev`；仓库 39 个 open issue；`SECURITY.md` 要求私密报告到 `security@pinecone.io` / GitHub advisories——无内容需要上报。
- (3) 未测：有真实 key 的数据库调用；包内不存在 HTTP/SSE 传输；npx 冷启动。

**判定：clean (probed)。** 纯 stdio、0 个监听 socket，出站仅固定 docs 端点 + 经 SDK 调 Pinecone API；缺 key 时 fail-closed 并给固定提示；未知工具返回带 `MCP error -32602` 的 `isError`；全程不打印密钥。

**证据。** `findings/pinecone-database-mcp.stdio.txt`；探针 `tmp/c348/probe_out.txt`、`tmp/c348/probe2_out.txt`；registry `tmp/c348_npm.json`；GitHub `tmp/c348_gh_repo.json`、`tmp/c348_tree.json`；源码快照 `tmp/c348/src/package/`。不在 `transport_surface.py` 中（无 socket）。
