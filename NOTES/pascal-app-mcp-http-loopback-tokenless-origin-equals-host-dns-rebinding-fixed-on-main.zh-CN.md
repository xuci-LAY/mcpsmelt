# `@pascal-app/mcp` 1.1.6：无令牌回环 HTTP 放行与 Host 相同的外部 Origin，DNS 重绑定可触达 89 个场景工具（1,540/周）

**结论。** `@pascal-app/mcp` 1.1.6（npm；MIT；**周下载 1,540**，2026-12-21 至 12-27，2026-12-29 查询；仓库 `pascalorg/editor` 的 `packages/mcp` 目录，27,087 star、63 个 open issue、最后推送 2026-12-29、有 SECURITY.md）是 Pascal 3D 编辑器的 MCP server。默认 stdio；显式 `--http` 监听 `127.0.0.1:3917`、无令牌。其 HTTP 守卫会拒绝外部 `Origin`，但同样放行与请求 `Host` 相同的 `Origin`，且从不校验 `Host` 本身。恶意网页把自己的域名解析到 127.0.0.1（DNS 重绑定）后，发出的 `Host: evil.example:3917` 与 `Origin: http://evil.example:3917` 彼此一致，于是 `initialize`、`tools/list`、`tools/call` 全部无凭据成功。上游已在 `main` 修复（PR #1482，2026-12-26 合并），但尚无 npm 版本带上该修复。

**实测（2026-12-30，vm linux x86_64，node v24.24.0，清空代理，`HOME=/tmp/c331/home`，cwd `/tmp/c331/ws`）。**

| 检查 | 观察 |
|---|---|
| 包 | 1.1.6，2026-11-17T19:01:34Z 发布（24 个版本，首个 2026-05-10）；MIT；tarball 924,579 B，shasum `68a76b98d667c4a0bc3507ea3805ba55d26ab443`，298 个文件；维护者 `aymericr`、`wass08`；bin `pascal-mcp -> dist/bin/pascal-mcp.js`；依赖 `@modelcontextprotocol/node ^2.1.2`（解析为 2.1.3）、`@modelcontextprotocol/server ^2.4.0`、`@hono/node-server`，peer `@pascal-app/core` |
| 静态监听/鉴权 | `dist/transports/http.js` L4 `DEFAULT_HOST = '127.0.0.1'`，L30-32 `!(isLoopbackHost(host) || authToken)` 即抛错，L111 `httpServer.listen(port, host)`；`dist/bin/pascal-mcp.js` 参数 `--stdio`（默认）、`--http`、`--port` 3917、`--host` 127.0.0.1、`--auth-token`、`--cors-origin`（可重复） |
| 静态守卫 | `http.js` L137-177 `createHttpGuard`：`if (origin && !isOriginAllowed(origin, req.headers.host, allowedOrigins))` → 403 `origin_not_allowed`；没有 `Host` 检查；可选 bearer / `x-pascal-mcp-token`（timingSafeEqual）；按 socket 地址限速 120 次/分；L189-201 `isOriginAllowed` = 回环主机名 或 `Origin === http(s)://<requestHost>` 或 在 `--cors-origin` 中；L75-80 `new NodeStreamableHTTPServerTransport({...})` 未传任何 host 校验选项，而 SDK 2.1.3 自带 `hostHeaderValidation()`/`localhostHostValidation()` |
| A：`--http --port 39451` | `ss` → `127.0.0.1:39451`；`/health` → 404（仅设了 `PASCAL_INSTANCE_ID` 才有） |
| ├ `POST /mcp initialize`，`Origin: http://evil.example`，`Host: 127.0.0.1:39451` | **403** `{"error":"origin_not_allowed"}`；预检 `OPTIONS` 同样 403 |
| ├ `POST /mcp initialize`，`Origin: http://evil.example:39451`，`Host: evil.example:39451` | **200**，`text/event-stream`，下发 `mcp-session-id` |
| ├ `POST /mcp initialize`，无 `Origin`，`Host: evil.example:39451` | **200** + 会话（Host 头从不校验） |
| ├ `POST /mcp initialize`，`Origin: http://localhost:3000` | 200（任意回环 Origin 都放行） |
| B：端口 39452 复现重绑定形态（所有请求 `Origin: http://evil.example:39452` + `Host: evil.example:39452`） | `initialize` 200 → `notifications/initialized` → `tools/list` 200：**89 个工具**（含 `get_scene`、`export_json`、`export_glb`、`save_scene`、`delete_node`、`clear_scene`、`delete_scene`、`rename_scene`、`author_scene`、`apply_patch`、`run_batch`）→ `tools/call get_scene` 200，返回默认 site 节点 JSON，全程未带凭据 |
| C：`--host 0.0.0.0` 不带令牌 | 退出 1：`HTTP transport on a non-loopback host requires PASCAL_MCP_HTTP_TOKEN or authToken` |
| D：`--host 0.0.0.0 --auth-token …` | `ss` → `0.0.0.0:39454`；无令牌 / 错 bearer / `GET /health` → **401** `{"error":"unauthorized"}`；正确 bearer 或 `X-Pascal-MCP-Token` → 200 |
| E：`--cors-origin https://ok.example` | `Origin: https://ok.example` → 200 且 `Access-Control-Allow-Origin: https://ok.example`；`Origin: http://evil.example` + `Host: evil.example:39455` → 403（Origin 没带端口；带上端口同一服务即 200）；无 `Origin` → 200 |
| F：默认 stdio | `initialize` → `pascal-mcp-server 1.1.6`，协议 2025-06-18；无监听 |
| 清理 | 每个 server 均 SIGTERM；`ss` 回到基线 19 个端口 |

**出处。** npm 1.1.6 tarball → `dist/transports/http.js` L137-201（`createHttpGuard`、`isOriginAllowed`）与 `dist/bin/pascal-mcp.js` L67-85。上游 `main` 在 PR `pascalorg/editor#1482` "[Security] Security hardening for Pascal Editor"（2026-12-26T22:59:32Z 合并，commit `7579cbf36d`）改动了 `packages/mcp/src/transports/http.ts`：`createHttpGuard` 开头新增 `if (!(options.authToken || isHostAllowed(req.headers.host, allowedOrigins)))` → 403 `host_not_allowed`，PR 表格写着 "MCP | Medium | A web page could reach a tokenless local HTTP server through DNS rebinding | Without a token, only requests addressed to a loopback name are answered"。`main` 的 `packages/mcp/package.json` 仍是 1.1.6，npm `latest` 也是 1.1.6（registry 修改时间 2026-11-17），修复尚未发版。

**备注。** （1）判定针对已发布的 1.1.6；`main` 上上述重绑定形态会得到 403 `host_not_allowed`（据 diff 读取，未实跑）。（2）SECURITY.md 要求只走私下渠道（优先 GitHub PVR，或 `security@pascal.app`）；项目邮箱不可用，提醒草稿在 `tmp/c331_pascal_mail_draft.txt`——只需告知 #1482 修掉的问题仍存在于 npm 发布版。（3）观察项（非本条缺陷）：`--cors-origin` 默认 `[]` 遮蔽了 `PASCAL_MCP_HTTP_ORIGINS` 环境变量回退（`options.allowedOrigins ?? envAllowedOrigins()`）；`/health` 仅在设 `PASCAL_INSTANCE_ID` 时存在，且带令牌时同样要令牌；任意 `http://localhost:<端口>` Origin 都信任；限速 120 次/分按 socket 地址计。（4）未做：真实浏览器重绑定、任何写入型工具调用、`@pascal-app/cli` 的编辑器连接器、Windows/macOS、Node 22.x、托管版 `editor.pascal.app`。

**判定：finding (low)**——已发布的 `@pascal-app/mcp` 1.1.6 无令牌回环 HTTP 放行与 Host 相同的外部 Origin，DNS 重绑定可拿到含写操作的 89 个工具；上游 PR #1482 已在 `main` 修复，待 npm 发版。仅私下披露。

**证据。** `findings/pascal-app-mcp.transport.txt`；探针 `tmp/c331/probe.py`、`tmp/c331/probe2.py`，输出 `tmp/c331/probe_out.txt`、`tmp/c331/probe2_out.txt`；静态 `tmp/c331_http_main.ts`，安装副本 `/tmp/c331/app/node_modules/@pascal-app/mcp/`；元数据 `tmp/c331_reg.json`、`tmp/c331_repo.json`、`tmp/c331_SECURITY.md`、`tmp/c331_issue_1482.json`。