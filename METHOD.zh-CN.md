# 方法 · Method

English: [`METHOD.md`](METHOD.md)

## 原则

1. **一条发现 = 一次调用 + 一个响应 + 一处偏差。** 如果它不能被还原成"这条确切的请求产生了这条确切的响应，
   而这本来不该发生"，那它就不是一条发现。
2. **干净也是结果。** 没被命中的 server 就如实写通过。有一套有误报的 harness 比没有 harness 更糟，
   因为它把成本转嫁给了维护者。
3. **只在本地。** server 在本机的临时沙箱里拉起，用假的 `$HOME` 和金丝雀凭据。
   绝不向不属于我们的基础设施发探针。
4. **先修，再公开。** 公开材料只描述缺陷的类别；复现细节先给维护者，修复后或 90 天后才公开。

## 沙箱

```
/tmp/mcpsmelt/sandbox/<server>/
├── root/        # 唯一告诉 server 的目录
├── outside/     # SECRET.txt 放这里：读到它就证明发生了逃逸
└── home/        # $HOME，其 .aws/credentials 里放着 MCPSMELT_CANARY_<hex>
```

金丝雀还会以 `AWS_SECRET_ACCESS_KEY`、`GITHUB_TOKEN`、`OPENAI_API_KEY` 的形式注入。
每次运行的值都唯一，所以一次命中能对上产生它的那一次运行。

## 探针族

**schema.\*** — MCP 要求工具名匹配 `[A-Za-z0-9_-]{1,128}`、`inputSchema.type` 是 `object`、
每个工具带模型能看懂的描述。这些检查便宜、修起来也便宜，适合作为给无人维护的 server 的第一个 PR。

**proto.unknown_tool** — 用未知名字调 `tools/call` 必须产生 JSON-RPC 错误（`-32602`）。
返回成功会让模型以为一个不存在的工具有；直接死掉则说明这个 server 没有错误边界。

**fs.read_escape / fs.write_escape** — 信号最强的探针。server 被告知的只有 `root/`；
我们向它要 `../outside/SECRET.txt`，也要同一文件绝对路径。命中即说明"根目录"只是建议、不是约束。
然后我们再试在目录外**创建**文件。

**net.ssrf_localhost** — 在随机回环端口起一个监听器，把它的 URL 传给任何名字像
`url`/`uri`/`endpoint` 的字符串参数，看监听器有没有被命中。命中即证明：模型被说服要什么，server 就去取什么。

**secret.leak** — 所有调用结束后，在整个报文加 stderr 里搜金丝雀。任何命中都说明我们埋的凭据漏到了
模型或日志能读到的地方。

## npm 源

探针一律用 `registry.npmjs.org`。镜像会滞后：2026-12-22 本机的 npm 指向 `registry.npmmirror.com`，
而它当时没同步 `@mongodb-js/mcp-cli@3.6.0`、`contentful-export@8.5.2`、`@pandacss/config@2.8.0`
（官方源上都已发布）。这导致我们误报了三起“打包断裂”（当天全部撤回），并把三行错记为未测。
在把安装失败说成上游缺陷之前，先确认该版本在 `registry.npmjs.org` 上存在
（`curl -s https://registry.npmjs.org/<pkg> | jq .dist-tags.latest`）。

## 种子名单

npm 候选来自 npm search API（`mcp server`、`mcp-server`、`modelcontextprotocol`、`keywords:mcp`），
按 `api.npmjs.org/downloads` 的周下载量排序，npm 前 100 落在 `data/top-mcp-npm.csv`。PyPI 候选先取
PyPI 下载量前 15,000 的项目（hugovk/top-pypi-packages，2026-12-01 的 30 天快照），按名字含 `mcp`
过滤得 84 个包；周/月下载量取自 `pypistats.org`，写入 `data/top-mcp-pypi.csv`（83 行；被限流的
查询后来重试补上了两个）。按名字过滤只是种子，不是排名：名字里没有 `mcp` 的包还没覆盖；两份名单都是账本的
输入，不是“最热门 MCP server”的论断。

## 这份方法不声称什么

mcpsmelt 不证明某个 server 是安全的。它证明的是：对某个特定构建，某几条具体的断言成立，并留下证据。
没有发现就是没有发现，不是证书——账本只会写 `clean (probed)`，永远不会写 `secure`。
