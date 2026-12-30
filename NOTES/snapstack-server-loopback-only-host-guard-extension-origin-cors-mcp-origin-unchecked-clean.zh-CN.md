# `snapstack-server` 1.3.1：只绑回环的截图守护进程，所有抓取路由都做 Host 白名单 + 仅扩展 Origin 的 CORS，`/mcp` 只校验 Host（Origin 不校验，但被 JSON 预检挡住）—— clean（116/周）

**结论依据.** `snapstack-server` 1.3.1 是 SnapStack 浏览器扩展的本地常驻守护进程：抓取面（`/push`、`/list`、`/file/…`、`/clear`、`/config`、`/count`、`/reveal`）加一个无状态的 Streamable HTTP MCP 端点 `/mcp`（npm；MIT；2026-06-08 起共 12 个版本，1.3.1 于 2026-12-13 发布；22 个文件、解包 123,184 B，shasum `5670c88b…`；bin `snapstack` → `snapstack.js`，Node ≥ 18，ESM；依赖 `@modelcontextprotocol/sdk ^1.29.0`（实际解析 1.32.3）、`zod ^4.4.3`、`@jsquash/png|jpeg|webp|resize`；仓库 bgaze/snapstack-server 公开、MIT、1 star、0 open issue、2026-12-13 推送、无 SECURITY.md）。监听地址写死 `127.0.0.1`（默认端口 `4123`，`SNAPSTACK_PORT` 只能改端口），任何路由都没有鉴权，代之以两道独立护栏：每条抓取侧路由都要求 `Host` 精确等于 `127.0.0.1:<port>` 或 `localhost:<port>`（防 DNS 重绑定），并要求 `Origin` 缺失（非浏览器客户端）或是 `chrome-extension://` / `moz-extension://` —— 其余情况（含 `Origin: null` 与 `OPTIONS`）一律 403 且不带 CORS 头；`Access-Control-Allow-Origin` 只对扩展 Origin 回显。`/mcp` 交给 SDK transport，参数是 `enableDnsRebindingProtection: true` 加同一对回环 `allowedHosts`，但**没有**传 `allowedOrigins`，所以 SDK 校验 `Host`（不匹配 403）而完全不看 `Origin`；浏览器页面仍然打不到它：SDK 要求 `Content-Type: application/json`（会触发预检，而 `OPTIONS /mcp` 回 405 且无 CORS 头），`text/plain` 则回 415。

**实测（2026-12-30，VM linux x86_64，node v24.24.0，python 3.12，已清代理；包从 npm registry tarball 装到 `/tmp/c336/app`，`--ignore-scripts`；守护进程 `node snapstack.js run`，`SNAPSTACK_PORT=39620`、`SNAPSTACK_DIR=/tmp/c336/stack`、`HOME=/tmp/c336/home`；探针 `tmp/c336/probe.py`，输出 `tmp/c336/probe_out.txt`）。**

| # | 操作 | 结果 |
|---|---|---|
| 1 | 启动守护进程；`ss` | 只监听 **`127.0.0.1:39620`**；启动日志里 `/push` 与 `/mcp` 都是 `http://127.0.0.1:39620` |
| 2 | `GET /health`，`Host: 127.0.0.1:39620` / `localhost:39620` | **200** `{"ok":true,"name":"snapstack","version":"1.3.1","protocol":1,"minClientProtocol":1}`（83 B） |
| 3 | `GET /health`，`Host: evil.example`、`evil.example:39620`、`127.0.0.1`（不带端口） | 三者均 **403** `{"ok":false,"error":"forbidden host"}` |
| 4 | `GET /health`，`Origin: http://evil.example` / `Origin: null` | **403** `{"ok":false,"error":"forbidden origin"}` |
| 5 | `GET /health`，`Origin: chrome-extension://abcd` | **200**，`Access-Control-Allow-Origin: chrome-extension://abcd`、`Vary: Origin`、`Access-Control-Allow-Methods: GET, POST, OPTIONS`、`Access-Control-Allow-Headers: Content-Type, X-Snapstack-Url, X-Snapstack-Title`、`Access-Control-Allow-Private-Network: true` |
| 6 | `OPTIONS /health`，`Origin: chrome-extension://abcd` / evil / `null` | **204**（带 ACAO）/ **403** / **403**，403 不带 ACAO |
| 7 | `GET /count`、`GET /list`、`GET /config`，无 `Origin` | **200** `{"count":0}`、`[]`、`{"format":"webp","quality":0.85,"maxWidth":1568,"maxSlices":50}` |
| 8 | `GET /list`，`Origin: http://evil.example` / `Origin: null` / `Host: evil.example` | **403** forbidden origin / **403** forbidden origin / **403** forbidden host |
| 9 | `GET /list`，`Origin: chrome-extension://abcd` | **200** `[]` + `Access-Control-Allow-Origin: chrome-extension://abcd` |
| 10 | `POST /config`，`Content-Type: text/plain` | **415** `{"ok":false,"error":"unsupported content-type"}` |
| 11 | `POST /config` JSON，`Origin: http://evil.example` / `Origin: chrome-extension://abcd` | **403** forbidden origin / **400** `invalid config`（校验问题列表）并回显 ACAO |
| 12 | `POST /push` 1×1 PNG，`Origin: http://evil.example` | **403** forbidden origin（堆栈未变） |
| 13 | `POST /push` PNG，无 `Origin` → 再带 `Origin: chrome-extension://abcd` | **200** `{"ok":true,"count":1}` → **200** `{"ok":true,"count":2}`（带 ACAO） |
| 14 | 推送后 `GET /list` | **200** 清单：`number`、`name`、`url`、`title`、`capturedAt`、`format`、`width`、`height`、`bytes` |
| 15 | `GET /file/<name>`（URL 编码） | **200** `image/png`（70 B，即推送的字节） |
| 16 | `GET /file/..%2F..%2Fetc%2Fpasswd` | **400** `{"ok":false,"error":"invalid name"}` |
| 17 | `GET /file/%E0%A4%A`（损坏的百分号编码） | **500** `{"ok":false,"error":"URI malformed"}`；服务未挂（后续 30+ 项探针正常） |
| 18 | `POST /mcp` initialize，Host 合法，无 `Origin`，`Accept: application/json, text/event-stream` | **200** `text/event-stream` —— `serverInfo` `snapstack` `1.3.1`，`protocolVersion` `2025-06-18`，capabilities `tools.listChanged` |
| 19 | `POST /mcp` initialize，`Host: evil.example` / `evil.example:39620` / `127.0.0.1`（无端口） | **403** `Invalid Host header: …`（SDK 的 DNS 重绑定护栏） |
| 20 | `POST /mcp` initialize，`Host: localhost:39620` | **200** SSE |
| 21 | `POST /mcp` initialize，Host 合法，**`Origin: http://evil.example`** / `Origin: null` / `chrome-extension://abcd` | 三者均 **200** SSE —— `/mcp` 不校验 `Origin` |
| 22 | `OPTIONS /mcp`，`Origin: evil` + `Access-Control-Request-Method: POST` | **405** `Method not allowed`，`Allow: POST, GET, DELETE`，**无**任何 `Access-Control-Allow-*` |
| 23 | `POST /mcp`，`Content-Type: text/plain`（免预检的“简单请求”形态） | **415** `Unsupported Media Type: Content-Type must be application/json` |
| 24 | `POST /mcp` JSON 但不带 `Accept: text/event-stream` | **406** `Not Acceptable: Client must accept both application/json and text/event-stream` |
| 25 | `GET /mcp` `Accept: text/event-stream`，无 Origin / `Origin: evil` | 均 **200** `text/event-stream`，流保持打开（>10 s），其上不推任何内容；`Host: evil.example` → **403** |
| 26 | `POST /mcp/%6dcp`、`POST /MCP` | **404** `{"ok":false,"error":"not found"}`（只路由精确路径 `/mcp`） |
| 27 | `DELETE /mcp`，无 Origin / `Origin: evil` | 均 **200**，空响应体 |
| 28 | `POST /mcp` `tools/list` | **200** SSE，3 个工具：`get_screenshots`（只给清单、不含图像字节）、`clear_screenshots`（破坏性）、`count_screenshots` |
| 29 | `POST /mcp` `tools/call count_screenshots` | **200** `4 pending screenshot(s) in the SnapStack stack.` |
| 30 | `POST /mcp` `tools/call clear_screenshots`，带 **`Origin: http://evil.example`** | **200** `4 screenshot(s) deleted from the SnapStack stack. 0 remaining.` → `GET /count` → `{"count":0}` |
| 31 | `GET /health` 带 `X-Forwarded-For: 1.2.3.4`；`GET /nope` | **200**；**404** `{"ok":false,"error":"not found"}` |

**出处.**

- `lib/config.js:6` `DEFAULT_PORT = 4123`；`:26` 注释“Host is always 127.0.0.1 — this tool never listens on a public interface.”；`:36-39` `port` 取自 `SNAPSTACK_PORT`、`host: '127.0.0.1'`、`maxBodyBytes: 20 * 1024 * 1024`；`:42-45` `allowedHosts()` 返回 `` [`127.0.0.1:${config.port}`, `localhost:${config.port}`] ``；没有任何环境变量或选项能改 `host`。
- `lib/server.js:15-34` 单个 `http.createServer`：`pathname === '/mcp'` → `handleMcpRequest(req, res)`，其余 → `handleCaptureRequest(req, res, pathname)`；`:36` `server.listen(config.port, config.host)`。
- `lib/capture-routes.js:9-11` `hostAllowed(req)` = `allowedHosts().includes((req.headers.host || '').toLowerCase())`；`:29` `EXT_ORIGIN = /^(chrome-extension|moz-extension):\/\//`；`:37-40` `originAllowed(req)` = 无 `origin` 头或 `EXT_ORIGIN.test(origin)`；`:42-52` `setCors` 只对扩展 Origin 回显 `Access-Control-Allow-Origin`，总是设置 `Vary: Origin` 与 `Access-Control-Allow-Private-Network: true`；`:88-93` 每条抓取路由先过这两关 → 403 `forbidden host` / `forbidden origin`；`:96-100` 通过后才 `OPTIONS` → 204；`:147-168` `/file/<name>` 先 `stack.isValidName` → 400 `invalid name`；`:148` `decodeURIComponent` 不在 `try` 里（畸形转义 → 500）；`:179-186` `/reveal` 只用 `config.dir` spawn `xdg-open`/`open`/`explorer`，不带任何请求输入；`:195-220` `POST /config` 要求 `Content-Type: application/json`，否则 415；`:222-269` `POST /push` 接受 `image/*` 或 JSON `dataUrl`，上限 20 MB。
- `lib/mcp-routes.js:31-36` 只允许 `POST`/`GET`/`DELETE`（否则 405）；`:41-45` `new StreamableHTTPServerTransport({ sessionIdGenerator: undefined, enableDnsRebindingProtection: true, allowedHosts: allowedHosts() })` —— 未传 `allowedOrigins`；`:53` 不论 `Content-Type` 都直接 `JSON.parse` 原始体；`lib/mcp-tools.js:42-113` 三个工具（`get_screenshots`、`clear_screenshots`、`count_screenshots`）。
- SDK `@modelcontextprotocol/sdk/dist/esm/server/webStandardStreamableHttp.js:142-165` `validateRequestHeaders`：`Host` 必须在 `allowedHosts` 里（否则 403 `Invalid Host header: …`），`Origin` **只有**在配置了非空 `allowedOrigins` 时才校验；`:225-228` GET 需要 `Accept: text/event-stream`；`:470-483` POST 的 `Accept` 必须同时含两种类型（否则 406），`Content-Type` 必须是 `application/json`（否则 415）。
- `README.md:22` “It listens only on `127.0.0.1` — nothing ever leaves your machine.”；`:142` `/mcp` 为无状态；`:163` host“always on `127.0.0.1`”；`:179` `POST /config` 与其它抓取路由一样受 Host/Origin 保护。

**说明.**

- (1) Clean，不是 finding：绑定地址写死回环，没有环境开关；每条抓取路由都有精确回环 `Host` 白名单（防 DNS 重绑定）和只放行浏览器扩展的 `Origin` 规则（evil 与 `null` 连 `OPTIONS` 都是 403；CORS 头只对扩展 Origin 回显；`POST /config` 拒绝 `text/plain`）。`/mcp` 经 SDK 校验 `Host`，且从不回显 CORS 头。`/mcp` 缺少 `Origin` 校验只有非浏览器客户端能用（它们本就以用户权限运行）：从网页发起时，`application/json` 会触发预检，而 `OPTIONS /mcp` 回 405 且无 CORS 头；免预检的 `text/plain` 形态被 415 拒绝 —— 因此测得的 `Origin: evil` 也能 200（initialize、`tools/call clear_screenshots`、`DELETE`）并不能被网页利用。
- (2) 观察项，不是 finding：`/mcp` 没传 `allowedOrigins`，SDK 就完全不看 `Origin`（与抓取路由不一致；补上如扩展 Origin 或要求 `Origin === undefined` 即可收敛）；`GET /mcp` 会打开一条持续挂着的 SSE 流（无状态、不推任何内容，`Origin: evil` 也一样）；抓取面无鉴权是文档写明的模型（“Non-browser clients … already have the user's rights”，capture-routes.js:35-36）；`/file/` 下畸形百分号编码会得到 500 `URI malformed`（不崩）；`/push` 原样存储收到的图像字节（`@jsquash` 转换只接在 watcher，lib/watcher.js:7）；忽略 `X-Forwarded-For`。
- (3) 未测：真实扩展做 webp/jpg 转换后的 `/push`（`@jsquash` wasm）、超过 20 MB 的请求体、watcher/开机自启服务、Windows/macOS、恰好 Node 18/20（实际跑在 24.24.0）、并发流的关闭。
- (4) 未向上游报告：没有发现缺陷；仓库无 SECURITY.md，也没有需要披露的内容。

**判定：clean (probed).** 只绑回环，全路由精确回环 `Host` 白名单（抓取路由与 `/mcp` 皆是），抓取侧 CORS 仅放行扩展 Origin、其余 `Origin` 一律 403，写入只收 JSON；`/mcp` 有 Host 护栏，未校验的 `Origin` 因 JSON 预检要求而无法从浏览器触达。

**证据.** `findings/snapstack-server.transport.txt`；探针 `tmp/c336/probe.py`，输出 `tmp/c336/probe_out.txt`，服务日志 `tmp/c336/srv.err`；安装副本 `/tmp/c336/app/node_modules/snapstack-server/`；registry 元数据 `tmp/c336_npm.json`；仓库元数据 `tmp/c336_gh_repo.json`。