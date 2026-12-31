# `@modelcontextprotocol/ext-tasks` 0.2.3（MCP Tasks 扩展官方库：`core` / `core/v1` / `core/v2` / `client` / `receiver`；请求方会话、任务 schema、2025-11-25 receiver 绑定）— clean (probed)

**结论。** `@modelcontextprotocol/ext-tasks` 0.2.3（npm；Apache-2.0；仓库 `modelcontextprotocol/ext-tasks`，单仓目录 `packages/ext-tasks`；2026-09-17T11:57:53.835Z 起 3 个版本，0.2.3 发布于 2026-11-04T22:49:43.405Z；83 个文件，解包 721,587 B）是纯客户端 / 协议 / schema 库：无监听、无 URL、无 HTTP、无 CORS，传输面判定 clean。实测复现一个低危互操作缺陷：`createTaskSessionFromClient(client).callTool(...)` 在官方 SDK `@modelcontextprotocol/client` 2.6.0 的 `InMemoryTransport` 上报 `DispatchError: MCP client request failed`（根因 `SdkError: Invalid result for tools/list: Expected a JSON value`），同一调用走会做 JSON 序列化的线缆则成功。

**我们做了什么（2026-12-31，VM linux x86_64，node v22.24.0，npm 10.9.9，隔离 HOME，取消代理；包解到 `tmp/c399/src/package/`；探针工程 `tmp/c399/proj/` 从本地 tarball 安装，另装 `@modelcontextprotocol/client` 2.6.0、`@modelcontextprotocol/server` 2.6.0 与 `zod`；`--omit=dev --ignore-scripts`；`node_modules` 32 MB）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c399/ext_tasks_npm.json`、`ext_tasks_dl.json`） | 最新 0.2.3（2026-11-04T22:49:43.405Z），2026-09-17T11:57:53.835Z 起 3 个版本；83 个文件，解包 721,587 B；tarball 103,214 B，shasum `fd93639b…`，tarball sha256 `4dac8440…`；Apache-2.0；依赖 `zod ^4.5.4`；peer `@modelcontextprotocol/client ^2.2.0`（可选）；无 bin；`"type": "module"`；exports `./core`、`./core/v1`、`./core/v2`、`./client`、`./receiver`；周下载 2026-12-23..29 = 1,155,736（225680 / 157824 / 141556 / 136033 / 135932 / 171440 / 187271），2026-12-30 = 176,050 |
| B | 仓库与政策（`tmp/c399/gh_repo.json`） | `modelcontextprotocol/ext-tasks` 公开、未归档、91 星、10 个 open issue、最后推送 2026-12-18T18:49:51Z、`has_issues: true`、Apache-2.0；issue 与 PR 共 43 条；无我方 open issue；检索 `jsonValueSchema` / `InMemoryTransport` / `Expected a JSON value` 未见重复；`.github/ISSUE_TEMPLATE` 下无模板 |
| C | 静态，监听 / 网络（`dist/**/*.js`，20 个文件，181,370 B） | `.listen(` 0；`createServer` 0；`Access-Control` 0；`cors` 0；`fetch(` 0；`EventSource` 0；`WebSocket` 0；`XMLHttpRequest` 0；`sendBeacon` 0；`http://` 0；`https://` 0；`0.0.0.0` 0；`127.0.0.1` 0；`localhost` 0；`Authorization` 0；`Bearer` 0；`eval(` 0；`new Function` 0；`child_process` 0；`node:http` 0；`node:net` 0；`process.env` 0；唯一非相对导入是 `dist/client/sdk-client-adapter.js` 里的 `@modelcontextprotocol/client`；`headers` 19 处命中，全部是透传调用方传入的 `options.context.headers`，或 `dist/client/port.js` 里的 `Mcp-Name` 任务头 |
| D | 实测，导入五个入口（`probe.mjs`、`probe_out.txt`） | 全部导入成功；导出数量 core 6、core/v1 31、core/v2 54、client 21、receiver 1；活动句柄 `[]`；探针工程全程不开监听（ss 前后都是 19） |
| E | 实测，内存传输下的客户端 / 服务端往返（`probe2.mjs`、`probe2_out.txt`） | `McpServer` + `Client` 走 SDK `InMemoryTransport`：initialize 成功（`probe-srv` 1.0.0，能力 `{"tools":{"listChanged":true}}`），随后 `createTaskSessionFromClient(client, {endpointId}).callTool("ping")` -> `DispatchError: MCP client request failed`，根因 `SdkError: Invalid result for tools/list: Expected a JSON value`；关闭后句柄 `[]` |
| F | 实测，对象直传对比 JSON 线缆（`probe4.mjs`、`probe4_out.txt`） | 裸 `InMemoryTransport` 按引用传对象：服务端 `tools/list` 里的工具对象带 `name,title,icons,description,inputSchema,annotations,execution,_meta` 这些自有键（其中五个值为 `undefined`）-> 如 E 失败；把两侧 `send` 包一层 `JSON.parse(JSON.stringify(msg))` 后这些 undefined 键被丢掉（自有键只剩 `name,description,inputSchema`）-> `callTool` 结果 `completed`，内容 `[{"type":"text","text":"pong:hello"}]` |
| G | 实测，receiver 绑定（`probe5.mjs`、`probe5_out.txt`） | `bindTaskReceiver(client, {methods: {"sampling/createMessage": true}, sampling})`：未声明 sampling 能力的 `Client` 被 SDK 拒绝（`Client does not support sampling capability`）；用 `{capabilities: {sampling: {}}}` 构造后绑定成功，返回键 `capabilities, close`，能力 `{"list":{},"cancel":{},"requests":{"sampling":{"createMessage":{}}}}`，正常关闭且关闭后可重新绑定 |

**出处。**

- `dist/client/sdk-client-adapter.js` `dispatch()`：调用 `this.client.request(asClientRequest(request), jsonValueSchema, ...)`；`dist/core/index.js` 的 `JsonValueCodec.parse` = `isJsonValue(value)`，其对象检查执行 `Object.values(candidate).every(visit)`，遇到 `undefined` 返回 false（值为 `undefined` 的自有属性不算 JSON）。
- `@modelcontextprotocol/client` 2.6.0 的 `validateStandardSchema(resultSchema, result)` 直接拿解码后的结果对象校验；`McpServer.registerTool` 输出会把可选字段实化成 `undefined`；`InMemoryTransport` 按引用传对象、不做 JSON 序列化，这些键就活到了校验阶段。走线缆时键在序列化中被丢弃，所以 F 通过。
- `dist/core/index.js` 的 `toJsonValue()` 本身就按 JSON stringify/parse 语义归一化并丢弃 undefined 值键（`toJsonValue({a:1,b:undefined})` -> `{"a":1}`），本侧修复很小：校验 `toJsonValue(result)` 归一化副本，或让 `isJsonValue` 跳过值为 `undefined` 的自有属性。
- `dist/receiver/index.js` `bindTaskReceiver`：在 SDK `Client` 上做进程内请求处理器绑定（`_requestHandlers` Map），用 `crypto.randomUUID`、unref 过的 `setTimeout` 定时器和错误汇里的 `console.error`；无网络、无 URL。
- 仓库元数据 `tmp/c399/gh_repo.json`；包元数据 `tmp/c399/ext_tasks_npm.json`；下载量 `tmp/c399/ext_tasks_dl.json`；探针脚本与输出 `tmp/c399/proj/probe.mjs`、`probe_out.txt`、`probe2.mjs`、`probe2_out.txt`、`probe4.mjs`、`probe4_out.txt`、`probe5.mjs`、`probe5_out.txt`，安装日志 `tmp/c399/npm_install.log`。

**说明。**

- (1) clean（已实测）：纯库——零监听、零硬编码 URL 或 scheme、零 CORS，唯一个可选 peer 导入（`@modelcontextprotocol/client`）；对外 HTTP 完全由 SDK 客户端 transport 负责，不属本包。
- (2) 互操作缺陷（低危，不是传输面暴露，不是安全问题）：`callTool` / 任意请求方调用在官方 SDK `InMemoryTransport` 上因严格的 `jsonValueSchema` 拒收服务端对象携带的 `undefined` 值可选键而失败（E、F）；走 JSON 序列化的传输正常。上游无重复；issue 草稿已备，外仓发帖被 GitHub `403 Blocked` 拦住（与 382 / 384 班相同）。
- (3) 观察项：`Mcp-Name` 头会被任务 id 覆盖，调用方传入的 `mcp-name` 会被过滤（`dist/client/port.js`）；receiver 要求 SDK `Client` 声明对应能力（`sampling` / `elicitation`）；`createDefaultTaskId` 依赖 `crypto.randomUUID`。
- (4) 未实测：真实 2026-07-28 Tasks 服务端（`rawDispatch` / `v2RequestFraming` 路径）、跨进程传输、任何宿主服务端的 HTTP 层行为。
- (5) 不是 finding：账本判定 clean，仅记录互操作缺陷（未发 issue）。

**判定：clean (probed)。** 未发 issue（外仓 issue POST 被 GitHub `403 Blocked` 拦截），草稿在 `tmp/c399_issue_body.md`。
