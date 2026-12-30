# `create-muse-connector` 0.1.0：Muse Streamable HTTP 连接器的脚手架 + `muse-validate` 校验 CLI（0 个监听端口）—— clean (probed)

**结论。** `create-muse-connector` 0.1.0（npm；MIT；bin `create-muse-connector` → `dist/cli.js`、`muse-validate` → `dist/validator/cli.js`；上周下载 38 次）是一套 **CLI 工具**而不是服务器：它把 Fastify + MCP Streamable HTTP 的脚手架写进你指定的目录，并附带一个对用户给定的 MCP 端点做提交前检查的校验器。两个可执行文件都不会监听端口、不会起 HTTP 服务、不会写 HOME；随包带的模板（包本身不运行它）使用了 `@modelcontextprotocol/fastify` 的 `hostHeaderValidation` + `localhostOriginValidation`，`/mcp` 走 Bearer 鉴权。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；tarball 解包到 `tmp/c377/src/package/package`，无依赖所以不需要安装；隔离 `HOME=tmp/c377/home`；假 MCP 端点 `http://127.0.0.1:<临时端口>`；`tmp/c377/probe.py` → `probe_out.json`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c377/npm.json`、`tmp/c377/pkg.tgz`） | 0.1.0 发布于 2026-11-27T04:05:16Z（创建 2026-11-27T04:03:59Z）；**2 个版本**（`0.0.0-stage`、`0.1.0`）；MIT；`type: module`；`engines node >=22`；`bin` = `create-muse-connector` → `dist/cli.js` 与 `muse-validate` → `dist/validator/cli.js`；零运行时依赖；`scripts.prepack` = `npm --prefix ../.. run build`；`repository` 指向 `curfew-marathon/musekit`（`directory: packages/cli`），GitHub 现已 301 重定向到 **`curfew-marathon/create-muse-connector`**（公开、MIT、0 stars、`has_issues` true、创建 2026-11-27、pushed 2026-12-26）；维护者 `curfew-marathon <jakub.hertyk@gmail.com>`；shasum `d84a7ae1…`，tarball sha256 `9f9945f9…`；**36 个文件，解包 98,463 B**（dist/cli.js 2,716 B、dist/scaffold.js 4,395 B、dist/starter.js 5,300 B、dist/template/… 15 个文件、dist/validator/… 10 个文件，其中 checks/wire.js 12,354 B）；npm 周下载 2026-12-23..29 = **38**（6/9/4/3/4/6/6） |
| B | 静态读两个 CLI 与校验器 | `dist/cli.js`、`dist/scaffold.js`、`dist/validator/*.js` 里没有 `http.createServer`/`express`/`Fastify().listen(`（`dist/template/` 下的模板只是复制进新项目的数据，包本身从不执行）；`scaffold.js` 只有 `spawn(npm, ["install"])` 和对 6 个依赖的 `execFile(npm, ["view", dep, "dist-tags.latest", "--json"])`；校验器只读环境变量 `MUSE_VALIDATE_TOKEN`（bearer）和 `NO_COLOR`；无遥测，除了对你传入的 URL 发 `fetch` 外无任何网络调用 |
| C | 两个 bin 的 `--help` | `create-muse-connector --help` rc 0，0.05 秒；`muse-validate --help` rc 0，0.05 秒 |
| D | `muse-validate http://127.0.0.1:<假服务>/mcp --allow-http --wire-only --json`，`MUSE_VALIDATE_TOKEN=dummy-token-123` | rc 1（假端点不完整），0.15 秒；收到的请求：`POST /mcp` initialize **不带** Authorization → 假服务回 401 `WWW-Authenticate: Bearer resource_metadata=…`；`GET /.well-known/oauth-protected-resource`（不带 Authorization）；`POST /mcp` initialize **带** `Authorization: Bearer dummy-token-123`；`user-agent: muse-validate`；令牌只发给你传入的 endpoint，不会发往其它 URL（wire.js 读 `challenge["resource_metadata"]` 只用于校验和 origin 不一致时的 warn，`authorization` 只在第 184、210 行的 `send(endpoint, …)` 调用里加） |
| E | 同样的命令但不给 token | rc 1；只发 2 个请求（未鉴权的 POST + 元数据 GET）；`wire.auth` = skip「no token supplied」 |
| F | `muse-validate http://192.0.2.1/mcp --allow-http --wire-only` | rc 1，0.07 秒；`endpoint.https` fail「--allow-http only applies to localhost, 127.0.0.1 and [::1]」；wire 被跳过，**0 个请求发出**（强制 https，明文 http 仅限回环） |
| G | `create-muse-connector --name demo-app --yes --no-install --dir scaf/demo-app`（PATH 含 npm） | rc 0，2.08 秒；写出 **21 个文件**（src/ 13 个 TS 文件，含 app.ts、config.ts、mcp.ts、oauth/routes.ts、oauth/store.ts；data/accounts.json；public/icon.svg + styles.css；test/connector.test.mjs；package.json；tsconfig.json；.env.example；.gitignore；README.md）；生成的 `package.json` 锁定 registry 最新版本（`@modelcontextprotocol/fastify 2.0.1`、`@modelcontextprotocol/node 2.1.3`、`@modelcontextprotocol/server 2.6.0`、`fastify 5.12.10`，dev 为 `typescript 7.1.2`、`@types/node 26.6.12`）；同时给位置参数和 `--dir` → rc 1「Supply one destination using either the positional directory or --dir.」 |
| H | 副作用 | **0 个监听端口**（全部 7 次运行前后 ss 都是 19 → 19，与基线一致）；全部运行后 `HOME` 仍为**空**（0 项）——脚手架只写目标目录内 |

**出处。**

- `dist/validator/http.js`：`schemeProblem()` —— 必须 https，`http:` 仅允许 `localhost`/`127.0.0.1`/`[::1]` 且需 `--allow-http`；`send()` 带 `user-agent: muse-validate` 和 `AbortSignal.timeout`。
- `dist/validator/checks/wire.js`：先发一次不带鉴权的 `initialize` POST（redirect manual）要求 401 Bearer；再 `GET` 那个 `resource_metadata` URL（或端点 origin 上的 `/.well-known/oauth-protected-resource`）；之后才对 **endpoint** 发带 `Authorization: Bearer` 的 `POST`；对端点的调用是 `redirect: "manual"`。
- `dist/scaffold.js`：校验项目名 `^[a-z0-9][a-z0-9._-]{0,213}$`，拒绝非空目录，对 6 个包跑 `npm view <dep> dist-tags.latest --json`，用 `flag: "wx"` 写文件，然后（未给 `--no-install` 时）`spawn(npm, ["install"])`。
- 模板（随包分发、不被 CLI 执行）：`dist/template/src/config.ts` —— `NODE_ENV=production` 时缺 `PUBLIC_BASE_URL`（必须 `https:`）、缺 `DEMO_CLIENT_ID`/`DEMO_CLIENT_SECRET`（拒绝 dev 默认值）、`DEMO_REDIRECT_URIS`（仅 https）都会抛错；`HOST` 默认 **`0.0.0.0`**，`PORT` 3000；`src/app.ts` —— 连接器插件上挂 `hostHeaderValidation(local ? loopback : [publicHost])`，`PUBLIC_BASE_URL` 为回环时再加 `localhostOriginValidation()`；`/mcp` 路由用 `McpServer` + `NodeStreamableHTTPServerTransport`，经 `verifyBearerToken` 对内存 OAuth 存储验令牌。

**说明。**

- (1) 传输：纯 CLI，0 个监听端口 —— 不进 transport 表面条目（`transport_surface.py` 未改，仍为 168）。它生成的模板本身是**托管型**服务器（README 写明要部署在保留 Host 头的 HTTPS 反代后面），并在 `/mcp` 上带 Host/Origin 校验 + Bearer 鉴权。
- (2) 观察项：模板 `config.ts` 的 `HOST` 默认 `0.0.0.0`，而 `.env.example` 与 README 写的是监听 `127.0.0.1:3000`（属开发默认值，回环 `hostHeaderValidation` 仍会拒绝非回环 Host，且生产模式缺 `PUBLIC_BASE_URL`/真实密钥会抛错）；开发默认 client secret `dev-only-secret-change-me` 只在非生产环境被接受；`muse-validate` 对素材类 URL（icon/website/privacy/terms）的 `send()` 未设 `redirect: "manual"`，会跟随重定向；icon 也接受 `http://` URL（是你自己传入的，不带令牌）；npm 的 `repository` 仍指向旧路径 `curfew-marathon/musekit`（GitHub 301 到 `create-muse-connector`）。
- (3) 未实测：带 `npm install` 的完整 `create-muse-connector` 跑法 + 生成出的 Fastify 服务器的 `npm run dev` / `npm test`（会装 4 个运行时 + 2 个开发依赖并起监听；模板只读了源码没运行）；以及对完全合规的 OAuth/MCP 端点跑一次全通过的 `muse-validate` wire 流程。
- (4) 未上报：判定为 clean。

**判定：clean (probed)。** 两个 CLI，无监听端口：`create-muse-connector` 写 21 个文件并跑 npm view/install，`muse-validate` 是强制 https（仅回环可豁免）的客户端且只把 Bearer 令牌发给传入的 endpoint；0 个监听端口，HOME 空，无遥测。
