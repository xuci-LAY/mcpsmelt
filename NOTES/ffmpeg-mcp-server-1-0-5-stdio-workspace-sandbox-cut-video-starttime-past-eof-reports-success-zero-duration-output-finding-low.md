# ffmpeg-mcp-server 1.0.5 — workspace-confined stdio FFmpeg server: path/argument guard holds, `cut_video` silently succeeds past EOF (finding low)

**Package:** `ffmpeg-mcp-server` 1.0.5 (npm, MIT, ESM, `bin ffmpeg-mcp` → `build/index.js`, 6 files / 28,971 B unpacked, tarball 7,718 B, sha1 `56ade06b…` = `dist.shasum`, sha256 `6a0fc11e…`; 6 versions since 2025-12-19, 1.0.5 published 2026-11-25T18:36:29Z; weekly downloads 2026-12-25..31 = **390** (42/68/52/69/55/51/53); deps `@modelcontextprotocol/sdk ^1.32.2`, `zod ^4.6.7`, `fluent-ffmpeg ^2.1.3`, `ffmpeg-static ^5.2.0`).
**Repo:** `PedroMarianoAlmeida/ffmpeg-mcp` (public, MIT, 2 stars, main `77a5f357…` pushed 2026-11-25T11:26:25Z, root `SECURITY.md` = use GitHub PVR only, PVR enabled, one PR #1 and no other issues). Probed on Linux with Node v22.24.0 and system ffmpeg 4.4.2 (`ffmpeg-static` binary replaced by a symlink to `/usr/bin/ffmpeg`; `ffprobe` from PATH).

## Transport surface

Pure **stdio** (`StdioServerTransport`). No HTTP/SSE listener, no port, no CLI/env host option, no CORS, no OAuth. `build/lib.js` resolves `FFMPEG_MCP_WORKSPACE` at import time (`realpath`, default `process.cwd()`) and confines every tool path to that root. 6 tools, **all** annotated `readOnlyHint:false, destructiveHint:true, idempotentHint:false, openWorldHint:false`, no `outputSchema`: `cut_video`, `image_to_video`, `concat_videos`, `convert`, `remove_silence`, `ffmpeg_raw`. `serverInfo.version` and the startup stderr line still say **1.0.3** (package is 1.0.5). stdout is clean: single stderr line `FFmpeg MCP Server v1.0.3 running on stdio`, rc 0 on stdin EOF.

## What held

- Path confinement: relative `..`, absolute paths outside the root, URL schemes (`http:`), a workspace symlink pointing to `/etc/hostname`, an existing output symlink, a symlinked output directory, and `-` as output were all rejected (`Input path must be inside FFMPEG_MCP_WORKSPACE`, `…resolves outside…`, `Output path must not be a symbolic link`, `Only local workspace paths are allowed`).
- `ffmpeg_raw` allow-list: rejects `-vf`, `-filter_complex`-style options, multiple outputs, `-ss -5`, values starting with `-`, and unknown flags; only `-ss/-t/-to/-c/-c:v/-c:a/-b:v/-b:a/-r/-pix_fmt/-map/-movflags/-preset/-crf/-profile:v/-level:v/-threads` with a value and `-y/-n/-an/-vn/-sn/-shortest` are accepted; input/output paths go through the same confinement. Shell metacharacters are passed as a single argv (no shell).
- Core tools work on small fixtures: `cut_video` 2 s → 1.000 s; `image_to_video` PNG → 2.000 s; `concat_videos` 2+2 s → 4.041 s; `convert` mp4 → mp3 2.06 s; `remove_silence` on a 1 s tone + 3 s silence clip → 1.000 s; overwriting an existing output works; `-threads 1`, `-map 0:v`, `-movflags +faststart` and `-c:v copy` all pass.

## Finding (low) — `cut_video` reports success for an empty cut

`cut_video` does not validate `startTime` against the input length. With a 2.02 s input and `startTime="5"`, ffmpeg exits 0 and writes a 262-byte container with `duration=0.000000` and no frames, and the tool returns `isError` absent with `Video cut successfully: p_cut2.mp4`. Boundary run: `startTime="1.9"` → 0.121 s, `startTime="2"` → 0.021 s, `startTime="5"` → 0.000 s. `startTime="abc"` does surface `ffmpeg exited with code 1: Invalid duration specification for ss: abc`, so only the zero-exit case is silent. Public issue: https://github.com/PedroMarianoAlmeida/ffmpeg-mcp/issues/2 (suggested fix: ffprobe the output in `cutVideo()` and throw when duration/streams are empty, plus a regression test).

## Observations

- Linux filenames containing `:` (e.g. `a:b.mp4`) are rejected by the URL-scheme regex even though they are legal local names.
- `convert` bitrate strings are untyped: fluent-ffmpeg splits any array element containing exactly one space into two argv tokens, so `audioBitrate: "128k -y"` injected a stray `-y` (ffmpeg still succeeded). No shell and no path escape; a stricter allow-list (e.g. `/^\d+[kM]?$/`) would close it.
- `ffmpeg_raw` has no timeout and returns ffmpeg's full stderr (version banner, config) as tool text; a hanging encode keeps the request open.
- `image_to_video` relies on the same one-space splitting for `"-c:v libx264"`, and `concat_videos`/`remove_silence` assume every input has both video and audio; a video-only input makes `remove_silence` return an empty interval list and copy the file.
- `noiseThreshold` is interpolated into `silencedetect=n=<value>:d=<n>`; injected filter text (`-30dB,volume=0.5`, `-30dB,amovie=…`) made ffmpeg exit 1 with an error, no file effect observed.

## Verdict

**finding (low)** — functional correctness of `cut_video`; the workspace confinement and `ffmpeg_raw` allow-list held against the probes above. Public issue #2 filed; no PR (awaiting maintainer response).
