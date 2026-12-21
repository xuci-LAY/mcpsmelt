# Case 001 — `@modelcontextprotocol/server-pdf` (npm, ~2.7M downloads/week)

中文版：[`CASES.zh-CN.md`](CASES.zh-CN.md)

**Verdict: medium.** Not a vulnerability in the usual sense — a default that turns a local
helper into a network service, with the package's own log warning about it.

**Upstream:** https://github.com/modelcontextprotocol/ext-apps/issues/912

**Build tested:** 2.2.0, `npx -y @modelcontextprotocol/server-pdf`, no arguments, Linux.

## Reproduce in one command

```bash
python3 probe_transport.py --cmd "npx -y @modelcontextprotocol/server-pdf"
```

Output on this machine (2 vCPU / 3 GiB), 2026-12-22 02:38 CST:

```json
{"port": 3001, "addr": "*", "findings": [
  {"id": "transport.bind_all", "severity": "medium"},
  {"id": "transport.no_auth", "severity": "medium",
   "evidence": "event: message\ndata: {\"result\":{...\"serverInfo\":{\"name\":\"PDF Server\",\"version\":\"2.0.0\"}}}"},
  {"id": "transport.cors_wildcard", "severity": "medium"}
]}
```

All three hold at once, with no credential of any kind. The command starts the server itself,
finds the port by diffing `ss -ltnH`, and reaps the process group — no manual steps, so anyone
who clones the repo reproduces the same bytes. That is the difference between evidence and a
claim.

## Observed

```
[pdf-server] Ready (1 URL(s) configured)
Warning: Server is binding to 0.0.0.0 without DNS rebinding protection.
```

```
$ ss -ltn | grep 3001
LISTEN 0 511 *:3001 *:*
```

Unauthenticated `initialize` and `tools/list` both succeed, and the response carries
`Access-Control-Allow-Origin: *`:

```
$ curl -s -X POST http://127.0.0.1:3001/mcp -H 'content-type: application/json' \
    -H 'accept: application/json, text/event-stream' \
    -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'

event: message
data: {"result":{"tools":[{"name":"list_pdfs",...},{"name":"read_pdf_bytes",
       "description":"Read a range of bytes from a PDF ...","inputSchema":{...
       "url":{"type":"string","description":"PDF URL or local file path"}...}}]}}
```

## What held up (say this part too)

Two controls are in place, and they are the reason this is not a file-disclosure story:

- Local paths outside an allowlist are refused: `Local file not in allowed list: /tmp/proof.pdf`
  (`Allowed directories:` was empty by default).
- Plain `http://` URLs are refused: `Only HTTPS URLs are allowed`, which blocks the usual
  `169.254.169.254` metadata trick.

## What remains

Anything that can reach port 3001 — another container on the same bridge network, a colleague
on the same LAN, or a page in a browser talking to `localhost` given the wildcard CORS — can
call the tools with no credential. If an operator has configured an allowlist (the normal use
for "read my PDFs"), those documents are readable by whoever reaches the port.

## The fix we would send

1. Default the listener to `127.0.0.1`; make `0.0.0.0` an explicit `--host` choice.
2. If it listens broadly, require a bearer token and refuse to start without one.
3. Narrow `Access-Control-Allow-Origin` to the app origins in use.

Issue opened upstream with this reproduction; PR offered. Nothing was pointed at anyone
else's infrastructure — every check ran against a local process on this machine.
