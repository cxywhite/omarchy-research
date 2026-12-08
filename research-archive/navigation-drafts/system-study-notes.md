# Omarchy 系统调研与实验索引

本目录只承担一项职责：把系统上层报告的每个分点连接到对应的下层说明、实验结果和原始证据。日常阅读不需要打开夜间批次记录。

## 阅读顺序

1. [系统优化上层报告](../../research-reports/system-optimizations/overview.md)：先看 Omarchy 改了什么、解决什么问题。
2. [系统层完整调研报告](../../research-reports/system-optimizations/implementation-and-evidence.md)：查看源码流程、对照基础和完整解释。
3. 本页下面的分点索引：只在需要核对实验和证据时进入。

```text
上层报告
   ↓
一份系统下层报告
   ↓
本页按分点选择实验结果
   ↓
原始脚本、逐轮输出和源码快照
```

## 分点实验与结果

### 1 CPU 与资源竞争

**研究问题：** Omarchy 降低本地模型的资源优先级后，前台任务获得多少收益，后台模型付出多少代价。

- [CPU 三角色完整性能结果](../../system-optimization-studies/cpu-scheduling/foreground-background-results.md)：一个前台任务与两个后台任务同时竞争 CPU。后台组权重从100降到20后，前台平均CPU份额从50.25%升至84.01%；两个后台吞吐分别下降65.82%和68.29%，三项合计吞吐变化为+0.76%。
- [同组 Nice 补充实验](../../system-optimization-studies/cpu-scheduling/group-and-task-priorities.md)：区分组间 `CPUWeight` 与组内 `Nice` 的作用范围。
- 下层解释：[完整报告第2节](../../research-reports/system-optimizations/implementation-and-evidence.md#2-cpubore-之外还有资源组与唤醒路径修正)。

### 2 Intel Xe GPU 回收

**研究问题：** 内存压力下，哪些 GPU 数据值得搬动，哪些扫描和备份可以省掉。

- [回收改进的完整流程](../../system-optimization-studies/gpu-memory-management/xe-reclaim/behavior-overview.md)：用 BO 生命周期说明可丢弃、备份、近期活跃保护和停止重复扫描。
- [补丁阶段与源码归因](../../system-optimization-studies/gpu-memory-management/xe-reclaim/source-analysis.md)：区分 Linux/TTM 已有能力、外部补丁和 Omarchy 内核包追加修改。
- [性能证据汇总](../../system-optimization-studies/gpu-memory-management/performance-evidence.md)：本机 RTX 4060 只测显式搬运成本；Intel Xe 的实际收益采用社区实机记录，两类证据分开使用。
- [Intel Xe 社区实机数据](../../system-optimization-studies/gpu-memory-management/xe-reclaim/community-results.md)与[本机 NVIDIA 搬运实验](../../system-optimization-studies/gpu-memory-management/nvidia-transfer-costs/analysis.md)：分别保存原始数据和适用范围。
- 功能检查结果：所有候选都因近期活跃而保留时，停止判断把扫描调用从3次降到1次；持续压力解除保护，内存恢复后清除失败状态。
- 下层解释：[完整报告第3节](../../research-reports/system-optimizations/implementation-and-evidence.md#3-gpu减少无效搬动优先保留近期使用的数据)。

### 3 AMD 与 NVIDIA 驱动交付

**研究问题：** Omarchy 对其他 GPU 路径增加了什么，哪些属于性能优化，哪些属于驱动构建与兼容处理。

- [AMD 与 NVIDIA 源码归因](../../system-optimization-studies/driver-build-and-compatibility/source-analysis.md)：AMD 为特定 APU 的 IOMMU DMA 路径与显示修复；NVIDIA 为自定义内核匹配模块的构建、签名、版本联动及580xx兼容补丁。
- 本分点以源码和构建流程核验为主，不与 Intel Xe 回收实验合并。

### 4 内存申请、回收与服务分组

**研究问题：** 内核如何保留申请者原本的要求，系统如何把保护和处置规则作用到真正执行任务的服务。

- [Linux机制与Omarchy配置归因](../../system-optimization-studies/memory-management/resource-boundaries-and-reclaim.md)：分别说明 `memory.high`、`MemoryLow`、`systemd-oomd` 与 Omarchy 的具体分组和参数。
- [系统补充实验第1、4、6节](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md)：验证限制应绑定实际执行服务、申请大小和处理提示应一起交接，以及压力触发和候选范围。
- 代表性结果：客户端只发请求、服务实际分配64 MiB时，把48 MiB软阈值放在客户端组没有触发处理；放在服务组后，三轮记录13、16、13次 `high` 事件。
- 下层解释：[完整报告第4和第6节](../../research-reports/system-optimizations/implementation-and-evidence.md#4-内存修正回收判断并减少交换后的集中等待)。

### 5 Btrfs 数据路径、快照与恢复

**研究问题：** 读取压缩数据时省下多少复制，更新前快照怎样成为可选择的启动状态。

- [存储源码归因与复制量实验](../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-analysis.md)：完整读取128 KiB时，搬到目标页的额外复制从131072字节降为0；只读取最后1字节时，省下的目标复制为1字节，前缀仍需解压。
- [系统补充实验第3节](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md)：验证快照保留选择器和配置变化的影响。
- [完整报告第5节](../../research-reports/system-optimizations/implementation-and-evidence.md#5-文件系统与-io减少一次复制并把快照变成启动状态)：说明直接解压、启动镜像、根参数替换和恢复迁移。

### 6 更新可靠性

**研究问题：** 更新中断后如何避免重复配置，并让旧机器真正采用新版系统设置。

- [更新流程上层说明](../../system-optimization-studies/updates-and-recovery/configuration-migrations/behavior-overview.md)：用配置迁移和完成记录解释中断后继续执行。
- [更新源码归因](../../system-optimization-studies/updates-and-recovery/configuration-migrations/source-analysis.md)：区分 Arch 包管理能力与 Omarchy 的流程锁、迁移顺序、完成标记和后置处理。
- [系统补充实验第2节](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md)：配置步骤失败时不写完成标记，修复后重跑；配置成功但记录失败时会再次执行，因此迁移脚本需要幂等。
- 下层解释：[完整报告第5.5至5.6节](../../research-reports/system-optimizations/implementation-and-evidence.md#55-实验-e11更新链对不同失败采用不同处理)。

## 原始证据与阶段记录

- [系统机制实验结果](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/README.md)：正式结果、执行状态、逐项记录和复现入口。
- [原始系统实验目录](../../system-optimization-studies/kernel-and-service-fixtures/README.md)：脚本、夹具、逐轮输出和哈希。
- [证据类型映射](../../system-optimization-studies/evidence-catalog.md)：实验问题与原始证据类型对应关系。
- [系统研究记录归档](../system-study-notes/README.md)：逐批进展、旧汇总、执行交接和根因账本，仅用于追溯过程。

当前目录中的专题文档用于支撑上述六个分点。阶段性批次和旧入口已经归档，不再作为日常阅读路径。