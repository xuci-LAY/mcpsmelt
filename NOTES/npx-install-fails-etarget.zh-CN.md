# `npx @smartbear/mcp` 不是超时，是装不上：一个 `^` 范围遇上了一个不存在的精确版本

*Mcpsmelt 账本里的一篇短文。一个包是案例；数字来自 `data/ledger.json`，加上 2026-12-26 的现场复测。不打分。*

开始 timeout 复跑时，账本 981 行里有 94 行是 `timeout`（9.6%，717,784 次周下载）。`timeout` 一行只说明"探测窗口内没握手"。有空时我们会复测下载量最大的 timeout 行；这一行根本不是慢。

## 这个包

`@smartbear/mcp`，npm，周下载 25,820，最新 0.48.0 于 2026-12-16 发布。账本该行判 `timeout`，备注是"裸 `npx -y` 下 55 秒无握手；给它产品 token 的假值（`BEARQ_API_TOKEN`、`BUGSNAG_AUTH_TOKEN` 等）后 60 秒仍无握手"。

## 真跑起来会发生什么

```sh
npx -y @smartbear/mcp
# npm error code ETARGET
# npm error notarget No matching version found for @amplitude/analytics-core@2.69.0.
```

server 进程从来没启动过——先挂在依赖安装上。空缓存下 `npm install --dry-run @smartbear/mcp@0.48.0` 结果一样（Node 22.24、npm 10.9.9、Linux x64）。

## 为什么

- `@smartbear/mcp@0.48.0` 依赖 `"@amplitude/analytics-node": "^1.5.71"`，是范围，不是精确版本。
- 这个范围现在解析到 `@amplitude/analytics-node@1.6.5`（2026-12-23T00:11:50Z 发布），而它**精确**钉死了 `"@amplitude/analytics-core": "2.69.0"`。
- `@amplitude/analytics-core@2.69.0` 在 npm 上不存在（404）。core 已发布的最新版本是 2.68.1（2026-12-21T17:22:06Z），`latest` 标签还停在 2.68.0。上一个版本 analytics-node 1.6.4 钉的是 2.68.1，存在。

所以从 2026-12-23 起，任何全新安装 `@smartbear/mcp`（以及任何范围允许 analytics-node 1.6.5 的包）都在跑自己代码之前就 ETARGET 失败。包本身 12-23 没发版，是依赖发版把它弄挂了。

## 今天能用的绕法

把传递依赖钉回最后一个好的版本（用 `npm install --dry-run` 验证过，能解析出 `@amplitude/analytics-node 1.6.4` + `@amplitude/analytics-core 2.68.1`）：

```json
"overrides": { "@amplitude/analytics-node": "1.6.4" }
```

`npm install --dry-run @smartbear/mcp@0.48.0 --before 2026-12-22` 也能解析——从另一头证明只有 12-23 那次 analytics-node 发版把本来能装的包变成了装不上。

对包作者来说最小修法就是同一个：把 `@amplitude/analytics-node` 钉到 `1.6.4`（或加 overrides），等 Amplitude 补发 `analytics-core@2.69.0` 再放开。发布前对**已发布 tarball**（而不是 monorepo 的 lockfile）跑一次干净的 `npm install` 冒烟测试，就能在发版前抓住这一类问题。

## 同一天的另一个方向

用 60 秒窗口复测同一批 timeout：`@phantom/mcp-server@1.2.14` 正常完成 `initialize`——31 个工具，`serverInfo: {"name":"phantom","version":"3.0.5"}`，`protocolVersion: 2025-06-18`，没有监听端口，无发现。它那行是 35 秒窗口下判的 `timeout`。冷缓存下第一次 `npx` 要下载解包整棵依赖树，网络慢时很容易超过 35 秒。

## 为什么写进短文

- **"超时"是探测结果，不是诊断。** 它至少混着三种情况：首次安装慢（phantom）、进程在监听前就退出（reaatech 的 `argv[1]` 案）、根本装不上（本案）。npm 的 stderr 会说是哪一种——本案的答案一直就在检查输出里。
- **`package.json` 里的 `^` 范围，押的是别人下一次发版。** 一个传递依赖发布了指向注册表里还不存在（或被撤下）的精确版本，你的安装就会按别人的时间表挂掉。
- **先查安装，再等握手。** 如果 `npx -y <pkg>` 连解析都过不了，再等多久都不会有握手；探针应当记下 npm 的退出码和第一行报错，而不是记一个"timeout"。

数据：`data/ledger.json` 里 `@smartbear/mcp` 与 `@phantom/mcp-server` 两行；注册表元数据来自 `npm view` 和 2026-12-26 现场 `npm install --dry-run`（Node 22.24、npm 10.9.9、Linux x64）。
