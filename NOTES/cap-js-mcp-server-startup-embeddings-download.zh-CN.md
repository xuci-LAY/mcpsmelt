# 纯 stdio，但每次冷启动都把 18.85 MB 的 embeddings 包拉进自己的 `node_modules`：@cap-js/mcp-server 0.1.0

**结论。** `@cap-js/mcp-server` 0.1.0（SAP CAP 官方；上周 2026-12-20..26 下载 31,018；账本 L36 原记 45,514；bin `cds-mcp` -> `index.js`，解包 105,833 B，22 个文件）是纯 stdio：只有 `StdioServerTransport`（`lib/run.js:79`），`--offline` 下 **0 监听**、**0 条 TCP**，2 个工具（`search_model`、`search_docs`，均 `readOnlyHint: true`），关 stdin 后 rc 0，`$HOME` 无写入。但 `lib/searchMarkdownDocs.js:417` 在**模块导入时**就执行 `let downloadPromise = offline ? offlineSetup() : downloadEmbeddings()`：没有缓存时，冷启动会去拉 `https://cap.cloud.sap/resources/embeddings/getEmbeddings?...` 的单个 **18,853,680 B** 包，解到 `node_modules/@cap-js/mcp-server/embeddings/<model>/<commitId>/`（`code-chunks.json` + `code-chunks.bin`），这发生在读任何 stdin 字节之前。

**做了什么（2026-12-28，node v22.24.0，vm linux）。** `npm pack @cap-js/mcp-server@0.1.0`；`npm install --prefix /tmp/c242/i` -> 160 个包、48 秒，node_modules **1.4 GB**（`@sap/cds` 10.2.3、onnxruntime-node、@huggingface/transformers）；探针在隔离 `HOME`、去代理变量下运行。

| 运行 | 参数 | 监听 / 自身 TCP | 结果 |
|---|---|---|---|
| A | 默认，**不发任何 JSON-RPC**，启动后等 8 秒 | 0 / 1（0.42 秒连 `3.40.3.168:443`，即 cap.cloud.sap） | 仅 import 就触发下载 |
| B2 | 默认，`initialize` + `tools/list` + 等 120 秒 | 0 / 1（0.56 秒连 `3.40.3.170:443`） | 2 工具，`protocolVersion` 2025-06-18；`search_docs` **120 秒无回复**——在等下载（本 VM 实测 54 KB/s，约需 350 秒）；整个包收完前不落盘 |
| B（缺 VM CA） | 默认，TLS 快速失败 | 0 / 1 | `initialize`/`tools/list` 仍正常；`search_docs` 返回文本 `Offline mode: no local embeddings version found under .../embeddings`；stderr 2 行 77 B（`Embeddings server not available (fetch failed)` / `Falling back to local version`）；rc 0 |
| C | `--offline`，CAP 示例项目 `srv/catalog.cds` | 0 / 0 | `search_model` 返回 `Books` 的 CSN JSON（0.66 秒）；`projectPath` 越出 cwd -> `Project path is outside the configured workspace roots`；`search_docs` 返回同一段离线文本；rc 0，0.71 秒，stderr 空 |

**为什么值得记。** 不是缺陷：README 写明 embeddings 机制和两个开关——`CDS_MCP_OFFLINE=true`（只用本地缓存、不检查更新）、`CDS_MCP_DOWNLOAD_TIMEOUT`（默认 30,000 ms）。但有两点部署前值得知道：(1) 缓存放在**已安装包目录** `node_modules/@cap-js/mcp-server/embeddings` 里，`npx` 清缓存或 `node_modules` 只读都会丢缓存、冷启动重下约 18.85 MB（etag 文件让检查在 24 小时内跳过）；(2) 超时只管**响应头**——链路慢时第一次 `search_docs` 会一直等包体，客户端既看不到进度也看不到报错，直到整个包到齐；`--offline` / `CDS_MCP_OFFLINE=true` 可完全不走网络（0 条 TCP）。另一条出站路径是可选重排模型（`CDS_MCP_RERANK_ENABLED`，默认关）。

**一个小瑕疵（未提 issue）。** `compileModel` 解析 `projectPath + '/*'`，在 `@sap/cds` 里只扫子目录；`.cds` 放在项目根时客户端只看到笼统的 `Failed to compile CDS model`（标准 CAP 布局 `srv/`、`db/` 正常）。无安全影响，未联系上游。

**判定。** `clean (probed)`；`transport_surface.py` 不变（71 台）。账本 L36 下载数 45,514 -> 31,018，分桶不变。证据：`findings/cap-js-mcp-server.stdio.txt`。