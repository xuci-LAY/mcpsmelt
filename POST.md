# Launch draft (not posted yet)

Posting before there is an external citation burns the one shot a new account gets. Order:
issue → response → one citation → then post. These are the drafts, kept ready.

Chinese version: [`POST.zh-CN.md`](POST.zh-CN.md)

---

## Show HN

**Title:** Show HN: Mcpsmelt – I checked 107 MCP servers with behavioural probes; 71 clean, 1 medium, 30 untested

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

Current ledger (107 servers, 2026-12-22):

- **71 clean (probed)** — including all the reference implementations, `mcp-server-git`, and
  `chrome-devtools-mcp` (3.7M/wk, 38 tools). Eighteen are clean once you give them what they ask
  for: `@azure/mcp` and `@azure-devops/mcp` (`server start`, an org argument), three that needed
  a file or a longer wait (`@ivotoby/openapi-mcp-server` + an OpenAPI spec, `@ui5/mcp-server`,
  `excalidraw-mcp-server` — clean at 70 s), and thirteen that only needed a token or flag — `@notionhq/notion-mcp-server`,
  `@zereight/mcp-gitlab`, `@supabase/mcp-server-supabase`, `@xeroapi/xero-mcp-server`,
  `@currents/mcp`, `@thirdstrandstudio/mcp-figma`, `@browserstack/mcp-server`,
  `@zencoderai/slack-mcp-server`, `@qase/mcp-server` (59 tools),
  `@tsmztech/mcp-server-salesforce` (15 tools), `actual-mcp-server` (`--stdio` + dummy env),
  `@octopusdeploy/mcp-server` (dummy `OCTOPUS_SERVER_URL` + key → 30 tools) and
  `figma-mcp-server` (dummy `FIGMA_API_KEY` → 55 tools) (a dummy value or nothing was enough). `tiny-http-mcp-server`
  was uninstallable at 0.1.138, fixed upstream after poe-code#805, and re-tests clean on 0.1.141
  (HTTP, loopback only, foreign Origin rejected).
- **1 finding (medium)** — `server-pdf` listens on `0.0.0.0:3001`, answers `initialize`/`tools/list`
  without auth, and sends `Access-Control-Allow-Origin: *` — its own log warns about the
  binding. It *does* block local paths outside an allowlist and plain-http URLs, which is why
  it's medium and not critical. Issue: modelcontextprotocol/ext-apps#912.
- **5 not a finding (by design)** — `desktop-commander` has no directory boundary by default;
  it is a machine-wide file + terminal tool, so "escape from root" does not apply. Two are
  gateways: `mcp-proxy` (877k/wk) and `supergateway` (117k/wk) expose the stdio server they
  wrap on every interface with no inbound auth by default (both document that and ship
  `--host 127.0.0.1` / `--apiKey`). The fourth is `agentation-mcp`: it opens `*:4747` while its
  README says loopback only, but answers a non-loopback request with `403` and rejects a
  foreign `Origin` — a guard, not a missing default. The fifth is `@llmindset/hf-mcp-server`: in stdio mode it also
  opens `*:3000` (a local web UI), but a Host allowlist answers any Host other than
  localhost/127.0.0.1 with `403` — again a guard, not a missing default.
- **30 not tested** — 13 need credentials (`mongodb-mcp-server`, whose 3.6.0 can't even be
  installed: missing npm dependency, issue mongodb-js/mongodb-mcp-server#1794;
  `axe-mcp-server`, `kubernetes-mcp-server`, `@apify/actors-mcp-server`, `@anyproto/anytype-mcp`,
  `@brave/brave-search-mcp-server`, `slack-mcp-server`, `@sentry/mcp-server`, `mcp-server-axiom`,
  `@hubspot/mcp-server`, `@aventurevc/mcp-server` — HTTP-only, loopback, 401 without a Bearer key,
  403 to a foreign Origin — `outline-mcp-server` — HTTP on `127.0.0.1:6060`, requires a key — and
  `@upstash/mcp-server`); 8 won't start (`mcp-server-sqlite`,
  `argocd-mcp`, `mcps-logger` — not an MCP server, it is a stdio log sink, `@pandacss/mcp` 2.8.0
  — pins `@pandacss/config@2.8.0`, never published, `@storybook/mcp` / `@voltagent/mcp-server` /
  `@vouchington/mcp-server` — no `bin`, library packages, and `@unthread-io/mcp-server`); and 9
  timed out (`@mindstone/mcp-server-office`, `@flexprice/mcp-server`, `podman-mcp-server`, `@smartbear/mcp`, `@benborla29/mcp-server-mysql` — answers
  `initialize`, not `tools/list`, `@superblocksteam/mcp-server`, `@contextstream/mcp-server` —
  its launcher downloads a binary at startup, `@sap/mdk-mcp-server`, and `@pandacss/mcp@2.7.0`). They are marked
  untested, not clean.

Two things I'd ask for feedback on:

1. Is "clean (probed)" a useful unit of trust, or is absence-of-findings too weak to publish?
2. What probe is missing that would have caught something you've actually been bitten by?

The harness is ~500 lines of Python with no dependencies, and it ships with a deliberately
flawed reference server plus a fixed twin, so you can check that the probes distinguish them
(5 findings vs 0) before trusting any of the above. One command: `python3 check.py --cmd "..."`.

---

## r/mcp

**Title:** I ran six behavioural probes against 107 MCP servers — 71 clean, one medium, thirty untested

Same body as above, plus: "If you maintain a server and want it in the ledger, reply with the
repo and the start command; I'll run it and publish the result either way, including clean."

---

## Objections to expect

- *"Another scanner."* Corvus and friends do dynamic testing too; the difference is what
  happens after a finding — one-command repro, smallest fix, regression test, upstream PR.
  The ledger's value is the pass/fail per build plus the upstream link, not a score.
- *"Your probes are shallow."* True — six families, not a full audit. That's why every row says
  `clean (probed)`, never `secure`, and why the flawed/fixed specimen is in the repo.
- *"Who are you?"* A new account with a reproducible harness and five upstream reports (ext-apps#912 and
  the fix PR ext-apps#913, mongodb-mcp-server#1794, poe-code#805 — closed as completed, fix verified in 0.1.141 — and panda#4186).
  One of them already landed: poe-code#805 was closed as completed 11 minutes after filing and
  `tiny-http-mcp-server@0.1.141` re-tested clean — the ledger keeps the before/after.
  The defence is that everything here can be re-run in 30 seconds.
