# 第六批：更新互斥、空间检查与系统内存预留

## 1 更新入口用真实文件锁避免并发执行

Omarchy更新主流程先检查是否已经持有更新锁，否则从锁入口重新执行。锁入口使用Linux的flock，锁状态由打开的文件描述符维持；锁文件中的PID用于诊断提示。

**实际实验。** 在隔离Arch客体新建专属目录，执行固定提交的原锁脚本。被保护的工作只是等待输入后正常退出的测试进程，实际flock、readlink、stat均使用客体现有工具。

~~~text
测试工作A获得锁，进入等待
    |
    +-- 继承锁描述符的检查：已持锁
    +-- 关闭继承描述符的检查：未持锁
    +-- 独立工作B竞争：被拒绝，B的目标命令未执行
    |
A正常退出 -> 锁文件仍存在 -> 新工作可以获得锁
~~~

七条记录覆盖以上路径和输入保护：竞争者退出1并显示持有者PID，竞争前后诊断内容一致；重新获取退出0；新建755目录被拒绝，锁路径为目录时被拒绝；未提供目标命令返回2。

**分析。** 该入口把系统更新的互斥规则集中在一个地方，同时保留可继承的持锁状态。锁文件存在本身不会阻止下一次更新，竞争者也不会擦掉当前持有者的诊断信息。灵玑 OS可以参考这一点，为升级、迁移或其他不可并行维护流程建立统一入口，并把“锁文件残留但已释放”和“仍有进程持锁”分开测试。

来源：[固定原锁脚本](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update-lock)、[更新入口](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update)；实验：[登记](../../system-optimization-studies/updates-and-recovery/transaction-and-migration-fixtures/analysis/update-lock-protocol.md)、[实际执行与保存的文件](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-06/guest-files/results.json)。本地完整仓库提交为58a8c6a，此次将此前分析子集缺少的锁源码补入证据。

## 2 空间检查区分门槛值，查询失败的策略也要明确

Omarchy更新前检查根文件系统可用空间，门槛为10GiB。本批运行原检查脚本，由df替身提供合成返回值；不改变真实磁盘。

| 输入 | 实际处理 |
| --- | --- |
| 比10GiB少1字节 | 返回1，提示空间不足 |
| 恰好10GiB、或多1字节 | 返回0 |
| 返回空字段、非数字字段 | 返回0，没有不足提示 |
| df失败且没有数字 | 返回0 |
| 显式force=1、合成空间仅1字节 | 跳过df，返回0 |
| df返回失败但仍输出数字1 | 根据数字判定不足，返回1 |

共八种输入。代码以成功解析到的数字检查门槛，查询异常不阻止继续。这是更新入口的实际选择；灵玑 OS可以在维护策略中明确“空间确实不足”与“空间无法查询”各如何处理，并为异常返回单列用例。

来源：[原空间检查](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update-requires-free-space)；实验：[八组输出](../../system-optimization-studies/kernel-and-service-fixtures/evidence/system-guards-01/results.json)。

## 3 大内存机器为系统预留空间，限制范围由资源组决定

Omarchy在报告内存达到56GiB时，为app-graphical.slice计算“总内存减11GiB”的硬上限。该组包含受此规则管理的图形应用及其工作进程；模型组app-models.slice是其同级组。这里研究的是资源组边界和系统保留预算，没有执行桌面测试。

~~~text
app.slice
  +-- app-graphical.slice  上限 = 总内存 - 11GiB
  +-- app-models.slice     位于上述上限范围之外

例：报告内存64GiB -> app-graphical上限53GiB
~~~

**函数前缀实验。** 原脚本后半段包含配置替换和清理动作，本批只执行文件读取、门槛判断和算术部分，将拟生成值输出到记录；没有写入或应用真实配置。八组输入包含门槛及取整边界。

| 合成报告内存 | 拟生成上限 |
| --- | --- |
| 比56GiB少1KiB | 不生成 |
| 恰好56GiB | 45GiB |
| 56GiB加1023KiB | 仍为45GiB，按MiB向下取整 |
| 56GiB加1024KiB | 45GiB再加1MiB |
| 64GiB | 53GiB |
| 128GiB | 117GiB |
| 字段非法或缺失 | 不生成 |

11GiB预留来自源码指定的8GiB最坏情况压缩交换预算和约3GiB系统余量。值得灵玑 OS参考的是“明确限制哪个工作组、哪些系统服务和模型服务处于范围之外”，再结合设备内存结构确定数值。此前24轮工作集边界实验也说明，预算需要包含完整进程占用。

来源：[高内存保护脚本](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-apply-high-memory)；实验：[方法及安全截断点](../../system-optimization-studies/kernel-and-service-fixtures/analysis/system-guards-protocol.md)、[八组算术与门槛输出](../../system-optimization-studies/kernel-and-service-fixtures/evidence/system-guards-01/results.json)。

## 4 收尾与证据

更新锁夹具的六个指定文件已从客体复制到本批证据目录，并核验SHA256；客体原文件保留，诊断PID被下一次持锁更新前也已另存副本。所有测试进程退出，客体可用内存5554MiB、交换0、根分区剩余470MiB。未执行系统更新、快照删除、重启或Windows配置修改。

完整索引：[第六批汇总](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-06.json)。
