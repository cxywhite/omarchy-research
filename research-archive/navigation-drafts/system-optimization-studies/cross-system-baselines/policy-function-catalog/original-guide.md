# 系统实验索引

优先阅读 E10–E14：它们直接对应 Omarchy 的模型资源规则、更新分支和恢复流程。其余实验说明这些策略使用的系统基础及 Agent 服务的执行边界。

## Omarchy 行为与系统基础

| 编号 | 测试对象 | 实际结果 | 证据 |
| --- | --- | --- | --- |
| <a id="E10"></a>E10 | 模型策略作用到实际进程 | Nice 0→10，CPU 权重 100→20，OOM 调整值 200→500，I/O 为 best-effort 7。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E11"></a>E11 | 更新顺序与失败分支 | 六种注入条件：普通快照失败告警后继续；包更新和启动核验失败分别在对应步骤停止。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E12"></a>E12 | 快照根参数选择 | 四项用例：有效输入替换目标子卷并保留其他选项；歧义或缺失输入被拒绝。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E13"></a>E13 | 容量、显式档位及设备规则 | 七项用例：自动选择、明确请求、容量不足与设备分支均符合源码规则。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E14"></a>E14 | 旧快照与迁移完成记录 | 五项复测：保留完成记录时跳过迁移，独立初始记录时生成配置；延期 75 与失败 42 均阻止后项。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/5a5a5468deae-guest-migration-recovery-v2-relay-v2-output.txt) |
| <a id="E01"></a>E01 | 内存软阈值 | 96 MiB 写入、256 MiB 硬上限；48 MiB 软阈值下三轮 high 为 240、241、241，解除后完成，组内 oom_kill 为 0。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/4b9a79740101-guest-resource-tests-v2-output.txt) |
| <a id="E02"></a>E02 | 文件写时复制 | 8 MiB 克隆共享区段；修改克隆 16 字节后原件哈希不变。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/4b9a79740101-guest-resource-tests-v2-output.txt) |
| <a id="E03"></a>E03 | 模型容量边界 | 32 GiB RAM、模型需求 24 GiB、桌面预留 8 GiB 时通过；需求增至 24.01 GiB 时拒绝。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/245b746eef5e-guest-function-tests-v2-output.txt) |
| <a id="E04"></a>E04 | OOM 处置范围与复测 | 首轮父组压力波及三个其他终端；改用独立实验子树并缩短观察窗口，三轮完成，后续日志没有新增 OOM 处置。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/58f107fb04a5-guest-diagnostics-output.txt) |
| <a id="E05"></a>E05 | 进程与线程计数 | TasksMax=6 时为主线程加五个子线程；上限 16 时创建八个子线程，共九个任务。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/4b9a79740101-guest-resource-tests-v2-output.txt) |
| <a id="E06"></a>E06 | Agno 并发作用域 | 单循环上限 2 时峰值 2；双循环各设 2 时合计峰值 4。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/245b746eef5e-guest-function-tests-v2-output.txt) |
| <a id="E07"></a>E07 | AIOS 请求时间片 | 25 ms 字段传给同步夹具执行器，该调用约 120 ms 后返回。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/245b746eef5e-guest-function-tests-v2-output.txt) |
| <a id="E08"></a>E08 | 快照内容范围 | 八项真实操作检查通过；旧内容保留、只读写入返回错误码 30、恢复副本独立、嵌套子卷未递归复制。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E09"></a>E09 | 压缩文件读取 | 压缩与非压缩各 38 次区间读取，共 76 次读取及完整哈希一致。 | [原始输出](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |

## 跨系统与实际服务对照

相同实验副本配置为 6 vCPU、6144 MiB 内存、100% CPU 执行上限；下表按各自测试单位统计。

<a id="M04"></a>

### M04 实际换出后读回

两系统各五轮，每轮实际换出 128 MiB，内容校验通过。

[omarchy-policy-final-pageout.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/aa5f9ce04079-omarchy-policy-final-pageout.json)；[arch-policy-final-pageout.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/182937c4016c-arch-policy-final-pageout.json)。

<a id="M05"></a>

### M05 压缩数据区段

两系统、两档压缩等级共 20 个正式文件，另有四个预热文件；每个 4 MiB 文件的编码数据区段为 256 KiB。

[omarchy-compressed-extents-audit.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/45a3bacf65e5-omarchy-compressed-extents-audit.json)；[arch-compressed-extents-audit.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/d053daca4e9c-arch-compressed-extents-audit.json)。

<a id="M07"></a>

### M07 CPU 配额与计算结果

两系统、50% / 100% 两档共 20 次，cpu.max 与目标一致、有节流记录、计算摘要一致。

[omarchy-policy-final-quota.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/2f2fafb6788d-omarchy-policy-final-quota.json)；[arch-policy-final-quota.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/6c7b0efc965c-arch-policy-final-quota.json)。

<a id="M08"></a>

### M08 真实 Agno AgentOS 工作流

四类同函数对照共 16 次工作流，含四次预热、12 次正式调用；全部 COMPLETED，对应结果一致。SQLite 有 16 条会话及 16 条运行记录，quick_check 为 ok。

[arch-agno-tasks-01.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/e7b02f911421-arch-agno-tasks-01.json)；[arch-agno-completion-audit.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/7b4c6b2a87ad-arch-agno-completion-audit.json)。

工作流与四类任务的实际实现见 [Agno 实验服务源码](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/guest-assets/agno-server.py)。

<a id="M09"></a>

### M09 快照旧内容与只读属性

Omarchy、Arch、Arch 加 Agno 常驻三种状态共 25 个正式样本，旧内容哈希与只读属性全部符合预期。

[omarchy-native-full-a.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/cc97727b23cb-omarchy-native-full-a.json)；[omarchy-native-full-b.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/26dafeadb7ca-omarchy-native-full-b.json)；[arch-native-full-a.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/826019975627-arch-native-full-a.json)；[arch-native-full-b.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/c47fc0e10611-arch-native-full-b.json)；[arch-agno-native-full.json](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/e15b001f2c3c-arch-agno-native-full.json)。

## 方法、修复和源码检查

- [补充实验方法与逐项结果](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/supplementary-results.md)。
- [补充实验首轮与修复](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/troubleshooting.md)，[跨系统实验修复记录](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/matched-troubleshooting.md)。
- [CPU 补丁与基线匹配核验（S01）](../../../../../system-optimization-studies/cross-system-baselines/policy-function-catalog/evidence/83fc54e6b798-cpu-scheduler-patch-check.json)。
- [系统实验脚本](../../../directory-indexes/scripts-79366472.md)；[跨系统脚本与原始证据入口](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/matched-evidence-map.md)。

[返回系统主报告](../../../../../research-reports/system-optimizations/implementation-and-evidence.md)。
