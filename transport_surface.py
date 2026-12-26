#!/usr/bin/env python3
"""Summarise the transport audit: which HTTP-capable MCP servers bind where,
whether they ask for a credential, and whether they check Host/Origin.

Every record is a curated reading of a saved transcript under findings/,
with the overall ledger verdict cross-checked against data/ledger.csv at build time.

Run: python3 transport_surface.py  ->  data/transport_surface.json
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEDGER = ROOT / "data" / "ledger.csv"
OUT = ROOT / "data" / "transport_surface.json"

# listen: what the process actually bound during the audit.
# auth: "none" = initialize answered with no credential; "credential_required"
#       = refuses or rejects without one; "opt_in" = only if a token flag is set.
# host_origin_guard: what happened when Host/Origin named a foreign host.
# cors: Access-Control-Allow-Origin behaviour seen.
R = [
    dict(server="@modelcontextprotocol/server-pdf", ecosystem="npm", version=None,
         listen="0.0.0.0:3001", auth="none", host_origin_guard="none recorded",
         cors="Access-Control-Allow-Origin: *",
         evidence="findings/server-pdf.transport.txt"),
    dict(server="infy-mcp-playwright", ecosystem="npm", version="1.1.19",
         listen="*:3000 (all interfaces)", auth="none",
         host_origin_guard="none", cors="not recorded",
         note="npm bin starts an Express app on all interfaces and never speaks MCP over stdio; POST /run-test drives a browser",
         evidence="findings/infy-mcp-playwright.transport.txt"),
    dict(server="@larksuiteoapi/lark-mcp", ecosystem="npm", version="0.5.1",
         listen="127.0.0.1:18915 (opt-in `-m streamable`)", auth="none",
         host_origin_guard="none: foreign Host + Origin -> 200 initialize and 19 tools",
         cors="no ACAO header granted",
         evidence="findings/lark-mcp.transport.txt"),
    dict(server="threejs-devtools-mcp", ecosystem="npm", version="0.5.0",
         listen="*:19422 (default 9222, or ephemeral when taken)", auth="none",
         host_origin_guard="none: foreign Host/Origin accepted, WebSocket upgrade 101",
         cors="Access-Control-Allow-Origin: * (/bridge.js)",
         evidence="findings/threejs-devtools-mcp.transport.txt"),
    dict(server="nextcloud-mcp-server", ecosystem="pypi", version=None,
         listen="0.0.0.0:9090 (Prometheus metrics endpoint; MCP app itself on 127.0.0.1:8000)",
         auth="none", host_origin_guard="none recorded", cors="not recorded",
         evidence="findings/nextcloud-mcp-server.transport.json, findings/nextcloud-mcp-server.metrics.txt"),
    dict(server="agentation-mcp", ecosystem="npm", version=None,
         listen="*:4747", auth="none",
         host_origin_guard="guard: non-loopback -> 403 Remote access is disabled; foreign Origin -> 403",
         cors="no wildcard observed",
         evidence="findings/agentation-mcp.transport.json"),
    dict(server="@llmindset/hf-mcp-server", ecosystem="npm", version=None,
         listen="*:3000", auth="none",
         host_origin_guard="guard: Host allowlist (localhost/127.0.0.1) -> 403 otherwise",
         cors="no ACAO header",
         evidence="findings/hf-mcp.transport.json"),
    dict(server="@bytebase/dbhub", ecosystem="npm", version="2.4.0",
         listen="0.0.0.0:18911 (opt-in --transport http; both bind and no-auth printed at startup)",
         auth="none", host_origin_guard="guard: foreign Host -> 403, foreign Origin -> 403, preflight -> 403",
         cors="Access-Control-Allow-Origin: http://localhost only",
         evidence="findings/bytebase-dbhub.transport.txt"),
    dict(server="firecrawl-mcp", ecosystem="npm", version="3.47.0",
         listen="127.0.0.1:18913", auth="credential_required",
         host_origin_guard="guard: allowlist (FIRECRAWL_MCP_ALLOWED_HOSTS)",
         cors="echoes allowed origin, not *",
         evidence="findings/firecrawl-mcp.transport.txt"),
    dict(server="@launchdarkly/mcp-server", ecosystem="npm", version="0.7.2",
         listen="127.0.0.1:18914", auth="credential_required (--auth-token required for non-loopback SSE)",
         host_origin_guard="not applicable", cors="not recorded",
         evidence="findings/launchdarkly-mcp.transport.txt"),
    dict(server="@letoribo/mcp-graphql-enhanced", ecosystem="npm", version="5.5.1",
         listen="127.0.0.1:6274 by default; PORT set -> 0.0.0.0 with no auth (warned at startup)",
         auth="none (default loopback); none on 0.0.0.0 variant",
         host_origin_guard="guard on loopback: foreign Host -> 403, foreign Origin -> 403, preflight -> 403; not enforced on 0.0.0.0 bind",
         cors="no ACAO header on loopback",
         evidence="findings/mcp-graphql-enhanced.transport.txt"),
    dict(server="@playwright/mcp", ecosystem="npm", version="0.0.88",
         listen="127.0.0.1:18910", auth="none",
         host_origin_guard="guard: Host allowlist -> 403 for foreign Host",
         cors="no ACAO header; foreign preflight -> 400",
         evidence="findings/playwright-mcp.transport.txt"),
    dict(server="mcpo", ecosystem="pypi", version="0.0.23",
         listen="127.0.0.1:18781", auth="none",
         host_origin_guard="none recorded",
         cors="reflects any Origin with Allow-Credentials: true (default --cors-allow-origins '*')",
         evidence="findings/mcpo.transport.txt, findings/mcpo.transport.json"),
    dict(server="mcp-proxy", ecosystem="npm", version="6.11.8",
         listen="*:8012 (README: --host default '::')", auth="none",
         host_origin_guard="none", cors="Access-Control-Allow-Origin: *",
         note="stdio->HTTP gateway; README documents host default, permissive CORS and optional --apiKey",
         evidence="findings/gateway-mcp-proxy.transport.json"),
    dict(server="supergateway", ecosystem="npm", version="4.5.0",
         listen="*:8013 (SSE mode also binds *:8011)", auth="none",
         host_origin_guard="none", cors="not recorded",
         note="stdio->HTTP/SSE gateway; README says 'port 8000 on every interface', --host 127.0.0.1 or --apiKey",
         evidence="findings/gateway-supergateway.transport.json"),
    dict(server="mcp-proxy", ecosystem="pypi", version=None,
         listen="127.0.0.1:18777", auth="none",
         host_origin_guard="not recorded", cors="no CORS by default (ledger)",
         note="separate project from the npm mcp-proxy; --host defaults to 127.0.0.1, optional --auth-bearer-token",
         evidence="findings/mcp-proxy-pypi.transport.json"),
    dict(server="markitdown-mcp", ecosystem="pypi", version=None,
         listen="127.0.0.1:3001", auth="none",
         host_origin_guard="not recorded", cors="not recorded",
         evidence="findings/markitdown-mcp.transport.json"),
    dict(server="mcp-server", ecosystem="npm", version="0.0.9",
         listen="0.0.0.0:4333", auth="none",
         host_origin_guard="none: foreign Host + Origin accepted (initialize answered, tools/list -> -32601)",
         cors="Access-Control-Allow-Origin: *",
         note="HTTP-only: never completes a stdio handshake; README says 'Will run the server on port 4333' and 'CORS enabled' but not that it binds all interfaces with no auth; upstream sandy-mount/mcp-server#4",
         evidence="findings/mcp-server.transport.json"),
    dict(server="shadcn-mcp", ecosystem="npm", version="1.0.0",
         listen="*:3176", auth="not an MCP endpoint (POST /, /mcp, /sse, /messages, /health -> 404)",
         host_origin_guard="not recorded", cors="not recorded",
         note="prints 'Server is running on port 3176' and a /health URL; only the all-interface bind was observed; ledger verdict stays timeout (stdio never handshakes)",
         evidence="findings/shadcn-mcp.transport.json"),
    dict(server="outline-mcp-server", ecosystem="npm", version="5.8.5",
         listen="127.0.0.1:6060", auth="none (env OUTLINE_API_KEY is the credential; without it -> 500 API key required)",
         host_origin_guard="none: foreign Host + Origin -> 200 initialize",
         cors="no ACAO header; OPTIONS -> 404",
         note="HTTP by default; with OUTLINE_API_KEY set the /mcp endpoint answers initialize without any inbound credential and ignores Host/Origin -> finding (low), same shape as lark-mcp; no CORS header so a browser cannot read the response",
         evidence="findings/outline-mcp-server.transport.txt"),
    dict(server="@aventurevc/mcp-server", ecosystem="npm", version="0.8.690",
         listen="127.0.0.1:3333", auth="required (Authorization: Bearer API key; no credential or X-API-Key -> 401 with WWW-Authenticate: Bearer; dummy key -> 503 from upstream validation)",
         host_origin_guard="guard: foreign Origin -> 403 (\"accepts loopback browser origins only\"), foreign Host alone -> 401 before any MCP handling",
         cors="no ACAO header on any response; OPTIONS -> 405; Vary: Origin, only Access-Control-Expose-Headers present",
         note="positive sample: loopback default with --host flag documented as opt-in, inbound Bearer auth required, loopback-only browser Origin allowlist, and the server deletes its own credential env var after reading it",
         evidence="findings/aventurevc-mcp-server.transport.txt, findings/aventurevc-mcp-server.transport.json"),
    dict(server="@ivotoby/openapi-mcp-server", ecosystem="npm", version="1.18.0",
         listen="127.0.0.1:3457 (opt-in --transport http; default port 3000)", auth="none (initialize answered)",
         host_origin_guard="guard broken: Origin allowlist (localhost/127.0.0.1) -> 403, but missing return crashes the process (ERR_HTTP_HEADERS_SENT, exit 1); foreign Host alone -> 200",
         cors="no ACAO header; OPTIONS -> 405 (loopback Origin)",
         note="finding: any request with a non-loopback Origin (POST or OPTIONS preflight) kills the local HTTP-mode server; upstream ivo-toby/mcp-openapi-server#117",
         evidence="findings/ivotoby-openapi-mcp-server.transport.txt, findings/ivotoby-openapi-mcp-server.guard.py"),
    dict(server="tiny-http-mcp-server", ecosystem="npm", version="0.1.142",
         listen="127.0.0.1:3000 (/mcp); non-loopback interface: connection refused", auth="none (initialize answered)",
         host_origin_guard="guard: Host allowlist -> 403 host_not_allowed; Origin allowlist -> 403 origin_not_allowed for every Origin, loopback localhost origins included; OPTIONS preflight -> 403",
         cors="no ACAO on an Origin-only 403; a foreign Host + Origin 403 echoes that Origin in Access-Control-Allow-Origin (403 only, no data)",
         note="positive guardrail sample, HTTP-only server on loopback; was uninstallable at 0.1.138 and fixed upstream (poe-code#805), re-audited at 0.1.142",
         evidence="findings/tiny-http-mcp-server.transport.txt, findings/tiny-http-mcp-server.guard.py"),
    dict(server="mcp-teams", ecosystem="npm", version="0.4.0",
         listen="127.0.0.1:47393 (WebSocket bridge opened alongside stdio; prints its own ws:// URL); non-loopback interface: connection refused",
         auth="required for the bridge (pairing token + HMAC proof: no-Origin WS or chrome-extension:// Origin -> 101 + challenge nonce, hello without token -> closed 'bad token'); stdio itself requires none",
         host_origin_guard="guard: any web Origin (localhost:8080, evil.example, https) -> 401 Unauthorized at upgrade; rebind Host + rebind Origin -> 401",
         cors="not applicable (WebSocket; no HTTP CORS headers; plain GET / -> 426 Upgrade Required)",
         note="positive guardrail sample #2: stdio server that also opens a loopback bridge, with an extension-Origin allowlist, pairing token + HMAC proof; Host alone (no Origin) -> 101, non-browser only",
         evidence="findings/mcp-teams.transport.txt, findings/mcp-teams.guard.py"),
    dict(server="@upstash/context7-mcp", ecosystem="npm", version="4.9.20",
         listen="*:18925 (opt-in `--transport http`; no `--host` flag, `app.listen(port)`); also 127.0.0.1:9464 (Prometheus metrics, loopback); non-loopback interface 169.254.115.170:18925 reachable",
         auth="credential_required (presence check only: no credential -> 401 + WWW-Authenticate Bearer; any non-empty Bearer / X-API-Key passes initialize and tools/list (2 tools), the key is validated by the Context7 API on data calls — dummy key -> tool error)",
         host_origin_guard="none: foreign Origin (evil.example, localhost:8080) -> 200 initialize with dummy Bearer; rebind Host -> 200; OPTIONS preflight -> 200",
         cors="Access-Control-Allow-Origin: * on every response (including 401); ACA-Headers allow Authorization and MCP-*; preflight 200",
         note="HTTP is opt-in (stdio is the default). The gate rejects an empty credential but accepts any string at the boundary; data calls need a valid Context7 key, so a web page reaches only initialize / tools/list (2 static tools). No Host/Origin check",
         evidence="findings/context7-mcp.transport.txt, findings/context7-mcp.guard.py"),
    dict(server="netsapiens-mcp", ecosystem="npm", version="3.5.0",
         listen="0.0.0.0:18926 (opt-in `MCP_TRANSPORT=http`; default host in code `env.MCP_HOST || '0.0.0.0'`); non-loopback interface 169.254.116.229:18926 reachable",
         auth="credential_required (real token check: `/mcp` POST/GET/DELETE with no credential -> 401 + WWW-Authenticate Bearer; a dummy Bearer is rejected too -> 401 `Invalid access token`); `/health` (mode, version, authMode, store) and `/.well-known/oauth-protected-resource/mcp` are unauthenticated 200",
         host_origin_guard="none: no Host/Origin check; OPTIONS preflight from Origin http://evil.example -> 204; requests with a foreign Origin or a rebind Host still hit the 401 token gate",
         cors="Access-Control-Allow-Origin: * on every response (incl. 401 and /health); ACA-Headers allow Authorization and mcp-*; preflight 204",
         note="HTTP mode is opt-in (stdio is the default; stdio needs NETSAPIENS_API_URL + a token). In HTTP token mode the MCP endpoint validates a real token on every method; the only unauthenticated surfaces are /health (deployment metadata) and the OAuth discovery document. No Host/Origin check and wildcard CORS by default (MCP_CORS_ORIGIN overrides)",
         evidence="findings/netsapiens-mcp.transport.txt, findings/netsapiens-mcp.guard.py"),
    dict(server="dbt-mcp", ecosystem="pypi", version="2.10.4",
         listen="127.0.0.1:8000 (opt-in `MCP_TRANSPORT=streamable-http`; FastMCP defaults are hard-coded, FASTMCP_HOST/PORT env are ignored); non-loopback interface: connection refused",
         auth="none (initialize answered and tools/list returns 39 tools with no credential; cluster tool calls need DBT_HOST)",
         host_origin_guard="guard: foreign Origin http://evil.example -> 403 `Invalid Origin header` (also on OPTIONS preflight); rebind Host -> 421 `Misdirected Request`; loopback Origin http://localhost:3000 and Host localhost:9999 accepted",
         cors="no ACAO header on any response",
         note="positive guardrail sample #3: HTTP is opt-in (stdio is the default), the listener is loopback-only (`127.0.0.1:8000`), and the Python SDK's DNS-rebinding protection is on by default with a loopback Host allowlist (127.0.0.1 / localhost) and loopback-only Origin allowlist. The HTTP endpoint itself has no inbound auth and relies on the loopback bind; no CORS headers are sent",
         evidence="findings/dbt-mcp.transport.txt, findings/dbt-mcp.guard.py"),
    dict(server="mongodb-mcp-server", ecosystem="npm", version="3.6.0",
         listen="127.0.0.1:3000 (opt-in `--transport http`; `--httpHost 0.0.0.0` refuses to start without `--dangerousHostBinding`); non-loopback interface: connection refused",
         auth="none (initialize answered and tools/list returns 27 tools with no credential; database tool calls need a connection string)",
         host_origin_guard="none at the HTTP layer: foreign Origin http://evil.example -> 200 initialize; rebind Host -> 200; OPTIONS preflight -> 200. The guard sits at the bind step: `--httpHost 0.0.0.0` without `--dangerousHostBinding` exits 1 with an explicit refusal",
         cors="no ACAO header on any response",
         note="positive guardrail sample #4: HTTP is opt-in (stdio is the default), the listener defaults to 127.0.0.1:3000, and the process refuses a non-loopback bind unless `--dangerousHostBinding` is passed. No Host/Origin check and no CORS headers; optional `--httpHeaders` adds a custom request-header check",
         evidence="findings/mongodb-mcp-server.transport.txt, findings/mongodb-mcp-server.guard.py"),
    dict(server="@azure/mcp", ecosystem="npm", version="4.0.0-beta.14",
         listen="127.0.0.1:5000 + [::1]:5000 (opt-in `server start --transport http`; setting the standard Kestrel env var ASPNETCORE_URLS=http://0.0.0.0:5099 overrides the loopback default and binds all interfaces, with no refusal)",
         auth="credential_required (real bearer check: POST / with no token -> 401 + WWW-Authenticate: Bearer resource_metadata=...; fake Bearer -> 401; the OAuth protected-resource metadata document is served 200 without a token; auth is only turned off by the explicit `--dangerously-disable-http-incoming-auth` flag, after which initialize -> 200 and tools/list -> 70 tools)",
         host_origin_guard="none: foreign Origin -> 401 (the token check, not an Origin guard), rebound Host -> 401 and the challenge echoes the attacker Host in resource_metadata; OPTIONS preflight -> 204. The guard is the bearer check on every request, and it stays on when the env override binds 0.0.0.0 (non-loopback POST -> 401)",
         cors="Access-Control-Allow-Origin: * on responses that carry an Origin (401 and preflight 204 with Allow-Methods: POST); header-only bearer, no cookies",
         note="positive sample #5: HTTP is opt-in (stdio is the default), defaults to loopback:5000, and demands a Microsoft Entra bearer token on every request (401 + OAuth protected-resource metadata); binding all interfaces via ASPNETCORE_URLS still answers 401 to a non-loopback caller. No Host/Origin validation, and wildcard CORS is harmless for a header-only bearer, but the standard Kestrel env var is all it takes to leave loopback",
         evidence="findings/azure-mcp.transport.txt, findings/azure-mcp.guard.py"),
    dict(server="@cnbcool/mcp-server", ecosystem="npm", version="0.6.7",
         listen="*:3000 (second bin `cnb-mcp-streamable`; `app.listen(3000)` names no host, APP_PORT changes only the port); non-loopback interface: reachable",
         auth="none (initialize answered and tools/list returns 40 tools with no credential; tools/call is forwarded to the CNB API and fails there 401; a token sent at initialize is forwarded per session; with none sent, the server falls back to its own API_TOKEN/CNB_TOKEN env for every request — see note)",
         host_origin_guard="none: foreign Origin http://evil.example -> 200 initialize; rebound Host -> 200; OPTIONS preflight -> 200 (Allow: DELETE, GET, HEAD, POST, no ACAO)",
         cors="no ACAO header on any response",
         note="all-interface default with no inbound auth. Two bins ship: the documented `cnb-mcp-stdio` (stdio probing clean) and `cnb-mcp-streamable`, an Express app that gates nothing. If the process is started with API_TOKEN in the environment (what the README's stdio config tells you to set), every request that arrives without an Authorization header gets that token forwarded to the CNB API — an open relay to the operator's CNB account (verified with a local capture listener on API_BASE_URL). Upstream is on cnb.cool, not GitHub; no report filed yet.",
         evidence="findings/cnbcool-mcp-server.transport.txt, findings/cnbcool-mcp-server.guard.py"),
    dict(server="@trycompai/mcp-server", ecosystem="npm", version="0.7.25",
         listen="127.0.0.1:2718 (opt-in `mcp-server serve`, the default port; non-loopback: connection refused); `--host 0.0.0.0` binds all interfaces and then every POST /mcp needs an apikey header",
         auth="none on the loopback default (initialize answered and tools/list returns 491 tools with no credential; a tools/call forwards the request's apikey header to the CompAi API, which rejects a dummy key with 401 `Invalid or expired API key`); on a non-loopback --host or with --disable-static-auth a missing apikey header gets 401 `An apikey request header is required` (presence check: any non-empty apikey header passes initialize, and is forwarded upstream instead of the CLI --apikey, which is only leant to loopback clients)",
         host_origin_guard="guard: foreign Origin http://evil.example -> 403 `Origin not allowed` on every bind (even with an apikey header); on the loopback bind the SDK also rejects a rebound Host: rebind.evil.example -> 403 `Invalid Host`; on the 0.0.0.0 bind the SDK Host check is off (rebound Host + apikey -> 200, and the server logs a 'without DNS rebinding protection' warning at start) but the Origin guard and the apikey header requirement hold",
         cors="loopback origins only: Origin http://localhost:5173 -> ACAO echoes it; a foreign Origin gets no ACAO; OPTIONS preflight -> 204",
         note="positive sample #6 (and the strongest guard shape so far): HTTP is opt-in (stdio is `start`), the bind is loopback:2718 by default, a foreign Origin is refused on every bind, the loopback bind gets the SDK DNS-rebinding Host check, and moving to 0.0.0.0 makes an apikey header mandatory on every request while the Origin guard stays on. The CLI --apikey is only leant to loopback clients; the HTTP layer's apikey header is a presence check and the CompAi API validates the key (dummy key -> 401 Invalid or expired API key).",
         evidence="findings/trycompai-mcp-server.transport.txt, findings/trycompai-mcp-server.guard.py"),
    dict(server="postgres-mcp", ecosystem="pypi", version="0.4.0",
         listen="127.0.0.1:8000 (opt-in `--transport streamable-http`; 31 s of DB retry before the port opens; `--streamable-http-host 0.0.0.0` widens the bind but the Host allowlist stays loopback-only unless `--allowed-hosts` is passed)",
         auth="none (initialize answered and tools/list returns 9 tools with no credential; data tools need a real Postgres)",
         host_origin_guard="guard: foreign Origin http://evil.example -> 403 `Invalid Origin header`; rebind Host -> 421 `Invalid Host header`; both still enforced with `--streamable-http-host 0.0.0.0` (non-loopback IP + its Host -> 421; loopback names on any port -> 200)",
         cors="no ACAO header on any response",
         note="strongest guard shape so far: opt-in HTTP, loopback default, an Origin allowlist and a Host allowlist that both hold when the bind is widened; no inbound credential on the MCP endpoint and no CORS header",
         evidence="findings/postgres-mcp.transport.txt, findings/postgres-mcp.guard.py"),
    dict(server="@modelcontextprotocol/server-everything", ecosystem="npm", version="2026.8.31",
         listen="*:3001 by default (`PORT` overrides; stdio is the default transport, `streamableHttp` and `sse` are explicit subcommands; `app.listen(PORT)` passes no host, so both modes bind every interface)",
         auth="none (initialize answered and tools/list returns 13 tools with no credential in `streamableHttp`; the `sse` mode hands out a session on the first GET with no credential)",
         host_origin_guard="none: foreign Origin http://evil.example -> 200, rebound Host rebind.evil.example:8000 -> 200, non-loopback IP:PORT -> 200 (streamableHttp and sse alike); no Host or Origin validation in the source",
         cors="Access-Control-Allow-Origin: * on every response including errors; OPTIONS preflight -> 204 with ACAM=GET,POST,DELETE and ACAH=content-type,mcp-protocol-version; source comment: origin: \"*\", // use \"*\" with caution in production",
         note="by design for a test server, recorded because it is the official reference server (300,865/week) and the code readers copy: HTTP is opt-in, but once chosen it binds all interfaces with no auth, answers any Origin and any Host, and sends ACAO * — the code itself says use '*' with caution in production. In sse mode a POST /message with an unknown sessionId gets no response at all (the request hangs until the client times out)",
         evidence="findings/server-everything.transport.txt, findings/server-everything.guard.py"),
    dict(server="kubernetes-mcp-server", ecosystem="npm", version="0.2.0",
         listen="0.0.0.0:8000 by default when HTTP mode is on (`port = \"8000\"` in the TOML config; docs/configuration.md gives default `bind_address` of `0.0.0.0`), non-loopback interface 169.254.114.81:8000 reachable; with `bind_address = \"127.0.0.1\"` the socket is 127.0.0.1:8000 and the non-loopback IP gets connection refused",
         auth="none (initialize answered and tools/list returns 20 tools with no credential on loopback and via the non-loopback IP; HTTP mode starts with a dummy kubeconfig that has any current-context — tool calls then fail with isError:true `connection refused`; OAuth is opt-in via `require_oauth`)",
         host_origin_guard="none over non-loopback: on a loopback accept a rebound Host rebind.evil.example:8000 -> 403 `Forbidden: invalid Host header`, but via the non-loopback IP the same Host -> 200 (the go-sdk DNS-rebinding check runs only when the accept address is loopback; docs/configuration.md says so); foreign Origin http://evil.example -> 200 in both runs",
         cors="no ACAO header on any response; OPTIONS /mcp -> 405 Allow=GET, POST, DELETE",
         note="by design for an in-cluster server: HTTP mode is opt-in (`port` in TOML) and the default `bind_address` is `0.0.0.0` (issues #1276/#1280 added the field and the warning it logs: `HTTP server is listening on all interfaces without TLS or authentication, consider setting bind_address to 127.0.0.1, enabling TLS, or enabling OAuth`); `/healthz`, `/stats` (tool-call counters) and `/metrics` answer with no credential; unknown tool -> JSON-RPC -32602 `unknown tool ...` and tool errors -> isError:true (protocol clean). A laptop user who sets `port = \"8000\"` gets an unauthenticated listener on every interface with only that log warning",
         evidence="findings/kubernetes-mcp-server.transport.txt, findings/kubernetes-mcp-server.guard.py"),
    dict(server="freee-mcp", ecosystem="npm", version="0.43.0",
         listen="*:PORT (probe used PORT=3999; `freee-remote-mcp` calls `app.listen(port)` with no host and the bundle reads no HOST / bind-address variable, only PORT); non-loopback IP 169.254.114.81:3999 reachable (401 without a token)",
         auth="credential_required (real HS256 bearer check on every /mcp request: no token -> 401 + WWW-Authenticate: Bearer ... resource_metadata=.../oauth-protected-resource/mcp, scope=\"mcp:read mcp:write\"; malformed token -> 401 Malformed token; wrong HS256 secret -> 401 Invalid token signature; wrong iss -> 401; missing claims -> 401; a token signed with the configured JWT_SECRET (>=32 chars enforced at startup) and sub/scope/client_id claims is accepted: initialize 200 text/event-stream, serverInfo freee 0.43.0, protocol 2025-06-18, tools/list -> 15 tools, 0 empty descriptions; oracle tools/call freee_server_info answers from the dummy token, real freee calls need the freee OAuth login; RFC 9728 /.well-known/oauth-protected-resource/mcp -> 200, /.well-known/oauth-authorization-server -> 200)",
         host_origin_guard="none (no Host/Origin guard): foreign Origin http://evil.example -> 401, rebound Host rebind.evil.example -> 401, non-loopback IP -> 401 — all answered by the bearer check on every request, not an Origin guard",
         cors="preflight OPTIONS /mcp with Origin http://evil.example -> 204 Allow-Methods: GET,POST,DELETE, Allow-Headers: authorization/content-type/Mcp-Session-Id/..., no Access-Control-Allow-Origin for the foreign origin (Vary: Origin); /.well-known/oauth-protected-resource/mcp sends Access-Control-Allow-Origin: *",
         note="a deployment server, not a local stdio bridge: the remote bin `freee-remote-mcp` refuses to start without a 32+ char JWT_SECRET, FREEE_CLIENT_ID/SECRET and a reachable Redis, binds plain HTTP on all interfaces (no TLS option, no bind-address env — it expects a proxy in front) and demands a Bearer JWT signed HS256 with JWT_SECRET on every /mcp request. One blemish: a token whose alg is not HS256 (alg=none or RS256) gets HTTP 500 {\"error\":\"server_error\"} instead of 401 invalid_token, because those JOSE errors are not mapped to the 401 path; HS256 failures all return 401 with correct error codes. Reported upstream: freee/freee-mcp#559",
         evidence="findings/freee-mcp.transport.txt, findings/freee-mcp.guard.py"),
    dict(server="backlog-mcp-server", ecosystem="npm", version="0.26.1",
         listen="127.0.0.1:3333 by default (`--transport http` is opt-in; `--http-host` defaults to 127.0.0.1, `--http-port` to 3333; the non-loopback IP 169.254.114.81:3333 gets connection refused); opt-in `--http-host 0.0.0.0` puts the socket on 0.0.0.0:3334 and the non-loopback IP then reaches it",
         auth="none (no bearer check in HTTP mode unless OAuth is configured via BACKLOG_OAUTH_CLIENT_ID/SECRET; with dummy BACKLOG_DOMAIN/BACKLOG_API_KEY the server starts, initialize answers 200 text/event-stream serverInfo backlog 0.26.1 protocol 2025-06-18 with no credential and tools/list returns 69 tools, 0 empty descriptions; tool calls with the dummy key fail isError:true; unknown tool -> JSON-RPC -32602 `Tool ... not found`; bad JSON -> HTTP 400 -32700; other paths -> 404; OAuth routes are opt-in)",
         host_origin_guard="guard (default loopback bind): rebound Host rebind.evil.example:3333 -> 403 `Invalid Host: rebind.evil.example`, foreign Origin http://evil.example -> 403 `Invalid Origin: evil.example` (also on OPTIONS preflight); 127.0.0.1 Host and http://localhost:3333 Origin accepted; with `--http-host 0.0.0.0` and no --http-allowed-hosts the source only logs a warning and applies no Host/Origin validation — rebound Host -> 200, foreign Origin -> 200, non-loopback IP -> 200 with tools/list",
         cors="no Access-Control-Allow-Origin on any response; preflight OPTIONS /mcp with Origin http://evil.example -> 403 `Invalid Origin: evil.example`",
         note="a clean default: HTTP is opt-in, binds 127.0.0.1, and enforces Host + Origin validation via @modelcontextprotocol/hono (a foreign Host or Origin -> 403), protocol errors are correct (-32602 unknown tool, -32700 parse error, isError:true on tool failure). The one gap is the opt-in `--http-host 0.0.0.0` path: without --http-allowed-hosts/--http-allowed-origins the guard branches (isLocalhostBind) no longer match, so only a startup warning remains and any Host/Origin is answered 200. Documented as a positive example, not reported upstream",
         evidence="findings/backlog-mcp-server.transport.txt, findings/backlog-mcp-server.guard.py"),
]


def main() -> None:
    led = {}
    with LEDGER.open(encoding="utf8") as fh:
        for row in csv.DictReader(fh):
            led[(row["server"], row["ecosystem"])] = row

    records = []
    for r in R:
        row = led.get((r["server"], r["ecosystem"]))
        if row is None:
            raise SystemExit(f"not in ledger: {r['server']} ({r['ecosystem']})")
        rec = dict(r)
        rec["ledger_verdict"] = row["verdict"]
        rec["ledger_severity"] = row["severity"] or None
        rec["weekly_downloads"] = int(row["weekly_downloads"]) if row["weekly_downloads"] else None
        records.append(rec)

    order = {"finding": 0, "by_design": 1, "clean": 2}
    records.sort(key=lambda x: (order.get(x["ledger_verdict"], 9), -(x["weekly_downloads"] or 0)))
    counts = {}
    for x in records:
        counts[x["ledger_verdict"]] = counts.get(x["ledger_verdict"], 0) + 1
    out = {
        "method": "Manual review of saved transcripts under findings/ for MCP servers that open an HTTP port (or a bridge port) during probing; bind address, credential, Host/Origin and CORS behaviour were observed directly, not inferred from READMEs. ledger_verdict is the overall per-server verdict from data/ledger.csv.",
        "audited_servers": len(records),
        "by_ledger_verdict": counts,
        "note": "Transport exposure is judged against what the server told the user it would do. A gateway that documents listening on every interface is by_design here; a loopback-only tool that accepts a foreign Host header is a finding.",
        "servers": records,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(records)} servers, {counts}")


if __name__ == "__main__":
    main()
