# Schema 是模型读到的东西——四分之一的参数没有说明

MCP 宿主把 `tools/list` 的结果原样交给模型。在模型挑参数之前，它（以及宿主侧任何校验器）能读到的只有每个工具的 `inputSchema`。于是我们把同样那 541 个 server、20,334 个工具的顶层 schema 逐项数了一遍（`data/schema_surface.json`，只看声明，什么都没调用）。

## 声明了什么

- 顶层参数共 81,041 个；20,334 个 schema 里有 20,303 个写了 `type: object`，31 个连 `type` 都没写。
- 1,584 个工具（7.8%）完全不声明参数；另有 143 个没有 `properties` 键。
- 多数工具不大——7,975 个（39.2%）只收 1–2 个参数——但**142 个工具（0.7%）的顶层参数超过 25 个**，最长的 `sequenzy__mcp` 的 `insert_sequence_step` 有 **104 个**。这么大的 `inputSchema` 是一张配置表，不是一次函数调用。

## 四分之一的参数只有一个名字和一个类型

| 参数上的 description | 参数数 | 占比 |
|---|---:|---:|
| 完全没有 | 13,201 | 16.3% |
| 不足 20 个字符 | 7,896 | 9.7% |
| 有且 ≥ 20 个字符 | 59,944 | 74.0% |

- **81,041 个参数里，26.0% 只能让调用方从键名和类型去猜含义。** 像 `mode: string`、`target: object` 这样的参数，就是靠猜填进去的。
- 6,815 个（8.4%）声明了 `enum`，7,507 个（9.3%）声明了 `default`。**九成以上的参数两样都没声明**——schema 只说是 `string`，没说什么样的字符串可以接受。
- 类型分布：`string` 49,485、`boolean` 7,143、`number` 6,798、`integer` 5,131、`array` 4,732、`object` 3,581；2,639 个写成 `anyOf`/`oneOf`，869 个写成 `["string","null"]`。

## 必填与是否开放，经常没有答案

- **在声明了参数的 18,750 个工具里，20.0% 把每个参数都标成可选**（3,745 个）：五分之一的工具，`{}` 就是一次合法调用。另有 513 个工具是 `required: []`，4,816 个没有 `required`。
- `additionalProperties` 在 **12,676 个 schema（62.3%）上缺失**，7,273 个（35.8%）为 `false`，328 个为 `true`，57 个给了 schema。缺失并不表示 server 自己的校验会放行多余键，它只是什么都没说，宿主也就无据可查。
- 81,041 个参数里只有 25,691 个（31.7%）被列进过 `required`，其余填不填是模型在猜。
- 经典的 schema bug 没有出现：没有任何工具把不在 `properties` 里的名字列进 `required`（15,005 个有非空 `required` 的工具中为 0）。

## 为什么这不是缺陷报告

- 这里说的是 schema **声明**了什么，读自 `tools/list`。没有调用任何工具；透传式的 `object` 可以是有意设计，宽松的 schema 也不是安全判定。
- 这些数字大多来自框架的默认行为：一个带类型注解的函数会被导出成 `{type: "object", properties: {...}}`，只有作者写了 docstring 或 `Field(description=...)` 的地方才有说明。这个缺口就是"在我 IDE 里能跑"与"没见过我代码的模型也能填对"之间的差。
- 自由形态的 schema 不是漏洞，只是没有一条宿主能执行的约定。

## 如果你在写 MCP 工具，三个便宜的自检

1. 对着自己的 server 跑一次 `tools/list`，像客户端那样读一个工具的 JSON。如果某个参数的说明只是把名字换个说法，那这个参数模型只能靠猜。
2. 必须传的参数标成 `required`——抽样里 20% 的工具把所有参数都变成可选。
3. 对象 schema 上加 `additionalProperties: false`，或者写明为什么放行多余键。抽样里三分之二的 schema 没写这一项。

## 复现

```bash
python3 schema_surface.py    # -> data/schema_surface.json
```

读取 541 份 `tools/list` 记录对应的 `findings/*.check.json` + `*.raw.jsonl`。上面每个计数都在 `data/schema_surface.json` 里。

— [English](schema-is-what-the-model-reads.md) · [账本](../LEDGER.md) · [分析](../ANALYSIS.md) · [仓库](https://github.com/xuci-LAY/mcpsmelt)
