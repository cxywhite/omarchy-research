# Qwen Code `read_file` 最终回答闭环

## 目的

复用正式 `omarchy-models overlay qwen` 生成的接入配置，验证 Qwen Code 0.29.5 能否只调用一次 `read_file`，把工具读到的完整内容写入最终回答。

## 流程

```text
Omarchy 正式 overlay
        |
        v
Qwen Code 0.29.5 仅启用 read_file
        |
        v
读取本轮随机夹具
        |
        v
工具结果进入模型上下文
        |
        v
最终回答逐字复述夹具内容
```

## 结果

- Qwen Code 返回码为 0。
- 初始化工具列表只有 `read_file`。
- `read_file` 请求路径精确指向本轮夹具。
- 工具结果和最终回答均为 `FORMAL_QWEN_FIXTURE_2026_12_08_R11`。
- 工具调用前后共两次真实模型请求，两次均返回 HTTP 200。
- 正式 overlay 的 `maxTokens=256` 已传到模型请求。

## 首轮失败与修复

`qwen-final-answer-05` 已完成工具读取和最终文本复述，但该轮额外启用了 `--json-schema`。模型输出正确纯文本后没有调用 `structured_output`，Qwen Code 因结构化输出合同未满足而返回 1。`qwen-final-answer-11` 只移除这一额外约束，其余正式 overlay、客户端版本、模型、工具和夹具验收保持一致，复测全部通过。

## 证据

- `result.json`：完整事件、请求元数据和逐项检查。
- `tool.jsonl`：Qwen Code 原始流事件。
- `tool.stderr`：客户端标准错误。
- `formal-overlay.json`：正式生成的 Qwen overlay。

