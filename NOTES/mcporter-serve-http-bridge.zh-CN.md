# `mcporter serve --http --host 0.0.0.0` 是一个无鉴权网桥：任何能连到端口的客户端都能调用全部工具；文档写了，启动行没写（332,977/周）

**结论。** `mcporter` 0.20.1（npm；2026-12-21..27 周下载 332,977，月下载 1,523,729）是一个把 MCP server 保持长活的 CLI/守护进程；`mcporter serve --http <端口>` 把它们重新暴露成一个 Streamable HTTP MCP 网桥：`/mcp` 暴露全部（工具名 `server__tool` 命名空间），`/mcp/<server>` 暴露单个。默认命令仍是只打印用法的 CLI，`serve` 默认 stdio。`--http` 默认绑定 `127.0.0.1`，`--host 0.0.0.0` 绑定全部网卡。它**没有任何客户端鉴权**——无 token、无 bearer、无 session id——唯一的门是 `Host`/`Origin` 检查。

**实测（2026-12-28，node 22.24.0，linux 虚拟机，隔离 `HOME` 与 `MCPORTER_DAEMON_DIR`，假 keep-alive stdio server 带一个 `echo` 工具）。**

| 运行 | 观察 |
|---|---|
| `mcporter serve --http 47830 --host 0.0.0.0` | stdout `MCPorter serve HTTP bridge http://0.0.0.0:47830/mcp`；无暴露/鉴权警告；`ss`：`LISTEN 0.0.0.0:47830` |
| `initialize`，`Host: 127.0.0.1:47830`，不带任何凭据 | 200，`serverInfo mcporter-serve 0.20.1`，协议 2025-06-18，无 `mcp-session-id`（无状态） |
| 向 `http://<局域网 IP>:47830/mcp` 发 `initialize`、`tools/list`、`tools/call fake__echo`，`Host: <局域网 IP>:47830`，不带 `--allow-host` | 全部 200；调用返回 `ECHO:hello-from-lan-ip` |
| `Host: evil.example` | 403 `Refused Host 'evil.example'. To allow it, use --allow-host evil.example` |
| `Host: 127.0.0.1:47830` + `Origin: http://evil.example` | 403 `Refused Origin 'http://evil.example'...` |
| 默认 `mcporter serve --http 47831` | `ss`：`LISTEN 127.0.0.1:47831`；`initialize` 200 |

**来源。** `dist/serve.js`：`DEFAULT_SERVE_HTTP_HOST='127.0.0.1'`；`bridgeRequestUrl()` 把 `localhost`、任何 IPv4 字面量和方括号 IPv6 字面量 `Host` 一律视为允许（`direct`），再加上监听端口上的绑定名与 `--allow-host`；带 `Origin` 时必须与请求 origin 一致或在 `--allow-host` 内。`serve.js` 里不存在任何凭据检查。上游 `docs/cli-reference.md` L110-142 记录了这些参数和“Forwarded ports and host names”规则，包括“网桥接受任意端口的 localhost 与 IPv4/IPv6 地址”以及“这些检查不鉴权客户端。除非你能控制对监听端口的访问，否则保持回环绑定。”`README.md` 的命令表里没有 `serve`。

**判定。** `not a finding (by design)`——HTTP 属可选、默认回环绑定、异 `Host`/`Origin` 返回 403，且文档明确声明不鉴权。`transport_surface.py` 以 `by_design` 收录（72 → 73）。

**要避的坑。** 一旦放宽绑定（`--host 0.0.0.0`、容器端口映射或隧道），启动行仍然只打印 URL：Host 规则让纯 IP 客户端（包括局域网地址）无需 `--allow-host` 直接通过，任何能连到端口的客户端都能列出并调用所有池化 server 的全部工具。请把网桥放在带鉴权的代理后面，或保持 `127.0.0.1`。

**证据。** `findings/mcporter.transport.txt`；探针文件在 `/tmp/c248/`（`fake.js`、`proj/config/mcporter.json`、`serve_out.txt`、`serve_err.txt`）。
