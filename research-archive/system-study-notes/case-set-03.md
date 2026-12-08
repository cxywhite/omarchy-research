# 第三批：修复CPU测量窗口，验证真实解压输出

## 1 已修复的是CPU份额测量的观测偏差

**失败原因。** 首轮持续计算让进程从同一计划起点计数，但实际启动时刻不同。加入共同预热后，低优先级进程仍需获得CPU才能记录窗口结束；复测中结束标记最晚延后约981ms，实际8秒窗口被拉长到约8.85秒。

**修复。** 将观测与被测进程分开。三个工作进程固定在CPU2持续运算；CPU0上的控制器在同一2—10秒窗口读取每个进程和进程组的CPU记账。工作进程继续运行到12秒退出，保证结束采样时仍处于竞争状态。

~~~text
CPU0 独立观察者： 2秒读取所有PID/组记账 -------- 10秒再次读取
                           |                         |
CPU2 工作进程： 预热 -------+---- 持续竞争计量 --------+--- 12秒退出
~~~

两轮试跑通过后，事先登记四条件矩阵及三个交错窗口。正式12轮全部通过验收：最大采样边界晚到1.986ms，最大读取耗时4.211ms，组记账与三个任务记账之和的最大相对差0.127%。所有计算结果通过独立公式校验。

这里解决了持续竞争数据的计量问题。此前阻塞定时器长延迟仍保留为独立排障项目，周期请求测试没有被计为修复完成。

依据：[首次窗口修复协议](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/cpu-window-protocol.md)、[外部观察者协议](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/cpu-observer-protocol.md)、[正式矩阵登记](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/cpu-formal-protocol.md)、[逐轮测量](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/cpu-formal-rounds.md)。

## 2 拆开组权重和Nice：本场景主要由组权重改变分配

Omarchy为本地模型组设置CPUWeight=20，模型服务设置Nice=10。本批把两个参数分开，固定前台组权重100、Nice0，一个前台进程与另一个组中的两个后台进程竞争同一CPU。每组条件三轮，实际测量窗口8秒。CPUWeight控制组间相对份额，Nice描述进程优先级；实验使用Arch同一内核上的参数对照。

| 后台CPUWeight | 后台Nice | 前台CPU份额三轮 | 前台份额中位数 |
| ---: | ---: | --- | ---: |
| 100 | 0 | 50.19%、50.00%、48.50% | 50.00% |
| 20 | 0 | 82.12%、81.48%、83.17% | 82.12% |
| 100 | 10 | 50.78%、49.68%、50.59% | 50.59% |
| 20 | 10 | 84.27%、82.04%、83.37% | 83.37% |

后台组权重从100降为20时，前台份额明显增加；组权重保持100、只将后台Nice改为10时，本场景前台份额仍接近一半。两组分开且后台组内进程统一采用同一Nice值，是理解本组结果的关键条件。

对灵玑 OS 的借鉴是：模型服务先有清楚的进程组边界，再用组权重表达与其他服务的资源关系；测试默认参数时应分别测组权重和进程优先级，不把两个参数同时变化后的结果全部归给一个参数。前台获得的份额来自后台份额的减少。

本批只分析同一个观测窗口内的CPU时间。全程计算块覆盖预热和收尾，保存用于校验，没有除以8秒作为窗口吞吐。

来源：[Omarchy模型组](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice)、[服务参数](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)；实验：[全部条件、验收误差及来源哈希](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-03.json)。

## 3 真实Zstd解压：省掉的是目标输出复制，前缀仍需处理

Zstd是一种无损压缩格式及其编解码库。Omarchy采用的Btrfs补丁把解压输出直接交给目标页，跳过原来的中间缓冲复制；请求前缀和空隙仍进入临时缓冲。前批已运行原目标映射函数，本批补真实解码内容与复制计数。

**实验。** 使用客体已有libzstd 1.6.0，对两份128KiB数据实际压缩和流式解码。五种目标布局、两种压缩输入分块，各对照中间缓冲复制与直接输出，共40次解码。布局控制按0302代码逻辑转写为用户态夹具，未进行内核Btrfs文件读取。两份压缩帧、输入字节和哈希全部保存。

40次目标内容与原数据完全相同，目标缓冲两端的保护字节未改变。下表为混合数据、4096字节压缩输入分块的代表结果。

| 请求目标 | 中间缓冲复制字节 | 直接输出复制字节 | 直接路径仍写入临时缓冲 | 解码库调用次数：原组织→直接组织 |
| --- | ---: | ---: | ---: | --- |
| 完整128KiB | 131072 | 0 | 0 | 48→48 |
| 跳过8KiB前缀后取16KiB | 16384 | 0 | 8192 | 22→22 |
| 三段各4KiB，中间有空隙 | 12288 | 0 | 57344 | 33→33 |
| 仅取最后1字节 | 1 | 0 | 131071 | 48→49 |
| 两个非页对齐片段 | 5119 | 0 | 7169 | 19→21 |

~~~text
中间组织：解码 -> 临时缓冲 -> 复制请求内容 -> 目标
直接组织：解码 ------------> 请求目标
                  |
                  +-------> 前缀/空段仍进临时缓冲
~~~

大段目标输出省掉的复制更多；只取末尾1字节时，前面的内容仍需要解码，省掉的显式复制只有1字节。非对齐目标还会改变输出分块次数。这些结果帮助解释优化作用在哪一步，也帮助灵玑 OS 按真实读取形态选择评测负载。

另对两份帧分别测试损坏帧头和截断输入，两种输出组织共8次负向检查，均返回错误，没有误报为完整输出。

依据：[事先登记](../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/path-fixtures/analysis/zstd-protocol.md)、[原始库调用、全部输出和帧内容](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-03/zstd-paths-01.json)、[统计与独立输入哈希核验](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-03.json)。

## 4 收尾

所有客体测试进程已退出、无遗留测试scope；客体可用内存5552MiB，交换使用0。测试只使用原有共享库和局部进程组，Windows配置、驱动、安全设置、客体内核与启动项均未修改。
