# Community system workload experiments

2026-12-04. 本批次审查并复用既有实验环境，新增社区工作负载的小规模实测。

**执行已结束。** 最新入口为[最终交接](../../../../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/final-execution-handoff.md)、[最终状态](../../../../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/execution-status-final-01.json)和[四份补充材料](../../../../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/README.md)。共完成 224 个正式性能轮次、82 次计划预热及补充观察；五台虚拟机均已保存。下方初始安排与最初交接单保留作历史记录。

执行顺序：环境与计时验收 → 工作负载试跑 → 分块重复对照 → 结果与根因分析。

所有原始命令、输出、环境信息、失败及复测保存在本目录。旧实验和报告不覆盖。最终结果以本目录的核验和分析为准，不把设计目标写成实测结果。

本批次不修改日用 Omarchy、内核、引导项、系统服务或既有测试数据。只建立独立测试目录和实验进程；软件工具采用独立目录和固定版本。
