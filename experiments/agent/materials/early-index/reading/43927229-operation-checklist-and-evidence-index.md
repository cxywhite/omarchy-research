历史实验材料阅读副本：[原文件](../../legacy/agent-onboarding-from-zero-20261202-01/results/operation-checklist-and-evidence-index.md)。本副本只调整链接，原始记录和测试结果保持。

# 操作清单与证据索引

实验日期：2026 年 12 月 2 日；以下时间均为北京时间（UTC+8）。

阶段顺序来自通信事件日志。阶段执行时间为 worker 执行该段代码的耗时。

| 顺序 | 完成时间 | 阶段 | 实际完成操作 | 记录 |
| --- | --- | --- | --- | --- |
| 1 | 17:19:18 | 起始环境与原生名单 | 确认 Omarchy 4.5.0-3、系统 Python 3.14.8；三款 CLI 均未安装且未登记。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b01-inventory) |
| 2 | 17:24:39 | Cline 独立部署 | 新建实验目录；保存系统脚本；校验、解包 Cline 并运行版本与帮助。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b02-setup-cline) |
| 3 | 17:27:35 | 首次启动与原版入口对照 | 记录 Cline 默认 provider 的隔离网络超时；原版入口分别拒绝三款名称。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b03-cline-first-start) |
| 4 | 17:29:51 | Python 与 Aider 部署 | 部署独立 Python 3.12.16 和 108 个 wheel 包，完成版本及帮助检查。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b04-python-aider) |
| 5 | 17:31:09 | Cline 接口配置 | 配置本地 provider，保存真实请求与固定响应。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b05-cline-protocol) |
| 6 | 17:34:52 | Aider 首轮接口任务 | 记录缺少 key 时的 AuthenticationError 与退出码 0；配置接口后取得返回标记。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b06-aider-protocol) |
| 7 | 17:39:05 | 入口副本与本地接口服务 | 创建两份适配脚本及补丁，检查 Bash 语法，启动实验模型服务。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b07-adapters-service) |
| 8 | 17:42:31 | mini 部署与工具动作 | 部署 72 个 wheel 包；记录首次向导中止，补齐配置后完成两步动作与提交。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b08-mini-install-protocol) |
| 9 | 17:43:25 | 准备三套桌面集成环境 | 创建包装器、配置和环境恢复程序；为 Aider 初始化本地价格元数据缓存。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b09-integrated-environments) |
| 10 | 17:45:21 | Cline 原生终端链路 | 通过适配后的默认选择入口打开 Cline Foot 窗口，读回默认名称。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b10-cline-desktop) |
| 11 | 17:49:23 | Cline 窗口定位与核对 | 检查窗口状态并定位 Cline 实验窗口；此阶段实际在 b10 后、b11 前。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b14-visual-state) |
| 12 | 17:52:06 | Aider 原生终端链路 | 正常关闭 Cline 实验窗口，打开 Aider Foot 窗口，读回默认名称。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b11-aider-desktop) |
| 13 | 17:54:09 | mini 原生终端链路 | 正常关闭 Aider 实验窗口，打开 mini Foot 窗口，读回默认名称。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b12-mini-desktop) |
| 14 | 17:56:52 | 统一入口与特殊字符 | 关闭 mini 实验窗口；三款完成提示词边界测试，返回标记，退出码均为 0。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b13-integrated-inline) |
| 15 | 17:59:01 | 首轮收尾检查 | 结束模型服务；完整性检查发现首次 Cline 任务留下 Hub，断言中止导出。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b15-verify-export) |
| 16 | 18:01:14 | 实验 Hub 正常退出与复核 | 核对精确 PID、命令行及 cwd 后发送 SIGTERM；实验进程为空，最终核验通过。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b16-owned-hub-shutdown) |
| 17 | 18:01:39 | 最终证据导出 | 导出 146 个文件；宿主机解包后逐项核对大小及 SHA-256。 | [完整输入输出](2582bb95-complete-commands-and-output.md#b17-export-only) |

## 关键问题与对应处理

| 现象 | 核对结果与实际处理 | 证据 |
| --- | --- | --- |
| 原版入口不接受三款名称 | 添加名称登记和启动参数分支，三款默认选择文件读回正确 | [名称补丁](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/omarchy-default-agent.patch)、[启动补丁](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/omarchy-agent.patch) |
| Aider 与系统 Python 版本要求不匹配 | 部署独立 Python 3.12.16，验证 Aider 0.86.2 正常启动 | [运行时部署](2582bb95-complete-commands-and-output.md#b04-python-aider) |
| Aider 鉴权失败却退出码为 0 | 保留失败输出；配置本地接口后同时检查返回标记、请求记录和退出码 | [失败记录](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/aider-no-auth.json)、[复测](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/aider-adapted-inline.json) |
| Aider 首轮远程元数据访问报错 | 从 wheel 自带 JSON 初始化新 HOME 的缓存，集成复测输出正常 | [配置过程](2582bb95-complete-commands-and-output.md#b09-integrated-environments)、[复测](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/aider-adapted-inline.json) |
| mini 首次配置向导因输入结束而中止 | 按手动配置路径创建 .env，保留内置模板并叠加本地配置 | [向导与修复](2582bb95-complete-commands-and-output.md#b08-mini-install-protocol) |
| mini 完成动作显示占位错误 | 核对执行器先执行命令、再抛出 Submitted 的实现，并核对最终轨迹 | [执行器](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/upstream-source/mini-local.py)、[轨迹](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/home/.config/mini-swe-agent/last_mini_run.traj.json) |
| Cline 首次任务结束后仍有实验 Hub | 核对属于该测试的 PID、命令行与 cwd 后正常终止，复核无残留实验进程 | [首轮收尾](../../legacy/agent-onboarding-from-zero-20261202-01/b15-verify-export.json)、[处理与复核](../../legacy/agent-onboarding-from-zero-20261202-01/b16-owned-hub-shutdown.json) |

## 接入文件与运行证据

- [适配后的默认选择脚本](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/adapted-bin/omarchy-default-agent)
- [适配后的启动脚本](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/adapted-bin/omarchy-agent)
- [环境恢复及 argv/终端记录程序](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/run_agent.py)
- [三款最终集成结果](../evidence/3786af5b1bb3-integration-results.json)
- [本地接口请求记录](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/provider-events-final.json)
- [最终系统完整性](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/final-integrity-completed.json)
- [导出文件 SHA-256 清单](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/export-manifest.json)
- cline：[启动包装器](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/cline-integrated/home/.local/bin/cline) · [运行环境](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/cline-integrated/runtime.json) · [实际 argv](../../legacy/agent-onboarding-from-zero-20261202-01/referenced-evidence/cases-cline-integrated-argv.events.json) · [桌面窗口](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/cline-integrated/desktop-launch.json) · [默认选择](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/cline-integrated/home/.config/omarchy/defaults/agent)
- aider：[启动包装器](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/aider-integrated/home/.local/bin/aider) · [运行环境](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/aider-integrated/runtime.json) · [实际 argv](../../legacy/agent-onboarding-from-zero-20261202-01/referenced-evidence/cases-aider-integrated-argv.events.json) · [桌面窗口](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/aider-integrated/desktop-launch.json) · [默认选择](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/aider-integrated/home/.config/omarchy/defaults/agent)
- mini：[启动包装器](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/home/.local/bin/mini) · [运行环境](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/runtime.json) · [实际 argv](../../legacy/agent-onboarding-from-zero-20261202-01/referenced-evidence/cases-mini-integrated-argv.events.json) · [桌面窗口](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/desktop-launch.json) · [默认选择](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/home/.config/omarchy/defaults/agent)

## 桌面与通信收尾

三个实验窗口已经正常关闭；最终桌面地址集合与桌面测试基线相同，均为 9 个窗口。该基线包含本次实验通信终端。

通信队列仅追加了一次 `{"action":"stop"}`，worker 报告 `guest_finished` 后宿主机服务关闭，宿主进程退出码为 0。

[通信事件日志](../../legacy/agent-onboarding-from-zero-20261202-01/referenced-evidence/channel-events-03.events.json) · [完整性结果](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/final-integrity-completed.json)
