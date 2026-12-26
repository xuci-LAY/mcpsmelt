# 无鉴权是演示，不是默认

2026-12-20，同一天里两个项目提了同一种文档需求：

- `pydantic/pydantic-ai#18856` — “docs(mcp): add public zero-auth Streamable HTTP server example in MCP Client / Capability docs”
- `openclaw/openclaw#228854` — “[Feature]: Add live zero-auth Remote MCP example to docs/tools/mcp.md”

这两个要求都合理：读者想在文档里看到最小的、能跑起来的 streamable HTTP server。风险在于读者抄走的是什么。无鉴权示例绑在回环地址上并设了防护时没问题；一旦被当成部署配方粘贴，它就和账本里记为 finding 的那些 server 长得一模一样。

## 开出端口的 22 个 server 是什么样

`data/transport_surface.json` 为账本里每个在探测中开出端口的 server 记一行，含监听地址、入站鉴权、Host/Origin 防护与 CORS。按该文件计数：

| 属性 | server 数 |
|---|---|
| 不要求入站凭据 | 17 / 22（有一个端口从未回应 MCP） |
| 设有 Host/Origin 防护 | 8 / 22（其中一个拒了 Origin 后直接崩溃） |
| 无防护或未记录 | 13 / 22 |

四行数据能看出无鉴权示例在真实世界里会变成什么——三个失败的，一个值得抄的：

- `@modelcontextprotocol/server-pdf` 2.2.0：默认 `0.0.0.0:3001`，`Access-Control-Allow-Origin: *`，无鉴权的 `initialize` 返回 200。npm 周下载量 2,703,943。issue：`modelcontextprotocol/ext-apps#912`。
- `@larksuiteoapi/lark-mcp`：绑在 `127.0.0.1`，但外来 `Host` + `Origin` 仍返回 200 与 19 个工具。issue：`larksuite/lark-openapi-mcp#115`。
- `@letoribo/mcp-graphql-enhanced`：在 `127.0.0.1` 上外来 `Host` 或 `Origin` 返回 403；一旦用 `PORT` 把监听改成 `0.0.0.0`，防护就没了（启动时有警告）。
- `@aventurevc/mcp-server` 0.8.690（值得抄的那个）：默认 `127.0.0.1:3333`，无 API key → `401` 且带 `WWW-Authenticate: Bearer`，外来 `Origin` → `403`（`A self-hosted MCP transport accepts loopback browser origins only.`），响应无 `Access-Control-Allow-Origin`，`--host 0.0.0.0` 是显式 opt-in 参数。

## 如果你要写那个示例

不改变示例能说明的问题，但让它安全：

1. 片段里绑 `127.0.0.1`，不要写 `0.0.0.0`。
2. 打开 SDK 的 DNS 重绑定防护，并显式给允许的 hosts 与 origins 列表（Python SDK 里是 `TransportSecuritySettings`，经 transport security 设置传入；代码路径见 `NOTES/bind-address-is-the-policy.md`）。
3. 如果确实需要绑非回环地址，先要求入站 bearer token —— 22 个里只有 3 个这么做：`firecrawl-mcp` 与 `@launchdarkly/mcp-server` 在账本里是 `clean`，`@aventurevc/mcp-server` 还对外来 `Origin` 回 403。
4. 如果就是要做**远程**的、无鉴权的在线示例，请标明：拿到 URL 的任何人都能调用每个工具，仅供阅读，不要照此部署。

同一条规则也适用于把 `--host 0.0.0.0` 写成“让另一台机器连上来的便捷方式”的 README：这个参数改的是策略，不是网络细节。

数据：`data/transport_surface.json`（用 `python3 transport_surface.py` 可重算）；逐项证据路径见各行与 `NOTES/bind-address-is-the-policy.md`。
