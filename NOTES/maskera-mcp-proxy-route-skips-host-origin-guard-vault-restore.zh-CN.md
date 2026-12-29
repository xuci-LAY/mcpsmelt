# `@maskera/mcp` 0.6.8：127.0.0.1 上的 LLM 代理与 `/mcp` 共用端口，`/v1/...` 少了 Host/Origin 校验，被 DNS 重绑定的页面能借占位符还原把 vault 里的 PII 拿回去（1,422/周）

**结论。** `@maskera/mcp` 0.6.8 是一个瑞典语 PII 脱敏 MCP server + 本地 LLM 代理（npm；2026-12-21..27 周下载 1,422；MIT；30 个版本；2026-12-26 发布；bin `maskera-mcp -> dist/cli.js`；依赖 `@huggingface/transformers`、`tesseract.js`、`pdfjs-dist`、`maskera`、`@napi-rs/canvas`；仓库 `joelhagvall/maskera` 的 `packages/mcp`，3 star，0 fork，12 个 open issue，仓库根目录的 SECURITY.md 写明“Do not open a public issue for security vulnerabilities”）。README 里文档化的 HTTP 面是 `maskera-mcp proxy` 子命令（`ANTHROPIC_BASE_URL=http://127.0.0.1:8787 claude`）：同一个回环端口上同时提供 LLM 代理路由（`/v1/messages` 等）、Streamable HTTP MCP 端点 `/mcp` 和检查器 `/_maskera`。回环默认和 MCP 端点做得不错：`--host 0.0.0.0` 直接拒绝启动（rc 1，CLI 没有 `--allow-non-loopback` 开关）；`/mcp` 与所有 `/_maskera*`、`/healthz` 路由都要求回环 `Host` 头（外来域名或端口不对 → 403）以及同源 `Origin`/`Sec-Fetch-Site`（外来、`null`、端口不对或 `localhost` 与 `127.0.0.1` 不一致 → 403），全站没有 CORS 头，10 个 MCP 工具全部带注解。缺口在 LLM 代理路由：其余所有路径都是 `JSON.parse` 后直接转发给上游，既不做 `Host`/`Origin`/`Sec-Fetch-Site` 校验，也不看 `Content-Type`。于是一方面 `POST /v1/messages` 带 `Origin: https://evil.example`、带 `Host: rebind.evil.example:7391` + 对应 `Origin`、或作为 `text/plain` 的“简单”跨站请求都回 200；另一方面 DNS 重绑定下响应可同源读取；再者代理的还原步骤会替换上游响应里出现的、本会话 vault 里的 `[LABEL_n]` 占位符，所以被重绑定的页面只要在正文里写上 `[PERSONNUMMER_1]`、`[EPOST_1]` 等，就能拿到默认 `proxy` 会话（无 `authorization`/`x-api-key` 头的请求）里的原值。在 mock 上游上实测确认：一个跨源、重绑定 `Host`、`text/plain` 的 POST，正文里点名 `[PERSONNUMMER_1]` 与 `[EPOST_1]`，响应里被替换成了 `811228-9874` 与 `anna@example.se`。

**我们跑了什么（2026-12-29 17:32–17:37 UTC+8，VM linux x86_64，node 24.24.0，隔离 `HOME`，清代理，`--rules-only`，`--upstream` 指向本地 mock，未离开 VM）。**

| 运行 | 观察 |
|---|---|
| `proxy --host 0.0.0.0 --port 7391 --rules-only` | rc 1：`Refusing to bind maskera-proxy to non-loopback host "0.0.0.0"`，无监听；CLI 从不传 `allowNonLoopback` |
| `proxy --port 7391 --rules-only --upstream http://127.0.0.1:7999` | `ss`：`LISTEN 127.0.0.1:7391`；日志 `[maskera-proxy] listening on http://127.0.0.1:7391 (mode=rules, restore=true)` |
| `GET /healthz`、`GET /_maskera` 带 `Host: evil.example:7391` 或 `127.0.0.1:9999` | 403 `Forbidden host header for local inspector route.` |
| `POST /mcp` initialize（无 Origin） | 200，`protocolVersion 2025-06-18`，`serverInfo maskera-mcp 0.6.8`；`tools/list` 10 个工具、10/10 带注解 |
| `POST /mcp` 带 `Origin: https://evil.example` / `http://localhost:7391` / `http://127.0.0.1:9999` / `null` | 403 `Cross-origin requests to local MCP endpoint are forbidden.`；回环同主机源 → 200 |
| `POST /mcp` 带 `Host: evil.example:7391` 或 `Host: rebind.evil.example:7391` + 重绑定 Origin | 403 `Forbidden host header for local MCP endpoint.` |
| `POST /mcp` 回环 Origin + `Sec-Fetch-Site: cross-site` | 403；但只有 `Sec-Fetch-Site: cross-site` 无 Origin → 200 |
| `OPTIONS /mcp` 外来 Origin → 403；回环 Origin → 405；`GET /mcp` → 405 | 任何响应都没有 `Access-Control-Allow-Origin` |
| `/_maskera/receipts`、`/_maskera/approvals`、`/_maskera/events` 带外来 Origin | 403；回环或无 Origin → 200 |
| `POST /_maskera/clear|self-test|guard` 外来 Origin；`GET /_maskera/vault` 外来 Origin 或重绑定 Host + `x-maskera-reveal: 1` | 403 |
| `POST /v1/messages` 无 Origin（rules） | 200；脱敏 2 处（PERSONNUMMER 1、EPOST 1）；上游没看到任何凭据 |
| `POST /v1/messages` 带 `Origin: https://evil.example` | **200**（被转发并返回了响应） |
| `POST /v1/messages` 带 `Host: rebind.evil.example:7391` + `Origin: http://rebind.evil.example:7391` | **200** |
| `POST /v1/messages` `Content-Type: text/plain`、`Origin: https://evil.example`、`Sec-Fetch-Site: cross-site`、重绑定 Host | **200**（简单跨站请求，无需预检） |
| `OPTIONS /v1/messages` | 被转发给上游（mock 回 501），代理本身无 CORS 处理 |
| 跨源、重绑定 Host、`text/plain` 的 POST，正文点名 `[PERSONNUMMER_1]` `[EPOST_1]` `[NAMN_1]` `[IBAN_1]`（mock 回显发出的请求体） | **200；响应文本里出现 `811228-9874` 与 `anna@example.se`**（默认 `proxy` 会话 vault 里的原值）；`[NAMN_1]`/`[IBAN_1]` 原样保留；审计行 `restore: {"restored":1,"unmatched":1}` |
| 收尾 | 监听进程全部 kill，`ss` 回到 19，无残留进程 |

**出处。** `dist/index.js`（0.6.8 tarball）：L10561-10566 `startMaskeraProxy` 回环绑定检查；L10357-10397 `isLoopbackHost` / `isSameOriginLoopbackRequest`；L10784-10794 检查器 + `/healthz` 的 Host 门槛；L10803-10990 检查器同源门槛（`x-maskera-reveal`、`x-maskera-action`）；L11075-11093 `/mcp` 的 Host + Origin 门槛；L11200 起其余所有路径经 `resolveUpstreamTarget(...)` 直接转发，`JSON.parse` 之后不做任何 Host/Origin 校验（`sec-fetch-site` 全文只出现在 L10381）；L8868-8894 `deriveProxySessionId` 在没有 `authorization`/`x-api-key` 头时退化为字面量 `"proxy"`；`INSPECTOR_SECURITY_HEADERS` 没有 `Access-Control-Allow-Origin`。`packages/mcp/THREAT_MODEL.md`（“Malicious Local Website / Browser CSRF / DNS Rebinding”）声称严格的 Host 白名单 + Origin/Sec-Fetch-Site 校验——对 `/mcp` 和 `/_maskera` 成立，对被转发的代理路由不成立。CLI：`dist/cli.js` 的 proxy 分支只传 `{host, port, upstream, ...}`，不传 `allowNonLoopback`。

**备注。** 仅私下披露：仓库根目录 SECURITY.md 要求不要公开提 issue，只走 GitHub 私下漏洞报告，而 API token 建不了 advisory；已给 npm 维护者 `joel.hagvall1@gmail.com` 写了邮件草稿（未发：项目邮箱不可用）。建议修法：对转发的代理路由套用同一套 `isLoopbackHost` + `isSameOriginLoopbackRequest` 门槛（至少校验 Host），对 JSON 请求拒绝非 JSON 的 `Content-Type`，并拒绝为跨源或非回环 Host 的请求做占位符还原。安装时顺带看到一个小打包问题：`npm install --omit=dev` 会因未发布的 devDependency `@maskera/files@0.1.7` 报 E404，需先去掉 devDependencies。未测：真实上游与真实 API key（仅 mock）、stdio `mcp` bin、`install`/`doctor`/`service`/`wrap`、ONNX 模型路径、OCR/PDF 读取、Windows/macOS。

**判定。** `finding (low)` —— 账本新增 `@maskera/mcp` 行（1,422/周、10 工具），transport surface 第 118 条。定 low 而非 medium 的理由：只绑回环（非回环直接拒启）、`/mcp` 与 `/_maskera` 门槛完整、没有 CORS 头，且还原泄漏需要默认 `proxy` 会话里有 vault 条目（带 `authorization`/`x-api-key` 的客户端会哈希进各自会话）再加一个 DNS 重绑定页面；但未设防的 `/v1` 路由与它们共用端口，违背了同一进程 threat model 对 Host/Origin 的承诺。与回环 HTTP 类 low 判例（`@last9/mcp-server`、`frappe-mcp-server`）同类。

**证据。** `findings/maskera-mcp.transport.txt`；探针脚本 `tmp/c300_probe.sh` / `tmp/c300_probe2.sh`，输出 `tmp/c300_probe_out.txt`（206 行）/ `tmp/c300_probe2_out.txt`；mock 上游 `tmp/c300_mock_upstream.py` / `tmp/c300_mock_upstream_echo.py`；抓包 `tmp/c300_init_resp.json`、`tmp/c300_tools.json`；邮件草稿 `tmp/c300_maskera_mail_draft.txt`。