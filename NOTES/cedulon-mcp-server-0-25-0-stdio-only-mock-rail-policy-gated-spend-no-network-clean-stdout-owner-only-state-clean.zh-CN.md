# @cedulon/mcp-server 0.25.0 — 纯 stdio 的策略门控消费服务（mock rail）；无监听、无网络、stdout 干净、状态文件加固（clean，已实测）

**判定：** clean（probed）—— 在 Node v22.24.0（Linux）上从 npm 发布 tarball 安装真实依赖树实测（`npm install --omit=dev`，`node_modules` 32 MB）。未发现缺陷。服务仅用 stdio（`StdioServerTransport`），stdout 除 JSON-RPC 外无任何输出（原始运行 16/16 行均为 JSON，0 行非 JSON，stderr 0 B），无监听、无端口、无 transport 开关，未引入任何 HTTP/socket 模块。5 个工具全部带 annotation；`cedulon_spend` 对非法金额、非法 nonce、重放、限额、币种、收款方、频率全部 fail-closed；未知工具返回 `isError: true`、`unknown-tool`。可选状态文件（`CEDULON_STATE_PATH`）以 0600 建于 0700 目录内，路径为符号链接时拒绝启动（`cedulon-state-symlink`，exit 1），`cedulon_status` 从磁盘读回真实保护级别（`in-memory` / `owner-only`）。

## 基本信息

- npm `@cedulon/mcp-server` 0.25.0 —— “Local stdio MCP server for policy-gated Cedulon spend and audit”。Apache-2.0；ESM；`bin` `cedulon-mcp` → `dist/index.js`；`main` `./dist/index.js`；engines node >=20；34 个版本（2026-08-25T22:05:31.364Z 起），0.25.0 发布于 2026-12-16T21:05:39.469Z；19 个文件、解包 165,009 B（`dist/index.js` 16,290 B、`dist/session.js` 54,186 B、`dist/journal.js` 1,416 B、`dist/dpapi.js` 2,495 B、README 3,656 B）；tarball 39,742 B，sha1 `94dd4547…` = dist.shasum，sha256 `cd80128f…`。
- 依赖：7 个同仓包 `@cedulon/{audit,checkpoint,core,cose,manifest,receipts,x402-adapter}` `^0.25.0` 及 `@modelcontextprotocol/sdk ^1.30.0`（实装 1.32.3）。已安装的 `@cedulon/*` 中没有任何 `node:http`/`node:https`/`node:net`/`node:tls`/`node:dgram` 引用，也没有 `fetch(`，没有 `console.*` 或 `process.stdout` 写操作（对全部 `node_modules/@cedulon/**/*.js` grep）。
- 周下载 2026-12-25..31 = **365**（50/102/50/49/49/37/28）。
- 仓库 `dogrucanemek-alt/cedulon`（npm repository 指向 `packages/mcp-server`）：公开、Apache-2.0、1 star、0 fork、`master`、has_issues true、未归档，创建 2026-08-25T02:59:23Z，最后推送 2027-01-01T16:40:26Z；树 1,457 项 / 1,303 blob。根目录有 `SECURITY.md`（漏洞发邮件至 e.dogru@conarium.dev；范围明确包含 `@cedulon/*` 与 MCP server；声明：本地 stdio 运行、不发网络请求、仅在设置 `CEDULON_STATE_PATH` 时写盘——“若发现这三条中任何一条为假，那本身就是漏洞”）。PVR 关闭。0 个 open issue；最近 100 条 issues/PRs 均为 PR（#137 为 open 的 dependabot）。根目录还有 `Dockerfile`（stdio，`CMD ["node","packages/mcp-server/dist/index.js"]`，无 EXPOSE、无端口）、`server.json`（registry 条目，transport `stdio`，3 个可选环境变量）、`smithery.yaml`（stdio `npx -y @cedulon/mcp-server`）、`glama.json`、`THREAT_MODEL.md`。

## 传输面

- **纯 stdio。** 仅 `new StdioServerTransport()` + `server.connect(transport)`；无 HTTP/SSE/WS 代码、无监听、无端口、无 `--transport` 参数、无网络客户端。原始探针 stdout 16 行、16 行 JSON、0 行非 JSON，stderr 0 B；带状态文件时 3 行、3 行 JSON。
- **入站鉴权：** 无需（stdio 进程继承启动者权限）；不从 env 读取凭据——策略旋钮为 `CEDULON_MAX_AMOUNT`（10）、`CEDULON_MAX_CUMULATIVE`（30）、`CEDULON_MAX_PAYMENTS`（3）、`CEDULON_WINDOW_MS`（3600000）、`CEDULON_ALLOWED_PAYEES`（`payee-1`）、`CEDULON_ALLOWED_CURRENCIES`（`USD`）、`CEDULON_ALLOWED_TOOLS`、`CEDULON_PAYER`（`payer-1`）、`CEDULON_STATE_PATH`。
- **Host / Origin / CORS：** 不适用（无监听）。
- **状态文件（可选 `CEDULON_STATE_PATH`）：** 首次保存时才创建；父目录 `mkdirSync(..., {recursive:true, mode:0o700})`，先写 `.name.<pid>.tmp`（0600）再 `renameSync`（原子）；`assertNoSymlink` 逐级检查祖先目录和文件本身（路径为符号链接 → `Error: cedulon-state-symlink`，exit 1，目标文件未被创建）；乐观指纹（state 文件 sha256）把并发写转成 `state-conflict`。实测：目录 700、文件 600、`cedulon_status.stateProtection` = `owner-only`。POSIX 上状态文件以 PEM 形式保存 mock rail 的 Ed25519 收据私钥（`keys.receiptPrivatePem`）；Windows 上由 DPAPI 包装（`receiptPrivateDpapi`，`powershell.exe` 调 PowerShell `ProtectedData`，超时 15 s），状态报 `encrypted-at-rest`；README 写明“demo keys … Do not commit that file”，且 rail 为 mock（无钱包、无 RPC、无网络）。
- **默认不写盘：** 在全新空 HOME 且未设 `CEDULON_STATE_PATH` 时，一次 `cedulon_spend` + `cedulon_audit` 会话后 home 目录仍为空（dpapi 只在保存时的 `keysForDisk()` 内调用，且仅 `win32`）。

## 工具与实测（Node v22.24.0）

- `initialize` → `serverInfo {"name":"cedulon","version":"0.25.0"}`，capabilities `tools`。`tools/list` → **5 个工具，5/5 带 annotation**（`cedulon_spend`：readOnly false / destructive false / idempotent false / openWorld false + title；其余四个 readOnly true、openWorld false + title）。
- `cedulon_status` → version 0.25.0、策略摘要、`receiptCount`、`chainHead`、`stateProtection`（默认 `in-memory`；0600 状态文件 + 0700 目录时为 `owner-only`）。
- `cedulon_spend` 实测规则（策略 fail-closed；所有拒绝均 `isError: true`，`{"ok":false,"reason":…}`）：nonce 短于 32 字符 → `nonce-too-short`；金额 `"01"` / `"-1"` → `malformed-amount`；首次合法消费（`amount 5`、`USD`、`payee-1`、32 位 hex nonce）→ `ok:true` 并返回已签 COSE 收据（claims 含 payer、payee、amount、currency、policyHash、noManifest、x402PaymentRef、timestampMs、nonce、prevReceiptHash、outcome settled）；同一 nonce 再次调用 → `replay-nonce`；`50` → `limit-amount`；`EUR` → `scope-currency`；收款方 `evil` → `scope-payee`；已允许 3 笔后第 4 笔 → `velocity`；`{}` → `malformed-amount`。链式衔接：第 2 张收据的 `prevReceiptHash` 等于第 1 张的 hash。
- `cedulon_audit` → `ok:true`、`summary:"audit: balanced"`、`findings:[]`，warnings `unauthenticated-extract` / `unauthenticated-issuer`（文档化的条件保证），并给出各分类 `counts`。带 `extraSettlements:[{ref:"ghost",amount:"5",currency:"USD",timestampMs:…}]` → `ok:false`，对 `ghost` 报 `settlement-without-receipt`。`extract: null` → isError `extract: expected an object { body, signature, publicKeyPem }`；extract 的 key 非 PEM → isError `extract: publicKeyPem must be an SPKI PEM public key`；`extraSettlements: "x"`（非数组）被静默当作缺省（schema 声明为 array，但 handler 走 low-level Server 不做 schema 校验——仅观察项）。
- `cedulon_verify_receipt`：无 `receipt` → `{"ok":false,"receipt":false,"issuerCheckedAgainstSuppliedKey":false}`（非 isError）；合法收据 → `ok:true`、`issuerCheckedAgainstSuppliedKey:false`（自指校验，工具描述已警告）；带同 key 的 `expectIssuerKeyPem` → `ok:true`、`issuerCheckedAgainstSuppliedKey:true`；篡改收据（`amount` 3→4）并带 `expectIssuerKeyPem` → `ok:false`、`receipt:false`、`issuerCheckedAgainstSuppliedKey:true`。
- `cedulon_export_ledger` → `scenario:"balanced"`、`banner:"BALANCED"`，收据/结算/检查点数组均带 hash。
- 未知工具 `nope` → `isError:true`、`{"ok":false,"reason":"unknown-tool"}`。官方 SDK 1.32.3 `Client` + `StdioClientTransport`：`CONNECTED`，5 个工具、5 个带 annotation，1 次 spend、3 次 verify、3 次 audit、status —— **0 次 `TRANSPORT_ONERROR`**。

## 观察项（未上报）

- 上游 `master` 领先已发布的 0.25.0：`packages/mcp-server/src/extract.ts` 已从 `index.ts` 拆出，并新增可选 `pqCoseHex` 字段；已发布 `dist/`（0.25.0，2026-12-16）只含 `index.js`、`session.js`、`journal.js`、`dpapi.js`。属版本/文档漂移，非缺陷。
- `asExtraSettlements` 对非数组返回 `undefined`，即类型错误的 `extraSettlements` 被忽略而非拒绝；schema 声明为 `array`，handler 使用 low-level `Server` 未做 schema 校验，因此未知的多余属性同样被忽略。
- POSIX 状态文件以 PEM 保存演示私钥；由 0600/0700、符号链接拒绝和从磁盘读回真实模式的状态字段兜底。Windows 用 DPAPI。
- 仓库根 `SECURITY.md` 要求可利用漏洞走邮件而非公开 issue；本例无可报内容。

## 方法说明

- tarball 取自 `registry.npmjs.org`（sha1 与 `dist.shasum` 核对一致），解包后把 `package.json`+`dist/` 复制进 `tmp/c482/proj/app`，`npm install --omit=dev --no-audit --no-fund --registry=https://registry.npmjs.org/` → 32 MB `node_modules`（SDK 1.32.3、`@cedulon/*` 0.25.0），rc 0。
- 探针：`tmp/c482/proj/p1.mjs`（stdio 原始 JSON-RPC，精简 env，假 HOME `/tmp/c482_home`，4.5–5 s 窗口，统计 stdout JSON/非 JSON 行数）、`tmp/c482/proj/p2.mjs`（官方 SDK 1.32.3 `Client`）、`tmp/c482/proj/p1b.mjs`（全新空 HOME）。未调用真实钱包、RPC 或网络；rail 为进程内 mock。

