# 40.6% of the ledger is untested — here is what that bucket is made of

*A short note from the Mcpsmelt ledger. Every number below is a count or sum over `data/ledger.json` (981 rows: 980 packages and one name that does not exist; regenerate with `python3 export_ledger.py`). The `weekly_downloads` column is whatever the registry reports; 66 rows carry no figure and are counted as zero here. No grades.*

`clean` is not the only verdict and it is not the biggest surprise. The second-largest bucket is "we could not test it": 398 of 981 rows (40.6%). That is the honest edge of a local, read-only, stdio probe. What matters is where that edge falls.

## Every verdict, with its weight

| verdict | packages | share of rows | weekly downloads | share of listed downloads |
|---|---:|---:|---:|---:|
| `clean (probed)` | 528 | 53.8% | 33,214,054 | 71.3% |
| `finding` | 25 | 2.5% | 2,827,587 | 6.1% |
| `by design` | 29 | 3.0% | 2,688,260 | 5.8% |
| untested — `needs_credentials` | 177 | 18.0% | 1,492,794 | 3.2% |
| untested — `wont_start` | 175 | 17.8% | 6,111,657 | 13.1% |
| untested — `timeout` | 46 | 4.7% | 217,227 | 0.5% |
| `does not exist` | 1 | 0.1% | 0 | 0.0% |
| **total** | **981** | | **46,551,579** | |

So 398 untested packages carry 7,821,678 weekly downloads — **16.8%** of the listed weight. The untested bucket is not uniform: its top 10 packages (2.5% of the bucket) hold 5,622,911 of those downloads (71.9%).

## The ten heaviest untested packages

| package | ecosystem | weekly downloads | verdict | what the probe saw |
|---|---|---:|---|---|
| `@storybook/mcp` | npm | 3,338,872 | wont_start | no `bin` — library mounted inside a Storybook dev server, not a launcher |
| `chatcut-desktop-mcp` | npm | 464,314 | wont_start | npm `EBADPLATFORM`: `os` is `darwin,win32` only |
| `mcporter` | npm | 331,510 | wont_start | prints CLI usage; a CLI that loads `./config/mcporter.json`, not a stdio server |
| `@deepseek-ai/dsh-cua-mcp` | npm | 305,092 | wont_start | no executable after install |
| `expo-mcp` | npm | 285,619 | wont_start | exits: `required option '--dev-server-url' not specified` |
| `@pandacss/mcp@2.7.0` | npm | 284,314 | wont_start | exits rc=1 — `ERR_PANDA_CONFIG_NOT_FOUND` (needs a `panda.config.ts`) |
| `@sentry/mcp-server` | npm | 239,649 | needs_credentials | exits: `Not authenticated. Run ... auth login first` |
| `postgres-mcp` | pypi | 166,631 | wont_start | `AttributeError: 'Server' object has no attribute 'list_resources'` on the resolved `mcp` SDK |
| `@flightradar24/fr24api-mcp` | npm | 103,544 | needs_credentials | exits rc=1 silently — expects an API key |
| `ha-mcp` | pypi | 103,366 | needs_credentials | exits before handshake: `HOMEASSISTANT_TOKEN` required |

One package decides a third of the picture: `@storybook/mcp` alone is 3,338,872 of the 7,821,678 untested downloads (42.7%). Take it out and the untested weight is 4,482,806 a week — 9.6% of the ledger total instead of 16.8%. This is the same lesson as the [download-rank-gap note](download-rank-gap.md): download counts are installs, not invocations, and one library can sit on top of them.

## What the three untested labels actually mean

- **`wont_start` — 175 packages, 6,111,657/week (78.1% of the untested weight).** The command exits before any MCP traffic. It is not a defect in every case: a library with no executable, a macOS/Windows-only package, a CLI that wants arguments, or a build crash. A stdio probe cannot test these without inventing an environment the package never promised.
- **`needs_credentials` — 177 packages, 1,492,794/week (19.1%).** The server started and told us what it wanted: a Sentry login, a Home Assistant token, a Slack token, a NetSapiens host. These are testable — with the author's own test credential, which we do not have and do not ask for.
- **`timeout` — 46 packages, 217,227/week (2.8%).** No `initialize` reply within the probe's timeout, sometimes with dummy environment values. Could be a slow first run, could be a missing service; recorded as unknown, not as clean.

## What we take from this

1. **The untested bucket is mostly not unknown surface.** As with the npm top 100, the weight is concentrated in packages that were never launched as servers. The genuinely testable-but-untested part is `needs_credentials` plus `timeout`: 223 packages, 1,710,021 downloads a week (3.7% of the total).
2. **Six of the ten heaviest untested packages are a starter problem, not a security question.** They never reach a tool call, so there is no finding here to report and no score to subtract — the ledger records them and moves on.
3. **The next useful probe is not another package; it is a credential or a transport.** An HTTP-only server is unreachable from a stdio probe regardless of how many times it is retried. That is why the 17 servers that open a port were audited separately in [bind-address-is-the-policy](bind-address-is-the-policy.md).

If a package listed here should be tested a specific way (a command, a dummy env, a mock), open an issue at [xuci-LAY/mcpsmelt](https://github.com/xuci-LAY/mcpsmelt/issues) with the recipe and we will run it.