# `@taiga-ui/mcp` 0.5.0：显式 `--transport http` 默认绑 `0.0.0.0:8080`，无状态、无鉴权、不校验 Host/Origin；只读公开文档、不发任何 CORS 头（2,992/周）

**结论。** `@taiga-ui/mcp` 0.5.0 是 Taiga UI 文档 MCP server（npm；Apache-2.0；2025-10-16 起 25 个版本，0.5.0 于 2026-12-15 发布；51 个文件、解包 175,741 B；bin `taiga-ui-mcp` → `dist/index.js`；仓库 taiga-family/taiga-ui-mcp，17 star；无 SECURITY.md）。默认走 stdio（4 个只读工具：`get_overview`、`get_list_components`、`get_component_example`、`get_migration_guide`）。`--transport http`（README 写明的远程客户端 / AI Tools Hub / 自带 Dockerfile 用法）起一个 `node:http` 服务，经 `@modelcontextprotocol/node` 的 `toNodeHandler(createMcpHandler(...))` 处理，默认绑 `0.0.0.0:8080`，按请求新建 McpServer（无状态）。没有凭据、不校验 Host、服务端接受任意 `Origin`，但响应里不带任何 `Access-Control-Allow-Origin` 头；`/health` 与 `/ready` 无鉴权返回 200 `ok`。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm registry tarball 装进 `/tmp/c332/app`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `node dist/index.js --source-url=https://taiga-ui.dev/llms-full.txt`（默认） | stdio `initialize` → `serverInfo` `taiga-ui-mcp` 0.5.0、`protocolVersion 2025-06-18` |
| B | `--transport http --port 39461 --source-url https://taiga-ui.dev/llms-full.txt` | 日志 `MCP server listening on http://0.0.0.0:39461/mcp`；`ss` → **`0.0.0.0:39461`**；`GET /health` → 200 `ok`；文档加载后 `GET /ready` → 200 `ok` |
| C | `POST /mcp` initialize，无凭据：不带 Origin / `Origin: http://evil.example` / `Origin: http://localhost:3000` | 全部 **200**、`text/event-stream`、`serverInfo taiga-ui-mcp 0.5.0`，无 `mcp-session-id`（无状态） |
| D | 同上但带 DNS 重绑定形态头 `Origin: http://evil.example:39461` + `Host: evil.example:39461`（以及只带 Host 不带 Origin） | **200** SSE；不校验 Host |
| E | 带重绑定头、无凭据调 `tools/list` 与 `tools/call` | `tools/list` 200 → **4 个工具**（`get_overview`、`get_list_components`、`get_component_example`、`get_migration_guide`）；`get_overview`、`get_list_components` 200 返回 Taiga UI 文档 JSON；参数错误的 `get_component_example` 返回 schema 校验信息 |
| F | `OPTIONS /mcp` 带伪造 Origin 与 `Access-Control-Request-Method: POST` | 405 `Method not allowed.`——没有 CORS 预检，任何响应都不带 `ACAO` |
| G | `POST /other` | 404 |

**出处。**

- `dist/index.js:22-25`：`transport: 'stdio'`、`port: parsePort(process.env.PORT)`（8080）、`host: process.env.HOST || '0.0.0.0'`、`endpoint: '/mcp'`；`:77-100` 参数只有 `--transport stdio|http`、`--source-url`、`--port`、`--host`、`--endpoint`；没有任何鉴权/CORS/Origin 参数。
- `dist/index.js:134-169`（HTTP 分支）：`createMcpHandler(() => buildServer(sourceUrl), { onerror })` → `toNodeHandler(handler, { onerror })`；`createServer` 路由 `/health` → 200 `ok`、`/ready` → 200/503、`config.endpoint` → `nodeHandler(req, res)`、其余 404；`server.listen(config.port, config.host)`。
- `dist/server/server.js:11-15`：`buildServer(sourceUrl)` 先 `setSourceUrl(sourceUrl)`，再 `new McpServer({ name: 'taiga-ui-mcp', version }, { capabilities: { tools: {} } })`。全包没有引用 `@modelcontextprotocol/node` 的 `hostHeaderValidation` / `localhostHostValidation` / `originValidation`。
- `package.json`：依赖 `@modelcontextprotocol/node 2.1.2`、`@modelcontextprotocol/server 2.4.0`、`zod 4.6.7`；发布文件 `dist/`、`README.md`、`LICENSE`。
- `README.md`（0.5.0）"HTTP transport (Streamable HTTP)" 一节："The server can run as a stateless Streamable HTTP endpoint — useful for remote clients and AI Tools Hub registration"；示例显式写 `--host 0.0.0.0`；"`--host` / `--port` — bind host/port (defaults `0.0.0.0` / `$PORT` or `8080`)"；Docker 一节说明镜像以非特权 `node` 用户（UID 1000）在 8080 端口跑 HTTP。全文没提鉴权。
- 上游 `main`（2026-12-30 取）：`package.json` 版本仍是 0.5.0；`src/index.ts` 默认值相同。issue 搜索 `repo:taiga-family/taiga-ui-mcp`：共 11 条，没有关于 HTTP 鉴权/Host/Origin 的（如 #143 MCP apps、#37 "Add readonly and local-only flags like angular cli"、#50 tests）。

**备注。**

- （1）判定 by design，不是 finding：HTTP 是显式开启，文档写明是无状态的远程/容器端点且默认 `0.0.0.0`；能通过它拿到的只有对公开 Taiga UI 文档的只读检索（4 个工具，无用户数据、无文件系统、无写工具），没有可窃取的凭据也没有可改动的东西。未提 issue。
- （2）观察项而非问题：`--host` 默认 `0.0.0.0`，没有回环默认；根本不存在鉴权或令牌选项；不校验 Host（重绑定形态 `Host`/`Origin` 返回 200）；服务端接受任意 `Origin` 但不发 CORS 头，跨域浏览器 fetch 读不到响应（`OPTIONS` 预检 405），只有重绑定或非浏览器客户端能拿到结果；`/ready` 暴露文档加载状态；`buildServer` 每请求调用模块级 `setSourceUrl(sourceUrl)`。
- （3）taiga-family/taiga-ui-mcp 无 SECURITY.md（`/SECURITY.md` 与 `/.github/SECURITY.md` 均 404）。
- （4）未测：经局域网 IP 调工具、`--host`/`--endpoint` 覆盖、`init`/`remove` 子命令、Docker 镜像、Windows/macOS、Node 20–22、恶意 `--source-url`。

**判定：not a finding (by design)。** 无鉴权的全网卡 HTTP 监听是显式开启、README 与 Docker 用法写明的，无状态，且只提供只读公开文档；缺 Host/Origin 护栏最多算加固观察项，没有数据暴露。

**证据。** `findings/taiga-ui-mcp.transport.txt`；探针 `tmp/c332/probe.py`、`tmp/c332/probe2.py`；输出 `tmp/c332/probe_out.txt`、`tmp/c332/probe2_out.txt`、`tmp/c332/stdio_out.txt`、`tmp/c332/stdio.err`；服务日志 `/tmp/c332/a.err`；安装副本 `/tmp/c332/app/node_modules/@taiga-ui/mcp/`；元数据 `tmp/c332_reg.json`、`tmp/c332_repo.json`、`tmp/c332_sec.json`、`tmp/c332_issues.json`，上游 `tmp/c332_main_package.json`、`tmp/c332_main_src_index.ts`。