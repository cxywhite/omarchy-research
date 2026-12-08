# 第十批：排除时钟读数路径偏差，复核全部证据

## 1 绝对期限来自哪条时钟路径

此前短等待在多种API下都有较大延迟。本批检验一个不同假设：用户态快速时钟与内核系统调用的读数若不一致，用前者生成的绝对到期时间可能在内核中被错误解释。

**方法。** 六个客体CPU分别对单调时钟及原始单调时钟各做100次夹在前后读数之间的系统调用。实际结构如下：

~~~text
快速读数A -> 内核clock_gettime系统调用读数K -> 快速读数B
                           检查 A <= K <= B
~~~

1200次内核读数全部位于前后快速读数之间，读取区间最长约581微秒。随后在CPU2用两种来源分别生成50ms后的绝对期限，各做10次交错等待。

| 期限来源 | 次数 | 唤醒晚到范围 |
| --- | ---: | --- |
| 常用快速读数 | 10 | 1.09–97.63ms |
| 内核系统调用读数 | 10 | 0.45–79.09ms |

这次采样没有出现跨读取路径偏差；改用内核读数生成期限后仍有长等待。此前已经排查过计时容差、单一等待API和高精度计时器配置，这组结果又排除了本轮采样中的明显读数不一致。最终唤醒故障仍未定位到具体组件，不调整Windows虚拟化、驱动或客体时钟源来试错。

依据：[方法登记](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/clock-consistency-protocol.md)、[全部1200次读数与20次等待](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-10/clock-consistency-01.json)、[统计](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-10.json)。

## 2 扩展独立审计覆盖全部已完成批次

本次审计读取73份客体原始执行记录，与归档副本逐份核对SHA256，并从原始记账重新计算CPU份额和空闲利用率。覆盖12轮参数拆分、九轮组结构、六轮无竞争对照、24轮内存工作集、40次真实库解码与八次负向检查。

还检查了升级守卫14例、事务包装三组参数、六次真实管理器归属，以及五组配置访问回退。25份指定客体导出文件逐一核对哈希。原函数提取、有效结果版本和应排除的失败材料继续按审计清单区分。

审计时148个本地报告链接目标存在，相关Python脚本均通过语法解析。两份原主报告的Markdown和Word文件只读取内容或哈希，没有改写；另保存了本次审计时的文件指纹，便于后续合并时识别用户新改动。

依据：[完整独立审计结果](../../system-optimization-studies/kernel-and-service-fixtures/validation/cross-audit-02.json)。

## 3 交付阅读顺序

先看[系统研究汇总](research-summary.md)，再按[证据类型对应表](../../system-optimization-studies/evidence-catalog.md)打开原始数据。两份主报告的具体补充位置见[合并说明](report-integration-map.md)。尚需硬件、匹配内核或专用维护环境的工作仍保留在[完整执行状态](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/execution-status.md)，不把函数测试合并成全部性能实验完成。
