# @gremlin/mcp-server 4.0.0 — 双入口（stdio API Key `build/main.mjs`、托管无状态 Streamable HTTP OAuth `build/http.mjs`），仅服务 MCP 2026-07-28 修订，按来源的凭证校验限流信任客户端自报 `X-Forwarded-For` — finding (low)

2027-01-02 实测 npm `@gremlin/mcp-server@4.0.0`：tarball 656,395 B（sha1 `44c5ea3b…` = shasum，sha256 `0626b9ba…`），5 个文件、解包 3,546,928 B，Apache-2.0，首发 2026-05-08，4.0.0 发布于 2026-12-11T19:16:22Z，周下载 2026-12-25..31 = 149。上游 `gremlin/mcp` 公开、6 star、Apache-2.0、main `bd93a0b6…`（2026-12-18），无 `SECURITY.md`，PVR 关闭，且 **GitHub Issues 已禁用**（`POST /repos/gremlin/mcp/issues` 返回 HTTP 410 "Issues has been disabled in this repository"；`has_issues=false`、`has_discussions=false`），因此本缺陷只入账、不发公开 issue；草稿留在 `tmp/c500/m/issue_body.md`，未对外发送。

## 是什么

Gremlin 可靠性测试 MCP 服务，包内两个独立打包入口、认证模型刻意分开：

- `build/main.mjs`（bin `mcp-server`，1,704,929 B）——stdio，必须设 `GREMLIN_API_KEY`，向 `GREMLIN_SERVICE_URL`（默认 `https://api.gremlin.com/v1`）发 `Authorization: Key <api key>`。实测 mock API 收到 `GET /v1/teams` 带 `Key test-key-123`。
- `build/http.mjs`（1,804,094 B）——托管 Streamable HTTP，逐用户 OAuth Bearer（`gremlin_oat_…`），每个请求以服务端自己的 client_id/secret 走 RFC 8693 令牌交换后再调用 API，不落盘、不跨请求留存；缺 `GREMLIN_MCP_RESOURCE_URL` / `GREMLIN_MCP_OAUTH_CLIENT_ID` / `GREMLIN_MCP_OAUTH_CLIENT_SECRET` 拒绝启动。

两者只讲 MCP 修订 **2026-07-28**（无 `initialize` 握手，请求带 `params._meta` 信封）。stdio 实测：`initialize` 带 `2025-06-18` → `-32022` "Unsupported protocol version: 2025-06-18"（`data.supported=["2026-07-28"]`）；`2099-01-01`、缺 `_meta` 同样 `-32022`。依赖：`@modelcontextprotocol/server ^2.4.0`、`@modelcontextprotocol/node ^2.1.2`、`zod ^4.6.7`、`@isaacs/ttlcache ^1.1.1`；Node ≥ 22.15。

## 工具（stdio `tools/list`，23 个）

19 个只读工具（`list_services`、`get_service_dependencies`、`get_service_status_checks`、`list_service_risks`、`get_reliability_report`、`get_reliability_experiments`、`get_recent_reliability_tests`、`get_current_test_suite`、`get_pending_test_runs`、`list_teams`、`get_team`、`get_pricing_report`、`get_client_summary`、`get_attack_summary`、`get_container`、`match_containers`、`list_container_label_keys`、`search_gremlin_api`、`read_gremlin_api`），外加 `run_reliability_test`（destructive/openWorld）与 `create_gremlin_api`、`update_gremlin_api`、`delete_gremlin_api`（destructive/openWorld）。注解带 `readOnlyHint`/`destructiveHint`/`idempotentHint`/`openWorldHint`；`read_gremlin_api` 标只读但 `openWorldHint: true`。`tools/call` 未知工具 → `-32602`。

## 托管 HTTP 面（本地实跑，Node 22.24.0，mock 授权服务器对所有交换回 `400 invalid_grant`）

- **监听**：`httpServer.listen(config.port)` 不传 host → `ss` 显示 `*:5390`（全网卡双栈）。无 `HOST` 选项；`PORT` 默认 8080；Dockerfile `EXPOSE 8080`，`make docker-run` 直接 `-p 8080:8080`。
- **路由**：`GET /.well-known/oauth-protected-resource` → 200，`Access-Control-Allow-Origin: *`、`Cache-Control: public, max-age=3600`（POST → 405 `Allow: GET`，带尾斜杠 → 404）；`/healthz` 任意方法（含 POST）都 200 `{"status":"ok"}`、无鉴权；其余路径 404；`/mcp` 走鉴权链。
- **`/mcp` 鉴权链**：无 `Authorization` 或 Bearer 不以 `gremlin_oat_` 开头 → 401 `-32001` "Authentication required"，带 `WWW-Authenticate: Bearer resource_metadata="…/.well-known/oauth-protected-resource", scope="gremlin:full"`（不触发交换）；前缀正确但令牌无效 → 发起 RFC 8693 交换，失败 401 `invalid_token`；同一来源的新凭据过多 → 交换前直接 429 `Retry-After: 60`。交换体含 `grant_type=…token-exchange`、`subject_token=<客户端令牌>`、`resource=GREMLIN_API_RESOURCE_URL`，`Authorization: Basic`。
- **Origin 门**：带 `Origin: https://evil.example` → 在鉴权**之前**就 403 `{"code":-32000,"message":"Origin not allowed"}`（带不带令牌一样）；不带 `Origin` 放行（文档写明给非浏览器调用方）；`/mcp` 无 CORS 响应头，`/.well-known` 是唯一开 CORS 的路由。
- **缺陷（low）——按来源校验限流信任客户端自报 `X-Forwarded-For`。** `sourceKey()` 取 `X-Forwarded-For` 中最右一个“全球可路由”跳，不校验它是否由前置代理写入；`isRoutable()` 是私网黑名单，任意非 IP 字符串都能当 key。把上限调到 3（普通）/5（受信，`GREMLIN_MCP_TRUSTED_SOURCE_CIDRS=160.79.104.0/21`）实测：固定 `X-Forwarded-For: 203.0.113.10` → `[401,401,401,429]`；轮换 `203.0.113.11–15` → 五个 401、五次交换；非 IP 的 `not-an-ip-0/1` 各自新桶；伪造受信段 `160.79.104.7` 与 `160.79.104.99` 各得 `[401×5,429]`（拿到 3000/min 受信额度而非 60）；`10.1.2.3` 被跳过回落 socket 地址。mock 授权服务器共收到 23 次令牌交换 / 26 次 `/mcp` 请求——凡未被 429 的都打到了授权服务器。`make docker-run` 与直连 VPS 均无前置代理，可被直接利用。草稿见 `tmp/c500/m/issue_body.md`（Issues 被禁用，未发）。
