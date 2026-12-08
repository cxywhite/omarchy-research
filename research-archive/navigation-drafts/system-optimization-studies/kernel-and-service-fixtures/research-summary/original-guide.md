# Omarchy 系统补充实验结果

本轮围绕 Omarchy 的系统参数、升级恢复流程与内核代码改动展开，为灵玑 OS 提供可复核的借鉴依据。

- [结果与分析](../../../../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md)：主要发现、具体示例和实验结果。
- [完整执行状态](../../../../../system-optimization-studies/kernel-and-service-fixtures/research-summary/execution-status.md)：与 SX01—SX07、G1—G3 逐项对应，列出已执行内容与剩余条件。
- [逐项实验记录](../../../../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-records.md)：每个用例的输入、实际输出、结论与原始证据。
- [复现脚本与原始输出](../../../../../system-optimization-studies/kernel-and-service-fixtures/README.md)。

实际系统测试使用独立 Arch 客体，运行内核为 7.3.6-arch1-2；代码测试使用固定源码提取的函数和隔离夹具。既有 Omarchy CPU 份额实验直接复用，并保留原版本和环境标签。两份主调研报告仍位于原交付入口，本目录是新增实验材料。
