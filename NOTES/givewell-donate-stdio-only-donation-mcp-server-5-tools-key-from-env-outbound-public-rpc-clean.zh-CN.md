# `givewell-donate` 1.1.0：只用 stdio 的捐赠 MCP server，5 个工具，私钥读自环境变量，出站只到公共链 RPC——0 个监听 socket——clean（20/周）

**结论。** `givewell-donate` 1.1.0（bin `givewell-donate` / `givewell-donate-mcp` → `mcp/server.js`，MIT，21 个文件、解包 78,656 B）是一个本地 stdio MCP server，提供 5 个向 GiveWell 捐 BTC、ETH 或 USDC 的工具：`get_donation_address`（无需 key）、`prepare_donation`（无需 key，生成未签名交易）、`broadcast_signed_donation`（无需 key，校验目的地后代广播）、`check_donation_balance` 与 `donate_to_givewell`（需要 `GIVEWELL_DONOR_KEY`，由操作者通过环境变量主动提供的钱包）。收款地址是 `lib/*.js` 里的常量，任何工具参数都无法改向。包内还带了 `api/*.js` 的 Vercel serverless handler，属于作者托管部署用的代码，MCP 二进制不会启动它们。

**跑了什么（2026-12-31，VM linux x86_64，node v24.24.0，python 3.12，代理已清；在 `tmp/c365/proj` 里 `npm install --registry=https://registry.npmjs.org`，viem 解析为 2.58.16）。**

| # | 动作 | 结果 |
|---|---|---|
| A | 包结构（`tmp/c365_npm.json`、`tmp/c365/package/`） | 21 个文件、解包 78,656 B，shasum `68b67874…`，tarball sha256 `c1a93606…`；2 个版本（`1.0.0` 2026-08-16T01:39:25Z、`1.1.0` 2026-08-16T02:06:01Z）；MIT；维护者 `ajfrai`；仓库 `ajfrai/givewell-donate` 公开、未归档、`has_issues = true`、无 SECURITY.md、无 advisory；依赖 `@modelcontextprotocol/sdk` ^1.30.0、`viem` ^2.55.16、`bitcoinjs-lib` ^6.1.6、`ecpair` ^2.1.0、`@bitcoinerlab/secp256k1` ^1.2.0；api.npmjs.org 2026-12-23..29 = **20/周**（0/2/2/7/3/3/3） |
| B | 通读源码（`mcp/server.js` 304 行；`lib/eth.js` 108；`lib/usdc.js` 266；`lib/btc.js` 126；11 个 `api/*.js` handler） | `mcp/server.js` 只用 `Server` + `StdioServerTransport`；`mcp/` + `lib/` 中 `.listen(`、`createServer`、`express`、`hono`、telemetry/analytics/sentry/posthog 命中均为 0；`GIVEWELL_DONOR_KEY` 在模块加载时读一次；地址 `GIVEWELL_BTC_ADDRESS = 3Jrros5wN2DR8pL8XoWbtRtYL6yjKRFR9y`、`GIVEWELL_ETH_ADDRESS = 0x4647…6E8E6`、`GIVEWELL_USDC_ADDRESS = 0xDCE1…54831` 是模块常量，没有任何工具输入能覆盖；链上读取走 viem `http()` 默认传输；BTC 辅助函数调 `https://mempool.space/api`；不写文件、不读本地文件 |
| C | 不设 `GIVEWELL_DONOR_KEY` 的 stdio 探针（`tmp/c365/probe_stdio.py` → `tmp/c365/probe_out.txt`） | `initialize` → 协议 2025-06-18，capabilities `{tools:{}}`，serverInfo `givewell-donate` **1.0.0**；`tools/list` → **5 个工具**；`get_donation_address` BTC/ETH/USDC → 三个地址（USDC 带与 ETH 不同的警告，链为 ethereum 已文档化 / base 未文档化）；未知资产 `DOGE` → 结果 `isError:true` `Error: unsupported asset "DOGE"`；`prepare_donation` ETH 0.1 → 未签名对象 `{chainId:1, to:0x4647…, value:"100000000000000000", gas:"21000", type:"eip1559"}`，**无任何网络请求**；`prepare_donation` BTC → `isError:true`；`broadcast_signed_donation` 传 `0xdeadbeef` → `isError:true` `Error: not a valid transaction…`，**未广播**；`check_donation_balance` / `donate_to_givewell` 无 key → `isError:true` `Error: No donor wallet configured…`；未知工具 `no_such_tool` → `isError:true` `Error: unknown tool "no_such_tool"` |
| D | `prepare_donation` USDC 1（无 key，只读链查询） | 返回未签名 ERC-20 `transfer(0xDCE1…54831, 1000000)` 对象 `{chainId:1, to:0xA0b8…6eB48, nonce:0, gas:"63078", maxFeePerGas:"295036937", …}`；间谍记录到 4 次出站 `fetch` 到 `ethereum.reth.rs/rpc`：`eth_getTransactionCount`、`eth_getBlockByNumber`、`eth_maxPriorityFeePerGas`、`eth_estimateGas`——即 viem 默认公共 RPC；再无其他 |
| E | 监听面（探针期间 `ss -ltnpH` → `tmp/c365/ss_during.txt`） | 19 行 = 基线 19 行；**MCP server 拥有 0 个 socket** |
| F | 出站间谍（`NODE_OPTIONS=--require tmp/c361/netspy.cjs`，钩 `http/https.request` 与全局 `fetch`，日志 `tmp/c365/netspy.log`） | 共 **4 次 `fetch`**，全部到 `ethereum.reth.rs:443/rpc`，全部由那一次 `prepare_donation` USDC 触发（C 组调用 0 次）；无遥测主机，payload 中无私钥或环境变量数据 |

**来源。**

- `mcp/server.js`：`const KEY = process.env.GIVEWELL_DONOR_KEY;` → `requireKey()` 未设置时抛出固定提示；ETH 路径用 `parseEther`/`sendEth`，USDC 用 `parseUnits(amount, 6)`/`sendUsdc`；`broadcast_signed_donation` → `relayOnChain` → `relayEth`（遇 `WRONG_DEST` 回退到 `relayUsdcTx`）。
- `lib/eth.js` `relaySignedTx()`：`parseTransaction` 解析失败即拒绝；要求 `getAddress(parsed.to) === GIVEWELL_ETH_ADDRESS`，否则 `WRONG_DEST`；要求 `value > 0n`；都满足才 `sendRawTransaction`。`sendDonation()` 检查余额 > 0，按 21,000 gas 计费，失败时 `maxFeePerGas` ×1.5 重试最多 5 次，只发给常量地址。
- `lib/usdc.js` `relayUsdcTx()`：接受发往 `GIVEWELL_USDC_ADDRESS` 的原生转账，或解码 `transfer(address,uint256)` 且收款人等于 `GIVEWELL_USDC_ADDRESS`、金额 > 0；否则 `WRONG_DEST`。链：`ethereum`（官方，USDC `0xA0b8…`）、`base`（GiveWell 未文档化，USDC `0x8335…`）。
- `lib/btc.js`：`MEMPOOL_API = 'https://mempool.space/api'` 用于 UTXO/费率/广播；从 WIF 生成 P2WPKH 钱包；只有 BTC 库和 Vercel `api/` handler 用到它——MCP 工具不做 BTC 广播。
- `api/*.js`：Vercel serverless 函数（`/api` 自描述 JSON、`/api/pay`、`/api/donate`、`/api/relay`、`/api/eth-relay`、`/api/wallets` 等）；README 明写 `/api/pay` 按设计无鉴权，服务器钱包里只能放捐赠款。MCP 二进制不会启动它，这里也未对其做实测。

**备注。**

- (1) clean，不是 finding：只用 stdio 的 MCP server——0 个监听 socket，无 HTTP 面，无遥测；私钥留在本地只用于本地签名；观察到的全部网络流量只是一次未签名交易请求触发的只读公共 RPC 调用。
- (2) 观察项：(a) `serverInfo.version` 报 `1.0.0`，包版本是 `1.1.0`（外观问题）；(b) `prepare_donation`（USDC）和 `check_donation_balance` 通过 viem 默认公共 RPC（探针时为 `ethereum.reth.rs`）读链上状态，这个第三方端点能看到被查询的 `from` 地址与金额；(c) 仓库里的 Vercel HTTP API 文档写明 `/api/pay` 按设计无鉴权，该托管服务不在此 stdio 包的本地传输面范围内；(d) 依赖都是 caret（`^`）范围，tarball 内没有 lockfile——viem 实际装到 2.58.16。
- (3) 未上报：clean，无内容可报（仓库 `ajfrai/givewell-donate` 公开、开 issue、无 SECURITY.md）。
- (4) 未测：带真实 key 的 `check_donation_balance` / `donate_to_givewell`、任何广播（不花主网真钱）、托管的 Vercel API。

**判定：clean (probed)。** 只用 stdio 的捐赠 server：5 个工具，私钥来自环境变量，收款地址硬编码，未知工具 `isError: true`，0 个监听 socket，出站只有公共链 RPC，无遥测。

**证据。** `findings/givewell-donate.stdio.txt`；探针 `tmp/c365/probe_stdio.py` → `tmp/c365/probe_out.txt`；间谍 `tmp/c365/netspy.log`；`tmp/c365/ss_during.txt`；registry `tmp/c365_npm.json`；仓库元数据 `tmp/c365_repo.json`；源码快照 `tmp/c365/package/`。不在 `transport_surface.py` 中（无 socket）。
