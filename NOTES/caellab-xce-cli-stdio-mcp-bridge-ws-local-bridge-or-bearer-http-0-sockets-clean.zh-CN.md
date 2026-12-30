# `@caellab/xce-cli` 0.2.0：XMUER Coding Engine 编辑器的 stdio MCP 桥——本机 WS 桥（`hello` token）或用户开启的 HTTP 端点（`Authorization: Bearer`），0 个监听 socket，出站只有一个主机——clean（29/周）

**结论。** `@caellab/xce-cli` 0.2.0（bin `xce` 和 `xce-mcp` → `bin/xce.mjs`，Apache-2.0，8 个文件、解包 45,963 B）是闭源桌面应用 XMUER Coding Engine（类 Scratch 积木编辑器）的 CLI / MCP 客户端。`xce mcp` 起一个 MCP **stdio** server，把正在运行的编辑器的 `tools/list`、`tools/call` 和参考文档（以 MCP prompts 暴露）转发过来——要么走桌面版本机 WebSocket 桥（`ws://127.0.0.1:<port>`，每次启动写入 `ai-bridge.json` 的 token），要么走用户在设置里打开的 HTTP 端点（`--url http://host:49621/v1 --key xce_…`）。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，代理已清；`npm install --registry=https://registry.npmjs.org tmp/c363/pkg.tgz` → 96 个包、30 MB，装在 `tmp/c363/proj`，SDK 按 `^1.32.2` 解析）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c363_npm.json`、`tmp/c363/package/`） | 8 个文件、解包 45,963 B，shasum `1decc77b…`，tarball sha256 `0ddbdbc9…`；3 个版本（`0.0.0-stage`、`0.1.0`、`0.2.0` 2026-12-10T22:30:48Z）；Apache-2.0；author `CaelLab <contact@caellab.com>`；`repository` → `CaelLab-org/scratch-gui`（`packages/xce-cli`），仓库公开、**has_issues: false**、1 star；homepage `https://engine.xmuer.online/`；bin `xce`、`xce-mcp` → `bin/xce.mjs`；依赖 `ws ^8.18.0`、`@modelcontextprotocol/sdk ^1.32.2`；api.npmjs.org 2026-12-23..29 = **29/周**（6/3/4/1/7/4/4） |
| B | 通读源码（`bin/xce.mjs` 8,285 B；`lib/client.mjs` 9,659 B；`lib/config.mjs` 2,302 B；`lib/mcp-server.mjs` 5,604 B；`lib/skill.mjs` 3,957 B） | 无 `.listen(`、`createServer`、`http.createServer`、`express`、`hono`；无 telemetry/analytics/sentry 字样；`process.env` 只读 `XCE_APP_DIR`、`XCE_BRIDGE_FILE`、`XCE_URL`、`XCE_KEY`、`APPDATA`；网络只有 `fetch` 到 `--url`（或发现文件里的 `http://127.0.0.1:<port>/v1`）和 `ws` 到 `ws://127.0.0.1:<port>`；唯一的写文件是 `xce skill` → `fs.writeFileSync(out, …)` |
| C | 无目标 / 错误输入 | 无发现文件也无 `--url` → `xce mcp` 退出码 **2** 并打印 `XMUER Coding Engine is not running, or its bridge has not started…`；`--url` 配错 key → HTTP 401 映射为 `AUTH_HINT` 文本（`The editor rejected the API key…`），CLI 退出码 1，MCP `tools/list` 返回 JSON-RPC 错误 `-32603` 带 `AUTH_HINT`，`tools/call` 返回 `isError: true` 带 `AUTH_HINT` |
| D | HTTP 模式 stdio 探针（`xce mcp --url http://127.0.0.1:49631/v1 --key probe_key`；假编辑器 `tmp/c363/proj/fake_editor.mjs` 监听 127.0.0.1；`tmp/c363/probe_stdio.py http http` → `tmp/c363/probe_http.txt`） | `initialize` → 协议 2025-06-18，serverInfo `xce 0.2.0`，能力 `tools`+`prompts`，`instructions` 是内置传输说明（隔离 HOME 里没有缓存编辑器文本）；`tools/list` → 2 个假工具，`readOnly: true` → `annotations.readOnlyHint: true`；`prompts/list` → `xce_instructions` + 假 skill `blocks-reference`；`prompts/get blocks-reference` → POST `/v1/call {name:"xce_read_fast_docs"}`；`tools/call xce_list_sprites` → 文本 `Sprite1 sprite`；`tools/call xce_write_script`（假回复 `images:[{url:"data:image/png;base64,AAAA"}]`）→ 文本块 **+ 图片块** `{type:"image", data:"AAAA", mimeType:"image/png"}`；未知工具 → `isError: true`，文本 `E_UNKNOWN_TOOL no_such_tool`；编辑器日志：3 次 `GET /v1/tools` + 4 次 `POST /v1/call`，全部带 `Authorization: Bearer probe_key`、`Host: 127.0.0.1:49631`，**未发 `Origin` 头** |
| E | WS 本机桥探针（`XCE_APP_DIR=tmp/c363/home/appdir` 放 `ai-bridge.json` `{port:49632, token:"bridge_tok_123"}`；`probe_stdio.py ws ws` → `tmp/c363/probe_ws.txt`） | 连 `ws://127.0.0.1:49632`，首帧 `{type:"hello", role:"client", token}`，服务端回 `welcome` 带 tools/skills/instructions；`tools/list` → 实时的 2 个工具，`prompts/list`，`tools/call xce_list_sprites` → `Sprite1 sprite`，未知工具 → `isError: true` `E_UNKNOWN_TOOL: no such tool`；帧日志：3 次 `list`，4 次 `call`（`xce_read_fast_docs`、`xce_list_sprites`、`xce_write_script`、`no_such_tool`） |
| F | 监听面 | 两个探针运行期间 `ss -ltnpH`：21 行 = 基线 19 + 我们的 2 个假编辑器监听（HTTP 49631、WS 49632）；**CLI 自己 0 个 socket**（`tmp/c363/ss_during_http.txt`、`ss_during_ws.txt`） |
| G | 出站间谍（`NODE_OPTIONS=--require tmp/c363/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`） | HTTP 模式 `tmp/c363/netspy.log`：7 次 `fetch` 全到 `127.0.0.1`（3 次 `/v1/tools`、4 次 `/v1/call`）；WS 模式：只有 1 次 `http` upgrade 到 `127.0.0.1:49632` |
| H | `xce skill` 写文件 | 只有 WS 桥时 → `SKILL.md` 里是占位符 `<API_KEY>`；存在已开启的 HTTP 访问文件（`ai-access.json`，key `xce_SKILLTESTKEY123`）时 → `./SKILL.md`（3,313 B，权限 `-rw-r--r--`）把 key 原样写进 `npx … --key …` 各行（9 处） |

**来源。**

- `lib/client.mjs` `WsClient`：`new WebSocket("ws://127.0.0.1:<port>")`，发 `{type:"hello", role:"client", token}`；`E_AUTH` → `AUTH_HINT`；`list` → `{type:"list"}`；`call` → `{type:"call", id, name, args}`，180 秒超时；编辑器没开时退回 `ai-bridge.json` 里缓存的工具清单（所以 `tools/list` 还能从缓存答）。
- `lib/client.mjs` `HttpClient`：`fetch(url + path, {headers: {content-type, authorization: "Bearer " + key}})`，401 → `AUTH_HINT`；用到 `/tools`、`/instructions`、`/call`、`/health`。
- `lib/mcp-server.mjs`：`Server({name:"xce", version}, {capabilities:{tools:{}, prompts:{}}, instructions: cached || TRANSPORT_NOTE})`；只用 `StdioServerTransport`；图片块只对 `images:[{url:"data:…;base64,…"}]` 对象输出（裸字符串会被忽略）；工具注解只有 `readOnlyHint`（取自 `tool.readOnly`）。
- `lib/config.mjs`：目标优先级 `--url`/`XCE_URL` → `ai-bridge.json`（port+token → ws）→ `ai-access.json`（enabled+key+port → `http://127.0.0.1:<port>/v1`）；应用目录 `XCE_APP_DIR || (APPDATA || ~/.config)/XMUER Coding Engine`。
- `bin/xce.mjs` `skill`：`fs.writeFileSync(out, skillText({url, key}))`，`out = --out || ./SKILL.md`。

**备注。**

- (1) clean，不是 finding：这个包**只是客户端**——两种传输下都是 0 个监听 socket，每次运行只有一个出站目的地（配置的编辑器端点），无遥测、不吐环境变量；HTTP 端点自身的面（监听地址、Host/Origin 校验、CORS、免鉴权的 `/v1/health`）在闭源桌面应用里，不在这个 npm 包内，本次未审。
- (2) 观察项：(a) HTTP 端点默认关闭，需用户在编辑器界面手动开启，README 写明除 `/v1/health` 外所有路由都要 `xce_…` bearer key；(b) `xce skill` 在 HTTP 模式下把 API key 明文写进 `./SKILL.md`，权限按默认 umask——这文件本来就是给 agent 读的，但用户若把它提交进仓库就会泄露；(c) CLI 不发 `Origin` 头（非浏览器客户端）；(d) `repository` 指向的 `CaelLab-org/scratch-gui` **关了 issues**；(e) `ws` 和 SDK 依赖都是 caret 范围。
- (3) 未上报：clean；唯一指向的仓库 `has_issues: false`。
- (4) 未测：真实桌面应用/闭源 HTTP server（监听地址、CORS、Host/Origin 校验从这个包里看不出来）、并发调用、`/v1/assets` 上传。

**判定：clean (probed)。** 到本机编辑器的 stdio MCP 客户端桥：0 个监听 socket，每次运行 1 个出站主机，除文档写明的 `/v1/health` 外所有 HTTP 路由都要 bearer key，无遥测。

**证据。** `findings/caellab-xce-cli.stdio.txt`；探针 `tmp/c363/probe_stdio.py` → `tmp/c363/probe_http.txt`、`tmp/c363/probe_ws.txt`，假编辑器 `tmp/c363/proj/fake_editor.mjs`；编辑器请求日志 `tmp/c363/editor_req.log`；间谍 `tmp/c363/netspy.cjs` → `tmp/c363/netspy.log`；`tmp/c363/ss_during_http.txt`、`ss_during_ws.txt`；registry `tmp/c363_npm.json`；源码快照 `tmp/c363/package/`；安装目录 `tmp/c363/proj`；GitHub 仓库元数据 `tmp/c363_repo.json`。不在 `transport_surface.py` 中（无 socket）。
