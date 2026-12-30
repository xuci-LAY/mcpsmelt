# `accurlex-mcp-server` 0.5.0：面向托管远程 Streamable HTTP 端点的配置生成器 CLI——不是本地 MCP server，0 socket、0 网络请求——clean

**结论。** `accurlex-mcp-server` 0.5.0（MIT，9 个文件、解包 19,353 B，bin `accurlex-mcp-server` → `src/index.js`，42/周）名字叫 `mcp-server`，但发布的包**只是一个配置生成器**：打印一段指向托管端点 `https://accurlex.com/mcp/stream`、带 `Authorization: Bearer <key>` 的 `mcpServers` JSON（或 Codex 的 TOML），或从自带的 `schemas/tools.json` 列出 5 个工具名。它不讲 stdio MCP 协议，也不开任何 socket。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，代理已清）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c367_npm.json`、`tmp/c367/package/`） | 9 个文件：`src/index.js`（109 行）、`schemas/tools.json`、`docs/client-configs.md`、`examples/{curl.sh,example.mjs,example.py}`、`README.md`（133 行）、`LICENSE`、`package.json`；解包 19,353 B；shasum `dbc142e7…`，tarball sha256 `8443bcd7…`；MIT；维护者 `mrpunchleonardo`；8 个版本 `0.1.0`（2026-03-12T09:03:46Z）… `0.5.0`（2026-08-05T17:49:04Z）；仓库 `MrPunchLeonardo/accurlex-mcp-server` 公开、未归档、`has_issues = true`、无 SECURITY.md（404）；**0 依赖**；api.npmjs.org 2026-12-23..29 = **42/周**（2/7/2/0/17/3/11） |
| B | 通读源码（`src/index.js` 109 行） | 只用到 `fs`、`path`、`../package.json`、`../schemas/tools.json`；`http`/`https`/`net`/`fetch` 命中 0，`.listen(`/`createServer` 命中 0；只解析 argv（`--key/-k`、`--url/-u`、`--format/-f`、`--list-tools`、`--version/-v`、`--help/-h`）；`printJson` 用 `JSON.stringify`；`printToml` 用字符串拼接；`main()` 跑一次即退出 |
| C | 不带参数运行（`probe_out_default.txt`） | 打印 `{"mcpServers":{"accurlex":{"type":"http","url":"https://accurlex.com/mcp/stream","headers":{"Authorization":"Bearer ak_live_YOUR_API_KEY"}}}}`，exit 0 |
| D | `--key ak_live_TESTKEY123` / `--format toml --key …` / `--list-tools` / `--version`（`probe_out_*.txt`） | JSON 与 TOML 片段带上给定 key；`--list-tools` 列出 **5 个工具**（`accurlex_legal_qa`、`accurlex_law_search`、`accurlex_contract_review`、`accurlex_document_draft`、`accurlex_account_usage`）及必填字段；`--version` → `0.5.0` |
| E | 边界输入 | `--key` 不带值 → 占位 key；`--format xml` 回退为 JSON；`--key 'a"b'` → JSON 被 `JSON.stringify` 正确转义；**TOML 输出是未转义的字符串拼接**——含 `"` 或换行的 key（或含 `"` 的 `--url`）会原样写入，可跳出字符串 / 向打印的片段注入额外 TOML 行 |
| F | stdio MCP 检查 | 向 bin 管道送入 `initialize` JSON-RPC 行，返回的仍是同一段配置片段——该包**不是** stdio MCP server |
| G | 监听面（运行期间 `ss -ltnpH` → `tmp/c367/ss_during.txt`） | 19 行 = VM 基线；该包 **0 socket**（进程立即退出） |
| H | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`） | `tmp/c367/netspy.log` **未生成 → 0 次出站请求**；stderr 0 B |

**来源。**

- `src/index.js` `DEFAULT_URL = 'https://accurlex.com/mcp/stream'`、`PLACEHOLDER_KEY = 'ak_live_YOUR_API_KEY'`；`printJson` / `printToml` 生成片段；`printTools` 读 `schemas/tools.json`（5 个工具：`accurlex_legal_qa{question}`、`accurlex_law_search{prompt}`、`accurlex_contract_review{contract_text,standpoint}`、`accurlex_document_draft{document_type,facts}`、`accurlex_account_usage{}`）。
- 真正的 MCP 面是**远程**端点（Streamable HTTP，无状态，每个 POST 一条 JSON-RPC 消息，bearer key）；包里附带 curl/JS/Python 调用示例和客户端配置文档。
- `printToml` 第 79-85 行：`'  url = "' + args.url + '"'` 与 `'Bearer ' + key + '"'` 均无转义；`parseArgs` 静默忽略未知参数，空值回退默认值。

**备注。**

- (1) clean，不是 finding：该包不监听任何端口、不发起任何网络请求——没有 HTTP 传输面，不会发送令牌，无遥测。远程端点的监听与鉴权是厂商托管服务（服务端），不是该包在本地暴露的东西，且文档写明用 bearer 鉴权。
- (2) 观察项：(a) `mcp-server` 这个名字是误称——它是配置打印器，按名字盘点「MCP server」时值得注意；(b) TOML 片段用裸字符串拼接，含 `"` 或换行的 key/URL 会产出格式错误或被注入 TOML 行的配置（需攻击者控制用户自己的 key 或 `--url` 参数——仅自伤，输出到 stdout，不落盘）；(c) `--key` 写在命令行会进 shell 历史 / `ps`（CLI 参数通病，README 也建议把 key 放客户端密钥库）；(d) 包里的 `examples/example.mjs` 与 `example.py` 会发外呼，但仅在手动运行时、且只发往 `ENDPOINT`（默认 `https://accurlex.com/mcp/stream`）。
- (3) 未上报：clean，无内容可报（仓库 `MrPunchLeonardo/accurlex-mcp-server` 公开、开 issue、无 SECURITY.md）。
- (4) 未测：托管端点 `https://accurlex.com/mcp/stream` 本身（无 API key；属服务端，超出本地包范围）；`examples/*` 只读未运行。

**判定：clean (probed)。** 名为 `mcp-server` 的配置生成器 CLI：0 个监听 socket、0 次出站请求，从自带 JSON 列出 5 个工具 schema；TOML 打印器不转义用户提供的 key/url（仅观察项）。

**证据。** `findings/accurlex-mcp-server.cli.txt`；运行输出 `tmp/c367/probe_out_default.txt`、`tmp/c367/probe_out_toml.txt`、`tmp/c367/probe_out_tools.txt`；`tmp/c367/ss_during.txt`（无 `netspy.log` → 0 请求）；registry `tmp/c367_npm.json`、`tmp/c367_dl.json`；仓库元数据 `tmp/c367_accurlex-mcp-server.json`；源码快照 `tmp/c367/package/`。不在 `transport_surface.py` 中（无 socket）。
