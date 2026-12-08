# 第四批：为什么组结构会改变优先级效果

## 1 分组之后，要分别看组间与组内竞争

**问题。** 第三批在前台、后台分开的两个组中测到：只降低后台Nice，前台仍约占一半CPU。这一结果需要结合组结构解释，因此本批改变分组方式，保持计算负载与观测方法一致。

**方法。** 同一Arch内核，一个前台任务和两个后台任务持续竞争CPU2；独立观察者在CPU0读同一个8秒窗口的各任务记账。每个条件三轮，共九轮，所有组权重均为100。三条件采用正向、反向和固定交错次序。

~~~text
S0：同一个组                     S10：同一个组
  前台 Nice0                       前台 Nice0
  后台0 Nice0                      后台0 Nice10
  后台1 Nice0                      后台1 Nice10

MIX：两个同级组，权重各100
  前台组                           后台组
    前台 Nice0                       后台0 Nice0
                                     后台1 Nice10
~~~

| 条件 | 前台份额中位数 | 后台0份额中位数 | 后台1份额中位数 |
| --- | ---: | ---: | ---: |
| S0：同组，三任务Nice0 | 32.90% | 33.10% | 33.46% |
| S10：同组，后台均Nice10 | 82.31% | 9.00% | 8.88% |
| MIX：两组，后台组内Nice0/10 | 49.85% | 44.96% | 5.19% |

每列独立取三轮中位数。逐轮份额总和均为100%。九轮计算摘要一致；最大观测边界误差1.889ms，最大读取耗时1.407ms，全部达到预登记验收要求。

**分析。** 同一个组内，降低后台Nice确实把份额让给前台；分成两个同级组后，两组整体接近各占一半，而后台组内部又按各任务优先级分配。这个对照解释了为什么第三批“后台全组Nice10”没有像同组条件那样大幅改变前台份额。

Omarchy为本地模型建立独立组，并同时设置CPUWeight和Nice。灵玑 OS 可以参考这种两层安排：用组权重表达服务之间的资源关系，再用进程优先级安排同服务内的任务。验收时应先画实际进程组树，再设计参数对照。

来源：[Omarchy模型组](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice)、[模型服务参数](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)；实验：[登记协议](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/cpu-topology-protocol.md)、[九轮记录](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/topology-rounds.md)、[原始来源与汇总](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-04.json)。

## 2 权重变化后，旧保护终点可能重新变成有效保护

**改动是什么。** Omarchy采用的0151补丁调整调度实体权重变化后的保护状态。调度器用虚拟运行时间表示按权重换算的进度；保护终点大于当前虚拟进度时，任务仍在受保护区间。改变权重会重新计算虚拟进度，旧保护终点也需要同步处理。

**具体例子。** 当前任务原进度900、保护终点900，处于无保护状态。平均虚拟时间设为1000，将权重从1024改为512后，新的虚拟进度变为800。

~~~text
改变前：进度900 == 保护终点900 -> 无保护

旧函数：新进度800 < 旧保护终点900 -> 意外重新进入保护
新函数：新进度800 == 新保护终点800 -> 保持无保护
~~~

**实验。** 提取原始权重重算、缩放和保护判断函数，按0151明确差异构造补丁前版本。平均时间、实体和队列由小型适配层提供；队列增删计数，虚拟时间输入位于未触及裁剪的范围。七种状态各运行前后两版，另测三种重新入队时的取消保护条件，共17条输出。

| 输入状态 | 补丁前 | 补丁后 |
| --- | --- | --- |
| 当前任务无保护，权重降低 | 进度800、保护终点900，重新受保护 | 进度800、终点800，保持无保护 |
| 当前任务保护已过期，权重降低 | 进度800、旧终点850，重新受保护 | 进度800、终点800，保持无保护 |
| 当前任务仍有保护，权重降低 | 按相对时间缩放后仍有保护 | 相同缩放结果，保留有效保护 |
| 当前任务无保护，权重提高 | 进度950、旧终点900，无保护 | 进度950、终点950，无保护 |
| 权重没有变化 | 状态保持 | 状态保持 |

非当前任务、离队任务及重新入队条件也单独核对；队列计数保持原值。这里验证的是具体状态修复，不给出运行内核的调度延迟数字。

灵玑 OS 若调整调度权重，可以借鉴这类状态一致性测试：不仅检查新权重是否生效，还检查依赖旧权重的保护终点、截止时间和队列状态是否同步更新。

来源：[0151补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0151-sched-eevdf-fix-vprot-across-reweighting.patch)；实验：[方法登记](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/reweight-protocol.md)、[17条原函数状态输出及哈希](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/evidence/reweight-state-01/results.json)。

## 3 收尾

九轮实际CPU实验与函数夹具已完成，测试进程均正常退出；客体可用内存5557MiB，交换使用0，无遗留测试scope。未修改Windows配置、驱动、安全设置、客体内核或启动项。
