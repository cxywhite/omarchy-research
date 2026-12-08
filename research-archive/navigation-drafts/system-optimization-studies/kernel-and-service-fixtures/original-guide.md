# System follow-up experiment archive

本目录保存系统补充实验脚本、原始输出、来源与分析。

- [结果报告入口](../../../../system-optimization-studies/kernel-and-service-fixtures/research-summary/README.md)
- [逐项记录](../../../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-records.md)
- [数值汇总](../../../../system-optimization-studies/kernel-and-service-fixtures/analysis/run-summary-01.json)
- [迁移七场景](../../../../system-optimization-studies/updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json)
- [Snapper 原函数编译](../../../../system-optimization-studies/updates-and-recovery/snapshot-retention/evidence/snapper-original-01/build.json)与[最终输入复核](../../../../system-optimization-studies/updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json)
- [分类、请求交接与 OOM 决策](../../../../system-optimization-studies/kernel-and-service-fixtures/evidence/compiled-fixtures-01/results.json)
- [Btrfs、交换、Xe、调度边界](../../../../system-optimization-studies/kernel-and-service-fixtures/evidence/kernel-boundaries-01/results.json)
- [客体原始记录副本](../../directory-indexes/guest-records-01-367a2120.md)
- [夹具问题与修复](../../../../system-optimization-studies/kernel-and-service-fixtures/analysis/troubleshooting.md)

## 复现方式

scripts 中各生成器使用专属输出目录，并在目录已存在时停止；复现时应建立新批次输出目录，保留当前证据。内存客体脚本通过已有 lab-ssh.py 传入隔离客体标准输入，原命令记录在每个 JSON 的 command 字段。手动执行前核对脚本、内存预算、客体身份和 AGENTS.md。

源码函数的运行是普通用户态 C/C++ 程序；不加载内核模块。kernel-boundaries 使用提取原函数及明确的内核结构替身；Snapper 保留原数量与过滤函数，元数据全部在内存中。编译器、输入、程序及来源哈希随记录保存。

本目录中 backups 是实验客体启动前的保护副本。不要把旧保存状态单独套回后来变化的磁盘，不执行自动清理或删除。
