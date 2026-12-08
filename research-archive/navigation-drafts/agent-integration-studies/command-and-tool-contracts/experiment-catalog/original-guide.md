# Agent 实验索引

## 先看三类实际结果

1. **系统脚本是否正确交接。** ON001–ON028、CW001–CW008、LR001–LR004 共 40 项隔离检查，核对客户端参数、崩溃材料、通知规则与续接路由。合成输入交给记录器，实际输出与预期一致。
2. **真实模型是否完成任务。** Codex 的 R081、R082 已根据合成输入重新计算答案，保存的真实模型输出逐字段一致。DSH 的非交互任务、系统 skill 读取和会话恢复见客户端记录。
3. **新增客户端是否完成接口联通。** Cline、Aider 使用真实客户端与本地固定响应接口；记录包含请求、工具动作、回复和退出结果。接入步骤与开发量见主报告第 3 节。

| 要查看的过程 | 入口 |
| --- | --- |
| 启动适配和崩溃材料交接 | [ON001 起](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#ON001) |
| 通知筛选和去重规则 | [CW001 起](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#CW001) |
| 登录续接 | [LR001 起](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#LR001) |
| Codex 两项答案复核 | [R081](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#R081)、[R082](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#R082) |
| 客户端安装与联通 | [Z001 起](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#Z001) |
| 全部编号、输入、结果和原始证据 | [可点击实验明细](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html) |
| 首轮问题与后续复测关系 | [实验记录复核](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/completion-audit.md) |

## 完整结果表

- [系统与 Agent 明细](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/evidence/cf86278cf9c1-03-omarchy-system-agent-results.csv)：760 条记录，19 列。
- [综合历史明细](../../../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/evidence/518c349e287d-03-omarchy-results.csv)：643 条记录，19 列。

[复核资料原位置](../../../directory-indexes/agent-call-completion-01-a6170100.md)保存答案重算、状态分类和后续关联核验。

[返回 Agent 主报告](../../../../../research-reports/agent-integration/implementation-and-evidence.md)。
