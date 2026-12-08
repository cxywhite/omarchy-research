# 系统实验：实现、逐轮结果与本地复测

本目录按原实验单元保存实现、合成输入、逐轮输出、分析和核验；新测试的准备和命令见 [environment-setup.md](environment-setup.md)。先读对应协议，再读脚本与数据。

```text
报告结论
  └─ 实验单元
       ├─ analysis/   方法、汇总、修复说明
       ├─ scripts/    当时实际使用的代码
       ├─ sources/    小型输入、生成器或源码夹具
       ├─ evidence/   逐轮原始测量及诊断结果
       └─ validation/ 数值检查与来源指纹
```

| 报告问题 | 实验与实现 | 实测/分析入口 |
| --- | --- | --- |
| CPU组间权重与组内Nice分别改变谁 | [Nice夹具](cpu-nice-metrics-2026-12-07/scripts/guest-probe.py)、[协议](cpu-nice-metrics-2026-12-07/analysis/protocol.md) | [全部18轮及汇总](cpu-nice-metrics-2026-12-07/analysis/summary.json)、[原始逐轮](cpu-nice-metrics-2026-12-07/evidence/) |
| 前台收益与两个后台的代价 | [固定窗口](cpu-performance-alignment-2026-12-07/scripts/guest-window.py)、[相同工作量](cpu-performance-alignment-2026-12-07/scripts/guest-fixed.py)、[冻结工作量](cpu-performance-alignment-2026-12-07/analysis/fixed-work-freeze.json) | [三角色汇总](cpu-performance-alignment-2026-12-07/analysis/per-role-metrics.md)、[完整数字](cpu-performance-alignment-2026-12-07/analysis/aligned-results.json)、[逐轮数据](cpu-performance-alignment-2026-12-07/evidence/) |
| memory.high限制应配置到执行服务 | [真实RPC夹具](system-followup-2026-12-06/scripts/guest-rpc-budget.py)、[内存工作集夹具](system-followup-2026-12-06/scripts/overnight-memory-boundary.py) | [系统补充逐项分析](system-followup-2026-12-06/analysis/)、[各批原始输出](system-followup-2026-12-06/evidence/) |
| 回收请求大小与提示如何一起交接 | [基础C夹具](system-followup-2026-12-06/scripts/mm-request-fixture.c)、[完整标志组合](system-followup-2026-12-06/scripts/mm-request-extended.c) | [编译和逐项输出](system-followup-2026-12-06/evidence/compiled-fixtures-01/)、[归因核验](reclaim-attribution-2026-12-07/validation/) |
| Xe何时停止重复扫描、恢复后如何清除状态 | [控制函数夹具](system-followup-2026-12-06/scripts/overnight-xe-control.py)、[恢复状态夹具](system-followup-2026-12-06/scripts/overnight-recovery-state.py) | [控制输出](system-followup-2026-12-06/evidence/overnight-xe-control-02/results.json)、[恢复输出](system-followup-2026-12-06/evidence/overnight-recovery-state-02/results.json) |
| GPU搬运的实际成本 | [Windows CUDA Driver API实验](nvidia-residency-cost-2026-12-07/scripts/driver-probe.py)、[方法](nvidia-residency-cost-2026-12-07/analysis/native-protocol.md) | [20轮正式结果](nvidia-residency-cost-2026-12-07/analysis/native-summary.json)、[逐轮证据](nvidia-residency-cost-2026-12-07/evidence/) |
| Intel Xe社区实机数据 | [来源材料](xe-community-evidence-2026-12-07/sources/)、[逐项证据表](xe-community-evidence-2026-12-07/analysis/evidence-catalog.json) | [数字与原帖核对](xe-community-evidence-2026-12-07/validation/metric-source-check.json) |
| Btrfs直接解压减少的复制 | [libzstd路径对照夹具](system-followup-2026-12-06/scripts/overnight-zstd-paths.py) | [五种请求与全部计数](system-followup-2026-12-06/evidence/overnight-batch-03/overnight-zstd-paths-01.json)、[五行表逐项核验](storage-attribution-2026-12-07/validation/table-all-rows-01/verification.json) |
| 更新锁、迁移失败与标记重试 | [锁](system-followup-2026-12-06/scripts/overnight-update-lock.py)、[迁移](system-followup-2026-12-06/scripts/overnight-migration-edges.py)、[标记交接](system-followup-2026-12-06/scripts/overnight-marker-handoff.py) | [锁输出](system-followup-2026-12-06/evidence/overnight-batch-06/guest-files/results.json)、[迁移输出](system-followup-2026-12-06/evidence/overnight-migration-edges-01/results.json)、[标记输出](system-followup-2026-12-06/evidence/overnight-marker-handoff-02/results.json) |
| 内存保护迁移后置条件 | [修复后完整集成实验](session-memory-migration/session-memory-migration-02/README.md)、[原始实验脚本](session-memory-migration/session-memory-migration-02/scripts/run-experiment.py) | [最终结果](session-memory-migration/session-memory-migration-02/evidence/result.json)、[首轮根因](session-memory-migration/session-memory-migration-01/root-cause.md) |
| 早期E01–E14及跨系统M系列 | [早期索引](early-system-evidence/README.md)、[原脚本](early-system-comparison/scripts/)、[跨系统工作负载](cross-system-lab-2026-12-04/guest-assets/workload.py) | [原输出](early-system-evidence/evidence/)、[跨系统输出](cross-system-lab-2026-12-04/evidence/) |
| CS01–CS05：竞争、归属、解压、事件和模型线程 | [CPU夹具](community-system-tests-2026-12-04/scripts/cs-fixture-4g-v2.py)、[解压](community-system-tests-2026-12-04/scripts/cs-expand-4g-v3.py)、[模型](community-system-tests-2026-12-04/scripts/cs-inference-4g-v2.py) | [分析](community-system-tests-2026-12-04/analysis/)、[逐轮原始结果](community-system-tests-2026-12-04/evidence/)、[原始C工作负载](community-system-tests-2026-12-04/sources/cs-worker.c) |

## 原始记录与脱敏

数值、工作量、轮次、方法和失败记录均保留。用户名、私人目录、内网地址、机器UUID和MAC在发布副本中转换为稳定示例值。JSONL原始输出按顺序保存为同名JSON的`records`数组；日志扩展名增加`.txt`，便于浏览并避免被通用忽略规则排除。

来源与SHA-256映射见[系统材料清单](../../../manifests/system-materials-map.json)。数据整理没有重新执行实验；新提供的便携下载与单次测试入口是复现实验辅助代码，原始结果仍对应本目录保存的原实验脚本。
