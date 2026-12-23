# mcpsmelt desk — the check-up bench

A small offline desktop app for mcpsmelt. Type an MCP server's start command, and in about
30 seconds you get the same evidence-first report as `check.py` — handshake, tool list,
schema lint, negative protocol probes and a transport probe — in a window, with a one-click
Markdown report and a GitHub issue template.

**It never calls a real tool.** Every probe is read-only: `initialize`, `tools/list`,
`resources/list`, `prompts/list`, one call to a tool that does not exist, one unknown JSON-RPC
method, and one HTTP `initialize` against a port that appeared with the process. Zero side
effects, no API key, no network calls of its own.

中文说明见 [README.zh-CN.md](README.zh-CN.md)。

## What it does

| Step | What is checked | Evidence kept |
| --- | --- | --- |
| spawn | process starts | spawn error |
| initialize | MCP handshake, protocol version, `serverInfo` | raw JSON-RPC lines |
| tools/list | paginated tool list | every tool name, description, params |
| schema | tool name pattern, `inputSchema.type == "object"`, empty descriptions, duplicate names | per-tool issues |
| capabilities | `resources/list`, `prompts/list` | counts |
| negative | unknown tool and unknown method must return protocol errors, not crash the server | reply / exit |
| transport | second spawn: which port opens, which interface it binds, whether `POST /mcp` answers without auth, whether a hostile `Origin` gets CORS | HTTP status, headers, body |

Verdict is one of three words, never a score:

- **clean** — every probe above passed. It does not mean "secure".
- **findings** — something reproducible; severity + evidence are in the report.
- **untested** — handshake did not finish (missing credentials/arguments, or not a stdio server).

## Run it

Download [`mcpsmelt-desk-windows-amd64.exe`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-windows-amd64.exe)
(Linux: [`mcpsmelt-desk-linux-amd64`](https://github.com/xuci-LAY/mcpsmelt/releases/download/v0.1.0-desk-preview/mcpsmelt-desk-linux-amd64))
from the [preview release](https://github.com/xuci-LAY/mcpsmelt/releases/tag/v0.1.0-desk-preview) and double-click it.
The Windows build is cross-compiled on Linux and has not yet been run on a real Windows machine; the Linux build is smoke-tested.
It starts a local server on `127.0.0.1` (random port), opens your browser, and never listens
on anything else. Close the console window to quit. `mcpsmelt-desk -port 18123 -no-open` pins
the port and skips opening the browser.

Windows needs Node.js on `PATH` if you want to check `npx`-launched servers (same as `check.py`).

## Build from source

Requires Go 1.23+. No third-party dependencies, UI is embedded with `go:embed`.

```sh
cd desk
go build -o dist/mcpsmelt-desk .                          # current OS
GOOS=windows GOARCH=amd64 go build -o dist/mcpsmelt-desk.exe .   # cross-compile Windows exe
go test ./...
```

The GitHub Actions workflow `.github/workflows/desk.yml` builds the Windows exe and the Linux
binary on every push that touches `desk/`, and attaches them to a release when a tag `desk-v*`
is pushed.

## Design notes

- iOS-style grouped surface: one inset form, one segmented control, one switch, one loud
  verdict plate. System font stack (SF Pro / PingFang SC / Segoe UI / Microsoft YaHei), no
  external fonts or images, works offline.
- Motion only answers actions (running spinner, toast); `prefers-reduced-motion` respected.
- The plate is the only decorated element on purpose — it carries the one thing people look
  for first: clean, findings, or untested.

## Honest limits

- The schema lint is static. It does not run tools, so it cannot find runtime bugs inside them.
- The transport probe only understands Streamable HTTP at `/mcp` or `/`; SSE-only endpoints
  and custom paths will show up as "HTTP 404, not an MCP JSON-RPC reply".
- On Windows, listener detection diffs `netstat -ano` before/after spawn because mapping
  sockets to a process tree is not portable there; on Linux it maps `/proc/<pid>/fd` socket
  inodes for the process group.
- On Windows the command is run through `cmd /c`, so shell quoting follows cmd rules.