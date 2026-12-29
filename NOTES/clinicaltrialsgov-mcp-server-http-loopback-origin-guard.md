# `clinicaltrialsgov-mcp-server` 2.13.1: HTTP mode binds 127.0.0.1:3010 with a loopback-only Origin guard that answers foreign Origins with 403 (4,092/week)

**Claim.** `clinicaltrialsgov-mcp-server` 2.13.1 (npm; Apache-2.0; **4,092 downloads** in the week of 2026-12-21 to 12-27, queried 2026-12-29; repo `cyanheads/clinicaltrialsgov-mcp-server`, 105 stars, 25 forks, 7 open issues, last push 2026-12-29, no SECURITY.md) is a ClinicalTrials.gov search/retrieval MCP server built on `@cyanheads/mcp-ts-core` 0.13.29. Default transport is stdio (0 listeners, 8 read-only tools, no API key needed). Opt-in `MCP_TRANSPORT_TYPE=http` listens on **`127.0.0.1`** (default port 3010) with `MCP_AUTH_MODE=none`, and the framework's Origin guard rejects any non-loopback browser `Origin` with **403 `Invalid origin. DNS rebinding protection.`** before the MCP handler runs. Clean (probed); nothing to report.

**What we ran (2026-12-29, vm linux, node v24.24.0, proxies unset, `HOME=/tmp/c296/home`, cwd `/tmp/c296/wd`).**

| check | observed |
|---|---|
| package | 2.13.1, published 2026-12-29T03:15:37Z (120 versions, first 2025-06-17); Apache-2.0; tarball 594,614 B, sha256 `8e7956f65a948d336a33778c513b4889b14069fcfd3ecada864bb1886f43fe42`, shasum `02be8ba8fcca8e361107823f8e95da3280fcac28`, 2,236,856 B unpacked, 313 files; sole runtime dep `@cyanheads/mcp-ts-core ^0.13.29` (resolved 0.13.29); bin `clinicaltrialsgov-mcp-server -> dist/index.js` |
| static defaults (framework 0.13.29) | `dist/config/index.js` L236–237: `mcpHttpPort` default `3010`, `mcpHttpHost` default `127.0.0.1`; L316 `mcpAuthMode` default `none`; `mcpAllowedOrigins` unset |
| static Origin guard | `dist/mcp-server/transports/http/httpTransport.js` L286–373: when `MCP_ALLOWED_ORIGINS` is unset, `isAdmittedOrigin(origin)` = `LOOPBACK_ORIGIN_RE` (localhost / 127.0.0.1 / [::1], any port); a request with a non-admitted `Origin` gets 403 `{"error":"Invalid origin. DNS rebinding protection."}`; requests without `Origin` pass (CLI clients). CORS falls back to `*` for those headers; `MCP_ALLOWED_ORIGINS='*'` is the documented opt-out |
| stdio run (default) | rc 0; `initialize` → `protocolVersion 2025-06-18`, `serverInfo clinicaltrialsgov-mcp-server 2.13.1`; `tools/list` → **8 tools**, all with `annotations` (`clinicaltrials_search_studies`, `_get_study_record`, `_get_study_document`, `_get_study_count`, `_get_field_values`, `_get_field_definitions`, `_get_study_results`, `_find_eligible`); 0 listeners |
| http run: `MCP_TRANSPORT_TYPE=http MCP_HTTP_PORT=7393` | `ss` 19 → 20: `LISTEN 127.0.0.1:7393`; stderr: `MCP_ALLOWED_ORIGINS is not set — CORS is wildcard for CLI clients; browser Origin headers are restricted to loopback`, `Authentication is disabled ('none' mode)`, `HTTP transport listening at http://127.0.0.1:7393/mcp` |
| ├ `GET /healthz` | 200 `{"status":"ok"}`, `access-control-allow-origin: *`, `vary: Origin` |
| ├ `POST /mcp initialize`, `Host: rebind.evil.example`, **no Origin** | 200 SSE, `serverInfo clinicaltrialsgov-mcp-server 2.13.1` (no Host validation; loopback bind is the boundary) |
| ├ `POST /mcp initialize`, `Origin: http://rebind.evil.example` | **403** `{"error":"Invalid origin. DNS rebinding protection."}` |
| ├ `POST /mcp initialize`, `Origin: http://localhost:9999` | 200 SSE (loopback origin admitted) |
| ├ `OPTIONS /mcp`, `Origin: http://rebind.evil.example` | 204 with base allow-headers only (`Content-Type,Authorization,Mcp-Session-Id,MCP-Protocol-Version`), `access-control-allow-origin: *`; the follow-up POST is the 403 above |
| ├ `OPTIONS /mcp`, `Origin: http://localhost:9999` | 204 with the extra `Mcp-Method,Mcp-Name,Last-Event-ID` headers |
| ├ `POST /mcp tools/list` (no Origin) | 200 SSE, 140,010 B, 8 tools |
| ├ `POST /mcp tools/call` unknown name | 200 JSON-RPC `-32602 Tool search_studies not found` |
| ├ `GET /mcp` | 200 JSON status/description document (958 B) |
| filesystem | nothing written to `HOME` or cwd; `ss` back to 19 after SIGTERM |

**Where it comes from.** npm 2.13.1 tarball (`dist/index.js` calls `createApp` from `@cyanheads/mcp-ts-core`; the HTTP stack lives in that framework package, resolved to 0.13.29 by the caret range); npm README documents `MCP_TRANSPORT_TYPE` (`stdio` default, `http` opt-in), `MCP_HTTP_PORT` 3010, `MCP_AUTH_MODE` (`none`/`jwt`/`oauth`, default `none`), and the hosted instance `https://clinicaltrials.caseyjhand.com/mcp`. The npm README table omits `MCP_HTTP_HOST` and `MCP_ALLOWED_ORIGINS`; the framework's env list carries both.

**Notes.** `MCP_AUTH_MODE=none` is the documented default and the server is read-only against a public, keyless API (ClinicalTrials.gov v2), so the provider did not add a second guard on the endpoint; what keeps a browser page out is the Origin guard, not a token. `Access-Control-Allow-Origin: *` is sent on responses including the 403, but a cross-origin page sending that Origin cannot pass the guard; without an `Origin` header a local process already needs to reach 127.0.0.1. No Host header check (matches the loopback-only rule). Not tested: `MCP_AUTH_MODE=jwt`/`oauth`, `MCP_ALLOWED_ORIGINS` overrides, `MCP_TRANSPORT_TYPE=http` bound to a non-loopback `MCP_HTTP_HOST`, a successful `tools/call` against the live ClinicalTrials.gov API, the hosted instance.

**Verdict: clean (probed).** Loopback-only default bind + loopback-only Origin guard (foreign Origin → 403) + read-only tools against a keyless public API; matches the "loopback HTTP, Origin validated → clean" rule in `transport_surface`.

**Evidence.** `findings/clinicaltrialsgov-mcp-server.transport.txt`; probe script `tmp/c296_probe.sh`, output `tmp/c296_probe_out.txt`; unpacked + deps installed under `/tmp/c296/st/clinicaltrialsgov-mcp-server/package`.