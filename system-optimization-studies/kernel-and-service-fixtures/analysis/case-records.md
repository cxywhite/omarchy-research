# 逐项实验记录

每节分开记录具体输入、观察和含义。源码函数测试、真实客体运行与历史数据复用分别标明。

## 1 迁移重试：原脚本运行

| 用例 | 输入 | 实际结果 | 含义 |
| --- | --- | --- | --- |
| [MR01](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | 全部成功后重跑 | 退出 0→0；轨迹 A→B→C；B 配置 1 行 | 完成标记使第二次调用跳过成功项 |
| [MR02](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | B 写入前返回 42，依赖补齐后重跑 | 退出 42→0；轨迹 A→B→B→C；B 配置 1 行 | A 不重复，失败项 B 和后续 C 得到执行 |
| [MR03](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | B 追加配置后返回 42 | 退出 42→0；轨迹 A→B→B→C；B 配置 2 行 | B 的重复副作用留在配置中 |
| [MR04](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | B 检查配置再补齐，首次仍返回 42 | 退出 42→0；轨迹 A→B→B→C；B 配置 1 行 | 相同重试轨迹只留一份配置 |
| [MR05](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | B 返回 75 延期，随后依赖满足 | 退出 0→0；轨迹 A→B→B→C；B 配置 1 行 | 延期暂不记录 B，也不执行 C |
| [MR06](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | 完成标记存在，但三个配置均缺失 | 退出 0→0；轨迹 无；B 配置 0 行 | 完成标记不会主动检查配置是否还存在 |
| [MR07](../../updates-and-recovery/transaction-and-migration-fixtures/evidence/migration-run-01/results.json) | 配置缺失且无完成标记 | 退出 0→0；轨迹 A→B→C；B 配置 1 行 | 重新执行后配置与标记一同建立 |

## 2 快照：原始 C++ 数量选择与原迁移前缀

SN 输入已统一为时间与编号递增，使用同一个原函数编译产物复核。

| 用例 | 输入 | 拟清理 ID | 具体含义 |
| --- | --- | --- | --- |
| [SN01](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 15 个快照，用户 25/10 限额 | 无 | 数量未触及限额 |
| [SN02](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 相同快照，Omarchy 5/5、年龄 0 | [1, 3, 4, 5, 6, 8, 9, 10] | 最新恢复点 15 及重要项 2、7 保留 |
| [SN03](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 相同旧快照，只恢复两小时年龄 | [1, 3, 4, 5, 6, 8, 9, 10] | 旧记录已超过两小时，年龄恢复不改变本例名单 |
| [SN04](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 相同快照，只恢复 25/10 限额 | 无 | 数量保护恢复，全部保留 |
| [SN05](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 追加三组事务快照，用户策略 | 无 | 升级前恢复点 15 保留 |
| [SN06](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 追加三组事务快照，Omarchy 策略 | [1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15] | 恢复点 15 被后续快照挤入候选；16/17 配对完整保留 |
| [SN07](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 追加事务快照，只恢复两小时年龄 | [1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15] | 恢复点 15 已超过年龄期限，仍入选 |
| [SN08](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 追加事务快照，只恢复数量限额 | 无 | 恢复点 15 保留 |
| [SN09-age-boundary](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 30 恰好两小时、31 少一秒，限额为 0 | [30] | 年龄相等时允许入选，少一秒受保护 |
| [SN10-active-default](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 30 为默认、31 为活动，限额及最小年龄为 0 | 无 | 默认和活动状态覆盖数量选择 |
| [SN11-pair-split](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 40/41 成对，但数量选择只选中 40 | 无 | 单端候选被配对过滤移除 |
| [SN12-pair-together](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 40/41 同时超过限额及年龄 | [40, 41] | 两端可同时进入候选 |
| [SN13-other-algorithm](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | timeline 和无清理类别记录 | 无 | 数量选择不处理其他类别 |
| [SN14-fresh-zero-age](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 新恢复点后又有六个快照，年龄 0 | [60, 61] | 刚创建的恢复点也受数量限额影响 |
| [SN15-fresh-two-hour-age](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 同一新清单，年龄改为两小时 | 无 | 保护期使新恢复点及其他新记录保留 |
| [TL01-original-yes](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 配置仍为 yes | 无 | 本条件未输出时间线候选 |
| [TL02-template-no](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 模板配置为 no | [22, 23] | 选出时间线记录，普通数量快照不在其中 |
| [TL03-no-timeline](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | no，但清单没有时间线记录 | 无 | 本条件未输出时间线候选 |
| [TL04-missing-config](../../updates-and-recovery/snapshot-retention/evidence/snapshot-input-review-01/results.json) | 配置文件缺失 | 无 | 本条件未输出时间线候选 |

## 3 逐页内存压力：实际 Arch 客体

每轮分配 64 MiB，对全部 16384 页写入一个字节并读回，校验和均为 2013440。硬上限 256 MiB。

| 轮次 | 软阈值 | high 事件 | PSI 停顿 | 耗时 | OOM |
| --- | --- | ---: | ---: | ---: | ---: |
| [1](../evidence/guest-records-01/extended-checks-page-48-01.json) | 48 MiB | 137 | 3.930590 秒 | 13.135571 秒 | 0 |
| [2](../evidence/guest-records-01/extended-checks-page-48-02.json) | 48 MiB | 117 | 4.703877 秒 | 10.994481 秒 | 0 |
| [3](../evidence/guest-records-01/extended-checks-page-48-03.json) | 48 MiB | 153 | 5.376210 秒 | 13.450724 秒 | 0 |
| [1](../evidence/guest-records-01/extended-checks-page-256-01.json) | 256 MiB | 0 | 0.000000 秒 | 0.201669 秒 | 0 |
| [2](../evidence/guest-records-01/extended-checks-page-256-02.json) | 256 MiB | 0 | 0.000000 秒 | 0.046185 秒 | 0 |
| [3](../evidence/guest-records-01/extended-checks-page-256-03.json) | 256 MiB | 0 | 0.000000 秒 | 0.164488 秒 | 0 |

48 MiB 的三轮都命中回收与节流路径；256 MiB 的三轮均未命中。初始首尾校验试跑另存 guest-records-01/followup-memory-*，不与本组逐页数据混池。

## 4 调用者与服务端：实际本机 RPC

| 轮次 / 条件 | 调用者软阈值 | 服务软阈值 | 服务 high 事件 | 服务 PSI | 观察 |
| --- | ---: | ---: | ---: | ---: | --- |
| [1](../evidence/guest-records-01/extended-checks-rpc-budget-01.json) | 48 MiB | 256 MiB | 0 | 0.000000 秒 | 只限制调用者没有触发服务端压力 |
| [1](../evidence/guest-records-01/extended-checks-rpc-budget-01.json) | 256 MiB | 48 MiB | 13 | 0.459179 秒 | 压力落在执行服务；调用者事件不变 |
| [2](../evidence/guest-records-01/extended-checks-rpc-budget-02.json) | 48 MiB | 256 MiB | 0 | 0.000000 秒 | 只限制调用者没有触发服务端压力 |
| [2](../evidence/guest-records-01/extended-checks-rpc-budget-02.json) | 256 MiB | 48 MiB | 16 | 0.344148 秒 | 压力落在执行服务；调用者事件不变 |
| [3](../evidence/guest-records-01/extended-checks-rpc-budget-03.json) | 48 MiB | 256 MiB | 0 | 0.000000 秒 | 只限制调用者没有触发服务端压力 |
| [3](../evidence/guest-records-01/extended-checks-rpc-budget-03.json) | 256 MiB | 48 MiB | 13 | 0.422651 秒 | 压力落在执行服务；调用者事件不变 |

上述 RPC 用例校验每块首尾，总值为 1856；执行服务每次自行退出。进程树三轮均得到“普通子进程与父进程同组、独立 scope 与调用者不同组”，原始 PID 和路径见下列记录。

- [进程树第 1 轮](../evidence/guest-records-01/extended-checks-tree-01.json)
- [进程树第 2 轮](../evidence/guest-records-01/extended-checks-tree-02.json)
- [进程树第 3 轮](../evidence/guest-records-01/extended-checks-tree-03.json)

## 5 内存申请分类与交接：独立 C 函数夹具

| 输入 / 场景 | 实际输出 | 说明 |
| --- | --- | --- |
| 完整透明大页标志，阶数 1 或 9 | 8207 前为否，8207 后为是 | 新增标志组合识别生效 |
| 阶数 0，或含必须成功标志 | 分类为否 | 不进入可回退处理 |
| 大阶数可回退请求后追加小阶数常规请求 | 最大阶数 9、提示常规 | 常规要求保留到消费 |
| 原子更新期间另一请求已变成阶数 11、常规 | 冲突后读取新状态，最终仍为 11、常规 | 没有用旧值覆盖新请求 |
| 冲突后还需添加常规提示 | 两次 CAS 尝试，得到阶数 7、常规 | 重算后提交合并状态 |
| 取走提示与旧阶数清零之间到达阶数 5 请求 | 旧实现待处理阶数 0，新实现 5 | 复现分字段交接丢失阶数的交错 |
| 固定种子 20261206，10000 批，每批 1–8 请求 | 每批最大阶数和合并提示与独立集合模型一致 | 检查串行合并及消费清零 |
| 2048 标志组合 × 三种阶数 | 6144 个结果与预期一致，其中新增识别改变两个输入 | 全部单个输入输出保存在 JSONL |

证据：[编译与摘要](../evidence/compiled-fixtures-01/results.json)、[逐输入分类结果](../evidence/compiled-fixtures-01/mm-stdout.json)。负向自检实际退出 73。

## 6 Btrfs、交换、Xe 和调度：原函数边界

| 用例 | 实际观察 | 对应条件 |
| --- | --- | --- |
| [BT01-prefix](../evidence/kernel-boundaries-01/results.json) | 跳过 4096 字节，页内偏移 -1 | 目标页之前的前缀 |
| [BT02-full-page](../evidence/kernel-boundaries-01/results.json) | 可写 4096 字节，页内偏移 0 | 对齐到完整目标页 |
| [BT03-last-byte](../evidence/kernel-boundaries-01/results.json) | 可写 1 字节，页内偏移 4095 | 页内最后一个字节 |
| [BT04-subpage](../evidence/kernel-boundaries-01/results.json) | 可写 1024 字节，页内偏移 512 | 页内偏移 512、长度 1024 |
| [BT05-gap](../evidence/kernel-boundaries-01/results.json) | 跳过 4096 字节，页内偏移 -1 | 目标段间空隙 |
| [BT06-underflow-prefix](../evidence/kernel-boundaries-01/results.json) | 跳过 4096 字节，页内偏移 -1 | 起始地址下溢后的前缀 |
| [BT07-underflow-page](../evidence/kernel-boundaries-01/results.json) | 可写 4096 字节，页内偏移 0 | 起始地址下溢后的页定位 |
| [SW00](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=0、合并页=0、已入队=0 |
| [SW01](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=0、合并页=0、已入队=0 |
| [SW02](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=1、合并页=0、已入队=0 |
| [SW03](../evidence/kernel-boundaries-01/results.json) | 刷新调用 1 次 | 同步=1、写=1、合并页=0、已入队=0 |
| [SW04](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=0、合并页=1、已入队=0 |
| [SW05](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=0、合并页=1、已入队=0 |
| [SW06](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=1、合并页=1、已入队=0 |
| [SW07](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=1、合并页=1、已入队=0 |
| [SW08](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=0、合并页=0、已入队=1 |
| [SW09](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=0、合并页=0、已入队=1 |
| [SW10](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=1、合并页=0、已入队=1 |
| [SW11](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=1、合并页=0、已入队=1 |
| [SW12](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=0、合并页=1、已入队=1 |
| [SW13](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=0、合并页=1、已入队=1 |
| [SW14](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=0、写=1、合并页=1、已入队=1 |
| [SW15](../evidence/kernel-boundaries-01/results.json) | 刷新调用 0 次 | 同步=1、写=1、合并页=1、已入队=1 |
| [XE01-auto-boundary](../evidence/kernel-boundaries-01/results.json) | 保留活跃对象 | 自动 1/5，200/1000 页恰好在边界 |
| [XE02-auto-too-large](../evidence/kernel-boundaries-01/results.json) | 不触发该活跃保护 | 自动 1/5，201/1000 页超过边界 |
| [XE03-old-eighth](../evidence/kernel-boundaries-01/results.json) | 不触发该活跃保护 | 原 1/8 门槛，同一个 200 页对象 |
| [XE04-no-size-limit](../evidence/kernel-boundaries-01/results.json) | 保留活跃对象 | 除数为 0，关闭大小门槛 |
| [XE05-window-exact](../evidence/kernel-boundaries-01/results.json) | 不触发该活跃保护 | 时间差恰好为 1000 ms |
| [XE06-window-inside](../evidence/kernel-boundaries-01/results.json) | 保留活跃对象 | 时间差比窗口少 1 ns |
| [XE07-never-submitted](../evidence/kernel-boundaries-01/results.json) | 不触发该活跃保护 | 提交时间为 0 |
| [XE08-fault-mode](../evidence/kernel-boundaries-01/results.json) | 不触发该活跃保护 | 故障模式地址空间 |
| [XE09-disabled](../evidence/kernel-boundaries-01/results.json) | 不触发该活跃保护 | 活跃窗口设为 0 |
| [SC00](../evidence/kernel-boundaries-01/results.json) | 正向额度 0 ns | 休眠不足基准时间片的四分之一 |
| [SC01](../evidence/kernel-boundaries-01/results.json) | 正向额度 1000 ns | 恰好达到四分之一 |
| [SC02](../evidence/kernel-boundaries-01/results.json) | 正向额度 0 ns | 不是唤醒路径 |
| [SC03](../evidence/kernel-boundaries-01/results.json) | 正向额度 0 ns | 对象仍为当前任务 |
| [SC04](../evidence/kernel-boundaries-01/results.json) | 正向额度 0 ns | 执行开始时间为 0 |

## 7 systemd-oomd 决策片段

| 用例 | 输入与实际结果 |
| --- | --- |
| [swap-trigger-0](../evidence/compiled-fixtures-01/results.json) | 内存 89.99%、交换 90.01%，进入交换处置=0 |
| [swap-trigger-1](../evidence/compiled-fixtures-01/results.json) | 内存 90.01%、交换 89.99%，进入交换处置=0 |
| [swap-trigger-2](../evidence/compiled-fixtures-01/results.json) | 内存 90.00%、交换 90.00%，进入交换处置=0 |
| [swap-trigger-3](../evidence/compiled-fixtures-01/results.json) | 内存 90.01%、交换 90.01%，进入交换处置=1 |
| [swap-candidate](../evidence/compiled-fixtures-01/results.json) | 总交换 10000、门槛 500；恰好 500 排除，普通 800 候选先于 avoid 900 候选 |
| [pressure-ranking](../evidence/compiled-fixtures-01/results.json) | 选择回收增量 50 的 highest-pgscan，而非交换使用最高的组 |
| [pressure-trigger-0](../evidence/compiled-fixtures-01/results.json) | 压力超过阈值 9 秒，距回收 0 秒；进入候选搜索=0 |
| [pressure-trigger-1](../evidence/compiled-fixtures-01/results.json) | 压力超过阈值 10 秒，距回收 0 秒；进入候选搜索=1 |
| [pressure-trigger-2](../evidence/compiled-fixtures-01/results.json) | 压力超过阈值 10 秒，距回收 31 秒；进入候选搜索=0 |
| [pressure-trigger-3](../evidence/compiled-fixtures-01/results.json) | 压力超过阈值 10 秒，距回收 30 秒；进入候选搜索=1 |

压力持续时长和回收时间使用源码分支的合成输入；不把这些行记作完整 systemd 守护进程或真实终止测试。

## 8 计时验收与复用数据

| CPU | 阻塞唤醒 P95 | 最大延迟 |
| --- | ---: | ---: |
| 0 | 335.450 ms | 434.557 ms |
| 1 | 68.896 ms | 83.167 ms |
| 2 | 195.676 ms | 244.032 ms |
| 3 | 103.483 ms | 148.355 ms |
| 4 | 106.620 ms | 156.608 ms |
| 5 | 146.642 ms | 172.979 ms |

每个 CPU 40 次绝对计划时间、50 ms 间隔；原始逐次结果随汇总保存。额外 vCPU 活跃两个试次的 P95 分别为 2862.968、2871.070 ms。未开展新周期正式矩阵。

既有持续计算 12 轮已重新计算中位数，结果及原路径哈希见 [汇总 reused_cpu](run-summary-01.json)。

## 9 服务子进程与原压力状态机补测

| 轮次 | 子进程权重 / Nice | 软阈值 | high 事件 | CPU 组新增记账 |
| --- | --- | --- | ---: | ---: |
| [1](../evidence/guest-records-01/extended-checks-service-child-01.json) | 20 / 10 | 48 MiB | 53 | 2.735167 秒 |
| [2](../evidence/guest-records-01/extended-checks-service-child-02.json) | 20 / 10 | 48 MiB | 29 | 2.706671 秒 |
| [3](../evidence/guest-records-01/extended-checks-service-child-03.json) | 20 / 10 | 48 MiB | 44 | 1.687203 秒 |

三轮子进程和服务处于相同组，摘要均为 978039e3a992c19ae9d279a15ac84d6166fde7a9bb49ff9028446767169235a1，另在宿主用相同 250000 次计算独立复核。数据及来源哈希见 [补测汇总](additional-results-01.json)。这些 CPU 记账用于检查消耗归属。

原始 oomd_pressure_above 在 50%/20 秒与 60%/10 秒两条件各回放 14 个状态，输出包含压力、首次超限时刻和是否达到持续条件。55% 持续 20 秒只达到前者；压力回落后 61% 持续 10 秒只达到后者；60% 恰好等于后者阈值时清空其计时。完整逐状态值见 [28 条原函数输出](../../memory-management/allocation-and-service-fixtures/evidence/pressure-state-original-01/results.json)。时间、集合和单条上下文由适配层提供，原函数体保持不变。

## 10 记录层次

原脚本、原函数、源码分支重放、真实 Linux 进程组和历史性能复用分别记录。全部设计的执行范围与仍需环境的项目见 [完整状态](../research-summary/execution-status.md)。
