# ffmpeg-mcp-server 1.0.5 — 限制在工作区内的 stdio FFmpeg 服务：路径与参数防护成立，`cut_video` 越过片尾仍报成功（finding low）

**包：** `ffmpeg-mcp-server` 1.0.5（npm，MIT，ESM，`bin ffmpeg-mcp` → `build/index.js`，6 个文件、解包 28,971 B，tarball 7,718 B，sha1 `56ade06b…` = `dist.shasum`，sha256 `6a0fc11e…`；共 6 个版本，首发 2025-12-19，1.0.5 发布于 2026-11-25T18:36:29Z；周下载 2026-12-25..31 = **390**（42/68/52/69/55/51/53）；依赖 `@modelcontextprotocol/sdk ^1.32.2`、`zod ^4.6.7`、`fluent-ffmpeg ^2.1.3`、`ffmpeg-static ^5.2.0`）。
**仓库：** `PedroMarianoAlmeida/ffmpeg-mcp`（公开、MIT、2 star，main `77a5f357…`，pushed 2026-11-25T11:26:25Z，根 `SECURITY.md` 只允许 GitHub PVR 报漏洞，PVR 开启，仅有 PR #1）。在 Linux、Node v22.24.0、系统 ffmpeg 4.4.2 下实测（`ffmpeg-static` 二进制用指向 `/usr/bin/ffmpeg` 的符号链接代替，`ffprobe` 走 PATH）。

## 传输面

纯 **stdio**（`StdioServerTransport`），没有 HTTP/SSE 监听、端口、HOST 选项、CORS、OAuth。`build/lib.js` 在 import 时对 `FFMPEG_MCP_WORKSPACE` 做 `realpath`（默认 `process.cwd()`），所有工具路径都被限制在该根目录内。6 个工具全部标注 `readOnlyHint:false, destructiveHint:true, idempotentHint:false, openWorldHint:false`，无 `outputSchema`：`cut_video`、`image_to_video`、`concat_videos`、`convert`、`remove_silence`、`ffmpeg_raw`。`serverInfo.version` 与启动 stderr 仍写 **1.0.3**（包为 1.0.5）。stdout 干净，stderr 仅一行 `FFmpeg MCP Server v1.0.3 running on stdio`，stdin EOF 后 rc 0。

## 防护成立的项

- 路径限制：相对 `..`、根目录外绝对路径、URL scheme（`http:`）、指向 `/etc/hostname` 的工作区符号链接、已存在的输出符号链接、符号链接输出目录、`-` 作为输出，全部被拒绝。
- `ffmpeg_raw` 白名单：拒绝 `-vf`、多输出、`-ss -5`、以 `-` 开头的取值、未知选项；只允许带值的 `-ss/-t/-to/-c/-c:v/-c:a/-b:v/-b:a/-r/-pix_fmt/-map/-movflags/-preset/-crf/-profile:v/-level:v/-threads` 与 `-y/-n/-an/-vn/-sn/-shortest`；输入输出同样过路径限制。shell 元字符只作为单个 argv 传入（无 shell）。
- 核心功能在小样本上正常：`cut_video` 2 s → 1.000 s；`image_to_video` PNG → 2.000 s；`concat_videos` 2+2 s → 4.041 s；`convert` mp4 → mp3 2.06 s；`remove_silence` 1 s 蜂鸣 + 3 s 静音 → 1.000 s；覆盖已有输出正常；`-threads 1`、`-map 0:v`、`-movflags +faststart`、`-c:v copy` 均通过。

## 缺陷（low）— `cut_video` 空切仍报成功

`cut_video` 不校验 `startTime` 与输入时长。2.02 s 输入配 `startTime="5"` 时 ffmpeg 退出码 0，写出 262 字节、`duration=0.000000`、无帧的容器，工具不带 `isError` 返回 `Video cut successfully: p_cut2.mp4`。边界实测：`startTime="1.9"` → 0.121 s，`startTime="2"` → 0.021 s，`startTime="5"` → 0.000 s。`startTime="abc"` 会正常报 `ffmpeg exited with code 1: Invalid duration specification for ss: abc`，只有零退出码这一种情况是静默的。公开 issue：https://github.com/PedroMarianoAlmeida/ffmpeg-mcp/issues/2 （建议在 `cutVideo()` 里对输出做 ffprobe，无时长/无流就抛错，并加回归测试）。

## 观察项

- Linux 下含 `:` 的合法文件名（如 `a:b.mp4`）被 URL scheme 正则误拒。
- `convert` 的码率字符串不限类型：fluent-ffmpeg 会把只含一个空格的数组元素拆成两个 argv，`audioBitrate: "128k -y"` 额外注入了一个 `-y`（ffmpeg 仍成功）。无 shell、无路径逃逸，但可用正则收紧。
- `ffmpeg_raw` 无超时，且把 ffmpeg 完整 stderr（版本横幅、编译配置）作为文本返回；卡住的编码会一直占着请求。
- `image_to_video` 的 `"-c:v libx264"` 同样依赖单空格拆分；`concat_videos`/`remove_silence` 假定每个输入都有音视频，纯视频输入会让 `remove_silence` 返回空区间并直接复制文件。
- `noiseThreshold` 直接拼进 `silencedetect=n=<value>:d=<n>`；注入过滤器文本（`-30dB,volume=0.5`、`-30dB,amovie=…`）使 ffmpeg 退出码 1 报错，未见文件副作用。

## 判定

**finding (low)** — `cut_video` 的功能正确性问题；工作区隔离与 `ffmpeg_raw` 白名单在本次探针中均成立。已提公开 issue #2，暂未提 PR（等维护者回应）。
