# 第五批：迁移完成记录与层级权重更新

## 1 迁移返回成功之后，完成记录还可能写入失败

Omarchy迁移器执行配置脚本后，再为该脚本建立完成标记。前批测试了脚本内部失败；本批将故障移到配置成功之后的标记写入阶段。

~~~text
配置B已写入 -> 脚本返回0 -> 写B完成标记失败 -> 停止，不执行C
                                      |
                                下次仍把B视为未完成
                                      |
               追加式配置：写第二份 / 检查后补齐：仍一份
~~~

**实验。** 在独立文件夹执行原迁移器，用命令替身只让B的标记写入返回73；随后创建合成允许标记，再次执行。另设返回0却没有配置、预置空标记、预置有内容标记三种输入。没有改变系统权限或制造真实磁盘故障。

| 输入 | 第一次实际状态 | 再次执行结果 |
| --- | --- | --- |
| 追加配置成功，完成标记失败 | 返回73；只有A标记；B、C仍待执行 | A跳过，B重跑，最终B配置两行 |
| 检查后补齐配置，完成标记失败 | 相同失败位置与待执行列表 | B重跑后最终仍一行 |
| B返回0，但没有生成配置 | B被记完成，C继续 | B跳过，缺失配置仍缺失 |
| 预置空B标记 | B直接跳过 | 配置B仍缺失 |
| 预置带文本的B标记 | B直接跳过 | 标记文本不改变跳过行为 |

**分析。** 完成判定依据是脚本返回值与标记文件存在性。配置写入和标记写入分成两个动作，因此迁移自身需要处理“配置已经存在但记录尚未完成”的重试状态。灵玑 OS可以借鉴顺序与成功记录机制，同时把配置后置条件、重复执行以及恢复记录的一致性加入升级验收。

来源：[原迁移器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-migrate)；实验：[登记](../../system-optimization-studies/kernel-and-service-fixtures/analysis/marker-protocol.md)、[五组完整输出](../../system-optimization-studies/updates-and-recovery/transaction-and-migration-fixtures/evidence/marker-handoff-02/results.json)。

## 2 先确认故障确实注入，再解释结果

第一次运行没有产生预期的标记失败。只读排查发现Git Bash启动时把系统命令目录放到测试替身之前，实际调用了原touch。初次断言拦住了这个假成功，文件和脚本完整保留。

修复后，在独立Bash内显式设置测试命令查找顺序，先断言touch确实解析到替身，再加载原迁移器。第二批输出中，两个目标用例都实际返回73，原始待执行列表也保留B、C。其余成功分支和标记判断按原逻辑运行。

这条踩坑对后续系统故障注入有直接意义：记录替身路径、故障返回值以及实际中间状态，而不是仅检查脚本最终是否退出成功。

依据：[首次夹具与文件现场](../../system-optimization-studies/updates-and-recovery/transaction-and-migration-fixtures/evidence/marker-handoff-01/driver-script.py)、[修复后的运行脚本](../../system-optimization-studies/updates-and-recovery/transaction-and-migration-fixtures/scripts/marker-handoff.py)。

## 3 组内总权重变化时，当前任务的有效权重也要更新

Omarchy采用的0152补丁增加当前任务权重重算辅助函数。它沿任务的父组层级计算比例，再更新当前任务的有效权重；空当前任务、未入队任务和延迟出队任务会直接返回。

**函数实验。** 提取原始层级计算和当前任务重算函数，复用前批权重缩放函数。测试结构用内存中的任务、组和父链表示；采用Linux64位算术宽度。令基础权重为L，取以下输入：

~~~text
任务权重L / 同组总权重2L -> 占本组1/2
父组权重L/2             -> 最终有效权重L/4

同组总权重增至4L        -> 最终有效权重L/8
~~~

七组函数输入得到预期有效权重：L/4为262144，L/8为131072；极小份额被保留在最小权重2。空current、未入队、延迟出队均保持原状态。重算后的队列计数保持一致。

另对0153中“是否同时重算当前任务”的条件检查八种组合：存在父实体、所属组有当前执行任务、被改权重的任务不是当前任务，三项都成立时才触发该分支。此处验证条件表达式，真实入队、出队及整个内核调度路径仍单列为运行实验。

对灵玑 OS的借鉴是：层级资源关系发生变化时，需要同时更新受影响的当前执行者，而不只修改新入队或被调整的对象。

来源：[0152](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/0152-sched-fair-reweight-current-task-only-for-a-common-cgroup.patch)、[0153](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/0153-sched-fair-reweight-current-task-at-dequeue-and-weight-change.patch)；实验：[方法及适配](../../system-optimization-studies/kernel-and-service-fixtures/analysis/hierarchy-protocol.md)、[15条输入输出](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/evidence/hierarchy-weight-02/results.json)。最小权重用例在复测版使用零lag，只核对下限，不混入虚拟时间回绕。

## 4 计时排障新增证据与收尾

只读配置确认客体启用高精度定时器、HZ1000及调度高精度tick，活动定时器分辨率为1ns。让一个测试线程进行20次50ms等待，并读取12次CPU2定时器快照；快照中的唤醒定时器均尚未到期，实际等待仍有约50—206ms波动。读取快照本身耗时约59—220ms，这组观察没有把故障归因到具体组件。

本批未通过修改Windows或客体时钟尝试绕过异常。测试进程均已退出，无遗留scope；客体可用内存5554MiB、交换使用0。

依据：[诊断登记](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/timer-deadline-protocol.md)、[原快照及逐次等待](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-05/timer-deadline-01.json)、[第五批汇总](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-05.json)。
