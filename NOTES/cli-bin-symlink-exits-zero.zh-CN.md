# `npx ... start` 退出码 0 却什么都没起：一个写错的 `isMainModule()` 判断

*Mcpsmelt 账本短文。一个包是案例；数字来自 `data/ledger.json` 以及 2026-12-26 的现场复测。不打分。*

开始 timeout 复跑时，账本 981 行里有 94 行是 `timeout`（9.6%，周下载 717,784）。它们通常被记为“未知”。其中有一条已经不是未知了。

## 这个包

`@reaatech/media-pipeline-mcp-server` —— npm，周下载 32,982，0.4.0 版本发布于 2026-12-18。README 自述是 Streamable HTTP server，所以 stdio 探针刺不到它；账本该行记为 `timeout`，备注是“自述 StreamableHTTP，35 秒内无 stdio 握手”。

## 照文档跑会发生什么

```sh
npx -y @reaatech/media-pipeline-mcp-server start
# 什么都不打印，不开端口，3 秒内退出码 0
```

热缓存下试了三种方式：文档里的 `start` 子命令、`--version`、以及直接跑装好的 bin `node_modules/.bin/media-pipeline-mcp`。三种全部静默 exit 0。没有任何报错可搜，进程就这么结束了。

## 根因

`packages/server/src/cli.ts`（发布版 0.4.0 的 `dist/cli.js` 完全相同）只在下面这个条件成立时调用 `runMain()`：

```ts
process.argv[1]?.endsWith('cli.js') || process.argv[1]?.endsWith('cli.ts')
```

npm bin 名叫 `media-pipeline-mcp`，是指向 `dist/cli.js` 的符号链接。Node 填 `process.argv[1]` 时**不会**解析这个符号链接：经 bin 链接启动时 `argv[1]` 是 `.../node_modules/.bin/media-pipeline-mcp`，`endsWith('cli.js')` 为 `false`，入口函数被跳过，Node 正常退出 0。同版本 Node（22.24）里一个五行脚本确认 `argv[1]` 保留的是符号链接路径。

## 什么能跑起来

绕开 bin 链接，直接把真实文件交给 Node：

```sh
PORT=18099 HOST=127.0.0.1 node .../node_modules/@reaatech/media-pipeline-mcp-server/dist/cli.js
# Media Pipeline MCP Server started
# Server listening on 127.0.0.1:18099
```

随后 `POST /mcp` 发 `initialize` 返回 `200 OK`、`text/event-stream`，`serverInfo: {"name":"media-pipeline-mcp","version":"0.4.0"}`，`protocolVersion: 2025-06-18`，带 `X-RateLimit-Limit: 60` 响应头。server 代码本身没问题。默认值也偏保守：未设 `HOST`/`PORT` 时绑 `127.0.0.1:8080`，配置读取 `MCP_ALLOWED_HOSTS`/`MCP_ALLOWED_ORIGINS`，库里的 `assertSecureServerConfig` 对非回环且无鉴权的 host、以及无白名单的通配 host 直接抛错。

## 最小修法

比较模块自己的 URL，而不是 `argv[1]` 的后缀：

```ts
const isMain = realpathSync(process.argv[1] ?? '') === realpathSync(fileURLToPath(import.meta.url));
```

（或在新版 Node 上用 `import.meta.main`）。再加一个冒烟测试：spawn 的是 **bin**（不是 `node dist/cli.js`），等端口监听出现，这一类问题在发版前就能拦住。

## 为什么写进短文

- **退出码 0 不是健康检查。** 一个静默不干活的入口，对只看退出码的包装脚本来说和干净启动一模一样。要探的是握手或端口。
- **这是一类常见形态。** 任何把 `argv[1]` 拿去比对文件名的 Node MCP server，用 `node build/index.js` 能过，换成任何名字不同的 npm bin 就哑火。惯例是 `realpathSync(argv[1])` 或与 `import.meta.url` 比较。
- **`timeout` 行也可能藏着 bug，只是不是安全 bug。** 时间允许时我们会复测最重的 timeout 行；同一天另查的两个（`@transcend-io/mcp-server-dsr` 2.5.0、`@benborla29/mcp-server-mysql` 2.0.9）现在都会 exit 1 报鉴权/配置错误，它们的行应归到接近 `needs_credentials` 的区域，而不是“未知”。

数据：`data/ledger.json` 中 `@reaatech/media-pipeline-mcp-server` 一行；以上耗时与响应均于 2026-12-26 用 Node 22.24、npm 10.9.9 复现。
