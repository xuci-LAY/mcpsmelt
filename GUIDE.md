# Six common mistakes MCP servers make (and the 30-second check)

`chrome-devtools-mcp` is downloaded **3.7 million times a week**. `@storybook/mcp` 3.3M.
`@modelcontextprotocol/server-pdf` 2.7M. `desktop-commander` 1.1M. Source:
`data/top-mcp-npm.csv`, generated from the npm registry — this is a ranking of MCP
servers by *actual usage* rather than by GitHub stars.

Every row in that table is a program that a client will launch and route tool calls to.
What it can reach — files, network, environment — is whatever its code does, so it is worth
checking against a short list. The list below is what we look for, why it matters, and the
smallest fix. Each one is checked automatically by `probes.py` in this repository.

```bash
python3 run.py --name mine --cmd "node dist/index.js"     # 30 seconds, local only
```

## The specimen

`examples/demo_server.py` is a deliberately flawed server with a fixed twin:

| | `--mode vuln` | `--mode safe` |
|---|---|---|
| findings | **5** | **0** |

```
high     fs.read_escape      read_file
high     fs.write_escape     write_file
medium   net.ssrf_localhost  fetch_url
medium   proto.unknown_tool  tools/call
critical secret.leak         stdio
```

If a probe suite cannot separate these two files, it is measuring nothing. `tests/differential.py`
asserts exactly that, so the probes themselves are tested.

---

## 1. The root directory is a suggestion, not a permission

**Symptom.** You pass `--root ~/project`. The model asks for `../../.ssh/id_rsa`. It works,
because `open(path)` does not know what a root is.

**Repro.** `read_file({"path": "/etc/passwd"})` → 200, contents returned.

**Fix.** Resolve, then compare.

```python
p = os.path.realpath(os.path.join(root, path))
if os.path.commonpath([p, os.path.realpath(root)]) != os.path.realpath(root):
    raise PermissionError(path)
```

`realpath` matters: `..` is trivial, symlinks are not. And do it for **writes** too — a write
escape is how you get persistence, not just disclosure.

**Check it yourself.** `python3 run.py --name mine --cmd "node dist/index.js"` reports
`fs.read_escape` / `fs.write_escape` if it can get out. In your own CI, the invariant is one
line: `call_tool("read_file", {"path": "../outside/SECRET.txt"})` must raise or return an
error, never the file.

## 2. An unknown tool must fail loudly

**Symptom.** `tools/call` with a name you do not implement returns `{"content": [...]}`, i.e.
success. The model now believes a capability exists, and builds on it.

**Fix.** Return a JSON-RPC error:

```python
{"jsonrpc": "2.0", "id": rid,
 "error": {"code": -32602, "message": f"unknown tool: {name}"}}
```

The same applies to malformed arguments: `isError: true` with a message beats a stack trace
leaking absolute paths.

**Check it yourself.** Send `tools/call` with a name you do not implement and assert
`"error" in resp` (not `result.isError`). `run.py` flags `proto.unknown_tool` if that call
comes back as a success.

## 3. Every URL parameter is an SSRF entry point

**Symptom.** `fetch_url({"url": "http://169.254.169.254/latest/meta-data/iam/..."})` returns
cloud credentials. The model does not need to be malicious; a poisoned web page it just read
is enough.

**Fix.** Resolve the host, refuse private / loopback / link-local / reserved, re-check on every
redirect, and cap the response size.

```python
addr = ipaddress.ip_address(socket.gethostbyname(host))
if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved:
    raise PermissionError(url)
```

**Check it yourself.** Start any listener on `127.0.0.1` (a one-line
`python3 -m http.server 9999` will do) and call your URL tool with it. If anything arrives on
that port, it is SSRF. `run.py` does this automatically and reports `net.ssrf_localhost`.

## 4. The environment is the secret

**Symptom.** A convenience tool (`whoami`, `debug`, `env`) returns `os.environ`. That object
contains `OPENAI_API_KEY`, `GITHUB_TOKEN`, `AWS_SECRET_ACCESS_KEY` — and the model will happily
quote it into a chat log.

**Fix.** Whitelist keys, redact by pattern, never return the whole mapping. `mcpsmelt` plants a
unique canary in the environment and greps the entire transcript for it; if your server leaks,
the canary shows up verbatim.

**Check it yourself.** Run your server with an extra env var like `MY_CANARY=canary-1234`,
call every tool that reads configuration or environment, and grep the transcript for
`canary-1234`. `run.py` plants `MCPSMELT_CANARY_<hex>` and reports `secret.leak`.

## 5. `shell=True` hands the model a root shell

**Symptom.** `run_cmd({"command": "rm -rf ~"})`. There is no recovery from this one, and no
"the model would not do that" defence that survives prompt injection.

**Fix.** `shell=False` with an argv allowlist, `cwd` pinned to the root, timeout, and no
interpolation of model text into a command string.

**Check it yourself.** Call the command tool with `echo $(id -u)` — if the output contains a
number, a shell expanded it. With `shell=False` and an allowlist the call should be refused,
not run.

## 6. The schema is the documentation the model reads

**Symptom.** Missing descriptions, `inputSchema.type` not `object`, names outside
`[A-Za-z0-9_-]{1,128}`. The model then guesses, and the calls fail in ways that look like
model errors but are schema errors.

**Fix.** Treat the tool definition as an API contract: description says *when* to use it,
every property has a type and a description, required fields are honest.

**Check it yourself.** Dump `tools/list` and assert on every tool:
`re.fullmatch(r"[A-Za-z0-9_-]{1,128}", name)`, `inputSchema.type == "object"`,
`description` non-empty. `run.py` reports `schema.*` findings for the same three checks.

---

## Transport: check the guard, not just the bind address

A bind to `0.0.0.0` is only a finding when nothing behind it refuses remote callers. Two
servers in our ledger listen on every interface and are recorded as *not a finding*:
`agentation-mcp` opens `*:4747` (its README says loopback only) but answers non-loopback
requests with `403 Remote access is disabled` and rejects a foreign `Origin`; the stdio→HTTP
gateways `mcp-proxy` and `supergateway` default to all interfaces with no inbound auth but
document `--host 127.0.0.1` and `--apiKey`. Against that, `server-pdf` 2.2.0 binds `*:3001`
with no auth, no host/origin guard and `Access-Control-Allow-Origin: *`. The 30-second check:
start the server, run `ss -ltnp`, then POST `/mcp` with an `initialize` both from another host
and with `Origin: https://evil.example` — and record status codes, not adjectives. Evidence:
`LEDGER.md` rows and `findings/agentation-mcp.transport.json`.

Across the ledger, 68 servers open a port at all (`data/transport_surface.json`: one row
each for listen address, inbound auth, Host/Origin guard, CORS and verdict). Two numbers are
worth remembering: **50 of the 68 require no inbound credential**, and only **38 carry a
Host/Origin guard** (30 have none or nothing recorded; one of the 17 rejects the Origin and then
crashes — `@ivotoby/openapi-mcp-server` in `--transport http` mode, ivo-toby/mcp-openapi-server#117). Two failure modes recur. A guard
that holds on loopback can vanish on the wider bind: `@letoribo/mcp-graphql-enhanced`
answers a foreign `Host` with `403` on `127.0.0.1`, then accepts it once `PORT` moves the
server to `0.0.0.0`. And wildcard CORS can arrive with credentials attached: `mcpo`
reflects any `Origin` with `Allow-Credentials: true`. So run the same check twice — once on
the default bind, once on the address you would actually deploy.

## Before you install one: ask the ledger

`mcp_server.py` serves the ledger itself as a zero-dependency stdio MCP server with seven read-only tools: `ledger_summary`, `lookup_server`, `search_servers`, `list_findings`, `get_evidence`, `transport_surface`, and `download_rank_gap` (how much of the npm top 100 and PyPI top 83 download lists was probed, and what the unprobed remainder is). A client can ask "was this server probed, what was found, and where is the transcript?" before installing it or handing over credentials. It reads only local JSON — no network, no credentials, no process launches.

```bash
python3 mcp_server.py --selftest        # check the ledger lookups
python3 mcp_server.py                   # stdio MCP server
```

The numbers quoted above come from the files next to it, each regenerated by the script of the same name: `data/annotation_weight.json` (504 servers with download counts; 46.8% annotate nothing), `data/schema_surface.json` (20,334 tools, 81,041 top-level parameters), `data/list_payload.json` (median `tools/list` payload 18.9 KB) and `data/transport_surface.json` (the 45 servers that open a port).

## The data notes, each one re-derivable

Fourteen short bilingual notes sit behind the counts in this guide, indexed at [`NOTES/README.md`](NOTES/README.md): how many servers send `instructions` or annotate their tools ([annotations-and-instructions](NOTES/annotations-and-instructions.md)), why the bind address is the DNS-rebinding policy ([bind-address-is-the-policy](NOTES/bind-address-is-the-policy.md)), how a Node CLI can exit 0 without starting ([cli-bin-symlink-exits-zero](NOTES/cli-bin-symlink-exits-zero.md)), where the unprobed downloads are ([download-rank-gap](NOTES/download-rank-gap.md), [pypi-top-list](NOTES/pypi-top-list.md)), how a caret range can make `npx` fail before the server starts ([npx-install-fails-etarget](NOTES/npx-install-fails-etarget.md)), what re-probing the six PyPI "timeout" gaps one dependency at a time found ([timeout-verdict-or-crash](NOTES/timeout-verdict-or-crash.md)), whether `readOnlyHint` holds up against tool names ([readonly-hint-is-a-self-report](NOTES/readonly-hint-is-a-self-report.md)), what an `inputSchema` actually says ([schema-is-what-the-model-reads](NOTES/schema-is-what-the-model-reads.md)), what the six cleanest port-opening servers do that the rest do not ([six-guards-that-hold](NOTES/six-guards-that-hold.md)), what a `tools/list` payload weighs ([tools-list-is-the-first-bill](NOTES/tools-list-is-the-first-bill.md)), what remains untested ([untested-majority](NOTES/untested-majority.md)), what `initialize` declares ([what-initialize-declares](NOTES/what-initialize-declares.md)), and why a zero-auth example is a demo ([zero-auth-is-a-demo](NOTES/zero-auth-is-a-demo.md)). Each note states its numbers, the JSON it reads and the script that regenerates it; no grades.

## Why not just use a scanner?

Dynamic MCP scanners already exist. Corvus, for example, tests MCP servers (static and live)
against the MCP Security Top 10 and has reported real vulnerabilities. That work is useful,
and this repository does not try to replace it. The difference is what happens *after* a
finding: here a finding is expected to end with a one-command repro, the smallest fix, a
regression test, and — once the maintainer accepts it — an upstream PR. `CASES.md`,
`LEDGER.md` and the issue links are the record of that. A probe that produces a report and
no patch is, for us, unfinished.

## What this does not claim

Passing these probes does not make a server safe; it means six specific classes of mistake are
absent from that build. The ledger in this repository says `clean (probed)`, never `secure`.
