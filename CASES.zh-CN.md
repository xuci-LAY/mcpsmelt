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
