# `@deepseek-ai/dsh-mcp-resources` 0.4.0-rc.2（DeepSeek Harness 插件：按作用域隔离的 MCP 资源提供者 + 三个共享模型工具）— clean (probed)

**结论。** `@deepseek-ai/dsh-mcp-resources` 0.4.0-rc.2（npm；MIT；仓库 `deepseek-ai/deepseek-harness`；2026-09-15T03:09:10.859Z 起 42 个版本，0.4.0-rc.2 发布于 2026-12-29T11:27:52.466Z；26 个文件，解包 49,989 B）是 DeepSeek Harness 的 Cordis 插件。它注册一个 MCP 资源服务（`mcpResources`），并在调用方 agent 作用域内有提供者时注册三个共享模型工具（`list_mcp_resources`、`list_mcp_resource_templates`、`read_mcp_resource`）。它自身不开任何监听、也不发任何网络请求；每次调用都转发给连接方持有的 `McpResourceProvider`。传输面判定 clean。

**我们做了什么（2026-12-31，VM linux x86_64，node v22.24.0，npm 10.9.9，隔离 HOME，取消代理；包解到 `tmp/c402/src/package/`；探针工程 `tmp/c402/proj/` 从本地 tarball 安装，另装 `@deepseek-ai/cordis` 4.3.0 与 `@deepseek-ai/{dsh-llm,dsh-scope,dsh-tools,dsh-system-prompt}` 0.4.0-rc.2；`--omit=dev --ignore-scripts`；`node_modules` 14 MB；探针在裸 Cordis `Context` 与假 `tools` 注册表上进程内驱动插件；全程不开端口，ss 前后都是 19）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c402/npm.json`、`dl.json`） | 最新 0.4.0-rc.2（2026-12-29T11:27:52.466Z）；从 0.1.6-alpha.1（2026-09-15T03:09:10.859Z）到 0.4.1-alpha.1（2026-12-29T13:01:25.156Z）共 42 个版本；26 个文件，解包 49,989 B；tarball 16,978 B，shasum `c323aa49…`，tarball sha256 `39d290f9…`；MIT；`"type": "module"`；main `lib/index.js`；无 bin；导出 `.`、`./src/*`、`./package.json`、`./locale/*.json`；依赖 `@deepseek-ai/dsh-util-values 0.4.0-rc.2`；peer `@deepseek-ai/cordis ~4.3.0`、`dsh-llm`、`dsh-scope`、`dsh-tools`、`dsh-system-prompt` 0.4.0-rc.2（system-prompt 可选）；无 engines 字段；周下载 2026-12-23..29 = 681,969（98086 / 100233 / 83852 / 102031 / 102536 / 104524 / 90707），2026-12-30 = 96,128 |
| B | 仓库与政策（`tmp/c402/gh_repo.json`） | `deepseek-ai/deepseek-harness` 公开、未归档、303,239 星、38,233 fork、0 个 open issue、`has_issues: false`、MIT、最后推送 2026-12-29T13:05:22Z。上游关闭了 issue，即便有问题也无处提交 |
| C | 静态（`lib/index.js` 185 行 6,409 B；`src/index.ts` 132 行、`src/tools.ts` 68 行、`src/render.ts` 24 行；README.md 与 README.zh.md 各 134 行；8 个 locale JSON） | `.listen(` 0；`createServer` 0；`Access-Control` 0；`fetch(` 0；`EventSource` 0；`WebSocket` 0；`XMLHttpRequest` 0；`eval(` 0；`new Function` 0；`child_process` 0；`http://` 0；`https://` 0；`Authorization` 0；`Bearer` 0；`process.env` 0；`0.0.0.0` 0；`127.0.0.1` 0；`localhost` 0；`cors` 0；`stdio` 0；`spawn` 0。导出只有 `McpResourceRuntime`（及 default） |
| D | 实测，注册与生命周期（`probe.mjs`、`probe_out.txt` 18 行，stderr 0 B） | 裸 `Context` + 假 `tools` 注册表：没有提供者时 0 个工具；`svc.register("demo", provider)` 恰好注册 `list_mcp_resources`、`list_mcp_resource_templates`、`read_mcp_resource`；释放唯一的注册后三个工具全部移除（0 个工具） |
| E | 实测，三个工具对 mock provider（`probe.mjs`，另见 `probe2.mjs`、`probe2_out.txt` 8 行，stderr 0 B） | `list_mcp_resources {server}` -> `{"resources":[...]}`；缺 `{server}` -> `ToolArgsError` 码 `INVALID_ARGS` `missing required property "server"`；未知 server -> `ToolArgsError` `INVALID_ARGS` `server: MCP resource server "nope" is unavailable in this agent's scope` 且**不调用 provider**；`list_mcp_resource_templates` -> `{"resourceTemplates":[]}`；`read_mcp_resource {server, uri}` -> provider 收到 `{"method":"resources/read","uri":"mem://blob"}`；provider 抛错原样传播为普通 `Error`（`provider exploded`）；缺 `uri` -> `ToolArgsError` `INVALID_ARGS`；`list_mcp_resources` 带 `cursor` 时原样转发 `{method:"resources/list",cursor}` |
| F | 实测，渲染器与并发标记（`probe3.mjs`、`probe3_out.txt` 5 行，stderr 0 B） | `output.render({server:"demo", uri}, value)` 返回一个 `text` 块，以 `MCP server: demo\n` 开头后接 JSON；1,000 字符的 base64 `blob` 被替换为 `[binary resource: 1000 base64 characters; available to programmatic callers]`（渲染文本中无原始 base64 串），而原始值仍保留 1,000 字符的 blob 供程序调用方使用；`isConcurrencySafe(合法参数)` true，缺参数时 false |

**出处。**

- `src/index.ts`（编译为 185 行的 `lib/index.js`）：`class McpResourceRuntime extends Service`（服务名 `mcpResources`，`static inject = ['tools']`）持有 `ScopedLayers`，每层是一个装 `NamedEntries<McpResourceProvider>` 的 `ResourceLayer`。`register(server, provider)` 把提供者绑进当前作用域，层的第一个提供者出现时调用 `registerTools(scope)`。`request(server, request, exec)` 先从 `this.layers.merge(exec.agent, …)` 解析提供者再转发，server 在该 agent 作用域内不可见时抛 `ToolArgsError`（`src/index.ts` L125-129）。另有 `ctx.inject(['systemPrompt'], …)` 注册 `mcp-resource-servers` 提示段，列出可见 server 名（为空时返回空串）。
- `src/tools.ts`：三个 `defineTool` 注册——`list_mcp_resources`（`resources/list`，可选 `cursor`）、`list_mcp_resource_templates`（`resources/templates/list`，可选 `cursor`）、`read_mcp_resource`（`resources/read`，必填 `uri`）——都声明 `isConcurrencySafe: () => true`。`listParameters` 必填 `server`。`defineTool` 会把并发标记包成先校验参数的形式（探针 F）。
- `src/render.ts`：`renderResourceResult(server, value)` 带 replacer 做 JSON.stringify，把字符串 `blob` 替换成长度描述，并加 `MCP server: <server>` 前缀。
- README.md：「This package has no configuration fields」；连接方（MCP client 插件）负责传输、取消、超时与恢复；client 条目存活期间共享工具保持不变。已知限制：不支持资源订阅、二进制资源不投影为图片/音频、不跨 server 聚合、不支持的读取直接失败、`tools.restrict()` 不遮蔽自身作用域的资源工具。
- 证据：`tmp/c402/npm.json`、`tmp/c402/dl.json`、`tmp/c402/gh_repo.json`、`tmp/c402/npm_install.log`、`tmp/c402/proj/probe.mjs` / `probe_out.txt`、`probe2.mjs` / `probe2_out.txt`、`probe3.mjs` / `probe3_out.txt`。

**说明。**

- (1) clean（已实测）：这是一个插件/服务类库。静态扫描无监听、无 `http://`/`https://`、无 `fetch`、不读环境变量；唯一能触网的路径是注入的 `McpResourceProvider.request`，由持有连接的 MCP client 包实现。三个工具全部只读、必须显式给 `server`，在派发前按调用方 agent 作用域解析（E），并用剥离 base64 负载的文本投影渲染结果（F）。
- (2) 观察项，均非 finding：(a) 未注册或不在作用域内的 server 以 `ToolArgsError`/`INVALID_ARGS` 失败（不是协议错误）——README 有说明；(b) provider 的错误原样传播（普通 `Error`）；(c) 渲染器会替换任意名为 `blob` 的键（不论嵌套层级），其余内容原样进文本；(d) `deepseek-ai/deepseek-harness` 关闭了 issue（`has_issues: false`，0 个 open issue），即便有非安全类观察也无处提交；(e) README 交叉引用了本 tarball 里没有的 `../mcp-client/README.md` 等仓库文档。
- (3) 未开 issue：判定 clean；上游仓库关闭了 issue；另外其他仓库的外仓 issue POST 仍被 GitHub `403 Blocked` 拦截（382–399 班）。
- (4) 未实测：真实的 `SystemPrompt` 服务（可选 peer）、其他 DeepSeek Harness 包（真实 `dsh-tools` 注册表、`dsh-mcp-client` 传输）、PTC 模式、裸 `Context` 之外的多作用域继承。

**判定：clean (probed)。** 未发 issue（插件类库，零监听；上游 `deepseek-ai/deepseek-harness` 关闭了 issue）。