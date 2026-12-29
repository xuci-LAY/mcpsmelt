# `@vuetify/mcp` 0.12.3：可选 HTTP MCP server 默认只绑回环、外部 Origin 一律 403，`/one` 的 One 工具要先过 OAuth bearer 闸门（4,886/周）

**结论。** `@vuetify/mcp` 0.12.3 是 Vuetify 官方的 MCP server（npm；MIT；2025-05-08 起 29 个版本，0.12.3 于 2026-12-29 发布；tarball sha256 `ea6814c1…`，97 个文件，解包 613,373 B；bin `mcp` → `bin/cli.js`；仓库 vuetifyjs/mcp，116 star，无 SECURITY.md）。默认 stdio；只有加 `--transport http` 才开端口，此时默认 `localhost`（端口 3000、路径 `/mcp`），任何不在白名单的 `Origin` 在路由前直接 403，CORS 只回显允许的 Origin，`/one` 上的 `initialize`、`tools/list` 和 Vuetify One 工具调用必须带 bearer。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；npm tarball 装进 `/tmp/c319/app`）。**

| # | 操作 | 结果 |
|---|---|---|
| A | `dist/index.js --transport http --port 7391`（默认 host `localhost`、路径 `/mcp`） | 日志 "MCP Server listening on http://localhost:7391/mcp (public) and /one (OAuth)"；`ss` → 只有 `127.0.0.1:7391`；LAN 地址 → connection refused |
| B | `POST /mcp` `initialize` 配不同 `Origin` | 无 Origin → 200 SSE `initialize` 结果（`protocolVersion 2025-03-26`）；`http://localhost:5173`、`http://127.0.0.1:9999` → 200 并回显匹配的 `Access-Control-Allow-Origin` + `Vary: Origin`；`http://evil.example`、`null`、`http://sub.localhost:5173`、`https://mcp.vuetifyjs.com.evil.example` → **403** `Forbidden`，无 ACAO；`https://claude.ai`、`https://cursor.com`、`https://mcp.vuetifyjs.com` → 200 回显（文档写明的客户端来源） |
| C | 预检 / 路由 | `OPTIONS /mcp` localhost Origin → 204 回显 + `Allow-Methods GET, POST, OPTIONS`；evil Origin → 403；`Host: evil.example`（无 Origin）→ 200（不校验 Host）；`GET /` → 200 信息 JSON；`GET /health` → 200；`GET /mcp` → 405（无状态只收 POST）；`GET /nope` → 404；畸形 JSON → 400 纯文本 `Bad Request - Invalid JSON` |
| D | `/one` OAuth 闸门（无 token） | `initialize` → **401** + `WWW-Authenticate: Bearer resource_metadata="https://mcp.vuetifyjs.com/.well-known/oauth-protected-resource/one"`；`tools/list` → 401；`tools/call get_all_bins`（One 工具）→ 401；`tools/call get_feature_guides`（公开工具）→ 200（与 `/mcp` 相同） |
| E | `/one` 带 `Authorization: Bearer bogus-token-c319` | `initialize` / `tools/list` → 200（38 个工具，全部有注解）；`tools/call get_all_bins` → 200 `{"text":"Invalid Token","isError":true}` —— 本地不信任 token，由上游 API 拒绝 |
| F | 公开 `/mcp` | `tools/list` → 28 个工具，全部有注解；`tools/call get_feature_guides` → 200；`tools/call get_all_bins` → `Tool get_all_bins not found`；`/one` 的 `.well-known` 文档 → 200 JSON，带 evil Origin → 403；`/one/authorize` → 302 跳 `https://api.vuetifyjs.com/oauth/authorize` |
| G | `--transport=http --port=7392 --host=0.0.0.0` | `ss` → `0.0.0.0:7392`；LAN `initialize`（无 Origin）→ 200；LAN 带 `Origin: http://evil.example` → **403**；允许的 Origin 仍只回显自己 |
| H | 清理 | 两个实例全部 kill；`ss -ltnpH` 回到 19 |

**出处。**

- `dist/index.js:18-20,59`：默认 `transport=stdio`、`port=3000`、`host='localhost'`、`path='/mcp'`；只有 `--transport http` 才走 HTTP。
- `dist/transports/http.js:52` `httpServer.listen(port, host)`；`:154` 所有路由前的 Origin 校验；`:160-168` OPTIONS 只对允许的 Origin 回显；`:251-260` `/one` 401 + `WWW-Authenticate`；`:311-330` `requiresBearerItem` = `initialize` | `tools/list` | One 工具调用；`:349-356` token 取自 `X-Vuetify-Api-Key` 或 `Authorization: Bearer`。
- `dist/transports/origin.js:1-40`：允许 = `EXTRA_ORIGINS`（claude.ai、claude.com、cursor.com）∪ http/https 的 `localhost|127.0.0.1|::1|[::1]` ∪ `MCP_SERVER_URL` 的 origin（默认 `https://mcp.vuetifyjs.com`）。
- README：托管 `/mcp` 无需登录；`/one` 用 Vuetify One OAuth；自托管示例里出现 `--host=0.0.0.0`。

**备注。**

- （1）判为 clean：默认只绑回环（LAN 被拒），Origin 校验在路由前硬 403（含 `null`、子域与后缀伪装），CORS 从不输出 `*` 也不回显外部 Origin，`/one` 闸门 fail-closed（401 + OAuth 资源元数据）。
- （2）观察项而非 finding：不校验 `Host`（`Host: evil.example` → 200），但浏览器跨源仍被 Origin 校验挡住；`/one` 上公开工具无 token 也能调用（它们在 `/mcp` 本来就不鉴权）；`Authorization: Bearer <任意值>` 能过本地闸门，只在调用时被上游 API 拒绝；`--host 0.0.0.0` 会在无鉴权下暴露公开文档工具（自托管选择，与托管 `/mcp` 同一批工具）；限流器信任 `X-Forwarded-For` 但 CLI 没有接入。
- （3）同 scope 还有子命令包装：`bin/cli.js` 把未知子命令转给 `npx @vuetify/mcp-cli@^1`（未测）。
- （4）未实测：真实浏览器、真实 Vuetify One OAuth 流程（打 `api.vuetifyjs.com`）、stdio 模式、自定义 `--path`、`MCP_SERVER_URL` 覆盖、Windows/macOS、Node 18–22、0.12.3 之后的 `master`。

**判定：clean (probed)。** `--transport http` 默认绑 `localhost`，外部/`null` Origin 一律 403 只回显允许的来源，公开 `/mcp` 只放带注解的文档类工具，`/one` 的 `initialize`、`tools/list` 与 One 工具调用前有 401 + OAuth 资源元数据闸门。

**证据。** `findings/vuetify-mcp.transport.txt`；探针 `tmp/c319_probe.py`，输出 `tmp/c319_probe_A.txt`、`tmp/c319_probe_B.txt`；运行日志 `/tmp/c319/run/{A,B}.log`；包 `/tmp/c319/v/pkg/package/`；安装副本 `/tmp/c319/app/node_modules/@vuetify/mcp/`。