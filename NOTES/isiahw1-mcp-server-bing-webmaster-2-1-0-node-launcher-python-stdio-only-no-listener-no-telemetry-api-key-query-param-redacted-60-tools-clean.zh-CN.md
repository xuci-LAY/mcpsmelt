# @isiahw1/mcp-server-bing-webmaster 2.1.0 — clean（probed）

- 包：`@isiahw1/mcp-server-bing-webmaster` 2.1.0 —— “MCP server for Bing Webmaster Tools integration”；MIT；npm bin `mcp-server-bing-webmaster` → `run.js`；npm 依赖 `{}`（JS 只是启动壳）；engines node ≥16、npm ≥7；Python 依赖 `mcp[cli]>=2,<3`、`httpx>=0.28.0,<1`、`python-dotenv>=1.0.0`，Python ≥3.10。
- 仓库：github.com/isiahw1/mcp-server-bing-webmaster —— 公开、35 star、`has_issues` true、默认 `main`、MIT、有 `SECURITY.md`（邮箱 `github@isiahwheeler.com`；支持版本表只写到 1.0.x）、开启 private vulnerability reporting、1 个 open 项为 PR #8；最后推送 2026-12-23T15:24:44Z。
- 版本数据：latest 2.1.0 发布于 2026-12-23T15:28:10Z；自 2025-07-06 起 5 个版本；16 个文件、解包 82,431 B；tarball 21,848 B，sha256 `28ae56cf…`，shasum `1563ef38…` = `dist.shasum`；周下载 2026-12-25..31 = **511**（121/138/72/61/43/42/34）。
- 形态：Node 启动壳（`run.js`，4,966 B）继承 stdio 拉起 Python 服务端（`mcp_server_bwt/main.py`，1,399 行），stdout 只走 MCP 协议。优先本地 `.venv`，其次 `uv run --no-project --quiet --python >=3.10,<3.14 --with <pyproject 依赖> python -m mcp_server_bwt`，否则系统 Python ≥3.10 + `~/.cache/mcp-server-bing-webmaster/<hash>/` 缓存 venv。
- **传输面：只有 stdio。** `main.py` 创建 `MCPServer(...)` 后只调 `mcp.run(transport="stdio")`。静态：`listen(` 0、`uvicorn` 0、`0.0.0.0` 0、`127.0.0.1` 0、`streamable` 0、`sse` 0、`CORS` 0、`Origin` 0 —— 完全没有入站 socket。
- **鉴权与密钥：** `BING_WEBMASTER_API_KEY` 只在导入时用 `os.getenv` 读一次（唯一读取的环境变量）；缺失时 `app()` 抛 `ValueError` 直接 exit 1，不提供服务。key 仅以 `apikey` 查询参数发往 `https://ssl.bing.com/webmaster/api.svc/json/*`，且在调用方参数之后写入、不可覆盖。`httpx`/`httpcore` 日志级别压到 WARNING（httpx INFO 会打完整 URL）。`_redact()` 会把原始 key、URL 编码 key 和 `apikey=…` 从异常文本与非 200 响应体（截断 1,000 字符）里抹掉后才抛 `BingAPIError(ToolError)`。
- **外发：** 只有 `ssl.bing.com`（httpx，超时 5/30/10/5 秒，连接池 10）。无 requests、无 subprocess、无 eval/exec、无 `print(`。
- **遥测：** 无 —— `posthog` 0、`sentry` 0、`telemetry` 0、`DO_NOT_TRACK` 0（`analytics` 只出现在工具描述文本）。
- **实测 stdio**（`tmp/c454/probe_bing.py`、`tmp/c454/probe_call.out`；node v22.24.0 + uv；`HOME=tmp/c454/fakehome`）：
  - 无 key → exit 1，stdout 0 行，stderr `ValueError: BING_WEBMASTER_API_KEY environment variable is required`；
  - 假 key → `initialize` 返回 `mcp-server-bing-webmaster` 2.1.0、协议 2025-06-18、capabilities prompts/resources/tools、instructions 66 字符；`tools/list` 返回 **60 个工具**（`get_sites`、`add_site`、`verify_site`、`remove_site`、`get_query_stats`、`get_page_stats` 等）；
  - `tools/call get_sites`（假 key）→ `isError: true`，`Error executing tool get_sites: API error 400 from GetUserSites: {"ErrorCode":3,"Message":"ERROR!!! InvalidApiKey"}`（Bing 实测应答，未泄露任何东西）；未知工具 → `isError: true` `Unknown tool: no_such_tool`；假 key 未出现在 stdout 或 stderr；stderr 仅 3 行（启动 INFO + 一条 ERROR + 一条 SDK INFO）；假 home 目录为空。
- 观察项（不算 finding）：`.env.example` 写有可选 `LOG_LEVEL` 但代码从未读取；2.1.0 的 `SECURITY.md` 支持版本表仍只写 1.0.x；60 个工具全部没有 MCP annotation（无 readOnlyHint/destructiveHint），其中包含改配置的写工具；首次 `npx` 运行会经 uv/pip 联网装 Python 依赖且不提示（包内不带 `.venv`）。
- 未实测：真实 API key 正常路径与写工具、缓存 venv 分支（本机有 uv）、Windows/macOS、Dockerfile。
- 判定：**clean（probed）**，未提 issue。证据：`findings/isiahw1__mcp-server-bing-webmaster.transport.txt`。
