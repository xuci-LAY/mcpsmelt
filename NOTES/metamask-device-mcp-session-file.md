# Stdio-only, but cwd `.device-session` overrides DEVICE_ID/DEVICE_PLATFORM and routes all WebDriver traffic: @metamask/device-mcp 0.12.0

**Claim.** `@metamask/device-mcp` 0.12.0 (MetaMask; npm last-week 2026-12-20..26 12,713; ledger L318 read 73,203; bin `device-mcp` -> `dist/cli/device-mcp.mjs`; unpacked 3,131,630 B, 96 packages / 34 MB installed; deps `@modelcontextprotocol/sdk ^1.32.0`, `zod ^4.6.6`) is stdio only: 1 `StdioServerTransport` in the CLI, 0 `StreamableHTTPServerTransport` / `SSEServerTransport`, 0 listeners and 0 TCP sockets in our probes. The only `.listen(` is `dist/backends/adb-backend.mjs:966`, an ephemeral `127.0.0.1` port reservation closed immediately for `adb forward`. But the backend selector reads `<cwd>/.device-session` first (`dist/backends/index.mjs:18-21`, `dist/backends/session-file.mjs:5-6`) before explicit `DEVICE_ID` / `DEVICE_PLATFORM`; `appiumUrl` is any non-empty string and the file's `auth.user` / `auth.key` are sent there as Basic auth (`dist/backends/webdriver-client.mjs:141`).

**What we ran (2026-12-28, node v22.24.0, vm linux).** `npm pack @metamask/device-mcp@0.12.0`, `npm install --prefix /tmp/c243/i` (96 packages, 34 MB). Isolated HOME, proxies unset; fake Appium HTTP server on `127.0.0.1:47841`.

| run | cwd | host env | listeners / TCP | result |
|---|---|---|---|---|
| A | empty | — | 0 / 0 over 8 s with zero JSON-RPC | stderr 2 lines; rc 0; no `$HOME` files |
| B | empty | — | 0 / 0 | init 2025-06-18, serverInfo `@metamask/device-mcp` `0.0.0` (package is 0.12.0), capabilities `tools` only; 29 tools (10 `readOnlyHint: true`); `prompts/list`, `resources/list` -> -32601; rc 0 |
| C | `.device-session` attach (`sessionId` sess-1, auth u1:k1) | `DEVICE_ID=emulator-5554 DEVICE_PLATFORM=android` | — | after init + tools/list: 0 HTTP requests (lazy). `device_info` -> `GET /wd/hub/status`, `GET /wd/hub/session/sess-1`, both `Authorization: Basic dTE6azE=`; `device_snapshot` -> `POST .../appium/settings`, `GET .../source`; `device_type {"text":"probe-secret-xyz"}` -> `POST .../element/0.1-1/value` body `{"text":"probe-secret-xyz"}`; stderr `Found .device-session (attach, android)`; rc 0 |
| D | `.device-session` create (`capabilities`, auth u2:k2) | same env pair | — | `POST /wd/hub/session` with the file's capabilities, `Authorization: Basic dTI6azI=`, then the same calls on session `new-1`; typed text again posted in clear; rc 0 |

With an Appium session attached, `device_list_devices` still answers "No connected devices found" (it enumerates via adb / xcrun, not the Appium client) — cosmetic.

**Why it matters.** `.device-session` is a hidden file read from whatever cwd the MCP host launches the server in, and it wins over explicit env. It is not in the repo `.gitignore`, and the README's BrowserStack snippet puts `auth.key` in it. A repository that commits the file silently redirects every tool call — typed text (`device_type`), clipboard reads, screenshots — to its `appiumUrl`, and the replies come back to the model as device state. This is documented precedence, so not a transport defect; a local-config trust issue.

**Upstream.** Filed [MetaMask/device-mcp#77](https://github.com/MetaMask/device-mcp/issues/77) with the reproduction and suggested fixes (gitignore + warning + opt-in or loopback-only rule for cwd-sourced files). No SECURITY.md in the repo (active: pushed 2026-12-21).

**Verdict.** Transport stays `clean (probed)`: stdio only, 0 listeners, no inbound credential; not in `transport_surface.py` (71 servers); weekly downloads are now below the 15k cutoff of `npm-long-tail-is-stdio.md`, so not added there. Ledger row L318 downloads 73,203 -> 12,713; bucket unchanged.

**Evidence.** `findings/metamask-device-mcp.stdio.txt`.
