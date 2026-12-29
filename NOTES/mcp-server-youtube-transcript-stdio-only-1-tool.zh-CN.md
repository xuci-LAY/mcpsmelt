# `@kimtaeyoon83/mcp-server-youtube-transcript` 0.1.1：纯 stdio、1 个工具、0 个监听端口——npm 包落后仓库约一年（2,586/周）

**结论。** `@kimtaeyoon83/mcp-server-youtube-transcript` 0.1.1（npm；MIT；2026-12-21 至 12-27 一周 **2,586 次下载**，2026-12-29 查询；仓库 `kimtaeyoon83/mcp-server-youtube-transcript`，619 star，最后推送 2026-12-17，无 SECURITY.md）是抓取 YouTube 字幕的 MCP server。它唯一的传输是 `StdioServerTransport`（没有 HTTP/SSE，没有端口/主机/传输参数）。实测运行期间没有开任何监听端口，`initialize` 返回 `2024-11-05`（旧版 SDK 0.6.0），列出 1 个工具且描述非空。Clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，代理已 unset，`HOME=/tmp/c285/yt/home`）。**

| 检查 | 观察 |
|---|---|
| 包 | 3 个文件 / 10,046 B：`dist/index.js` 6,865 B、`README.md` 2,248 B、`package.json` 933 B；2024-11-29T05:21:15Z 发布（npm 上只有 0.1.0 与 0.1.1）；bin `mcp-server-youtube-transcript` → `dist/index.js`；依赖 `@modelcontextprotocol/sdk` **0.6.0**（精确锁定）与 `youtube-captions-scraper ^2.0.3` |
| 静态传输（`dist/index.js` L3、L169） | 引入 `StdioServerTransport`；`const transport = new StdioServerTransport(); await this.server.connect(transport);`——无 `StreamableHTTPServerTransport`、无 `SSEServerTransport`、无 `.listen(`、无 `0.0.0.0`、无 `--transport`/`--port`，也完全没有 `process.argv` 处理 |
| 静态网络 | 唯一的出向代码是 `youtube-captions-scraper` 的 `getSubtitles({videoID, lang})`（L65）；没有任何监听 |
| 安装（`npm install` tarball，`--legacy-peer-deps`） | 48 个包，7 秒；装入 sdk 0.6.0 |
| 运行中 `ss -ltnpH` | 基线 19 → 19：进程未开任何监听 |
| `initialize`（stdio，换行分隔 JSON-RPC） | `protocolVersion` `2024-11-05`，`serverInfo` `mcp-servers-youtube-transcript` `0.1.0`（包版本是 0.1.1），capabilities `{"tools":{}}` |
| `tools/list` | 1 个工具：`get_transcript`——"Extract transcript from a YouTube video URL or ID"；schema 为 `url` string、`lang` string（默认 "en"）；`required: ["url","lang"]` |
| `tools/call` 非法输入 | `{"url":"not a url","lang":"en"}` → JSON-RPC 错误 `-32602` `MCP error -32602: Invalid YouTube video ID: not a url`；未知工具 → `-32601` `MCP error -32601: Unknown tool: nope`；stderr 输出 logger 堆栈 |
| 文件系统 | 探针期间 cwd 与 `HOME` 均未写文件 |

**备注。**
- 不发布任何 HTTP/SSE 传输，因此没有监听地址、鉴权、Host/Origin 校验或 CORS 可审，没有需要上报上游的问题。
- **静态源码观察（未实际触发）：** 0.1.1 的成功分支返回 `{ toolResult: { content: [{type:"text", text, metadata:{...}}], isError:false } }`（L137-151）——把 `CallToolResult` 多包了一层 `toolResult` 键而不是放在顶层，内容项里还带了非规范的 `metadata` 字段。探针没有调用 YouTube，因此该路径未经执行验证。上游 `main` 的 `src/index.ts`（476 行，package.json 已 0.1.2）返回的是顶层 `content`，看起来在该版本之后已改。
- **npm 落后仓库：** npm 最新是 2024-11-29 的 0.1.1，而仓库 `main`（2026-12-17 推送）是 0.1.2，依赖 `@modelcontextprotocol/sdk ^1.32.2` + `twelvelabs-js`，2 个工具（`get_transcript`、`analyze_video`），并且仍是纯 stdio（`src/index.ts:445` 的 `StdioServerTransport`，整棵树无 HTTP/SSE 传输）。本次审计对象是今天 `npx` 装到的 0.1.1。
- 工具 schema 把 `lang` 标为必填，但处理函数默认 "en"——纯外观问题，不构成 finding。
- Clean (probed) 是 mcpsmelt 口径：`probes.py` 没有检查项触发；不代表安全认证。

**证据。** `findings/youtube-transcript.transport.txt`；tarball 解包在 `/tmp/c285/yt/package`，安装在 `/tmp/c285/yt/inst`；探针脚本 `/home/user/Doubao/chats/38461482884207106/tmp/c285_probe.py`，输出 `/tmp/c285/yt/probe_out.txt`。