# databricks-mcp-server 0.0.10 — 纯 stdio 的 Databricks Go MCP 服务，list_tables 负数 max_results 触发 panic 崩掉整个进程（finding，low）

**判定：** finding (low) — 在 Linux x86-64 上用 npm 发布的启动包 `databricks-mcp-server@0.0.10` 与其平台二进制包 `databricks-mcp-server-linux-amd64@0.0.10`（ELF 64 位、静态链接 Go）实测，经 stdio 原始 JSON-RPC 对本地 mock 的 Databricks Unity Catalog / SQL REST API 驱动（`DATABRICKS_HOST=http://127.0.0.1:<端口>`、`DATABRICKS_TOKEN=dapi-fake-0123`）。

## 是什么

- npm `databricks-mcp-server` 0.0.10：Databricks 的 MCP 服务。MIT；CommonJS 启动器 `bin/index.js`（1,078 B），按平台从 optionalDependencies 解析二进制后 `execFileSync(binary, argv, {stdio:'inherit'})`（不走 shell）。
- 6 个平台可选包全部锁定 0.0.10（darwin/linux/windows × amd64/arm64），无普通 dependencies。
- npm 共 7 个版本（0.0.4 … 0.0.10），0.0.10 发布于 2025-05-06T16:47:50.090Z。包内 4 个文件、解包 6,584 B（`bin/index.js`、`README.md` 3,411 B、`package.json`、`LICENSE`）；tarball 2,826 B，sha256 `7321964ab4d8…`，sha1 `d3af85fbd02056219abd1ad4a2501cc87b46bd4e` = shasum。
- linux-amd64 二进制包 0.0.10：tarball 5,210,535 B，解包 5,209,797 B（二进制 5,209,792 B + package.json 205 B）；sha1 `bd83902b471eaa984b179b116d35d14876a214b7` = shasum，sha256 `8568e40bb19754499611584a27c9804664023320b28302026061e08a164f4706`；`os: ["linux"]`、`cpu: ["x64"]`，无 license 字段。
- 周下载 2026-12-25..31：启动包 **492**（20/15/48/61/104/57/187）；linux-amd64 二进制包 446。
- 仓库 `characat0/databricks-mcp-server`：公开、MIT、4 star、1 fork、`main`、has_issues true、未归档、创建 2025-04-19T21:45:07Z、最后推送 2025-08-12T22:40:08Z；tag `v0.0.1`…`v0.0.10`，`v0.0.10` release（2025-05-06T16:45:52Z）附 darwin/linux/windows 二进制。23 个 tree 项：Go 源码（`main.go`、`tools/*.go`、`go.mod`、`go.sum`、`version.go`）、`Dockerfile`、`smithery.yaml`、`npm/`、发布 workflow。无根 `SECURITY.md`（404）、无 `.github/SECURITY.md`（404）、GitHub 私密漏洞报告 **关闭**；API `issues?state=all` 返回 0 条（编号到 #3，本报告后）。
- `main` 比发布版新：`main` 锁 `mcp-go v0.37.0` 与 `databricks-sdk-go v0.79.0`，tag `v0.0.10` 是 `mcp-go v0.22.0` 与 `sdk v0.63.0`（panic 栈里是 `mcp-go@v0.22.0`，与 tag 一致）；出问题的切片语句两处完全相同。

## 传输面

- **纯 stdio。** `main.go` 只调 `server.ServeStdio(s, server.WithErrorLogger(logger))`，没有 HTTP/SSE/WS 模式、无监听、无端口、无 `--transport` 参数；`smithery.yaml` 写 `type: stdio`；`Dockerfile` 最终 `ENTRYPOINT ["/app/databricks-mcp-server"]`，无 `EXPOSE`。
- **鉴权：** `databricks-sdk-go` 默认统一认证链。用 `DATABRICKS_HOST` + `DATABRICKS_TOKEN` 实测，所有出站请求都带 `Authorization: Bearer dapi-fake-0123` 且只发往配置的主机。完全不给凭据时服务仍能完成 `initialize` 与 `tools/list`（客户端懒初始化），调用工具则按每次调用 fail-closed：`isError: true`、`default auth: cannot configure default credentials…`。
- **日志 / stdout 纪律：** 正常帧全为 JSON——原始运行 `initialize` + `tools/list` + 8 次工具调用 → stdout 9/9 行 JSON，stderr 0 字节。但 `main.go` 用 `log.New(os.Stdout, "INFO: ", log.LstdFlags)` 传给 `WithErrorLogger`，错误日志器指向 **stdout**；在 mcp-go v0.22.0 里它只在读输入报错或写响应失败时打印（解析错误已用 JSON-RPC `-32700` 帧回应、不打日志），本次正常运行从未触发——列为观察项，不是 finding 本体。
- **实测出站请求**（mock）：`GET /api/2.1/unity-catalog/catalogs`；`/schemas?catalog_name=…`；`/tables?catalog_name=…&schema_name=…&max_results=…&omit_properties=true`；`/tables/<full_name>`；`GET /api/2.0/sql/warehouses`；`POST /api/2.0/sql/statements/`（body `{row_limit, statement, wait_timeout:"5s", warehouse_id}`）。`full_name` 由 SDK 直接拼进 URL 路径。无其他主机、无写盘、无子进程。
- **工具层无请求超时：** 把 `DATABRICKS_HOST` 指向关闭端口时，`list_catalogs` 约 9 秒内无响应（SDK 对连接拒绝重试），探针只能杀掉进程。

## 工具与实测

- 6 个工具，全部带 `annotations: {"destructiveHint": true, "openWorldHint": true}`（mcp-go `NewTool` 默认值），无 `title`：`list_catalogs`、`list_schemas`（catalog）、`list_tables`（catalog、schema、table_name_pattern 默认 `.*`、omit_properties 默认 true、omit_columns 默认 false、max_results 默认 10）、`get_table`（full_name）、`execute_sql`（statement、execution_timeout_seconds 默认 60、max_rows 默认 100、warehouse_id）、`list_warehouses`。`serverInfo {"name":"Databricks MCP Server","version":"0.0.10"}`，对 `2025-06-18` 请求回应协议 `2024-11-05`；capabilities `{"logging":{},"tools":{}}`。
- mock 上正常路径：`list_catalogs` → `[{"catalog_type":"MANAGED_CATALOG","name":"main"}]`；`list_schemas` → `[{"catalog_name":"main","name":"default"}]`；`list_tables`（正则 `^t1$`）→ `{"tables":[…t1…],"total_count":1,"truncated":false}`；`get_table` 返回表对象；`list_warehouses` → `[{"id":"wh1","name":"wh","state":"RUNNING"}]`；`execute_sql` → `{"columns":[{"name":"a","type_text":"INT"}],"rows":[["1"]]}`。
- 正常兜住的错误：未知工具 `no_such_tool` → JSON-RPC `-32602` `tool 'no_such_tool' not found`；非法正则 `table_name_pattern "["` → `isError: true` `error parsing regexp: missing closing ]`；mock 回 401 → `isError: true` `Error executing tool: Invalid access token`（execute_sql 包一层 `error executing SQL statement:`），stdout 仍 3/3 JSON、stderr 0 字节；非法 JSON 行 → `{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}`。
- **缺陷本体：** `tools/call list_tables {"catalog":"main","schema":"default","max_results":-3}` → 先发出 `GET /api/2.1/unity-catalog/tables?...&max_results=-2...`（`maxResults + 1`），随后进程死亡：

  ```
  panic: runtime error: slice bounds out of range [:-3]
  databricks-mcp-server/tools.ListTables(...)  tools/list_tables.go:60
  main.main.ExecuteTool.func30(...)            tools/common.go:39
  main.main.WithWorkspaceClientHandler.func31(...) tools/common.go:59
  github.com/mark3labs/mcp-go/server.(*MCPServer).handleToolCall(...) mcp-go@v0.22.0/server/server.go:878
  ```

  退出码 2，该请求没有 JSON-RPC 响应，整个 stdio 会话结束。源码（tag `v0.0.10` 与 `main` 相同）：`if len(tables) > maxResults { tables = tables[:maxResults] }`，负数经 `GetInt` 原样进入切片表达式即 panic。复现两次（单调用与 9 调用两次运行，同一行同一 panic）。
- 同版本对照：`max_results: 0` → `{"tables":[],"total_count":0,"truncated":true}`（源码注释说 "0 for all" 实际返回空，观察项）；`1.5` 当 1；字符串 `"5"` 忽略用默认 10；`999999999` 原样发上游 `max_results=1000000000`，不崩。`execute_sql max_rows: -5` 原样发 `row_limit:-5` 不崩；`execution_timeout_seconds: -10` + `max_rows: 0` → body 省略 row_limit，不崩。

## 判定与观察项

- **finding（low）：** 一次 `tools/call list_tables` 传入负数 `max_results` 即 Go panic 并终止整个 MCP 服务（可用性/健壮性；需调用方传入负数）。无鉴权、数据或传输面暴露：纯 stdio，token 只发往配置的 `DATABRICKS_HOST`。
- 观察项：6 个工具（含只读的 list 类）全部 `destructiveHint: true` / `openWorldHint: true`（库默认）且无 title；无凭据也能启动，按调用 fail-closed；`WithErrorLogger` 接在 stdout（正常不触发）；`max_results: 0` 与注释里的“0 表示全部”不符；README 工具文档写 `filter_pattern`/`timeout_seconds`/`row_limit`，真实 schema 是 `table_name_pattern`/`execution_timeout_seconds`/`max_rows`，且未列 `get_table`/`omit_*`（文档漂移，不算 finding）；二进制子包无 license 字段；仓库 `main` 的 mcp-go/sdk 比 0.0.10 二进制新。
- 上报：无 `SECURITY.md`、PVR 关闭 → 公开 issue：https://github.com/characat0/databricks-mcp-server/issues/3 （open，匿名 HTML 200），正文表示可按需提 PR。

## 方法备注

- 元数据来自 `registry.npmjs.org`（`tmp/c486/meta/`），tarball `tmp/c486/tz.tgz`（2,826 B）与 `tmp/c486/bin.tgz`（5,210,535 B），解包到 `tmp/c486/x/package` 与 `tmp/c486/binx/dbx`。
- 探针 `tmp/c486/proj/probe3.py`（`env -i` 等价环境起二进制、逐条写 JSON-RPC、记录 stdout/stderr 并逐调用检测进程死亡）、调用表 `proj/calls_*.json`、mock `tmp/c486/mock/mockdb.py`（把方法、路径、Authorization、Content-Type、body 记到 `mock/http_*.jsonl`）；输出 `probe_*.stdout/.stderr`。
- 上游源码抓取到 `tmp/c486/gh/`（`main.go`、`tools_*.go`、`v010_*.go`、`Dockerfile`、`smithery.yaml`、`repo.json`、`pvr.json`、`sec_*.json`、`tree.json`、`issues.json`、`tags.json`、`releases.json`、`mcpgo_stdio.go` v0.37.0）。
