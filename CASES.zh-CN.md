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
