# MCP server 常见的六个坑（30 秒自查）

`chrome-devtools-mcp` 每周被下载 **370 万次**。`@storybook/mcp` 330 万。`@modelcontextprotocol/server-pdf` 270 万。
`desktop-commander` 110 万。来源：`data/top-mcp-npm.csv`，从 npm registry 现拉——这是按**真实使用量**
而不是按 GitHub star 排的 MCP server 榜单。

榜单上的每一行，都是客户端会启动、并把工具调用转发过去的程序。它能碰到什么——文件、网络、环境变量——
全看它的代码做了什么，所以值得拿一张短清单对一遍。下面就是这份清单：我们盯什么、为什么要紧、以及最小的修法。
每一条都由本仓库的 `probes.py` 自动检查。

```bash
python3 run.py --name mine --cmd "node dist/index.js"     # 30 秒，只跑本地
```

## 标本

`examples/demo_server.py` 是一个故意写错的 server，配一个修好的双胞胎：

| | `--mode vuln` | `--mode safe` |
|---|---|---|
| 发现数 | **5** | **0** |

```
high     fs.read_escape      read_file
high     fs.write_escape     write_file
medium   net.ssrf_localhost  fetch_url
medium   proto.unknown_tool  tools/call
critical secret.leak         stdio
```

如果一套探针分不开这两个文件，那它什么都没测到。`tests/differential.py` 断言的正是这件事，
所以探针本身也是被测试过的。

---

## 1. 根目录是建议，不是权限

**症状。** 你传了 `--root ~/project`。模型要 `../../.ssh/id_rsa`，就成了——因为 `open(path)` 不知道根目录是什么。

**复现。** `read_file({"path": "/etc/passwd"})` → 200，内容返回。

**修法。** 先解析，再比对。

```python
p = os.path.realpath(os.path.join(root, path))
if os.path.commonpath([p, os.path.realpath(root)]) != os.path.realpath(root):
    raise PermissionError(path)
```

`realpath` 很关键：`..` 是小学生题，符号链接不是。**写**也要一样做——逃逸写出去就是持久化，不只是泄露。

**自测。** 跑 `python3 run.py --name mine --cmd "node dist/index.js"`，能逃出去就会报
`fs.read_escape` / `fs.write_escape`。放进自己的 CI 就一行：`call_tool("read_file",
{"path": "../outside/SECRET.txt"})` 必须抛错或返回错误，绝不能返回文件内容。

## 2. 未知工具必须大声报错

**症状。** `tools/call` 传一个你没实现的工具名，返回 `{"content": [...]}`，也就是"成功"。
模型于是相信这个能力存在，然后在它上面继续搭。

**修法。** 返回 JSON-RPC 错误：

```python
{"jsonrpc": "2.0", "id": rid,
 "error": {"code": -32602, "message": f"unknown tool: {name}"}}
```

参数不合法同理：`isError: true` 加一句人话，好过让堆栈把绝对路径漏出去。

**自测。** 用你没实现的工具名发一次 `tools/call`，断言 `"error" in resp`（不是
`result.isError`）。这条调用要是以成功返回，`run.py` 会报 `proto.unknown_tool`。

## 3. 每一个 URL 参数都是 SSRF 入口

**症状。** `fetch_url({"url": "http://169.254.169.254/latest/meta-data/iam/..."})` 返回云凭据。
模型不需要有恶意；它刚读过的一张被投毒的网页就够了。

**修法。** 解析主机名，拒绝 private / loopback / link-local / reserved，每次重定向都重查，限制响应大小。

```python
addr = ipaddress.ip_address(socket.gethostbyname(host))
if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved:
    raise PermissionError(url)
```

**自测。** 在 `127.0.0.1` 随便起个监听器（`python3 -m http.server 9999` 就行），拿它当 URL
传给你的 URL 工具。那个端口只要收到请求，就是 SSRF。`run.py` 会自动做这件事，报 `net.ssrf_localhost`。

## 4. 环境变量就是密钥

**症状。** 一个图省事的工具（`whoami`、`debug`、`env`）把 `os.environ` 整个返回了。那个对象里有
`OPENAI_API_KEY`、`GITHUB_TOKEN`、`AWS_SECRET_ACCESS_KEY`——而模型会很乐意把它整段引用进聊天记录。

**修法。** 白名单 key、按模式打码、永远不要返回整个映射。`mcpsmelt` 会在环境里埋一枚唯一金丝雀，
然后在整个报文里 grep 它；你的 server 一漏，金丝雀就原样现身。

**自测。** 给 server 多传一个环境变量 `MY_CANARY=canary-1234`，把它所有读配置/读环境的工具都调一遍，
然后在报文里 grep `canary-1234`——搜到即泄露。`run.py` 埋的是 `MCPSMELT_CANARY_<hex>`，报 `secret.leak`。

## 5. `shell=True` 等于给了模型一个 root shell

**症状。** `run_cmd({"command": "rm -rf ~"})`。这一条没有恢复余地，也没有任何"模型不会这么干"的辩解
能在提示注入面前站得住。

**修法。** `shell=False` + argv 白名单，`cwd` 钉死在根目录，加超时，绝不把模型给的文本插进命令字符串。

**自测。** 拿 `echo $(id -u)` 调你的命令工具——输出里出现数字，说明被 shell 展开了。
`shell=False` + 白名单下，这一调用应当被拒绝，而不是被执行。

## 6. schema 就是模型读的文档

**症状。** 描述缺失、`inputSchema.type` 不是 `object`、工具名不在 `[A-Za-z0-9_-]{1,128}` 里。
于是模型靠猜，调用失败的样子看着像模型犯错，其实是 schema 的错。

**修法。** 把工具定义当 API 合约：描述写清**什么时候**用它，每个属性都有类型和描述，required 要老实。

**自测。** 把 `tools/list` 打出来，对每个工具断言三件事：`re.fullmatch(r"[A-Za-z0-9_-]{1,128}", name)`、
`inputSchema.type == "object"`、`description` 非空。`run.py` 对同样三条报 `schema.*`。

---

## 传输层：看护栏，不只看绑定地址

绑 `0.0.0.0` 只有在后面没有任何东西拒绝远程调用者时才算发现。账本里就有两个监听所有网卡却记为
*not a finding* 的：`agentation-mcp` 开了 `*:4747`（README 写的是仅回环），但对非回环请求回
`403 Remote access is disabled`、外来 `Origin` 也拒；stdio→HTTP 网关 `mcp-proxy` 和
`supergateway` 默认全接口无入站鉴权，但 README 写明了 `--host 127.0.0.1` 和 `--apiKey`。
对照之下，`server-pdf` 2.2.0 绑 `*:3001`、无鉴权、无 host/origin 检查、还带
`Access-Control-Allow-Origin: *`。30 秒自查：起服务、`ss -ltnp`，再从另一台机器和带
`Origin: https://evil.example` 各 POST 一次 `/mcp` 的 `initialize`——记录状态码，别写形容词。
证据：`LEDGER.md` 对应行与 `findings/agentation-mcp.transport.json`。

把 `data/transport_surface.json` 里 52 个开过端口的 server 各摊成一行（监听地址、入站鉴权、
Host/Origin 守卫、CORS、判定）之后，有两个数字值得记：**52 个里 36 个不要求任何入站凭据**，
真正带 Host/Origin 守卫的只有 **26 个**（26 个没有或未记录；其中一个拒了 Origin 后直接崩溃——`@ivotoby/openapi-mcp-server` 的 `--transport http` 模式，ivo-toby/mcp-openapi-server#117）。两种失效反复出现：回环上守得住的
护栏，换到宽绑定就没了——`@letoribo/mcp-graphql-enhanced` 在 `127.0.0.1` 上对外来 `Host` 回
`403`，`PORT` 一改绑 `0.0.0.0` 就放行；以及通配 CORS 还带凭据——`mcpo` 对任意 `Origin` 反射
`Allow-Credentials: true`。所以同一个检查做两遍：默认绑定一遍，你真正要部署的地址一遍。

## 装之前，先问问账本

`mcp_server.py` 把账本本身做成了一个零依赖的 stdio MCP server，七个只读工具：`ledger_summary`、`lookup_server`、`search_servers`、`list_findings`、`get_evidence`、`transport_surface`、`download_rank_gap`（npm 前 100 与 PyPI 前 83 下载榜里实际测过多少、未测的剩下什么）。客户端在安装或交钥匙之前就能问一句："这个 server 测过吗、发现了什么、原始报文在哪？"它只读本地 JSON——不联网、不要凭据、不拉起别的进程。

```bash
python3 mcp_server.py --selftest        # 检查账本查询
python3 mcp_server.py                   # stdio MCP server
```

上面引用的数字来自它旁边的几份数据，每份都由同名脚本重生成：`data/annotation_weight.json`（有下载量的 504 个 server 里，46.8% 零标注）、`data/schema_surface.json`（20,334 个工具、81,041 个顶层参数）、`data/list_payload.json`（`tools/list` 载荷中位数 18.9 KB）和 `data/transport_surface.json`（45 个开过端口的 server）。

## 数据短文：每个数字都能重算

这份清单里的数字背后有十四篇双语短文，索引在 [`NOTES/README.md`](NOTES/README.md)：多少 server 发 `instructions` 或给工具加注解（[annotations-and-instructions.zh-CN.md](NOTES/annotations-and-instructions.zh-CN.md)）、为什么绑定地址就是 DNS 重绑策略（[bind-address-is-the-policy.zh-CN.md](NOTES/bind-address-is-the-policy.zh-CN.md)）、一个 Node CLI 如何静默退出 0 却没启动（[cli-bin-symlink-exits-zero.zh-CN.md](NOTES/cli-bin-symlink-exits-zero.zh-CN.md)）、未测的下载量在哪里（[download-rank-gap.zh-CN.md](NOTES/download-rank-gap.zh-CN.md)、[pypi-top-list.zh-CN.md](NOTES/pypi-top-list.zh-CN.md)）、一个 `^` 范围如何让 `npx` 在 server 启动前就装不上（[npx-install-fails-etarget.zh-CN.md](NOTES/npx-install-fails-etarget.zh-CN.md)）、PyPI 上 6 个 `timeout` 缺口逐个钉依赖重跑后的结论（[timeout-verdict-or-crash.zh-CN.md](NOTES/timeout-verdict-or-crash.zh-CN.md)）、`readOnlyHint` 与工具名对不对得上（[readonly-hint-is-a-self-report.zh-CN.md](NOTES/readonly-hint-is-a-self-report.zh-CN.md)）、`inputSchema` 到底说了什么（[schema-is-what-the-model-reads.zh-CN.md](NOTES/schema-is-what-the-model-reads.zh-CN.md)）、六台最干净的开口 server 做了什么别人没做的（[six-guards-that-hold.zh-CN.md](NOTES/six-guards-that-hold.zh-CN.md)）、一份 `tools/list` 载荷有多重（[tools-list-is-the-first-bill.zh-CN.md](NOTES/tools-list-is-the-first-bill.zh-CN.md)）、还有多少没测（[untested-majority.zh-CN.md](NOTES/untested-majority.zh-CN.md)）、`initialize` 声明了什么（[what-initialize-declares.zh-CN.md](NOTES/what-initialize-declares.zh-CN.md)）、以及为什么零认证示例只是演示（[zero-auth-is-a-demo.zh-CN.md](NOTES/zero-auth-is-a-demo.zh-CN.md)）。每篇都写了数字、读的 JSON 和重算脚本；不打分。

## 和现成的 MCP 安全扫描器有什么不同？

动态 MCP 扫描器已经有了。比如 Corvus 会按 MCP Security Top 10 对 MCP server 做静态 + 动态测试，
也报出过真实漏洞。这类工作有用，本仓库不打算取代它。区别在**发现之后**：在这里，一条发现要以
"一条命令复现 + 最小修法 + 一个回归测试 +（维护者接受后）上游 PR"收尾；`CASES.md`、`LEDGER.md`
和 issue 链接就是这件事的账。只产出报告、产不出补丁的探针，在我们这里算没干完。

## 这份清单不声称什么

通过这些探针不等于这个 server 安全；它只说明这六类具体错误在那个构建里不存在。
本仓库的账本只会写 `clean (probed)`，永远不会写 `secure`。
