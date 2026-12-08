# Intel Xe社区实测：哪些数据可用于解释Omarchy的回收优化

**已找到有硬件与跟踪数据的Xe回收实测，最有价值的是“活跃数据被反复回收、恢复，导致提交阻塞”，以及“减少这类回收后，长停顿次数下降”。这些数字来自上游作者的测试，按同类机制证据引用；本次检索没有找到Omarchy 8211/8226/8228精确补丁组合的公开硬件性能对照。**

Xe是Intel GPU的Linux驱动。回收器在内存紧张或需要大块连续内存时尝试腾出GPU使用的系统内存；“缓冲区对象”是一块由驱动管理的GPU数据。本节以公开的驱动跟踪和回收数据为研究对象，视频是原作者用于触发问题的负载。

## 1 证据分层：可以用来说明什么

| 证据 | 已有材料 | 在报告中的用途 |
| --- | --- | --- |
| 同硬件、同内核的参数对照 | 作者在同一Panther Lake机器和同一已修改内核上调整回收判断阈值，公布备份、恢复和长停顿次数 | 支持“少回收活跃GPU数据可减少长停顿”这一机制判断 |
| 作者补丁前后捕获 | 两台8 GiB Panther Lake复现；保护已绑定GPU数据后，有21分钟捕获及接口最大延迟 | 作为同类驻留策略的效果案例；使用作者的原始统计口径 |
| 路径命中与对象级跟踪 | 10分钟内关联同一缓冲区的备份、恢复；附硬件、内核、采集方式和计算方法 | 说明卡顿与反复搬动同一批数据的关系 |
| Omarchy直接资料 | 官方PR说明Xe对连续内存和碎片整理的依赖，修正相关默认配置 | 说明Omarchy如何组合和修正策略；PR的验证是脚本检查 |

“驻留”指让数据继续留在当前内存中，避免刚移走又搬回来。以上前三项测量均由Neil Zhong报告；Intel维护者Matthew Brost参与机制讨论，但没有在这些邮件中提供另一套独立复测结果。

来源：[作者测试及完整讨论本地副本](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-rfc-thread.txt)、[同机参数对照](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-neil-watermark-results.txt)、[维护者策略意见](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/maintainer-strategy.txt)、[Omarchy原PR](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/omarchy-pr-20749.txt)。

## 2 最清楚的一组对照：减少活跃数据回收后，长停顿次数下降

**环境与方法。** 作者在8 GiB Panther Lake集成GPU机器上，使用Linux 6.18.15，回移邮件所列的五份回收相关补丁，并扩展了碎片判断。两次使用同一内核、视频和播放配置，只把`vm.min_free_kbytes`从131072改为50000，使实验中的“high＋min”判断阈值从约379.8 MiB降到255.1 MiB。MiB为二进制容量单位，1 MiB等于1024×1024字节。这里的内核空闲页水位与此前实验的资源组`memory.high`软阈值是不同机制。

**指标。** 备份表示将GPU缓冲区内容转存，以便释放原有页面；恢复表示任务再次使用它时把数据准备回来。`glFlush()`是程序向图形系统提交当前工作的一次调用，作者记录它被阻塞了多久。60帧/秒对应每帧约16.667毫秒；表中按超过这一时长的调用次数统计。

| 同一负载下的记录 | 原判断阈值 | 调低判断阈值后 |
| --- | ---: | ---: |
| 成功备份次数 | 4853 | 443 |
| 恢复次数 | 4810 | 435 |
| 提交调用超过16.667毫秒的次数 | 209 | 19 |
| 提交调用超过100毫秒的次数 | 65 | 3 |
| 最大提交调用耗时 | 223.195毫秒 | 191.655毫秒 |

原条件明确记录10分钟；后续邮件说明两次采用同一采集过程。作者公开的是两次捕获的计数和最大值，未提供重复轮次序列，因此保留上述数值，不转换成多轮平均数。

```text
原条件：大量活跃GPU数据被转存 → 很快又恢复 → 多次长停顿
降低判断阈值：更多时候识别为碎片问题 → 少搬活跃数据 → 长停顿次数减少
                                            │
                              个别恢复仍较慢，最大值仍约192毫秒
```

这组数据说明，减少回收次数改善的是长停顿的发生频率；剩余恢复操作仍可能很慢。对照变量是作者已有补丁上的阈值变化，不能把4853→443当成Omarchy补丁前后的结果。

来源：[作者原始对照说明与全部数字](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-neil-watermark-results.txt)、[硬件与采集过程补充](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/neil-reproduction-method.txt)。

## 3 另一组案例：直接保留已绑定数据，提交接口长延迟减少

作者最初的RFC补丁保护仍映射给GPU使用的写合并缓冲区。RFC是征求评审意见的补丁；“写合并”是GPU缓冲使用的一种CPU缓存属性，恢复时重新设置这种属性会产生额外同步操作。

该补丁有开关可恢复旧行为。作者报告两台8 GiB Panther Lake上出现4K60 HDR间歇卡顿，补丁后记录了21分钟运行：

| 驱动调用的最大耗时 | 修改前捕获 | 修改后捕获 |
| --- | ---: | ---: |
| 提交GPU工作（XE_EXEC） | 549毫秒 | 0.348毫秒 |
| 更新GPU地址映射（XE_VM_BIND） | 291毫秒 | 0.136毫秒 |
| 导入共享数据缓冲（DMA-BUF IMPORT） | 343毫秒 | 0.020毫秒 |
| 恢复缓冲区内容（ttm_tt_restore） | 80.6毫秒 | 8.33毫秒 |

这些是接口最大耗时，不是帧率或平均速度。初始邮件说明补丁提交基于`drm-xe-next 05649458…`，没有逐项列明前后捕获各自完整内核版本与修改前采样时长；后续6.18.15是另一组回移实验的环境，不能直接并到这组前后表。

**与Omarchy的关系。** 两者都关注“刚需要的数据不要反复搬走”。原RFC按是否仍绑定GPU映射及缓存属性决定保护；Omarchy所研究的补丁还按最近活动、绑定数据量和回收失败状态决定是否保护，并用`all_kept`结果避免重复扫描。它们是相关设计，判断条件不同。

来源：[RFC原文及数据](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-rfc-v2.txt)、[提交基线说明](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-rfc-cover.txt)、[Omarchy活跃保护与停止扫描源码分析](reclaim-source-attribution.md)。

## 4 为什么认为命中了回收路径，而不只是“感觉更流畅”

作者另一次10分钟跟踪使用优先级补丁，统计到6743次成功备份、6693次恢复，其中6673次恢复能匹配到同一对象的前次备份。匹配对象中，5190次在100毫秒内恢复，6653次在1秒内恢复。累计备份加恢复的数据量约52233 MiB，即51 GiB；这是反复搬动的累计量，机器仍只有8 GiB内存。

```text
同一对象A：被后台回收线程转存
                 ↓ 很短时间后
          应用又请求对象A → 恢复数据 → 继续提交GPU工作
                 ↓
         下一次回收又转存A，形成反复搬动
```

作者通过内核函数进入和返回记录关联同一对象，以成功返回的页数计算实际备份量，并将恢复记录与此前成功备份配对。页面是内核管理内存的小块，这台机器每页4 KiB。播放器日志与内核跟踪时间线对齐后，还能检查长提交调用期间是否发生恢复。

这次10分钟记录属于“优先级补丁”实验；上一节4853次备份属于另一份“碎片判断＋水位”实验，本文分别保留。

来源：[对象级跟踪统计](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/neil-priority-trace.txt)、[采集与页数计算方法](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/neil-reproduction-method.txt)。

## 5 维护者意见与Omarchy直接证据

Intel维护者Matthew Brost建议把缓存属性纳入回收优先级，并指出Xe集成GPU确有回收、内存压力和碎片问题；他要求作者提供可复现程序和测量方法。作者随后明确播放器未公开，公开了负载结构及跟踪方法，并承认“所有仍绑定的写合并对象都保护”范围偏宽，转而讨论有额度限制的显式保护。

这能帮助理解Omarchy为何加入“活跃时间、容量门槛、压力加重后放开保护”这样的条件，但来源没有把上述作者测试称作Omarchy实现的测试。

Omarchy自己的PR #20749在2026年11月29日合并，撤销了关闭主动碎片整理的配置，恢复内核默认值20。PR指出，Xe申请大块连续内存时依赖碎片整理；它列出的验证是迁移脚本、解析器和命令测试，没有附同硬件GPU耗时表。它适合证明Omarchy实际调整的策略和考虑的交互关系。

来源：[维护者回复](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-maintainer-reply.txt)、[后续复现要求与意见](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/xe-maintainer-method-review.txt)、[Omarchy PR归档](../../experiments/system/materials/xe-community-evidence-2026-12-07/sources/omarchy-pr-20749.txt)。

## 6 交付中采用的结论与后续指标

**可直接采用的结论：** Xe活跃缓冲区反复备份、恢复会形成长提交停顿；公开对象级跟踪和作者的保护/阈值实验支持减少无效搬动这一方向。Omarchy精确补丁的硬件效果仍单列为没有找到公开配对数据的项目。

后续若使用真实Intel Xe设备，建议固定硬件、内核基线、驱动和工作量，对照相同补丁开关，分别记录：备份和恢复次数、实际搬运字节、同一对象多久被再次恢复、应用提交平均耗时与P95/P99、超出任务时限的次数，以及峰值内存占用。P95/P99分别描述95%/99%的样本耗时不超过的值。均值体现总体成本，超时计数和较慢样本体现停顿问题。

当前材料保留的是公开原帖、作者汇总数字与采集方法；本次读取的邮件没有附完整逐事件跟踪文件，播放器也未公开。证据使用层级已在首表注明。GNUGENT的CPU调度测试、NVIDIA/AMD性能、i915与Xe跨驱动排名不用于证明这组Xe回收补丁。

- [逐项证据与实验条件目录](../../experiments/system/materials/xe-community-evidence-2026-12-07/analysis/evidence-catalog.json)
- [数字与原帖逐项核对](../../experiments/system/materials/xe-community-evidence-2026-12-07/validation/metric-source-check.json)
- [检索范围及访问记录](../../experiments/system/materials/xe-community-evidence-2026-12-07/analysis/search-scope.json)
- [公开来源地址与本地指纹（一）](../../experiments/system/materials/xe-community-evidence-2026-12-07/validation/download-manifest-01.json)
- [公开来源地址与本地指纹（二）](../../experiments/system/materials/xe-community-evidence-2026-12-07/validation/download-manifest-02.json)
