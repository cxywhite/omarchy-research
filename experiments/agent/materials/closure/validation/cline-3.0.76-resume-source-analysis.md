# Cline 3.0.76 恢复路径源码核对

## 结论

Cline 3.0.76 的 `--id <session-id>` 是交互式恢复入口。该版本一旦收到 `--id`，会把启动目标切换为聊天界面，并强制设置 `interactive=true`、清空 `prompt`。随后 JSON 输出模式检查到“交互模式或没有 prompt”，直接返回错误。

因此，参数放在 `--id` 前、放在 `--id` 后、增加 `--` 或从标准输入传入，都不能让 Cline 3.0.76 在 `--json --id` 组合下执行第二轮非交互任务。closure-02 至 closure-05 的不同参数排列均在模型请求前被同一检查拒绝，与本地模型、Omarchy 参数解析和会话编号选择无关。

```text
cline --json --id <会话> <第二轮任务>
                 |
                 v
源码识别 --id，启动目标切到 chat
                 |
                 v
interactive = true，prompt = undefined
                 |
                 v
JSON 模式拒绝交互式启动，模型请求未发出
```

## 已完成闭环

`cline-research-closure-05` 已独立验收以下链路：

```text
Omarchy 研究适配入口
  → Cline 3.0.76 真实进程
  → qwen2.5-0.5b 本地模型
  → read MCP 读取随机标记
  → write MCP 写入指定摘要
  → 独立读取 summary.json 核对精确内容
```

首轮读取和第二个写入任务均返回 0，两轮都有真实模型 HTTP 200；读工具和写工具各调用一次，最终文件为 `{"marker":"FIXTURE_TOOL_SUMMARY","summary":"CLINE_WRITE_2026_12_08_R5"}`。固定 Omarchy 源码副本哈希在实验前后保持一致。

## 源码依据

离线包：Cline 3.0.76 Linux 包，SHA256 `B73A234182D54400A01B65A59B03F0B5AE58245914826ECF4656B4D775295438`。

可执行文件中的 CLI 逻辑按以下顺序处理：

1. 定义可选位置参数 `[prompt]` 和选项 `--id <session-id>`；
2. 解析到 `--id` 后，把启动目标设为 `chat`；
3. 有启动目标时，覆盖为 `interactive=true`、`prompt=undefined`；
4. JSON 模式在 `interactive` 为真或 `prompt` 为空时返回错误：`JSON output mode requires a prompt argument or piped stdin (interactive mode is unsupported)`。

对应实验：`cline-research-closure-02`、`03`、`04`、`05`。权威业务结果使用 `evidence/cline-research-closure-05/result.json`；前几轮保留为参数排列和根因定位记录。

## 报告可用表述

Cline 3.0.76 经 15 行研究适配后，已完成真实本地模型、读工具和写工具闭环。其 `--id` 恢复入口在该版本中固定进入交互聊天界面，无法与 JSON 非交互任务组合；Omarchy 若要把统一 `--session` 接入 Cline，需要增加终端交互适配，或等待 Cline 提供可带任务的非交互恢复接口。
