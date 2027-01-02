# @picsha-ai/mcp-server 2.5.2 — 纯 stdio 代理，22 个工具 + 3 个 prompt，finding (low)

**判定：finding (low)。** Picsha AI 素材库的本地 stdio 代理，做得比较扎实：22 个工具、3 个 prompt、无监听端口，使用统计可关闭且只报工具名/结果/耗时，不报参数。唯一缺陷：所有工具把 `id` 参数不经 `encodeURIComponent` 直接拼进 API 路径（源码 `src/index.ts:79,200,228,251,405,430,453,477,791`），`id` 里带 `/` 或 `..` 时会被 fetch 客户端当作相对路径解析，代理便带着运营者的 `Authorization: Bearer` 令牌对 API 主机上的其他路径发 GET/POST/DELETE。本地 mock 实测：`get_asset {"id":"a1/../../secret2"}` 使 mock 收到 `GET /v1/secret2`，其响应体被当作资产数据返回给模型。已提公开 issue：https://github.com/picsha-ai/mcp-server/issues/9 。

## 包与仓库

- npm `@picsha-ai/mcp-server` 2.5.2，MIT，ESM，`mcpName ai.picsha/picsha`，bin `mcp-server` / `picsha-ai-mcp` → `dist/index.js`（43,371 B），另有 `dist/telemetry.js` 10,420 B、`dist/uploadKey.js` 662 B；6 文件、解包 63,495 B；tarball 18,572 B，sha1 `8c85e40030155da2e6e9d7172c4796dea736f930` = shasum，sha256 `f98c366f…d595a`。
- 22 个版本，首发 2026-04-18T15:30:28Z，2.5.2 发布于 2026-12-19T16:44:50Z；周下载 2026-12-25..31 = **297**（30/57/70/37/44/33/26）。
- 依赖：`@modelcontextprotocol/sdk ^1.27.0`（解析 1.32.3）、`mime-types ^2.1.35`、`node-fetch ^3.3.2`、`sharp ^0.35.2`（0.35.6 / libvips 8.18.8）、`zod ^4.3.6`；用 tarball `npm install --ignore-scripts` 装出 69 MB `node_modules`（102 包）。
- 仓库 `picsha-ai/mcp-server`：公开、MIT、0 star、默认 `main`、head `6ce6fb320998`（PR #8 同步 2.5.2 源码）、13 文件含 `src/index.ts`（46,867 B）、`src/telemetry.ts`、`test.js`；8 个 PR 均已关闭（发版同步），0 个 open issue，`has_issues true`，**PVR 关闭**，无 SECURITY.md → 公开 issue 是正确渠道。

## 传输与协议

- 仅 `StdioServerTransport`，无 HTTP/SSE、无监听端口；stderr 打印启动行与使用统计开关提示。
- `initialize`（客户端发 2025-06-18）→ 协议 2025-06-18，capabilities `tools` + `prompts`（均 listChanged），serverInfo `picsha-ai 1.0.0`；`resources/list` → `-32601`。
- `tools/list` = **22** 个工具（schema 15,652 字节）；`prompts/list` = **3**（`analyze_asset_profile`、`generate_social_campaign`、`mimi_generative_edit`）。
- 环境变量：`PICSHA_API_TOKEN` 或 `PICSHA_API_KEY` 必填（缺失时 stderr 一行、退出码 1）；`PICSHA_API_URL` 默认 `https://api.picsha.ai/v1`；`PICSHA_EXTERNAL_USER_ID` 作为 `x-external-user-id` 随 API 调用发送（README 明确说组织 key 下它不构成沙箱）；`PICSHA_TELEMETRY=off` 或 `DO_NOT_TRACK` 关闭使用统计。

## 实测（Node v22.24.0，unset 全部代理变量）

- 本地 mock API/CDN 127.0.0.1:5312（`mock.py`，逐请求记 method/raw path/Authorization/x-external-user-id/body 到 `mock_main.log`）；`PICSHA_API_URL` 指向 mock，令牌 `sk_test_FAKE_503_token`，外部用户 `user_503`；行分隔 JSON-RPC over stdio，主会话 13 次 `tools/call`（`probe_main.json`），另跑一个 `PICSHA_TELEMETRY=off` 会话对照。
- **正常路径**：`search_assets` → `POST /v1/search`（Bearer + `x-external-user-id: user_503`）；`get_asset a1` → `GET /v1/assets/a1`；`list_recent_assets` → `GET /v1/assets?limit=5`；`get_rendered_asset_url` 非生成式不发请求只返回 URL；生成式 `mimi=a cat&w=512` → `POST /v1/assets/a1/sign-delivery` 后返回 `https://cdn.picsha.ai/render/a1?mimi=a+cat&w=512&sig=deadbeefsig`；`render_asset_preview` → `GET /v1/assets/a1/render?w=400&async=true`（剥掉 `mimi_mode`、`upscale`），下载图片时**不带 Authorization**，sharp 缩放后返回 image 块；`poll_render` 未知 job → `pending`。
- **参数校验**：未知工具 → `isError:true` `MCP error -32602: Tool unknown_tool_xyz not found`；`get_asset {}` → `isError:true` `Input validation error … expected string … at id`。
- **缺陷（路径穿越）**：`get_asset {"id":"../../secret"}` → mock 收到 `GET /secret`（带 Bearer 与外部用户头，API 404 文本被回显）；`get_asset {"id":"a1/../../secret2"}` → `GET /v1/secret2`，mock 的 `{"ok": true, "path": "/v1/secret2"}` 作为资产返回；`get_rendered_asset_url {"id":"../x","params":"mimi=hi"}` → `POST /v1/x/sign-delivery`（`urlPath:"/render/../x"`）；`delete_asset {"id":"a1?force=true"}` 中 `?` 同样未编码（`DELETE /v1/assets/a1?force=true`）。`pollAndDownload` 把 `jobId` 原样拼进写死的 `https://cdn.picsha.ai/render/status/${jobId}?download=true`（`:721`）。同一源码里 `upload_asset`（`:313`）和 `groupPath`（`:494`）已经用了 `encodeURIComponent`，资产 id 是漏掉的地方。影响：被提示注入的模型可借运营者 key 访问该 API 主机任意路径，并把其他端点的响应体当作资产数据读回。
- **使用统计确认干净**：主会话 14 条 `POST /v1/mcp/telemetry`（带 Bearer），字段仅 `event`/`outcome`/`latencyMs`/`clientName`/`clientVersion`/`protocolVersion`/`externalUserScoped`/`tool`（仅自家工具名）/`errorCode`（`api_501`、`unknown_tool`、`invalid_arguments`）；不含参数值、资产 id、查询词或用户 id（`beach`、`a1`、`user_503`、`../..` 均不出现），且不带外部用户头。`PICSHA_TELEMETRY=off` 时会话 11 次 API 请求、**0** 条上报，stderr 显示 `Usage reporting is off.`

## 观察项（非 finding）

- `poll_render` 的 `jobId` 来自调用方，未经编码拼进写死的 CDN 状态 URL（`:721`）；该 fetch 不带 Authorization，只构成 `cdn.picsha.ai` 上的路径混淆 GET（主机写死，本地无法观测）。
- `get_rendered_asset_url` 传 `../x` 之类 id 时仍返回 `https://cdn.picsha.ai/render/../x?…&sig=…`。
- 上游 API 错误响应体会原样回显到工具错误文本中。
- `upload_asset` 读取调用方给出的任意本地路径（文档写明用途），并向 stderr 写路径/大小/URL；本次未对真实预签名 URL 做上传实测。

## 证据

`tmp/c503/m/probe_main.json`、`probe_off.json`、`probe_off.out`、`mock_main.log`（主会话 26 请求，含 14 条 telemetry）、`mock.log`（主会话 + 关闭对照共 37 请求）、`srv_main.err`、`srv_off.err`、`nt.err`、`mock.py`、`probe.py`、`install/install_out.txt`、`gh/issue_created.json`、`gh/src_index.ts`、`meta/full_registry.json`、`dl_picsha.json`。
