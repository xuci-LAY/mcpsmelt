# mcpsmelt 体检台（desk）

mcpsmelt 的离线桌面版。输入 MCP server 的启动命令，约 30 秒拿到和 `check.py` 同源、证据优先的报告：
握手、工具清单、schema 静态校验、协议负向探针、传输层探针；窗口里一键复制 Markdown 报告或
GitHub Issue 模板。

**全程不调用任何真实 tool。** 每个探针都是只读的：`initialize`、`tools/list`、`resources/list`、
`prompts/list`、一次对不存在工具的调用、一个未知 JSON-RPC 方法，以及一次针对进程新开端口的
HTTP `initialize`。零副作用、不需要 API Key、自身不联网。

English: [README.md](README.md)

## 它检查什么

| 步骤 | 内容 | 留下的证据 |
| --- | --- | --- |
| 启动进程 | 进程能否起来 | 启动错误 |
| initialize | MCP 握手、协议版本、`serverInfo` | 原始 JSON-RPC 行 |
| tools/list | 分页拉取全部工具 | 工具名、描述、参数 |
| schema | 工具名规则、`inputSchema.type == "object"`、空描述、重名 | 每个工具的问题 |
| 能力清点 | `resources/list`、`prompts/list` | 数量 |
| 负向探针 | 未知工具、未知方法必须返回协议错误，而不是把 server 弄崩 | 回复 / 退出状态 |
| 传输层 | 二次启动：开了哪个端口、绑在哪个网卡、`POST /mcp` 是否免鉴权、恶意 `Origin` 能否拿到 CORS | HTTP 状态、响应头、响应体 |

结论只有三个词，永远不打分：

- **干净**：上面所有探针都通过。不代表"安全"。
- **发现问题**：有可复现的问题，严重级别和证据都在报告里。
- **测不出来**：握手没完成（缺凭据/参数，或者它根本不是 stdio server）。

## 使用

从[预览版 release](https://github.com/xuci-LAY/mcpsmelt/releases/tag/v0.1.0-desk-preview) 下载 [`mcpsmelt-desk-windows-amd64.exe`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-windows-amd64.exe)（Linux：[`mcpsmelt-desk-linux-amd64`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-linux-amd64)）后双击即可。Windows 版是在 Linux 上交叉编译的，尚未在 Windows 真机验证；Linux 版已冒烟。它只在本机 `127.0.0.1` 的随机端口起服务并
打开浏览器，关掉控制台窗口即退出。`mcpsmelt-desk -port 18123 -no-open` 可以固定端口、不自动开浏览器。

Windows 上测 `npx` 启动的 server 需要 `PATH` 里有 Node.js（和 `check.py` 一样）。

## 从源码构建

需要 Go 1.23+，零第三方依赖，界面用 `go:embed` 打进二进制。

```sh
cd desk
go build -o dist/mcpsmelt-desk .                          # 当前系统
GOOS=windows GOARCH=amd64 go build -o dist/mcpsmelt-desk.exe .   # 交叉编译 Windows exe
go test ./...
```

`.github/workflows/desk.yml` 会在 `desk/` 有改动的 push 时构建 Windows exe 与 Linux 二进制；
打 `desk-v*` 标签时会附到 release 上。

## 设计说明

- iOS 风格的分组表单：一个内嵌表单、一个分段控件、一个开关、一块唯一高调的结论铭牌。
  只用系统字体栈（SF Pro / PingFang SC / Segoe UI / 微软雅黑），没有外部字体、图片，完全离线可用。
- 动效只用于回应操作（运行中的转圈、复制提示）；支持 `prefers-reduced-motion`。
- 结论铭牌是整页唯一被装饰的元素，因为它承载用户第一眼要找的东西：干净、发现问题，还是测不出来。

## 如实说明局限

- schema 校验是静态的。不执行工具，所以查不到工具内部的运行时 bug。
- 传输层探针只认 `/mcp` 或 `/` 上的 Streamable HTTP；只支持 SSE 或自定义路径的 server 会显示
  "HTTP 404，不是可用的 MCP JSON-RPC 应答"。
- Windows 上端口归属用启动前后 `netstat -ano` 的差集判断（系统没有可移植的进程树—socket 映射）；
  Linux 上是读 `/proc/<pid>/fd` 的 socket inode 按进程组归属。
- Windows 上命令通过 `cmd /c` 执行，引号规则遵循 cmd。