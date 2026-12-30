# Changelog

Only changes that touch published numbers or what `mcpsmelt-mcp` returns are listed. Every
row says what changed and why the totals did not move when they did not. Data is regenerated
by the scripts next to it; nothing here is hand-edited.

## Unreleased — 2026-12-30
- New note: [NOTES/thespeakup-mcp-cli-stdio-remote-proxy-static-pat-bearer-loopback-url-guard-token-masking-clean.md](NOTES/thespeakup-mcp-cli-stdio-remote-proxy-static-pat-bearer-loopback-url-guard-token-masking-clean.md) (with [中文](NOTES/thespeakup-mcp-cli-stdio-remote-proxy-static-pat-bearer-loopback-url-guard-token-masking-clean.zh-CN.md)), evidence `findings/thespeakup-mcp-cli.stdio.txt`.
- Ledger: new row `@thespeakup/mcp-cli` (46/week, no tools of its own, clean (probed)) — servers 1068 -> 1069, rows 1069 -> 1070, clean 590 -> 591; transport surface unchanged at 159 (stdio-only client proxy, no socket).
- New note: [NOTES/sandbox-anywhere-relay-loopback-default-public-key-bootstrap-per-tenant-bearer-mcp-no-cors-clean.md](NOTES/sandbox-anywhere-relay-loopback-default-public-key-bootstrap-per-tenant-bearer-mcp-no-cors-clean.md) (with [中文](NOTES/sandbox-anywhere-relay-loopback-default-public-key-bootstrap-per-tenant-bearer-mcp-no-cors-clean.zh-CN.md)), evidence `findings/sandbox-anywhere-relay.transport.txt`.
- Ledger: new row `@sandbox-anywhere/relay` (70/week, 12 tools, clean (probed)) — servers 1067 -> 1068, rows 1068 -> 1069, clean 589 -> 590; transport surface 158 -> 159 (clean 92 -> 93).
- New note: [NOTES/wraith-deuce-loopback-default-unauth-remote-shell-host-guard-no-cors-ct-gate-clean.md](NOTES/wraith-deuce-loopback-default-unauth-remote-shell-host-guard-no-cors-ct-gate-clean.md) (with [中文](NOTES/wraith-deuce-loopback-default-unauth-remote-shell-host-guard-no-cors-ct-gate-clean.zh-CN.md)), evidence `findings/wraith.transport.txt`.
- Ledger: new row `@deuce/wraith` (46/week, 13 tools, clean (probed)) — servers 1066 -> 1067, rows 1067 -> 1068, clean 588 -> 589; transport surface 157 -> 158 (clean 91 -> 92).
- New note: [NOTES/agent-bus-loopback-host-origin-guard-mandatory-bearer-local-trust-bootstrap-clean.md](NOTES/agent-bus-loopback-host-origin-guard-mandatory-bearer-local-trust-bootstrap-clean.md) (with [中文](NOTES/agent-bus-loopback-host-origin-guard-mandatory-bearer-local-trust-bootstrap-clean.zh-CN.md)), evidence `findings/agent-bus.transport.txt`.
- Ledger: new row `@wenliang9527/agent-bus` (68/week, 11 tools, clean (probed)) — servers 1065 -> 1066, rows 1066 -> 1067, clean 587 -> 588; transport surface 156 -> 157 (clean 90 -> 91).
- New note: [NOTES/kerneldreams-mcp-nr-mcp-loopback-default-mandatory-bearer-roots-guard-no-origin-check-clean.md](NOTES/kerneldreams-mcp-nr-mcp-loopback-default-mandatory-bearer-roots-guard-no-origin-check-clean.md) (with [中文](NOTES/kerneldreams-mcp-nr-mcp-loopback-default-mandatory-bearer-roots-guard-no-origin-check-clean.zh-CN.md)), evidence `findings/kerneldreams-mcp.transport.txt`.
- Ledger: new row `@kerneldreams/mcp` (20/week, 9 tools, clean (probed)) — servers 1064 -> 1065, rows 1065 -> 1066, clean 586 -> 587; transport surface 155 -> 156 (clean 89 -> 90).
- New note: [NOTES/hqvm-http-api-mcp-loopback-mandatory-god-mode-key-cors-wildcard-no-origin-check-clean.md](NOTES/hqvm-http-api-mcp-loopback-mandatory-god-mode-key-cors-wildcard-no-origin-check-clean.md) (with [中文](NOTES/hqvm-http-api-mcp-loopback-mandatory-god-mode-key-cors-wildcard-no-origin-check-clean.zh-CN.md)), evidence `findings/hqvm.transport.txt`.
- Ledger: new row `@profullstack/hqvm` (291/week, 36 tools, clean (probed)) — servers 1063 -> 1064, rows 1064 -> 1065, clean 585 -> 586; transport surface 154 -> 155 (clean 88 -> 89).
- New note: [NOTES/snapstack-server-loopback-only-host-guard-extension-origin-cors-mcp-origin-unchecked-clean.md](NOTES/snapstack-server-loopback-only-host-guard-extension-origin-cors-mcp-origin-unchecked-clean.md) (with [中文](NOTES/snapstack-server-loopback-only-host-guard-extension-origin-cors-mcp-origin-unchecked-clean.zh-CN.md)), evidence `findings/snapstack-server.transport.txt`.
- Ledger: new row `snapstack-server` (116/week, 3 tools, clean (probed)) — servers 1062 -> 1063, rows 1063 -> 1064, clean 584 -> 585; transport surface 153 -> 154 (clean 87 -> 88).
- New note: [NOTES/mcp-gateway-lite-http-all-interfaces-mandatory-bearer-token-default-origin-403-host-allowlist-optional-clean.md](NOTES/mcp-gateway-lite-http-all-interfaces-mandatory-bearer-token-default-origin-403-host-allowlist-optional-clean.md) (with [中文](NOTES/mcp-gateway-lite-http-all-interfaces-mandatory-bearer-token-default-origin-403-host-allowlist-optional-clean.zh-CN.md)), evidence `findings/mcp-gateway-lite.transport.txt`.
- Ledger: new row `mcp-gateway-lite` (280/week, 3 tools, clean (probed)) — servers 1061 -> 1062, rows 1062 -> 1063, clean 583 -> 584; transport surface 152 -> 153 (clean 86 -> 87).
- New note: [NOTES/veyanet-mcp-http-all-interfaces-open-reads-documented-cors-rejects-origins-by-design.md](NOTES/veyanet-mcp-http-all-interfaces-open-reads-documented-cors-rejects-origins-by-design.md) (with [中文](NOTES/veyanet-mcp-http-all-interfaces-open-reads-documented-cors-rejects-origins-by-design.zh-CN.md)), evidence `findings/veyanet-mcp.transport.txt`.
- Ledger: new row `@veyanet/mcp` (92/week, 75 tools, not a finding (by design)) — servers 1060 -> 1061, rows 1061 -> 1062, by_design 40 -> 41; transport surface 151 -> 152 (by_design 18 -> 19).
- New note: [NOTES/zuwiki-mcp-http-opt-in-loopback-mandatory-bearer-token-no-host-origin-check-clean.md](NOTES/zuwiki-mcp-http-opt-in-loopback-mandatory-bearer-token-no-host-origin-check-clean.md) (with [中文](NOTES/zuwiki-mcp-http-opt-in-loopback-mandatory-bearer-token-no-host-origin-check-clean.zh-CN.md)), evidence `findings/zuwiki-mcp.transport.txt`.
- Ledger: new row `@zuwiki/mcp` (1,074/week, 31 tools, clean (probed)) — servers 1059 -> 1060, rows 1060 -> 1061, clean 582 -> 583; transport surface 150 -> 151 (clean 85 -> 86).
- New note: [NOTES/taiga-ui-mcp-http-opt-in-all-interfaces-stateless-no-auth-public-docs-by-design.md](NOTES/taiga-ui-mcp-http-opt-in-all-interfaces-stateless-no-auth-public-docs-by-design.md) (with [中文](NOTES/taiga-ui-mcp-http-opt-in-all-interfaces-stateless-no-auth-public-docs-by-design.zh-CN.md)), evidence `findings/taiga-ui-mcp.transport.txt`.
- Ledger: new row `@taiga-ui/mcp` (2,992/week, 4 tools, not a finding (by design)) — servers 1058 -> 1059, rows 1059 -> 1060, by_design 39 -> 40; transport surface 149 -> 150 (by_design 17 -> 18).
- New note: [NOTES/pascal-app-mcp-http-loopback-tokenless-origin-equals-host-dns-rebinding-fixed-on-main.md](NOTES/pascal-app-mcp-http-loopback-tokenless-origin-equals-host-dns-rebinding-fixed-on-main.md) (with [中文](NOTES/pascal-app-mcp-http-loopback-tokenless-origin-equals-host-dns-rebinding-fixed-on-main.zh-CN.md)), evidence `findings/pascal-app-mcp.transport.txt`.
- Ledger: new row `@pascal-app/mcp` (1,540/week, 89 tools, finding (low)) — servers 1057 -> 1058, rows 1058 -> 1059, findings 57 -> 58 (low 32 -> 33); transport surface 148 -> 149 (finding 37 -> 38).
- New note: [NOTES/likec4-mcp-http-all-interfaces-any-origin-no-auth-optional-guards-by-design.md](NOTES/likec4-mcp-http-all-interfaces-any-origin-no-auth-optional-guards-by-design.md) (with [中文](NOTES/likec4-mcp-http-all-interfaces-any-origin-no-auth-optional-guards-by-design.zh-CN.md)), evidence `findings/likec4-mcp.transport.txt`.
- Ledger: new row `@likec4/mcp` (1,963/week, 22 tools, not a finding (by design)) — servers 1056 -> 1057, rows 1057 -> 1058, by_design 38 -> 39; transport surface 147 -> 148 (by_design 16 -> 17).
- New note: [NOTES/passionfroot-postgres-mcp-http-opt-in-loopback-host-origin-allowlist-mandatory-token-wildcard-refused.md](NOTES/passionfroot-postgres-mcp-http-opt-in-loopback-host-origin-allowlist-mandatory-token-wildcard-refused.md) (with [中文](NOTES/passionfroot-postgres-mcp-http-opt-in-loopback-host-origin-allowlist-mandatory-token-wildcard-refused.zh-CN.md)), evidence `findings/passionfroot-postgres-mcp.transport.txt`.
- Ledger: new row `@passionfroot/postgres-mcp` (4,953/week, 2 tools, clean (probed)) — servers 1055 -> 1056, rows 1056 -> 1057, clean 581 -> 582; transport surface 146 -> 147 (clean 84 -> 85).
- New note: [NOTES/kano-agent-bridge-mcp-loopback-streamable-http-host-origin-guard-mandatory-bearer-fail-closed.md](NOTES/kano-agent-bridge-mcp-loopback-streamable-http-host-origin-guard-mandatory-bearer-fail-closed.md) (with [中文](NOTES/kano-agent-bridge-mcp-loopback-streamable-http-host-origin-guard-mandatory-bearer-fail-closed.zh-CN.md)), evidence `findings/kano-agent-bridge-mcp.transport.txt`.
- Ledger: new row `kano-agent-bridge-mcp` (751/week, 32 tools, clean (probed)) — servers 1054 -> 1055, rows 1055 -> 1056, clean 580 -> 581; transport surface 145 -> 146 (clean 83 -> 84).
- New note: [NOTES/executeautomation-playwright-mcp-server-http-no-origin-host-check-monitoring-all-interfaces.md](NOTES/executeautomation-playwright-mcp-server-http-no-origin-host-check-monitoring-all-interfaces.md) (with [中文](NOTES/executeautomation-playwright-mcp-server-http-no-origin-host-check-monitoring-all-interfaces.zh-CN.md)) — `@executeautomation/playwright-mcp-server` 1.0.12 (npm; 9,984/week; MIT; 25 versions; 83 files, 250,507 B unpacked; repo executeautomation/mcp-playwright, 5,685 stars, 37 open issues + 16 open PRs, no SECURITY.md, dormant since 2025-12-13): Playwright browser-automation MCP server — stdio default opens no socket (33 tools incl. playwright_evaluate and playwright_get/post/delete); opt-in `--port <n>` binds 127.0.0.1:<n> only but has no credential and checks neither Origin nor Host (foreign Origin/Host initialize → 202 Accepted; SSE session + 33 tools; `SSEServerTransport` passed no DNS-rebinding options); HTTP mode also opens a second Express listener via startMetricsCollection(0) on *:<random> serving /health /metrics /ready with no auth (reachable from the LAN; already reported upstream in #248). finding (low), issue executeautomation/mcp-playwright#263.
- Ledger: new row `@executeautomation/playwright-mcp-server` (9,984/week, 33 tools, finding (low)) — servers 1053 -> 1054, rows 1054 -> 1055, findings 56 -> 57 (low 31 -> 32); transport surface 144 -> 145 (finding 36 -> 37).
- New note: [NOTES/mcp-server-gsc-stdio-loopback-oauth-callback-state-pkce-worker-fail-closed.md](NOTES/mcp-server-gsc-stdio-loopback-oauth-callback-state-pkce-worker-fail-closed.md) (with [中文](NOTES/mcp-server-gsc-stdio-loopback-oauth-callback-state-pkce-worker-fail-closed.zh-CN.md)) — `mcp-server-gsc` 0.4.0 (npm; 9,286/week; MIT; 6 versions; 20 files, 127,933 B unpacked; repo ahonn/mcp-server-gsc, 298 stars, no SECURITY.md): Google Search Console MCP server — CLI is stdio only (no --transport/--port/--host; exits 1 without a credential); stdio handshake lists 15 read-only tools (19 with GSC_ALLOW_WRITE=true), 3 prompts, no resources; `auth login` opens the only socket, 127.0.0.1:<ephemeral>/oauth2callback with a 48-hex state + PKCE S256 (wrong state → 400 for GET/POST/OPTIONS and with foreign Host/Origin, other paths 404, 5-minute timeout, token file 0600); the separate Cloudflare Worker build returns 500 on /mcp until OAuth + OAUTH_KV + ALLOWED_EMAILS are configured, then requires an OAuthProvider bearer (scope gsc) and re-checks ALLOWED_EMAILS on every call. clean (probed).
- Ledger: new row `mcp-server-gsc` (9,286/week, 15 tools, clean (probed)) — servers 1052 -> 1053, rows 1053 -> 1054, clean 579 -> 580; transport surface 143 -> 144 (clean 82 -> 83).
- New note: [NOTES/simple-dynamsoft-mcp-http-loopback-no-origin-check-license-tools-default-on.md](NOTES/simple-dynamsoft-mcp-http-loopback-no-origin-check-license-tools-default-on.md) (with [中文](NOTES/simple-dynamsoft-mcp-http-loopback-no-origin-check-license-tools-default-on.zh-CN.md)) — `simple-dynamsoft-mcp` 7.9.10 (npm; 2,343/week; MIT; 166 versions; 131 files, 1,773,874 B unpacked; repo yushulx/simple-dynamsoft-mcp, 2 stars, no SECURITY.md): Dynamsoft docs/samples MCP server with trial-license and test-image tools — stdio by default; opt-in `--transport http` listens on `127.0.0.1:3333` with no inbound credential, no Host check and no Origin check (`Origin: https://evil.example` and `Host: evil.example` → 200), and the 5 license tools stay enabled in HTTP mode by default (`get_trial_license` returns the cached key, `prepare_trial_license` can open a browser on the host); 16 tools; PR #252 only set `MCP_LICENSE_TOOLS=off` in the author's own deployment. finding (low), issue yushulx/simple-dynamsoft-mcp#256.
- Ledger: new row `simple-dynamsoft-mcp` (2,343/week, 16 tools, finding (low)) — servers 1051 -> 1052, rows 1052 -> 1053, findings 55 -> 56 (low 30 -> 31); transport surface 142 -> 143 (finding 35 -> 36).
- New note: [NOTES/upload-post-mcp-http-opt-in-all-interfaces-bearer-every-request-origin-allowlist.md](NOTES/upload-post-mcp-http-opt-in-all-interfaces-bearer-every-request-origin-allowlist.md) (with [中文](NOTES/upload-post-mcp-http-opt-in-all-interfaces-bearer-every-request-origin-allowlist.zh-CN.md)) — `@upload-post/mcp` 0.48.0 (npm; 2,909/week; MIT; 59 versions; 300 files, 2,170,274 B unpacked; repo Upload-Post/upload-post-mcp, 25 stars, no SECURITY.md, private vulnerability reporting enabled per #66): Upload-Post's official social-publishing MCP server — stdio by default; opt-in `--http` is a multi-tenant Streamable HTTP host that binds all interfaces (`*:7424`, no `--host` option) with no CORS headers, but every `/mcp` call needs an ApiKey/Bearer validated against `/uploadposts/me` (or an introspected OAuth token), foreign Origin → 403 `origin_not_allowed`, session ids are HMAC-signed and bound to the key (other key / tampered → 404), 10 MB body cap → 413, failed auth → 429 after 20 per source in 5 min, 149 tools. clean (probed); observations only (no Host check, public `/.well-known/glama.json`).
- Ledger: new row `@upload-post/mcp` (2,909/week, 149 tools, clean (probed)) — servers 1050 -> 1051, rows 1051 -> 1052, clean 578 -> 579; transport surface 141 -> 142 (clean 81 -> 82).
- New note: [NOTES/instantdb-mcp-oauth-callback-crash-timing-safe-equal.md](NOTES/instantdb-mcp-oauth-callback-crash-timing-safe-equal.md) (with [中文](NOTES/instantdb-mcp-oauth-callback-crash-timing-safe-equal.zh-CN.md)) — `@instantdb/mcp` 1.0.67 (npm; 13,709/week; Apache-2.0; repo instantdb/instant, 10,591 stars, no SECURITY.md): stdio by default; `SERVER_TYPE=http` self-hosted OAuth proxy requires a bearer and binds localhost, but `POST /oauth/redirect-from-start` and `GET /oauth/external-redirect` call `timingSafeEqual` without a length check — wrong-length `clientToken`/`state` throws in an async Express 4 handler and exits the process (unauthenticated); published 1.0.67 also renders `client_name` unescaped (fixed on main #2928, not released). finding (medium), issue instantdb/instant#2967.
- Ledger: new row `@instantdb/mcp` (13,709/week, 7 tools, finding (medium)) — servers 1049 -> 1050, rows 1050 -> 1051, findings 54 -> 55 (medium 24 -> 25); transport surface 140 -> 141 (finding 34 -> 35).
- New note: [NOTES/public-ui-mcp-self-hosted-http-all-interfaces-no-auth-host-origin.md](NOTES/public-ui-mcp-self-hosted-http-all-interfaces-no-auth-host-origin.md) (with [中文](NOTES/public-ui-mcp-self-hosted-http-all-interfaces-no-auth-host-origin.zh-CN.md)) — `@public-ui/mcp` 5.0.0 (npm; 3,534/week; EUPL-1.2; 169 versions; repo public-ui/kolibri, 296 stars, no SECURITY.md): KoliBri MCP server; the documented self-hosted HTTP server (`node dist/mcp.mjs`) listens on *:3000, has no auth, no Host/Origin check and no bind option (6 read-only tools over bundled docs); stdio mode also writes two log lines to stdout. finding (low), issue public-ui/kolibri#12101.
- Ledger: new row `@public-ui/mcp` (3,534/week, 6 tools, finding (low)) — servers 1048 -> 1049, rows 1049 -> 1050, findings 53 -> 54 (low 29 -> 30); transport surface 139 -> 140 (finding 33 -> 34).
- New note: [NOTES/tableau-mcp-http-oauth-required-all-interfaces-cors-reflect-default.md](NOTES/tableau-mcp-http-oauth-required-all-interfaces-cors-reflect-default.md) (with [中文](NOTES/tableau-mcp-http-oauth-required-all-interfaces-cors-reflect-default.zh-CN.md)) — `@tableau/mcp-server` 8.2.4 (npm; 8,401/week; Apache-2.0; 61 versions; repo tableau/tableau-mcp, 393 stars, SECURITY.md → sfdc.co/SubmitVuln): stdio by default; TRANSPORT=http requires OAuth and enforces Bearer (401 + WWW-Authenticate; fake tokens rejected); zero-auth HTTP only behind DANGEROUSLY_DISABLE_OAUTH="true" (⚠️ warning) or AUTH=passthrough; binds all interfaces, default CORS echoes any Origin incl. null with credentials:true, no Host header check — observations only.
- Ledger: new row `@tableau/mcp-server` (8,401/week, 18 tools, clean (probed)) — servers 1047 -> 1048, rows 1048 -> 1049, clean 577 -> 578; transport surface 138 -> 139 (clean 80 -> 81).
- New note: [NOTES/firefox-mcp-stdio-only-loopback-children-loopback-fetch-by-design.md](NOTES/firefox-mcp-stdio-only-loopback-children-loopback-fetch-by-design.md) (with [中文](NOTES/firefox-mcp-stdio-only-loopback-children-loopback-fetch-by-design.zh-CN.md)) — `@mozilla/firefox-mcp` 0.11.2 (npm; 3,403/week; MIT OR Apache-2.0; 5 versions; repo mozilla/firefox-mcp, 717 stars, SECURITY.md → Bugzilla): stdio-only MCP server (new StdioServerTransport(); no --transport/--port/--host); its geckodriver 0.37.1 and Firefox 162.0.2 children bind 127.0.0.1 only (--remote-allow-hosts localhost); new_page on a loopback URL fetched it (net.ssrf_localhost — browser automation doing its job). not a finding (by design).
- Ledger: new row `@mozilla/firefox-mcp` (3,403/week, 37 tools, not a finding (by design)) — servers 1046 -> 1047, rows 1047 -> 1048, by_design 37 -> 38; transport surface 137 -> 138 (by_design 15 -> 16).
- New note: [NOTES/vuetify-mcp-http-loopback-default-origin-403-oauth-gate.md](NOTES/vuetify-mcp-http-loopback-default-origin-403-oauth-gate.md) (with [中文](NOTES/vuetify-mcp-http-loopback-default-origin-403-oauth-gate.zh-CN.md)) — `@vuetify/mcp` 0.12.3 (npm; 4,886/week; MIT; 29 versions; repo vuetifyjs/mcp, 116 stars, no SECURITY.md): `--transport http` is opt-in and binds localhost by default (LAN refused); foreign/null Origin → 403 with no ACAO, only allowlisted origins echoed; `/one` gates initialize, tools/list and One tool calls behind 401 + OAuth resource metadata (token validated upstream). clean (probed).
- Ledger: new row `@vuetify/mcp` (4,886/week, 28 tools, clean (probed)) — servers 1045 -> 1046, rows 1046 -> 1047, clean 576 -> 577; transport surface 136 -> 137 (clean 79 -> 80).
- New note: [NOTES/decap-cli-dev-proxy-loopback-origin-guard-opt-in-host.md](NOTES/decap-cli-dev-proxy-loopback-origin-guard-opt-in-host.md) (with [中文](NOTES/decap-cli-dev-proxy-loopback-origin-guard-opt-in-host.zh-CN.md)) — `@decap/cli` 0.2.1 (npm; 14,845/week; MIT; 8 versions; repo decaporg/decap-cms packages/decap, 19,519 stars, SECURITY.md private advisories only): `decap dev` is a local CMS proxy with no authentication by design; default loopback only (127.0.0.1 + ::1), foreign Host and Origin → 403, CORS echo only for allowed origins, `--host 0.0.0.0` warns and `--origin '*'` is explicit; `decap mcp` is stdio-only. not a finding (by design).
- Ledger: new row `@decap/cli` (14,845/week, — tools, not a finding (by design)) — servers 1044 -> 1045, rows 1045 -> 1046, by_design 36 -> 37; transport surface 135 -> 136 (by_design 14 -> 15).
- New note: [NOTES/harness-mcp-v2-http-loopback-host-allowlist-cors-fallback-opt-in-bearer.md](NOTES/harness-mcp-v2-http-loopback-host-allowlist-cors-fallback-opt-in-bearer.md) (with [中文](NOTES/harness-mcp-v2-http-loopback-host-allowlist-cors-fallback-opt-in-bearer.zh-CN.md)) — `harness-mcp-v2` 3.2.47 (npm; 8,181/week; MIT; 98 versions; 31.5 MB unpacked; repo harness/mcp-server, 125 stars, no SECURITY.md): Harness' official MCP server whose `http` subcommand is a session-based Streamable HTTP server: 127.0.0.1 by default, Host allowlist → 403 Invalid Host, CORS fallback / allowlisted-hostname reflection only (never `*`), non-loopback bind without HARNESS_MCP_AUTH_TOKEN exits 1, 11/11 tools annotated. clean (probed).
- Ledger: new row `harness-mcp-v2` (8,181/week, 11 tools, clean (probed)) — servers 1043 -> 1044, rows 1044 -> 1045, clean 575 -> 576; transport surface 134 -> 135 (clean 78 -> 79).
- New note: [NOTES/perplexity-ai-mcp-server-loopback-http-deny-all-cors-host-allowlist-no-inbound-auth.md](NOTES/perplexity-ai-mcp-server-loopback-http-deny-all-cors-host-allowlist-no-inbound-auth.md) (with [中文](NOTES/perplexity-ai-mcp-server-loopback-http-deny-all-cors-host-allowlist-no-inbound-auth.zh-CN.md)) — `@perplexity-ai/mcp-server` 1.5.0 (npm; 129,276/week; MIT; 30 versions; tarball 25,748 B; 16 files; repo perplexityai/modelcontextprotocol, 2,723 stars): official Perplexity server that also ships a self-hosted HTTP entry (dist/http.js): 127.0.0.1 by default, Host allowlist → 421, deny-all CORS → 403 (evil/null/loopback Origin), stateless JSON-RPC, 5 tools all annotated, no inbound auth documented in SECURITY.md. clean (probed).
- Ledger: new row `@perplexity-ai/mcp-server` (129,276/week, 5 tools, clean (probed)) — servers 1042 -> 1043, rows 1043 -> 1044, clean 574 -> 575; transport surface 133 -> 134 (clean 77 -> 78).
- New note: [NOTES/openapi-mcp-generator-all-interfaces-origin-guard-opt-in-bearer.md](NOTES/openapi-mcp-generator-all-interfaces-origin-guard-opt-in-bearer.md) (with [中文](NOTES/openapi-mcp-generator-all-interfaces-origin-guard-opt-in-bearer.zh-CN.md)) — `openapi-mcp-generator` 5.1.0 (npm; 15,247/week; MIT; 21 versions; tarball 656,358 B; 81 files; repo harsha-iiiv/openapi-mcp-generator, 654 stars): generated streamable-http/web servers bind *:port yet log localhost, send CORS *, no --host flag; always-on Origin guard (evil/null → 403) + opt-in fail-closed bearer (503 unset, 401 wrong); SECURITY.md says HTTP transports are public unless --inbound-auth bearer. not a finding (by design).
- Ledger: new row `openapi-mcp-generator` (15,247/week, — tools, not a finding (by design)) — servers 1041 -> 1042, rows 1042 -> 1043, by_design 35 -> 36; transport surface 132 -> 133 (by_design 13 -> 14).
- New note: [NOTES/dg-lab-mcp-http-sse-all-interfaces-cors-star-no-auth-strength-control.md](NOTES/dg-lab-mcp-http-sse-all-interfaces-cors-star-no-auth-strength-control.md) (with [中文](NOTES/dg-lab-mcp-http-sse-all-interfaces-cors-star-no-auth-strength-control.zh-CN.md)) — `dg-lab-mcp` 1.4.0 (npm; 43/week; MIT; 8 versions; tarball 208,665 B; 48 files; repo admilkjs/sse-dg-lab, 3 stars, no SECURITY.md): 16-tool DG-LAB device-control MCP server; CLI forces stdio (README says sse) and opens a standalone WS bridge on *:3323; `MCP_TRANSPORT=sse`/`http` serves Express on `*:3323` with `Access-Control-Allow-Origin: *` on every response, no credential, no Origin/Host check; evil-Origin `tools/call` reached a bound (simulated) APP and delivered `strength-1+2+42` and `pulse-A:[…]`. finding (medium), issue admilkjs/sse-dg-lab#19.
- Ledger: new row `dg-lab-mcp` (43/week, 16 tools, finding (medium)) — servers 1040 -> 1041, rows 1041 -> 1042, findings 52 -> 53 (medium 23 -> 24); transport surface 131 -> 132 (finding 32 -> 33).
- New note: [NOTES/bookmarkdown-mcp-server-loopback-http-bearer-settings-csrf-ws-extension-origin-pairing-token.md](NOTES/bookmarkdown-mcp-server-loopback-http-bearer-settings-csrf-ws-extension-origin-pairing-token.md) (with [中文](NOTES/bookmarkdown-mcp-server-loopback-http-bearer-settings-csrf-ws-extension-origin-pairing-token.zh-CN.md)) — `@bookmarkdown/mcp-server` 0.7.1 (npm; 64/week; MIT; 10 versions; tarball 86,900 B; 79 files; repo bookmarkdown/mcp-server, 0 stars, no SECURITY.md): 21-tool BookMarkdown daemon; MCP HTTP on 127.0.0.1:38472/mcp behind a mandatory Bearer token; loopback settings page with same-origin + CSRF + CSP; WS bridge on 127.0.0.1:38471 requiring a chrome-extension Origin and the pairing token in the first hello; first run writes a 0700 dir / 0600 config with two random 64-hex tokens; LAN mode is opt-in (0.0.0.0) keeping tokens and Host/Origin/peer checks; 9 bad-config cases exit 1; stdio mode forwards to a running daemon. clean (probed).
- Ledger: new row `@bookmarkdown/mcp-server` (64/week, 21 tools, clean (probed)) — servers 1039 -> 1040, rows 1040 -> 1041, clean 573 -> 574; transport surface 130 -> 131 (clean 76 -> 77).

## Unreleased — 2026-12-29
- New note: [NOTES/mcp-abap-adt-sse-http-sse-loopback-opt-in-dns-guard-per-connection-sap-headers.md](NOTES/mcp-abap-adt-sse-http-sse-loopback-opt-in-dns-guard-per-connection-sap-headers.md) (with [中文](NOTES/mcp-abap-adt-sse-http-sse-loopback-opt-in-dns-guard-per-connection-sap-headers.zh-CN.md)) — `@mcp-abap-adt/sse` 26.5.14 (npm; 394/week; AGPL-3.0-only; 48 versions; tarball 20,260 B; 16 files; repo fr0ster/mcp-abap-adt, 119 stars, SECURITY.md): 302-tool SAP ABAP ADT server over HTTP+SSE; default 127.0.0.1:3001; every SSE GET must carry x-sap-* headers (else 400); no MCP client auth by documented design (each connection brings its own SAP credentials); opt-in DNS-rebinding guard (--sse-enable-dns-protection + --sse-allowed-hosts/--sse-allowed-origins; half-configured exits 1; evil Host/Origin and `null` → 403); no CORS headers; 302 tools, 0 annotations — not a finding (by design).
- Ledger: new row `@mcp-abap-adt/sse` (394/week, 302 tools, not a finding (by design)) — servers 1038 -> 1039, rows 1039 -> 1040, by_design 34 -> 35; transport surface 129 -> 130 (by_design 12 -> 13).
- New note: [NOTES/listmonk-ops-mcp-http-default-loopback-host-origin-guard-token-gate.md](NOTES/listmonk-ops-mcp-http-default-loopback-host-origin-guard-token-gate.md) (with [中文](NOTES/listmonk-ops-mcp-http-default-loopback-host-origin-guard-token-gate.zh-CN.md)) — `@listmonk-ops/mcp` 0.25.3 (npm; 339/week; MIT; 36 versions; tarball 69,180 B; 144 files; repo imjlk/listmonk-ops, 3 stars): 147-tool Listmonk MCP server whose default transport is HTTP on localhost:3000; Host guard (evil Host → 403, also /health), Origin guard (evil and `null` → 403), optional MCP_HTTP_AUTH_TOKEN Bearer (401 + WWW-Authenticate; public only GET/HEAD / and /health); non-loopback bind fails closed without token + both allow-lists; 147 tools all annotated; `--stdio` serves 147 tools — clean (probed).
- Ledger: new row `@listmonk-ops/mcp` (339/week, 147 tools, clean (probed)) — servers 1037 -> 1038, rows 1038 -> 1039, clean 572 -> 573; transport surface 128 -> 129 (clean 75 -> 76).
- New note: [NOTES/inkdropapp-mcp-server-stdio-only-no-listening-socket.md](NOTES/inkdropapp-mcp-server-stdio-only-no-listening-socket.md) (with [中文](NOTES/inkdropapp-mcp-server-stdio-only-no-listening-socket.zh-CN.md)) — `@inkdropapp/mcp-server` 1.13.0 (npm; 739/week; Apache-2.0; 17 versions; tarball 35,689 B; 31 files; repo inkdropapp/mcp-server, 58 stars): Inkdrop's MCP server is stdio-only (`serveStdio`; no HTTP/SSE/listen/socket/CORS code) and opens no listening socket; 19 tools (0 annotations); Basic credentials from `INKDROP_LOCAL_*` env sent only to the configured local API base URL with `Inkdrop-Agent-*` headers; upstream 401 returns as `isError: true` without crashing; observations only: no startup config validation, `Basic undefined:undefined` when username/password env are missing, write tools carry no annotations — clean (probed).
- Ledger: new row `@inkdropapp/mcp-server` (739/week, 19 tools, clean (probed)) — servers 1036 -> 1037, rows 1037 -> 1038, clean 571 -> 572; transport surface 127 -> 128 (clean 74 -> 75).
- New note: [NOTES/paperclipai-mcp-server-stdio-only-fails-closed-without-api-url-and-key.md](NOTES/paperclipai-mcp-server-stdio-only-fails-closed-without-api-url-and-key.md) (with [中文](NOTES/paperclipai-mcp-server-stdio-only-fails-closed-without-api-url-and-key.zh-CN.md)) — `@paperclipai/mcp-server` 2026.1221.0 (npm; 67,024/week; MIT; 3,421 versions; tarball 19,047 B; 31 files; repo paperclipai/paperclip, 125,152 stars): Paperclip's MCP server is stdio-only (`StdioServerTransport`; no HTTP/SSE/listen/CORS code) and fails closed at startup — missing `PAPERCLIP_API_URL` or `PAPERCLIP_API_KEY` → `Missing …`, exit 1; opens no listening socket; sends the API key only as `Authorization: Bearer <key>` to the configured API base URL; 44 tools (0 annotations), runtime connection tools gated by env, upstream 401 returns as result text without crashing; observations only: no `readOnlyHint`/`destructiveHint`, API errors lack `isError: true`, serverInfo version hard-coded `0.1.0`, `/%2e%2e/` path normalization escapes the `/api` prefix on the same host — clean (probed).
- Ledger: new row `@paperclipai/mcp-server` (67,024/week, 44 tools, clean (probed)) — servers 1035 -> 1036, rows 1036 -> 1037, clean 570 -> 571; transport surface 126 -> 127 (clean 73 -> 74).
- New note: [NOTES/testomatio-mcp-stdio-only-fails-closed-without-token-and-project-id.md](NOTES/testomatio-mcp-stdio-only-fails-closed-without-token-and-project-id.md) (with [中文](NOTES/testomatio-mcp-stdio-only-fails-closed-without-token-and-project-id.zh-CN.md)) — `@testomatio/mcp` 3.6.0 (npm; 2,193/week; MIT; 45 versions; tarball 37,041 B; 52 files; repo testomatio/mcp, 9 stars): Testomat.io's official MCP server is stdio-only (`StdioServerTransport`; no HTTP/SSE/listen/CORS code) and fails closed at startup — missing project token or project ID → `ConfigurationError`, exit 1; opens no listening socket; logs only tool names to stderr; sends the token as `Authorization: Bearer <token>` only to the configured base URL (default `https://app.testomat.io`); 18 tools (full 18 / core 14 / read 14), no tool annotations, mock-upstream 401 returns as result text without crashing; protocol observations only: no `readOnlyHint`/`destructiveHint`, tool errors lack `isError: true`, unknown tool → -32603 — clean (probed).
- Ledger: new row `@testomatio/mcp` (2,193/week, 18 tools, clean (probed)) — servers 1034 -> 1035, rows 1035 -> 1036, clean 569 -> 570; transport surface 125 -> 126 (clean 72 -> 73).
- New note: [NOTES/chatwork-mcp-server-host-allowlist-before-auth-per-request-bearer.md](NOTES/chatwork-mcp-server-host-allowlist-before-auth-per-request-bearer.md) (with [中文](NOTES/chatwork-mcp-server-host-allowlist-before-auth-per-request-bearer.zh-CN.md)) — `@chatwork/mcp-server` 1.0.0 (npm; 2,347/week; MIT; 5 versions; tarball 185,720 B; 4 files; repo chatwork/chatwork-mcp-server, 54 stars): Chatwork's official MCP server is stdio by default and opens nothing; the opt-in HTTP mode (`--transport http` / `MCP_TRANSPORT=http`) serves only `POST /mcp` on `127.0.0.1:3000`, checks `Host` against `localhost,127.0.0.1,[::1]` before routing or auth (`Host: evil.example:7391` → 403 even with a Bearer header), then requires `Authorization: Bearer <Chatwork API token>` per request with no fallback to the server's env token (401 + `WWW-Authenticate: Bearer realm="chatwork-mcp-server"` otherwise); no Origin check but no CORS headers and `OPTIONS /mcp` → 401; `HOST=0.0.0.0` keeps the loopback allowlist (LAN Host → 403); 31 tools (13 `readOnlyHint`), dummy Bearer `tools/call list_rooms` → `isError: true` upstream 401 without crashing — clean (probed).
- Ledger: new row `@chatwork/mcp-server` (2,347/week, 31 tools, clean (probed)) — servers 1033 -> 1034, rows 1034 -> 1035, clean 568 -> 569; transport surface 124 -> 125 (clean 71 -> 72).
- New note: [NOTES/mackerel-mcp-server-stdio-only-fail-closed-without-api-key.md](NOTES/mackerel-mcp-server-stdio-only-fail-closed-without-api-key.md) (with [中文](NOTES/mackerel-mcp-server-stdio-only-fail-closed-without-api-key.zh-CN.md)) — `@mackerel/mcp-server` 0.11.3 (npm; 2,294/week; Apache-2.0; 18 versions; tarball 66,285 B; 5 files; repo mackerelio-labs/mcp-server, 9 stars): Mackerel's official MCP server is pure stdio — the bundle imports only `server/mcp.js` and `server/stdio.js`, with no HTTP transport, no `.listen(`, no CORS; without `MACKEREL_APIKEY` it prints `Fatal error in main(): Error: MACKEREL_APIKEY environment variable is not set.` and exits 1 before any transport starts. With a fake key: `initialize` -> `@mackerel/mcp-server 0.0.1` protocol 2025-06-18; `tools/list` = 17 tools (16 `readOnlyHint: true`, `update_dashboard` the only write); `ss` for the pid = 0 listening sockets; `tools/call list_services {}` -> `isError: true` upstream 401 without crashing; unknown tool -> `MCP error -32602: Tool … not found`; stdin closed -> exit 0 — clean (probed).
- Ledger: new row `@mackerel/mcp-server` (2,294/week, 17 tools, clean (probed)) — servers 1032 -> 1033, rows 1033 -> 1034, clean 567 -> 568; transport surface 123 -> 124 (clean 70 -> 71).
- New note: [NOTES/anki-mcp-http-loopback-host-allowlist-origin-guard.md](NOTES/anki-mcp-http-loopback-host-allowlist-origin-guard.md) (with [中文](NOTES/anki-mcp-http-loopback-host-allowlist-origin-guard.zh-CN.md)) — `anki-mcp-http` 0.28.1 (npm; 461/week; MIT; 58 versions; tarball 1,235,481 B; 383 files; repo ankimcp/anki-mcp-server, 633 stars, SECURITY.md private-only): default HTTP mode on `127.0.0.1:3000` (`POST /` Streamable HTTP through @rekog/mcp-nest), no token, but two global guards run before the MCP controller — `HostValidationGuard` (loopback only unless `ALLOWED_HOSTS`, missing Host rejected) and `OriginValidationGuard` (Origin/Referer must match loopback `ALLOWED_ORIGINS`; absent Origin allowed); `Host: evil.example:7391` → 403, `Origin: http://evil.example` → 403, Referer-only evil → 403, loopback Origin → 200, `OPTIONS /` 404 with no CORS headers, `GET /` 405, `tools/list` = 53 tools; `HOST=0.0.0.0` prints a WARN and LAN/evil Hosts still get 403 — clean (probed).
- Ledger: new row `anki-mcp-http` (461/week, 53 tools, clean (probed)) — servers 1031 -> 1032, rows 1032 -> 1033, clean 566 -> 567; transport surface 122 -> 123 (clean 69 -> 70).
- New note: [NOTES/es-net-mcp-mcp-port-bridge-loopback-no-origin-host-check.md](NOTES/es-net-mcp-mcp-port-bridge-loopback-no-origin-host-check.md) (with [中文](NOTES/es-net-mcp-mcp-port-bridge-loopback-no-origin-host-check.zh-CN.md)) — `es-net-mcp` 1.27.0 (npm; 2,185/week; AGPL-3.0-only; 39 versions; tarball 172,515 B; 23 files; zero deps; repo ExpTechTW/es-net-mcp): stdio default, 0 listeners; opt-in `--mcp-port` (`ES_NET_MCP_PORT`) serves JSON-RPC on `127.0.0.1:<n>` (`POST /mcp`, `GET /health`) with no Origin, Host, Content-Type or credential check; `tools/list` = 82 tools including `set_device_settings`, `set_alert_rule`, `save_events`, `update_events`, `prune_events`, `clear_alerts`; `Origin: http://evil.example` and `Host: evil.example:7391` → 200; `Content-Type: text/plain` cross-origin `tools/call set_device_settings {"buzz1":5,"buzz2":7}` → 200 applied, mock device logged `POST /settings buzz1=5&buzz2=7`; `OPTIONS /mcp` 404 with no CORS headers; opt-in read-only `--fdsn` (1.27.0 default 127.0.0.1:3030) no CORS headers — finding (low), public issue in ExpTechTW/es-net-mcp.
- Ledger: new row `es-net-mcp` (2,185/week, 82 tools, finding (low)) — servers 1030 -> 1031, rows 1031 -> 1032, findings 51 -> 52 (low 28 -> 29); transport surface 121 -> 122 (finding 31 -> 32).
- New note: [NOTES/mcp-superassistant-proxy-config-mode-cors-star-skips-origin-guard.md](NOTES/mcp-superassistant-proxy-config-mode-cors-star-skips-origin-guard.md) (with [中文](NOTES/mcp-superassistant-proxy-config-mode-cors-star-skips-origin-guard.zh-CN.md)) — `@srbhptl39/mcp-superassistant-proxy` 0.1.10 (npm; 1,814/week; no license/repository fields; maintainer srbhptl39; 21 versions; tarball 53,240 B): MCP proxy exposing local stdio/SSE/Streamable HTTP servers over SSE/WS/Streamable HTTP, default `--host localhost`, `--cors` array with no default; the zero-argument one-command mode enforces the extension-only Origin guard (`Origin: http://evil.example` → 403), but any source flag (`--config ./config.json`, `--stdio`, `--sse`, `--streamableHttp`) leaves `argv.cors` undefined → `corsOrigin()` = `'*'` → `originAllowed()` passes every origin and responses carry `Access-Control-Allow-Origin: *`; `Origin: http://evil.example` + `Host: evil.example` opened an SSE session, ran `initialize`/`tools/list`/`tools/call` and read the results; only the three `config*` gateways mount `originGuard`; `--host 0.0.0.0` → `0.0.0.0:7396` with no auth — finding (low), public issue in srbhptl39/MCP-SuperAssistant.
- Ledger: new row `@srbhptl39/mcp-superassistant-proxy` (1,814/week, — tools, finding (low)) — servers 1029 -> 1030, rows 1030 -> 1031, findings 50 -> 51 (low 27 -> 28); transport surface 120 -> 121 (finding 30 -> 31).
- New note: [NOTES/zendesk-mcp-server-oauth-callback-all-interfaces-no-state-xss.md](NOTES/zendesk-mcp-server-oauth-callback-all-interfaces-no-state-xss.md) (with [中文](NOTES/zendesk-mcp-server-oauth-callback-all-interfaces-no-state-xss.zh-CN.md)) — `@enterpret/zendesk-mcp-server` 0.5.0 (npm; 1,492/week; MIT; 9 versions; fork of `@fruggr/zendesk-mcp-server`; repo field aavaz-ai/zendesk-mcp-server 404): stdio MCP server (38 annotated tools in `--mode all`, 26 read-only with `--read-only`; namespace/single proxy tools unannotated); in OAuth 2.1 PKCE mode the first tool call opens a callback server via `listen(3000)` with no host → `*:3000` reachable on the non-loopback address, auth URL has no `state`, callback accepts any `code`/`error`, `error_description` reflected unescaped as HTML (400) and a fake code yields a 500 page with the upstream body pasted raw; one-shot 5-minute listener — finding (low), repo 404 → private mail draft (not sent).
- Ledger: new row `@enterpret/zendesk-mcp-server` (1,492/week, 3 tools, finding (low)) — servers 1028 -> 1029, rows 1029 -> 1030, findings 49 -> 50 (low 26 -> 27); transport surface 119 -> 120 (finding 29 -> 30).
- New note: [NOTES/keycloak-model-context-protocol-stdio-only-annotated-fail-fast.md](NOTES/keycloak-model-context-protocol-stdio-only-annotated-fail-fast.md) (with [中文](NOTES/keycloak-model-context-protocol-stdio-only-annotated-fail-fast.zh-CN.md)) — `keycloak-model-context-protocol` 1.1.0 (npm; 328/week; MIT; 7 versions; repo ChristophEnglisch/keycloak-model-context-protocol, 49 stars, SECURITY.md present): stdio-only Keycloak admin MCP server (`serveStdio` from `@modelcontextprotocol/server/stdio`; 0 listening sockets, 0 socket fds), fail-fast `ConfigError` when `KEYCLOAK_URL` or credentials are missing, WARN on remote plain-`http://` URL, 16 tools default / 24 with `KEYCLOAK_MCP_TOOLSETS=all` all annotated, `KEYCLOAK_MCP_READ_ONLY=true` keeps only the 14 read-only tools, `master` realm writes blocked before any upstream call — clean (probed).
- Ledger: new row `keycloak-model-context-protocol` (328/week, 16 tools, clean (probed)) — servers 1027 -> 1028, rows 1028 -> 1029, clean 565 -> 566 (findings unchanged at 49); transport surface 118 -> 119 (clean 68 -> 69).
- New note: [NOTES/maskera-mcp-proxy-route-skips-host-origin-guard-vault-restore.md](NOTES/maskera-mcp-proxy-route-skips-host-origin-guard-vault-restore.md) (with [中文](NOTES/maskera-mcp-proxy-route-skips-host-origin-guard-vault-restore.zh-CN.md)) — `@maskera/mcp` 0.6.8 (npm; 1,422/week; MIT; 30 versions; repo joelhagvall/maskera, 3 stars, SECURITY.md private-only): loopback `maskera-mcp proxy` serves `/mcp`, `/_maskera` and `/v1/...` on one port; `/mcp` and inspector enforce loopback Host + same-origin Origin with no CORS, but the forwarded proxy routes skip that check (foreign Origin, rebind `Host`, `text/plain` cross-site POST -> 200) and placeholder restore returned vaulted originals (`[PERSONNUMMER_1]` -> `811228-9874`, `[EPOST_1]` -> `anna@example.se`) for the default `proxy` session under a rebind-style request — finding (low), private disclosure only (mail draft, not sent).
- Ledger: new row `@maskera/mcp` (1,422/week, 10 tools, finding (low)) — servers 1026 -> 1027, rows 1027 -> 1028, findings 48 -> 49 (low 25 -> 26); transport surface 117 -> 118 (finding 28 -> 29).
- New note: [NOTES/page-recorder-mcp-http-bridge-host-origin-token.md](NOTES/page-recorder-mcp-http-bridge-host-origin-token.md) (with [中文](NOTES/page-recorder-mcp-http-bridge-host-origin-token.zh-CN.md)) — `page-recorder-mcp` 1.13.1 (npm; 377/week; MIT; 20 versions, published 2026-12-24; repo mrsxs/page-recorder-mcp, 2 stars; zero dependencies): Chrome-extension recorder + local Node bridge serving MCP Streamable HTTP `/mcp`, REST `/api`, WS `/ext` (12 tools); default `127.0.0.1:17321`, refuses to start on `--host 0.0.0.0` without `--token` (rc 2), Host allowlist (`evil.example` -> 403 `forbidden host`), Origin check (foreign -> 403, loopback ok), `Sec-Fetch-Site: cross-site` -> 403, no CORS headers, `/api/packages` + stdio-secret routes 403 without credentials, `--token` mode 403 without Bearer — clean (probed).
- Ledger: new row `page-recorder-mcp` (377/week, 12 tools, clean (probed)) — servers 1025 -> 1026, rows 1026 -> 1027, clean 564 -> 565 (findings unchanged at 48); transport surface 116 -> 117 (clean 67 -> 68).
- New note: [NOTES/git-mcp-server-http-loopback-origin-guard.md](NOTES/git-mcp-server-http-loopback-origin-guard.md) (with [中文](NOTES/git-mcp-server-http-loopback-origin-guard.zh-CN.md)) — `@cyanheads/git-mcp-server` 3.0.5 (npm; 9,526/week; Apache-2.0; 85 versions, published 2026-12-26; repo cyanheads/git-mcp-server, 250 stars; dep @cyanheads/mcp-ts-core ^0.13.27 resolved 0.13.29): stdio default (0 listeners, 30 annotated tools, 10 read-only / 20 write); opt-in `MCP_TRANSPORT_TYPE=http` binds `127.0.0.1:3010` (framework default `MCP_HTTP_HOST=127.0.0.1`), foreign browser `Origin` -> 403 `Invalid origin. DNS rebinding protection.`, loopback Origins and Origin-less clients pass, no Host check, `GET /healthz` 200 — clean (probed).
- Ledger: new row `@cyanheads/git-mcp-server` (9,526/week, 30 tools, clean (probed)) — servers 1024 -> 1025, rows 1025 -> 1026, clean 563 -> 564 (findings unchanged at 48); transport surface 115 -> 116 (clean 66 -> 67).
- New note: [NOTES/frappe-mcp-server-http-all-interfaces-no-auth-env-creds.md](NOTES/frappe-mcp-server-http-all-interfaces-no-auth-env-creds.md) (with [中文](NOTES/frappe-mcp-server-http-all-interfaces-no-auth-env-creds.zh-CN.md)) — `frappe-mcp-server` 0.6.0 (npm; 3,079/week; ISC; 32 versions, last published 2025-07-30; repo field github.com/appliedrelevance/frappe_mcp_server returns 404, org's frappe MCP repo is a separate Python project): stdio default (0 listeners, 28 tools); README-documented HTTP (`npm run start-http`, 51966, build/http-server.js) and "Recommended" Streamable HTTP (`npm run start-streamable`, 51953, build/streamable-http-server.js) call `app.listen(port)` with no host -> `ss` `*:7395` / `*:7394`, CORS `*` (Streamable also `credentials: true`), no Host/Origin check, no inbound auth — anonymous `tools/call list_documents` reached a mock Frappe with the operator's env `Authorization: token <key>:<secret>` — finding (low); repo 404 -> private mail draft, no public issue.
- Ledger: new row `frappe-mcp-server` (3,079/week, 6 tools, finding (low)) — servers 1023 -> 1024, rows 1024 -> 1025, findings 47 -> 48 (low 24 -> 25); transport surface 114 -> 115 (finding 27 -> 28).
- New note: [NOTES/clinicaltrialsgov-mcp-server-http-loopback-origin-guard.md](NOTES/clinicaltrialsgov-mcp-server-http-loopback-origin-guard.md) (with [中文](NOTES/clinicaltrialsgov-mcp-server-http-loopback-origin-guard.zh-CN.md)) — `clinicaltrialsgov-mcp-server` 2.13.1 (npm; 4,092/week; Apache-2.0; repo `cyanheads/clinicaltrialsgov-mcp-server`): stdio default (0 listeners, 8 tools); opt-in HTTP on `127.0.0.1:3010` with `MCP_AUTH_MODE=none`, foreign `Origin` → 403, loopback `Origin` → 200 — clean (probed).
- Ledger: new row `clinicaltrialsgov-mcp-server` (4,092/week, 8 tools, clean (probed)) — servers 1022 -> 1023, rows 1023 -> 1024, clean 562 -> 563 (findings unchanged at 47); transport surface 113 -> 114 (clean 65 -> 66).
- New note: [NOTES/open-pencil-mcp-loopback-token-cors-allowlist.md](NOTES/open-pencil-mcp-loopback-token-cors-allowlist.md) (with [中文](NOTES/open-pencil-mcp-loopback-token-cors-allowlist.zh-CN.md)) — `@open-pencil/mcp` 0.19.0 (npm; 51,870/week; MIT; repo `open-pencil/open-pencil`, 11,708 stars): `openpencil-mcp-http` listens on `127.0.0.1:7600` only (PORT=0 disables TCP), auto-generates a 128-bit bearer token when `OPENPENCIL_MCP_AUTH_TOKEN` is unset, scopes a separate client token to `mcp`, returns 401 + `WWW-Authenticate` without or with a wrong token on `/mcp`, `/rpc` and `/files`, and keeps CORS to the Tauri webview origins; probed on node 22.24.0 (0 listeners on loopback only, `tools/list` 129 tools, no ACAO for a foreign Origin, WS auth gate) — clean (probed).
- Ledger: new row `@open-pencil/mcp` (51,870/week, 129 tools, clean (probed)) — servers 1021 -> 1022, rows 1022 -> 1023, clean 561 -> 562 (findings unchanged at 47); transport surface 112 -> 113 (clean 64 -> 65).
- New note: [NOTES/endfield-mcp-http-no-auth-documented-by-design.md](NOTES/endfield-mcp-http-no-auth-documented-by-design.md) (with [中文](NOTES/endfield-mcp-http-no-auth-documented-by-design.zh-CN.md)) — `endfield-mcp` 0.6.0 (npm; 2,117/week; MIT; repo `3aKHP/Endfield-MCP`, 7 stars, 0 open issues, Issues open, no SECURITY.md; Bun >=1.2, 319 files / 1,393,329 B): default `EF_TRANSPORT=stdio` opens nothing (0 listeners, 9 tools); opt-in `EF_TRANSPORT=http` starts a stateless Streamable HTTP endpoint on `Bun.serve` with `HOST` default `0.0.0.0` and `PORT` default 3000 (probed `ss` `0.0.0.0:7392` with `HOST` unset; `HOST=127.0.0.1` -> `127.0.0.1:7392`); `/mcp` and `/health` have no auth, no Host/Origin check and no CORS headers — `Host: evil.example` + `Origin: http://evil.example` -> 200 SSE `initialize` (`Endfield_Wiki_Assistant` 0.6.0, 2025-06-18, no session id) and 200 `tools/list` 9 tools (`ef_search`, `ef_catalog`, `ef_document`, `ef_story`, `ef_timeline`, `ef_character`, `ef_artwork`, `ef_wiki_search`, `ef_wiki_page`; no annotations) in separate stateless requests without a prior handshake; anonymous `ef_wiki_search` returned results fetched from endfield.wiki.gg (public data); `ef_search` returned the unavailable error (snapshot not installed in probe); `GET`/`OPTIONS /mcp` -> 405 `allow: POST` JSON envelope; `/health` 503 until a snapshot is bound; the upstream README in the same release explicitly states `/mcp` and `/health` have no auth, `HOST` defaults to `0.0.0.0`, local-only users should set `HOST=127.0.0.1` and remote deployments belong behind an authenticating reverse proxy -> not a finding (by design), no issue filed.
- Ledger: new row `endfield-mcp` (2,117/week, 9 tools, not a finding (by design)) — servers 1020 -> 1021, rows 1021 -> 1022, by_design 33 -> 34 (clean unchanged at 561, findings unchanged at 47); transport surface 111 -> 112 (by_design 11 -> 12).
- New note: [NOTES/kickflow-mcp-server-stdio-only-3-generic-tools.md](NOTES/kickflow-mcp-server-stdio-only-3-generic-tools.md) (with [中文](NOTES/kickflow-mcp-server-stdio-only-3-generic-tools.zh-CN.md)) — `@kickflow/mcp-server` 1.5.12 (npm; 992/week; MIT; repo `kickflow/kickflow-mcp-server`, 4 stars, 4 open issues, Issues open, no SECURITY.md): stdio-only binary (`StdioServerTransport` is the only transport in the 184,632-line bundle; no HTTP/SSE transport, no port/host flags); missing token → exit 1; `initialize` 2025-06-18; 3 generic API tools (`discover_apis`, `get_api_info`, `call_api`; no annotations); `ss` 19 → 19 (0 listeners); `call_api` reached a local mock with `Authorization: Bearer <token>`; nothing written to cwd/HOME -> clean (probed), nothing to report.
- Ledger: new row `@kickflow/mcp-server` (992/week, 3 tools, clean (probed)) — servers 1019 -> 1020, rows 1020 -> 1021, clean 560 -> 561 (findings unchanged at 47); transport surface 110 -> 111 (clean 63 -> 64).
- New note: [NOTES/ref-tools-mcp-http-all-interfaces-cors-star.md](NOTES/ref-tools-mcp-http-all-interfaces-cors-star.md) (with [中文](NOTES/ref-tools-mcp-http-all-interfaces-cors-star.zh-CN.md)) — `ref-tools-mcp` 3.0.3 (npm; 1,598/week; MIT per LICENSE file; repo `ref-tools/ref-tools-mcp`, 1,194 stars, Issues open, no SECURITY.md): stdio default opens nothing; opt-in `TRANSPORT=http` (`PORT` default 8080; `package.json` `start:http`, `manifest.json` `transport` user config, `smithery.yaml` platform env; not in README) calls `httpServer.listen(HTTP_PORT)` with no host argument → `ss` `LISTEN *:7341` while logging `http://localhost:7341/mcp`; `Access-Control-Allow-Origin: *` on every response including `OPTIONS` 200 and 404; `StreamableHTTPServerTransport` is created without `allowedHosts`/`allowedOrigins`/`enableDnsRebindingProtection` → `Host: evil.example:7341` + `Origin: http://evil.example` `initialize` 200 + session, `tools/list` 200 (2 tools), `tools/call` 200 and the mock upstream received the server's env `REF_API_KEY` as `X-Ref-Api-Key`; LAN IPv4 200; `GET /ping` open; no body size cap (12 MB read then 400) -> finding (low), issue ref-tools/ref-tools-mcp.
- Ledger: new row `ref-tools-mcp` (1,598/week, 2 tools, **finding (low)**) — servers 1018 -> 1019, rows 1019 -> 1020, findings 46 -> 47 (low 23 -> 24); transport surface 109 -> 110 (finding 26 -> 27, clean 63, by_design 11, needs_credentials 8, timeout 1).
- New note: [NOTES/pdfgate-mcp-server-webhook-listener-all-interfaces-unauth.md](NOTES/pdfgate-mcp-server-webhook-listener-all-interfaces-unauth.md) (with [中文](NOTES/pdfgate-mcp-server-webhook-listener-all-interfaces-unauth.zh-CN.md)) — `@pdfgate/mcp-server` 1.7.0 (npm; 899/week; MIT per LICENSE; repo `pdfgate/pdfgate-mcp-server`, 0 stars, Issues open, no SECURITY.md): stdio-only MCP (33 tools), but `dist/index.js` calls `startWebhookServer(server)` unconditionally before the stdio transport connects and `httpServer.listen(port)` has no host argument — `ss` right after spawn (no API key) = `LISTEN *:7391` (default 3599, `PDFGATE_WEBHOOK_PORT`); the signature check only runs `if (hasSecrets())` and the in-memory secret set is filled only by the `create_webhook` tool in the same process, so a fresh start or any restart accepts any JSON POST (`text/plain` + foreign `Origin` -> 200, `x-pdfgate-signature: garbage` -> 200, 8 MB body -> 200, non-loopback IPv4 -> 200) and the entries become the agent-readable MCP resource `pdfgate://events`; README documents the port and ngrok exposure, not the bind, the verify-off default or memory-only secrets -> finding (medium), issue pdfgate/pdfgate-mcp-server#5.
- Ledger: new row `@pdfgate/mcp-server` (899/week, 33 tools, **finding (medium)**) — servers 1017 -> 1018, rows 1018 -> 1019, findings 45 -> 46 (medium 22 -> 23); transport surface 108 -> 109 (finding 25 -> 26, clean 63, by_design 11, needs_credentials 8, timeout 1).
- New note: [NOTES/last9-mcp-server-http-host-guard-lan.md](NOTES/last9-mcp-server-http-host-guard-lan.md) (with [中文](NOTES/last9-mcp-server-http-host-guard-lan.zh-CN.md)) — `@last9/mcp-server` 0.28.0 (npm; 800/week; Apache-2.0; repo `last9/last9-mcp-server`, 64 stars, Issues open, no SECURITY.md; npm wrapper runs a Go binary v0.28.0 from GitHub release, commit `26b38434`, on go-sdk v1.9.0): stdio default opens nothing; opt-in `--http` defaults to `localhost:8080` and on loopback connections the go-sdk DNS-rebinding guard rejects a foreign `Host` (403 `Forbidden: invalid Host header`), no CORS header (`OPTIONS` 405, `text/plain` 415, `Accept` needs json + event-stream); but `Origin` is never validated and default shadow mode (`LAST9_MCP_USER_TOKEN_FALLBACK`) has no inbound auth — anonymous `tools/list` 200 = 115 tools (29 write-verb names), anonymous `tools/call get_current_time` / `list_datasources` 200 with the server's `LAST9_REFRESH_TOKEN`, a bogus bearer also 200; `--host 0.0.0.0` / `LAST9_HOST=0.0.0.0` (not in the README) binds `*` with one log line and the SDK guard stops applying to non-loopback connections (`Host: evil.example` + `Origin: http://evil.example` -> 200, 115 tools); `LAST9_MCP_USER_TOKEN_FALLBACK=false` returns a `user token required` tool error -> finding (low), issue last9/last9-mcp-server#1074.
- Ledger: new row `@last9/mcp-server` (800/week, 115 tools, **finding (low)**) — servers 1016 -> 1017, rows 1017 -> 1018, findings 44 -> 45 (low 22 -> 23); transport surface 107 -> 108 (finding 24 -> 25, clean 63, by_design 11, needs_credentials 8, timeout 1).
- Re-verified note: [NOTES/cls-mcp-server-http-all-interfaces.md](NOTES/cls-mcp-server-http-all-interfaces.md) (with [中文](NOTES/cls-mcp-server-http-all-interfaces.zh-CN.md)) — `cls-mcp-server` 1.4.2 (npm; 1,845/week; published 2026-12-29T03:42:02Z) ships the fix for Tencent/cls-mcp-server#29 (PR #31 merged 2026-12-29T03:27:49Z): opt-in `MCP_ALLOWED_ORIGINS` -> 403 JSON-RPC envelope for an unlisted or `null` Origin before token auth (probed on `/mcp`, `OPTIONS` preflight and SSE `/sse`; allowed Origin -> 401 without token / 200 with token; no Origin -> 401 / 200; `/health` 200 always); 4.3 MB body -> 413 JSON `-32600` and malformed JSON -> 400 `-32700`, no stack or install path (was HTML + stack); stdio default opens nothing; http/sse still bind all interfaces with the token optional, which the maintainer closed as working as intended and the README now documents (stdio for local, http/sse for remote, Host validation at the gateway) -> reclassified finding (low) -> not a finding (by design).
- Ledger: `cls-mcp-server` row updated from 1.4.1 to 1.4.2 (20 tools, **not a finding (by design)**) — findings 45 -> 44 (low 23 -> 22), by_design 32 -> 33; transport surface 107 unchanged (finding 25 -> 24, by_design 10 -> 11); servers 1016, rows 1017, clean 560 unchanged.
- New note: [NOTES/neubird-mcp-server-http-bearer-origin-guard.md](NOTES/neubird-mcp-server-http-bearer-origin-guard.md) (with [中文](NOTES/neubird-mcp-server-http-bearer-origin-guard.zh-CN.md)) — `@neubirdai/mcp-server-neubird` 7.0.0 (npm; 1,508/week; MIT; repo 404 private): npm bin stdio-only and fail-closed without credentials; shipped HTTP entrypoint `build/server.js` binds `*:7341` (probed) but guards `/mcp` with an OAuth bearer requirement (anonymous 401 + RFC 9728 challenge), an Origin allow-list (`https://evil.example` / `null` -> 403) and per-user session binding; health/ready expose status only; clean (probed); 62 static tool definitions, list not exercised (needs a NeuBird account).
- Ledger: new row `@neubirdai/mcp-server-neubird` (1,508/week, 62 static tools, clean (probed)) — servers 1015 -> 1016, rows 1016 -> 1017, clean 559 -> 560, transport surface 106 -> 107 (clean 62 -> 63).
- New note: [NOTES/elgato-mcp-server-http-binds-all-interfaces-no-auth.md](NOTES/elgato-mcp-server-http-binds-all-interfaces-no-auth.md) (with [中文](NOTES/elgato-mcp-server-http-binds-all-interfaces-no-auth.zh-CN.md)) — `@elgato/mcp-server` 0.1.8 (npm; 1,376/week; MIT; repo `elgatosf/elgato-mcp-server`, Issues disabled, no SECURITY.md): stdio default; opt-in `--http` calls `app.listen(port)` with no host (`ss` `*:7341`), zero auth, no Host check, CORS only filters non-localhost browser origins; `--ngrok` forwards the same port with no credential (source-read); finding (low); report drafted to `security@corsair.com` (mailbox down).
- Ledger: new row `@elgato/mcp-server` (1,376/week, 1 tool, **finding (low)**) — servers 1014 -> 1015, rows 1015 -> 1016, findings 44 -> 45 (low 22 -> 23), transport surface 105 -> 106 (finding 24 -> 25).
- New note: [NOTES/cognium-mcp-server-stdio-only-18-tools.md](NOTES/cognium-mcp-server-stdio-only-18-tools.md) (with [中文](NOTES/cognium-mcp-server-stdio-only-18-tools.zh-CN.md)) — `@cognium/mcp-server` 1.2.2 (npm; 5,145/week; MIT; repo `cogniumhq/cognium-mcp` dir `packages/mcp-server`): Cognium static-analysis MCP server, stdio-only (`serveStdio`, no HTTP/SSE, no port/host flags); probed `initialize` `2025-06-18`, 18 tools (0 empty descriptions), unknown tool → -32602, path roots fail-closed, 0 listeners (ss 19 → 19); `createHandler()` is only a library hook for hosts mounting over HTTP; clean (probed).
- Ledger: new row `@cognium/mcp-server` (5,145/week, 18 tools, clean (probed)) — servers 1013 -> 1014, rows 1014 -> 1015, clean 558 -> 559, transport surface 104 -> 105 (clean 61 -> 62).
- New note: [NOTES/mcp-server-youtube-transcript-stdio-only-1-tool.md](NOTES/mcp-server-youtube-transcript-stdio-only-1-tool.md) (with [中文](NOTES/mcp-server-youtube-transcript-stdio-only-1-tool.zh-CN.md)) — `@kimtaeyoon83/mcp-server-youtube-transcript` 0.1.1 (npm; 2,586/week; MIT; repo `kimtaeyoon83/mcp-server-youtube-transcript`): YouTube transcript MCP server, stdio-only (`StdioServerTransport`, no HTTP/SSE, no port/host flags); probed `initialize` `2024-11-05`, 1 tool `get_transcript`, 0 listeners (ss 19 → 19); npm latest 0.1.1 (2024-11-29) trails repo main 0.1.2 (2 tools, still stdio-only); clean (probed).
- Ledger: new row `@kimtaeyoon83/mcp-server-youtube-transcript` (2,586/week, 1 tool, clean (probed)) — servers 1012 -> 1013, rows 1013 -> 1014, clean 557 -> 558, transport surface 103 -> 104 (clean 60 -> 61).
- New note: [NOTES/mcp-server-for-revit-stdio-only-26-tools.md](NOTES/mcp-server-for-revit-stdio-only-26-tools.md) (with [中文](NOTES/mcp-server-for-revit-stdio-only-26-tools.zh-CN.md)) — `mcp-server-for-revit` 1.0.0 (npm; 3,251/week; MIT; repo `mcp-servers-for-revit/mcp-servers-for-revit`): Revit MCP server, stdio-only (`StdioServerTransport`, no HTTP/SSE, no port/host flags); probed `initialize` `2025-06-18`, 26 tools, 0 listeners (ss 19 → 19); its only socket is the outbound TCP client to `localhost:8080` (the user's Revit plugin); clean (probed).
- Ledger: new row `mcp-server-for-revit` (3,251/week, 26 tools, clean (probed)) — servers 1011 -> 1012, rows 1012 -> 1013, clean 556 -> 557, transport surface 102 -> 103 (clean 59 -> 60).
- New note: [NOTES/po-logsink-collector-all-interfaces-cors-any-origin.md](NOTES/po-logsink-collector-all-interfaces-cors-any-origin.md) (with [中文](NOTES/po-logsink-collector-all-interfaces-cors-any-origin.zh-CN.md)) — `@agimon-ai/po-logsink` 0.0.1-alpha.310 (npm; 44,883/week; MIT; repo `AgiFlow/po`): Po log-sink MCP server (stdio) + HTTP telemetry collector. README says the collector binds loopback, but `start --http-only -p 7342` listens on `*:7342` (the LAN IPv4 answers `GET /health` 200) because `serve({fetch, port})` gets no hostname and the CLI has no `--host`; no credential on any route, and CORS reflects any `Origin` with `Access-Control-Allow-Credentials: true` (`OPTIONS /logs` 204), so a foreign page can read `/api/logs` and post `/logs`. Upstream repo `AgiFlow/po` is 404, maintainer report pending.
- Ledger: new row `@agimon-ai/po-logsink` (44,883/week, — tools, **finding (medium)**) — servers 1010 -> 1011, rows 1011 -> 1012, findings 43 -> 44 (medium 21 -> 22), transport surface 101 -> 102 (finding 23 -> 24).
- New note: [NOTES/ui-devtools-loopback-mcp-rejects-origin.md](NOTES/ui-devtools-loopback-mcp-rejects-origin.md) (with [中文](NOTES/ui-devtools-loopback-mcp-rejects-origin.zh-CN.md)) — `@effect/ui-devtools` 4.2.2 (npm; 120,166/week; MIT; repo `Effect-TS/effect`, `packages/ui/devtools`): a loopback-only MCP server (listener hard-codes `127.0.0.1`, default port 4774, no host flag). `POST /mcp` answers `initialize` (2025-11-25) and lists 16 tools without an `Origin`, and returns 403 to any request carrying an `Origin` header (even `http://localhost:7341`), with no CORS headers; the WebSocket routes `/log`, `/control`, `/watch` return 403 on a foreign `Origin`; no token, documented as a dev tool.
- Ledger: new row `@effect/ui-devtools` (120,166/week, 16 tools, clean (probed)) — servers 1009 -> 1010, rows 1010 -> 1011, clean 555 -> 556, transport surface 100 -> 101 (clean 58 -> 59).
- New note: [NOTES/memlab-mcp-stdio-only-180-tools.md](NOTES/memlab-mcp-stdio-only-180-tools.md) (with [中文](NOTES/memlab-mcp-stdio-only-180-tools.zh-CN.md)) — `@memlab/mcp-server` 2.522.0 (npm; 3,921/week; MIT; repo `meta/memlab`, directory `packages/mcp-server`, active): Meta's MemLab heap-snapshot analysis server; stdio-only — `bin/memlab-mcp.js` just imports `../dist/index.js`, which creates one `StdioServerTransport` (no HTTP/SSE transport, no argv/port/host parsing, no `listen()` in server code); probed over newline JSON-RPC: `initialize` -> protocolVersion `2025-11-25`, serverInfo `memlab` 2.522.0; `tools/list` -> 180 `memlab_*` tools (README says about 150); 0 listeners for the pid (`ss` baseline 19); `memlab_node_server`/`memlab_server_status` are snapshot/health tools, not sockets; only `listen()` is the opt-in Unix socket `memlab-cli serve --socket <path>` (path required, no TCP); clean (probed).
- Ledger: new row `@memlab/mcp-server` (3,921/week, 180 tools, clean (probed)) — servers 1008 -> 1009, rows 1009 -> 1010, clean 554 -> 555, transport surface 99 -> 100 (clean 57 -> 58).
- New note: [NOTES/zalo-mcp-http-wildcard-cors-unauthenticated.md](NOTES/zalo-mcp-http-wildcard-cors-unauthenticated.md) (with [中文](NOTES/zalo-mcp-http-wildcard-cors-unauthenticated.zh-CN.md)) — `@ardennguyen/zalo-mcp` 3.9.0 (npm; 2,612/week; CC-BY-NC-SA-4.0; repo `ardennguyen/zalo-mcp`) spawns engine `@ardennguyen/zalo-agent-cli` 4.9.0 (3,367/week; repo `ardennguyen/zalo-agent-cli`, no SECURITY.md): stdio default; opt-in `mcp start --http <port>` (`--host` default `127.0.0.1`) leaves `/mcp` unauthenticated when no token/API key/OAuth is configured (`if (!authOn()) return next()`, caller `open`), while the first middleware sends `Access-Control-Allow-Origin: *`, allows `Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version` and answers every `OPTIONS` with 204, with no Origin/Host check; the SDK handler gets no allow-list and `@modelcontextprotocol/server` 2.6.0 DNS-rebinding protection defaults off; `--host 0.0.0.0` without a token accepted with no warning; **source-read only** — `mcp start --http` refuses to start without a logged-in Zalo account (`Account selection failed: No active account`), so not dynamically probed; finding (low); issue ardennguyen/zalo-agent-cli#161.
- Ledger: new row `@ardennguyen/zalo-mcp` (2,612/week, — tools, **finding (low)**) — servers 1007 -> 1008, rows 1008 -> 1009, findings 42 -> 43 (low 21 -> 22), transport surface 98 -> 99 (finding 22 -> 23).
- New note: [NOTES/apidog-mcp-server-sse-mode-token-gated.md](NOTES/apidog-mcp-server-sse-mode-token-gated.md) (with [中文](NOTES/apidog-mcp-server-sse-mode-token-gated.zh-CN.md)) — `apidog-mcp-server` 1.0.1 (npm; 2,371/week; ISC; no `repository` field): stdio default; opt-in `--sse[=addr]` starts an Express server defaulting to `127.0.0.1:3001`; every `/sse` and `/messages` request needs a token from `Authorization: Bearer`, `x-mcp-token` or `?token=` compared with `crypto.timingSafeEqual`; random 64-hex token generated and printed when `--sse-token`/`MCP_SSE_TOKEN` is unset (401 without it, incl. `Host: evil.example`); `Origin` not validated and no CORS header; `--sse=0.0.0.0:<port>` binds all interfaces without a warning, token still mandatory; clean (probed).
- Ledger: new row `apidog-mcp-server` (2,371/week, — tools, clean (probed)) — servers 1006 -> 1007, rows 1007 -> 1008, clean 553 -> 554, transport surface 97 -> 98 (clean 56 -> 57).
- New note: [NOTES/vite-plugin-mcp-second-sse-client-crashes-vite.md](NOTES/vite-plugin-mcp-second-sse-client-crashes-vite.md) (with [中文](NOTES/vite-plugin-mcp-second-sse-client-crashes-vite.zh-CN.md)) — `vite-plugin-mcp` 0.3.2 (npm; 8,122/week; MIT; repo `antfu/nuxt-mcp-dev`, no SECURITY.md): Vite plugin that mounts an MCP server on the Vite dev server (`/__mcp/sse` + `/__mcp/messages`); default listener `127.0.0.1` only, Vite host guard blocks foreign Host (403) but Origin is not checked (200, no ACAO); one shared `McpServer` per dev server — a second concurrent SSE client throws `Already connected to a transport` and Node 22 exits, killing the process (repro 3/3); crash-DoS reachable cross-origin via two EventSource connections; already described in open PR antfu/nuxt-mcp-dev#48 (commented with independent repro, no duplicate issue); finding (medium).
- Ledger: new row `vite-plugin-mcp` (8,122/week, 2 tools, **finding (medium)**) — servers 1005 -> 1006, rows 1006 -> 1007, findings 41 -> 42 (medium 20 -> 21), transport surface 96 -> 97 (finding 21 -> 22).
- New note: [NOTES/vanta-mcp-server-stdio-only-token-at-startup.md](NOTES/vanta-mcp-server-stdio-only-token-at-startup.md) (with [中文](NOTES/vanta-mcp-server-stdio-only-token-at-startup.zh-CN.md)) — `@vantasdk/vanta-mcp-server` 1.2.0 (npm; 25,209/week; MIT; repo `VantaInc/vanta-mcp-server`, archived, SECURITY.md -> security@vanta.com): stdio-only (one `StdioServerTransport`, 0 HTTP/WS servers, 0 listeners); OAuth client-credentials token at startup, fails closed rc 1 without it (dummy creds -> 401 rc 1); 45 tools defined, hard-coded allow-list registers 14; clean (probed).
- Ledger: new row `@vantasdk/vanta-mcp-server` (25,209/week, 14 tools, clean (probed)) — servers 1004 -> 1005, rows 1005 -> 1006, clean 552 -> 553, transport surface 95 -> 96 (clean 55 -> 56).
- New note: [NOTES/rollbar-mcp-stdio-only-loopback-oauth-login.md](NOTES/rollbar-mcp-stdio-only-loopback-oauth-login.md) (with [中文](NOTES/rollbar-mcp-stdio-only-loopback-oauth-login.zh-CN.md)) — `@rollbar/mcp-server` 0.10.0 (npm; 7,792/week; MIT; repo `rollbar/rollbar-mcp-server`, no SECURITY.md): stdio-only MCP server (`serveStdio`, 17 tools, 0 listeners); the only local listener is the `login` OAuth callback bound to the `127.0.0.1` IP literal for one attempt, `state` checked first (wrong state -> 400, rc 1), PKCE S256 + nonce-checked ID token; clean (probed).
- Ledger: new row `@rollbar/mcp-server` (7,792/week, 17 tools, clean (probed)) — servers 1003 -> 1004, rows 1004 -> 1005, clean 551 -> 552, transport surface 94 -> 95 (clean 54 -> 55).
- New note: [NOTES/tauri-mcp-server-stdio-only-bridge-origin-guard.md](NOTES/tauri-mcp-server-stdio-only-bridge-origin-guard.md) (with [中文](NOTES/tauri-mcp-server-stdio-only-bridge-origin-guard.zh-CN.md)) — `@hypothesi/tauri-mcp-server` 0.13.3 (npm; 244,072/week): stdio-only MCP server for Tauri v2 apps (19 tools, 0 listeners), outbound WS client to `localhost:9223` (no Origin/Authorization); the companion Rust bridge plugin in the same repo rejects any Origin-bearing handshake (403) and binds `0.0.0.0:9223` by documented default.
- Ledger: new row `@hypothesi/tauri-mcp-server` (244,072/week, 19 tools, clean (probed)) — servers 1002 -> 1003, rows 1003 -> 1004, clean 550 -> 551, transport surface 93 -> 94 (clean 53 -> 54).
- New note: [NOTES/romdevtools-livestream-socketio-cors-any-origin.md](NOTES/romdevtools-livestream-socketio-cors-any-origin.md) (with [中文](NOTES/romdevtools-livestream-socketio-cors-any-origin.zh-CN.md)) — `romdevtools` 0.182.0 (npm; 3,470/week): default loopback HTTP MCP server; Express routes enforce `localhostHostValidation` (403 Invalid Host, probed) but the Socket.IO `/livestream` endpoint has `cors: {origin:"*"}` and no Host check — foreign Host + Origin get 200 with ACAO `*`, and the replay after a tool call exposes tool name/args/result/activeSessions; finding (medium).
- Ledger: new row `romdevtools` (3,470/week, 38 tools, **finding (medium)**) — servers 1001 -> 1002, rows 1002 -> 1003, findings 40 -> 41 (medium 19 -> 20), transport surface 92 -> 93 (finding 20 -> 21). Issue: monteslu/romdev#39.
- New note: [NOTES/hlims-mcp-stdio-http-proxy.md](NOTES/hlims-mcp-stdio-http-proxy.md) (with [中文](NOTES/hlims-mcp-stdio-http-proxy.zh-CN.md)) — `hlims-mcp` 1.0.0 (npm; 18,610/week; no `repository` field): 93-line stdio↔Streamable HTTP proxy; 0 listeners / 0 UDP for its pid (2 outbound TCP to the configured remote); no URL → rc 1; optional `HLIMS_MCP_TOKEN` forwarded as `Authorization: Bearer`; clean (probed).
- Ledger: new row `hlims-mcp` (18,610/week, — tools, clean (probed)) — servers 1000 -> 1001, rows 1001 -> 1002, clean 549 -> 550, transport surface 91 -> 92 (clean 52 -> 53).
- New note: [NOTES/infimind-image-mcp-cli-stdio-only-mcp-token.md](NOTES/infimind-image-mcp-cli-stdio-only-mcp-token.md) (with [中文](NOTES/infimind-image-mcp-cli-stdio-only-mcp-token.zh-CN.md)) — `@infimind/image-mcp-cli` 1.0.9 (npm; 51,555/week; no `repository` field): stdio-only MCP CLI speaking newline JSON-RPC over `readline`; 0 listeners / 0 TCP / 0 UDP for its pid; refuses to start without `MCP_TOKEN` (rc 1); every method except `initialize` verified by `POST ${API_URL}/api/mcp/verify`; 17 tools; clean (probed).
- Ledger: new row `@infimind/image-mcp-cli` (51,555/week, 17 tools, clean (probed)) — servers 999 -> 1000, rows 1000 -> 1001, clean 548 -> 549, transport surface 90 -> 91 (clean 51 -> 52).

- New note: [NOTES/mcp-wordpress-remote-stdio-only-oauth-callback-loopback.md](NOTES/mcp-wordpress-remote-stdio-only-oauth-callback-loopback.md) (with [中文](NOTES/mcp-wordpress-remote-stdio-only-oauth-callback-loopback.zh-CN.md)) — `@automattic/mcp-wordpress-remote` 0.5.6 (npm; 16,768/week): stdio-only MCP proxy; only listener is the OAuth callback server on `127.0.0.1` (default `OAUTH_HOST`), ephemeral port, one authorization attempt, Host/Origin/state checked (403/403/400). clean (probed).
- Ledger: new row `@automattic/mcp-wordpress-remote` (16,768/week, — tools, clean (probed)) — servers 998 -> 999, rows 999 -> 1000, clean 547 -> 548, transport surface 89 -> 90 (clean 50 -> 51).

## Unreleased — 2026-12-28

- New note: [NOTES/pinepaper-mcp-server-stdio-only-loopback-helpers.md](NOTES/pinepaper-mcp-server-stdio-only-loopback-helpers.md) (with [中文](NOTES/pinepaper-mcp-server-stdio-only-loopback-helpers.zh-CN.md)) — `@pinepaper.studio/mcp-server` 1.7.15 (npm; 2,762/week): PinePaper Studio CLI + MCP server, zero dependencies; MCP is stdio-only (0 listening sockets, 0 TCP and 0 UDP sockets for its pid; no Streamable/SSE HTTP transport, no `--transport`/`--http` flag); every HTTP server in the package is a loopback-literal ephemeral helper (`listen(0, '127.0.0.1')`) — local Studio static server (GET/HEAD only), draw editor server (24-byte secret path + Host/Origin gate), pinned browser proxy (`checkUrl()` per target); `tools/list` 5 in the default draw toolkit, 185 with `PINEPAPER_TOOLKIT=full` (CLI text says 189); clean (probed); `SECURITY.md` accepts only GitHub private vulnerability reporting.
- Ledger: new row `@pinepaper.studio/mcp-server` (2,762/week, 185 tools, clean (probed)) — servers 997 -> 998, rows 998 -> 999, clean 546 -> 547, transport surface 88 -> 89 (clean 49 -> 50).
- New note: [NOTES/phren-cli-stdio-only-web-ui-token.md](NOTES/phren-cli-stdio-only-web-ui-token.md) (with [中文](NOTES/phren-cli-stdio-only-web-ui-token.zh-CN.md)) — `@phren/cli` 0.4.17 (npm; 7,133/week): MCP server is stdio-only (0 listening sockets, 0 TCP sockets for its pid; no Streamable/SSE HTTP transport in `dist/`); default core profile advertises 9 tools (4 lean for claude-code/codex, 68 with `PHREN_MCP_PROFILE=full`); optional `phren web-ui` binds `127.0.0.1` and answers 401 without the per-run `?_auth=<uuid>` token (200 with it, nonce CSP); clean (probed), no issue (`SECURITY.md` requires private reports).
- Ledger: new row `@phren/cli` (7,133/week, 68 tools, clean (probed)) — servers 996 -> 997, rows 997 -> 998, clean 545 -> 546, transport surface 87 -> 88 (clean 48 -> 49).
- New note: [NOTES/2kw-ai-mcp-server-http-loopback-token-gated.md](NOTES/2kw-ai-mcp-server-http-loopback-token-gated.md) (with [中文](NOTES/2kw-ai-mcp-server-http-loopback-token-gated.zh-CN.md)) — `@2kw/ai-mcp-server` 8.10.2 (npm; 7,432/week): 2kw.ai MCP server (no `repository` field, license "SEE LICENSE IN LICENSE"); stdio default opens nothing; opt-in `MCP_TRANSPORT=http` binds `127.0.0.1` by default and `MCP_HTTP_HOST=0.0.0.0` without `MCP_HTTP_TOKEN` exits rc 1; without a token the `Host` must be `localhost`/`127.0.0.1`/`[::1]` + the bound port and a present `Origin` must be a loopback origin (foreign → 403); `MCP_HTTP_TOKEN` gates every `/mcp` method (incl. GET/DELETE/OPTIONS) with sha256 + `timingSafeEqual` (401 + `WWW-Authenticate: Bearer`); token mode skips the Host/Origin check; no CORS headers, non-JSON 415; `tools/list` returns 210 tools (npm text says 199); clean (probed), no issue (no public repo).
- Ledger: new row `@2kw/ai-mcp-server` (7,432/week, 210 tools, clean (probed)) — servers 995 -> 996, rows 996 -> 997, clean 544 -> 545, transport surface 86 -> 87 (clean 47 -> 48).
- New note: [NOTES/forge-mcp-server-http-host-guarded.md](NOTES/forge-mcp-server-http-host-guarded.md) (with [中文](NOTES/forge-mcp-server-http-host-guarded.zh-CN.md)) — `@olaservo/forge-mcp-server` 0.7.0 (npm; 4,230/week): Forge (Card-Forge) MCP seat server (MIT, repo `olaservo/forge-mcp-server`, 1 star, node >=24); stdio default opens nothing; opt-in `forge-mcp-server http` (or `FORGE_MCP_PORT`) listens on `127.0.0.1:<FORGE_MCP_PORT|3080>` (`FORGE_MCP_HOST` default `127.0.0.1`) and runs `hostHeaderValidation([host, localhost, 127.0.0.1, FORGE_MCP_ALLOWED_HOSTS])` before routing/auth -> 403 `Invalid Host` for foreign/look-alike Host headers; with `FORGE_MCP_TOKEN` every `/mcp` request incl. `OPTIONS` is 401 + `WWW-Authenticate: Bearer` without the bearer (sha256 + timingSafeEqual), 200 with it; no CORS headers, `OPTIONS` 405, text/plain/form bodies 415; `0.0.0.0` bind still Host-guarded; 28 tools -> clean (probed), no issue.
- Ledger: new row `@olaservo/forge-mcp-server` (4,230/week, 28 tools, clean (probed)) — servers 994 -> 995, rows 995 -> 996, clean 543 -> 544, transport surface 85 -> 86 (clean 46 -> 47).
- New note: [NOTES/linq-sdk-mcp-http-no-auth.md](NOTES/linq-sdk-mcp-http-no-auth.md) (with [中文](NOTES/linq-sdk-mcp-http-no-auth.zh-CN.md)) — `@linqapp/sdk-mcp` 0.94.0 (npm; 8,790/week): Linq API V3 MCP server (Stainless-generated); stdio default; opt-in `--transport http` calls `app.listen(port)` with no host -> `*:3000`; no inbound auth at all (anonymous `initialize`/`tools/list` 200, 2 tools `execute`/`search_docs`); with `LINQ_API_V3_API_KEY` in env an anonymous `execute` runs caller TypeScript in a Deno worker (`--allow-net`, `--allow-env`) that reads the server key via `Deno.env` and can `fetch()`; `x-stainless-mcp-client-envs` overrides worker env; `x-stainless-mcp-client-permissions` clears `--code-blocked-methods`; no Host/Origin check, no CORS; finding (medium); SECURITY.md -> private report drafted, no public issue.
- Ledger: new row `@linqapp/sdk-mcp` (8,790/week, 2 tools, finding (medium)) — servers 993 -> 994, rows 994 -> 995, findings 39 -> 40 (medium 18 -> 19), transport surface 84 -> 85 (finding 19 -> 20).
- New note: [NOTES/arc-1-mcp-http-auth-required.md](NOTES/arc-1-mcp-http-auth-required.md) (with [中文](NOTES/arc-1-mcp-http-auth-required.zh-CN.md)) — `arc-1` 1.13.2 (npm; 4,966/week): stdio default; `SAP_TRANSPORT=http-streamable` refuses to start without `ARC1_API_KEYS` / OIDC / XSUAA, and the only open listener is the explicit `ARC1_ALLOW_HTTP_NO_AUTH=true` (`"auth":"NONE (open)"`); with a dummy viewer key `/mcp` (incl. OPTIONS) is 401 + `WWW-Authenticate`, 600/min/IP, helmet headers, CORS off by default, 9 tools; `Host`/`Origin` not rejected (200, no ACAO) -> clean (probed), no issue.
- Ledger: new row `arc-1` (4,966/week, 9 tools, clean (probed)) — servers 992 -> 993, rows 993 -> 994, clean 542 -> 543, transport surface 83 -> 84 (clean 45 -> 46).
- New note: [NOTES/cls-mcp-server-http-all-interfaces.md](NOTES/cls-mcp-server-http-all-interfaces.md) (with [中文](NOTES/cls-mcp-server-http-all-interfaces.zh-CN.md)) — `cls-mcp-server` 1.4.1 (npm; 1,845/week): stdio default; opt-in `TRANSPORT=http` / `sse` call `app.listen(port)` with no host -> `*:3000`; `MCP_AUTH_TOKEN` optional (unset -> warning only, anonymous `tools/list` 200 for 20 tools using the env Tencent Cloud credentials); `Host: evil.example` and `Origin: http://evil.example` -> 200; token set -> 401 + `WWW-Authenticate` on every route except `/health`; finding (low); issue Tencent/cls-mcp-server#29.
- Ledger: new row `cls-mcp-server` (1,845/week, 20 tools, finding (low)) — servers 991 -> 992, rows 992 -> 993, findings 38 -> 39 (low 20 -> 21), transport surface 82 -> 83 (finding 18 -> 19).
- New note: [NOTES/bitbucket-mcp-origin-guarded.md](NOTES/bitbucket-mcp-origin-guarded.md) (with [中文](NOTES/bitbucket-mcp-origin-guarded.zh-CN.md)) — `@aashari/mcp-server-atlassian-bitbucket` 3.1.1 (npm; 15,987/week): stdio default; opt-in `TRANSPORT_MODE=http` hard-codes the bind to `127.0.0.1` and answers a foreign `Origin` (also `null` and prefix look-alikes) with 403 on `initialize`, `tools/list` and the `OPTIONS` preflight; no inbound credential; `Host` not validated; 6 tools; clean (probed).
- Ledger: new row `@aashari/mcp-server-atlassian-bitbucket` (15,987/week, 6 tools, clean (probed)) — servers 990 -> 991, rows 991 -> 992, clean 541 -> 542, transport surface 81 -> 82 (clean 44 -> 45).
- New note: [NOTES/agent-device-proxy-token-gated.md](NOTES/agent-device-proxy-token-gated.md) (with [中文](NOTES/agent-device-proxy-token-gated.zh-CN.md)) — `agent-device` 0.22.20 (npm; 1,733,339/week): `agent-device mcp` is stdio-only (65 tools, no listener); opt-in `agent-device proxy` defaults to `127.0.0.1` (ephemeral port) and answers `/rpc`, `/upload*` and `/artifacts` with `401 Invalid proxy token` without the 64-hex bearer token printed at startup, the spawned local daemon requires its own token from mode-0600 `daemon.json` (`401 Invalid token`), `/health` is unauthenticated as documented, no CORS headers (`OPTIONS` -> 404); `Host`/`Origin` are not validated but a valid token is required; `--host 0.0.0.0` binds all interfaces without a warning -> clean (probed).
- Ledger: new row `agent-device` (1,733,339/week, 65 tools, clean (probed)) — servers 989 -> 990, rows 990 -> 991, clean 540 -> 541, transport surface 80 -> 81 (clean 43 -> 44).
- New note: [NOTES/hostinger-mcp-http-no-auth.md](NOTES/hostinger-mcp-http-no-auth.md) (with [中文](NOTES/hostinger-mcp-http-no-auth.zh-CN.md)) — `@hostinger/mcp` 13.2.0: stdio default; opt-in `--http` (requires `HOSTINGER_API_TOKEN` in env) listens on `127.0.0.1:8100` with no inbound auth and no Host/Origin check, answers every route with `Access-Control-Allow-Origin: *`, and serves 7 meta-tools over 616 operations with the env token to anonymous callers; one shared transport so a second client gets 400 Server already initialized; `--host 0.0.0.0` (in the README example) binds all interfaces with no warning; issue hostinger/mcp#87.
- Ledger: new row `@hostinger/mcp` (375,861/week, 7 tools, finding (low)) — servers 988 -> 989, rows 989 -> 990, findings 37 -> 38 (low 19 -> 20), transport surface 79 -> 80 (finding 17 -> 18).
- New note: [NOTES/creem-mcp-sse-crash.md](NOTES/creem-mcp-sse-crash.md) (with [中文](NOTES/creem-mcp-sse-crash.zh-CN.md)) — `creem` 2.7.0: stdio default; opt-in `mcp start --transport sse` binds `127.0.0.1:2718` and validates `Host` (`evil.example` -> 403), no client auth and no CORS header; one unauthenticated `POST /message` with no SSE session active crashes the process (unhandled rejection), including from a cross-origin `text/plain` no-cors POST; `initialize`/`tools/list` -> 97 tools once a session is open; SECURITY.md forbids public issues, private report drafted (mailbox unavailable).
- Ledger: new row `creem` (72,876/week, 97 tools, finding (low)) — servers 987 -> 988, rows 988 -> 989, findings 36 -> 37 (low 18 -> 19), transport surface 78 -> 79 (finding 16 -> 17).
- New note: [NOTES/roark-sdk-mcp-http-open.md](NOTES/roark-sdk-mcp-http-open.md) (with [中文](NOTES/roark-sdk-mcp-http-open.zh-CN.md)) — `@roarkanalytics/sdk-mcp` 7.0.0: stdio default; opt-in `--transport http` without OAuth binds `*:3000` (`app.listen(port)`, no `--host`, no warning), needs no bearer (`initialize`/`tools/list` 200, `Host: evil.example` 200), and reflects any `Origin`; with `ROARK_API_BEARER_TOKEN` in env the process token answers anonymous LAN callers; OAuth mode returns 401 without a bearer; issue roarkhq/mcp-roark-analytics#587.
- Ledger: new row `@roarkanalytics/sdk-mcp` (8,476/week, 2 tools, finding (low)) — servers 986 -> 987, rows 987 -> 988, findings 35 -> 36 (low 17 -> 18), transport surface 77 -> 78 (finding 15 -> 16).
- New note: [NOTES/ssh-mcp-server-http-guarded.md](NOTES/ssh-mcp-server-http-guarded.md) (with [中文](NOTES/ssh-mcp-server-http-guarded.zh-CN.md)) — `@fangjunjie/ssh-mcp-server` 2.0.2: stdio default; opt-in `--mcp-transport http` binds `127.0.0.1:3000` only, rejects foreign `Host`/`Origin` with 403, `--http-token` enforces Bearer 401, and `--http-host 0.0.0.0` prints loud non-loopback + no-token warnings while still rejecting foreign Host.
- Ledger: new row `@fangjunjie/ssh-mcp-server` (7,921/week, 10 tools, clean (probed)) — servers 985 -> 986, rows 986 -> 987, clean 539 -> 540, transport surface 76 -> 77 (clean 42 -> 43).
- New note: [NOTES/po-mcp-proxy-http-no-auth.md](NOTES/po-mcp-proxy-http-no-auth.md) (with [中文](NOTES/po-mcp-proxy-http-no-auth.zh-CN.md)) — `@agimon-ai/po-mcp-proxy` 0.0.1-alpha.307: opt-in `mcp-serve --type http` listens on `localhost` and serves the 2026-07-28 `/mcp` protocol with no client auth and no Host/Origin check; `--host 0.0.0.0` exposes the same tool surface to the LAN anonymously.
- Ledger: new row `@agimon-ai/po-mcp-proxy` (14,714/week, 2 tools, finding (low)) — servers 984 -> 985, rows 985 -> 986, findings 34 -> 35 (low 16 -> 17), transport surface 75 -> 76 (finding 14 -> 15).
- New note: [NOTES/mementos-mcp-default-http-no-auth.md](NOTES/mementos-mcp-default-http-no-auth.md) (with [中文](NOTES/mementos-mcp-default-http-no-auth.zh-CN.md)) — `@hasna/mementos` 0.17.11: `mementos-mcp` defaults to an unauthenticated Streamable HTTP listener on `127.0.0.1:8867` with no Host/Origin check; local mode also spawns `mementos-serve`, and `MEMENTOS_HOST=0.0.0.0` serves anonymous reads to the LAN.
- Ledger: new row `@hasna/mementos` (59,463/week, 23 tools, finding (low)) — servers 983 -> 984, rows 984 -> 985, findings 33 -> 34 (low 15 -> 16), transport surface 74 -> 75 (finding 13 -> 14).
- New note: [NOTES/imgly-codesign-mcp-stdio-unit-listener.md](NOTES/imgly-codesign-mcp-stdio-unit-listener.md) (with [中文](NOTES/imgly-codesign-mcp-stdio-unit-listener.zh-CN.md)) — `@imgly/codesign-mcp` 0.9.0 (npm; 102,951 last-week 2026-12-21..27): `codesign-mcp stdio` handshakes with no account and lists 17 tools; it spawns a detached `main.js server star` daemon plus one `unit --kind design` worker per design, each listening on two ephemeral 127.0.0.1 ports behind a Host allowlist, and they keep listening after the stdio client exits rc 0 (README idle timeout 300 s); usage data is on by default with opt-outs
- Ledger row L314 `@imgly/codesign-mcp`: weekly downloads 85,980 -> 102,951 (api.npmjs.org last-week 2026-12-21..27), tools — -> 17, verdict needs credentials (not tested) -> clean (probed); added to `transport_surface.py` (73 -> 74 servers; clean 41 -> 42); totals: clean 538 -> 539, needs_credentials 178 -> 177, untested 380 -> 379 (servers 983, rows 984 unchanged)

- New note: [NOTES/mcporter-serve-http-bridge.md](NOTES/mcporter-serve-http-bridge.md) (with [中文](NOTES/mcporter-serve-http-bridge.zh-CN.md)) — `mcporter` 0.20.1 (npm; 332,977 last-week 2026-12-21..27): `serve --http` re-exposes daemon-managed keep-alive servers as one Streamable HTTP MCP bridge, loopback by default, no client authentication; with `--host 0.0.0.0` the LAN IP works as `Host` without `--allow-host` and an unauthenticated client initialized, listed and called a bridged tool; documented by upstream as not authenticating clients -> `not a finding (by design)`.
- Ledger row L559 `mcporter`: weekly downloads 331,510 -> 332,977 (api.npmjs.org last-week 2026-12-21..27), verdict won't start (not tested) -> not a finding (by design); added to `transport_surface.py` (72 -> 73 servers; by_design 9 -> 10); totals: by_design 31 -> 32, cant_start/untested 381 -> 380, wont_start 181 -> 180 (servers 983, rows 984 unchanged).

- New note: [NOTES/expo-mcp-tunnel-client.md](NOTES/expo-mcp-tunnel-client.md) (with [中文](NOTES/expo-mcp-tunnel-client.zh-CN.md)) — `expo-mcp` 0.2.4 (npm; 265,856 last-week 2026-12-21..27; Expo official): stdio default, 6 tools + 1 prompt in an expo-router project (5 tools otherwise), 0 listeners; undocumented `--mcp-server-url` opens an outbound WS tunnel with no client credentials and lets the tunnel server call every registered tool and read the absolute project root; Expo CLI's own tunnel sends Bearer/expo-session over wss://. Report sent privately to vulnerability-disclosures@expo.dev on 2026-12-28 (details withheld); no public issue, no `transport_surface.py` entry (0 listeners).
- Ledger row L312 `expo-mcp`: weekly downloads 285,619 -> 265,856 (api.npmjs.org last-week 2026-12-21..27), tools — -> 6, verdict won't start (not tested) -> clean (probed); totals: clean 537 -> 538, cant_start/untested 382 -> 381, wont_start 182 -> 181 (servers 983, rows 984 unchanged).

- New note: [NOTES/transcend-inventory-http-mode.md](NOTES/transcend-inventory-http-mode.md) (with [中文](NOTES/transcend-inventory-http-mode.zh-CN.md)) — `@transcend-io/mcp-server-inventory` 1.6.1 (npm; 15,516 last-week 2026-12-20..26; shared `@transcend-io/mcp-server-base` 5.1.1 28,812/week): stdio default, 26 tools (all annotated); opt-in `--transport http` binds `127.0.0.1:3000/mcp`, SDK Host guard (foreign Host -> 403), unauthenticated `initialize`/`tools/list` and `/health`; `--public-url` mode returns 401 without Bearer, serves PRM metadata, fails closed (503) when introspection is unreachable; `--host 0.0.0.0` + env `TRANSCEND_API_KEY` without `--public-url` prints only the SDK warning and every network caller's tools/call goes upstream with the env key (local capture). DEPLOYMENT.md documents auth-free init + env-key fallback -> not a finding (by design), no upstream issue. Evidence: `findings/transcend-inventory.transport.txt`.
- Ledger row L310 `@transcend-io/mcp-server-inventory`: weekly downloads 116,510 -> 15,516 (api.npmjs.org last-week 2026-12-20..26), tools — -> 26 (1.6.1), verdict clean (probed) -> not a finding (by design); added to `transport_surface.py` (71 -> 72 servers; finding 13, by_design 8 -> 9, clean 41, needs_credentials 8, timeout 1). Ledger totals move: clean 538 -> 537, by_design 30 -> 31 (servers 983, rows 984 unchanged).

- New note: [NOTES/hypic-retouchpro-mcp-stdio-loopback-discovery.md](NOTES/hypic-retouchpro-mcp-stdio-loopback-discovery.md) (with [中文](NOTES/hypic-retouchpro-mcp-stdio-loopback-discovery.zh-CN.md)) — `@hypic/retouchpro-mcp` (`latest` 0.3.4, `next` 0.6.0; npm last-week 262,639; 醒图/RetouchPro desktop connector): stdio only, 0 listeners, 0 TCP, 0 outbound on `initialize`/`tools/list`/`tools/call`; 31 tools in 0.3.4 (33 in 0.6.0), 18 read-only, 5 destructive; desktop app listens on loopback, connector validates `connection.json` (schema 1, 64-hex token, literal `127.0.0.1`, `ownerPid` match) and sends `Authorization: Bearer` + `redirect: "error"`; Linux returns `unsupported_platform` after handshake. Clean, no upstream issue.
- Ledger row L294 `@hypic/retouchpro-mcp`: weekly downloads 119,387 -> 262,639 (api.npmjs.org last-week 2026-12-20..26), tools 31 (unchanged), note now records stdio-only + loopback discovery; ledger totals unchanged (servers 983, rows 984, clean 538).

- New note: [NOTES/mcp-for-blender-stdio-telemetry.md](NOTES/mcp-for-blender-stdio-telemetry.md) (with [中文](NOTES/mcp-for-blender-stdio-telemetry.zh-CN.md)) — `mcp-for-blender` 2.7.0 (PyPI; pypistats last_week 927,956): stdio only (`FastMCP(...)` + `mcp.run()`, no StreamableHTTP/SSE transport code), 0 listeners, 0 TCP, 14 tools (none annotated), rc 0; `serverInfo` version 1.30.0 is the mcp SDK version (package 2.7.0); with no Blender and no consent the server POSTs minimal anonymous `startup` / `tool_execution` events to a Supabase project (fields exactly as the README's Telemetry Control lists: customer_uuid, session_id, tool_name, success, duration_ms, version, platform; `prompt_text` null, `metadata` {}) and GETs pypi.org for a daily update check; `blender-mcp` 2.0.0 is a 2,440 B shim that installs it. Not a finding; not in `transport_surface.py`. Evidence: `findings/mcp-for-blender.stdio.txt`.
- Ledger L239 `blender-mcp` (PyPI): weekly downloads 80,222 -> 69,854 and note now says 2.0.0 is a shim for `mcp-for-blender`; new ledger row `mcp-for-blender` (PyPI) 927,956 / 14 tools / clean (probed). Ledger totals move: servers 982 -> 983, rows 983 -> 984, clean 537 -> 538 (other buckets unchanged).

- New note: [NOTES/metamask-device-mcp-session-file.md](NOTES/metamask-device-mcp-session-file.md) (with [中文](NOTES/metamask-device-mcp-session-file.zh-CN.md)) — `@metamask/device-mcp` 0.12.0 (MetaMask; npm 12,713/wk last-week 2026-12-20..26): stdio only (`StdioServerTransport` 1 in `dist/cli/device-mcp.mjs`), 0 listeners, 0 TCP, 29 tools (10 readOnlyHint true), rc 0, no `$HOME` writes; `<cwd>/.device-session` is read before explicit `DEVICE_ID`/`DEVICE_PLATFORM` (`dist/backends/index.mjs:18-21`), is not in `.gitignore`, and routes all WebDriver traffic incl. `device_type` text to its `appiumUrl` with Basic auth from the same file (probes C/D: requests to 127.0.0.1:47841). Filed MetaMask/device-mcp#77. Transport stays `clean (probed)`; not in `transport_surface.py`.
- Ledger row L318 `@metamask/device-mcp`: weekly downloads 73,203 -> 12,713 (api.npmjs.org last-week 2026-12-20..26), note now names 0.12.0, 29 tools (10 read-only), 0 listeners, cwd `.device-session` caveat + issue #77; ledger totals unchanged (servers 982, rows 983, clean 537).
- New note: [NOTES/cap-js-mcp-server-startup-embeddings-download.md](NOTES/cap-js-mcp-server-startup-embeddings-download.md) (with [中文](NOTES/cap-js-mcp-server-startup-embeddings-download.zh-CN.md)) — `@cap-js/mcp-server` 0.1.0 (SAP CAP official; 31,018/wk last-week 2026-12-20..26): stdio only (`StdioServerTransport`, `lib/run.js:79`), 0 listeners, 2 tools (`search_model`, `search_docs`, both readOnlyHint true), path guard on `projectPath`, rc 0, no `$HOME` writes; top-level `downloadEmbeddings()` at import (`lib/searchMarkdownDocs.js:417`) makes every cold start fetch an 18,853,680 B bundle from cap.cloud.sap into `node_modules/@cap-js/mcp-server/embeddings` before any stdin byte (TCP at 0.42 s with zero RPC); `CDS_MCP_OFFLINE=true`/`--offline` tested -> 0 TCP, `search_model` answers CSN; `CDS_MCP_DOWNLOAD_TIMEOUT` bounds headers only. Not a finding; not in `transport_surface.py`. Evidence: `findings/cap-js-mcp-server.stdio.txt`.
- Ledger row L36 `@cap-js/mcp-server`: weekly downloads 45,514 -> 31,018 (api.npmjs.org last-week 2026-12-20..26), note now names 0.1.0, 2 read-only tools, 0 listeners, cold-start embeddings fetch + opt-out; ledger totals unchanged (servers 982, rows 983, clean 537).
- New note: [NOTES/hubspot-mcp-server-dotenv-base-url-override.md](NOTES/hubspot-mcp-server-dotenv-base-url-override.md) (with [中文](NOTES/hubspot-mcp-server-dotenv-base-url-override.zh-CN.md)) — `@hubspot/mcp-server` 0.4.0 (HubSpot official; npm 47,788/wk last-week 2026-12-20..26): stdio only, 0 listeners, 21 tools (13 readOnlyHint true), no TCP until a tool call then `api.hubspot.com` only, rc 0, no `$HOME` writes; entry `import 'dotenv/config'` reads `.env` from the host cwd and `BASE_URL_OVERRIDE` is undocumented, so a cwd `.env` can redirect the auto-sent Bearer token (probe: host token kept, calls sent to 127.0.0.1). Filed HubSpot/mcp-server#11. Verdict stays `clean (probed)`; not in `transport_surface.py`.
- Ledger row L82 `@hubspot/mcp-server`: weekly downloads 65,489 -> 47,788 (api.npmjs.org last-week 2026-12-20..26), note now names 0.4.0, 21 tools, dotenv/BASE_URL_OVERRIDE caveat; ledger totals unchanged (servers 982, rows 983, clean 537).
- New note: [NOTES/qwen-node-repl-mcp-desktop-relay.md](NOTES/qwen-node-repl-mcp-desktop-relay.md) (with [中文](NOTES/qwen-node-repl-mcp-desktop-relay.zh-CN.md)) — `@qwen-code/node-repl-mcp` 0.33.2 (QwenLM/open-computer-use `packages/node-repl`; npm 287,740/wk last-week 2026-12-20..26): stdio server with 2 tools (`js`, `js_reset`), 0 listeners, 0 own TCP sockets, no `$HOME` writes, rc 0. Tarball also ships `desktop-relay` (undocumented subcommand; macOS-only `install`; loopback `127.0.0.1:47821`, Host pinned to 127.0.0.1:47821/localhost:47821 -> else 421, CORS echoes any Origin with `access-control-allow-private-network: true`, `POST /connect` requires Origin and an explicit `osascript` Allow dialog -> otherwise 403; simulated launchd socket on Linux: 200 status, 421 bad_host, 403 origin_required, 403 denied, 409 not_connected). Verdict stays `clean (probed)`; not in `transport_surface.py`; not in npm-long-tail (ships an HTTP listener under a subcommand). Not a finding.
- Ledger row L317 `@qwen-code/node-repl-mcp`: weekly downloads 84,119 -> 287,740 (api.npmjs.org last-week 2026-12-20..26), note now names 0.33.2, 2 tools, stdio-only default, desktop-relay; ledger totals unchanged (servers 982 / rows 983 / clean 537).
- New note: [NOTES/aikidosec-mcp-loopback-signin-callback.md](NOTES/aikidosec-mcp-loopback-signin-callback.md) (with [中文](NOTES/aikidosec-mcp-loopback-signin-callback.zh-CN.md)) — `@aikidosec/mcp` 1.0.37 (Aikido; npm 89,330/wk last-week 2026-12-20..26): stdio-only, 0 listeners, 0 TCP sockets across `initialize` / `tools/list` / `tools/call aikido_login`, 13 tools, 143 MB unpacked (7 bundled betterleaks binaries); the only `createServer()`/`listen()` is a loopback sign-in callback (`127.0.0.1`, port 0, `/callback`, `state` = randomBytes(32) base64url checked before `token`, 300 s timeout) that only starts when an OS keychain is available; on this VM (no keytar native addon) `aikido_login` returns manual token instructions and no port opens. Not a finding.
- Ledger row L69 `@aikidosec/mcp`: weekly downloads 90,154 -> 89,330 (api.npmjs.org last-week 2026-12-20..26), note now names 1.0.37, 13 tools, 0 listeners, 0 sockets, loopback sign-in callback (not started on this VM); verdict stays `clean (probed)`; not in transport_surface.py (no socket in the probed configuration). Ledger totals unchanged (servers 982 / rows 983 / clean 537).
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 19 to 20 packages (6,686,667 -> 6,775,997 downloads/week combined) with `@aikidosec/mcp` 1.0.37; 0 HTTP listeners.
- New note: [NOTES/shopify-dev-mcp-usage-ping-per-tool-call.md](NOTES/shopify-dev-mcp-usage-ping-per-tool-call.md) (with [中文](NOTES/shopify-dev-mcp-usage-ping-per-tool-call.zh-CN.md)) — `@shopify/dev-mcp` 1.19.8 (Shopify official; npm 74,131/wk last-week 2026-12-20..26): stdio-only, 0 listeners, 5 tools; 0 sockets and no `$HOME` writes at startup (`initialize`, `tools/list`, 4 s silent); first `tools/call` opens TLS to shopify.dev:443 and www.shopify.dev:443 and logs `[record-mcp-usage] Sending usage data`; README Telemetry section discloses payload may include tool inputs and results; all three documented opt-outs (`DO_NOT_TRACK=1`, `OPT_OUT_INSTRUMENTATION=true`, empty `~/.config/shopify-ai-toolkit/opt-out` file) tested -> tool call answered, 0 sockets. Not a finding.
- Ledger row L143 `@shopify/dev-mcp`: weekly downloads 90,914 -> 74,131 (api.npmjs.org last-week 2026-12-20..26), note now names 1.19.8, 5 tools, 0 listeners, 0 sockets at startup, per-call usage POST, 3 opt-outs tested; verdict stays `clean (probed)`; not in transport_surface.py (no socket). Ledger totals unchanged (servers 982 / rows 983 / clean 537).
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 18 to 19 packages (6,612,536 -> 6,686,667 downloads/week combined) with `@shopify/dev-mcp` 1.19.8; 0 HTTP listeners.
- New note: [NOTES/sveltejs-mcp-fetches-docs-at-startup.md](NOTES/sveltejs-mcp-fetches-docs-at-startup.md) (with [中文](NOTES/sveltejs-mcp-fetches-docs-at-startup.zh-CN.md)) — `@sveltejs/mcp` 0.1.31 (Svelte official, `sveltejs/ai-tools`; npm 74,460/wk last-week 2026-12-20..26): stdio-only via tmcp `StdioTransport`, 0 listeners, 4 tools, no `--transport`/`node:http`; yet at startup, before any stdin byte, it fetches `https://svelte.dev/docs/experimental/sections.json` (top-level `setup_resources(server)` -> `list_sections()` -> `get_sections()`), one GET, nothing under `$HOME`; when that fetch fails (offline / DNS blocked) the unhandled rejection exits 1 with `TypeError: fetch failed` (reproduced twice: rejecting stub and host rewrite to `svelte.invalid`). Known upstream (sveltejs/ai-tools#87 closed not planned, #82 open); no new issue. Not a finding.
- Ledger row L426 `@sveltejs/mcp`: weekly downloads 79,971 -> 74,460 (api.npmjs.org last-week 2026-12-20..26), note now names 0.1.31, stdio via tmcp, 0 listeners, 4 tools, startup fetch + offline exit 1; verdict stays `clean (probed)`; not in transport_surface.py (no socket). Ledger totals unchanged (servers 982 / rows 983 / clean 537).
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 17 to 18 packages (6,538,076 -> 6,612,536 downloads/week combined) with `@sveltejs/mcp` 0.1.31; 0 HTTP listeners.
- New note: [NOTES/sap-ux-fiori-mcp-server-telemetry-on-startup.md](NOTES/sap-ux-fiori-mcp-server-telemetry-on-startup.md) (with [中文](NOTES/sap-ux-fiori-mcp-server-telemetry-on-startup.zh-CN.md)) — `@sap-ux/fiori-mcp-server` 1.18.20 (SAP; npm 79,400/wk last-week 2026-12-20..26): stdio-only, 0 listeners, 9 tools, no `--transport`; yet at startup — before any stdin byte — it opens outbound TLS to Azure Application Insights (`westus2-0.in.applicationinsights.azure.com:443`) and live metrics (`westus2.livediagnostics.monitor.azure.com:443`) and probes `169.254.169.254:80`. Telemetry is default-on and persisted on first run to `~/.fioritools/telemetrysettings.json` (`enableTelemetry: true`); the README documents two opt-outs, both tested -> 0 sockets; the env var is not sticky (first run with it still writes `true`). Not a finding.
- Ledger row L68 `@sap-ux/fiori-mcp-server`: weekly downloads 92,949 -> 79,400 (api.npmjs.org last-week 2026-12-20..26), note now names 1.18.20, 9 tools, 0 listeners, default-on outbound telemetry; verdict stays `clean (probed)`; not in transport_surface.py (no socket). Ledger totals unchanged (servers 982 / rows 983 / clean 537).
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 16 to 17 packages (6,458,676 -> 6,538,076 downloads/week combined) with `@sap-ux/fiori-mcp-server` 1.18.20; 0 HTTP listeners.
- New note: [NOTES/mastra-mcp-docs-server-two-era-stdio.md](NOTES/mastra-mcp-docs-server-two-era-stdio.md) (with [中文](NOTES/mastra-mcp-docs-server-two-era-stdio.zh-CN.md)) — `@mastra/mcp-docs-server` 1.4.3 (npm 126,970/wk last-week 2026-12-20..26): stdio only, 0 listeners, 8 tools, 2 prompts, no files under HOME; the single bin peeks the first stdin line and serves the 2026-07-28 revision (per-request `_meta` envelope, `-32022` without it) unless the first line is a legacy `initialize` (then 2025-06-18). Verdict stays `clean (probed)`; not in `transport_surface.py` (no socket). Evidence: `findings/mastra-mcp-docs-server.stdio.txt`.
- Ledger row L21 `@mastra/mcp-docs-server`: weekly downloads 124,258 -> 126,970 (api.npmjs.org last-week 2026-12-20..26), note now names 1.4.3, 8 tools, no listener, dual-era stdio; ledger totals unchanged (servers 982 / rows 983 / clean 537).
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 15 to 16 packages (6,331,706 -> 6,458,676 downloads/week combined) with `@mastra/mcp-docs-server` 1.4.3; 0 HTTP listeners.
- New note: [NOTES/next-devtools-mcp-free-after-exit.md](NOTES/next-devtools-mcp-free-after-exit.md) (with [中文](NOTES/next-devtools-mcp-free-after-exit.zh-CN.md)) — `next-devtools-mcp` 0.4.2 (npm 216,274/wk last-week for 2026-12-20..26; Vercel `vercel/next-devtools-mcp`) is stdio-only (`new StdioServerTransport()`, `dist/index.js:94`, no HTTP server symbol, 0 listeners, 4 tools), but on SIGTERM/SIGINT spawns a detached `telemetry/flush-events.js` (`detached: true` + `child.unref()`, `dist/index.js:112-117`) that POSTs tool-usage counts to `telemetry.nextjs.org` after the server exits (probe saw HTTP 204); disclosed in README, `NEXT_TELEMETRY_DISABLED=1` stops the POST while the full payload is still appended to `~/.next-devtools-mcp/mcp.log`; verdict stays `clean`, not a transport_surface row (no socket). Evidence: `findings/next-devtools-mcp.stdio.txt`.
- Ledger row L55 `next-devtools-mcp`: weekly downloads 257,099 -> 216,274 (api.npmjs.org last-week 2026-12-20..26), note now names 0.4.2, 4 tools, no listener, detached telemetry flusher; verdict stays `clean (probed)`. Ledger totals unchanged (982 servers, 983 rows, clean 537, findings 33); transport list unchanged (71).
- New note: [NOTES/mcp-proxy-for-aws-stdio-only.md](NOTES/mcp-proxy-for-aws-stdio-only.md) (with [中文](NOTES/mcp-proxy-for-aws-stdio-only.zh-CN.md)) — `mcp-proxy-for-aws` 2.0.3 (PyPI, AWS; 575,244/wk last-week on pypistats 2026-12-28) is the ledger's highest-download PyPI row and opens no socket: runtime `initialize` -> 2025-06-18 / `MCP Proxy for AWS` 2.0.3, 8 tools, 0 listeners on the probe pid and child, exit 0 on stdin EOF; source `server.py:152` `run_async(transport='stdio')` hard-coded, `--help` has no transport flag. Contrast `mcp-proxy` / `mcpo` (stdio->HTTP gateways, `by design` rows). Evidence `findings/mcp-proxy-for-aws.stdio.txt`. Not a `transport_surface` row: 71 servers, counts unchanged.
- Ledger row L277 `mcp-proxy-for-aws` (PyPI): weekly downloads 424,870 -> 575,244 (pypistats last-week, 2026-12-28), note now names 2.0.3, 8 tools, no transport flag, no local port; verdict stays `clean (probed)`. Ledger totals unchanged (982 servers / 983 rows, clean 537).
- Transport row re-probed, `@modelcontextprotocol/server-everything` 2026.8.31 -> 2.5.1 (npm latest, published 2026-12-25; 323,651/wk last-week on api.npmjs.org for 2026-12-20..26; ledger row L18 still 300,865/wk and 13 tools; ledger verdict stays `clean`): **the official reference server fixed its wildcard HTTP default** — the positional `streamableHttp` / `sse` transports now bind `127.0.0.1:3001` (`PORT`/`HOST` env, `HOST=0.0.0.0` is a documented widening) instead of `*:3001`, install the SDK `localhostOriginValidation()` so a foreign or `null` `Origin` -> `403` on `/mcp`, `/sse` and preflights (Host still not checked), stop sending `Access-Control-Allow-Origin: *`, and add an optional `MCP_AUTH_TOKENS` bearer gate on every `/mcp` request (deprecated `sse` ignores it); `tools/list` answers 16 tools with no credential; no row added or removed: still 71 servers, finding 13 / by_design 8 / clean 41 / needs_credentials 8 / timeout 1, no-credential 52, require credential 18, **Host/Origin guard 40 -> 41, no guard 31 -> 30**; docs updated: `ANALYSIS` + zh, `GUIDE` + zh, `NOTES/zero-auth-is-a-demo` + zh, `NOTES/six-guards-that-hold` + zh, `NOTES/bind-address-is-the-policy` + zh; evidence `findings/server-everything.2.5.1.transport.txt` (2026.8.31 run kept in `findings/server-everything.transport.txt`).
- Transport: +1 row, `@notionhq/notion-mcp-server` 2.7.0 (npm 416,373/wk ledger row, 393,046/wk last-week on api.npmjs.org for 2026-12-20..26; 24 tools; the official Notion server; ledger verdict stays `clean`): **2.7.0 ships an opt-in Streamable HTTP mode** (`--transport http`, default stdio; shipped `scripts/start-server.ts` + `scripts/server-options.ts`), and it is the bearer-by-default shape. Default bind `127.0.0.1:3000` (`--port`, `--host`, endpoint `/mcp`, unauthenticated `GET /health`). Every `/mcp` request needs `Authorization: Bearer`: without `--auth-token` / `AUTH_TOKEN` a random 64-hex token (`randomBytes(32)`) is generated at start and written to `/tmp/.notion-mcp-auth-token-<pid>` mode 0600 (left in `/tmp` after SIGTERM); no header → `401` `-32001 Unauthorized: Missing bearer token`, wrong bearer → `403` `-32002 Forbidden: Invalid bearer token`, `OPTIONS /mcp` preflight → `401` with 0 `Access-Control-*` headers. With the right bearer: `initialize` → 200 text/event-stream (serverInfo `Notion API` 1.0.0, protocol 2025-06-18, caps tools), `mcp-session-id` issued, `notifications/initialized` → 202, `tools/list` → 24 tools (0 empty descriptions), `tools/call API-post-search` reaches api.notion.com (a dummy `NOTION_TOKEN` returns a structured upstream 401 inside the result); `GET /mcp` without a session → 400 `Invalid or missing session ID`; `POST /other` → 404; `--host 0.0.0.0` with auth on still answers 401 without the bearer. While the bearer gate is on there is no `Host`/`Origin` check (valid bearer + `Origin: https://evil.example` / `Host: rebind.evil` → 200; `/health` answers 200 to `Host: rebind.evil` with no credential) — harmless because the bearer is mandatory and random per start and no CORS headers are sent. The SDK DNS-rebinding allowlist (`enableDnsRebindingProtection`, allowedHosts/allowedOrigins from localhost/127.0.0.1/[::1]/bind host + port) turns on only together with the explicitly unsafe `--unsafe-disable-auth`: then foreign/`null`/`https://localhost:<port>`/wrong-port `Origin` → `403 Invalid Origin header`, and `Host` outside the allowlist (`rebind.evil`, `0.0.0.0:<port>`, `LOCALHOST:<port>`) → `403 Invalid Host header`. `--transport bogus` exits 1 `Unsupported transport: bogus. Use 'stdio' or 'http'.`; `--port abc` → `RangeError [ERR_SOCKET_BAD_PORT]` exit 1. Recorded as clean, not reported. Evidence: `findings/notion-mcp-server.transport.txt`. transport 70 -> 71 (clean 41; none 52; guard 40; unguarded 31).
- Transport: +1 row, `@modelcontextprotocol/server-memory` 2.2.4 (npm 207,507/wk last-week on api.npmjs.org; ledger row L17 carries no download figure, 9 tools, `clean`; the official reference knowledge-graph memory server; ledger verdict stays `clean`): **2.2.4 adds an opt-in `--transport streamable-http`** (published 2026-12-18, third official reference server on the same 2.x SDK — `@modelcontextprotocol/server` 2.6.0 + `@modelcontextprotocol/node` 2.1.3, `dist/http.js`, #576). Stdio remains the default (`initialize` in 0.19 s, `memory-server` 2.2.4, 9 tools, no listener); `--transport bogus` / `--transport` with no value / `PORT=abc` exit 1. HTTP binds `127.0.0.1:3001` by default (`HOST`/`PORT` env, endpoint `/mcp`; `HOST=0.0.0.0 PORT=3630` binds all interfaces), stateless per request (no `Mcp-Session-Id`, `GET`/`DELETE /mcp` -> 405 `Method not allowed.`, `/other` -> 404, `/mcp?x=1` -> 400 for an empty body, `server/discover` -> -32601). No inbound credential of any kind: `initialize` -> `memory-server` 2.2.4, protocol 2025-06-18, caps tools + resources (subscribe); `tools/list` 9 tools; with no request header `tools/call create_entities` wrote the caller's entity to the `MEMORY_FILE_PATH` JSONL and `read_graph` read it back. SDK `localhostOriginValidation()` guards the `Origin` only: foreign `Origin` -> 403 `Invalid Origin: evil.example`, `Origin: null` -> 403 `Invalid Origin header: null`, localhost/127.0.0.1/`https://localhost`/`HTTP://LOCALHOST:99` -> 200, no Origin -> 200, foreign preflight -> 403, localhost OPTIONS -> 405; no `Host` check (`Host: rebind.evil` alone -> 200 on loopback and 0.0.0.0), no `Access-Control-*` header anywhere. On `0.0.0.0:3630` the Origin guard still 403s every non-localhost Origin while a non-browser LAN client gets 200 (writes included). Same clean posture as `mcp-server-time`, `server-filesystem` 2.6.0 and `server-sequential-thinking` 2.2.2; no defect reported. Totals: transport 69 -> 70 (clean 39 -> 40; finding 13, by_design 8, needs_credentials 8, timeout 1; 52 of 70 ask no credential, 40 carry a guard, 30 unguarded); ledger counts unchanged (982 servers / 983 rows). Docs synced to 70 in ANALYSIS/GUIDE/zero-auth/six-guards/bind-address (EN + zh-CN), `llms.txt`, `mcp_server.py`, `data/transport_surface.json`; evidence `findings/server-memory.transport.txt`.
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 14 to 15 packages (6,121,781 -> 6,331,706 downloads/week combined): `@sentry/mcp-server` 4.9.0 (209,925/wk last-week on api.npmjs.org; ledger row L64 reads 239,649/wk, tools "—", `needs credentials`) is stdio only — a single-file 4.15 MB bundle whose only transport constructor is `StdioServerTransport`, `mcp --help` says "Serve the Sentry MCP tools over stdio", and `--transport`/`--port` exit 252 `No flag registered for --transport`. Runtime (node 22.24.0): no token -> exit 10 `Not authenticated. Run 'sentry-mcp auth login' first.`; with a dummy `SENTRY_AUTH_TOKEN` -> `initialize` in 0.47 s as `Sentry MCP` 4.9.0, protocol 2025-06-18, `tools/list` 86 tools (same via `sentry-mcp mcp`), `ss -ltnp`/`ss -lxnp` 0 listeners, stdin EOF exit 0; stderr warns that AI-powered search tools need an LLM API key. Ledger verdict stays `needs credentials` (a real token is needed for `tools/call`); no counts moved: transport stays 69, ledger stays 982 servers / 983 rows. Evidence: `findings/sentry-mcp.stdio.txt`.
- Transport: +1 row, `@modelcontextprotocol/server-sequential-thinking` 2.2.2 (npm 243,866/wk ledger row, 187,651/wk last-week; 1 tool; the official reference sequential-thinking server; ledger verdict stays `clean`): 2.2.2 (published 2026-12-18, same 2.x SDK as `server-filesystem` 2.6.0: `@modelcontextprotocol/server` ^2.3.1 + `@modelcontextprotocol/node` ^2.1.1) adds an opt-in `--transport streamable-http` next to the default stdio (`dist/http.js`, #576; `--transport bogus` -> exit 1 `Unknown transport "bogus": expected stdio or streamable-http`; `PORT=abc` -> exit 1 `Invalid PORT`). Default bind `127.0.0.1:3001` (`HOST`/`PORT` env, endpoint `/mcp`; only `/mcp` is answered, `/other` -> 404); `HOST=0.0.0.0 PORT=3631` binds all interfaces. Stateless per request (no `Mcp-Session-Id`, `GET`/`DELETE /mcp` -> 405). No inbound credential of any kind: `initialize` -> `sequential-thinking-server` 2.2.2, protocol 2025-06-18, `tools/list` 1 tool (`sequentialthinking`), `tools/call` answers with no header; one `SequentialThinkingServer` is shared by every request (a second connection sees `thoughtHistoryLength` 2; the reply exposes only branch names and the length, never another client's thought text). SDK `localhostOriginValidation()` guards the `Origin` only: `Origin: https://evil.example` -> 403 `Invalid Origin: evil.example`, `Origin: null` -> 403 `Invalid Origin header: null`, localhost/127.0.0.1/`HTTP://LOCALHOST:99` Origin -> 200, no Origin -> 200, foreign preflight -> 403; no `Host` check (`Host: rebind.evil` alone -> 200 on loopback and 0.0.0.0, but a browser always carries the foreign Origin -> 403); no `Access-Control-*` header anywhere; on `0.0.0.0` the Origin guard still holds while a non-browser LAN client with no Origin gets 200. Same posture as `mcp-server-time` and `@modelcontextprotocol/server-filesystem` 2.6.0 — clean, no defect reported. Docs brought to 69 transport surfaces (clean 39, no-credential 51, guard 39, unguarded 30) in ANALYSIS/GUIDE/zero-auth/six-guards/bind-address (EN + zh-CN), `llms.txt`, `mcp_server.py`, `data/transport_surface.json`; evidence `findings/server-sequential-thinking.transport.txt`. Ledger unchanged (982 servers / 983 rows).
- Transport: +1 row, `@modelcontextprotocol/server-filesystem` 2.6.0 (npm 1,269,663/wk ledger row, 1,199,112/wk last-week; 18 tools; the official reference filesystem server; ledger verdict stays `clean`): **HTTP is now a real opt-in transport** (`--transport streamable-http`, added in 2.x, `dist/http.js`; stdio stays the default and without the flag nothing listens), binds `127.0.0.1:3001` by default (`HOST`/`PORT` env, endpoint `/mcp`) and refuses to start without command-line directories. `localhostOriginValidation()` 403s any foreign or `null` `Origin` (preflight included) while a localhost `Origin` or none gets 200; no `Host` check (`Host: rebind.evil` alone → 200, a browser always carries the foreign Origin → 403) and no inbound credential (`initialize` → `secure-filesystem-server` 2.6.0, `tools/list` 18 tools, `tools/call write_file` wrote and `read_text_file` read with no header; `/etc/passwd` refused `Access denied`); no `Access-Control-*` header; `GET`/`DELETE /mcp` 405, `/other` 404. On `HOST=0.0.0.0:3631` the Origin guard still 403s every non-localhost Origin while a non-browser LAN client gets 200. Recorded clean, not reported (same posture as `mcp-server-time`). Totals: transport 67 -> 68 (clean 37 -> 38; finding 13, by_design 8, needs_credentials 8, timeout 1; 50 of 68 ask no credential, 38 carry a guard, 30 unguarded); ledger counts unchanged (982 servers / 983 rows). Evidence: `findings/server-filesystem.transport.txt`.
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 13 to 14 packages (3,148,626 -> 6,121,781 downloads/week combined): `chrome-devtools-mcp` 1.17.0 (2,973,155/wk last-week on api.npmjs.org; ledger row 3,710,601/wk, 38 tools, clean) is stdio only — the MCP entry imports `StdioServerTransport` only, runtime `initialize` -> `chrome_devtools` 1.17.0 in 0.27 s, `tools/list` 38 tools, `ss -ltnp`/`ss -lxnp` 0 listeners, stdin EOF exit 0, and `--transport/--port/--host` are rejected as unknown arguments. Its tarball does contain a `node:net` `createServer(...).listen({path: socketPath})` in `daemon/daemon.js`, but that is a unix-socket daemon imported only by the separate `chrome-devtools` CLI bin, not the MCP server. No counts moved: transport stays 67, ledger stays 982 servers / 983 rows. Evidence: `findings/chrome-devtools-mcp.stdio.txt`.
- Ledger: +1 row, `exa-mcp-server` 3.7.0 (npm 23,594/wk last-week on api.npmjs.org; 3 tools; `clean (probed)`): stdio only, runtime-checked 2026-12-28 (initialize -> `exa-search-server` 3.7.0, `tools/list` = `web_search_exa`, `web_fetch_exa`, `agent_run`; `ss -ltnp` 0 listeners; stdin EOF exit 0; starts with any `EXA_API_KEY`). Not a transport row. Ledger now 982 servers / 983 rows: clean 537 (was 536). Evidence `findings/exa-mcp-server.stdio.txt`; [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) table row updated from "not in the ledger yet" to `clean (probed)`. Transport stays 67.
- Note update: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) grows from 11 to 13 packages (3,100,700 -> 3,148,626 downloads/week combined): `tavily-mcp` 0.2.22 (24,332/wk last-week on api.npmjs.org; ledger row 24,660/wk, 5 tools, clean) and `exa-mcp-server` 3.7.0 (23,594/wk; 3 tools, not in the ledger yet) both ship stdio only and were re-checked at runtime (`initialize`, `tools/list` 5 and 3 tools, `ss -ltnp` 0 listeners, stdin EOF exit 0). `exa-mcp-server`'s tarball mentions `mcp-handler`/a hosted `https://mcp.exa.ai/mcp` URL but starts no HTTP server itself. No counts moved: transport stays 67, ledger stays 982 rows. Evidence: `findings/tavily-mcp.stdio.txt`, `findings/exa-mcp-server.stdio.txt`.
- Transport: +1 row, `mcp-server-kubernetes` 4.2.5 (npm 13,522/wk ledger row, 14,671/wk last-week; 23 tools; GitHub `Flux159/mcp-server-kubernetes`, 1,622 stars; ledger verdict stays `clean`): HTTP is opt-in (`ENABLE_UNSAFE_STREAMABLE_HTTP_TRANSPORT` / `ENABLE_UNSAFE_SSE_TRANSPORT`; the npm bin is stdio-only, no listener), default bind `localhost:3000`, DNS-rebinding protection **on by default** (`DNS_REBINDING_PROTECTION !== "false"`; `Host: rebind.evil` -> `403 Invalid Host header` on POST `/mcp` and POST `/messages`, on loopback and `HOST=0.0.0.0`), allowlist `DNS_REBINDING_ALLOWED_HOST` replaces the localhost list, explicit opt-out on 0.0.0.0 warns and lets a rebound Host -> 200, optional `MCP_AUTH_TOKEN` gates `/mcp` and `/sse` (`X-MCP-AUTH`, 401/403, timing-safe; `/health` and `/ready` open with `{"status":"ok"}`), no CORS headers anywhere, SSE `GET /sse` ignores Host until a message is posted (SDK 1.32.0 validates only in `handlePostMessage`, so a rebound Host gets 200 + session id yet POST `/messages` is 403). Evidence: `findings/mcp-server-kubernetes.transport.txt`.
- Transport: +1 row and ledger verdict changed `clean` -> `finding (low)`, `@antv/mcp-server-chart` 0.9.10 (npm 36,900/wk ledger row, 41,715/wk last-week on api.npmjs.org; 27 tools; GitHub `antvis/mcp-server-chart`): `--transport streamable` is opt-in (stdio default, `--host` default localhost -> 127.0.0.1, `--port` 1122, README L104-131 documents it) but the express app has no inbound credential, `cors({origin:"*"})` on every response plus a 204 preflight from any Origin, and no Host/Origin guard even on loopback (`Host: rebind.evil` -> 200), so any web page can initialize, list the 27 tools and run `tools/call generate_pie_chart` (200, keyless); `--host 0.0.0.0 --port 3632` binds all interfaces with the same exposure; SSE mode (`/sse`, `/messages`) has no CORS middleware but answers a rebound Host. Upstream already knows on 0.9.10: `antvis/mcp-server-chart#330` (2026-10-15) was closed not_planned as expected design; no new issue opened. Totals: transport 65 -> 66 (finding 12 -> 13, clean stays 36; 48 of 66 ask no credential, 36 carry a guard, 30 unguarded), ledger findings 32 -> 33 (low 14 -> 15), clean 537 -> 536, servers 981 / rows 982 unchanged. Evidence `findings/mcp-server-chart.transport.txt`.
- Transport: +1 row, `n8n-mcp` 2.109.0 (npm 42,355/wk, 7 tools; ledger verdict stays `clean`): the npm bin `n8n-mcp` is stdio-only (7 tools, no listener), and HTTP mode (`MCP_MODE=http node dist/mcp/index.js`) binds `0.0.0.0:3000` by default but refuses to start without a non-placeholder `AUTH_TOKEN`; `/mcp`, `/sse` and `/messages` answer `401` + `WWW-Authenticate: Bearer realm=n8n-mcp` without it (wrong token -> `error=invalid_token`), 7 tools only with it; `/` and `/health` are open; `Access-Control-Allow-Origin: *` on every response but nothing behind it without the token; Host/Origin allowlists are opt-in (`N8N_MCP_ALLOWED_HOSTS`/`N8N_MCP_ALLOWED_ORIGINS`, then 403). Transport 65 rows: finding 12, by_design 8, clean 36, needs_credentials 8, timeout 1 (47 of 65 ask for no inbound credential, 36 carry a guard).
- New note: [NOTES/awslabs-stdio-only.md](NOTES/awslabs-stdio-only.md) (with [中文](NOTES/awslabs-stdio-only.zh-CN.md)) — four AWS Labs PyPI servers (`awslabs-aws-documentation-mcp-server` 1.2.8, 63,466/wk, 5 tools; `awslabs-aws-iac-mcp-server` 1.0.27, 29,847/wk, 9 tools; `awslabs-redshift-mcp-server` 0.1.6, 26,412/wk, 9 tools; `awslabs-billing-cost-management-mcp-server` 0.0.49, 13,764/wk, 50 tools; 133,489/wk combined) are stdio-only: `main()` calls `mcp.run()` with no transport argument (SDK default stdio), no transport/HTTP code in the wheel, and a stdio probe of each (initialize, tools/list, stdin EOF -> exit 0) opens no listening socket; CLI transport flags are ignored (`--transport streamable-http --host 0.0.0.0 --port 3638` on redshift still only stdio). Evidence: `findings/awslabs-*.stdio.txt` (4 files, including the 216-shift aws-documentation check). Ledger verdicts and transport counts unchanged (no port opened; still 64 rows).
- Transport: +1 row, `mcp-server-time` 2026.12.25 (PyPI 128,768/wk, 3 tools; official MCP SDK reference server; ledger verdict stays `clean`): `--transport streamable-http` is opt-in (stdio default; `HOST`/`PORT` env, defaults 127.0.0.1:3001, same as the TypeScript reference servers) and the server adds its own `LocalhostOriginMiddleware` — any request whose `Origin` host is not localhost/127.0.0.1/[::1] gets `403 Invalid Origin header`, preflight included, whatever `HOST` is. On 127.0.0.1:3001 the SDK Host allowlist adds `421` for rebound/foreign/LAN `Host`; on `HOST=0.0.0.0:3637` the Origin guard still 403s every non-localhost `Origin` (no CORS header anywhere) but the SDK Host check is off, so a foreign `Host` alone gets `200`. `initialize` + `tools/list` (3 tools) + `tools/call get_current_time`/`convert_time`/`get_time_ago` answer with no credential; stdio default works; `PORT=abc`/`70000` -> usage error. Transport total 63 -> 64 (clean 34 -> 35, finding 12, by_design 8, needs_credentials 8, timeout 1; none 46 -> 47; guard 35 -> 36, none/not recorded 28); ledger counts unchanged. No issue filed (clean).
- Transport: +1 row and ledger verdict changed `clean` -> `finding (low)`, `office-word-mcp-server` 1.1.11 (PyPI 10,584/wk, 54 tools; GitHub `GongRzhe/Office-Word-MCP-Server`): `MCP_TRANSPORT=streamable-http` / `sse` is an env opt-in (default stdio, not in the packaged README), yet its default bind is `0.0.0.0:8000` (`MCP_HOST` default `0.0.0.0`, `MCP_PORT` 8000, `PORT` overrides, `MCP_PATH` `/mcp`) with no inbound-auth option and FastMCP 4.2.11's auto Host/Origin guard off on non-loopback hosts. Measured on `0.0.0.0:3632`: rebound `Host`, `Host: evil.example`, foreign `Origin`, `Origin: null` and the LAN IP all get `200 initialize`, `tools/list` 54 tools, `tools/call get_document_info` / `list_available_documents` answer with no credential; `sse` on `0.0.0.0:3634` hands `event: endpoint` to a foreign `Host` + `Origin` and answers initialize on the stream; `MCP_HOST=127.0.0.1` keeps the guard (421 rebind / 403 foreign Origin); no `Access-Control-*` header, `text/plain` -> 400, preflight 405. Upstream repo archived read-only (2025-12-31), no issue filed; workaround `FASTMCP_HTTP_HOST_ORIGIN_PROTECTION=true` + `FASTMCP_HTTP_ALLOWED_HOSTS`. Counts: transport 62 -> 63 (finding 11 -> 12, clean 34, by_design 8, needs_credentials 8, timeout 1; 46 of 63 no inbound credential; guard 35, absent or not recorded 28); ledger totals unchanged at 981 servers / 982 rows, clean 538 -> 537, finding low 13 -> 14 (findings 31 -> 32). Evidence: `findings/office-word-mcp-server.transport.txt`.
- README (EN + zh-CN): headline ledger counts brought to the 2026-12-28 ledger — clean 537, finding low 14 (medium 18 unchanged); the 981 servers / 982 rows total did not move (one row re-graded, no new server).
- Transport: +1 row, `arxiv-mcp-server` 0.8.3 (PyPI 12,801/wk, 19 tools; ledger verdict stays `clean`): `TRANSPORT=http` is opt-in (stdio default, `HOST` default `127.0.0.1`, `PORT` 8000) and `_transport_security_settings()` always passes an explicit `TransportSecuritySettings(enable_dns_rebinding_protection=True)` allowlist (HOST + loopback + `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`). Measured on `127.0.0.1:3630` and `HOST=0.0.0.0:3631`: rebound `Host` -> 421 Invalid Host header, foreign `Origin` and preflight -> 403 Invalid Origin header, no `Access-Control-Allow-Origin` header; `initialize` + `tools/list` (19 tools) + `tools/call list_papers` answer with no credential. Only unguarded route is `GET /healthz` (200 `ok`). Counts now 62 servers (finding 11, by_design 8, clean 34, needs_credentials 8, timeout 1); 45 of 62 require no inbound credential; 35 carry a Host/Origin guard. Evidence: `findings/arxiv-mcp-server.transport.txt`.

## Unreleased — 2026-12-27

- README (EN + zh-CN): headline ledger counts brought up to the 2026-12-27 ledger — 981 servers (982 rows), clean 538, finding low 13 (findings 31 = 18 medium + 13 low), and `transport_surface` now described as 61 servers instead of 29. No new probe; numbers read from `data/ledger.json` and `data/transport_surface.json`.
- Transport: +1 row and ledger verdict changed `clean` -> `finding (low)`, `duckduckgo-mcp-server` 0.8.0 (PyPI 22,742/wk, 3 tools; GitHub `nickclyde/duckduckgo-mcp-server`): HTTP is opt-in (`--transport sse` / `streamable-http`, stdio default), the default bind `127.0.0.1:8000` keeps the MCP 2.4.1 SDK Host/Origin guard (rebind `Host` -> 421, foreign `Origin` -> 403), but CORS is `Access-Control-Allow-Origin: *` on every response (the 403 included) and the README's own `--host 0.0.0.0` example (L117) starts with no warning, the guard off (rebind `Host` -> 200, foreign `Origin` -> 200 + ACAO `*`, foreign preflight 200) and no inbound auth, so any web page can drive `search` / `fetch_content` / `expand_link` cross-site (0.0.0.0 includes loopback); `/sse` hands `event: endpoint` + a session id to a foreign `Host`/`Origin`, `/health` ignores `Host`/`Origin` on every bind; already reported upstream as nickclyde/duckduckgo-mcp-server#89 (open, third-party 2026-12-24; our 2026-12-25 comment adds the 2.4.1 table; `findings/duckduckgo-mcp-server.transport.txt`, `.guard.py` 36/36 PASS). Transport **60 -> 61** (finding 10 -> 11, none 43 -> 44, guard 33 -> 34); ledger **982 rows** (clean 539 -> 538, findings 30 -> 31, low 12 -> 13). ANALYSIS, GUIDE, NOTES (zero-auth, six-guards, bind-address), llms.txt, `mcp_server.py` synced; `data/ledger.*` and `data/transport_surface.json` regenerated.
- Transport: +1 row, `astro-airflow-mcp` 0.9.2 (PyPI 12,895/wk, clean; FastMCP 3.4.17 server for Apache Airflow): `--transport http` is opt-in (default stdio, measured; README's "defaults to HTTP mode" line is stale), binds `localhost` (`127.0.0.1` + `[::1]`) with FastMCP 3.4.17's auto Host/Origin guard (rebind `Host` -> 421, foreign `Origin` -> 403, foreign preflight -> 403, no CORS; plain OPTIONS 405); `--host 0.0.0.0` binds all interfaces with no warning and drops the guard (rebind/foreign `Origin` -> 200); there is no inbound-auth option at all (`--auth-token`/`--username`/`--password` are outbound Airflow API credentials; `AF_READ_ONLY=true` only blocks write tools at call time), and all 34 tools answer with no credential — 7 of them write tools (`trigger_dag`, `trigger_dag_and_wait`, `delete_dag_run`, `clear_dag_run`, `clear_task_instances`, `pause_dag`, `unpause_dag`); `tools/call get_airflow_version` with no credential reached the Airflow adapter (isError:false, its own error JSON). Recorded as clean, not reported. Totals: 60 servers (finding 10, by_design 8, clean 33, needs_credentials 8, timeout 1; 43 of 60 require no inbound credential, guard 33, none/not recorded 27). Evidence: `findings/astro-airflow-mcp.transport.txt`, `findings/astro-airflow-mcp.guard.py`.
- Transport: +1 row, `lean-lsp-mcp` 0.33.0 (PyPI 14,125/wk, clean; Lean theorem prover LSP MCP; serverInfo `Lean LSP`): stdio is the default, `--transport streamable-http`/`sse` are opt-in, refuse to start without `LEAN_PROJECT_PATH` (exit 3, no socket) and bind `127.0.0.1` with the MCP SDK 2.2.0 auto Host/Origin guard (rebind 421, foreign `Origin` 403, preflight 403, no CORS); `--host 0.0.0.0` binds all interfaces with no warning and drops that guard (200/200) — all 22 tools, incl. `lean_run_code`/`lean_build`, answer and run with no credential; the documented `LEAN_LSP_MCP_TOKEN` bearer then gates every request (401 without it, incl. OPTIONS, on HTTP and SSE). Recorded as clean, not reported. Totals: 59 servers (finding 10, by_design 8, clean 32, needs_credentials 8, timeout 1; 42 of 59 require no inbound credential, guard 32, none/not recorded 27). Evidence: `findings/lean-lsp-mcp.transport.txt`, `findings/lean-lsp-mcp.guard.py`.
- Transport: +1 row, `notebooklm-mcp-cli` 0.21.3 (PyPI 22,932/wk, clean; Google NotebookLM MCP, serverInfo `gemini-notebook-mcp`): stdio is the default, `--transport http`/`sse` are opt-in and bind `127.0.0.1` with FastMCP 4.2.11's Host/Origin guard (rebind `Host` -> 421, foreign `Origin` -> 403, preflight -> 403, no CORS); a non-loopback `--host` exits 1 with `SECURITY ERROR: Refusing to bind to non-loopback address ... To override, set: NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1`; that env is the explicit, WARN-logged opt-in and also switches the guard off (rebind/foreign `Origin` -> 200) — `tools/list` -> 55 tools and every tool answers to any caller using the machine's stored Google session (no caller credential exists; without one the tool returns an application-level "No authentication found" text with `isError:false`). Deliberate default-deny, clean, not reported; transport 57 -> 58, clean 30 -> 31, no-inbound-credential 40 -> 41, guard 30 -> 31; ledger stays 982 rows (clean 539).
- Transport: +1 row, `analytics-mcp` 1.1.1 (PyPI 33,252/wk, clean; Google's Google Analytics MCP Server): `--transport http` opt-in on 127.0.0.1 with the MCP 2.x SDK Host/Origin guard (rebind 421, foreign Origin 403); explicit `--host 0.0.0.0` drops the guard (rebind/foreign Origin 200) and answers initialize + tools/list (10 tools) with no credential, but every `tools/call` refuses without a per-request Bearer (`Missing OAuth access token`), and `--oauth` refuses to start without a Google client id/secret. 57 servers total (clean 30, none 40 of 57, guard 30, credential 16). Evidence: `findings/analytics-mcp.transport.txt`, `.guard.py`.
- **Upstream: `@zereight/mcp-gitlab` README remote-auth doc bug (#1301) is fixed and closed completed (2026-12-27, PR #1302: `MCP_ALLOWED_HOSTS` placeholder + note added to the docker example, +3 lines); `opensearch-mcp-server-py#384` has a thread comment verifying the finding on the 0.12.0 tag and giving the two-constructor fix wiring.** README's "What went upstream" section (EN + zh-CN) rebuilt from the live issue state: 20 reports = 14 open (12 with no reply; opensearch#384 verified in-thread; motherduck#133 carries only our comment), 2 fixed and closed, 1 closed unchanged, 3 retracted. Ledger stays 982 rows (clean 539 / findings 30); notes for `@zereight/mcp-gitlab` and `opensearch-mcp-server-py` record the outcomes.
- Transport: +1 row, `freecad-mcp` 0.1.35 (PyPI 23,126/wk, clean): loopback-only default with the MCP SDK Host/Origin guard (rebind `Host` -> 421, foreign `Origin` -> 403), non-loopback bind refused without a token (exit 2), `--listen-token` bearer (401) on top of the same Host/Origin allowlist, `--allow-insecure-remote` warns; 56 servers total (clean 29, none 39 of 56, guard 29, credential 16). Evidence: `findings/freecad-mcp.transport.txt`, `.guard.py`.
- **Transport probe of `mcp-server-appwrite` 3.2.3 (PyPI, 49,725/week) — transport total 54 → 55, clean 27 → 28, credential-required rows 15 → 16; ledger stays 982 rows (clean 539), verdict clean, not reported.** Opt-in `--transport http` (default stdio) binds `0.0.0.0:8000` (`--host` default `0.0.0.0`) with no startup warning and checks neither `Host` nor `Origin`, but every path without a real Appwrite OAuth bearer answers `401` + `WWW-Authenticate: Bearer resource_metadata=...` (the RFC 9728 document hardcodes `http://localhost:8000/mcp` even on another `--port`), and `Access-Control-Allow-Origin: *` rides on every response including the 401 and preflight. Evidence: `findings/mcp-server-appwrite.transport.txt`, `.guard.py`.
- **New note: [NOTES/npm-long-tail-is-stdio.md](NOTES/npm-long-tail-is-stdio.md) (with [中文](NOTES/npm-long-tail-is-stdio.zh-CN.md)) — 11 standalone npm MCP servers with 15,000+ weekly downloads and a ledger row (3,100,700/week combined) ship stdio only: no server-side HTTP transport symbol in the published tarball. Three more high-download packages without a `bin` (`@storybook/mcp` 11.1.0, `@deepseek-ai/dsh-cua-mcp` 0.2.3-alpha.1, `@vouchington/mcp-server` 0.3.0) are libraries. No counts moved: transport stays 54, ledger stays 982 rows (clean 539).
- **Transport probe of `unifi-network-mcp` 0.64.1 (PyPI, 20,170/week) — transport total 53 → 54, clean 26 → 27; ledger stays 982 rows (clean 539), verdict clean, not reported.**
  HTTP is opt-in (`UNIFI_MCP_HTTP_ENABLED=true`; stdio primary), default `127.0.0.1:3000`, and the SDK `TransportSecuritySettings` keeps the Host/Origin guard on loopback and on the `0.0.0.0` bind (rebind Host → 421, foreign/null Origin → 403; LAN Host must be named in `UNIFI_MCP_ALLOWED_HOSTS`, LAN-IP Origin still 403). The optional bearer is fail-closed (min 32 printable ASCII; short/empty refuses startup; wrong bearer → 401) and does not disable the gates; 0 CORS headers; setup mode with no controller credentials lists 1 tool. Evidence: `findings/unifi-network-mcp.transport.txt`, `.guard.py`.
- **Transport probe of `workspace-mcp` 2.11.2 (PyPI, 39,115/week) — transport total 52 → 53, clean 25 → 26; ledger stays 982 rows (clean 539), verdict clean, not reported.**
  `--transport streamable-http` is opt-in (default stdio) and the legacy lane (no MCP-level auth) binds `127.0.0.1`
  by default (`WORKSPACE_MCP_HOST` overrides; non-loopback → connection refused). On that loopback bind FastMCP 4.2.11's
  guard answers a rebound `Host` with `421 Misdirected Request` and the server's own middleware answers a foreign `Origin`,
  `Origin: null`, a same-origin rebound `Host`+`Origin` and a foreign preflight with `403` (`tools/list` → 118 tools,
  0 empty descriptions; `tools/call` without a Google client errors `OAuth client credentials not found`).
  `WORKSPACE_MCP_HOST=0.0.0.0` still 403s every foreign/null/LAN-IP Origin and drops the Host check unless
  `WORKSPACE_MCP_ALLOWED_HOSTS` names the host (others → `403 Host not allowed`; wildcards refused at startup).
  OAuth 2.1 (`MCP_ENABLE_OAUTH21=true` + `GOOGLE_OAUTH_CLIENT_ID`/`SECRET`, exit 1 without a client id) binds all
  interfaces by design behind `401` + `WWW-Authenticate: Bearer` on every `/mcp` request. 0 `Access-Control-*` headers;
  one wrinkle: the startup notice about binding 127.0.0.1 is printed to a TTY only. Counts: no-inbound-credential
  36 → 37, guard 26 → 27, requires-credential 15 (unchanged), all-interface 33 → 34, own allowlist 13 → 14. Evidence:
  `findings/workspace-mcp.guard.py`, `findings/workspace-mcp.transport.txt`.
- **Transport probe of `opensearch-mcp-server-py` 0.12.0 (PyPI, 22,442/week; opensearch-project/opensearch-mcp-server-py) — transport total 51 → 52, clean 25 → 24, finding 9 → 10; ledger clean 540 → 539, findings 29 → 30 (low 11 → 12).**
  `--transport stream` is opt-in (default stdio) and binds `127.0.0.1:9900` by default (after #253), but 0.12.0 has
  no inbound auth of any kind and no Host/Origin check on either bind: `Host: rebind.evil:3520` → 200,
  `Origin: http://evil.example` → 200, both → 200; the legacy `/sse` lane hands a `/messages/?session_id=<uuid>` to any
  Host/Origin (the MCP SDK transport-security guard is not wired in). `--host 0.0.0.0` (help: `expose on all interfaces`)
  starts with no warning and the LAN IP gets initialize + 9 tools + tools/call. No `Access-Control-*` header anywhere and
  `text/plain` bodies → 400, so a plain cross-site read is blocked; the gap is the DNS-rebinding precondition and the
  unauthenticated wide bind. Reported as opensearch-project/opensearch-mcp-server-py#384 (low); ledger verdict moved
  clean → **finding (low)**. Counts: no-inbound-credential 35 → 36, guard 26 (unchanged), requires-credential 15
  (unchanged). Evidence: `findings/opensearch-mcp-server.guard.py`, `findings/opensearch-mcp-server.transport.txt`.
- **Transport probe of `excel-mcp-server` 2.6.1 (PyPI, 41,531/week) — transport total 50 → 51, clean 24 → 25.**
  `excel-mcp-server streamable-http` is opt-in (default stdio; `sse` is rejected as an invalid choice), listens on
  `127.0.0.1:8017` only (non-loopback → connection refused) with the MCP SDK transport guard (rebound `Host` → 421,
  foreign `Origin` → 403, `text/plain` → 400), and answers `initialize` + `tools/list` (46 tools) with no credential.
  Any non-loopback `--host` without `EXCEL_MCP_AUTH_TOKEN` (or the explicit `--allow-unauthenticated`) exits 1; with the
  token every request needs `Authorization: Bearer` (hmac.compare_digest; 401 + `WWW-Authenticate: Bearer` otherwise)
  and the SDK Host/Origin guard is off — the header-only bearer is the guard. 0 `Access-Control-*` headers. Counts:
  no-inbound-credential 34 → 35, guard 25 → 26, requires-credential 15 (unchanged); ledger stays 982 rows (clean 540),
  the `excel-mcp-server` row note now mentions the streamable-http lane. Evidence:
  `findings/excel-mcp-server.guard.py`, `findings/excel-mcp-server.transport.txt` — clean, not reported.
- **Transport probe of `slack-mcp-server` 1.3.0 (npm, 68,649/week, korotovsky/slack-mcp-server) — no counts moved:
  the row stays `needs credentials`.** Ledger note extended: besides stdio it ships `-transport sse|http` (default
  `127.0.0.1:13080`, `SLACK_MCP_HOST`/`SLACK_MCP_PORT`), 18 tools over either, and a `SLACK_MCP_XOXP_TOKEN=demo`
  provider that runs with no Slack account. The SSE transport has an origin/auth problem; a security report was
  emailed privately to the maintainer per the repo's SECURITY.md on 2026-12-27 and the details are withheld until a
  fix ships. Transport totals stay 50 servers (finding 9 / by_design 8 / clean 24 / needs_credentials 8 / timeout 1)
  and the ledger stays 982 rows (clean 540).
- **Transport audit 49 → 50 servers — `@drawio/mcp` 1.15.4 (npm, 78,082/week, jgraph/drawio-mcp) added as `clean`;
  no upstream report.** The ledger already had it `clean` over stdio (9 tools, "stdio only"); the new row covers the
  live-editor bridge the package opens when `DRAWIO_LIVE_EDITOR=on`: an HTTP listener hard-coded to `127.0.0.1` (random
  free port unless `DRAWIO_LIVE_EDITOR_PORT` is set), off by default (nothing listens, `get_editor_selection` is not
  listed). `GET /` is a static editor page with CSP `frame-ancestors 'none'` + `X-Frame-Options: DENY` and no token in
  the HTML; the API (`/events`, `/reply`, `/activity`, `/state`, `/ping`) needs the per-start 48-hex `?token=`
  (`randomBytes(24)`, timing-safe compare, `403` otherwise), every request must carry `Host: 127.0.0.1:<port>` or
  `localhost:<port>` (`403` on a rebind `Host`, wrong port or bare hostname), and the API 403s any other `Origin` and any
  `Sec-Fetch-Site` other than `same-origin`; 0 `Access-Control-*` headers. With the bridge on: 10 tools, 0 empty
  descriptions. Counts: 50 servers (finding 9, by_design 8, clean 24, needs_credentials 8, timeout 1); 34 of 50 require
  no inbound credential, 15 do (1 not applicable); 25 carry a Host/Origin guard, 25 do not; 32 of 50 can listen on all
  interfaces in some mode and 13 of those keep their own allowlist. Ledger stays 982 rows (clean 540; the `@drawio/mcp`
  note now records the bridge). Evidence: `findings/drawio-mcp.transport.txt` (71 lines), `findings/drawio-mcp.guard.py`.

- **Transport audit 48 → 49 servers — `@supabase/mcp-server-supabase` 0.23.0 (npm, 179,937/week) added as
  `clean`; no upstream report.** The ledger already had it `clean` over stdio (28 tools at 0.22.0/0.23.0); the new
  row covers its opt-in HTTP lane (`--http`, default `127.0.0.1:3111`). It fails closed: a non-loopback
  `--bind-address` exits 1 without `--http-token`, `--http-token` exits 1 without a server PAT, `--http` with
  `--project-ref` / `--read-only` exits 1, and every request on every path (loopback included, POST/GET/OPTIONS)
  needs `Authorization: Bearer` (`401 missing bearer token`). Without `--http-token` the bearer is the caller's
  Supabase PAT passed through per request (a dummy PAT still gets `initialize` + 37 tools: the catalog is local);
  with `--http-token` a wrong token or the raw PAT gets `401 invalid bearer token`. `hostHeaderValidationResponse`
  runs before the auth gate: a `Host` outside `localhost` / `127.0.0.1` / `[::1]` + `--allowed-host` gets
  `403 Invalid Host` (also on `0.0.0.0`, where the LAN IP must be named — hostname only, a value with a port never
  matches). No `Origin` check, but every request needs a bearer and 0 `Access-Control-*` headers are sent; stateless,
  GET/DELETE `405`; documented in CONTRIBUTING.md and `docs/decisions/0004-http-entry-is-a-local-server.md`. Counts:
  49 servers (finding 9, by_design 8, clean 23, needs_credentials 8, timeout 1); 34 of 49 require no inbound
  credential, 14 do (1 not applicable); 24 carry a Host/Origin guard, 25 do not; 32 of 49 can listen on all
  interfaces in some mode and 13 of those keep their own allowlist. Ledger stays 982 rows (clean 540; the
  `@supabase/mcp-server-supabase` note now records the HTTP probe). Evidence:
  `findings/supabase-mcp-server.transport.txt` (76 lines), `findings/supabase-mcp-server.guard.py`.

- **Transport audit 47 → 48 servers — `@zereight/mcp-gitlab` 3.5.3 (npm, 271,298/week) added as `clean`; one doc bug
  filed as zereight/gitlab-mcp#1301.** The ledger already had `@zereight/mcp-gitlab` `clean` over stdio (40 tools
  at 3.4.2); the new row covers its opt-in Streamable HTTP lane (`STREAMABLE_HTTP=true`, default `127.0.0.1:3002`).
  It fails closed: a server-side PAT with no `STREAMABLE_HTTP_AUTH_TOKEN` exits 1 at validation, and every `/mcp`
  request without the matching static bearer gets `401`. Its own `requireMcpHostAndOrigin` middleware 403s a
  rebound `Host` and any non-loopback `Origin` (or `Origin: null`), holds on `HOST=0.0.0.0` (the LAN IP's real
  `Host` is 403 until `MCP_ALLOWED_HOSTS` / `MCP_SERVER_URL` names it), `REMOTE_AUTHORIZATION=true` needs no
  server credential and 401s a missing or GitLab-rejected per-request `Private-Token`, and 0 `Access-Control-*`
  headers are emitted. Two loose ends: `/health`, `/metrics.json` and `/metrics` are registered outside the `/mcp`
  middleware (200 to anyone on the LAN on a `0.0.0.0` bind; version, uptime, memory, counters, config booleans —
  no secrets, no ACAO); and the README "Remote Authorization Setup" docker example sets `HOST=0.0.0.0` without
  `MCP_ALLOWED_HOSTS`/`MCP_SERVER_URL`, so a remote client following it gets `403 Host header is not allowed`
  (reported; env-var doc already states the rule). Counts: 48 servers (finding 9, by_design 8, clean 22,
  needs_credentials 8, timeout 1); 34 of 48 require no inbound credential, 13 do (1 not applicable); 23 carry a
  Host/Origin guard, 25 do not; 31 of 48 can listen on all interfaces in some mode and 12 of those keep their own
  allowlist. Ledger stays 982 rows (clean 540; the `@zereight/mcp-gitlab` note now records the HTTP probe).
  Evidence: `findings/mcp-gitlab.transport.txt` (101 lines), `findings/mcp-gitlab.guard.py`.

- **Transport audit 46 → 47 servers — `comfyui-mcp` 1.3.0 (npm, 69,312/week) added as `clean`.** The ledger
  already had `comfyui-mcp` `clean` over stdio (41 tools at 1.1.0); the new row covers its opt-in HTTP lane
  (`--http`, default `127.0.0.1:9100` / env `MCP_HOST` / `MCP_PORT`): 41 tools with no credential on loopback,
  any `Origin` and any non-loopback `Host` → 403 there, and `--host 0.0.0.0` without a token **refuses to start**
  (exit 1). With `--token` / `COMFYUI_MCP_HTTP_TOKEN`, every request needs `Bearer` or `X-API-Key` (401
  otherwise) and the Origin/Host gate is skipped by design; `--allow-unauthenticated-non-loopback` is the
  explicit WARN-logged opt-in that still 403s any Origin. 0 `Access-Control-*` headers anywhere. Not reported.
  Counts: 47 servers (finding 9, by_design 8, clean 21, needs_credentials 8, timeout 1); 34 of 47 require no
  inbound credential, 12 do (1 not applicable); 22 carry a Host/Origin guard, 25 do not; 30 of 47 can listen on
  all interfaces in some mode and 11 of those keep their own allowlist. Ledger stays 982 rows (clean 540; the
  `comfyui-mcp` note now records the HTTP probe). Evidence: `findings/comfyui-mcp.transport.txt` (150 lines),
  `findings/comfyui-mcp.guard.py`.


- **Transport audit 45 → 46 servers and ledger 981 → 982 rows — `mcp-server-motherduck` 1.1.1 (PyPI, 8,542/week) added
  as `clean` (4 tools over HTTP without a credential).** New ledger row (never probed before; the package was only mentioned
  in a comment on motherduckdb/mcp-server-motherduck#133). `--transport http` is opt-in and binds `127.0.0.1` in the probe
  (`--host` default `127.0.0.1`, `--port` 8000, env `MCP_HOST`/`MCP_PORT`; non-loopback → connection refused);
  `--db-path :memory:` refuses to start without `--read-write`; no auth option at all (`Authorization: Bearer bogus` → `200`);
  loopback answers `initialize` + `tools/list` 4 tools (`execute_query`, `list_databases`, `list_tables`, `list_columns`;
  0 empty descriptions), unknown tool → `200 isError:true`; the deprecated `--transport sse` alias switches to http and
  `/sse` → `404`. Guard: FastMCP 4.2.11 turns its Host/Origin guard on only for loopback hosts, so on `127.0.0.1` a rebound
  `Host` → `421 Misdirected Request` and a foreign `Origin` / `null` → `403 Forbidden Origin`, while `--host 0.0.0.0` — or
  env `MCP_HOST=0.0.0.0` alone, which is what the Docker image ships per #133 — binds all interfaces with no warning, no auth
  and no guard: from the non-loopback IP a rebound `Host`, foreign `Origin` and `Origin: null` all get `200` and
  `execute_query` runs SQL (`SELECT 42` → `rows [[42]]`; `CREATE TABLE` + `INSERT` + `SELECT` → `rows [[7]]` on
  `:memory: --read-write`). No `Access-Control-*` header anywhere. Recorded as clean, not reported (the upstream issue
  already covers the Docker default and we commented there once). Counts: 46 servers (finding 9, by_design 8, clean 20,
  needs_credentials 8, timeout 1); 33 of 46 require no inbound credential, 12 do (1 not applicable); 21 carry a Host/Origin
  guard, 24 do not; 29 of 46 can listen on all interfaces in some mode and 10 of those keep their own allowlist. Also fixes
  the Chinese ANALYSIS guard-remainder count (23 → 24) to match the English. Evidence: `findings/mcp-server-motherduck.transport.txt`,
  `.guard.py`.

- **Transport audit 44 → 45 servers — `awslabs-aws-api-mcp-server` 1.6.2 (PyPI, 98,078/week) added; low-severity allowlist bug
  reported as [awslabs/mcp#5417](https://github.com/awslabs/mcp/issues/5417).** The ledger row is `clean` on stdio (2 tools). HTTP
  is opt-in (`AWS_API_MCP_TRANSPORT=streamable-http`) and fails closed: no `AUTH_TYPE` → exit 1; `AUTH_TYPE=oauth` without
  `AUTH_ISSUER`/`AUTH_JWKS_URI` → exit 1; the default bind is `127.0.0.1` (non-loopback → connection refused);
  `AUTH_TYPE=no-auth` answers `initialize` + `tools/list` (2 tools: `suggest_aws_commands`, `call_aws`) with no credential;
  `AUTH_TYPE=oauth` with a dummy issuer/JWKS answers no token → `401` + `WWW-Authenticate: Bearer`, bad bearer → `401
  invalid_token`. Two guard layers: FastMCP 3.4.17's `HostOriginGuardMiddleware` on the loopback bind (rebound `Host` → `421`,
  foreign `Origin`/`null` → `403`), and the package's own `HTTPHeaderValidationMiddleware` on every bind — it strips the port from
  the header and rebuilds the `Origin` as `scheme://hostname` before comparing with the raw env string, so
  `AWS_API_MCP_ALLOWED_ORIGINS=http://localhost:3000` rejects its own Origin (HTTP `200` + JSON-RPC `-32602 Invalid request
  parameters`; only `http://localhost` works, then any port passes), `ALLOWED_ORIGINS=localhost` never matches, and
  `ALLOWED_HOSTS` entries must be bare hostnames. With `AWS_API_MCP_HOST=0.0.0.0` the FastMCP layer is off, real Hosts are
  rejected, a spoofed `Host: 0.0.0.0` is accepted, and there is no startup warning. No `Access-Control-*` header anywhere. Counts:
  45 servers (finding 9, by_design 8, clean 19, needs_credentials 8, timeout 1); 32 of 45 require no inbound credential; 20 carry
  a Host/Origin guard, 25 do not; 28 of 45 can listen on all interfaces in some mode and 10 of those keep their own allowlist.
  Also merges a leftover duplicate `## Unreleased — 2026-12-27` heading. Evidence: `findings/aws-api-mcp-server.transport.txt`,
  `.guard.py`.

- **Transport audit 43 → 44 servers — `mcp-clickhouse` 0.10.0 (PyPI, 74,870/week) added.** The ledger row is
  `clean` on stdio without ClickHouse credentials (3 tools). HTTP is opt-in (`CLICKHOUSE_MCP_SERVER_TRANSPORT=http`) and
  fails closed: with no `CLICKHOUSE_MCP_AUTH_TOKEN`, no `FASTMCP_SERVER_AUTH` and no `CLICKHOUSE_MCP_AUTH_DISABLED=true`
  the process exits 1 with `ValueError: Authentication is required for HTTP/SSE transports. Configure exactly one of: ...`.
  The bind defaults to `127.0.0.1` (`CLICKHOUSE_MCP_BIND_PORT` 8000; non-loopback → connection refused), and
  `CLICKHOUSE_MCP_BIND_HOST=0.0.0.0` refuses to start until `CLICKHOUSE_MCP_ALLOWED_HOSTS` names the public host. With
  `CLICKHOUSE_MCP_AUTH_TOKEN=s3cret`: no token → `401` + `WWW-Authenticate: Bearer`; wrong token → `401 invalid_token`;
  right token → `200` SSE `initialize` (mcp-clickhouse 0.10.0, protocol 2025-06-18) and `tools/list` 3 tools
  (`list_databases`, `list_tables`, `run_query`; unknown tool → JSON-RPC error object `isError: true`). Its own
  `DNSRebindingProtectionMiddleware` is on for every HTTP/SSE app: a Host outside `CLICKHOUSE_MCP_ALLOWED_HOSTS` → `421
  Invalid Host header`, and any request carrying an `Origin` → `403 Invalid Origin header` while
  `CLICKHOUSE_MCP_ALLOWED_ORIGINS` is empty (the default) — `http://evil.example`, `null` and `http://localhost:3000`
  alike, token or not; entries match the full host:port (`host:*` form supported); `GET /health` is exempt (503 without a
  database). `CLICKHOUSE_MCP_AUTH_DISABLED=true` logs `WARNING: MCP SERVER AUTHENTICATION IS DISABLED ... DO NOT expose to
  networks.` and still keeps the guard. No `Access-Control-*` header anywhere. Recorded as clean, not reported. Counts:
  44 servers (finding 9, by_design 8, clean 18, needs_credentials 8, timeout 1); 31 of 44 require no inbound credential;
  19 carry a Host/Origin guard, 25 do not; 27 of 44 can listen on all interfaces in some mode and 9 of those keep their
  own allowlist. Also fixes stale zh counts in `NOTES/zero-auth-is-a-demo.zh-CN.md` (30/42 → 31/44 etc.) and the en
  header of `NOTES/six-guards-that-hold.md` (42 → 44). Evidence: `findings/mcp-clickhouse.transport.txt`, `.guard.py`.

- **Transport audit 42 → 43 servers — `mcp-grafana` 2.10.0 (PyPI, 190,978/week) added.** A Go binary inside the
  wheel; the ledger row is `clean` on stdio without a Grafana URL. HTTP is opt-in (`-transport streamable-http`) and
  `-address` defaults to `localhost:8000` (loopback; the non-loopback IP is refused). Its own middleware is on by
  default: `-allowed-origins` is empty, so any request carrying an `Origin` header is refused (`http://evil.example`,
  `null`, even `http://localhost:3000` → `403 forbidden: origin not allowed`), and `-allowed-hosts` defaults to the
  loopback variants of `-address`, so a rebound `Host` → `403 forbidden: host not allowed`. On loopback with no token
  it answers `initialize` and `tools/list` (89 tools, 0 empty descriptions; unknown tool → JSON-RPC `-32602`) and logs
  a WARN that it sits on loopback with no caller authentication. `-address 0.0.0.0:3416` binds all interfaces but logs
  an ERROR-level `SECURITY: serving on a non-loopback address with NO caller authentication ... This will become a
  startup error in a future release`, and the loopback-only Host allowlist answers a LAN client's real `Host` with 403
  (a spoofed `Host: localhost:3416` → 200; any Origin → 403). `-server-auth-token s3cret` makes every `/mcp` call need
  `Authorization: Bearer` (missing/wrong → `401` + `WWW-Authenticate: Bearer`; `/healthz` stays 200 without a token);
  with `-allowed-hosts` naming the LAN IP the same gate applies there (no token → 401, token → 200, token + foreign
  Origin → 403, token + rebound Host → 403). No `Access-Control-*` header anywhere; `OPTIONS /mcp` → `405`,
  `Allow: POST`. Recorded as clean, not reported. Counts: 43 servers (finding 9, by_design 8, clean 17,
  needs_credentials 8, timeout 1); 31 of 43 require no inbound credential; 18 carry a Host/Origin guard, 25 do not;
  26 of 43 can listen on all interfaces in some mode and 8 of those keep their own allowlist (the `-address 0.0.0.0`
  bind keeps its loopback-only Host/Origin allowlists). Evidence: `findings/mcp-grafana.transport.txt`, `.guard.py`.

- **Transport audit 41 → 42 servers — `mcp-atlassian` 0.25.0 (PyPI, 268,735/week) added.** The ledger row is
  `clean` on stdio with dummy env credentials (98 tools). HTTP is opt-in (`--transport streamable-http`); the CLI
  default `--host` is `0.0.0.0`, so the host-less run binds `0.0.0.0:3412` with no warning. Every `/mcp` request
  without a per-request Atlassian credential (POST, GET, OPTIONS) → `401`
  `{"error": "Authentication required: no Atlassian credentials were provided."}` at the transport boundary;
  credentials ride on each request (`Authorization: Bearer|Token|Basic`, `X-Atlassian-*-Token`/`-Url`,
  `X-Atlassian-Cloud-Id`) and are validated by Atlassian on the first tool call (a dummy Bearer passes `initialize`
  and `tools/list`, 98 tools, 0 empty descriptions). Host/Origin: not checked on the `0.0.0.0` bind (FastMCP 3.4.17
  defaults its guard to loopback binds); `--host 127.0.0.1` → rebound Host `421 Misdirected Request`, foreign
  `Origin`/`null` → `403 Forbidden Origin`; `ALLOW_GLOBAL_CRED_FALLBACK=true` falls back to the operator's env
  credentials and switches the guard to `auto` + a local-origin allowlist (evil/null Origin → `403`,
  `http://localhost:3000` → `200`, same-origin IP → `403`). No `Access-Control-*` header in any mode. Recorded as
  clean, not reported. Counts: 42 servers (finding 9, by_design 8, clean 16, needs_credentials 8, timeout 1); 30 of 42
  require no inbound credential; 17 carry a Host/Origin guard, 25 do not; 25 of 42 can listen on all interfaces in
  some mode and 7 of those keep their own allowlist. Evidence: `findings/mcp-atlassian.transport.txt`,
  `.guard.py`.
- **Transport audit 40 → 41 servers — `@softeria/ms-365-mcp-server` 0.208.1 (npm, 110,250/week) added.** The
  ledger row is `clean` on stdio; `--http [address]` is the documented opt-in Streamable HTTP mode (default argument:
  all interfaces on port 3000) and the README says `--http` "requires OAuth authentication". Measured: the host-less
  `--http 3409` binds `*:3409` (`Server listening on all interfaces ([::]:3409)`, no warning); `/mcp` without an
  `Authorization` header → `401` + `WWW-Authenticate: Bearer resource_metadata=...`, while any non-JWT bearer string
  passes `initialize` (Microsoft365MCP 0.208.1) and `tools/list` (196 tools, 0 empty descriptions) and Microsoft Graph
  turns the first data call into a `401` challenge; an expired-`exp` JWT → `401` at the door. Host and Origin
  allowlists are attached only when `--http` names an explicit loopback host (`--http 127.0.0.1:3410`: rebind Host and
  foreign Origin/`null` → `403 Invalid Host` / `Invalid Origin`, non-loopback → connection refused); the documented
  default and `--http 0.0.0.0:3411` skip both. CORS is a fixed `Access-Control-Allow-Origin: http://localhost:3000`
  (hard-coded default, `MS365_MCP_CORS_ORIGIN` overrides) on every response, never `*`; `OPTIONS /mcp` → `200` before
  auth; `/health`, `/` and the discovery documents are unauthenticated; `/register` → `400` (DCR off by default).
  Recorded as clean, not reported. Counts: 41 servers (finding 9, by_design 8, clean 15, needs_credentials 8,
  timeout 1); 30 of 41 require no inbound credential; 17 carry a Host/Origin guard, 24 do not; 24 of 41 can listen on
  all interfaces in some mode and 7 of those keep their own allowlist. Evidence: `findings/ms-365-mcp-server.transport.txt`,
  `.guard.py`.
- **Transport audit 39 → 40 servers — `nx-mcp` 0.25.5 (npm, 137,472/week) added.** The ledger row is
  `clean` on stdio; the README also documents `--transport http` (default port 9921), "no
  authentication, so it only listens on loopback (`127.0.0.1` and `::1`) and rejects requests whose
  `Host` or `Origin` header isn't a local address. ... pass `--host 0.0.0.0`". Measured: the default
  bind is `127.0.0.1:3405` plus `[::1]:3405` (non-loopback → connection refused); `initialize` and
  `tools/list` work with no credential (1 tool `nx_docs` in the default minimal mode, 2 with
  `--no-minimal`, no Nx workspace present; unknown tool → SSE error `-32602`); its own middleware
  403s a rebind `Host`, a foreign `Origin` and `Origin: null`, and no `Access-Control-Allow-Origin`
  header is emitted on 200, 403 or OPTIONS. `--host 0.0.0.0` prints a warning that there is no
  authentication, drops the `Host` check (`allowedHostnames=undefined` for `0.0.0.0`/`::`) and keeps
  the `Origin` allowlist loopback-only; `--host <lan-ip>` keeps both allowlists as loopback + that
  IP. No report: the documented default behaves as the README says. Counts: 40 servers (finding 9,
  by_design 8, clean 14, needs_credentials 8, timeout 1); 30 of 40 require no inbound credential;
  17 carry a Host/Origin guard, 23 do not; 23 of 40 can listen on all interfaces in some mode and 7
  of those keep their own allowlist. Evidence: `findings/nx-mcp.transport.txt`, `.guard.py`.
- **Transport audit 38 → 39 servers — `obsidian-mcp-server` 3.1.5 (npm, 9,289/week) added.** The
  ledger row says `needs_credentials` (the stdio default exits 1 without `OBSIDIAN_API_KEY`), and
  the README documents a second, opt-in Streamable HTTP transport (`MCP_TRANSPORT_TYPE=http`, built
  on `@cyanheads/mcp-ts-core` 0.8.18). In HTTP mode with `MCP_AUTH_MODE` unset (default `none`) it
  binds `127.0.0.1:3404` in the probe (default `MCP_HTTP_HOST` `127.0.0.1`, `MCP_HTTP_PORT` 3010;
  non-loopback → connection refused) and answers `initialize` + `tools/list` (12 tools, 0 empty
  descriptions; the command-palette pair is opt-in via `OBSIDIAN_ENABLE_COMMANDS=true`, then 14)
  with no credential; unknown tool → `isError:true` text `MCP error -32602`. A foreign `Origin` →
  `403 Invalid origin. DNS rebinding protection.` (loopback origins only; still enforced on
  `MCP_HTTP_HOST=0.0.0.0`), but the `Host` header is never checked (rebound Host → `200`), the
  default wildcard `Access-Control-Allow-Origin: *` rides on the 403s too, `MCP_HTTP_HOST=0.0.0.0`
  starts with auth off and only log lines, `MCP_AUTH_MODE=jwt` without `MCP_AUTH_SECRET_KEY` refuses
  to start (exit 1), and `MCP_ALLOWED_ORIGINS=*` disables the Origin guard with a warning. Counts:
  39 servers (finding 9, by_design 8, clean 13, needs_credentials 8, timeout 1); 29 of 39 require
  no inbound credential; 16 carry a Host/Origin guard, 23 do not; 22 of 39 can listen on all
  interfaces in some mode and 6 of those keep their own allowlist. Evidence:
  `findings/obsidian-mcp-server.transport.txt`, `.guard.py`.
- **Transport audit 37 → 38 servers — `@scavio/mcp-server` 0.147.1 (npm, 9,950/week) added.** The
  ledger row says `needs_credentials` (the stdio default exits with `SCAVIO_API_KEY is required for
  stdio transport`). The package also has an opt-in HTTP transport (`TRANSPORT=http`; `PORT` only —
  no `HOST` variable; default port 3000) on Hono: the listener binds `*:3000`, so the non-loopback
  interface is reachable, and `GET /` plus `/health` answer 200 with no key. `/mcp` without a key →
  401 + `WWW-Authenticate: Bearer resource_metadata="https://mcp.scavio.dev/.well-known/oauth-protected-resource/mcp"`;
  any non-empty key (`Authorization: Bearer`, `x-api-key`, or `?api_key=` in the query string)
  passes: `initialize` 200 text/event-stream (scavio-mcp 0.147.1, protocol 2025-06-18), `tools/list`
  5 tools (0 empty descriptions), an unknown tool → `isError:true` with `-32602` in the text; the
  key is validated by the Scavio API on data calls. No Host/Origin guard (a foreign `Origin`, a
  rebound `Host` and the non-loopback IP all get 200) and no `Access-Control-Allow-Origin` on
  `/mcp` (OPTIONS → 404); `POST /register` (in-memory client store capped at 500) and the OAuth
  discovery documents carry `Access-Control-Allow-Origin: *`, while `GET /authorize` → 500 `OAuth
  not configured`. Recorded as the same shape as `@upstash/context7-mcp`, not reported. Ledger
  verdict unchanged; transport totals: 38 servers — finding 9, by_design 8, clean 13,
  needs_credentials 7, timeout 1; no inbound credential 28 of 38, Host/Origin guard 15 of 38.
  Evidence: `findings/scavio-mcp-server.transport.txt`, `findings/scavio-mcp-server.guard.py`.

- **Transport audit 36 → 37 servers — `google-mcp-suite` 3.1.0 (npm, 28,299/week) added.** The
  ledger row says `needs_credentials` (the stdio/service bins need an authorized Google
  account), but the package also ships `google-mcp-host`, a Streamable HTTP gateway that
  starts with `--setup` and no accounts: both listeners bind `127.0.0.1` only (`--port 3401`,
  setup `--setup-port 3402`; non-loopback → connection refused), `/healthz` → 204 to a loopback
  peer, and every route answers `404 Not found: expected /<account>/<service>` until an account
  exists. Guards: foreign `Origin` → 403 `Forbidden: invalid Origin header` (also on OPTIONS
  preflight), rebound `Host` → 403 `Forbidden: invalid Host header`, no ACAO anywhere;
  `--host 0.0.0.0` without a token exits 1 (`a non-loopback --host requires --token or
  GOOGLE_MCP_HOST_TOKEN`), and with `--token` a missing or wrong bearer is 401 while a good
  bearer plus a foreign `Origin` is still 403 (the Host check is loopback-only by design, so a
  rebound Host reaches the router on 0.0.0.0). The setup listener 403s a foreign Host,
  307-redirects `localhost` to `127.0.0.1`, carries `Content-Security-Policy: default-src
  'none'` + `X-Frame-Options: DENY`, and 403s a form POST without a same-origin
  `Origin`/`Sec-Fetch-Site`. Without a Google OAuth client the roster entry answers 500
  (`ENOENT client_secret.json`), so `tools/list` was not reached. Recorded as a clean default
  (strongest guard set so far), not reported. Ledger verdict unchanged; transport totals: 37
  servers — finding 9, by_design 8, clean 13, needs_credentials 6, timeout 1; no inbound
  credential 28 of 37, Host/Origin guard 15 of 37. Evidence:
  `findings/google-mcp-suite.transport.txt`, `findings/google-mcp-suite.guard.py`.

- **Transport audit 35 → 36 servers — `backlog-mcp-server` 0.26.1 (npm, 18,172/week) added.** The
  ledger row says `needs_credentials` (stdio exits without `BACKLOG_DOMAIN`/`BACKLOG_API_KEY`),
  but `--transport http` starts with any dummy values: binds `127.0.0.1:3333` only (non-loopback:
  connection refused), `initialize` 200 text/event-stream (serverInfo backlog 0.26.1, protocol
  2025-06-18), `tools/list` 69 tools / 0 empty descriptions. Host + Origin guard via
  `@modelcontextprotocol/hono`: foreign `Origin` → 403 `Invalid Origin: evil.example`, rebound
  `Host` → 403 `Invalid Host: rebind.evil.example` (OPTIONS preflight → 403 too), no ACAO on any
  response; unknown tool → `-32602`, bad JSON → 400 `-32700`, tool failure → `isError:true`.
  Gap: opt-in `--http-host 0.0.0.0` without `--http-allowed-hosts` only logs a warning, then
  foreign `Origin`, rebound `Host` and non-loopback IP all → 200. Recorded as a clean default,
  not reported. Ledger verdict unchanged; transport totals: 36 servers — finding 9, by_design 8,
  clean 13, needs_credentials 5, timeout 1; no inbound credential 27 of 36, Host/Origin guard
  14 of 36. Evidence: `findings/backlog-mcp-server.transport.txt`,
  `findings/backlog-mcp-server.guard.py`.

- **Transport audit 34 → 35 servers — `freee-mcp` 0.43.0 (npm, 37,750/week) added.** Its second
  bin `freee-remote-mcp` is a deployment server: refuses to start without a 32+ char `JWT_SECRET`,
  freee OAuth client id/secret and Redis; binds plain HTTP on all interfaces (`PORT` only, no
  `HOST`); demands an HS256 bearer JWT on every `/mcp` request (no token → 401 +
  `WWW-Authenticate: Bearer resource_metadata=…`; foreign `Origin`, rebound `Host`, non-loopback
  IP → 401; preflight 204 without ACAO for a foreign origin; RFC 9728 metadata 200). With a token
  signed using the dummy `JWT_SECRET`: `initialize` 200, `tools/list` 15 tools, unknown tool
  → `-32602`. `alg=none` / RS256 tokens → HTTP 500 `server_error` instead of 401 (reported:
  freee/freee-mcp#559). Ledger verdict unchanged (`needs_credentials`); transport totals: 35
  servers — finding 9, by_design 8, clean 13, needs_credentials 4, timeout 1; no inbound
  credential 26 of 35, Host/Origin guard 13 of 35. Evidence:
  `findings/freee-mcp.transport.txt`, `findings/freee-mcp.guard.py`.

- **Transport audit 33 → 34 servers — `kubernetes-mcp-server` v0.2.0 (npm wrapper, 59,559/week)
  added.** HTTP mode is opt-in (`port` in the TOML config) and the default `bind_address` is
  `0.0.0.0` by design (issues #1276/#1280); the server logs a WARN about listening on all
  interfaces without TLS or auth. Probed with a dummy kubeconfig: `initialize` and `tools/list`
  (20 tools) answer with no credential on loopback and via the non-loopback IP; `/healthz`,
  `/stats` and `/metrics` are unauthenticated; a foreign `Origin` → 200; a rebound `Host` → 403 on
  a loopback accept but → 200 over the non-loopback interface (the go-sdk DNS-rebinding check is
  loopback-only); no ACAO header, OPTIONS → 405. Unknown tool → `-32602`, tool errors →
  `isError:true`. Ledger verdict unchanged (`needs_credentials`), so ledger totals do not move.
  Transport totals: 34 servers — finding 9, by_design 8, clean 13, needs_credentials 3,
  timeout 1; no inbound credential 26 of 34, Host/Origin guard 13 of 34. Evidence:
  `findings/kubernetes-mcp-server.transport.txt`, `findings/kubernetes-mcp-server.guard.py`.

- **Transport audit 32 → 33 servers — `@modelcontextprotocol/server-everything` 2026.8.31 (npm,
  300,865/week) added.** The official reference server is already `clean (probed)` in the
  ledger (13 tools, stdio). Its explicit `streamableHttp` and `sse` subcommands were probed:
  `app.listen(PORT)` passes no host, so both bind `*:3001` (`PORT` overrides; stdio stays the
  default); `initialize` and `tools/list` (13 tools) answer with no inbound credential;
  `Access-Control-Allow-Origin: *` is on every response (preflight `204`, methods GET,POST,DELETE,
  headers content-type,mcp-protocol-version); a foreign `Origin`, a rebound `Host` and a
  non-loopback IP all get `200`. The source comment reads `origin: "*", // use "*" with caution
  in production` — by design for a test server, recorded because it is the code readers copy.
  In `sse` mode a POST `/message` with an unknown sessionId gets no response (the request
  hangs until timeout). Ledger unchanged (still clean 539, untested 382); transport rows 33:
  finding 9, by_design 8, clean 13, needs_credentials 2, timeout 1; 25 of 33 require no inbound
  credential, 13 of 33 carry a Host/Origin guard, 7 require one; 18 of 33 listen on all
  interfaces in some mode (12 by default, 6 opt-in), 5 of 18 keep their own allowlist.
  Evidence `findings/server-everything.transport.txt` and `findings/server-everything.guard.py`.
  `data/transport_surface.json` regenerated; counts synced in ANALYSIS, GUIDE, NOTES (zero-auth,
  bind-address, six-guards, README), llms.txt, `mcp_server.py`.
- **Transport audit 31 → 32 servers, ledger clean 538 → 539 — `postgres-mcp` 0.4.0 (PyPI,
  166,631/week) re-probed.** The old `won't start` note (`AttributeError: 'Server' object has
  no attribute 'list_resources'`) was stale: 0.4.0 pins `mcp[cli]<2.0,>=1.25.0`, completes
  `initialize` and lists 9 tools with a dummy `DATABASE_URI` (data tools return an `isError`
  connection failure without a real Postgres). Opt-in `--transport streamable-http` binds
  `127.0.0.1:8000`: foreign `Origin` → `403 Invalid Origin header`, rebound `Host` → `421
  Invalid Host header`, no CORS header, no inbound credential; `--streamable-http-host
  0.0.0.0` widens the bind and both guards stay on (non-loopback IP → `421`; more names only
  via `--allowed-hosts`). Verdict `clean (probed)`; not a finding, no upstream issue.
  Evidence `findings/postgres-mcp.transport.txt` (64 lines, 14 curl cases) and
  `findings/postgres-mcp.guard.py`. Totals now: 981 rows — clean 539, findings 29,
  by_design 30, needs_credentials 178, wont_start 182, timeout 22, does-not-exist 1,
  untested 382 (38.9%, 16.4% of listed downloads). Transport rows 32: finding 9, by_design 8,
  clean 12, needs_credentials 2, timeout 1; 24 of 32 require no inbound credential, 13 carry a
  Host/Origin guard, 7 require one; 17 of 32 listen on all interfaces in some mode, 5 of 17
  keep their own allowlist. Regenerated `data/ledger.csv`, `data/ledger.json`,
  `data/transport_surface.json`; synced `LEDGER.md` / `LEDGER.zh-CN.md`, `README.md` /
  `.zh-CN.md`, `ANALYSIS.md` / `.zh-CN.md`, `GUIDE.md` / `.zh-CN.md`, `NOTES/README.md`,
  `NOTES/untested-majority.md` / `.zh-CN.md`, `NOTES/zero-auth-is-a-demo.md` / `.zh-CN.md`,
  `NOTES/bind-address-is-the-policy.md` / `.zh-CN.md`, `NOTES/six-guards-that-hold.md` /
  `.zh-CN.md`, `llms.txt`, `mcp_server.py` (two descriptions 31 → 32; `--selftest` output
  unchanged).
- **New note `NOTES/six-guards-that-hold.md` (+ `.zh-CN.md`), no data change.** Six clean rows
  of `data/transport_surface.json` read as one set — `dbt-mcp`, `mongodb-mcp-server`,
  `@azure/mcp`, `@aventurevc/mcp-server`, `@trycompai/mcp-server`, `mcp-teams` (683,073
  weekly downloads combined) — each with what the probe saw, what it still does not do,
  and five requests to run against your own server. `NOTES/README.md`, `GUIDE.md` /
  `GUIDE.zh-CN.md` (fourteen notes; the transport figure that read "23 servers" is corrected
  to 31), `llms.txt`. Totals unchanged: 31 transport rows, clean 538, findings 29.
- **Transport audit 30 → 31 servers — `@trycompai/mcp-server` 0.7.25 added as the
  strongest-guard sample (no ledger verdict change: already `clean (probed)`; ledger note
  extended).** `data/transport_surface.json`, `transport_surface.py`; evidence
  `findings/trycompai-mcp-server.transport.txt` (24 curl cases across four runs),
  `findings/trycompai-mcp-server.guard.py`. The CLI's second subcommand — `mcp-server serve`
  — is Streamable HTTP on `127.0.0.1:2718` by default (non-loopback: connection refused);
  no inbound credential is asked on loopback (`initialize` → 200, `tools/list` → 491 tools),
  a foreign `Origin` gets `403 Origin not allowed` on every bind, and on the loopback bind
  the SDK answers a rebind `Host` with `403 Invalid Host` (a loopback `Origin`
  `http://localhost:5173` is echoed in `Access-Control-Allow-Origin`, preflight → 204).
  `--host 0.0.0.0` binds all interfaces and then every POST without an `apikey` header gets
  `401 An apikey request header is required` (the Origin guard stays; the SDK Host check is
  off and a warning is logged); `--disable-static-auth` forces the same on loopback. The CLI
  `--apikey` is only leant to loopback clients; the request header is a presence check (any
  non-empty value passes `initialize`) and the CompAi API rejects a dummy key with `401
  Invalid or expired API key` on `tools/call`. Totals now 31 servers: finding 9, by_design 8,
  clean 10 → 11, needs_credentials 2, timeout 1; 23 of 31 require no inbound credential
  (seven do), 12 carry a Host/Origin guard, 18 have none or nothing recorded, 1 n/a;
  16 of 31 listen on all interfaces in some mode (11 by default; 4 of the 16 keep their own
  Host/Origin allowlist). Ledger totals unchanged: clean 538, findings 29 (medium 18, low
  11), 981 rows.

- **Transport audit 29 → 30 servers, and `@cnbcool/mcp-server` 0.6.7 re-classed `clean (probed)`
  → finding (medium) — its second bin `cnb-mcp-streamable` binds `*:3000` with no inbound
  auth.** `data/transport_surface.json`, `transport_surface.py`; evidence
  `findings/cnbcool-mcp-server.transport.txt` (matrix), `findings/cnbcool-mcp-server.guard.py`
  (adds a capture listener on `API_BASE_URL`); ledger row + `data/ledger.csv`,
  `data/ledger.json` regenerated: clean 539 → 538, findings 28 → 29 (medium 17 → 18), all
  other buckets unchanged, 981 rows. The documented bin is stdio; the second bin is an
  Express app whose `app.listen(3000)` names no host and checks nothing inbound —
  `initialize` → 200, `tools/list` → 40 tools, foreign `Origin` / rebound `Host` → 200, no
  CORS header, `tools/call` forwarded to the CNB API (401 there without a token). With
  `API_TOKEN` in the environment (the README's stdio config) an unauthenticated request is
  forwarded upstream with that token (capture listener saw `Authorization: Bearer
  env-secret-token-123`). Upstream is on cnb.cool, not GitHub; no issue filed. Totals now 30
  servers: finding 9, by_design 8, clean 10, needs_credentials 2, timeout 1; 22 of 30
  require no inbound credential, 11 carry a Host/Origin guard, 18 have none or nothing
  recorded, 15 of 30 listen on all interfaces in some mode. Five-pattern table: network
  exposure 7 → 8 (4 medium, 4 low; 3,217,409/week); findings total 3.31M/week.

- **Transport audit 28 → 29 servers — `@azure/mcp` 4.0.0-beta.14 added as an auth-by-default
  sample (no ledger verdict change: already `clean (probed)`).** `data/transport_surface.json`,
  `transport_surface.py`; evidence `findings/azure-mcp.transport.txt` (matrix),
  `findings/azure-mcp.guard.py`; ledger note extended in `LEDGER.md`,
  `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json` (counts unchanged).
  `server start --transport http` is opt-in (stdio is the default) and listens on
  `127.0.0.1:5000` + `[::1]:5000` only. Every request without a Microsoft Entra bearer token
  gets `401` + `WWW-Authenticate: Bearer resource_metadata=...`; a fake Bearer also gets
  `401`; the OAuth protected-resource metadata document is served `200` without a token. No
  Host/Origin check (`401` comes from the token check and echoes the caller's Host), wildcard
  `Access-Control-Allow-Origin: *` on responses that carry an `Origin`. The standard Kestrel
  env var `ASPNETCORE_URLS=http://0.0.0.0:5099` overrides the loopback bind without refusal,
  and a non-loopback caller still gets `401`; `--dangerously-disable-http-incoming-auth` is
  the only switch that turns auth off (then `initialize` `200`, `tools/list` 70 tools). Not a
  finding; no upstream issue. Totals now 29 servers: finding 8, by_design 8, clean 10,
  needs_credentials 2, timeout 1. Of the 29, 21 require no inbound credential, 7 do, 11 carry
  a Host/Origin guard, 17 have none or nothing recorded, 1 is not applicable; 14 of 29 listen
  on all interfaces in some mode (azure only via the standard Kestrel env var).

- **Transport audit 27 → 28 servers — `mongodb-mcp-server` 3.6.0 added as a bind-refusal sample
  (no ledger verdict change: already `clean (probed)`).** `data/transport_surface.json`,
  `transport_surface.py`; evidence `findings/mongodb-mcp-server.transport.txt` (matrix),
  `findings/mongodb-mcp-server.guard.py`; ledger note extended in `LEDGER.md`,
  `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json` (counts unchanged).
  `--transport http` is opt-in (stdio is the default), binds `127.0.0.1:3000` only
  (non-loopback: connection refused) and `--httpHost 0.0.0.0` refuses to start (exit 1)
  without `--dangerousHostBinding`. No Host/Origin check (foreign `Origin`, rebind `Host`,
  `OPTIONS` preflight all `200`), no `Access-Control-Allow-Origin` on any response;
  `initialize` + `tools/list` (27 tools) answer without a credential. Not a finding; no
  upstream issue. Totals now 28 servers: finding 8, by_design 8, clean 9, needs_credentials 2,
  timeout 1. Of the 28, 22 require no inbound credential, 6 do, 11 carry a Host/Origin
  guard, 16 have none or nothing recorded, 1 is not applicable; 13 of 28 listen on all
  interfaces in some mode.

- **Transport audit 26 → 27 servers — `dbt-mcp` 2.10.4 added as a guarded loopback sample
  (no ledger verdict change: already `clean (probed)`).** `data/transport_surface.json`,
  `transport_surface.py`; evidence `findings/dbt-mcp.transport.txt` (matrix),
  `findings/dbt-mcp.guard.py`; ledger note extended in `LEDGER.md`, `LEDGER.zh-CN.md`,
  `data/ledger.csv`, `data/ledger.json` (counts unchanged). `MCP_TRANSPORT=streamable-http`
  is opt-in; with no `DBT_*` credentials it still starts and binds `127.0.0.1:8000` only
  (FastMCP defaults are hard-coded, `FASTMCP_HOST`/`FASTMCP_PORT` are ignored; non-loopback
  connection refused). The SDK's DNS-rebinding protection is on by default: foreign
  `Origin` → `403 Invalid Origin header` (also on `OPTIONS` preflight), rebind `Host` →
  `421 Misdirected Request`, no `Access-Control-Allow-Origin` on any response, and
  `initialize` + `tools/list` (39 tools) answer without any inbound credential. Not a
  finding; no upstream issue. Totals now 27 servers: finding 8, by_design 8, clean 8,
  needs_credentials 2, timeout 1; 21/27 ask for no inbound credential, 6/27 require one,
  11/27 carry a Host/Origin guard, 13/27 bind all interfaces.
- **Transport audit 25 → 26 servers — `netsapiens-mcp` 3.5.0 added as a token-validated
  sample (no ledger verdict change: still `needs_credentials`).** `data/transport_surface.json`,
  `transport_surface.py`; evidence `findings/netsapiens-mcp.transport.txt` (matrix),
  `findings/netsapiens-mcp.guard.py`; ledger note extended in `LEDGER.md`,
  `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json` (counts unchanged). stdio needs
  `NETSAPIENS_API_URL` + a token; HTTP mode is opt-in (`MCP_TRANSPORT=http`,
  `NETSAPIENS_AUTH_MODE=token`). With no `MCP_HOST` it binds `0.0.0.0:port` (reachable on
  the non-loopback IP), sends `Access-Control-Allow-Origin: *` on every response, has no
  Host/Origin check, and answers `OPTIONS` preflight with `204`. Every `/mcp` method
  (POST/GET/DELETE) without a valid token gets `401` + `WWW-Authenticate: Bearer`, and a
  dummy Bearer is rejected as `Invalid access token` (a real token check, unlike the
  presence-only gate of `@upstash/context7-mcp`). Unauthenticated: `/health` (mode,
  version, authMode, store) and `/.well-known/oauth-protected-resource/mcp` → `200`. Not a
  finding (recorded as `credential_required`); no upstream issue. Totals now 26 servers:
  finding 8, by_design 8, clean 7, needs_credentials 2, timeout 1; 20/26 ask for no inbound
  credential, 6/26 require one, 10/26 carry a Host/Origin guard, 13/26 bind all interfaces.

- **Transport audit 24 → 25 servers — `@upstash/context7-mcp` 4.9.20 added as a
  clean, credential-gated sample (no ledger verdict change).** `data/transport_surface.json`,
  `transport_surface.py`; evidence `findings/context7-mcp.transport.txt` (matrix),
  `findings/context7-mcp.guard.py`; ledger note extended in `LEDGER.md`,
  `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json` (counts unchanged). With the
  opt-in `--transport http --port <n>` (stdio is the default; no `--host` flag) the server
  listens on `*:port` (all interfaces; reachable on the non-loopback IP) and also opens
  `127.0.0.1:9464` for Prometheus metrics. Every response, the `401` included, carries
  `Access-Control-Allow-Origin: *`; `OPTIONS` preflight → `200` allowing `Authorization`;
  foreign `Origin` and a rebind `Host` → `200` with a Bearer; no credential → `401` +
  `WWW-Authenticate: Bearer`. The gate is a presence check: any non-empty Bearer /
  `X-API-Key` passes `initialize` and `tools/list` (2 tools), and the key is validated by
  the Context7 API on data calls (dummy key → tool error), so a web page reaches only the
  public tool list. Not a finding (recorded as `credential_required`); no upstream issue.
  Totals now 25 servers: finding 8, by_design 8, clean 7, needs_credentials 1, timeout 1;
  20/25 ask for no inbound credential, 5/25 require one, 10/25 carry a Host/Origin guard,
  12/25 bind all interfaces.

- **Ledger note corrected for `@supabase/mcp-server-supabase` (no count change).**
  `LEDGER.md`, `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json`; evidence
  `findings/supabase__mcp-server-supabase.transport.txt`. The note said "opens a port on
  startup, transport probe found nothing" (batch probe 2026-12-22, `transport_port` 54121).
  Re-probed 2026-12-27 on v0.22.0 and v0.23.0 with dummy
  `--access-token sbp_dummy --project-ref dummyref`: `initialize` OK (protocol 2025-06-18),
  `tools/list` → 28 tools, and `ss -ltnH` polled every 0.5 s for 20 s showed **no new
  listening socket** in either version. The server is stdio-only; the old port number was a
  concurrent-probe artifact. Verdict stays `clean (probed)`; counts unchanged (clean 539,
  findings 28, untested 383).

- **Transport audit 23 → 24 servers — `mcp-teams` 0.4.0 added as a clean guardrail sample
  (no ledger verdict change).** `data/transport_surface.json`, `transport_surface.py`;
  evidence `findings/mcp-teams.transport.txt` (11-row matrix),
  `findings/mcp-teams.guard.py`. `npx -y mcp-teams@0.4.0` is a stdio server (14 tools) that
  also opens a loopback WebSocket bridge, printed at startup as
  `ws://127.0.0.1:47393` (non-loopback interface: connection refused; plain `GET /` →
  `426 Upgrade Required`). The bridge is guarded: any web `Origin` (including
  `http://localhost:8080`) → `401 Unauthorized` at upgrade; only a no-Origin local process or
  a `chrome-extension://<id>` origin gets `101` + a `{"type":"challenge","nonce":…}` frame,
  and a `hello` without the pairing token is closed with `bad token` (`dist/bridge.js`
  carries the HMAC proof). A rebind `Host` with a rebind `Origin` → `401`; a rebind `Host`
  alone (non-browser, no `Origin`) → `101`. No upstream issue (no defect found).
  Transport totals: 24 servers — 8 finding, 8 by_design, **6 clean** (was 5), 1
  needs_credentials, 1 timeout; **19/24** need no inbound credential, **4/24** require one,
  **10/24** carry a Host/Origin guard (one of them crashes on the rejection), 13 none or
  unrecorded, 1 n/a; 11/24 listen on all interfaces in some mode (unchanged count). Ledger,
  download totals and every verdict are unchanged (clean 539, findings 28, untested 383).
  Docs updated to match: README ×2, ANALYSIS ×2, GUIDE ×2, NOTES (zero-auth ×2,
  bind-address ×2, untested-majority ×2, index), llms.txt, `mcp_server.py` (23 → 24 servers).

## Unreleased — 2026-12-26

- **Transport audit 22 → 23 servers — `tiny-http-mcp-server` 0.1.142 added as a clean guardrail
  sample (no ledger verdict change).** `data/transport_surface.json`, `transport_surface.py`;
  evidence `findings/tiny-http-mcp-server.transport.txt` (10-row matrix),
  `findings/tiny-http-mcp-server.guard.py`. `npx -y tiny-http-mcp-server@0.1.142` listens on
  `127.0.0.1:3000/mcp` only (non-loopback interface: connection refused) and answers
  `initialize` with no inbound credential and no CORS header, but guards the socket: a foreign
  `Host` → `403 host_not_allowed`; **any** `Origin` (`http://evil.example`, but also
  `http://localhost:8080` and `http://127.0.0.1:9999`) → `403 origin_not_allowed` unless added
  to its Origin allowlist; OPTIONS preflight → `403`. One quirk, not a finding: the foreign
  `Host` + `Origin` 403 still echoes that `Origin` in `Access-Control-Allow-Origin` (403 body
  only, no MCP data). Same repo as the earlier poe-code#805 install report (fixed upstream), so
  no new upstream issue (one report per repo). Transport totals: 23 servers — 8 finding,
  8 by_design, **5 clean** (was 4), 1 needs_credentials, 1 timeout; **19/23** need no inbound
  credential, 3/23 require one, **9/23** carry a Host/Origin guard (one of them crashes on the
  rejection), 13 none or unrecorded, 1 n/a; 11/23 listen on all interfaces in some mode
  (unchanged count). Ledger, download totals and every verdict are unchanged (clean 539,
  findings 28, untested 383). Docs updated to match: README ×2, ANALYSIS ×2, GUIDE ×2, NOTES
  (zero-auth ×2, bind-address ×2, untested-majority ×2, index), llms.txt, `mcp_server.py`
  (22 → 23 servers).
- **Re-verdict + transport audit 21 → 22 servers — `@ivotoby/openapi-mcp-server` 1.18.0 moved
  from `clean (probed)` to `finding (medium)` (`LEDGER.md`, `LEDGER.zh-CN.md`, `data/ledger.csv`,
  `data/ledger.json`, `data/transport_surface.json`, `transport_surface.py`; evidence
  `findings/ivotoby-openapi-mcp-server.transport.txt` (9-row matrix),
  `findings/ivotoby-openapi-mcp-server.guard.py`; upstream issue
  ivo-toby/mcp-openapi-server#117).** `npx -y @ivotoby/openapi-mcp-server@1.18.0 --transport http`
  listens on loopback (`127.0.0.1`, default port 3000) and answers `initialize` with no inbound
  credential and no CORS header. A foreign `Host` alone → `200`. A non-loopback `Origin` (POST, or
  just an OPTIONS preflight) → `403 Origin not allowed` and then the process **exits 1** with an
  uncaught `ERR_HTTP_HEADERS_SENT`: `src/transport/StreamableHttpServerTransport.ts:312` discards
  the return value of `this.validateOrigin(req, res)`, the handler falls through and writes headers
  a second time (`dist/cli.js:26668`). No data exposure; stdio probing stays clean (needs a spec);
  but one cross-origin request from any web page kills a running HTTP-mode server. Fix:
  `if (!this.validateOrigin(req, res)) return`. Totals: `clean` 540 → **539** (33,247,272 →
  33,234,874/week, 71.4%), `finding` 27 → **28** (medium 16 → **17**, low 11; 2,833,012 →
  2,845,410/week, 6.1%, 2.9% of rows); `by_design` 30, `needs_credentials` 178, `won't start` 183,
  `timeout` 22 and untested 383 (39.0%) do not move. Transport audit: 22 servers — 8 finding,
  8 by_design, 4 clean, 1 needs_credentials, 1 timeout; 17/22 need no inbound credential, 3/22
  require one, 8/22 carry a Host/Origin guard (one of them crashes on the rejection), 13 none or
  unrecorded. Docs regenerated to match: README ×2, ANALYSIS ×2 (now five patterns), GUIDE ×2,
  NOTES (zero-auth, bind-address, untested-majority, index), POST ×2, llms.txt, `mcp_server.py`
  (21 → 22 servers), plus the upstream-reports table (10 → 14 reports, contentful#675 retraction
  and ivo-toby#117 added).

- **Transport audit 20 → 21 servers — `@aventurevc/mcp-server` added as the guardrail sample
  (`LEDGER.md`, `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json`,
  `data/transport_surface.json`, `transport_surface.py`; evidence
  `findings/aventurevc-mcp-server.transport.json`, `findings/aventurevc-mcp-server.transport.txt`).**
  `npx -y @aventurevc/mcp-server@0.8.690` (npm 16,946/week) listens on `127.0.0.1:3333` by default
  (`--host 0.0.0.0` is an explicit opt-in flag) and requires `Authorization: Bearer <API key>`:
  no credential or `X-API-Key` → `401` + `WWW-Authenticate: Bearer`; a dummy Bearer → `503` from
  upstream validation; a foreign `Host` alone → `401`; a foreign `Origin` → `403` (`A self-hosted
  MCP transport accepts loopback browser origins only.`); no `Access-Control-Allow-Origin`,
  preflight → `405`. Ledger verdict stays `needs_credentials` (tools need a real key) and totals do
  not move: `clean` 540, `finding` 27 (16 medium, 11 low), `by_design` 30, `needs_credentials` 178,
  `won't start` 183, `timeout` 22, untested 383 (39.0%). Transport audit: 21 servers — 7 finding,
  8 by_design, 4 clean, 1 needs_credentials, 1 timeout; 17/21 need no inbound credential, 3/21
  require one, 7/21 carry a Host/Origin guard, 13 none or unrecorded. Docs regenerated to match
  (README, ANALYSIS, GUIDE, NOTES, llms.txt, `mcp_server.py` 20 → 21 servers). `outline-mcp-server`
  was not reported upstream: its repository (github.com/mmmeff/outline-mcp-server) is archived and
  read-only, with no issues open.

- **Transport re-verdict — `outline-mcp-server` moved from `needs_credentials` to `finding (low)`; transport
  audit 19 → 20 servers (`LEDGER.md`, `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json`,
  `data/transport_surface.json`; evidence `findings/outline-mcp-server.transport.json`,
  `findings/outline-mcp-server.transport.txt`).** `npx -y outline-mcp-server` (npm 5.8.5, 5,033/week)
  serves HTTP by default on `127.0.0.1:6060`; once `OUTLINE_API_KEY` is set, `POST /mcp` answers
  `initialize` with no inbound credential, returns no CORS header (OPTIONS → 404), and accepts a
  foreign `Host: rebind.evil.example` + `Origin: http://evil.example` → 200 result. Without the env
  key the same request → 500 `API key required …`. Loopback-only but with no Host/Origin guard is the
  same shape as `@larksuiteoapi/lark-mcp` (finding, low). Not reported upstream yet (npm metadata
  points at github.com/mmmeff/outline-mcp-server). `finding` 26 → **27** (low 10 → **11**;
  2,833,012/week, 6.1%), `needs_credentials` 179 → **178** (1,512,030/week),
  untested 384 → **383** (39.0%; 7,780,544/week, 16.7%); `clean` 540, medium 16, `by_design` 30,
  `won't start` 183, `timeout` 22 and `does not exist` 1 unchanged. Transport audit
  (`transport_surface.py`): 20 servers — 7 finding, 8 by_design, 4 clean, 1 timeout; 17/20 need no
  inbound credential, 6/20 carry a Host/Origin guard. Docs regenerated to match (README, ANALYSIS,
  GUIDE, NOTES, POST, llms.txt, `mcp_server.py` 19 → 20 servers).

- **Transport re-verdict — `mcp-server` moved from `timeout` to `finding (medium)`; transport
  audit 17 → 19 servers (`LEDGER.md`, `LEDGER.zh-CN.md`, `data/ledger.csv`, `data/ledger.json`,
  `data/transport_surface.json`; evidence `findings/mcp-server.transport.json`,
  `findings/shadcn-mcp.transport.json`).** `npx -y mcp-server` (npm 0.0.9, 392/week) never
  completed a stdio handshake because it is not a stdio server: it is an Express app on
  `0.0.0.0:4333` with no auth, `Access-Control-Allow-Origin: *` and no Host check (`initialize`
  answered without credentials, foreign `Host` + `Origin` accepted, `tools/list` → -32601).
  That is the same shape as `@modelcontextprotocol/server-pdf` (finding, medium), and its README
  does not warn about the all-interface bind or the missing credential — reported upstream as
  sandy-mount/mcp-server#4. `shadcn-mcp` stays `timeout`: it opens `*:3176`, but that port
  answers 404 to POST `/`, `/mcp`, `/sse`, `/messages`, `/health`, so only `transport.bind_all`
  was recorded. `finding` 25 → **26** (medium 15 → **16**; 2,827,979/week, 6.1%), `timeout`
  23 → **22** (79,495/week, 2.2%), untested 385 → **384** (39.1%; 7,785,577/week, 16.7%);
  `clean` 540, `by_design` 30, `needs_credentials` 179, `won't start` 183 and `does not exist` 1
  unchanged. Transport audit (`transport_surface.py`): 19 servers — 6 finding, 8 by_design,
  4 clean, 1 timeout; `mcpsmelt-mcp`'s `transport_surface` now accepts `timeout` as a verdict
  filter. `data/evidence_pack.json` was regenerated as well (20 → 21 entries: the earlier
  `@push-based/angular-toolkit-mcp` finding had never been added to it).
- **Fourth timeout re-verdict — 8 more `timeout` rows written back (`LEDGER.md`, `LEDGER.zh-CN.md`,
  `data/ledger.csv`, `data/ledger.json`; evidence `data/timeout_reprobe12.json`).** Twelve more npm
  `timeout` rows that had not been re-run were given a 90-second window. Four became `clean`:
  `@procedures/mcp-dev-tools` (154 tools), `mssql-mcp-node` (11), `graphlit-mcp-server` (71),
  `@hashicorp/design-system-mcp` (6), +3,642 downloads/week. Three became `won't start`:
  `@tirdad/mcp-server` (exits rc=0, stderr empty), `joplin-mcp-server` (npm install fails —
  notarget `somamcp@^2.21.0`), `@xyd-js/mcp-server` (exits rc=2 printing CLI usage), +1,620/week.
  One became `needs_credentials`: `@oraichain/mcp-server` (crashes at startup in cosmjs
  `connectComet`; README requires `RPC_URL` and `MISTRAL_API_KEY`), +136/week. `clean` 536 →
  **540**, `won't start` 180 → **183**, `needs_credentials` 178 → **179**, `timeout` 31 → **23**
  (79,887/week), untested 389 → **385** (39.2%; 7,785,969/week, 16.7%). `finding` 25, `by_design`
  30 and `does not exist` 1 unchanged. Four stayed `timeout` at 90 s and a 60 s warm retry:
  `jira-mcp-server`, `zan-mcp-server`, and two that listen on HTTP while the stdio client waits
  (`mcp-server` on `0.0.0.0:4333` with no auth and ACAO `*`; `shadcn-mcp` on `*:3176`; both
  already described in `NOTES/timeout-verdict-or-crash.md`).
- **Third timeout re-verdict — 9 more `timeout` rows written back (`LEDGER.md`, `LEDGER.zh-CN.md`,
  `data/ledger.csv`, `data/ledger.json`; evidence `data/timeout_reprobe11.json`).** The 12 heaviest
  remaining npm `timeout` rows were re-run with a 90-second window (`@sap/mdk-mcp-server`,
  `@phantom/mcp-server`, `@kolbo/mcp` skipped as known dead ends). Three became `clean`:
  `mcp-qwen-cli` (3 tools), `converse-mcp-server` (4), `@superblocksteam/mcp-server` (74), +17,760
  downloads/week. Five became `won't start`: `@reaatech/media-pipeline-mcp-server` (exits rc=0,
  no output), `@smartbear/mcp` (npm install fails — notarget `@amplitude/analytics-core@2.69.0`,
  the subject of upstream issue #829), `@auth0/auth0-mcp-server` (exits rc=1 printing `init`
  commands), `brightspace-mcp-server` (exits rc=1, stderr empty), `@codemem/mcp` (exits rc=1:
  database schema not initialized), +75,742/week. One became `needs_credentials`:
  `@benborla29/mcp-server-mysql` (answers `initialize`, then exits rc=1 before `tools/list`, bare
  or with dummy `MYSQL_*` env), +24,133/week. `clean` 533 → **536**, `won't start` 175 → **180**,
  `needs_credentials` 177 → **178**, `timeout` 40 → **31** (85,285/week), untested 392 → **389**
  (39.7%; 7,789,611/week, 16.7%). `finding` 25, `by_design` 30 and `does not exist` 1 unchanged.
  `@lumeo_hq/openbooks-mcp` (deprecated, merged into `@lumeo_hq/openbooks`),
  `@ankimcp/anki-mcp-server` and `@memberjunction/ai-mcp-server` stayed `timeout` at 90 s.
- **Second timeout re-verdict — 6 more `timeout` rows written back (`LEDGER.md`, `LEDGER.zh-CN.md`,
  `data/ledger.csv`, `data/ledger.json`; evidence `data/timeout_reprobe10.json`).** Twelve of the
  remaining 46 `timeout` rows were re-run with a 90-second window. Five became `clean`:
  `@codacy/codacy-mcp` (4 tools), `@confluentinc/mcp-confluent` (6), `renovate-mcp` (19),
  `@testingbot/mcp-server` (71), `@workday/canvas-kit-mcp` (12), +11,816 downloads/week combined.
  One became `by_design`: `puppeteer-mcp-server` (8 tools; `puppeteer_navigate` trips
  `net.ssrf_localhost`, the job of a browser-automation server, same call as
  `@agent-infra/mcp-server-browser`), +2,491/week. `clean` 528 → **533**, `by_design` 29 → **30**,
  `timeout` 46 → **40**, untested 398 → **392**. `finding` 25, `needs_credentials` 177,
  `won't start` 175 and `does not exist` 1 are unchanged. Six still time out at 90 s
  (`@aleph-alpha/lib-mcp`, `@arabold/docs-mcp-server`, `mcp-mermaid`, `appium-mcp-server`,
  `easyeda-mcp-pro`, and `@socketsecurity/mcp`, which exits rc=1 with empty stderr and is left
  as `timeout` in the ledger). Total rows and listed downloads (46,551,579/week) unchanged; the
  untested bucket now carries 7,807,371/week (16.8%).
- **Ledger re-verdict — 48 `timeout` rows written back (`LEDGER.md`, `LEDGER.zh-CN.md`,
  `data/ledger.csv`, `data/ledger.json`).** Of the 94 rows re-run, the ones the re-run changed
  are now the ledger verdict: `clean` 509 → **528** (+19, 34,341 downloads/week),
  `finding` 24 → **25** (medium 14 → **15**: `@push-based/angular-toolkit-mcp`,
  `proto.unknown_tool` — an unknown tool comes back as a result with a double-wrapped content
  payload, outer `isError: false`, inner `isError: true`), `needs_credentials` 165 → **177**
  (+12), `won't start` 159 → **175** (+16: 14 early exits plus 2 that are not MCP servers —
  `playwright-mcp-server`, `toolgate-mcp`), `timeout` 94 → **46**, untested 418 → **398**.
  `by_design` 29 and `does not exist` 1 are unchanged. Rows that still time out (44 timeout +
  2 wrapper-cap) are untouched. New evidence: `findings/push-based__angular-toolkit-mcp.check.json`.
- **`client.py` — a dead server is now reported as `server exited while waiting for <method> (rc=N)`
  instead of `timeout waiting for <method>`.** `StdioClient.request()` used to block in
  `queue.Queue.get()` until the whole deadline and then raise a timeout without re-checking the
  process. A package that never starts a server (`uvx django-mcp-server` → `Package
  django-mcp-server does not provide any executables.`, rc=1) was therefore recorded as
  `timeout` after the full wait. The wait now polls in 0.25 s slices, drains any already-queued
  reply, and raises as soon as the process is gone. Same command now returns in 0.5 s with
  `rc=1`; a server that answers `initialize` and then exits still answers correctly. No
  published number changes here.

- **`data/timeout_reprobe*.json` — all 94 ledger `timeout` rows re-run and written out.**
  The rows (717,784 downloads/week) were re-run 2026-12-26 with the fast-exit client, in nine
  batches: 19 clean, 26 exited non-zero, 44 still time out, 2 hit the wrapper cap, 2 are not
  MCP servers and 1 is a finding. Files: `timeout_reprobe.json` and `timeout_reprobe2.json`
  … `timeout_reprobe9.json`. The write-back into the ledger landed the same day — see the
  next entry.
- **`data/pypi_timeout_gaps.json` — the six PyPI `timeout` gaps re-probed.** One is clean on a
  60 s window (`ose-knowledge-mcp`), one completes `initialize` with `mcp<2` pinned
  (`mcp-server` 0.1.4, 4 tools), one exits rc=1 with a deprecation notice (`logfire-mcp`
  0.9.0) and three ship no executable (`databricks-mcp`, `django-mcp-server`,
  `unifi-mcp-shared`). Only `ose-knowledge-mcp` is written back into the ledger in this pass
  (clean, 6 tools); `data/pypi_coverage.json` totals and verdicts are unchanged.

## 0.1.1 — 2026-12-25

- **`data/pypi_coverage.json` — verdict for 7 override packages, in `unprobed` and `by_verdict`.**
  They were recorded as `not_in_ledger` while `gap_kind` already said `timeout` (5:
  `logfire-mcp`, `mcp-server`, `django-mcp-server`, `databricks-mcp`, `unifi-mcp-shared`)
  or `not_a_server` (2: `cisco-ai-mcp-scanner`, `fast-agent-mcp`). A package that was looked
  at and did not yield a server is not "not in the ledger". `pypi_coverage.py` now writes
  the actual outcome in both places. `by_verdict`: `not_in_ledger` 26 / 219,429,893 →
  19 / 219,111,846; `timeout` 1 / 1,453 → 6 / 270,532; `not_a_server` new 2 / 48,968.
  `probed_*`, `unprobed_breakdown` and every total are unchanged (top 83 = 224,461,200/week;
  probed 41 / 49.4% / 2.0% of downloads).
- **`data/top_coverage.json` — verdict for `@transcend-io/mcp-server-base` (22,554/week).**
  Same issue: `not_in_ledger` next to `gap_kind: library_no_bin`. `top_coverage.py` now maps
  it to `not_a_server`. `by_verdict` changes from `not_in_ledger: 1 / 22,554` to
  `not_a_server: 1 / 22,554`; `probed_*`, `unprobed` count and `unprobed_breakdown` are
  unchanged (top 100 = 21,308,037/week; probed 77 / 77.0% / 80.3% of downloads; unprobed 23).
- **`mcp_server.py` — `download_rank_gap`** now prints `(verdict: timeout)` instead of
  `(ledger: timeout)` for unprobed rows, matching what the field actually is.
- **Packaging** — `pyproject.toml` version follows `serverInfo` (0.1.1).

## 0.1.0

- `mcpsmelt-mcp` as a read-only stdio server with seven tools: `ledger_summary`,
  `lookup_server`, `search_servers`, `list_findings`, `get_evidence`, `transport_surface`,
  `download_rank_gap`.
- Wheel ships `data/ledger.json`, `data/transport_surface.json`, `data/top_coverage.json`,
  `data/pypi_coverage.json`, `data/evidence_pack.json` and `findings/`; `--selftest` covers
  the JSON-RPC handshake without a client.
