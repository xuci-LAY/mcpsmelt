# Five of six PyPI "timeout" gaps never started a server — they exited in about a second

*A short note from the Mcpsmelt coverage gap. Six packages are the case; the numbers come from `data/pypi_coverage.json` and a live re-run on 2026-12-26. No grades.*

In the top-83 PyPI list, six packages are still unprobed with the reason `timeout` — 270,532 downloads/week between them (1,453 to 116,203 each). A `timeout` row only says "no handshake in the probe window". Re-run these six by hand on 2026-12-26, and five of them exit within about a second; only one is still running when the window closes.

## The six packages

| package | downloads/week | what `uvx <pkg>` did (40 s cap) | exit |
|---|---|---|---|
| `databricks-mcp` | 116,203 | `Package databricks-mcp does not provide any executables.` | 1 |
| `django-mcp-server` | 84,775 | `Package django-mcp-server does not provide any executables.` | 1 |
| `logfire-mcp` | 41,415 | `ModuleNotFoundError: No module named 'logfire.experimental.query_client'` | 1 |
| `mcp-server` (PyPI) | 17,635 | `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` | 1 |
| `unifi-mcp-shared` | 9,051 | `Package unifi-mcp-shared does not provide any executables.` | 1 |
| `ose-knowledge-mcp` | 1,453 | still running at 40 s (`pymilvus`, a `milvus-lite` extra warning) | — |

Three of the six are libraries (uvx: "does not provide any executables") — a Django app, a Databricks integration, a shared UniFi helper — with no CLI to launch. Two crash during import, before any MCP code runs. Only `ose-knowledge-mcp` (0.5% of the bucket's downloads) is a slow start in the literal sense.

## Why two of them crash

- **`logfire-mcp` 0.9.0** imports `logfire.experimental.query_client`. Its dependency is `logfire>=3.7.1` with no upper bound; the resolution on 2026-12-26 is `logfire 6.3.0`, which has `logfire.query_client` but nothing named `logfire.experimental.query_client`. The import fails on line 8 of `logfire_mcp/main.py`. Pinning `logfire` below the breaking release or importing from the new path would fix it.
- **`mcp-server`** imports `mcp.server.fastmcp`. With `mcp` 2.x that path is gone — FastMCP was renamed to MCPServer — and the error message says so and points to the migration guide. The package needs an upper bound (`mcp<2`) or the new import.

## Why the ledger said "timeout"

Until 2026-12-26 our stdio client waited in `queue.Queue.get()` for the whole probe window and then raised `timeout waiting for initialize` without asking whether the child process was still alive. So a process that exited with rc=1 in the first second was recorded as a timeout after 30–90 s. The fix in `client.py` polls in 0.25 s slices, drains any reply the reader thread had already queued, and raises `server exited while waiting for initialize (rc=1)` as soon as the process is gone. `uvx django-mcp-server` now comes back in 0.5 s instead of 38 s.

When this note was written the ledger had 94 `timeout` rows (9.6% of 981, 717,784 downloads/week); after the four 2026-12-26 write-backs and one later transport re-classification (`mcp-server`, see the end of this note) it has 22 (2.2%, 79,495/week). The same caution applies to them: a timeout is a probe result, not a diagnosis. The heaviest ones are re-run when time allows; `@smartbear/mcp` (an install failure) and `@phantom/mcp-server` (a slow cold install) were two that changed on re-run.

## What to take from this

- If a probe says "timeout", read the process's exit code and the last lines of stderr first — `uvx` says "does not provide any executables" in one line.
- A library is not a server. If `uvx <name>` has no executable, check the README for the supported entry point before writing a timeout row.
- If your package imports from `mcp.server.fastmcp` or `logfire.experimental.*` and its dependency has no upper bound, the next major release on the other side breaks it for every fresh install.

Data: `data/pypi_coverage.json` (`unprobed` rows with `gap_kind: timeout`, 6 / 270,532; `by_verdict.timeout` stays 6 / 270,532 — this re-run changes the diagnosis, not the published numbers). Re-run: `uvx <package> </dev/null` with a 40 s cap, system uv, Python 3.12, Linux x64, 2026-12-26; `logfire-mcp 0.9.0` + `logfire 6.3.0` in a fresh venv.

## Update (07:25 UTC) — the 12 heaviest npm `timeout` rows, re-run

With the fixed client in place, the 12 heaviest npm rows in the same 94-row `timeout` bucket (565,113 downloads/week) were re-run: 25 s window, 70 s wrapper cap. Five exited with rc=1 before any handshake, six still had no `initialize` reply at 25 s, and one hit the wrapper cap.

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `@pandacss/mcp` 2.7.0 | 284,314 | exited rc=1 | `ERR_PANDA_CONFIG_NOT_FOUND`: needs a `panda.config.{ts,js,mjs,mts}` in the working directory |
| `@flightradar24/fr24api-mcp` | 103,544 | exited rc=1 | stderr empty |
| `@transcend-io/mcp-server-dsr` | 16,320 | exited rc=1 | `resolveStdioStartupAuth` in `@transcend-io/mcp-server-base` |
| `bailian-mcp-server` | 12,031 | exited rc=1 | `DASHSCOPE_API_KEY environment variable is required` |
| `obsidian-mcp-server` | 9,289 | exited rc=1 | `OBSIDIAN_API_KEY`: `Invalid input: expected string, received undefined` |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | timeout (25 s) | StreamableHTTP launcher; the bin symlink makes it exit 0 (see [cli-bin-symlink-exits-zero](cli-bin-symlink-exits-zero.md)) |
| `@smartbear/mcp` | 25,820 | timeout (25 s) | install fails with ETARGET (see [npx-install-fails-etarget](npx-install-fails-etarget.md)) |
| `@benborla29/mcp-server-mysql` | 24,133 | timeout (25 s) | answered `initialize` earlier, not `tools/list` |
| `@lumeo_hq/openbooks-mcp` | 20,144 | timeout (25 s) | — |
| `mcp-qwen-cli` | 12,836 | timeout (25 s) | spawns the Qwen CLI |
| `@phantom/mcp-server` | 11,844 | timeout (25 s) | slow cold start; wraps the Phantom CLI |
| `@kolbo/mcp` | 11,856 | wrapper cap (70 s) | install + start too slow here |

Five of the twelve (425,498 downloads/week, 75% of the sample) are in fact one-second exits. Four of them say on stderr what is missing — a config file or an API key; one says nothing. Caveat: this sandbox's npx cache was warm from earlier probes, so part of the old 35–55 s windows may have gone to a cold install; on a fresh machine a `timeout` can still be just a slow download.

The ledger rows are not edited here; the re-run is recorded in `data/timeout_reprobe.json` (12 rows, 565,113 downloads/week: exited 5 / 425,498, timeout 6 / 127,759, wrapper cap 1 / 11,856).

## Update (09:00 UTC) — the next 10 npm `timeout` rows: three had been answering all along

Next 10 npm rows by weekly downloads (ranks 13–22 of the 94-row bucket, 53,190 downloads/week), same fixed client, 20 s handshake window, 66 s wrapper cap, five workers:

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `@auth0/auth0-mcp-server` | 9,225 | timeout (20 s) | — |
| `@todoist/mcp` | 8,963 | exited rc=1 | `npm error could not determine executable to run` |
| `easyeda-mcp-pro` | 7,157 | timeout (20 s) | — |
| `@socketsecurity/mcp` | 5,635 | timeout (20 s) | — |
| `@aleph-alpha/lib-mcp` | 4,457 | timeout (20 s) | — |
| `brightspace-mcp-server` | 4,066 | timeout (20 s) | — |
| `@codemem/mcp` | 3,649 | timeout (20 s) | — |
| `@henkey/postgres-mcp-server` | 3,614 | **clean**: initialize + 18 tools | `postgresql-mcp-server` 2.0.0; without a connection string the tools answer `Blocked by PostgreSQL MCP security policy`, but the handshake works |
| `@mermaid-lint/mcp` | 3,325 | **clean**: initialize + 5 tools | `@mermaid-lint/mcp` 0.86.2, stderr empty |
| `@enfyra/mcp-server` | 3,099 | **clean**: initialize + 1 tool | `enfyra-mcp` 0.3.28; stderr says `Auth: Not configured`, answers anyway |

Three of the ten (10,038 downloads/week) are not timeouts at all: once installed they answer `initialize` and `tools/list` inside a 20 s window — their old 40–55 s rows were a slow cold `npx` install, not a hung server. One (`@todoist/mcp`) exits rc=1 because `npx -y @todoist/mcp` has no executable named after the package. Six still had no `initialize` reply at 20 s.

So the longer we look the same way: a `timeout` verdict mixes at least three kinds of rows — packages that exit at once (some saying why on stderr), packages whose launcher is a different bin or needs a runtime, and packages that are just slower than the probe window on a cold cache.

The re-run is recorded in `data/timeout_reprobe2.json` (10 rows, 53,190 downloads/week: clean 3 / 10,038, exited 1 / 8,963, timeout 6 / 34,189). The ledger rows are not edited here.

## Update (09:30 UTC) — one package needs `--serve-mcp`, one wants Zendesk credentials, and eight just do not answer

Next 10 npm rows by weekly downloads (ranks 23–32 of the 94-row bucket, 29,885 downloads/week; three rows in between were skipped because the ledger note already names their cause), same fixed client, 20 s handshake window, 66 s wrapper cap, five workers:

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `@sontoriyama/mcp-code-mode` | 6,109 | **clean** with `--serve-mcp`: initialize + 2 tools | `mcp-code-mode` 2.15.0; bare `npx -y @sontoriyama/mcp-code-mode` prints usage and exits rc=2 — the stdio proxy only starts when `--serve-mcp` is passed, and then answers in about 10 s |
| `@lark-project/mcp` | 2,956 | exited rc=0 | stderr empty |
| `@codacy/codacy-mcp` | 2,765 | timeout (20 s) | — |
| `converse-mcp-server` | 2,759 | timeout (20 s) | — |
| `@ankimcp/anki-mcp-server` | 2,731 | timeout (20 s) | — |
| `@arabold/docs-mcp-server` | 2,673 | timeout (20 s) | — |
| `@confluentinc/mcp-confluent` | 2,540 | timeout (20 s) | — |
| `fetcher-mcp` | 2,534 | exited rc=1 | stderr only a deprecation warning (`whatwg-encoding@3.1.1`) |
| `puppeteer-mcp-server` | 2,491 | timeout (20 s) | — |
| `@sshadows/zendesk-mcp-server` | 2,327 | exited rc=1 | stderr prints the Zendesk env-var instructions (`ZENDESK_SUBDOMAIN`, `ZENDESK_API_TOKEN`, or OAuth 2.1 vars) |

One more row that was filed as `timeout` turns out to be a wrong entry point: `@sontoriyama/mcp-code-mode` is an MCP server only behind `--serve-mcp`. That is the third kind of "timeout" this bucket keeps hiding: the default command is not the server. Another (`@sshadows/zendesk-mcp-server`) is a missing-credentials exit that says so; `@lark-project/mcp` and `fetcher-mcp` exit with nothing useful on stderr. Six still had no `initialize` reply at 20 s.

The re-run is recorded in `data/timeout_reprobe3.json` (10 rows, 29,885 downloads/week: clean 1 / 6,109, exited 3 / 7,817, timeout 6 / 15,959). The ledger rows are not edited here.

## Update (10:00 UTC) — `polarion-mcp` answers without a Polarion server, `podman-mcp-server` panics without Podman

The heaviest 10 npm rows left in the 94-row `timeout` bucket after the first three batches (30,462 downloads/week; `@contextstream/mcp-server` and `@sigmacomputing/slack-mcp-server` skipped because the ledger note already names their cause), same fixed client, 20 s handshake window, 66 s wrapper cap, five workers:

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `@sap/mdk-mcp-server` | 7,138 | timeout (20 s) | — |
| `podman-mcp-server` | 6,732 | exited rc=2 | Go panic: `no podman implementation available: api (not available), cli (not available)` |
| `@workday/canvas-kit-mcp` | 3,830 | wrapper cap (66 s) | install + start too slow here |
| `@superblocksteam/mcp-server` | 2,165 | timeout (20 s) | — |
| `polarion-mcp` | 1,992 | **clean**: initialize + 2 tools | `polarion-rest-api` 1.12.3; stderr warns `API_BASE_URL` is unset (placeholder `https://polarion.example.com/polarion/rest/v1`) and `BEARER_TOKEN` is unset (every tool call refused until set) |
| `renovate-mcp` | 1,819 | timeout (20 s) | — |
| `@memberjunction/ai-mcp-server` | 1,757 | timeout (20 s) | — |
| `@octanejs/mcp-server` | 1,734 | exited rc=0 | stderr empty |
| `@procedures/mcp-dev-tools` | 1,674 | timeout (20 s) | — |
| `@mindstone/mcp-server-office` | 1,621 | exited rc=0 | stderr empty |

`polarion-mcp` completes the handshake with no environment at all — the tools only fail when called, and stderr does say so. `podman-mcp-server` is the runtime-dependency case in its cleanest form: an npm wrapper around a Go binary that panics with the reason in the first line. Two packages exit rc=0 without a word. Five still had no `initialize` reply at 20 s and one never got past the wrapper cap.

The re-run is recorded in `data/timeout_reprobe4.json` (10 rows, 30,462 downloads/week: clean 1 / 1,992, exited 3 / 10,087, timeout 5 / 14,553, wrapper cap 1 / 3,830). The ledger rows are not edited here.

## Update (10:35 UTC) — `@flexprice/mcp-server` hides 146 tools behind `start`, `playwright-mcp-server` answers `initialize` with "Method not found"

The next 10 npm rows in the 94-row `timeout` bucket after batch 4 (12,277 downloads/week; `@contextstream/mcp-server`, `@sigmacomputing/slack-mcp-server` and the PyPI row `ose-knowledge-mcp` skipped), same fixed client, 20 s handshake window, 66 s wrapper cap, five workers:

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `mcp-image` | 1,614 | **clean**: initialize + 1 tool | `mcp-image-server` 0.21.0, `generate_image`; an unknown-tool call is refused as a JSON-RPC error and logged to stderr, not returned as a result |
| `@siemens/ix-mcp-react` | 1,598 | **clean**: initialize + 2 tools | `@siemens/ix-mcp-react` 1.0.0, `ix-search` and `ix-icon-search` |
| `playwright-mcp-server` | 1,540 | not MCP on stdio | prints `MCP server ready to accept requests`, then answers `initialize` with `-32601 Method not found: The method 'initialize' does not exist`; process stays alive, no reply to `tools/list` in 45 s |
| `mcp-mermaid` | 1,247 | timeout (20 s) | stderr empty, process alive |
| `@flexprice/mcp-server` | 1,228 | **clean** with `start`: 146 tools | bare run exits rc=0, stderr empty; `--help` lists `mcp start` / `mcp serve`; `npx -y @flexprice/mcp-server start` gives serverInfo `Flexprice` 2.1.61 and 146 tools with no environment set |
| `jira-mcp-server` | 1,198 | timeout (20 s) | stderr empty, process alive |
| `@dynatrace-oss/dynatrace-managed-mcp-server` | 1,029 | exited rc=1 | stderr empty; `--help` works and `--version` prints 1.0.0 while npm latest is 2.0.0 |
| `appium-mcp-server` | 993 | timeout (20 s) | stderr empty, process alive |
| `prometheus-mcp` | 968 | **clean** with `stdio`: 10 tools | bare run prints usage (`stdio` \| `http`) and exits rc=1; `npx -y prometheus-mcp stdio` answers with serverInfo `prometheus-mcp` 1.1.3 and 10 tools with no Prometheus URL set |
| `@testingbot/mcp-server` | 862 | timeout (20 s) | stderr empty, process alive |

"The default command is not the server" now covers three of the 52 rows re-run so far — `prometheus-mcp stdio`, `@flexprice/mcp-server start` and `--serve-mcp` in batch 3. `@flexprice/mcp-server start` answers with 146 tools and no credentials, the largest tool list in this re-run series so far; `prometheus-mcp stdio` with 10. `playwright-mcp-server` is a different animal: it speaks JSON-RPC on stdio but rejects `initialize` with `Method not found`, so it never completes an MCP handshake. `@dynatrace-oss/dynatrace-managed-mcp-server` is a silent rc=1 even though `--help` works. Four still had no `initialize` reply at 20 s.

The re-run is recorded in `data/timeout_reprobe5.json` (10 rows, 12,277 downloads/week: clean 4 / 5,408, exited 1 / 1,029, non-MCP 1 / 1,540, timeout 4 / 4,300). The ledger rows are not edited here.

## Update (11:05 UTC) — `@trycompai/mcp-server` returns 491 tools after `start --transport stdio`; `jaeger-mcp-server` handshakes once `JAEGER_URL` is set

The next 10 npm rows in the 94-row `timeout` bucket after batch 5 (6,711 downloads/week; `@contextstream/mcp-server`, `@sigmacomputing/slack-mcp-server` and the PyPI row `ose-knowledge-mcp` skipped), same fixed client, 20 s handshake window, 66 s wrapper cap, five workers:

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `mssql-mcp-node` | 820 | timeout (20 s) | stderr empty, process alive |
| `graphlit-mcp-server` | 799 | timeout (20 s) | stderr empty, process alive |
| `obs-mcp` | 785 | exits rc=1 after `tools/list` (flaky) | answers `initialize` and, in 2 of 3 runs, `tools/list` (125 tools, `obs-mcp` 1.0.0, protocol 2025-06-18), then exits rc=1 with `Disconnected from OBS WebSocket server` — it dials an OBS WebSocket at startup and no OBS is running here; the first run's auto-flagged `proto.crash_unknown_tool` is discarded, because the exit lines up with the OBS WebSocket failure and one run died before any tool was called |
| `@tirdad/mcp-server` | 762 | timeout (20 s) | stderr empty, process alive |
| `jaeger-mcp-server` | 758 | **clean** with `JAEGER_URL`: 4 tools | bare run and `--help` both exit rc=1 with no output; with `JAEGER_URL=http://127.0.0.1:16686` (nothing listening there) it answers `initialize` + 4 tools (`get-operations`, `get-services`, `get-trace`, `find-traces`), `jaeger-mcp-server` 0.1.0 |
| `@trycompai/mcp-server` | 625 | **clean** with `start --transport stdio`: 491 tools | bare run prints USAGE (`mcp start [--transport stdio]` ...) and exits rc=0; `mcp start --transport stdio` answers "No command registered for mcp" (rc=251); `npx -y @trycompai/mcp-server start --transport stdio` gives serverInfo `CompAi` 0.7.25, protocol 2025-06-18 and **491 tools** with no API key set — the largest tool list in this re-run series (previous: 146), and all 491 tools carry a description |
| `joplin-mcp-server` | 587 | timeout (20 s) | stderr empty, process alive |
| `porkbun-mcp` | 582 | exited rc=1 | stderr: `porkbun-mcp startup failed: Missing PORKBUN_API_KEY or PORKBUN_SECRET_KEY environment variable.` |
| `@stellarwp/learndash-mcp-server` | 510 | exited rc=1 | prints `Launching LearnDash MCP server...` then exits; npm warns EBADENGINE (`@elementor/angie-logger@0.3.2` wants node >=24.0.0, this host runs v22.24.0) — cause not confirmed |
| `mcp-opsgenie` | 483 | exited rc=1 | stderr: `ERROR: OPSGENIE_API_KEY environment variable is required` |

"The default command is not the server" now covers four of the 62 rows re-run: `prometheus-mcp stdio`, `@flexprice/mcp-server start`, the `--serve-mcp` flag in batch 3, and `@trycompai/mcp-server start --transport stdio`. The last one is the loudest so far: 491 tools, every one described, listed with no API key set — while the bare command prints a usage block and exits rc=0. `obs-mcp` is the reminder that an auto-flag is a lead, not a verdict: the run that listed 125 tools and then died at the unknown-tool probe would have been filed as `proto.crash_unknown_tool`, but two more runs showed the same `Disconnected from OBS WebSocket server` exit with no tool call involved. Two exits name the missing variable on one line (`porkbun-mcp`, `mcp-opsgenie`); `jaeger-mcp-server` exits rc=1 in silence until `JAEGER_URL` is set. Four still had no `initialize` reply at 20 s.

The re-run is recorded in `data/timeout_reprobe6.json` (10 rows, 6,711 downloads/week: clean 2 / 1,383, exited 4 / 2,360, timeout 4 / 2,968). The ledger rows are not edited here.

## Update (11:35 UTC) — two `timeout` servers turn out to be HTTP servers that listen on every interface; `mulesoft-mcp-server` needs only `start`

The next 10 npm rows in the 94-row `timeout` bucket after batch 6 (3,760 downloads/week; `@contextstream/mcp-server`, `@sigmacomputing/slack-mcp-server` and the PyPI row `ose-knowledge-mcp` skipped), same fixed client, 20 s handshake window, 66 s wrapper cap, five workers; follow-up runs use the subcommand or runtime the README names:

| package | downloads/week | new result | what it says |
|---|---|---|---|
| `@devilsdev/rag-mcp-server` | 477 | exited rc=1 | npm install fails: `notarget @devilsdev/rag-core@4.3.4` — the package pins `rag-core`, `rag-eval` and `rag-connectors` at 4.3.4, and the registry's latest `rag-core` is 4.3.3 |
| `@pebbletek/cribl-mcp` | 430 | exited rc=1 | `FATAL: Required environment variable CRIBL_AUTH_TYPE is not set` (the README also needs `CRIBL_BASE_URL` and cloud credentials) |
| `qwksearch-mcp-server` | 420 | exited rc=1 under `bunx` | the README requires Bun; Bun 1.3.3 resolves the package and then crashes with `Cannot find module 'extract-webpage/url-to-content/url-to-content' from .../src/tools/extract-page.ts`; under `npx` (node 22.24.0) no `initialize` within 20 s |
| `mcp-server` | 392 | timeout on stdio — **HTTP on 0.0.0.0:4333, no auth, CORS `*`** | not a stdio server: Express answers `initialize` over `POST /` with no credential (serverInfo `Pluggable MCP Server` 1.0.0, plugins `echo` and `helloworld`), sends `Access-Control-Allow-Origin: *`, and answers `tools/list` with `-32601 Method not found` |
| `shadcn-mcp` | 381 | timeout on stdio — **HTTP on `*`:3176** | Express server on port 3176 (README); only `/health` answers 200 (`{"status":"healthy","version":"1.2.0"}`, `Access-Control-Allow-Origin: *`); `/`, `/mcp`, `/sse`, `/api`, `/messages`, `/tools` all answer 404 — no MCP endpoint |
| `real-browser-mcp-server` | 376 | exited rc=1 | direct run also exits rc=1 with no output; package declares `engines` node >=24.0.0 while this host runs 22.24.0 — cause not confirmed |
| `@hashicorp/design-system-mcp` | 349 | timeout (20 s) | stderr empty, process alive; README and `engines` require Node.js 24 or later (host 22.24.0) |
| `@noresponse/mcp` | 337 | exited rc=0 | the bare binary prints USAGE (`mcp start --transport stdio` ...) and exits rc=0; the README runs it as `NORESPONSE_API_KEY=nrk_... npx -y @noresponse/mcp start`, and without the key `start --transport stdio` exits rc=0 in silence |
| `mulesoft-mcp-server` | 327 | **clean** with `start`: 21 tools | bare command prints help and exits rc=1; `npx -y mulesoft-mcp-server start` answers `initialize` + 21 tools with no credentials (`mule-mcp` 1.0.0, protocol 2025-06-18): `create_mule_project`, `generate_mule_flow`, `create_mcp_server`, `deploy_mule_application`, ... |
| `@xyd-js/mcp-server` | 271 | timeout (20 s) | no `initialize`, no port opened; `--help` also hangs (killed at 30 s, rc=124); the README requires a `<source>` OpenAPI path argument and defaults to HTTP on localhost:3000 |

Two of the ten are not stdio servers at all. `mcp-server` (392 downloads/week) starts an Express app on `0.0.0.0:4333`, and it answers an unauthenticated `initialize` with `Access-Control-Allow-Origin: *` — the same three transport flags as the pdf-server case, from a package whose README says "CORS enabled" and "Will run the server on port 4333". It is a JSON-RPC demo rather than an MCP tool server: `tools/list` comes back `-32601`. `shadcn-mcp` opens `*:3176` and serves only `/health` (which names version 1.2.0 while npm ships 1.0.0); every MCP-looking path is 404, so all the check can report is the bind address. Neither is a `timeout` in any useful sense — the stdio client waits because these servers never read stdin — and both are transport-probe rows, not handshake failures.

"The default command is not the server" adds two more rows: `mulesoft-mcp-server start` (21 tools) and the `start` the README gives for `@noresponse/mcp`, which then asks for `NORESPONSE_API_KEY`. That is now six of the 72 rows re-run. A new failure mode shows up on npm: `@devilsdev/rag-mcp-server` pins its own `@devilsdev/rag-*` siblings to 4.3.4 while the registry has 4.3.3, so `npx` cannot install it at all; `qwksearch-mcp-server` ships TypeScript and breaks under the Bun it asks for. Four rows still have no `initialize` at 20 s: `mcp-server`, `shadcn-mcp` (both HTTP), `@hashicorp/design-system-mcp` (wants Node 24), `@xyd-js/mcp-server` (wants a source path).

The re-run is recorded in `data/timeout_reprobe7.json` (10 rows, 3,760 downloads/week: clean 1 / 327, exited 5 / 2,040, timeout 4 / 1,393). The ledger rows are not edited here.

## Update (12:20 UTC) — a `timeout` that only needs the two README flags: 14 tools, then a success envelope for a tool that does not exist

Batch 8 re-ran the next 10 npm rows in the `timeout` bucket (14,871 downloads/week) with the same 20 s window and 66 s wrapper.

| server | weekly downloads | 20 s verdict | what actually happened |
|---|---|---|---|
| `@contextstream/mcp-server` | 7,187 | **clean**: 2 tools | `contextstream-mcp` 1.0.217, protocol 2025-06-18; stderr says "limited mode" — `init` and `account` only until `CONTEXTSTREAM_API_KEY` is set or `contextstream-mcp setup` is run |
| `npm-search-mcp-server` | 250 | **clean**: 1 tool | `npm-search-server` 0.1.0, protocol 2024-11-05; tool `search_npm_packages`; stderr "Npm Search MCP server running on stdio" |
| `multicluster-mcp-server` | 132 | **clean**: 3 tools | `multicluster-mcp-server` 0.1.3, protocol 2025-06-18; `clusters`, `connect_cluster`, `kubectl` |
| `@sigmacomputing/slack-mcp-server` | 6,558 | exited rc=1 | `Please set SLACK_BOT_TOKEN and SLACK_TEAM_ID environment variables` — needs_credentials |
| `@informatiktirol/anthrop.ops_mcp` | 132 | exited rc=1 | `Error: REDMINE_URL environment variable is not set` — needs_credentials |
| `mcp-desktop-automation` | 99 | exited rc=1 | stderr shows only npm deprecation warnings (RobotJS desktop automation; no display or native binding on this headless Linux) |
| `@push-based/angular-toolkit-mcp` | 93 | **finding**: 14 tools after two flags | bare run times out; `--workspaceRoot` alone crashes (`TypeError: Cannot destructure property 'storybookDocsRoot' of 'ds' as it is undefined`); with `--workspaceRoot=/tmp/ws --ds.uiRoot=packages/ui` it answers `initialize` (`Angular MCP` 0.0.0, protocol 2025-06-18) and lists 14 tools; an unknown tool name returns a **success** result whose payload is double-wrapped (`content[0].content[0]`, outer `isError: false`, inner `isError: true`) instead of JSON-RPC error -32602 — `proto.unknown_tool`, medium |
| `zan-mcp-server` | 212 | timeout (20 s) | stderr empty, alive at the end; ZAN.top blockchain node services |
| `@oraichain/mcp-server` | 136 | timeout (20 s) | stderr empty, alive at the end; README is a test client/server example run with `tsx` and an `.env` (`MISTRAL_API_KEY`, `RPC_URL`) |
| `@epicdm/flowstate-mcp` | 72 | timeout (20 s) | stderr empty, alive at the end |

This batch adds three clean rows and one row that completes the handshake and still fails the probe. All four share one lesson: the default command is often not where the server really starts. `@contextstream/mcp-server` (7,187 downloads/week, the largest row left in the bucket) carried a ledger note that its launcher downloads a Rust binary at startup; the current release answers `initialize` directly and just runs in a restricted mode. `@push-based/angular-toolkit-mcp` needs both README flags; with one of them it crashes with a destructuring TypeError rather than a usage message, and with both it hands out 14 tools — then returns a success envelope for a tool name that does not exist.

After batch 8, 82 of the 94 ledger `timeout` rows have been re-run; 12 remain (1,515 downloads/week): `ose-knowledge-mcp` (PyPI, 1,453, still running at 40 s), `nushell-mcp` (62) and ten npm rows with no weekly count. Recorded in `data/timeout_reprobe8.json` (10 rows, 14,871 downloads/week: clean 3 / 7,569, exited 3 / 6,789, timeout 3 / 420, finding 1 / 93). The ledger rows are not edited here.

## Update (12:40 UTC) — the last 12: the whole timeout bucket is re-run, and three servers only needed the README argument

Batch 9 closes the bucket: the last 11 npm packages in one run (20 s window, 66 s wrapper cap, 4 parallel workers) and the one PyPI row in a long window (110 s; it had still been running at 40 s earlier).

| server | weekly downloads | 20 s verdict | what actually happened |
|---|---|---|---|
| `ose-knowledge-mcp` | 1,453 | **clean**: 6 tools (long window) | PyPI via `uvx`; the handshake takes about 60 s, so a 40 s window was not enough; `serverInfo` reports name `opencrane` 1.28.1, protocol 2025-06-18; tools `search_docs`, `health`, `get_list_members`, `get_table_members`, `get_section`, `get_metadata_schema`; an unknown tool name comes back as a result with `isError: true`, not as a JSON-RPC error |
| `nushell-mcp` | 62 | **clean**: 12 tools | `nushell-mcp` 0.2.6, protocol 2025-06-18; stderr "nushell-mcp running on stdio (nu unknown at nu)" — the docs and REPL tools are listed without a `nu` binary; tools `nu_exec`, `nu_doc_search`, `nu_doc_help`, `nu_repl_spawn`, `nu_repl_list`, `nu_repl_kill`, `nu_repl_write`, `nu_repl_read`, `nu_repl_clear`, `nu_repl_status`, `nu_repl_nuke`, `nu_exec_abort` |
| `tradeblocks-mcp` | none | **clean**: 76 tools | bare run exits rc=1 with empty stderr; `--help` wants a positional backtests folder; `npx -y tradeblocks-mcp /tmp/tb` completes `initialize` (`tradeblocks-mcp` 4.8.0, protocol 2025-06-18) and lists 76 tools; stderr "TradeBlocks MCP ready (stdio). Watching: /tmp/tb" |
| `typesense-mcp-server` | none | **clean**: 4 tools | bare run exits rc=1 with empty stderr; its `stdio` script runs `node dist/index.js --api-key`; with `--api-key demo` it completes `initialize` (`typesense-mcp-server` 1.0.0, protocol 2025-06-18) and lists 4 tools while retrying `ECONNREFUSED 127.0.0.1:8108` on stderr — no Typesense instance is needed to list tools |
| `siyuan-mcp` | none | exited rc=0 | exits rc=0 at once with empty stderr, also with `SIYUAN_URL=http://127.0.0.1:6806 SIYUAN_TOKEN=test`; README says `npx -y siyuan-mcp@latest` starts the server and lists `SIYUAN_URL` / `SIYUAN_TOKEN` |
| `toolgate-mcp` | none | not an MCP server | exits rc=0; `--help` prints a CLI (`manifest`, `validate-config`, `validate-manifest`, `audit`) for a middleware library that wraps tool handlers inside other MCP servers |
| `mulmocast-mcp` | none | timeout (20 s) | stderr empty, alive at the end; README config lists `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `REPLICATE_API_TOKEN` |
| `ux-axioms-mcp` | none | timeout (20 s) | stderr empty; README offers stdio and Streamable HTTP modes |
| `tenex-mcp` | none | timeout (20 s) | stderr empty; README (stale binary name `mcp-code`) says to run without arguments for stdio MCP and points at `~/.mcp-nostr.json` |
| `zotero-mcp` | none | timeout (20 s) | stderr empty; README requires the Zotero desktop app running with its local HTTP server enabled |
| `zola-mcp` | none | timeout (20 s) | stderr empty; README needs `ZOLA_REFRESH_TOKEN` / `ZOLA_ACCOUNT_ID` / `ZOLA_REGISTRY_ID` from a Zola wedding-registry account, or a Chrome bridge extension |
| `video-context-mcp-server` | none | timeout (20 s) | stderr only npm deprecation warnings (`node-domexception`, `fluent-ffmpeg`); README lists `GEMINI_API_KEY`, AWS, `ASSEMBLYAI_API_KEY`, `DEEPGRAM_API_KEY`, `GROQ_API_KEY`, `DASHSCOPE_API_KEY` |

Three of the four clean rows only needed what the package already documents: a folder argument for `tradeblocks-mcp`, `--api-key` for `typesense-mcp-server`, and a longer wait for `ose-knowledge-mcp`. Two rows share a different failure: `typesense-mcp-server` and `tradeblocks-mcp` both exit rc=1 with empty stderr when run bare — the usage is printed on `--help`, never when the argument is missing. `siyuan-mcp` stays a puzzle: the README documents `npx -y siyuan-mcp@latest` as the launch command, yet it exits rc=0 without a word even with the two env vars set. `toolgate-mcp` is not a server at all: its `--help` is a CLI for a middleware library.

With this batch all 94 ledger `timeout` rows have been re-run at least once (94 rows, 717,784 downloads/week): clean 19 / 34,341, exited 26 / 464,583, still timeout 44 / 201,541, wrapper timeout 2 / 15,686, non-MCP 2 / 1,540, finding 1 / 93. Recorded in `data/timeout_reprobe9.json` (12 rows, 1,515 downloads/week: clean 4 / 1,515, exited 1, timeout 6, non-MCP 1). The ledger rows are not edited here.

## Update (13:05 UTC) — the two PyPI import crashes, drilled: one comes back with `mcp<2`, the other ends at a deprecation notice

The top table of this note lists all six PyPI `timeout` rows. `ose-knowledge-mcp` (1,453) turned out to be a clean server with a 60 s window (12:40 UTC update). The other five exit rc=1 in about a second: three are packages with no CLI (`uvx`: "does not provide any executables") and two crash during import. This round pinned those two back, one dependency at a time, to see what is actually broken.

| package (PyPI latest) | weekly downloads | bare `uvx` | with an older major pinned | outcome |
|---|---:|---|---|---|
| `mcp-server` 0.1.4 | 17,635 | rc=1: `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` | `uvx --with 'mcp<2' mcp-server` completes `initialize`, 4 tools | **clean when pinned** |
| `logfire-mcp` 0.9.0 | 41,415 | rc=1: `No module named 'logfire.experimental.query_client'` | `logfire<4` → `httpx is required`; `+ httpx` → `No module named 'mcp.server.fastmcp'`; `+ mcp<2` → rc=1 deprecation notice | **deprecated by design** |
| `databricks-mcp` 0.9.2 | 116,203 | "does not provide any executables" | — | no CLI |
| `django-mcp-server` 0.5.7 | 84,775 | "does not provide any executables" | — | no CLI (Django app) |
| `unifi-mcp-shared` 0.7.4 | 9,051 | "does not provide any executables" | — | no CLI (shared library) |

- `mcp-server` 0.1.4 (2025-04-11) declares only `mcp>=1.6.0`. With mcp 2.4.1 (2026-12-23) it dies on the import line: "This is mcp 2.x, where FastMCP was renamed to MCPServer". With `mcp<2` it completes `initialize` (`Basic Math Calculator` 1.30.0, protocol 2025-06-18) and lists 4 tools: `add`, `subtract`, `multiply`, `divide`. No listening port.
- `logfire-mcp` 0.9.0 (2026-07-13) declares `logfire>=3.7.1` and `mcp[cli]>=1.10.0`, both without an upper bound, so it is caught by both majors. logfire 6.3.0 (2026-12-19) removed `logfire.experimental.query_client`; pinning `logfire<4` uncovers the next one (logfire 3.7.1 raises `httpx is required to use the Logfire query clients` when httpx is absent), and adding httpx reaches `mcp.server.fastmcp` again. With `logfire<4`, `httpx` and `mcp<2` all provided it exits rc=1 printing: "The logfire-mcp package (the local stdio MCP server) is deprecated and no longer maintained. Use the remote Logfire MCP server instead". The last line of the pin chain is a deprecation notice, not a server: the package is `by_design` (deprecated), not a missing-credential row.
- The three "no executable" rows are libraries, not servers to launch: a Databricks integration, a Django extension, a shared UniFi helper.
- Recorded in `data/pypi_timeout_gaps.json` (6 rows, 270,532 downloads/week: clean 1 / 1,453, clean when pinned 1 / 17,635, deprecated 1 / 41,415, no executable 3 / 210,029). Probe logs: `findings/tmp-pin-mcp1.check.json`, `findings/tmp-pin-logfireALL.check.json`. The ledger and `data/pypi_coverage.json` rows are not edited here.

## Update — second pass: 12 of the remaining 46 rows re-run with a 90 s window (5 clean, 1 by design, 6 still timeout)

After the write-back the ledger kept 46 `timeout` rows. The heaviest twelve npm rows among them were re-run with a larger window — 90 s to handshake, 175 s wrapper cap, 6 workers — because the first pass stopped at 20 s and several of its `timeout` rows were slow cold installs rather than hung servers.

| package | weekly downloads | 90 s result | what it says |
|---|---:|---|---|
| `@codacy/codacy-mcp` | 2,765 | **clean**: 4 tools | `codacy-mcp-server` 0.1.0 |
| `@confluentinc/mcp-confluent` | 2,540 | **clean**: 6 tools | `confluent` 1.6.2 |
| `renovate-mcp` | 1,819 | **clean**: 19 tools | 3.2.0 |
| `@testingbot/mcp-server` | 862 | **clean**: 71 tools | 1.5.5 |
| `@workday/canvas-kit-mcp` | 3,830 | **clean**: 12 tools | 16.3.2 — the row that hit the 66 s wrapper cap in the first pass |
| `puppeteer-mcp-server` | 2,491 | **by design**: 8 tools | `puppeteer_navigate` fetched a loopback URL (`net.ssrf_localhost`); opening the URL it is handed is what a browser-automation server is for, same call as `@agent-infra/mcp-server-browser` and `@raultov/browser-control-mcp` |
| `@aleph-alpha/lib-mcp` | 4,457 | timeout at 90 s | no `initialize` reply |
| `@arabold/docs-mcp-server` | 2,673 | timeout at 90 s | no `initialize` reply |
| `mcp-mermaid` | 1,247 | timeout at 90 s | no `initialize` reply |
| `appium-mcp-server` | 993 | timeout at 90 s | no `initialize` reply |
| `easyeda-mcp-pro` | 7,157 | timeout at 90 s | no `initialize` reply |
| `@socketsecurity/mcp` | 5,635 | exits rc=1, empty stderr | dies while waiting for `initialize`; cause not determined, left as `timeout` in the ledger |

Six rows changed verdict (14,307 downloads/week: `clean` +5 / 11,816, `by_design` +1 / 2,491). Recorded in `data/timeout_reprobe10.json`. After the write-back the ledger has 40 `timeout` rows (4.1%, 202,920/week) and 392 untested rows (40.0%, 7,807,371/week).

## Update — third pass: 12 more rows with a 90 s window (3 clean, 5 won't start, 1 needs credentials, 3 still timeout)

After the second write-back the ledger had 40 `timeout` rows. The 12 heaviest npm rows still in the bucket were re-run with a 90 s handshake window and a 175 s wrapper cap, 6 workers (`@sap/mdk-mcp-server`, `@phantom/mcp-server` and `@kolbo/mcp` skipped as known dead ends).

| package | weekly downloads | 90 s result | what it says |
|---|---:|---|---|
| `mcp-qwen-cli` | 12,836 | **clean**: 3 tools | `mcp-qwen-cli` 0.4.0 |
| `converse-mcp-server` | 2,759 | **clean**: 4 tools | `converse-mcp-server` 2.12.0 |
| `@superblocksteam/mcp-server` | 2,165 | **clean**: 74 tools | `superblocks-mcp` 2.0.188 |
| `@reaatech/media-pipeline-mcp-server` | 32,982 | exits rc=0 | stderr only npm notices → won't start |
| `@smartbear/mcp` | 25,820 | npm install fails | `notarget @amplitude/analytics-core@2.69.0` (ETARGET; upstream issue #829) → won't start |
| `@auth0/auth0-mcp-server` | 9,225 | exits rc=1 | prints `init --tools ... --client ...` setup commands → won't start |
| `brightspace-mcp-server` | 4,066 | exits rc=1 | stderr empty → won't start |
| `@codemem/mcp` | 3,649 | exits rc=1 | `Database schema is not initialized` (needs local SQLite init) → won't start |
| `@benborla29/mcp-server-mysql` | 24,133 | answers `initialize`, exits rc=1 before `tools/list` | `MySQL MCP Server` 1.0.0; same bare or with dummy `MYSQL_*` env, stderr empty — likely wants a reachable MySQL database → needs credentials |
| `@lumeo_hq/openbooks-mcp` | 20,144 | timeout at 90 s | npm marks the package deprecated (merged into `@lumeo_hq/openbooks`) |
| `@ankimcp/anki-mcp-server` | 2,731 | timeout at 90 s | stderr empty |
| `@memberjunction/ai-mcp-server` | 1,757 | timeout at 90 s | stderr empty |

Nine rows changed verdict (117,635 downloads/week: `clean` +3 / 17,760, `won't start` +5 / 75,742, `needs_credentials` +1 / 24,133). Recorded in `data/timeout_reprobe11.json`. After the write-back the ledger has 31 `timeout` rows (3.2%, 85,285/week) and 389 untested rows (39.7%, 7,789,611/week).

## Update — fourth pass: 12 more rows with a 90 s window (4 clean, 3 won't start, 1 needs credentials, 4 still timeout)

After the third write-back the ledger had 31 `timeout` rows. The 12 heaviest npm rows in the bucket that had not already been re-run were given the same 90 s handshake window (6 workers); the four still silent were retried once more for 60 s with a warm npx cache.

| package | weekly downloads | 90 s result | what it says |
|---|---:|---|---|
| `@procedures/mcp-dev-tools` | 1,674 | **clean**: 154 tools | serverInfo `impl-mcp-dev` 1.0.0 |
| `mssql-mcp-node` | 820 | **clean**: 11 tools | `mssql-mcp-node` 3.0.3, lists without a SQL Server connection |
| `graphlit-mcp-server` | 799 | **clean**: 71 tools | `Graphlit MCP Server` 1.0.0 |
| `@hashicorp/design-system-mcp` | 349 | **clean**: 6 tools | serverInfo `helios-design-system-mcp` 0.2.3 |
| `@tirdad/mcp-server` | 762 | exits rc=0 | stderr empty, before `initialize` → won't start |
| `joplin-mcp-server` | 587 | npm install fails | `notarget somamcp@^2.21.0` (ETARGET) → won't start |
| `@xyd-js/mcp-server` | 271 | exits rc=2 | prints CLI usage (`--header`, `--tools`, `--read-only` …); needs an API-definition argument → won't start |
| `@oraichain/mcp-server` | 136 | crashes at startup | `TypeError: Cannot read properties of undefined (reading 'startsWith')` in cosmjs `connectComet`; README requires `RPC_URL` (and `MISTRAL_API_KEY`) → needs credentials |
| `jira-mcp-server` | 1,198 | timeout at 90 s + 60 s warm retry | stderr empty |
| `mcp-server` | 392 | timeout on stdio at 90 s + 60 s | opens `0.0.0.0:4333` and answers `initialize` over HTTP with no credential and `Access-Control-Allow-Origin: *` (transport medium: bind_all, no_auth, cors_wildcard) — `findings/mcp-server.check.json` |
| `shadcn-mcp` | 381 | timeout on stdio at 90 s + 60 s | listens on `*:3176` while waiting (transport medium: bind_all) — `findings/shadcn-mcp.check.json` |
| `zan-mcp-server` | 212 | timeout at 90 s + 60 s | stderr empty |

Eight rows changed verdict (5,262 downloads/week: `clean` +4 / 3,642, `won't start` +3 / 1,620, `needs_credentials` +1 / 136). Recorded in `data/timeout_reprobe12.json`. After the write-back the ledger has 23 `timeout` rows (2.3%, 79,887/week) and 385 untested rows (39.2%, 7,785,969/week). The two HTTP listeners are not counted as findings here: the stdio probe never completed a handshake, and the transport audit is kept separately in `data/transport_surface.json`.

**Update (2026-12-26 19:45 UTC) — one of them did become a finding.** `mcp-server` (npm 0.0.9) did not complete a stdio handshake because it is not a stdio server: `npx -y mcp-server` is an Express app on `0.0.0.0:4333` with no auth, `Access-Control-Allow-Origin: *` and no Host check. That is the same shape as `@modelcontextprotocol/server-pdf` (finding, medium), and its README ("Will run the server on port 4333", "CORS enabled") does not warn that it listens on every interface or that it asks for no credential. It was moved from `timeout` to **finding (medium)** and reported upstream as [sandy-mount/mcp-server#4](https://github.com/sandy-mount/mcp-server/issues/4). `shadcn-mcp` stays `timeout`: it opens `*:3176`, but that port answers 404 to every JSON-RPC path, so only the bind was recorded. `mcp-server` and `shadcn-mcp` were added to `data/transport_surface.json` (17 → 19 audited servers; by ledger verdict 6 finding, 8 by_design, 4 clean, 1 timeout). The ledger now has 26 findings (16 medium), 22 `timeout` (2.2%, 79,495/week) and 384 untested rows (39.1%, 7,785,577/week).
