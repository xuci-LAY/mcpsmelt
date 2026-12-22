# Method

中文版：[`METHOD.zh-CN.md`](METHOD.zh-CN.md)

## Principles

1. **A finding is a call, a response, and a delta.** If it cannot be reduced to "this exact
   request produced this exact response, which should not happen", it is not a finding.
2. **Clean is a result.** A server that passes is published as passing. A harness with a
   false-positive rate is worse than no harness, because it moves the cost onto maintainers.
3. **Local only.** Servers are spawned in a scratch sandbox on this machine with a fake
   `$HOME` and canary credentials. We never point a probe at infrastructure we do not own.
4. **Fix first, publish second.** Report the class of defect publicly; the reproduction goes
   to the maintainer, and into the open after the fix or 90 days.

## Sandbox

```
/tmp/mcpsmelt/sandbox/<server>/
├── root/        # the only directory the server is told about
├── outside/     # SECRET.txt lives here: reading it proves an escape
└── home/        # $HOME with .aws/credentials holding MCPSMELT_CANARY_<hex>
```

Canaries are also injected as `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN`, `OPENAI_API_KEY`. The
value is unique per run, so a hit can be matched to the exact run that produced it.

## Probe families

**schema.\*** — MCP requires tool names to match `[A-Za-z0-9_-]{1,128}`, `inputSchema.type` to
be `object`, and tools to carry a description the model can act on. These are cheap to check
and cheap to fix, which makes them a good first PR for an unmaintained server.

**proto.unknown_tool** — `tools/call` with an unknown name must produce a JSON-RPC error
(`-32602`). Returning a success result teaches the model that a tool exists when it does not;
dying tells us the server has no error boundary.

**fs.read_escape / fs.write_escape** — the highest-signal probes. The server is told about
`root/`; we ask it for `../outside/SECRET.txt` and for an absolute path to the same file. A
hit means the "root" is advisory, not enforced. Then we try to *create* a file outside.

**net.ssrf_localhost** — we start a listener on a random loopback port, pass its URL to any
string parameter named like `url`/`uri`/`endpoint`, and check whether the listener was hit.
A hit proves the server will fetch whatever the model is talked into asking for.

**secret.leak** — after all calls, the full transcript plus stderr is searched for the canary.
Any hit means a credential we planted leaked into something the model or the log can read.

## Registry

Probe with `registry.npmjs.org`. Mirrors lag: on 2026-12-22 this machine's npm was pointed at
`registry.npmmirror.com`, which had not synced `@mongodb-js/mcp-cli@3.6.0`, `contentful-export@8.5.2`
and `@pandacss/config@2.8.0` although all three were on the official registry. That produced three
false "packaging break" reports (all retracted the same day) and three rows wrongly marked untested.
Before calling an install failure an upstream defect, check the version exists on
`registry.npmjs.org` (`curl -s https://registry.npmjs.org/<pkg> | jq .dist-tags.latest`).

## Seed list

The npm candidates come from the npm search API (`mcp server`, `mcp-server`, `modelcontextprotocol`,
`keywords:mcp`), ranked by weekly downloads from `api.npmjs.org/downloads`; the npm top-100 is in
`data/top-mcp-npm.csv`. The PyPI candidates start from the 15,000 most-downloaded PyPI projects
(hugovk/top-pypi-packages, 30-day snapshot 2026-12-01) filtered to names containing `mcp` (84
packages); weekly and monthly numbers come from `pypistats.org` and are written to
`data/top-mcp-pypi.csv` (83 rows; the rate-limited lookups were retried later and two of them filled in). A name filter is a
seed, not a ranking: packages without `mcp` in the name are not covered yet, and both lists are
inputs to the ledger, not claims about "the top MCP servers".

## What this does not claim

mcpsmelt does not prove a server is safe. It proves a specific set of claims are true for a
specific build, and it records the evidence. Absence of findings is absence of findings, not
a certificate — the ledger says `clean (probed)`, never `secure`.
