# Qwen Code 最终回答根因与结果分层

## 结论

Qwen Code 0.29.5 已通过 Omarchy 正式 overlay 连接真实本地模型，并完成 `read_file` 工具调用。独立检查确认工具路径指向本轮夹具，工具结果包含夹具中的随机标记。

最终结构化回答没有闭环。当前 `qwen2.5-0.5b-instruct-q4-k-m` 在普通短任务中能够调用 Qwen Code 注册的 `structured_output` 工具；在先执行 `read_file` 的任务中，模型连续多轮选择直接输出文本，没有调用 `structured_output`。Qwen Code 因此按 `--json-schema` 规则把任务记为执行错误。

报告可写“正式 overlay、真实模型和 `read_file` 工具路径闭环”。报告不写“最终回答闭环”。

## 分层结果

| 验收层级 | 实际结果 | 证据 |
| --- | --- | --- |
| 正式接入配置 | `omarchy-models overlay qwen` 生成三行契约和隔离 overlay，模型、上下文窗口、最大输出与密钥文件字段符合预期 | `qwen-final-answer-04/05/10` |
| 真实模型请求 | 请求进入 `qwen2.5-0.5b-instruct-q4-k-m`，代理记录 HTTP 200，并把 overlay 的最大输出值转发给后端 | `qwen-final-answer-04/05/10` |
| 工具集合 | 工具任务只注册 `read_file` 与 JSON Schema 所需的 `structured_output`；已排除编辑、Shell、目标和笔记本工具 | `qwen-final-answer-04/05/10` |
| 文件读取 | `read_file` 请求路径等于本轮夹具路径，工具结果包含本轮随机标记 | `qwen-final-answer-04/05/10` |
| 普通结构化回答 | 不含文件工具的短任务成功调用 `structured_output`，`answer` 精确为指定文本 | `qwen-final-answer-04/05/10` |
| 工具后的最终结构化回答 | 模型在读取文件后输出普通文本；Qwen Code 报告未调用 `structured_output`，进程返回错误 | `qwen-final-answer-04/05/10` |

## 根因定位

```text
正式 overlay → 真实模型请求                    成功
                         ↓
                 read_file 调用                 成功
                         ↓
                 工具结果含随机标记              成功
                         ↓
          模型应调用 structured_output
                         ↓
          模型直接返回普通文本                   失败点
                         ↓
          Qwen Code 按 JSON Schema 拒绝任务       正常执行校验
```

单变量证据把失败点定位到当前小模型在“工具结果之后继续按结构化工具协议作答”的能力：

1. 同一客户端、同一模型、同一 schema 的普通任务能成功调用 `structured_output`，说明 Qwen Code 的 schema 注册与结果解析可用。
2. 同一客户端、同一模型的文件任务能调用 `read_file` 并取得正确标记，说明工具注册、路径和执行可用。
3. 将工具集合收窄到 `read_file` 和 `structured_output` 后，模型仍返回普通文本。
4. 提示明确要求工具结果后调用 `structured_output`，模型仍返回普通文本；Qwen Code 给出清晰错误并拒绝把普通文本当作结构化结果。

这组结果属于模型与工具协议配合问题。Omarchy 在本实验中负责生成 Qwen overlay；Qwen Code 负责注册工具、执行工具并校验最终输出。两层都完成了各自步骤。

## 报告写法

建议使用以下准确结论：

> Omarchy 的 Qwen overlay 已在隔离环境连接真实本地模型。Qwen Code 调用 `read_file` 读取指定文件，工具结果返回文件中的随机标记，证明模型配置、客户端工具注册和文件读取路径能够工作。

最终回答层不进入报告正文。详细失败、根因和复测保留在本内部材料中。