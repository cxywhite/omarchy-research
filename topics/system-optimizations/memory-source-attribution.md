# 内存处理归因：Linux机制与Omarchy配置分别做什么

**本轮48/96 MiB软阈值实验验证Linux已有的内存预算机制。Omarchy的可见增量主要是进程分组、会话保护、应用上限及压力处置配置。** MiB是二进制容量单位，1 MiB为1024×1024字节。

## 1 先区分来源

| 内容 | Linux/systemd已有机制，Arch可使用 | 固定版本Omarchy的配置或脚本 |
| --- | --- | --- |
| 超出软阈值后回收和限速 | Linux的memory.high，systemd通过MemoryHigh设置 | 所检Omarchy源码未设置MemoryHigh；48/96 MiB由实验设置 |
| 重要进程少受回收影响 | memory.low提供尽力保护；memory.swap.max限制交换 | session.slice配置MemoryLow=768M、MemorySwapMax=0，并在上层组传递保护额度 |
| 进程按用途分组 | cgroup是Linux的资源组机制；systemd管理分层单位 | 本地模型进入app-models.slice，关键会话进入session.slice，应用进入app.slice体系 |
| 限制一类应用的最大内存 | memory.max/MemoryMax是Linux/systemd已有接口 | 自有omarchy-apply-high-memory脚本在报告内存至少56 GiB时，生成图形应用组总内存减11 GiB的上限 |
| 持续内存压力时处置应用 | systemd-oomd提供压力监测、选择候选及终止进程组能力 | Omarchy启用服务、只在app.slice设置处置策略，配置压力60%、持续10秒 |

Linux是内核，执行底层回收与调度；systemd是管理服务和资源组的系统组件。Arch发行版提供这些组件。表格区分“机制可用”和“Omarchy具体配置”，不把Arch的每一种安装默认配置视为相同。

已保留的Arch内核配置启用了CONFIG_MEMCG和CONFIG_PSI，分别用于资源组内存管理与资源压力统计。源码依据：[Arch内核配置](../../source-code/arch-linux-package/20c6d386a067/config.x86_64#L170)、[systemd参数文档](../../source-code/systemd/2a622db7ddbe/man/systemd.resource-control.xml#L388)。

## 2 实验软阈值触发后，Linux按什么过程处理

“软阈值”memory.high是开始施加回收压力的界线；超出后允许暂时继续占用，但相关任务可能被安排回收和等待。“资源组”把一批进程的内存使用记在一起，并按组施加限制。

### 2.1 新内存记到组上，检查是否超限

程序写入新数据，需要实际内存时，内核把新增用量记到所属资源组。try_charge_memcg检查该组及上级组的使用量是否大于memory.high。发现超限后，为当前任务记录待处理页数，安排在返回程序执行前处理；允许阻塞且积累足够多时，也会立即处理。

“页”是系统管理内存的小块；本实验按每4 KiB一页写入检查。源码：[memcontrol.c](../../experiments/system/materials/memory-attribution-2026-12-07/sources/linux-memcontrol.c#L2816)。

### 2.2 记录超限处理，尝试回收

reclaim_high再次检查当前占用；仍超过阈值才增加high事件计数，并调用try_to_free_mem_cgroup_pages尝试从目标组回收内存。high计数表示进入这种处理的次数，不是超限了多少字节，也不是失败任务数。

回收过程按内存种类和配置处理页面，例如释放可再次读取的缓存，或在允许交换时把部分数据转移到交换空间。“交换空间”用于暂存移出物理内存的数据，可能是磁盘，也可能是压缩内存设备。本轮现有统计用于确认压力和结果，不将每一类回收动作都视为已跟踪实测。

源码：[reclaim_high](../../experiments/system/materials/memory-attribution-2026-12-07/sources/linux-memcontrol.c#L2390)、[目标组回收入口](../../source-code/linux/1a0388846138/mm/vmscan.c#L6865)。

### 2.3 重新判断，必要时让分配者等待

__mem_cgroup_handle_over_high先回收，再根据超过阈值的程度和本次申请量计算延迟。回收仍有进展或还有重试次数时继续尝试；小额超出对应的延迟很小时直接返回。多次处理仍跟不上时，调用schedule_timeout_killable让当前分配任务等待一段时间，限制继续增长的速度。

因此“触发一次high”不意味着一定睡眠一次：可能只执行回收，也可能回收后仍需限速等待。这里的等待函数名包含killable，含义是等待可被致命信号中断，不是主动终止程序。软阈值分支本身不调用内核OOM killer；OOM killer是内存耗尽时选择终止进程以释放资源的机制。

源码：[回收、重试和延迟处理](../../experiments/system/materials/memory-attribution-2026-12-07/sources/linux-memcontrol.c#L2570)、[延迟计算](../../experiments/system/materials/memory-attribution-2026-12-07/sources/linux-memcontrol.c#L2533)。

### 2.4 记录压力时间，继续原任务

回收和限速区间调用psi_memstall_enter/leave记录内存压力停顿。PSI是Linux的资源压力统计，用时间描述任务因资源不足被耽搁的程度；实验读取其累计值前后差，并同时核对high次数、完成时间和数据正确性。

```text
本实验设置memory.high=48 MiB
                 │
程序分配/写入内存 → 用量记到所属组 → 当前组或上级组超限？
                                      │是
                               标记需要回收处理
                                      ↓
                       high计数增加，尝试目标组回收
                                      ↓
                        再检查超额，计算是否需要延迟
                           │                   │
                       已缓解/延迟很小      仍超限且回收跟不上
                           │                   ↓
                           │             让分配任务等待
                           └─────────┬─────────┘
                                     ↓
                            继续程序，后续申请再检查
```

这条回收、重试、限速链来自固定Linux基线源码。本次下载的memcontrol.c与既有vmscan.c固定在同一提交，来源与指纹见[下载记录](../../experiments/system/materials/memory-attribution-2026-12-07/validation/source-manifest.json)。

## 3 Omarchy在这些机制之上实际补充什么

### 3.1 为关键会话配置回收保护

session.slice是关键会话进程所在的资源组。Omarchy为它配置：

```ini
MemoryLow=768M
MemorySwapMax=0
```

MemoryLow是尽力保护额度：在竞争回收时，保护范围内的内存更不容易被选中；它不是预先占住768 MiB，也不是超过768 MiB就限速。MemorySwapMax=0禁止该组使用交换空间。Omarchy还沿user.slice、用户组、用户服务到session.slice的层级配置MemoryLow，使保护额度沿分组层级生效。

这是对已有接口的成套配置。源码：[会话配置](../../source-code/omarchy/58a8c6aec092/etc/systemd/user/session.slice.d/10-omarchy.conf#L13)、[上级组配置](../../source-code/omarchy/58a8c6aec092/etc/systemd/system/user.slice.d/10-omarchy-memory.conf#L6)、[用户服务配置](../../source-code/omarchy/58a8c6aec092/etc/systemd/system/user@.service.d/20-omarchy-memory.conf#L10)。

### 3.2 把压力处置限制在应用范围，并缩短持续判断时间

systemd-oomd是独立运行的内存压力管理服务；它读取Linux提供的PSI，并按策略选择应用资源组进行处置。Omarchy在app.slice上设置ManagedOOMMemoryPressure=kill、ManagedOOMSwap=kill，并配置：

```ini
DefaultMemoryPressureLimit=60%
DefaultMemoryPressureDurationSec=10s
```

60%是压力统计值的阈值，不是“内存用了60%”。systemd代码比较avg10——近10秒压力的指数加权平均值——与阈值；连续超过时累计持续时间，降回阈值以内就清除本次连续计时，达到配置时长才进入后续候选处置。这套计时与候选算法来自systemd，Omarchy提供数值和允许处置的组范围。

```text
应用运行产生内存压力
        ↓
Linux提供PSI压力时间统计
        ↓
systemd-oomd按Omarchy配置监控app.slice
        ↓
压力avg10持续超过60%，达到10秒
        ↓
进入应用后代资源组的候选处置流程

session.slice在该应用子树之外，并另有回收保护
```

memory.high按内存用量触发，oomd按停顿压力触发，两者不是必须先后出现的单一路径。即使没有设置memory.high，全局内存紧张也可能产生PSI压力。

源码：[Omarchy压力参数](../../source-code/omarchy/58a8c6aec092/etc/systemd/oomd.conf.d/10-omarchy.conf#L22)、[监控范围](../../source-code/omarchy/58a8c6aec092/default/systemd/user/app.slice.d/10-oomd.conf#L14)、[systemd原始持续判断函数](../../experiments/system/materials/system-followup-2026-12-06/sources/toolchain-and-systemd-downloads/oomd-util.c#L89)。

源码注释提到的旧50%/20秒是作者描述的调整背景。本地保存的systemd模板显示编译默认60%/30秒；报告不能把注释里的旧值当作所有Arch安装的默认值。来源：[保留的systemd模板](../../evidence/referenced/experiments/agent-integration-supplement-20261202-01/runtime-02/guest-evidence/os-sources/etc__systemd__oomd.conf#L18)。

### 3.3 用自己的脚本生成高内存设备上的应用硬上限

硬上限MemoryMax限制该组的最大内存，使用的是已有Linux机制。Omarchy脚本读取总内存，在报告值至少56 GiB时，把app-graphical.slice设为总内存减11 GiB。例如报告64 GiB，生成53 GiB上限。本地模型位于同级app-models.slice，不纳入这条图形应用组上限。

“读取机器容量、计算预留量、生成指定组的配置、接入启动顺序”是Omarchy这段脚本提供的具体工作；超过硬上限后的内核处理来自Linux。源码：[上限生成脚本](../../source-code/omarchy/58a8c6aec092/bin/omarchy-apply-high-memory#L29)。

## 4 对现有实验的正确归类

- 48/96 MiB软阈值实验：通用机制验证，解释预算位置和程序自身开销。
- Omarchy的模型分组、会话保护、应用上限与oomd参数：项目配置策略和维护脚本。
- 检验这些策略的实际收益：应固定负载，对照是否采用同一组Omarchy配置，测受保护任务与应用任务的完成时间、内存压力和代价。

CPU实验同理：CPUWeight/Nice属于已有机制，Omarchy的研究对象是分组和参数选择。采用的内核补丁另行按上游代码、补丁来源和Omarchy应用位置归因。
