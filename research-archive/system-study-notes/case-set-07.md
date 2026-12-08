# 第七批：空闲资源利用与独立证据审计

## 1 低权重模型仍可使用空闲CPU

Omarchy为模型组设置较低CPU权重和Nice值，以便资源竞争时让其他应用先得到运行时间。前批已测有竞争的份额变化；本批补没有其他合成竞争者的条件，检查是否连空闲CPU也被固定限制。

**方法。** 同一Arch客体，一个工作进程固定CPU2，独立观察者CPU0。比较普通100/0与模型策略20/10，每条件三轮，实际窗口8秒；各轮前后采用交错顺序。读回工作组及所有可读祖先的cpu.max，均为max；配额节流计数增量为0。

| 权重 / Nice | 单CPU使用率三轮 | 中位数 |
| --- | --- | ---: |
| 100 / 0 | 97.10%、97.07%、98.22% | 97.10% |
| 20 / 10 | 98.51%、97.96%、97.48% | 97.96% |

六轮计算摘要一致，最大观测边界误差0.057ms，最大读取耗时0.509ms。这里的使用率是窗口内进程CPU时间除以实际墙钟时间，分母为一个逻辑CPU。

**与竞争实验合起来看。** 没有合成竞争者时，两种设置均使用了约97%—99%的单CPU时间；同级组持续竞争时，降低模型组权重会把更多时间让给前台。它表达的是竞争时的相对分配，而非固定20%的硬上限。

~~~text
无竞争：低权重模型 ----------------> 使用空闲CPU
有竞争：前台组100 / 模型组20 ------> 按相对权重分配
~~~

灵玑 OS可以参考这种策略：模型在空闲时利用算力，工作服务出现竞争时再让出份额。验收同时包含有竞争和无竞争条件，才能判断前台响应策略是否牺牲了空闲资源利用。

来源：[Omarchy模型组](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice)、[模型服务参数](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)；实验：[登记协议](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/idle-capacity-protocol.md)、[六轮原始记录](../../system-optimization-studies/cpu-scheduling/scheduler-and-timing-fixtures/analysis/idle-capacity-rounds.md)、[独立重算结果](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-07.json)。

## 2 前六批关键数字已从原始数据独立重算

审计没有重新运行旧实验或覆盖旧结果。直接读取61份客体执行记录，验证来源与副本哈希；从原始PID记账重新计算12轮四条件CPU份额、九轮组结构份额；按输入公式复算24轮内存校验值；读取保存的原始数据，独立核对40次解压目标摘要和显式复制计数。

另外检查了已采用函数夹具的来源哈希和退出状态，逐字核对Snapper数量选择/过滤函数、systemd持续压力函数的提取内容。所有相关Python脚本通过语法解析，前六批报告中的91个本地链接目标均存在。

首次失败或不符合验收的材料完整保留，采用清单明确排除了：被关闭的标准断言首轮、早期快照时间顺序、简化不可读配置分支、重复Xe输入、未命中的touch故障注入，以及CPU启动或自观测偏差样本。周期唤醒试跑保留用于排障，没有混入已验收的持续竞争结果。

审计依据：[重算结果、哈希和采用清单](../../system-optimization-studies/kernel-and-service-fixtures/validation/cross-audit-01.json)。这是前六批快照，第七批六轮数据另有独立汇总。

## 3 收尾

第七批测试进程均已退出，无遗留测试scope；客体可用内存5560MiB、交换使用0。Windows配置、驱动、安全设置、客体内核与启动项保持原样。
