# mcp-server-docker 1.0.0 — npm 包本体是纯 stdio 的 docker exec 封装，但自带的 Docker 部署配方把它放在一个无鉴权、全网卡监听的 supergateway（root + docker.sock）后面（finding，low）

**判定：** finding（low）—— 在 Node 22.24.0（Linux）上探测。npm 入口本身是纯 stdio MCP 服务（只有 1 个工具 `run_command` → `docker exec <容器> sh -c <命令>`），不监听端口、不访问文件系统、不在宿主机起 shell。缺陷在同包自带的部署配方（README、随包发布的 `mcp-config.json`、仓库里的 `Dockerfile`/`CONFIG.md`/`.env.example`）：它让用户在挂着 `/var/run/docker.sock`、以 root 运行的容器里用 `npx -y supergateway --stdio … --port 3000` 包一层，并把 `3001:3000` 发布到宿主机。supergateway 默认监听**所有网卡且不设 API key**；本地复现：`LISTEN *:8412`，无凭据 `GET /sse` → 200。任何能连到该端口的人都能拿到一个会话，用唯一工具在允许的容器里执行任意 shell 命令。仓库无 SECURITY.md、PVR 关闭 → 公开提 issue。

## 包信息

- npm `mcp-server-docker` 1.0.0 —— “MCP server for executing commands in Docker containers”。MIT（package.json；tarball 与仓库均无 LICENSE 文件）、ESM、bin `mcp-server-docker` → `dist/index.js`、main `dist/index.js`；依赖 `@modelcontextprotocol/sdk` ^0.6.0、`dotenv` ^16.4.5、`express` ^4.18.2、`uuid` ^9.0.1（后两者在 `dist/index.js` 中未被 import）；仅 1 个版本，2025-06-15T22:10:48Z 发布；7 个文件、解包 16,299 B（`dist/index.js` 6,238 B、map 5,140 B、README 3,307 B、package.json 1,248 B、`mcp-config.json` 196 B、`.d.ts` 66 B + map 104 B）；tarball 5,501 B，sha1 `41f36512c415597f3593cd7dd85ae7ae8a3c21ac` = dist.shasum，sha256 `36f7db0cda0209414d95ee6cabf8124cc4af66f56103282dede1c51b4648afd3`。周下载 2026-12-25..31 = **426**（41/42/56/106/66/59/56）。
- 仓库 `adamdude828/mcp-server-docker`：公开、0 star、0 fork、`master`、GitHub 未识别许可证、has_issues true、未归档、created 2025-06-15T21:10:55Z、pushed 2025-06-15T23:54:17Z，树 16 项（`src/index.ts` 5,951 B、`Dockerfile`、`CONFIG.md`、`.env.example`、`test-mcp.js`、3 个 workflow、`mcp-config.json`；**无 docker-compose.yml**、无 LICENSE）。无 SECURITY.md（根/.github 404），**PVR enabled=false**。issue/PR 共 5 条：#1/#3 已关 PR、#2 已关 issue（“本意是 sse 服务，但想用 npx 跑”）、#4 open “Can't build”、#5 open 垃圾推广。无既有条目覆盖本报告。

## 传输面（npm 包本体）

- **纯 stdio**：`new Server({name:"mcp-server-docker", version:"1.0.0"})` + `StdioServerTransport`（`dist/index.js`）。6,238 B 的 bundle 里没有 `listen`/`createServer`/express/SSE/WebSocket/fetch；探测期间 `ss` 始终 19。
- import 时即执行 `dotenv.config()`：进程 cwd 下的 `.env` 可设置 `ALLOWED_CONTAINERS`、`DEFAULT_SERVICE`、`COMMAND_TIMEOUT`。
- 配置：`ALLOWED_CONTAINERS` 为 “service:container,…” 映射（去空白）；为空时向 stderr 打印警告并回退到 `{"laravel_app":"laravel_app_dev"}`。`DEFAULT_SERVICE` 默认 `laravel_app`，`COMMAND_TIMEOUT` 默认 300000 ms。
- **run_command**：`spawn("docker", ["exec", containerName, "sh", "-c", command])` —— 宿主机不起 shell，容器名只取自白名单映射；不在白名单的 `service` 在 spawn 前就抛错。容器内 `sh -c` 是工具公开用途（README：“不做命令过滤，依赖容器隔离”）。超时只 `kill` docker CLI，容器内进程继续跑。stdout/stderr 拼成文本结果并附 `Exit code: N`。
- 未知工具 → 抛 Error → JSON-RPC `-32603`；缺 command → `-32603 Command is required`；无 docker → `-32603 Failed to execute command: spawn docker ENOENT`；`service:"db"` → `-32603 Service 'db' is not allowed. Allowed services: laravel_app`。唯一工具无 annotation/title。resources/prompts/resourceTemplates → `-32601`。
- **随包 `mcp-config.json`**：`{"mcpServers":{"docker-runner":{"url":"http://localhost:3000","transport":"sse"}}}` —— 指向包本身从不提供的 SSE 地址。

## 部署配方（缺陷所在）

- README “As a Docker Service” 让用户写 `build: ./mcp-server-docker`、挂 `/var/run/docker.sock`、`ports: "3001:3000"  # Expose MCP server`、`PORT=3000`、`DEFAULT_SERVICE=app`。仓库 `Dockerfile`：`FROM node:20-alpine`、装 docker-cli、`EXPOSE 3000`、`USER root`（为访问 docker socket）、`ENTRYPOINT ["npx","-y","supergateway","--stdio","node /app/dist/index.js","--port","3000"]` —— 没有 `--host`、没有 API key、版本不锁定（`npx -y` 永远拉最新）。`CONFIG.md` 把 `PORT` 写成 supergateway 端口，`.env.example` 也设 `PORT=3000`。
- **本地复现**（`tmp/c476/sg_evidence.txt`，Node 22.24.0，2027-01-02 由 `npx -y supergateway` 解析到的 4.5.0，参数形式与 Dockerfile 相同，端口 8412 代替 3000）：`ss -ltnpH` → `LISTEN *:8412`；stderr 警告 `No API key is set, so anyone who can reach port 8412 on this machine (the gateway listens on every network interface) can use the MCP server. Set --apiKey or SUPERGATEWAY_API_KEY … or --host …`；无凭据 `GET http://127.0.0.1:8412/sse` → `HTTP/1.1 200 OK`、`Content-Type: text/event-stream`、`event: endpoint / data: /message?sessionId=<uuid>`。`POST /mcp` 为 404 —— 网关默认 SSE，与随包 `mcp-config.json` 吻合。
- **后果**：按包自带配方部署，得到的是一个无鉴权、全网卡可达的 MCP-SSE 端点（README 示例映射到宿主机 3001），外层是 root 且握着 Docker socket 的容器。任何可达客户端都能开会话、调 `run_command`，在 `ALLOWED_CONTAINERS` 列出的容器（默认 `laravel_app_dev`，按 `.env.example` 通常含 app/db/redis）里执行任意 `sh -c` 命令。整条链路没有任何 API key、Host/Origin 校验或按客户端鉴权。发布日（2025-06-15）当时的 supergateway 默认绑定未验证，但当前不锁版本的配方实测如此。
- **建议修法**：ENTRYPOINT 加 `--host 127.0.0.1`（或不要把端口发布到回环之外），要求设置 `SUPERGATEWAY_API_KEY` 并在文档写明请求头，锁定 `supergateway@<版本>`，去掉 `USER root`（改非 root + 仅限白名单容器的 socket 代理），并修正随包 `mcp-config.json`（`npx` 用 stdio，或写真实网关地址 + 鉴权）。

## 动态探测（stdio 入口，SDK 客户端）

- Node 22.24.0、`@modelcontextprotocol/sdk` 1.32.3 `Client` + `StdioClientTransport`，env `{PATH, HOME:/tmp/c476_fakehome}`，stderr 管道（`tmp/c476/proj/probe476.mjs` → `tmp/c476/proj/probe_a.json`，调用表 `/tmp/c476_calls.json`）。沙箱无 docker，未触碰任何容器。stderr 4 行：无 ALLOWED_CONTAINERS 警告、`MCP Server Docker started`、`Default service: laravel_app`、`Allowed containers: laravel_app`。
- serverInfo `mcp-server-docker` 1.0.0；`tools/list` → **1 个工具** `run_command` {command 必填, service}，描述 51 字符，**0/1 annotation、无 title**。
- 调用：`{}` → `-32603 Command is required`；`{command:"echo hi"}` → `-32603 spawn docker ENOENT`；`{service:"db"}` → `-32603 Service 'db' is not allowed. Allowed services: laravel_app`；`{service:"toString"}` → 通过白名单查找（继承自 `Object.prototype.toString`）后同样停在 `spawn docker ENOENT`；未知工具 → `-32603 Unknown tool: does-not-exist`。resources/prompts → `-32601 Method not found`。

## 观察项（不算缺陷）

- 白名单查找 `ALLOWED_CONTAINERS[targetService]` 是普通对象：`service:"toString"`/`"constructor"` 能过检查，但容器名变成函数源码字符串作为一个 argv 传给 `docker exec`，不可能是真实容器；建议 `Object.hasOwn`/`Map`。
- 超时只杀 docker CLI，容器内命令继续运行。
- `express`、`uuid` 声明了但未使用；`dotenv.config()` 读 cwd 的 `.env`；README 自称 “Minimal dependencies and secure by design”，但默认白名单静默放行 `laravel_app_dev`。
- `test-mcp.js` 和 README 片段引用了仓库里不存在的 `docker-compose.yml`（构建问题已有 open #4）。

## 方法备注

- npm 元数据 `tmp/c476/meta/m_mcp-server-docker.json`、tarball `tmp/c476/tz.tgz`、解包 `tmp/c476/x/package/`；下载 `tmp/c476/dl.json`（2026-12-25..31，7 天合计 426）。
- GitHub 证据 `tmp/c476/gh/`（repo/issues/pvr/tree/package.json/src/index.ts/Dockerfile/CONFIG.md/.env.example/test-mcp.js/mcp-config.json，缺 SECURITY.md 的 404 响应体亦存）。
- 探针工程 `tmp/c476/proj/`（独立 `node_modules` 60 MB，含 SDK 1.32.3 与仅为观察默认绑定而装的 `supergateway@4.5.0`）；网关证据 `tmp/c476/sg_evidence.txt`。
- 未覆盖：真实 Docker daemon/真实容器、2025-06-15 当时的 supergateway 版本、Node 20/24、Windows/macOS。
