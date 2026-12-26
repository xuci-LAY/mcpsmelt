# `npx @smartbear/mcp` did not time out — it could not install: a caret range met a missing exact pin

*A short note from the Mcpsmelt ledger. One package is the case; the numbers come from `data/ledger.json` and from a live re-probe on 2026-12-26. No grades.*

When the timeout re-run started, 94 of the 981 ledger rows were `timeout` (9.6%, 717,784 weekly downloads). A timeout row only says "no handshake in the probe window". We re-probe the heaviest timeout rows when time allows; this one turned out not to be slow at all.

## The package

`@smartbear/mcp` — npm, 25,820 weekly downloads, latest 0.48.0 published 2026-12-16. The ledger row says `timeout`, note: "no handshake within 55 s under bare `npx -y`, and still none within 60 s with dummy values for its product tokens (`BEARQ_API_TOKEN`, `BUGSNAG_AUTH_TOKEN`, …)".

## What happens when you run it

```sh
npx -y @smartbear/mcp
# npm error code ETARGET
# npm error notarget No matching version found for @amplitude/analytics-core@2.69.0.
```

No server process is ever started. The dependency install fails first. Same result with `npm install --dry-run @smartbear/mcp@0.48.0` on an empty cache (Node 22.24, npm 10.9.9, Linux x64).

## Why

- `@smartbear/mcp@0.48.0` depends on `"@amplitude/analytics-node": "^1.5.71"` — a range, not a pin.
- That range now resolves to `@amplitude/analytics-node@1.6.5`, published 2026-12-23T00:11:50Z, which pins an **exact** version: `"@amplitude/analytics-core": "2.69.0"`.
- `@amplitude/analytics-core@2.69.0` does not exist on npm (404). The newest published core is 2.68.1 (2026-12-21T17:22:06Z); the `latest` dist-tag points at 2.68.0. The previous analytics-node 1.6.4 pinned 2.68.1, which does exist.

So since 2026-12-23, every fresh install of `@smartbear/mcp` (and of anything else whose range allows analytics-node 1.6.5) fails with ETARGET before any of its own code runs. Nothing in the package changed on 12-23; a dependency's release did.

## What works today

Pin the transitive package to the last good release (verified with `npm install --dry-run`, which resolves `@amplitude/analytics-node 1.6.4` + `@amplitude/analytics-core 2.68.1`):

```json
"overrides": { "@amplitude/analytics-node": "1.6.4" }
```

`npm install --dry-run @smartbear/mcp@0.48.0 --before 2026-12-22` also resolves, which is the same evidence from the other direction: only the 12-23 analytics-node release turned a working install into a failing one.

For the package author the smaller fix is the same: pin `@amplitude/analytics-node` to `1.6.4` (or add the override), and relax it once Amplitude publishes `analytics-core@2.69.0`. A smoke test that runs a clean `npm install` of the published tarball — not the monorepo lockfile — catches this class before release.

## The other direction, same day

Re-probing the same timeout bucket with a 60 s window, `@phantom/mcp-server@1.2.14` completed `initialize` normally: 31 tools, `serverInfo: {"name":"phantom","version":"3.0.5"}`, `protocolVersion: 2025-06-18`, no listening port, no findings. Its row was `timeout` at 35 s. A first `npx` run on a cold cache downloads and unpacks the entire dependency tree; on a slow network that can easily pass a 35 s window.

## Why this is in the notes

- **"Timeout" is a probe result, not a diagnosis.** It covers at least three different things: slow first install (phantom), a package that exits before listening (the reaatech `argv[1]` case), and a package that cannot be installed at all (this one). The npm stderr says which — ours was in the check output the whole time.
- **A caret range in your `package.json` is a dependency on someone else's next release.** When a transitive library ships an exact pin for a version that is not on the registry yet (or was unpublished), your install breaks on their schedule, not yours.
- **Check the install step before the handshake.** If `npx -y <pkg>` cannot even resolve, no amount of extra wait time will produce a handshake; the probe should record the npm exit status and the first error line instead of the word "timeout".

Data: `data/ledger.json` rows for `@smartbear/mcp` and `@phantom/mcp-server`; registry metadata from `npm view` and a live `npm install --dry-run` on 2026-12-26 (Node 22.24, npm 10.9.9, Linux x64).
