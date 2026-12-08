# Agent 实验：实现、输入、逐轮结果与复现

本目录保留报告涉及的实验实现及其证据。每个闭环实验从下表进入：先读方法，再读真实执行脚本，最后核对结果与输入。`closure/results/` 保留首轮问题与复测，最终通过轮次由表中结果明确指定。

```text
报告结论 → 实验方法 → 执行脚本（含夹具生成） → 原始逐轮结果 → 验收断言
```

| 研究问题 | 实际实验脚本 | 最终结果 | 输入、配置与过程证据 |
| --- | --- | --- | --- |
| Skill初始化、升级与开发切换 | [job-skill-lifecycle-02.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-skill-lifecycle-02.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/skill-lifecycle-02.json) | [夹具及各阶段链接结果](../../../agent-integration-studies/client-workflow-validation/evidence/skill-lifecycle-02/result.json) |
| Codex新建、指定恢复、最近恢复 | [job-codex-omarchy-closure-07.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-codex-omarchy-integration-check-07.py) | [第11轮结果](../../../agent-integration-studies/client-workflow-validation/results/codex-omarchy-integration-check-11.json) | [方法与失败复测](../../../agent-integration-studies/client-workflow-validation/evidence/codex-omarchy-integration-check-11/experiment-summary.md)、[原始参数](../../../agent-integration-studies/client-workflow-validation/evidence/codex-omarchy-integration-check-11/launcher-calls.events.json) |
| DSH Web工作区选择、提交和会话落盘 | [job-dsh-omarchy-web-closure-21.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-dsh-omarchy-web-integration-check-21.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/dsh-omarchy-web-integration-check-21.json) | [配置](../../../agent-integration-studies/client-workflow-validation/evidence/dsh-omarchy-web-integration-check-21/patch.redacted.yml)、[方法与验收](../../../agent-integration-studies/client-workflow-validation/validation/dsh-web-local-model-integration-check.md) |
| Pi正式连接层与文件工具 | [job-pi-formal-path-06.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-pi-formal-path-06.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/pi-formal-path-06.json) | [正式overlay](../../../agent-integration-studies/client-workflow-validation/evidence/pi-formal-path-06/formal-overlay.txt)、[工具输出](../../../agent-integration-studies/client-workflow-validation/evidence/pi-formal-path-06/pi-output.events.json) |
| Pi两个独立进程恢复同一会话 | [job-pi-session-resume-02.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-pi-session-resume-02.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/pi-session-resume-02.json) | [首轮](../../../agent-integration-studies/client-workflow-validation/evidence/pi-session-resume-02/first-output.events.json)、[次轮](../../../agent-integration-studies/client-workflow-validation/evidence/pi-session-resume-02/second-output.events.json) |
| OpenCode正式连接层与read工具 | [job-opencode-formal-generator-02.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-opencode-formal-generator-02.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/opencode-formal-generator-02.json) | [生成配置](../../../agent-integration-studies/client-workflow-validation/evidence/opencode-formal-generator-02/formal-overlay.json)、[工具输出](../../../agent-integration-studies/client-workflow-validation/evidence/opencode-formal-generator-02/tool.events.json) |
| Qwen Code read_file与最终答案 | [job-qwen-final-answer-11.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-qwen-final-answer-11.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/qwen-final-answer-11.json) | [方法](../../../agent-integration-studies/client-workflow-validation/evidence/qwen-final-answer-11/experiment-summary.md)、[工具输出](../../../agent-integration-studies/client-workflow-validation/evidence/qwen-final-answer-11/tool.events.json) |
| Cline研究接入、MCP读写、恢复 | [job-cline-research-closure-13.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-cline-research-integration-check-13.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/cline-research-integration-check-13.json) | [入口补丁](../../../agent-integration-studies/client-workflow-validation/evidence/cline-research-integration-check-13/research-launcher.patch.txt)、[恢复源码分析](../../../agent-integration-studies/client-workflow-validation/validation/cline-3.0.76-resume-source-analysis.md) |
| Aider研究接入、精确修改、恢复 | [job-aider-research-closure-06.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-aider-research-integration-check-06.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/aider-research-integration-check-06.json) | [方法](../../../agent-integration-studies/client-workflow-validation/evidence/aider-research-integration-check-06/README.md)、[入口补丁](../../../agent-integration-studies/client-workflow-validation/evidence/aider-research-integration-check-06/research-launcher.patch.txt) |
| Herdr会话事件与窗格关联 | [job-herdr-session-hook-closure-01.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-herdr-session-hook-integration-check-01.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/herdr-session-hook-integration-check-01.json) | [三类事件输入及方法](../../../agent-integration-studies/client-workflow-validation/evidence/herdr-session-hook-integration-check-01/README.md) |
| 登录续接状态机 | [job-login-resume-state-machine-closure-01.py](../../../agent-integration-studies/client-workflow-validation/scripts/job-login-resume-state-machine-integration-check-01.py) | [结果](../../../agent-integration-studies/client-workflow-validation/results/login-resume-state-machine-integration-check-01.json) | [输入场景](../../../agent-integration-studies/client-workflow-validation/evidence/login-resume-state-machine-integration-check-01/transition-cases.json)、[方法](../../../agent-integration-studies/client-workflow-validation/evidence/login-resume-state-machine-integration-check-01/README.md) |

Codex脚本保留实际保存的文件名`07`，脚本内`CASE`和四轮成功结果为`11`；这保留了当时在原脚本内修复的对应关系。新建最小工具验证脚本位于[verify-local-model-tool.py](../../../reproduction-guides/agent-model-tests/verify-file-tool.py)，历史结果不由该新增脚本生成。

## 早期参数、通知与skills实验

- [逐项实验明细](../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html)：保留每项的目的、输入、方法、结果与原始记录。
- [完整CSV与阅读入口](../../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/catalog-notes.md)：原始表与逐项证据均在目录内。
- [ON/CW/LR原始运行脚本及夹具](../../../agent-integration-studies/system-events-and-session-routing/tests/run-02/boundary.py)：统一入口、崩溃去重、OOM提示抑制、登录续接参数。
- [N组原始源码测试](../../../agent-integration-studies/system-knowledge-and-skills/launcher-source-checks/run_source_tests.py)：名称、启动映射和技能来源；[结果](../../../agent-integration-studies/system-knowledge-and-skills/launcher-source-checks/source-tests-01/results.json)。
- [DSH功能与系统指南测试](../../../agent-integration-studies/system-knowledge-and-skills/dsh-system-context/agent-experiments.py)：[记录](../../../agent-integration-studies/system-knowledge-and-skills/dsh-system-context/evidence/agent-experiments.json)。
- `legacy/skills-comparison/`：Agno加载与重载的合成输入、脚本及结果。
- `legacy/agent-onboarding-from-zero-20261202-01/`：Cline/Aider等客户端部署、参数适配、固定响应接口和文件验收。
- `legacy/agent-integration-supplement-20261202-01/`：接口、MCP、任务超时及修复后的复测。

## 本地模型环境

[环境搭建与真实工具任务](../../../reproduction-guides/agent-model-tests/environment-setup.md)列出模型、运行时、客户端角色、获取地址、哈希、隔离目录以及可执行的最小复现。`local-llm/host-gpu/`保存宿主真实推理、工具调用、逐轮资源测量及Pi上下文问题归因。

发布处理保留测量数值、实验ID和合成标记。真实用户目录、机器标识和连接地址改为发布用值，UUID采用稳定替换，JSONL输出转成JSON数组。目录中的历史脚本用于核对当时做法，其中部分包含真实服务、下载或进程控制操作；离线阅读与验证使用[verify-materials.py](../../../repository-validation/verify-agent-records.py)，需要运行模型时使用新建隔离目录和最小工具脚本。
