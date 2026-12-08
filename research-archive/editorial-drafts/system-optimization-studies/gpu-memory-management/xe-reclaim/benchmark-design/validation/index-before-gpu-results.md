# Omarchy 系统实验夜间进展

本轮已按北京时间12月7日7:00截止，自动化已暂停，资料保留。实验与诊断聚焦系统层面，未完成项目的具体环境条件单独列明。

- [截止交付摘要](deadline-summary.md)：主要结果、仍有缺口和退出核验。
- [先读系统研究汇总](research-summary.md)：主要发现、实际证据与灵玑 OS借鉴方向。
- [执行总览与剩余条件](execution-overview.md)：实际完成、已修复问题和环境缺口。
- [剩余运行实验的交接条件](remaining-runtime-contract.md)：需要哪些环境、先验证什么、最终记录什么。
- [证据类型与结论对应](evidence-map.md)：明确实际运行、原函数验证和仍需环境的项目。
- [两份主报告的内容合并位置](report-integration-map.md)：按当前章节对应，保留主报告原件。
- [根因、修复和复测账本](root-cause-ledger.md)：哪些已解决，哪些仍受环境限制。
- [首批结果与排障](batch-01.md)
- [第二批：24轮工作集边界与回收控制流程](batch-02.md)
- [第三批：CPU观测修复与真实解压数据路径](batch-03.md)
- [第四批：组结构与Nice作用范围、调度保护状态修复](batch-04.md)
- [第五批：完成标记故障、层级权重与计时诊断](batch-05.md)
- [第六批：真实更新锁、空间检查与内存预留边界](batch-06.md)
- [第七批：空闲CPU利用与独立证据审计](batch-07.md)
- [第八批：更新入口守卫与系统级事务归属](batch-08.md)
- [第九批：快照配置不可读时的实际读取回退](batch-09.md)
- [第十批：时钟读取路径排障与全部证据复核](batch-10.md)
- [第十一批：内存恢复后的保护状态与调度参数只读复核](batch-11.md)
- [持续更新的任务交接](../../../../../../../system-optimization-studies/kernel-and-service-fixtures/analysis/handoff.md)
- [此前完整结果](../../../../../../../system-optimization-studies/kernel-and-service-fixtures/research-summary/README.md)

当前聊天的夜间自动化已暂停，没有删除调度定义。每批使用独立原始记录，保留失败及复测；后续继续实验应建立新批次并先核对环境与授权。

## 后续补测与源码归因

以下为截止后按用户新要求完成的补充，夜间自动化仍保持暂停。

- [CPU三角色完整性能对齐](cpu-performance-alignment.md)：前台、后台A、后台B分别统计，采用平均数，补充固定工作量完成时间。
- [内存：Linux机制与Omarchy配置](memory-source-attribution.md)：软阈值处理链和Omarchy实际配置分开说明。
- [更新：Arch包管理与Omarchy维护流程](update-source-attribution.md)：流程锁、迁移重试和完成记录。
- [回收：基线与补丁阶段](reclaim-source-attribution.md)：请求交接、GPU活跃保护与重复扫描。
- [存储：Omarchy采用的上游优化](storage-source-attribution.md)：直接解压到目标页及请求形态对照。
