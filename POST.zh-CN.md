# 发布稿（尚未发出）· Launch draft (zh-CN)

在没有第一个外部引用之前先别发——新账号只有一次机会。顺序：issue → 维护者回应 → 第一个引用 → 再发。
英文版：[`POST.md`](POST.md)

---

*下面的数字是 2026-12-26 账本（timeout 复跑写回之后）。发布前请再按 `LEDGER.md` 核对。*

## Show HN

**标题：** Show HN: Mcpsmelt —— 我用行为探针查了 980 个 MCP server：539 个干净、17 个 medium + 11 个 low、383 个没测成

**正文：**

MCP server 的安装量已经很吓人了：`@modelcontextprotocol/server-pdf`（每周 270 万次）、
`chrome-devtools-mcp`（370 万）、`@storybook/mcp`（330 万）。每一个都是你的客户端会启动、并把工具调用交给它的进程。

这个生态有多糟，已经有好报告了（Spellwarden、米兰理工对 6.9 万个 server 的分析、canopii 给 1.15 万个打分）
——它们都停在"打个分"。我想要另一半：某个具体构建在你喂它对抗性输入时到底**干了什么**，以及修法长什么样。

所以做了这个：零依赖的 MCP client，拉起 server、握手、枚举工具，跑六类探针（schema 合规、未知工具协议错误、
路径读/写逃逸、回环 SSRF、金丝雀泄露，以及 transport：监听地址 / 鉴权 / CORS）。每条发现都带原始 JSON-RPC 报文和最小复现。

当前账本（980 个 server，2026-12-23）：

- **539 个 clean (probed)** —— 包含全部参考实现、`mcp-server-git`、`mcp-server-time`、
  `chrome-devtools-mcp`（370 万/周，38 个工具），以及 npm 与 PyPI 下载榜前列的大部分 server。
  clean 的意思是"这六类探针没抓到东西"，永远不是"安全"。

- **28 条 finding：17 个 medium + 11 个 low。** medium 分四种形态：

  1. **本不该存在的网络监听。** `@modelcontextprotocol/server-pdf`（270 万/周）监听 `0.0.0.0:3001`，
     `initialize`/`tools/list` 无鉴权即答，还带 `Access-Control-Allow-Origin: *`——它自己的日志都在警告这件事。
     但它确实挡住了白名单外的本地路径和明文 http URL，所以是 medium 而不是 critical。
     issue：modelcontextprotocol/ext-apps#912，修法 PR #913。`infy-mcp-playwright` 根本不是 MCP stdio server：
     它的 bin 起的是一个 Express 应用，监听 `0.0.0.0:3000`、无鉴权，`POST /run-test` 直接驱动真实浏览器。
     `mcp-server`（npm，392/周）是开在 `0.0.0.0:4333` 的 Express 应用：无鉴权、`Access-Control-Allow-Origin: *`、不校验 Host——issue sandy-mount/mcp-server#4。

  2. **坏掉的错误约定，十三台。** `tools/call` 传一个不在 `tools/list` 里的工具名，回来的却是 JSON-RPC **result**、错误塞在结果里而不是 `-32602` 协议错误，
     顶层没有 `isError: true`（有一台把 `isError` 又包进了一层 content）——于是按 `isError` 分支的客户端会把它当成功调用读。
     十三台 server、十三个互不相干的作者：`mysql-mcp-server`（36,011/周）、`@roychri/mcp-server-asana`（5,926/周，
     issue roychri/mcp-server-asana#69）、`@edgescaleai/cube-mcp`（4,764/周）、`notebooklm-mcp`（2,705/周）、
     `terraform-mcp-server`（1,382/周）、`bitrix24-tasks-mcp-server`（1,225/周）、`@aiondadotcom/mcp-ssh`（470/周）、
     `@popstas/planfix-mcp-server`（296/周）、`openapi-mcp-server`（260/周，报错被套在多余的 `toolResult` 键里、顶层无 `isError`）、
     `@noves/noves-mcp-server`（239/周）、`@push-based/angular-toolkit-mcp`（93/周，外层 `isError: false`，内层 content 里 `isError: true`）、
     `sonos-ts-mcp`（91/周）、`omerta-mcp`（83/周）
     ——合计约 5.35 万下载/周。十三台里有四台在 npm 元数据里根本没有可用的源码仓库，连地方都没法提。

  3. **更小的网络暴露。** `nextcloud-mcp-server`（14,337/周）默认 `run` 会在 `0.0.0.0:9090` 起一个无鉴权的 Prometheus
     metrics 端口（19 KB 指标，非回环网卡可达），而它的 MCP 应用本身乖乖绑在 `127.0.0.1:8000`。
     `@larksuiteoapi/lark-mcp`（20,812/周，飞书官方 server）的可选 `-m streamable` HTTP 模式绑 `127.0.0.1`、
     不发 CORS 头，但不校验 `Host`/`Origin`、也不要求入站凭据：`initialize` 与 `tools/list`（19 个工具，含
     `im_v1_message_create`）对 `Host: rebind.evil.example` + `Origin: http://rebind.evil.example` 照答 `200`，
     一个 DNS-rebinding 页面就能带着已配好的应用凭据驱动它。issue：larksuite/lark-openapi-mcp#115。
     `threejs-devtools-mcp`（9,255/周）的 devtools bridge 用无 host 的 `httpServer.listen(port)` 起，
     stdio 模式下绑 `*`、无 Host/Origin 校验——从局域网 IP 访问 `/devtools_status` 和 `/bridge.js`（带
     `Access-Control-Allow-Origin: *`）都答 `200`，未鉴权的 WebSocket upgrade 拿到 `101`。issue：DmitriyGolub/threejs-devtools-mcp#11。

  4. **被拒的 Origin 打崩进程（HTTP 模式）。** `@ivotoby/openapi-mcp-server`（12,398/周，stdio 配 spec 后干净）
     可选的 `--transport http` 模式绑回环 `127.0.0.1:3000`、`initialize` 无需入站凭据——但只要请求带
     非回环 `Origin` 就会死：回 `403 Origin not allowed`，随后未捕获的 `ERR_HTTP_HEADERS_SENT`（exit 1），
     因为 `src/transport/StreamableHttpServerTransport.ts:312` 丢弃了 `validateOrigin()` 的返回值，处理函数
     二次写响应头。只带外来 `Host` 回 `200`；外来 `Host` + `Origin`，或仅带外来 `Origin` 的 OPTIONS 预检，
     都会崩。任意外站网页一个请求就能打死正在跑的 HTTP 模式 server。issue：ivo-toby/mcp-openapi-server#117。

  low 是另一回事：**六台 server 的工具，模型无从选择**，因为每个工具的 `description` 都是空串——
  `@fanyangmeng/ghost-mcp`（9,978/周，42 个工具）、`@rsdoctor/mcp-server`（6,406/周，15 个里 1 个）、
  `simple-loki-mcp`（3,034/周，3/3）、`wikipedia-mcp`（949/周，2/2）、`node-red-mcp-server`（839/周，20/20）、
  `@regle/mcp-server`（462/周，11/11）；常见根因是 `server.tool(name, schema, handler)` 把描述位占给了 Zod shape。
  还有一台 31 个工具的 `inputSchema.type` 全是 `null`，而规范要的是 `"object"`。

- **30 条 not a finding（按设计）** —— `desktop-commander` 这类整机文件/终端工具本就没有可逃的目录边界；
  `mcp-proxy`（87.7 万/周）和 `supergateway`（11.7 万/周）默认就把包着的 stdio server 暴露到所有网卡，且文档写明；
  `agentation-mcp` 绑 `*:4747` 但对非回环与外来 Origin 答 `403`；`@llmindset/hf-mcp-server` 开 `*:3000` 但带 Host 白名单；
  `mcpo`（13.4 万/周）绑 `127.0.0.1:8000`，但 `--cors-allow-origins` 默认 `*`；浏览器/无障碍/抓取类工具
  （如 `markitdown-mcp`、`zion-mcp`）打开调用方给的 URL，是它们的本职工作。

- **383 个没测成** —— 178 个需要凭据，183 个起不来（没有 `bin`、Node 版本不对、缺配置），22 个超时。
  它们标的是 untested，不是 clean。后来有一轮把 42 个凭据报错的用假环境变量重跑了一遍，其中 22 个能握手、并探针测成 clean。

**上游到目前为止的回应。** 一共发了 14 条。10 个 issue 还开着——其中 9 个暂无回复：roychri/mcp-server-asana#69、
larksuite/lark-openapi-mcp#115、DmitriyGolub/threejs-devtools-mcp#11、sujeet0414/Infy_mcp_playwright#2、
timjuenemann/wikipedia-mcp#1、SmartBear/smartbear-mcp#829、reaatech/media-pipeline-mcp#157、
sandy-mount/mcp-server#4、ivo-toby/mcp-openapi-server#117——所以我不宣称赢了任何一条。
modelcontextprotocol/ext-apps#912（+ PR #913）于 2026-12-25 被维护者关闭，`main` 与 npm 2.2.0 未改。
有一条 11 分钟内就修了：poe-code#805，之后 `tiny-http-mcp-server@0.1.141` 复测 clean，账本保留修前修后。

关于我们自己的一个错误：早前我们提了三条"打包坏了"的 issue（`mongodb-js/mongodb-mcp-server#1794`、
`contentful/contentful-mcp-server#675`、`chakra-ui/panda#4186`）。三条全是我们探针机器的 **npm 镜像过期**。
我们在公开评论里撤回，切到 `registry.npmjs.org` 复测，三台现在都在 clean 名单里。探针脚本会记下它跑在哪个 registry 上。

两个想听的反馈：

1. "clean (probed)" 是一个有用的信任单位吗？还是"没找到问题"太弱、不该公开？
2. 还缺哪一类探针——你自己真的被哪一类坑过？

探针本体是一个零依赖的小型 Python 程序，自带一台故意有缺陷的参考 server 和它的修好版，
你可以先确认探针分得清它们（5 条 finding vs 0 条）再信上面的话。一条命令：`python3 check.py --cmd "..."`。

---

## r/mcp

**标题：** 我用六类行为探针查了 980 个 MCP server —— 539 个干净、17 个 medium + 11 个 low、383 个没测成

正文同上，末尾加一句："如果你是某个 server 的维护者、想让它在账本里，回仓库地址和启动命令就行；
我会跑一遍并公开结果，clean 也照发。"

---

## 预期质疑

- *"又一个扫描器。"* Corvus 那类也做动态测试；区别在发现之后会发生什么——一条命令复现、最小修法、
  回归测试、上游 PR。账本的价值是逐构建的通过/不通过加 upstream 链接，不是分数。
- *"你的探针太浅。"* 对——六类，不是完整审计。所以每行写的是 `clean (probed)` 从不是 `secure`，
  仓库里也放着"有缺陷 + 修好"的对照样本。
- *"你谁啊？"* 一个新账号，带着可复现的探针和十个已提交的上游报告（ext-apps#912 + PR #913、asana#69、
  lark#115、threejs#11、Infy#2、wikipedia#1、smartbear-mcp#829、media-pipeline-mcp#157、sandy-mount/mcp-server#4、poe-code#805）。更早提的三条后来发现是我们自己的 npm 镜像过期，
  已在公开评论撤回，复测三台都 clean。全部辩护就是：这里每一条都能 30 秒内重跑。