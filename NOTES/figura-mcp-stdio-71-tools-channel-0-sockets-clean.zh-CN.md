# `figura-mcp` 0.37.0：纯 stdio 的 Figura 服务器（71 个工具，实验性 `claude/channel`，0 个监听端口）—— clean (probed)

**结论。** `figura-mcp` 0.37.0（Figura 可视化 SaaS 的 MCP 服务器；npm；MIT；bin `figura-mcp` → `dist/index.js`，单个 301,750 B 压缩包；上周下载 838 次）是**纯 stdio** 的 MCP 服务器：**不监听任何端口**，没有 HTTP/SSE 传输，从 `FIGURA_TOKEN` 或 `~/.figura/config.json` 读 `fig_` Bearer 令牌，只访问配置的 Figura API 地址（默认 `https://api.figura.so`）。

**我们做了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，取消代理；把发布 tarball 解包后删掉会让独立安装失败的 `workspace:*` devDependency，再 `npm i --omit=dev` 进 `tmp/c374/proj/package`；`FIGURA_API_URL` 指向 `http://127.0.0.1:<临时端口>` 上的假 Figura API；隔离 `HOME=tmp/c374/home`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包形态（`tmp/c374/npm.json`、`tmp/c373/figura.tgz`） | 0.37.0 发布于 2026-12-28T12:20:11Z；创建 2026-06-20；**42 个版本**；MIT；`type: module`；shasum `e87998dc…`，tarball sha256 `9334a74a…`；3 个文件（dist/index.js 301,750 B、package.json 1,084 B、README.md 8,728 B）；node >=20；依赖 `@modelcontextprotocol/sdk ^1.29.0`（实装 1.32.3）、`axios ^1.7.9`（UA axios/1.23.0）、`package-manager-detector ^1.8.0`、`zod ^3.25.0`；**没有 `repository` 字段**，homepage `https://figura.so`；维护者 `adamazad <adam@adamazad.com>` |
| B | 静态阅读压缩包（`dist/index.js`，35 行） | `StdioServerTransport` 只引入一次；没有 `http.createServer`、`express`、`cors`、SSE/Streamable HTTP、`.listen(`、`0.0.0.0`、`127.0.0.1`；`child_process` 用于 `execFileSync("ps", ["-A","-o","pid=","-o","ppid=","-o","command="])`（沿父进程链往上走 8 层，判断宿主是不是支持 channel 的 Claude Code；`FIGURA_CHANNEL=0/1` 可覆盖）以及 git 辅助调用 |
| C | `--version` / `--help` | 都无输出、rc 0（参数被忽略，服务器直接在 stdio 上启动，stdin 结束即退出） |
| D | 初始化 + `tools/list`，无令牌、空 HOME（`tmp/c374/probe.py` → `probe_out.json`） | `serverInfo {name:"figura", version:"0.37.0", title:"Figura", websiteUrl:"https://figura.so"}`，协议 2025-06-18，capabilities `{experimental:{"claude/channel":{}}, tools:{listChanged:true}}`；**71 个工具**；`figura_whoami {}` → `isError: true`，文本 `No Figura token. Run `figura link` in this repo (or `figura login`, or set FIGURA_TOKEN).`；服务器 rc 0 退出，stderr 为空，**node 监听 0 个** |
| E | `FIGURA_TOKEN=fig_FAKE123` + `FIGURA_API_URL=http://127.0.0.1:<假服务>` | 启动时 `GET /v1/skills/fig/latest`，随后 `figura_whoami {}` → `GET /v1/whoami`，带 `Authorization: Bearer fig_FAKE123`、`X-Figura-Source: mcp`；返回 JSON 原样输出并附 `binding: {source:"env", configPath:null}` 和由响应头 `x-figura-latest-mcp: 0.99.0` 生成的 `notice`（`figura-mcp 0.37.0 → 0.99.0 available. Ask the user to update: …`） |
| F | `figura_list_figs {limit:2}` / `figura_create_fig {html, title}` | `GET /v1/figs?limit=2`；`POST /v1/figs`，请求体 `{"html":"<h1>x</h1>","title":"probe","toolchain":{"channel":"mcp","mcpVersion":"0.37.0","skill":{"version":null,"hash":null,"status":"absent","drift":"absent"}}}`（令牌来自环境变量所以未被拦；静态代码显示只有凭据来自全局 `~/.figura/config.json` 且项目未 link 时，非 GET 调用才会被拒，除非 `FIGURA_ALLOW_GLOBAL=1`） |
| G | `FIGURA_CHANNEL=1`（强制 channel 模式）3 秒 | 初始化同上（experimental `claude/channel` 不强制也一直声明），71 个工具，只有出站 `GET /v1/skills/fig/latest`；未开本地端口；**node 监听 0 个**；stdin 关闭后 rc 0 |
| H | 隔离 HOME 下写入的文件 | 无 —— 四轮跑完 `HOME` 仍为空 |

**出处。**

- `dist/index.js` 引入表：`import{StdioServerTransport as kp}from"@modelcontextprotocol/sdk/server/stdio.js"` —— 包里唯一的传输；`execFileSync as Pi` 以 2 秒超时执行 `ps -A -o pid= -o ppid= -o command=`，沿父进程链判断宿主类型（`Oi()` → `Vs()`；`FIGURA_CHANNEL=0` 关闭、`FIGURA_CHANNEL=1` 强制、`CLAUDE_PLUGIN_ROOT` 切换匹配模式）。
- 令牌解析（`Le()`）：`FIGURA_TOKEN` → 项目 `.figura/config.json` → `~/.figura/config.json`；`FIGURA_API_URL`（或配置里的 `apiUrl`）覆盖默认 `https://api.figura.so`，只去掉末尾斜杠，不校验协议；每个请求都带 `Authorization: Bearer <token>` 和 `X-Figura-Source: mcp`。
- 写保护（`Si()` / `_t()`）：凭据来源是 `global` 且方法不是 GET 且 `FIGURA_ALLOW_GLOBAL !== "1"` 时拒绝，并提示用户运行 `figura link`。
- 升级提示：只来自响应头 `x-figura-min-mcp` / `x-figura-latest-mcp`（30 分钟缓存，`~/.figura/update-check-mcp.json`，用 `package-manager-detector` 给出安装命令）—— 包里没有任何 npm registry 请求。
- channel：只有在宿主被识别为支持 channel 或 `FIGURA_CHANNEL=1` 时才 `new Tn({fetch, …})`，通过同一个 `fetch` 访问配置的 API；`vs(e)` 在 fig 被触达时开始订阅 —— 两种路径都没有本地监听。

**说明。**

- (1) 传输：纯 stdio，0 个 socket —— 不进 transport 表面条目（`transport_surface.py` 未改，仍为 168）。
- (2) 观察项：`--help` 与 `--version` 被静默忽略；`FIGURA_API_URL` 接受明文 `http://`；服务器控制的 `x-figura-latest-mcp` 响应头会被渲染成工具输出文本里的 `notice`；不在 Claude Code 下运行时 initialize 也声明 `experimental: {"claude/channel": {}}`；启动时 spawn `ps` 读父进程链；工具结果原样回显假 API 的 JSON，输出形态由服务端决定。
- (3) 未实测：真实 Figura API、真实 `fig_` 令牌、channel 事件流（需要触达 fig 加真实 API）、`figura_save_inspiration` 文件上传、App Store 发布工具。
- (4) 未上报：判定为 clean，且 npm 元数据没有 `repository` 字段。

**判定：clean (probed)。** 纯 stdio 的 Figura MCP 服务器：71 个工具，Bearer 令牌来自环境变量或 `~/.figura/config.json`，出站只去配置的 Figura API 地址，0 个监听端口，无遥测，未向 HOME 写文件。
