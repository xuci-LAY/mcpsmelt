# 同一个 stdin 上的一只二进制、两个协议时代：@mastra/mcp-docs-server 1.4.3

**结论。** `@mastra/mcp-docs-server` 1.4.3（npm，2026-12-20..26 周下载 126,970）是纯 stdio——没有 `--transport`、没有 `--port`、没有 `listen()`，0 个监听——但它的单个 bin（`mcp-docs-server` → `dist/stdio.js`）在同一个 stdin 上服务**两个协议时代**：它偷看第一行，是合法的旧版 `initialize` 就交给 1.x `@mastra/mcp`（协议 2025-06-18），别的任何东西都交给 2.x `@mastra/mcp` 的 **2026-07-28** 版本；后者对没带信封的请求回 `-32022`，并列出 `supported: ["2026-07-28"]`。

**实测（2026-12-28，node v22.24.0，vm linux）。** 解包 tarball（10.5 MB，1,166 文件），在 `dist/*.js` 里 grep `StreamableHTTP`、`SSEServerTransport`、`.listen(`、`--transport`、`--port`、`--http`、`createServer(` —— 0 命中。接着 `npm install @mastra/mcp-docs-server@1.4.3`（251 个包，189 MB），用隔离的 `HOME` 起两次 `mcp-docs-server`，每次按探针 pid 及其子进程过滤 `ss -ltnp`。

| 运行 | stdin 第一行 | server 回答 | 工具数 | 监听 | HOME 写入 |
|---|---|---|---:|---|---|
| legacy | `initialize`（protocolVersion 2025-06-18） | `protocolVersion` 2025-06-18，serverInfo `Mastra Documentation Server` 1.4.3，capabilities tools(logging, prompts) | 8 | 0 | 无 |
| modern | 带 `_meta` 信封的 `server/discover` | `supportedVersions: ["2026-07-28"]`，`capabilities` tools + logging + prompts，`resultType: "complete"`，`_meta["io.modelcontextprotocol/serverInfo"]` 1.4.3 | 8 | 0 | 无 |
| modern 无信封 | 不带 `_meta` 的 `server/discover` | 错误 `-32022 Unsupported protocol version: the request did not name a protocol version`，`data.supported: ["2026-07-28"]` | — | 0 | 无 |

两个时代列出同样的 8 个工具（`mastraDocs`、`mastraMigration`、`getMastraHelp`、`listMastraPackages`、`getMastraExports`、`getMastraExportDetails`、`readMastraDocs`、`searchMastraDocs`）和 2 个 prompt（`upgrade-to-v1`、`migration-checklist`）。stdin EOF → exit 0，无子进程，`HOME` 下无任何文件（错误日志目录 `~/.cache/mastra/mcp-docs-server-logs/` 只在 error/critical 路径才写）。`logger.info` 只向 stderr 写一行 JSON（`Started Mastra Docs MCP Server`，`data.protocol` 写明哪个时代）。

**时代切换怎么做的。** `dist/src-*.js` 1427–1433 行：`const era = detectProtocolEra(await peekFirstLine(process.stdin)); await createDocsServer(era).startStdio();`。`detectProtocolEra` 只在第一行能解析成 `method === "initialize"` 的 JSON-RPC 对象时才回 `"legacy"`；其余一切——空行、批量数组、非 JSON 字节——都进 2026-07-28 server。`peekFirstLine` 用 `stream.unshift` 把字节塞回去，后面的 transport 看到的是没动过的流。2.x server 随后要求每个请求都带 `_meta` 信封（`io.modelcontextprotocol/protocolVersion`、`io.modelcontextprotocol/clientCapabilities`）；HTTP 才有的 `MCP-Protocol-Version` 头，在 stdio 上我们没找到对应的东西。

**对指南的意义。**
- 这是我们扫到现在第一台真正交付 2026-07-28 版本的 server，而且没有为此多开一个端口：时代按进程、按客户端第一条消息选，不靠 flag 也不靠环境变量。只看 README 或只找 `--transport` 的传输面审计，会把它记成"就一个 stdio"，整个第二个协议面都漏掉。
- 嗅探只有一行深。旧版客户端如果第一行不是 `initialize`（批量、多余空行、先喊 `tools/list`），就被送进现代版 server，拿到的是协议版本错误而不是 2025-06-18 会话。实际会不会踩到取决于宿主第一条消息的习惯；调"某个编辑器能用、另一个不能"时值得知道这一点。
- 没有 socket、没有 Origin、没有 CORS、没有凭据——所以账本判词维持 `clean (probed)`，这一行也不进 `transport_surface.py`。

**没测的。** `tools/call`（这些工具只读本地文档/源码映射，无网络面）、批量握手的旧客户端、Windows 换行。证据：[findings/mastra-mcp-docs-server.stdio.txt](../findings/mastra-mcp-docs-server.stdio.txt)。同时作为第 16 个纯 stdio 包加进 [npm-long-tail-is-stdio.zh-CN.md](npm-long-tail-is-stdio.zh-CN.md)。
