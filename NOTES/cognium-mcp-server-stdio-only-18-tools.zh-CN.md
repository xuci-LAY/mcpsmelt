# `@cognium/mcp-server` 1.2.2：纯 stdio 二进制、18 个静态分析工具、路径根 fail-closed、0 个监听端口（5,145/周）

**结论。** `@cognium/mcp-server` 1.2.2（npm；MIT；2026-12-21 至 12-27 一周 **5,145 次下载**，2026-12-29 查询；仓库 `cogniumhq/cognium-mcp`，monorepo 子目录 `packages/mcp-server`，1 star，最后推送 2026-12-28，17 个 open issue，有 SECURITY.md 要求走私密漏洞报告）是 Cognium 静态分析引擎的 MCP server：基于 tree-sitter（`circle-ir`）、带污点追踪的确定性 SAST 工具。它发布的二进制（`cognium-mcp-server`）通过 `@modelcontextprotocol/server/stdio` 的 `serveStdio` 只走 stdio——没有 HTTP/SSE，没有端口/主机/传输参数。实测运行期间未开任何监听端口，`initialize` 返回 `2025-06-18`，列出 18 个工具且描述均非空，未知工具返回 `-32602`，未配置允许根时所有路径都被拒绝（配置后越界路径仍被拒绝）。Clean (probed)。

**实测（2026-12-29，vm linux，node v22.24.0，代理已 unset，`HOME=/tmp/c286/home`，cwd `/tmp/c286/wd`）。**

| 检查 | 观察 |
|---|---|
| 包 | 解包 160 个文件 / 834,805 B；2026-12-27T19:18:18Z 发布（首个 0.1.0 为 2026-09-01，共 50 个版本）；bin `cognium-mcp-server` 与 `mcp-server-cognium-dev` → `dist/bin.js`；engines node >=20.19.0；依赖 `zod ^4.6.7`、`yaml ^2.9.1`、`circle-ir 4.32.0`、`@cognium/code-facts 0.1.1`、`@modelcontextprotocol/core ^2.3.1`、`@modelcontextprotocol/server ^2.6.0` |
| 静态传输（`dist/bin.js` 68 行） | 整个 bin 就是 `import { serveStdio } from '@modelcontextprotocol/server/stdio'` 加 `serveStdio(() => buildServer({...}))`；无 `.listen(`、无 `0.0.0.0`、无 `--transport`/`--port`、无 `express`/`hono`/`fastify`、无 `cors`/`allowedOrigins`、无 argv 解析；`dist/index.js`（26 行）是无副作用的库入口；`dist/server.js`（272 行）另导出 `createHandler()`（web 标准 `Request` → `Response` 处理器）与 `createServer()`，供*宿主*自行挂到 HTTP 传输——二进制没有接线 |
| 静态网络 | 对 `dist/**/*.js` grep：无 `fetch(`、无 `http.request`/`net.connect`、无 WebSocket 调用点（唯一的 `fetch` 字面量是描述库处理器的注释）；`COGNIUM_ENDPOINT` 只用于启动时打印 "endpoint configured" |
| 安装（`npm install` tarball，`--legacy-peer-deps`） | 正常；存在 `node_modules/.bin/cognium-mcp-server`；装了 `@modelcontextprotocol/{core,server}` |
| 运行中 `ss -ltnpH` | 两次探针均为基线 19 → 19：进程未开任何监听 |
| `initialize`（stdio，换行分隔 JSON-RPC） | `protocolVersion` `2025-06-18`；`serverInfo` `@cognium/mcp-server` `1.2.2`；capabilities 含 `tools.listChanged`、`resources.listChanged`、`experimental["cognium/modules"] = {circleIr:"4.32.0", loaded:[], refused:[]}` |
| `tools/list` | **18** 个工具，0 个空描述：`scan`、`explain_finding`、`taint_paths`、`list_entry_points`、`check_sanitizer`、`describe_sink`、`describe_source`、`attack_surface_summary`、`list_reachable_sinks`、`find_similar`、`find_callers`、`find_callees`、`dependency_calls`、`find_dead_code`、`removal_reach`、`diff_stable_ids`、`analyze_dependencies`、`refresh` |
| `tools/call` 未知工具 | JSON-RPC 错误 `-32602` `Tool definitely_not_a_tool not found` |
| 路径约束：未配置根 | `scan path="/etc"` 与 `path="/tmp/c286/wd"` → `isError: true`，`Error: \`path\` is not allowed: no allowed roots — the client sent no MCP roots and none are configured. Set COGNIUM_MCP_ALLOWED_ROOTS ...`（cwd 永远不是根） |
| 路径约束：`COGNIUM_MCP_ALLOWED_ROOTS=/tmp/c286/wd` | `scan path="/etc"` → `isError: true`，`Error: \`path\` is outside the allowed roots: /etc...`；`scan path="/tmp/c286/wd"` → 正常结果（`fileCount 0`、`analysisMs 11`、`provenance "deterministic"`，带 `structuredContent`） |
| 文件系统 / stderr | cwd 与 `HOME` 均未写文件；stderr 有 2 行启动信息（版本 + 约束状态）；退出码 0 |

**备注。**
- 二进制不发布任何 HTTP/SSE 传输，因此没有监听地址、入站鉴权、Host/Origin 校验或 CORS 可审；没有需要上报上游的问题（且仓库的 SECURITY.md 要求走私密报告，本就无可报）。
- 值得肯定的安全默认值：除非客户端发送 MCP roots 或设置了 `COGNIUM_MCP_ALLOWED_ROOTS`，否则所有路径都被拒绝，工作目录从不隐式成为根；两者都有时，客户端 roots 只收窄配置的根。
- **库 API（只读源码，未实际运行）：** `createHandler()` 返回 web 标准 `Request` → `Response` 处理器，`createServer()` 允许宿主自接传输；走 HTTP 时同时服务 2025 年代（无状态，`initialize`）与 2026-07-28 修订版。宿主自行挂 HTTP 时，鉴权、Host/Origin 校验与 CORS 由宿主负责；mcpsmelt 只审计发布的二进制。
- 在空目录上工具调用可正常返回，但引擎是真实分析器；探针没有对复杂代码库跑分析（超出传输面审计范围）。
- Clean (probed) 是 mcpsmelt 口径：`probes.py` 没有检查项触发；不代表安全认证。

**证据。** `findings/cognium-mcp-server.transport.txt`；tarball 解包在 `/tmp/c286/package`，安装在 `/tmp/c286/inst`；探针脚本 `/home/user/Doubao/chats/38461482884207106/tmp/c286_probe.py` 与 `tmp/c286_probe_roots.py`，输出 `/tmp/c286/probe_out.txt` 与 `/tmp/c286/probe_out_roots.txt`。