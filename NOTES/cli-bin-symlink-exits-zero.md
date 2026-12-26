# `npx ... start` exited 0 and started nothing: one wrong `isMainModule()` check

*A short note from the Mcpsmelt ledger. One package is the case; the numbers come from `data/ledger.json` and from a live re-probe on 2026-12-26. No grades.*

When the timeout re-run started, 94 of the 981 ledger rows were `timeout` (9.6%, 717,784 weekly downloads). They are usually filed as "unknown". One of them is not unknown any more.

## The package

`@reaatech/media-pipeline-mcp-server` — npm, 32,982 weekly downloads, version 0.4.0 published 2026-12-18. Its README says it is a Streamable HTTP server, so a stdio probe cannot reach it; the ledger row said `timeout` with the note "describes itself as StreamableHTTP; no stdio handshake within 35 s".

## What happens when you follow the docs

```sh
npx -y @reaatech/media-pipeline-mcp-server start
# prints nothing, opens no port, exit code 0, in under 3 seconds
```

Tried three ways with a warm npm cache: the documented `start` subcommand, `--version`, and the installed bin `node_modules/.bin/media-pipeline-mcp` directly. All three exit 0 with no output. There is no error message to search for; the process just ends.

## Why

`packages/server/src/cli.ts` (identical in the published 0.4.0 `dist/cli.js`) only calls `runMain()` when:

```ts
process.argv[1]?.endsWith('cli.js') || process.argv[1]?.endsWith('cli.ts')
```

The npm bin is named `media-pipeline-mcp` and is a symlink to `dist/cli.js`. Node does **not** resolve that symlink when filling `process.argv[1]`: launched through the bin link, `argv[1]` is `.../node_modules/.bin/media-pipeline-mcp`, `endsWith('cli.js')` is `false`, the entry function is skipped, and Node exits 0. A five-line script in the same Node (22.24) confirms `argv[1]` keeps the symlink path.

## What works

Point Node at the real file instead of the bin link:

```sh
PORT=18099 HOST=127.0.0.1 node .../node_modules/@reaatech/media-pipeline-mcp-server/dist/cli.js
# Media Pipeline MCP Server started
# Server listening on 127.0.0.1:18099
```

Then `POST /mcp` with an `initialize` request returns `200 OK`, `text/event-stream`, `serverInfo: {"name":"media-pipeline-mcp","version":"0.4.0"}`, `protocolVersion: 2025-06-18`, and a `X-RateLimit-Limit: 60` header. The server code is fine. Its defaults are conservative too: binds `127.0.0.1:8080` unless `HOST`/`PORT` say otherwise, its config loader reads `MCP_ALLOWED_HOSTS`/`MCP_ALLOWED_ORIGINS`, and the library's `assertSecureServerConfig` throws for a non-loopback host without auth or for a wildcard host without an allow-list.

## The smallest fix

Compare the module's own URL, not the suffix of `argv[1]`:

```ts
const isMain = realpathSync(process.argv[1] ?? '') === realpathSync(fileURLToPath(import.meta.url));
```

(or `import.meta.main` on newer Node). A smoke test that spawns the **bin** — not `node dist/cli.js` — and waits for a listener catches this class before release.

## Why this is in the notes

- **"Exit code 0" is not a health check.** A launcher that silently does nothing looks identical to a clean start to any wrapper that only checks the exit status. Probe for the handshake or the port.
- **This is a known shape.** Any Node MCP server whose entry check compares `argv[1]` against a filename will pass under `node build/index.js` and fail under every npm bin name that differs from that file. The convention is to resolve `realpathSync(argv[1])` or compare with `import.meta.url`.
- **A `timeout` row can still be a bug, just not a security one.** We re-probe the heaviest timeout rows when time allows; two others checked the same day (`@transcend-io/mcp-server-dsr` 2.5.0, `@benborla29/mcp-server-mysql` 2.0.9) now exit 1 with an auth/config error, so their rows belong in `needs_credentials`-like territory, not "unknown".

Data: `data/ledger.json` row for `@reaatech/media-pipeline-mcp-server`; all timings and responses above were reproduced on 2026-12-26 with Node 22.24 and npm 10.9.9.
