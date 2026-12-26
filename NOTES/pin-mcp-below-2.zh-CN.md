# 只要钉住 `mcp<2`，五个 PyPI server 就能越过导入崩溃：3 个 clean、1 个 finding、1 个要凭据

*一篇来自 Mcpsmelt 账本的短笔记。数字来自 `data/pypi_wontstart_pinned_recheck.json`（2026-12-26 复跑）和 `data/ledger.json`（981 行）；`serper-mcp-server` 的崩溃在 2026-12-27 重新确认过。不打分。*

PyPI 上的 `mcp` SDK 在 2026-12-23 发布了 2.4.1（2.0.0 是 2026-07-28）。一个只写了 `mcp[cli]>=1.6.0`、没写上界的包，在全新的 `uvx` 环境里会解析到 2.4.1——而 `mcp` 2.x 删掉了 1.x 的装饰器和 `mcp.server.fastmcp` 模块。进程在回答 `initialize` 之前就退出了。账本把它们记作 `won't start`：不假，但把原因盖住了。

## 典型例子

`serper-mcp-server` 0.0.10（PyPI，周下载 30,022）的依赖写的是 `mcp[cli]>=1.6.0`。今天全新安装会解析到 `mcp` 2.4.1，然后死在第一个装饰器上：

```
File ".../serper_mcp_server/server.py", line 41, in <module>
    @server.list_tools()
AttributeError: 'Server' object has no attribute 'list_tools'
```

这个崩溃上游已经有人报了（[garylab/serper-mcp-server#6](https://github.com/garylab/serper-mcp-server/issues/6)，另一位报告者，给的修法也是钉 `mcp<2`）。账本多做的那一步是：把大版本钉回去，看看崩溃底下是不是真有一个能跑的 server。

## 五个 `won't start` 包，用 `mcp<2` 复跑

`uvx --with 'mcp<2' <pkg>`，全新环境，不设任何环境变量，30 秒窗口。五个包，**周下载合计 83,507**：三个顺利完成握手，一个启动后踩中探针，一个过了导入关但要凭据。

| 包（PyPI） | 周下载 | 裸 `uvx` | 加 `mcp<2` 后 | 结论 |
|---|---:|---|---|---|
| `serper-mcp-server` 0.0.10 | 30,022 | rc=1：`'Server' object has no attribute 'list_tools'` | 13 个工具，protocol 2025-06-18 | **finding（medium）**：未知工具名返回 success 结果（`isError: false`，文本 `Error: Tool … not found`）而非 `-32602` —— 已报 [garylab/serper-mcp-server#7](https://github.com/garylab/serper-mcp-server/issues/7) |
| `mcp-google-sheets` | 20,720 | rc=1：`No module named 'mcp.server.fastmcp'` | 能导入，随后 rc=1：`All authentication methods failed. Please configure credentials.`（`mcp_google_sheets/server.py:155`） | 钉住后 needs credentials |
| `chroma-mcp` | 19,676 | rc=1：`ImportError: cannot import name 'eval_type_backport' from 'pydantic._internal._typing_extra'` | 同时钉 `mcp<2` **和** `pydantic<2.10`：13 个工具，protocol 2024-11-05 | 钉住后 clean (probed) |
| `office-powerpoint-mcp-server` | 9,530 | rc=1：`No module named 'mcp.server.fastmcp'` | 可执行名是 `ppt_mcp_server`、不是包名：`uvx --with 'mcp<2' --from office-powerpoint-mcp-server ppt_mcp_server` → 37 个工具 | 钉住后 clean (probed) |
| `github-mcp-extensions` | 3,559 | rc=1：`No module named 'mcp.server.fastmcp'` | 9 个工具，protocol 2025-06-18 | 钉住后 clean (probed) |

同样的模式早先也在 `timeout` 桶里出现过：`mcp-server` 0.1.4（17,635/周）只声明了 `mcp>=1.6.0`，加 `mcp<2` 后完成 `initialize`、4 个工具（见 [timeout-verdict-or-crash.zh-CN.md](timeout-verdict-or-crash.zh-CN.md)）。

这张表说明两件事：

1. **账本的判词不动。** `data/ledger.json` 仍然把这五个记为 `won't start`，因为裸 `uvx <pkg>` 就是起不来。钉版本的结果另放在账本旁边的 `data/pypi_wontstart_pinned_recheck.json`，原始记录在 `findings/<pkg>.check.json`。因为手工改了环境能跑就改判词，那账本描述的就是没人会用的装法。
2. **五个里有四个在崩溃底下有活着的 server。** `won't start` 回答的是“今天按原样装能起来吗”，不是“这里有没有一个 server”。对一个月前刚发版、突然“起不来”的包作者，这个区别很重要。

## 给包作者

- **给依赖加上界。** 在 `pyproject.toml` 写 `mcp[cli]>=1.6.0,<2`（或者迁到 2.x API）。`postgres-mcp` 0.4.0 正是这么做的——`mcp[cli]<2.0,>=1.25.0`——在账本里就是干净的 9 工具 server，用户不需要任何钉版本。
- **拿发布出去的 tarball 在干净环境里测。** 断在依赖解析上，不在你的工作区：12-23 之前建的本地 venv 里还是 `mcp` 1.x，永远看不到这个问题。这是 [npx-install-fails-etarget.zh-CN.md](npx-install-fails-etarget.zh-CN.md) 里 npm `ETARGET` 的 PyPI 版：没写上界的范围被一个依赖挪动撞上了。
- **顺便检查可执行文件名。** `office-powerpoint-mcp-server` 的 console script 叫 `ppt_mcp_server`；加了 pin 之后 `uvx office-powerpoint-mcp-server` 也起不来 server。

## 普通用户现在可以

```sh
uvx --with 'mcp<2' serper-mcp-server
uvx --with 'mcp<2' --with 'pydantic<2.10' chroma-mcp
uvx --with 'mcp<2' --from office-powerpoint-mcp-server ppt_mcp_server
uvx --with 'mcp<2' mcp-google-sheets     # 仍然需要 Google 凭据
```

这些都是止血用法，直到各包自己写上界或完成迁移；复跑结果已经归档，下一轮可以看这五个里谁修了。