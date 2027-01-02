# @img-src/mcp-server 0.2.15 — 纯 stdio、8 个工具、resources + prompts、DNS 钉死型 SSRF 防护；get_cdn_url 未对 filepath 做百分号编码（finding，low）

**包：** npm `@img-src/mcp-server` 0.2.15 — MIT、ESM、`bin img-src-mcp → dist/index.js`（881 B）、`engines node >=20.0.0`、作者 img-src.io、`mcpName io.github.img-src-io/mcp`。15 个版本，首发 2026-02-05T14:29:59.068Z，0.2.15 发布于 2026-12-19T10:34:49.408Z。15 个文件、解包 110,389 B（dist：3 个 `.js` + 3 个 `.d.ts` + 6 个 `.map`；LICENSE、README.md 11,207 B、package.json）。tarball 30,085 B，sha1 `4cd35ce755847e8a22dacfb7110df776db7d3041` = `dist.shasum`，sha256 `557d69ef9efe01a9c15fff4457bf05f632d2a15bed4c2e1a51a22e32482be2ed`。周下载 2026-12-25..31 = **223**（20/30/22/49/39/32/31）。依赖 `@modelcontextprotocol/sdk ^1.32.2`（实装 1.32.3）、`zod ^4.6.7`（4.6.7）。

**仓库：** `img-src-io/mcp` — 公开、MIT、0 star、默认分支 `main`、创建 2026-02-05T12:57:31Z、pushed 2026-12-28T18:18:58Z、HEAD `81c597f10c420720ff3f93b2cdff3d2585c87a99`（2026-12-28T18:18:01Z）。根目录与 `.github/` 均无 `SECURITY.md`（404）；**PVR 开启**（`{"enabled":true}`）。16 条 issue/PR 全部是 PR 且全已关闭——此前没有任何普通 issue。近期 PR 显示维护者正在密集加固：#6「resolve DNS before connecting in the upload_image SSRF guard」、#10「run the real server against a fake API」、#12「validate upload_image data and get_cdn_url sizes」、#14「get_cdn_url takes every transformation」。上游 `src/` 有 vitest 测试（server.test.ts 48 KB、safe-fetch.test.ts、server.integration.test.ts）和详尽的 `CLAUDE.md` 规则文件。

## 传输面

- **纯 stdio。** `dist/index.js` 读 `IMG_SRC_API_KEY`（必填）与 `IMG_SRC_API_URL`（默认 `https://api.img-src.io`），`createServer(...)` 后 `server.connect(new StdioServerTransport())`，stderr 打印 `img-src MCP server started`。无 HTTP/SSE 监听、无端口、无 `--transport` 参数、无 CLI 参数。`initialize`（2025-06-18）→ `serverInfo {"name":"img-src-mcp","version":"0.2.15"}`，capabilities 含 tools、resources、prompts（均 `listChanged: true`）。
- **缺 `IMG_SRC_API_KEY` 仍会启动**，无启动警告；所有走 API 的工具返回 `{"error":{"code":"MISSING_API_KEY",...,"status":401}}` 且 `isError: true`，`get_cdn_url`（纯字符串拼接）照常可用。
- **唯一出站 API 基址**（`IMG_SRC_API_URL`），每个请求带 `Authorization: Bearer <key>`，30 s AbortController 超时，无重试、不自动跟随重定向。错误保留 API 附加字段（`retry_after`、`details`、`existing_image`）；非 JSON → `JSON_PARSE_ERROR`；中止 → `TIMEOUT`；其他网络错误 → `NETWORK_ERROR`。`IMG_SRC_API_URL` 带尾部斜杠时实测仍发出 `/api/v1/images`（undici 合并了双斜杠）。

## 工具（8 个，全部无 annotations、无 outputSchema）

`upload_image`、`list_images`、`search_images`、`get_image`、`delete_image`、`get_usage`、`get_settings`、`get_cdn_url`。8 个全部 `annotations: null`、`outputSchema: null`。`search_images` 与 `get_cdn_url` 输出 `additionalProperties: false`（`.strict()`）；其余六个无 `additionalProperties`（未知键被静默丢弃）。结果均为 JSON 文本，载荷含 `error` 键即 `isError: true`。

- `upload_image` — `file_path` / `data`（需 `mimeType`）/ `url` 三选一（`.refine()`）。**`file_path`** 只按扩展名对 14 项白名单校验（jpg/jpeg/png/gif/webp/avif/bmp/tiff/tif/ico/svg/heic/heif/jxl），不识别内容：文本文件或指向 `/etc/passwd` 的 `passwd.png` 符号链接都会原样上传。错误：`INVALID_FILE_TYPE`、`FILE_NOT_FOUND`、`NOT_A_FILE`、`IMAGE_TOO_LARGE`（stat 阶段 >5 MiB）。**`data`**：严格回环 base64（标准或 URL-safe、可省填充、忽略空白，带 `data:` 前缀 → `INVALID_BASE64`），文件名 `image.<ext>` 由 `mimeType` 推导（`image/svg+xml` → `image.svg`，`application/octet-stream` → `image.bin`）。**`target_path`** 过 `sanitizePath`（decodeURIComponent 一次，按 `/` 与 `\` 切分，去掉 `.`、`..`、空段，再以 `/` 连接）：`../../etc/../x/y` → `etc/x/y`，`a\..\..\b` → `a/b`；`a/%252e%252e/b` 被发成 `a/%2e%2e/b`（本工具只解码一次）。`POST /api/v1/images` 表单字段 `file` + 可选 `target_path`。
- `upload_image` 的 **`url`** 分支 — 走 `safeGet`（`dist/safe-fetch.js`），从不用全局 `fetch`：只允许 http/https；`localhost`、`*.localhost`、IP 字面量与云元数据域名先拒；再给 `http(s).get` 传 `lookup` 钩子，对 DNS 返回的**每个**地址做 `isBlockedAddress` 校验后才建连。19 个 URL 探针全部 `FORBIDDEN_URL` 且零出站：`127.0.0.1`、`localhost`、`localhost.`、`127.1`、`2130706433`、`0x7f000001`、`0177.0.0.1`、`[::1]`、`[::ffff:127.0.0.1]`、`[::ffff:7f00:1]`、`0.0.0.0`、`169.254.169.254`、`metadata.google.internal`、`file:`、`ftp:`、`data:`、`127.0.0.1.nip.io`（解析后报 resolves to a private or reserved address (127.0.0.1)）、`example.com@127.0.0.1`。不自动跟随重定向，最多跟随 1 次且再过同一 guard（`FORBIDDEN_REDIRECT`、`TOO_MANY_REDIRECTS`）；流式字节上限（`IMAGE_TOO_LARGE`）；中止 → `TIMEOUT`。
- `list_images`（`folder` → 查询参数 `path`，`limit` 1-100，`offset` >= 0）、`search_images`（`query` 1-100 → `q`，`limit` 1-100，`.strict()` 拒绝 `offset`：`Unrecognized key: "offset"`）、`get_image` / `delete_image`（`id` 必须 16 字符，再 `encodeURIComponent`：`../../v1/account` 变成 `/api/v1/images/..%2F..%2Fv1%2Faccount`，不会打到 `/api/v1/account`）、`get_usage`（额度格式化 "7 / 100 uploads (7.0%)"、上限 null → "(unlimited)"）、`get_settings`。
- **Resources：** 模板 `imgsrc://images/{imageId}`；`resources/list` 调 `GET /api/v1/images?limit=100`，API 出错返回 `{resources: []}`；`resources/read` 对非 16 字符 id 返回 `{contents: []}`。**Prompts：** `upload-and-share`、`check-usage`、`find-images`。
- **`get_cdn_url`** — 纯字符串拼接（不发请求），24 个可选参数映射为 CDN 查询名（`width`→`w`、`aspect_ratio`→`ar`、`background`→`bg`、`auto_format`→`auto=format`、`preset`→首位的裸键 `p:<name>`），`.strict()`，范围写进 zod（`width`/`height` 1-8192、`quality` 1-100、`pad` 0-1000、`dpr` 1-3 按 0.25 取整、`blur` 0.3-10、`sharpen` 0.1-10、`brightness`/`contrast` 0.5-2、`saturation` 0-2、`rotate` 90|180|270、`background` 6 位 hex、`aspect_ratio` `W:H` ≤ 1000:1、`preset` 1-50 字符）；21 个非法输入探针全部按 CDN 原规则拒绝；`preset` 做百分号编码（`hero&w=9000#x` → `p:hero%26w%3D9000%23x`）；`username` 剥成 `[A-Za-z0-9_-]`（`john.doe` → `johndoe`、`John Doe` → `JohnDoe`、`@@@` → `INVALID_USERNAME`）；false 标志不进 URL；扩展名只在最后一个 `/` 之后识别（`photos.2024/beach` → `photos.2024/beach.webp`、`archive.tar.gz` → `archive.tar.webp`）。

## 缺陷（low）：`get_cdn_url` 把 `filepath` 未经百分号编码直接拼进 CDN URL

`dist/server.js` 的 `handleGetCdnUrl` 用 `` `https://img-src.io/i/${sanitizedUsername}/${basePath}.${extension}${query ? "?" + query : ""}` `` 拼 URL，`basePath` 直接来自 `sanitizePath(args.filepath)`。`sanitizePath` 只删 `.`/`..`/空段，不编码 `?`、`#`、`%`、空格、非 ASCII（上游有测试断言 `preset`「cannot add query parameters」，但 `filepath` 没有）。实测输出与 WHATWG `new URL()` 的解析结果：

| `filepath`（username `john`） | 返回的 `url` | 解析结果 |
|---|---|---|
| `beach #1`，`width: 800` | `https://img-src.io/i/john/beach #1.webp?w=800` | pathname `/i/john/beach%20`，hash `#1.webp?w=800`，search 为空——请求打到 `beach`，`w=800` 丢失 |
| `a?w=9999&p:evil`，`width: 800` | `https://img-src.io/i/john/a?w=9999&p:evil.webp?w=800` | pathname `/i/john/a`，查询键 `["w","p:evil.webp?w"]`——变成 `w=9999` 而非 800，并注入一个 `p:` 预置键（值 800） |
| `my photo`，`width: 800` | `https://img-src.io/i/john/my photo.webp?w=800` | 返回串里含原始空格，原样不是合法 URI |
| `100% done` | `https://img-src.io/i/john/100% done.webp` | 非法百分号编码（`% d`） |
| `海边日落` | `https://img-src.io/i/john/海边日落.webp` | 路径中原始非 ASCII |
| `.` / `..` / `/` | `https://img-src.io/i/john/.webp` | `sanitizePath` 返回空串，工具仍报成功而非报错 |

普通照片就能触发：`upload_image` 用本地文件名（`basename`）入库（如 `beach #1.jpg`、`my photo.png`），用户把该路径交给 `get_cdn_url` 正好落在出错的取值上。这是同一调用方自用字符串拼接的正确性缺陷，未跨越任何信任边界，不属安全漏洞报告。已提公开 issue：https://github.com/img-src-io/mcp/issues/18 （open、0 labels、0 评论；匿名 HTML 200）。建议修复：`sanitizePath` 结果为空时报 `INVALID_FILEPATH`，并对路径逐段 `encodeURIComponent` 后拼接，`parameters.filepath` 保留可读值。

## 观察项（非缺陷）

- `username` 被静默改写（`john.doe` → `johndoe`、`John Doe` → `JohnDoe`）且仍报成功；上游测试已把剥字符写为预期行为。
- `upload_image` 的 `file_path` 不嗅探内容，改名的文本或符号链接照样上传（属「上传本地文件」工具固有行为，上游 CLAUDE.md 称格式由 API 按字节判断）。
- 同时给 `file_path` 与 `url` 时静默用 `file_path`；`data` 优先于 `url`。
- `target_path` `a/%252e%252e/b` 被发成 `a/%2e%2e/b`；API 是否二次解码属服务端，未测。
- 8 个工具均无 annotations（`delete_image` 缺 `destructiveHint`）、无 `outputSchema`。
- 4 个非 `.strict()` schema（upload_image、list_images、get_image、delete_image）静默丢弃未知键。
- 缺 `IMG_SRC_API_KEY` 启动不报错，仅调用时逐个返回 `MISSING_API_KEY`。

## 证据

`tmp/c497/probe.json`（stdio 原始 JSON-RPC，mock API 经 `IMG_SRC_API_URL=http://127.0.0.1:<port>`；驱动 `tmp/c497/proj/probe_stdio.py`）、`tmp/c497/issue_body.md`、`tmp/c497/gh/issue_created.json`、`tmp/c497/gh/{repo,pvr,sec,secgh,issues,head,tree}.json`、`tmp/c497/meta/m_img-src__mcp-server.json`、`tmp/c497/dl.json`、`tmp/c497/tz.tgz`。
