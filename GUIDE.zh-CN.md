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

## 2. 未知工具必须大声报错

**症状。** `tools/call` 传一个你没实现的工具名，返回 `{"content": [...]}`，也就是"成功"。
模型于是相信这个能力存在，然后在它上面继续搭。

**修法。** 返回 JSON-RPC 错误：

```python
{"jsonrpc": "2.0", "id": rid,
 "error": {"code": -32602, "message": f"unknown tool: {name}"}}
```

参数不合法同理：`isError: true` 加一句人话，好过让堆栈把绝对路径漏出去。

## 3. 每一个 URL 参数都是 SSRF 入口

**症状。** `fetch_url({"url": "http://169.254.169.254/latest/meta-data/iam/..."})` 返回云凭据。
模型不需要有恶意；它刚读过的一张被投毒的网页就够了。

**修法。** 解析主机名，拒绝 private / loopback / link-local / reserved，每次重定向都重查，限制响应大小。

```python
addr = ipaddress.ip_address(socket.gethostbyname(host))
if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved:
    raise PermissionError(url)
```

## 4. 环境变量就是密钥

**症状。** 一个图省事的工具（`whoami`、`debug`、`env`）把 `os.environ` 整个返回了。那个对象里有
`OPENAI_API_KEY`、`GITHUB_TOKEN`、`AWS_SECRET_ACCESS_KEY`——而模型会很乐意把它整段引用进聊天记录。

**修法。** 白名单 key、按模式打码、永远不要返回整个映射。`mcpsmelt` 会在环境里埋一枚唯一金丝雀，
然后在整个报文里 grep 它；你的 server 一漏，金丝雀就原样现身。

## 5. `shell=True` 等于给了模型一个 root shell

**症状。** `run_cmd({"command": "rm -rf ~"})`。这一条没有恢复余地，也没有任何"模型不会这么干"的辩解
能在提示注入面前站得住。

**修法。** `shell=False` + argv 白名单，`cwd` 钉死在根目录，加超时，绝不把模型给的文本插进命令字符串。

## 6. schema 就是模型读的文档

**症状。** 描述缺失、`inputSchema.type` 不是 `object`、工具名不在 `[A-Za-z0-9_-]{1,128}` 里。
于是模型靠猜，调用失败的样子看着像模型犯错，其实是 schema 的错。

**修法。** 把工具定义当 API 合约：描述写清**什么时候**用它，每个属性都有类型和描述，required 要老实。

---

## 和现成的 MCP 安全扫描器有什么不同？

动态 MCP 扫描器已经有了。比如 Corvus 会按 MCP Security Top 10 对 MCP server 做静态 + 动态测试，
也报出过真实漏洞。这类工作有用，本仓库不打算取代它。区别在**发现之后**：在这里，一条发现要以
"一条命令复现 + 最小修法 + 一个回归测试 +（维护者接受后）上游 PR"收尾；`CASES.md`、`LEDGER.md`
和 issue 链接就是这件事的账。只产出报告、产不出补丁的探针，在我们这里算没干完。

## 这份清单不声称什么

通过这些探针不等于这个 server 安全；它只说明这六类具体错误在那个构建里不存在。
本仓库的账本只会写 `clean (probed)`，永远不会写 `secure`。
