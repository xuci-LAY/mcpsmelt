# Pinning `mcp<2` gets five PyPI servers past the import crash: 3 clean, 1 finding, 1 asks for credentials

*A short note from the Mcpsmelt ledger. Numbers come from `data/pypi_wontstart_pinned_recheck.json` (re-run 2026-12-26) and `data/ledger.json` (981 rows); the `serper-mcp-server` crash was re-confirmed on 2026-12-27. No grades.*

The `mcp` SDK on PyPI published 2.4.1 on 2026-12-23 (2.0.0 was 2026-07-28). A package that declares `mcp[cli]>=1.6.0` with no upper bound gets 2.4.1 on a fresh `uvx` run — and `mcp` 2.x removed the 1.x decorators and the `mcp.server.fastmcp` module. The server process exits before it can answer `initialize`. The ledger files these under `won't start`, which is honest but hides the cause.

## The case in point

`serper-mcp-server` 0.0.10 (PyPI, 30,022 weekly downloads) declares `mcp[cli]>=1.6.0`. A fresh install today resolves `mcp` 2.4.1 and dies on the first decorator:

```
File ".../serper_mcp_server/server.py", line 41, in <module>
    @server.list_tools()
AttributeError: 'Server' object has no attribute 'list_tools'
```

That crash is already filed upstream ([garylab/serper-mcp-server#6](https://github.com/garylab/serper-mcp-server/issues/6), by another reporter, with the same `mcp<2` cap as the fix). What the ledger added was the next step: pin an older major and see whether a server is underneath.

## Five `won't start` packages, re-run with `mcp<2`

`uvx --with 'mcp<2' <pkg>`, fresh environment, no env vars set, 30 s window. Five packages, **83,507 weekly downloads combined**: three complete the handshake cleanly, one starts and trips a probe, one gets past the import and asks for credentials.

| package (PyPI) | weekly downloads | bare `uvx` | with `mcp<2` | outcome |
|---|---:|---|---|---|
| `serper-mcp-server` 0.0.10 | 30,022 | rc=1: `'Server' object has no attribute 'list_tools'` | 13 tools, protocol 2025-06-18 | **finding (medium)**: an unknown tool name returns a success result (`isError: false`, text `Error: Tool … not found`) instead of `-32602` — reported as [garylab/serper-mcp-server#7](https://github.com/garylab/serper-mcp-server/issues/7) |
| `mcp-google-sheets` | 20,720 | rc=1: `No module named 'mcp.server.fastmcp'` | imports, then rc=1: `All authentication methods failed. Please configure credentials.` (`mcp_google_sheets/server.py:155`) | needs credentials when pinned |
| `chroma-mcp` | 19,676 | rc=1: `ImportError: cannot import name 'eval_type_backport' from 'pydantic._internal._typing_extra'` | with `mcp<2` **and** `pydantic<2.10`: 13 tools, protocol 2024-11-05 | clean (probed) when pinned |
| `office-powerpoint-mcp-server` | 9,530 | rc=1: `No module named 'mcp.server.fastmcp'` | the executable is `ppt_mcp_server`, not the package name: `uvx --with 'mcp<2' --from office-powerpoint-mcp-server ppt_mcp_server` → 37 tools | clean (probed) when pinned |
| `github-mcp-extensions` | 3,559 | rc=1: `No module named 'mcp.server.fastmcp'` | 9 tools, protocol 2025-06-18 | clean (probed) when pinned |

The same pattern showed up earlier in the `timeout` bucket: `mcp-server` 0.1.4 (17,635/week) declares only `mcp>=1.6.0` and, under `mcp<2`, completes `initialize` with 4 tools ([timeout-verdict-or-crash.md](timeout-verdict-or-crash.md)).

Two things this table says:

1. **The ledger verdicts stay as they are.** `data/ledger.json` still records these five as `won't start`, because a plain `uvx <pkg>` does not start. The pinned result lives beside the ledger in `data/pypi_wontstart_pinned_recheck.json`, with the transcripts in `findings/<pkg>.check.json`. Changing a verdict because a hand-edited environment works would make the ledger describe a setup nobody runs.
2. **Four of the five have live servers under the crash.** The `won't start` label answers "does it start as installed today", not "is there a server here". For a package author whose month-old release suddenly "does not start", that difference matters.

## For a package author

- **Cap the dependency.** `mcp[cli]>=1.6.0,<2` in `pyproject.toml` (or port to the 2.x API). `postgres-mcp` 0.4.0 does exactly this — `mcp[cli]<2.0,>=1.25.0` — and is a clean 9-tool server in the ledger with no pins needed by the user.
- **Test the published tarball in a clean environment.** The break is in the dependency resolver, not in your checkout: a local venv from before 2026-12-23 still has `mcp` 1.x and will never show it. This is the PyPI sibling of the npm `ETARGET` failure in [npx-install-fails-etarget.md](npx-install-fails-etarget.md): a dependency moved under an unpinned range.
- **Check the executable name too.** `office-powerpoint-mcp-server` ships its console script as `ppt_mcp_server`; `uvx office-powerpoint-mcp-server` does not launch a server even after the pin.

## For a user today

```sh
uvx --with 'mcp<2' serper-mcp-server
uvx --with 'mcp<2' --with 'pydantic<2.10' chroma-mcp
uvx --with 'mcp<2' --from office-powerpoint-mcp-server ppt_mcp_server
uvx --with 'mcp<2' mcp-google-sheets     # still needs Google credentials
```

These are stopgaps until each package ships a cap or a port; the pinned re-run is recorded so the next pass can check which of the five fixed it.