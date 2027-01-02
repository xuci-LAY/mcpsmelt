# @offorte/mcp-server 4.1.0 — 默认 stdio 的 Offorte 报价单服务；可选 Streamable HTTP 模式默认即锁死（clean，已探测）

**判定：** clean（probed）——在 Node v24.24.0（Linux）上以解包后的 npm tarball 对带日志的 mock Offorte API 实测。未发现缺陷。默认传输为 stdio，缺凭据拒绝启动；可选 HTTP 模式（`TRANSPORT_TYPE=httpStream`）默认绑定 `localhost`（127.0.0.1），每条请求必须带 `Authorization: Bearer ofk_…` + `X-Offorte-Account` 或使用单账号 env key，在 localhost 或单账号模式下拒绝非回环页面来源，在 localhost 校验 `Host`，CORS 从不回显非回环 Origin，请求体上限 1 MiB 且拒收批量；出站请求把 API 主机钉死在 https（http 仅回环），不跟随重定向，逐段校验路径。

## 是什么

- npm `@offorte/mcp-server` 4.1.0 — "Offorte MCP Server"：创建、发送与跟踪报价单（33 个工具）。MIT；ESM；bin `offorte-mcp-server` → `dist/server.js`；main `dist/server.js`；engines node >=24；依赖 `zod` 4.6.7、`hono` 4.13.19、`axios` 1.22.0、`outdent` 0.8.0、`@hono/node-server` 2.1.8、`@modelcontextprotocol/hono` 2.0.2、`@modelcontextprotocol/server` 2.4.0。自 2025-05-24T04:34:10Z 起 16 个版本；4.1.0 发布于 2026-12-24T10:36:06Z；11 个文件、解包 278,330 B（`dist/server.js` 10,072 B、`dist/library.js` 478 B、`dist/chunk-LVS6QQPT.js` 70,953 B、README 21,142 B）；tarball 64,949 B，sha1 `5c1dad18…` = dist.shasum，sha256 `82f4bacd…`。
- 周下载 2026-12-25..31 = **385**（76/54/59/50/62/66/18）。
- 仓库 `offorte/offorte-mcp-server`：公开、MIT、5 star、5 fork、`main`、has_issues true、未归档、创建 2025-05-14T15:04:01Z、推送 2026-12-24T10:30:21Z、树 110 项（含 `test/contract/*.test.ts` 与 `mock-api.ts`）；无 `SECURITY.md`（根与 `.github/` 均 404）、PVR 关闭；19 条 issues/PR 全部是已关闭的 PR（最近 #18 输入更严 + API 大小限制、#16 工具标签 + 小加固、#14/#15 不再读 `.env` 并校验 API host），0 条 open。

## 传输面

- **默认 stdio。** `TRANSPORT_TYPE` 默认 `stdio`；`sse` 已弃用，打印警告后转为 `httpStream`（`/sse` 端点已删除）。stdio 模式必须同时设置 `OFFORTE_ACCOUNT_NAME` 与 `OFFORTE_API_KEY`，否则 exit 1；只设其一也 exit 1。
- **HTTP 可选**（`TRANSPORT_TYPE=httpStream`）：仅 `POST /mcp` 一个路由，无状态（`@modelcontextprotocol/server` 的 `createMcpHandler`），另有免鉴权的 `GET /health`（"✓ Ok"）、`GET /ping`（"pong"）、`GET /ready`（`{"status":"ready"}`，停机时为 503）。`GET`/`DELETE /mcp` → 405 带 `Allow: POST`。
- **监听地址**：`HOST` 默认 `localhost` → 实测只 `LISTEN 127.0.0.1:9434`（`[::1]:9434` 拒连）；`PORT` 默认 3000。容器场景文档建议 `0.0.0.0`。
- **入站鉴权**：按请求模式（未设 env 凭据）要求 `Authorization: Bearer ofk_<key>`（正则 `^Bearer\s+(ofk_\S+)$`）**且** `X-Offorte-Account` 匹配字母/数字/连字符，否则 401 + `WWW-Authenticate: Bearer`。单账号模式（设 env 凭据）遇到任何 `Authorization` 或 `X-Offorte-Account` 头直接 400（"This server runs in single-account mode. Remove the … header."）。鉴权在读 body 之前。
- **Host / Origin / CORS**：host 为回环或单账号模式时启用 `localhostOriginValidation`；回环时启用 `hostHeaderValidation`（localhost 名 + `ALLOWED_HOSTS`）。`hono/cors` 只对回环 Origin 回显；暴露 `Mcp-Session-Id`、`WWW-Authenticate`；允许 `Authorization`、`Mcp-Session-Id`、`Mcp-Protocol-Version`、`X-Offorte-Account` 等。`/mcp` 响应带 `Cache-Control: no-store`。
- **限额**：请求体上限 1,048,576 B → 413；JSON 数组批量 → 400；头/请求/应答超时 10 s / 60 s / 120 s；100 连接；`maxToolInputElements` 20,000。
- **出站**（`chunk-LVS6QQPT.js`）：`OFFORTE_API_HOST` 必须 https（http 仅 localhost/127.0.0.1/[::1]）且无 userinfo，默认 `https://gateway.offorte.com/api/v2/`；账号名正则校验；路径基于账号前缀拼接，拒绝带协议（`//…`、`x:`）、点段（含 `%2e`）以及不以账号前缀开头的 URL；`pathSegment` 在原始与解码文本中拒绝 `/`、`\`、`.`/`..` 后 `encodeURIComponent`；只用 `Authorization: Bearer`，`maxRedirects: 0`，应答上限 10 MB、请求体上限 5 MB、30 s 超时、`User-Agent: offorte-mcp-server/<version>`。

## 工具与实测（Node v24.24.0）

- stdio 无凭据：exit 1，stdout 0 B，stderr 一行 "Invalid environment variables: stdio mode needs OFFORTE_ACCOUNT_NAME and OFFORTE_API_KEY."。stdio 带凭据：stdout 正好 2 行 JSON-RPC（initialize、tools/list），stderr 0 B；33 个工具；未先调 `get_initial_context` 就调工具 → isError "Initial context has not been set."。
- HTTP 按请求模式（`HOST=127.0.0.1 PORT=9431`，`OFFORTE_API_HOST=http://localhost:9412/api` mock）：无鉴权 → 401 + `WWW-Authenticate: Bearer`；只带 token 或 `X-Offorte-Account: bad/name` → 401；`Origin: http://evil.example` → 403 "Invalid Origin: evil.example"；`Host: evil.example` → 403 "Invalid Host: evil.example"；`Origin: http://localhost:5173` → 200 SSE，`access-control-allow-origin: http://localhost:5173`；带 evil Origin 的 `OPTIONS` → 403；缺 `Accept: application/json, text/event-stream` → 406；批量 → 400；1.1 MB 请求体 → 413；`GET /mcp` → 405。
- `tools/list` → **33 个工具，33/33 带 annotation**（18 个 `readOnlyHint: true`，9 个 `destructiveHint: true`，6 个两者皆非；均有 title 与 `outputSchema`）。
- 对 mock 的 `tools/call`：`get_account_users` → mock 记录 `GET /api/acme-co/account/users`、`Authorization: Bearer ofk_testkey123`、UA `offorte-mcp-server/0.0.0`；`get_proposal_details {proposal_id:12}` → `GET /api/acme-co/proposals/12/details/`；`search_proposals {"search":"a/b?c=../d&e"}` → `GET /api/acme-co/proposals/open/?query=a%2Fb%3Fc%3D..%2Fd%26e`（已编码）；`delete_proposal 5` → `DELETE /api/acme-co/proposals/5/`；`send_proposal 5` → `POST /api/acme-co/proposals/5/send/`；`contact_id: "7/../../x"` → 校验错误（须匹配 `/^\d+$/`），数字型 `contact_id` → 校验错误。

## 非回环模式

- `HOST=0.0.0.0` + 按请求凭据 + 未设 `ALLOWED_HOSTS`（9432 端口）：无鉴权 401；`Origin: http://evil.example` → 200、`Host: evil.example` → 200。README 已写明（"On another address, the server checks Host only when ALLOWED_HOSTS is set"；Origin 只在 localhost 或单账号模式下强制），CORS 仍不回显非回环 Origin，且每条请求仍必须带 `ofk_` key——属设计如此，未提 issue。
- `HOST=0.0.0.0` + 单账号 env key（9433 端口）：无鉴权 initialize → 200；带任何 `Authorization` 头 → 400；`Origin: http://evil.example` → 403；工具调用发出的是 env 的 `Authorization: Bearer ofk_envkey`。

## 观察项（未提 issue）

- README 明确警告：单账号模式下"Anyone who can reach the port acts as this account, so do not expose the port"。
- `/health`、`/ping`、`/ready` 免鉴权（只返回状态）。
- 直接运行 `dist/server.js`（未经 npm）时 `serverInfo.version` 为 `0.0.0`。
- 客户端请求 `protocolVersion` 为 `2025-03-26` 时被接受并回显（协商较宽松；README 只写 2026-07-28 与 2025-11-25）。
- 工具的多余未知参数会被 zod 静默剥离。

## 方法备注

- 解包 tarball 在 Node v24.24.0（engines node >=24）下 `npm install --omit=dev --registry=https://registry.npmjs.org/` → 26 MB `node_modules`；用 `env -i` 与假 HOME 启动。
- Mock Offorte API（`tmp/c478/proj/mock_api.py`）监听 127.0.0.1:9412，记录方法、路径、`Authorization`、`X-Offorte-Account`、UA 与请求体。
- 未使用真实 Offorte 账号或 API key，未访问真实网关。
