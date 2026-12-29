# `@inkdropapp/mcp-server` 1.13.0：纯 stdio 的 Inkdrop MCP 桥，19 个工具，零监听端口（739/周）

**结论。** `@inkdropapp/mcp-server`（Inkdrop 的 MCP server；bin `inkdrop-mcp-server` → `dist/index.js`）是纯 stdio 的 MCP server，通过 Inkdrop 桌面应用的本机 HTTP API 读写笔记。发布包里没有任何 HTTP server、SSE/Streamable HTTP 传输、`.listen()`、socket 或 CORS 代码，唯一传输是 `@modelcontextprotocol/server` 的 `serveStdio`。凭据来自 `INKDROP_LOCAL_SERVER_URL`、`INKDROP_LOCAL_USERNAME`、`INKDROP_LOCAL_PASSWORD`，只以 HTTP Basic 认证发往配置的基址。

**实测（2026-12-29，VM linux x86_64，node v24.24.0）。**

| # | 操作 | 结果 |
|---|---|---|
| A | 无 env、关 stdin 启动 `node dist/index.js` | 0.19 秒后退出 0，stdout 空，stderr `Secure MCP Inkdrop Server running on stdio`（零配置也能启动；但没有任何监听） |
| B | 无 env stdio 会话 | `initialize` 正常（`serverInfo Inkdrop 1.13.0`，协议 2025-06-18，capabilities `extensions`、`resources`、`tools`）；`tools/list` 19 个工具，0 个带 annotations，0 个带 outputSchema；`tools/call list-notebooks` / `list-notes` → `isError: true`，文本 `Invalid URL`；`ss -ltnpH` 无该进程的监听端口 |
| C | stdio，`INKDROP_LOCAL_SERVER_URL=http://127.0.0.1:7999`、`INKDROP_LOCAL_USERNAME=user`、`INKDROP_LOCAL_PASSWORD=pass`（mock 上游在 127.0.0.1:7999） | `list-notebooks` → `GET /books` 200；`list-notes` → `GET /notes?keyword=&sort=updatedAt&descending=true&limit=100` 200；`read-note {"noteId":"note:abc"}` → `GET /note:abc` 200；`search-notes {"keyword":"hello"}` → `GET /notes?keyword=hello&limit=10&highlight=true` 200；`create-note` → `POST /notes` 带 JSON 体和 `Content-Type: application/json` 201；每个请求都带 `Authorization: Basic dXNlcjpwYXNz`（`user:pass`）以及 `Inkdrop-Agent-Session` / `-Client` / `-Client-Version` / `-Workspace` 头；无监听端口 |
| D | `read-book {"bookId":"book:missing"}` | mock 回 401 → `isError: true`，文本 `Fetch error [401] Unauthorized`，进程不崩 |
| E | `no_such_tool {}` / `read-book {}`（缺参数） | `-32602 Tool no_such_tool not found` / `isError: true` `Input validation error: … bookId: Invalid input: expected string, received undefined` |
| F | env 为空字符串（`…URL=""`、用户名密码 `""`） | `initialize` 正常，`list-notebooks` → `isError: true`，`Invalid URL` |
| G | 只设 URL，不设用户名/密码 | `list-notebooks` → 200；mock 日志显示 `Authorization: Basic dW5kZWZpbmVkOnVuZGVmaW5lZA==`（即 `undefined:undefined`）：缺凭据 env 被直接拼进 Basic 头而非拒绝 |
| H | 关 stdin | 发出 `DELETE /agent/session`，退出 0，stderr 只有启动横幅；无残留进程，`ss` 回基线 |

`npm install --omit=dev --legacy-peer-deps`：`@modelcontextprotocol/server` 2.6.0（含 `@modelcontextprotocol/core`）、`@inkdropapp/protocol-utils` 1.0.1、`inkdrop-model`、`inkdrop-consts`、`ajv`、`zod` 4.6.7 —— node_modules 顶层 11 项，19,696,612 B。

**出处。**

- `dist/index.js`：只 import `serveStdio`（`@modelcontextprotocol/server/stdio`）；`trackAgentSession(process.stdin)`；加载自带的 `skills/skills/*/SKILL.md`；`serveStdio(context => buildServer(context, { skills }), { onerror })`。
- `dist/server.js`：`new McpServer({ name: "Inkdrop", version: SERVER_VERSION })`，`SERVER_VERSION` 从 `package.json` 读（1.13.0）；注册笔记 resource 与 note/tag/notebook/file/introduction 工具。
- `dist/client/local-server.js`：配置在模块加载时从 `INKDROP_LOCAL_SERVER_URL`、`INKDROP_LOCAL_USERNAME`、`INKDROP_LOCAL_PASSWORD` 读取一次（无校验，`dist/` 里没有其它 env）；`fetchJSON`/`postJSON` 用 `new URL(path, baseUrl)`，带 `Authorization: Basic base64(user:pass)` 与 `Inkdrop-Agent-*` 头；非 2xx 抛 `Fetch error [<status>] <statusText>`；`sendAgentSessionSignal` 以 3 秒超时 POST/DELETE `/agent/session` 并吞掉失败。
- `dist/client/agent-session.js` + `agent-identity.js`：代理头由 MCP 客户端信息与 workspace roots 生成；值截到 128 个 UTF-16 单元并做百分号编码。
- 全包 grep `StreamableHTTP|SSEServerTransport|createMcpHandler|listen(|0.0.0.0|transport|allowedOrigin|allowedHost|hostHeader|cors|express` 在 `dist/` 运行期代码无命中。

**备注。**

- 启动不校验配置：没有 env 也能启动，每次工具调用报 `Invalid URL`；只设 URL 时 Basic 认证头字面是 `undefined:undefined`（F、G 行）。仅配置处理观察——本身没有网络监听可暴露。
- 19 个工具完全没有 `annotations`（无 `readOnlyHint` / `destructiveHint`），而 `create-note`、`update-note`、`patch-note`、`create-book`、`update-book`、`create-tag`、`update-tag`、`create-file` 会写用户数据库。
- 基址接受 `http://`，运营者若指向远程主机 Basic 凭据会随行；设计目标是回环上的 Inkdrop app API（README 链接 Local HTTP Server API 文档）。
- 上游 `inkdropapp/mcp-server`（Apache-2.0，58 star、8 fork，无 `SECURITY.md`，1 条 open issue，2026-12-23 推送）——无缺陷可报。

**判定。** clean (probed)。

**证据。** `findings/inkdropapp-mcp-server.transport.txt`；探针 `tmp/c310_mock_upstream.py`、`tmp/c310_stdio_probe.py`，输出 `tmp/c310_probe_out.txt`，工具名 `tmp/c310_tool_names.txt`，mock 请求日志 `/tmp/c310/mock_upstream.log`（存档 `tmp/c310_mock_upstream.log`）。