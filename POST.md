# Launch draft (not posted yet)

Posting before there is an external citation burns the one shot a new account gets. Order:
issue → response → one citation → then post. These are the drafts, kept ready.

---

## Show HN

**Title:** Show HN: Mcpsmelt – I tested the 10 most-installed MCP servers, here's what they do

**Body:**

MCP servers are installed a *lot* now: `chrome-devtools-mcp` (3.7M downloads/week),
`@storybook/mcp` (3.3M), `@modelcontextprotocol/server-pdf` (2.7M). Each one is a process your
client launches and hands tool calls to.

There are already good reports on how bad this ecosystem looks (Spellwarden, the Politecnico
di Milano study of 69k servers, canopii's grading of 11.5k). They end at a grade. I wanted the
other half: what does a specific build *do* when you hand it adversarial input, and what does
the fix look like.

So: a dependency-free MCP client that spawns a server, handshakes, enumerates tools, and runs
six probe families (schema, unknown-tool handling, path read/write escape, loopback SSRF,
canary leak). Every finding ships with the raw JSON-RPC transcript and a minimal repro.

Results on the ten most-installed servers I could start without credentials:

- Six are clean on every probe, including all the reference implementations.
- One is medium: `server-pdf` listens on `0.0.0.0:3001`, answers `initialize`/`tools/list`
  without auth, and sends `Access-Control-Allow-Origin: *` — its own log warns about the
  binding. It *does* block local paths outside an allowlist and plain-http URLs, which is why
  it's medium and not critical. Issue: modelcontextprotocol/ext-apps#912.
- Four I could not even bring up; they're marked untested, not clean.

Two things I'd ask for feedback on:

1. Is "clean (probed)" a useful unit of trust, or is absence-of-findings too weak to publish?
2. What probe is missing that would have caught something you've actually been bitten by?

The harness is ~500 lines of Python with no dependencies, and it ships with a deliberately
flawed reference server plus a fixed twin, so you can check that the probes distinguish them
(5 findings vs 0) before trusting any of the above.

---

## r/mcp

**Title:** I ran six behavioural probes against the 10 most-downloaded MCP servers — six clean,
one medium, four wouldn't start

Same body as above, plus: "If you maintain a server and want it in the ledger, reply with the
repo and the start command; I'll run it and publish the result either way, including clean."

---

## Objections to expect

- *"Another scanner."* The scanners grade; none of them ship a fix, and the affected code keeps
  shipping. The ledger's value is the pass/fail per build plus the upstream link, not a score.
- *"Your probes are shallow."* True — six families, not a full audit. That's why every row says
  `clean (probed)`, never `secure`, and why the flawed/fixed specimen is in the repo.
- *"Who are you?"* A new account with a reproducible harness and one filed issue. The defence is
  that everything here can be re-run in 30 seconds.
