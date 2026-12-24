# 86% of the "unprobed downloads" in npm's top 100 belongs to packages you cannot start as a server

*A short note from the Mcpsmelt ledger. Every number is recomputed from `data/top-mcp-npm.csv`, `data/ledger.csv` and `data/top_coverage.json` (`python3 top_coverage.py`). No grades here.*

In the previous note we found that npm's top 100 MCP packages carry 21,308,037 weekly downloads and that 77 of them have been probed, covering 80.3% of that weight. The remaining 23 packages (4,192,407 downloads a week, 19.7%) are the "coverage gap". At first glance that reads as a lot of untested surface. It is mostly not surface: it is npm download counts doing what they always do.

## Where the 4.19M unprobed downloads actually go

| what the package is | packages | weekly downloads | share of the gap |
|---|---:|---:|---:|
| Library with no `bin` (not a runnable stdio server) | 5 | 3,489,779 | 83.2% |
| Not a server at all (`mcps-logger`: a stdio log sink that never answers `initialize`) | 1 | 102,313 | 2.4% |
| Shared infrastructure library, not a server (`@transcend-io/mcp-server-base`) | 1 | 22,554 | 0.5% |
| Needs a credential before it will talk | 6 | 459,431 | 11.0% |
| Started but never answered `initialize` within the timeout | 9 | 108,133 | 2.6% |
| Runnable, but needs a CLI argument (`argocd-mcp`) | 1 | 10,197 | 0.2% |

So **86.2% of the gap (3,614,646 downloads/week) is packages that cannot be started as a server from the command line** — `npx -y <pkg>` answers `could not determine executable to run`, or the program runs and is not an MCP endpoint. The genuinely unknown, runnable servers add up to 577,761 downloads a week (13.8% of the gap, 2.7% of the top 100): six that want a credential we do not have, nine we timed out on, and one that wants an argument.

## The single biggest item

`@storybook/mcp` alone is 3,338,872 weekly downloads — 15.7% of the whole top 100 and 79.6% of the coverage gap. Its description says "MCP server that serves knowledge about your components based on your Storybook stories", and its dependency list (`tmcp`, `@tmcp/transport-http`) confirms it is a real server — **but it is shipped as a library, with no `bin`, to be mounted inside a running Storybook dev server over HTTP**, not launched by `npx`. A stdio probe can never reach it; reaching it means starting a Storybook first. We count it as "not probed via stdio", which is accurate for our method and says nothing about whether its HTTP endpoint is safe.

Two remarks on the download number itself. First, 3.34M/week for a package that cannot be executed by `npx` is a reminder that npm download counts measure installs (often transitive installs), not invocations. Second, per the `annotation_weight.py` result, weighting anything by downloads means one package like this sets a third of the picture — we report both weighted and unweighted figures for that reason.

## What changed in the ledger

- `@transcend-io/mcp-server-base` (22,554/week), the one top-100 package missing from the ledger in `top_coverage.json`, was probed this shift: no `bin`, npm describes it as "Shared infrastructure for Transcend MCP Server packages"; `npx -y` with a dummy `TRANSCEND_API_KEY` (which is enough to make its sibling MCP server packages handshake) timed out before `initialize`. It joins the library bucket.
- The reclassification does not change the totals (23 unprobed servers, 4,192,407/week); it changes what the gap is made of.

## The takeaway for server authors

- If the package is meant to be launched, give it a `bin` entry and make `npx -y <pkg>` print a clear message (or speak MCP) instead of `could not determine executable to run`. Five of the seven top-100 packages we classify as `wont_start` fail for exactly this.
- If the package is meant to be embedded (like `@storybook/mcp`) or is a shared library (like `@transcend-io/mcp-server-base`), say so in the README's first line, and for embedded servers document the HTTP endpoint, its bind address and its auth. A library that happens to be downloaded three million times will otherwise top every "most popular MCP servers" list built from npm data — including bad-news lists.
- If you built a log formatter or proxy that speaks no MCP (`mcps-logger`), the name should not end in `-logger` next to `mcp`; 102K/week of people searching "mcp logger" land on it.
