# `simple-dynamsoft-mcp` 7.9.10：显式开启的 `--transport http` 只绑回环但零鉴权、不校验 Host/Origin，且 HTTP 模式默认保留 license 工具（可返回缓存密钥、在主机上弹浏览器）（2,343/周）

**结论。** `simple-dynamsoft-mcp` 7.9.10 是 Dynamsoft 的文档/示例检索服务器，同时附带试用 license 签发与测试图生成（npm；MIT；2026-01-14 起 166 个版本，7.9.10 发布于 2026-12-25；131 个文件、解包 1,773,874 B、tarball 1,159,305 B，sha256 `90bef6cb…`；bin `simple-dynamsoft-mcp` → `src/index.js`；仓库 `yushulx/simple-dynamsoft-mcp`，2 star、5 条 open issue、无 SECURITY.md）。默认传输是 stdio；`--transport http` 需显式开启，监听从 `127.0.0.1:3333` 起步。该 HTTP 监听**没有入站凭据、不校验 Host 头、不校验 Origin**，并且 5 个 license 工具在 HTTP 模式下默认开启（`MCP_LICENSE_TOOLS` 默认 on）：`get_trial_license` 会把缓存的完整密钥返回给调用方，`prepare_trial_license` 能在主机上弹出浏览器窗口。DNS 重绑定后的网页与 `http://127.0.0.1:3333/mcp` 同源，可调用全部 16 个工具。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，代理已清；包从 npm tarball 装到 `/tmp/c325/app`；`--transport http --port 7426`）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 启动 `--transport http --port 7426` | 日志 `server_start host=127.0.0.1 port=7426 path=/mcp`；`ss` → `LISTEN 127.0.0.1:7426`；63 ms 就绪 |
| B | `POST /mcp` initialize，无 Authorization，`Origin: https://evil.example` | **200** SSE，protocolVersion 2025-06-18，`serverInfo simple-dynamsoft-mcp 7.9.10`；无 `mcp-session-id`；无 `Access-Control-Allow-Origin` |
| C | `POST /mcp` initialize 带 `Host: evil.example:7426` | **200** SSE，响应相同 |
| D | `OPTIONS /mcp` 带 `Origin: https://evil.example` | 405 `Method not allowed.`，无 CORS 头 |
| E | `tools/list`，无凭据，`Origin: https://evil.example` | **16 个工具**：7 个文档类（get_index、search、read_document、list_samples、resolve_version、get_quickstart、get_sample_files）、5 个 license 类（prepare_trial_license、get_trial_license、get_license_guide、describe_license、get_trial_page_url）、4 个测试图类（generate_test_images、generate_id_card_test_images、generate_mrz_test_images、describe_test_image_generators） |
| F | `tools/call get_license_guide`，无凭据，`Origin: https://evil.example` | **200**——请求直达工具处理函数（JSON-RPC `-32602` 参数校验错误），tools/call 前面没有任何闸门 |
| G | `GET /mcp`（SSE）、`PUT`/`DELETE /mcp`、坏 JSON、`text/plain` | SSE 流保持打开（客户端 8 秒读超时）；405；200 空体；400；406 |

**出处。** `src/server/runtime-config.js` L1-3（`DEFAULT_TRANSPORT="stdio"`、`DEFAULT_HTTP_HOST="127.0.0.1"`、`DEFAULT_HTTP_PORT=3333`），L46（`--host` 是自由字符串，不校验）；`src/index.js` L181-190（`http` → `startHttpServer`）；`src/server/transports/http.js` L20-22、L82、L87、L112——整个处理函数只看路径名和就绪状态，从不读 `Host`/`Origin`/`Authorization`，`new StreamableHTTPServerTransport({ sessionIdGenerator: undefined })` 未开 DNS 重绑定防护；`src/server/tools/register-license-tools.js` L57-63（`licenseToolsEnabled`：除 off/false/0/no 外一律 on；注释点名“共享 HTTP 部署”，但 HTTP 模式不会自动关掉），L66-67（`prepare_trial_license` → `acquireLicense`，会在主机弹浏览器），L110+（`get_trial_license` 返回完整密钥）；`src/server/tools/register-generator-tools.js` L48-66（写入被限制在 tmpdir 根内，默认开启）。`.env.example` L68-71 写明共享部署要设 `MCP_LICENSE_TOOLS=off`；`docs/deployment/self-hosting.md` 以 `--host=0.0.0.0 --port=3333` 启动且没有令牌；PR #252（2026-12-24）只改了作者自己部署的 workflow 和 `infra/main.bicep`。

**备注。** 作者已经为公开的 Azure 端点做了补救（PR #252，“Local use through npx keeps the tools”），所以缺口在本地 HTTP 默认值：把回环当作可信，但同一台机器上的浏览器并不在同一个信任边界里。`OPTIONS` 返回 405 且无 CORS 头也挡不住——DNS 重绑定后网页与端点同源。`--host` 接受任意字符串（代码只检查路径和方法），`--host 0.0.0.0` 会把同一套无鉴权端点暴露给局域网。默认的 stdio 模式不受影响。未测：实际调用 `prepare_trial_license`/`get_trial_license`（会弹浏览器并触及 portal）、Windows/macOS、Gemini profile、作者托管的在线端点。

**判定。** finding (low)——仅绑回环、显式开启的 HTTP 无鉴权且不校验 Host/Origin，且 HTTP 模式下 license 签发工具默认开启。

**证据。** `findings/simple-dynamsoft-mcp.transport.txt`、`tmp/c325/probe.py` → `tmp/c325/probe_out.txt`。