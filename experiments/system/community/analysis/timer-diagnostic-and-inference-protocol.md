# 计时诊断与模型实验补充记录

## 计时异常的实际定位

Arch 首次试跑每 50 毫秒计划执行一次前台计算，5 秒只完成 55 或 65 次。独立诊断复现了休眠延迟：`sleep` 中位数约 135 毫秒，`timerfd` 中位数约 72–95 毫秒；忙等待中位数为 50.002 毫秒。单调时钟与 raw 时钟的速率比约 1.0001。异常集中在阻塞后的唤醒路径。

内核日志确认 Arch 的 TSC 被时钟看门狗标为不稳定，随后自动切换到 kvm-clock。当前两台虚拟机的宿主日志都使用 NEM / Windows Hypervisor Platform。此记录解释观测环境，不把 TSC 切换直接认定为全部延迟的原因。

额外诊断的结果如下，每个阶段 40 次、每次请求休眠 50 毫秒：

| 系统与状态 | 安静阶段中位数 / 最大值 | 外部网络活动阶段中位数 / 最大值 | 后续安静阶段中位数 / 最大值 |
| --- | --- | --- | --- |
| Arch 首次诊断 | 57.60 / 172.30 ms | 52.41 / 74.48 ms | 54.92 / 103.82 ms |
| Omarchy 恢复后 | 52.42 / 75.00 ms | 53.15 / 70.25 ms | 53.82 / 85.51 ms |
| Arch 恢复后 | 55.59 / 168.14 ms | 52.76 / 123.79 ms | 52.93 / 109.10 ms |

网络阶段通过现有 SSH 连接每 25 毫秒发送一个字节，不访问外部服务。改善方向和幅度在阶段间变化，故不把它当作正式夹具修复。另一次活跃 vCPU 诊断的首个等待持续 8 秒，其他探针实际上没有与该计算同时运行；该记录只保留作异常证据。

正式矩阵保留原始夹具，不加入网络刺激或忙等待。各系统内部策略对照使用相同会话、同一内核和同层 cgroup。分析以每轮为单位，同时检查漏期、后台工作量和结果方向；系统间差值不直接解释为内核补丁收益。没有改动时钟源、内核、启动项、Hyper-V 或安全设置。

证据：[Arch 首轮](../../materials/community-system-tests-2026-12-04/evidence/cs-arch4g-timer-interrupts-01.json)、[Omarchy 同项](../../materials/community-system-tests-2026-12-04/evidence/cs-omarchy4g-timer-interrupts-01.json)、[Arch 恢复复测](../../materials/community-system-tests-2026-12-04/evidence/cs-arch4g-timer-interrupts-after-resume-01.json)、[不同计时方法](../../materials/community-system-tests-2026-12-04/evidence/cs-arch4g-clock-methods-01.json)、[内核时钟记录](../../materials/community-system-tests-2026-12-04/evidence/cs-arch4g-clocksource-diagnostic-02.json)。

## CS05 执行参数

两边使用同一份 Qwen2.5 0.5B Instruct Q4_K_M GGUF（491,400,032 字节）和 llama.cpp b11046。二进制、模型与 CPU haswell 后端均核对一致。模型只保存在已有只读共享目录，避免在两台客体重复复制。

- 运行方式：离线，GPU 层数 0，设备 none，mmap，flash attention off，poll 0，批大小 512、微批大小 128，KV 类型 f16。
- 工作量：llama-bench 的合成 prompt 512 token 与生成 64 token，线程 1 / 2 / 4。每进程保持工具内置预热；外部单独标出预热轮与正式轮。
- 策略：同父组中前台权重 100；模型普通策略 100/0，与权重 20 / Nice 10 组合对照。均使用客体 CPU 2、3，4 线程条件体现两个可用 vCPU 内的线程竞争。
- 隔离：模型组 MemoryMax=1 GiB、MemorySwapMax=0；前台组 96 MiB。模型初始可用内存要求 2 GiB，运行中保留 1 GiB。模型到 110 秒时发给该实验子进程中断信号并保留输出；不影响系统进程。
- 计时：保存模型调用总时长和 prompt / generation 原始样本；前台探针覆盖模型运行区间。llama-bench 不提供真实用户请求的首 token 时间，正文只使用实际测得指标。
- 容量：模型约 469 MiB、归档约 16 MiB，客体解包每份小于 64 MiB。结合 CS03 的 1152 MiB 双系统保留输出，仍按 2 GiB 工作负载材料预算审计；虚拟磁盘副本和保存状态单独记账。

该文件是内部方法与取舍记录。正式报告使用已完成且经复核的实验结果。

## 空闲观测的实际采样时长

Arch 的三轮观测各采集 121 个客体快照，设定为间隔 1 秒。由于每轮还读取各进程计数且存在阻塞唤醒延迟，实际首尾跨度为 147.58、162.49、153.35 秒。分析使用实际时间归一化，不把它们写成恰好 120 秒。观察进程自身占单核约 3.14%–3.56%，原始记录完整保留该开销；宿主 VM 指标包括观察活动和连接管理。

这些观测用来描述现有会话及背景活动。两边的会话类型不同，不据此判断 Omarchy 桌面相对 Arch 的资源效率。证据：[Arch 三轮空闲观测](../../materials/community-system-tests-2026-12-04/analysis/idle-arch-complete-01/rounds.json)。
