# Omarchy 系统层优化与对比：完整调研报告（下层）

图形处理器（GPU）、中央处理器（CPU）、内存、文件系统与模型资源策略

**文档定位。** 本文是系统研究的完整报告，用于展开[系统优化上层报告](overview.md)中的核心结论。第 2—6 节末尾继续链接到源码归因、专项实验和逐轮数据。

## 1 核心总结：增量集中在运行路径和资源策略

Omarchy 是基于 Arch Linux 构建的个人电脑系统；Arch Linux 是持续更新软件包的 Linux 发行版，其 Linux 内核负责进程、内存和设备管理。本文的 Agent 指能够调用模型和工具完成任务的智能助手。

**Omarchy 的源码增量集中在 CPU 权重与唤醒修正、Intel Xe 活跃数据保护、内存申请分类和 Btrfs 直接解压。** Intel Xe 是管理 Intel GPU 的 Linux 驱动；Btrfs 是支持压缩、快照和写时复制的文件系统，写时复制表示修改时另写数据块，让原有版本继续保留。〔10〕〔21〕

**实际实验把三个行为讲清楚：更新流程按失败环节决定是否继续；从迁移前快照取回旧系统内容后，迁移记录影响配置是否重建；模型管理按容量选择配置，并把资源优先级落实到测试进程。**〔E10—E14〕

**性能实验量化了资源分配、模型线程与诊断并发的效果。** 最新三角色实验用一个前台和两个后台合成计算进程复现 Omarchy 的模型策略；两个条件都保持后台 `Nice=10`，仅把后台组 `CPUWeight` 从 100 调到 20。前台 CPU 份额的三轮算术平均数由 50.25% 升至 84.01%，两个后台吞吐分别下降 65.82% 和 68.29%，三项合计吞吐变化为 +0.76%。真实小模型在两个 vCPU 预算下，Omarchy 的两线程生成速度为 14.59 token/s，四线程降至 2.19 token/s。每份展开 16 MiB 的诊断模拟中，单任务资源组内存峰值约 42.4 MiB，双任务约 70.9 MiB。相应方法、重复结果与建议分别见第 6.1.2、6.2.1 和 4.3 节。


下表中的 cgroup 是 Linux 的进程分组与资源控制机制；systemd 负责系统与服务管理，并提供配置这些资源规则的接口。〔19〕

| 系统维度 | Arch / Linux 已有基础 | Omarchy 的具体增量 | 对应章节 |
| --- | --- | --- | --- |
| CPU | 公平调度、动态抢占、资源组权重 | 启用 BORE（按连续运行行为调整 CPU 权重的调度改进）；追加重算权重、时间片保护和唤醒修正 | 第 2 节 |
| GPU | DRM（Linux 图形驱动框架）及 Xe 驱动、缓冲对象回收 | 可回退申请少做备份；保护近期使用的数据；跳过重复扫描；大页申请更早回退 | 第 3 节 |
| 内存 | 页回收、交换、压缩交换设备 | 修正申请分类，原子传递回收请求；交换页及时加入回收队列；配套调整 zram（内存中的压缩块设备）与回写参数 | 第 4 节 |
| 文件系统与 I/O（数据输入输出） | Btrfs 写时复制、压缩、块调度器 | 压缩数据直接解压到目标页；选择磁盘调度规则；绑定快照与启动镜像 | 第 5 节 |
| 资源与进程管理 | cgroup 与 systemd 的配额、权重和保护接口 | 桌面、图形应用与模型分别设定规则；根据容量选择模型配置 | 第 6 节 |

这些增量有不同来源。BORE 根据任务连续运行行为调整 CPU 调度权重；ADIOS 是安排块设备读写请求的 I/O 调度器。两者的核心实现来自外部上游，Omarchy 的内核包还包含配套修正与其他补丁。以下用实际代码区分“已有机制”“引入的上游改进”和“发行版追加策略”。〔1〕〔2〕〔3〕

### 1.1 比较对象与实验条件

内核源码主对照采用同一 Linux 7.3.6 基础：Arch 包为 7.3.6.arch1-2，Omarchy 包为 1:7.3.6-10。系统策略与模型管理代码分别固定到提交，版本索引列在末尾。〔1〕〔4〕

本报告按两类证据展开：内核路径使用固定版本源码对照与算例；系统策略使用 Omarchy 原始函数、原始脚本和实际进程参数核验。恢复联动实验使用独立 Btrfs 快照副本。每项实验在对应小节说明输入、执行方式和结果。

性能实验采用 2026 年 12 月 4 日完成的两系统记录。双方 VirtualBox 副本均为 6 vCPU、4 GiB 内存、100% CPU 执行上限和 normal 宿主优先级；CPU 工作负载固定使用客体 CPU 2、3。Omarchy 为 4.5.0-3、内核 7.2.15-1-omarchy、Hyprland 0.56.2-4，保留完整桌面；Arch 为内核 7.2.11-arch1-1，使用命令行会话。资源参数与线程配置的效果分别在各系统内部比较。

第 6.1.2 节另采用 2026 年 12 月 7 日完成的同内核三角色实验，用一个前台和两个后台合成计算进程对齐 Omarchy 的 `CPUWeight=20`、`Nice=10` 参数，并以三轮算术平均数汇总。该实验用于测参数策略的收益与代价，不把合成进程写成真实模型服务。

本批共完成 224 个正式性能轮次：周期 CPU／检索 130 轮、进程线程创建 10 轮、持续 CPU 份额 12 轮、解压 24 轮、事件机制 12 轮、真实模型 36 轮；另有 82 轮计划预热、6 轮空闲观测和 21 次启动／服务路径观察。正式记录的共同虚拟硬件参数均通过核验，宿主低内存通知均为零。本文重点采用持续份额、模型、解压和事件机制四类共 84 轮性能结果，并单列完整五轮的 Omarchy 周期响应观察。来源：[全量参数与记录核验](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/validation/all-formal-contract-final-01.json)、[实验报告及结果明细](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/README.md)。

每轮是一个重复样本。第 6.1.2 节采用后续三角色对齐实验的三轮算术平均数，并分别报告前台、后台 A、后台 B 和合计吞吐；早期模型、解压、事件和周期响应实验保留其原始中位数口径，同时给出范围或完成率。P95 先按每轮已完成请求计算，再按相应实验的统计口径汇总。逐轮数据与计算审计均保存在对应证据中。

容量单位采用二进制：1 KiB 为1024字节，1 MiB 为1024 KiB，1 GiB 为1024 MiB。

```text
Agent 层       请求排队、模型选择、上下文、任务并发
                   | 通过普通进程执行
系统策略层     cgroup 分组、优先级、内存保护、启动恢复
                   | 交给内核实施
内核层         CPU 时间、物理页、GPU 缓冲区、块 I/O
```

图 1　应用任务、Omarchy 系统策略与内核运行路径的层次关系。

## 2 CPU：BORE 之外，还有资源组与唤醒路径修正

### 2.1 BORE 按连续运行行为调整有效权重

两份内核配置都启用了 1000 Hz 时钟（每秒 1000 个周期性时钟节拍）、动态抢占、NUMA 自动均衡、cgroup 和多代 LRU。动态抢占允许在运行时选择内核抢占模式；NUMA 均衡尝试让任务靠近其使用的内存节点；多代 LRU 按访问新旧组织内存页，供回收时选择。Omarchy 的差异包括启用 BORE、加入 O3 编译优化选项，以及额外的公平调度补丁。本次重新计算得到 206 个配置符号差异；重点应放在能解释运行行为的差异上。〔4〕〔1〕

BORE 会记录任务连续使用 CPU 的时长，并据此计算 burst penalty（连续运行惩罚值），再调整任务的有效调度权重。它依据任务的运行行为作判断。例如，一个经常等待输入的短任务，与持续计算的后台任务，会形成不同的运行历史。其核心仍通过 Linux 公平调度路径起作用。〔2〕

```c
/* BORE 原码节选：累计运行时长，再计算惩罚值 */
ctx->burst_time += delta_exec;
u32 curr_penalty = ctx->curr_penalty =
    calc_burst_penalty(ctx->burst_time);
```

本次提取并比较了包内与上游的核心文件：BORE 的 CPU 调度核心、ADIOS 的块调度核心分别一致。因此，可以把 BORE 视为 Omarchy 选择采用的调度改进；进一步需要研究的是它与资源组、公平调度状态之间的配套处理。〔2〕〔3〕

### 2.2 权重变化时，正在运行的任务也要更新

Omarchy 的追加补丁覆盖入队、出队和权重改变三个时点。它会检查是否影响共同的资源组层次，再调用 `reweight_curr_eevdf` 更新当前任务。这样，处理对象不仅是刚进入或离开的任务，还包括已经在 CPU 上运行的任务。〔7〕

```c
/* 入队路径中的关键调用，省略外围分支 */
weight = enqueue_hierarchy(p, flags, &reweight_curr);
if (reweight_curr)
    reweight_curr_eevdf(cfs_rq);
```

| 触发事件 | 补丁中增加的动作 | 具体意义 |
| --- | --- | --- |
| 同组出现新任务 | 计算新任务权重，并在需要时重算当前任务 | 组内竞争者变化后，当前任务的分配依据同步更新 |
| 任务离开运行队列 | 更新层次计数，必要时重算当前任务 | 剩余任务可以使用新的竞争关系 |
| 任务权重改变 | 重算目标任务，并检查当前任务是否受共同资源组影响 | 避免只更新被修改的任务 |

```text
同一组内原有任务 A 正在运行
              |
        任务 B 加入 / 离开 / 改权重
              |
        更新组层次和目标任务
              |
   如果共同资源组影响了正在运行的 A
              |
        重算 A 的有效权重
```

图 2　源码流程展示权重更新的时机和对象。

### 2.3 时间片保护和唤醒补偿也有边界

另一组补丁修正重新赋权时的 `vprot`，即调度器用于保护当前时间片的状态。它还在特定调度属性变化路径取消过时的保护。延迟唤醒补丁则给正向 lag 补偿设置上限；lag 表示任务相对其应得服务量的差额。〔8〕〔9〕

例如，在该唤醒分支中，只有满足睡眠时长等条件时，上限才由零变为 `calc_delta_fair(base >> 3, se)`。若用于计算的基础时长为 4 毫秒，代码中的睡眠门槛对应 1 毫秒，补偿输入对应 0.5 毫秒，再按任务权重换算。这是代码算例，用来解释“补偿有条件且有上限”。

**源码核验 S01。** 为确认改动落在真实调度路径上，本次从固定 Linux 源码开始，按打包顺序在内存中应用涉及公平调度文件的补丁。9 组补丁、46 个变更块全部找到唯一的精确上下文。结果把各项修改定位到具体基线代码与调用点。

本节进一步材料：[CPU 三角色完整性能指标](../../system-optimization-studies/cpu-scheduling/foreground-background-results.md)、[系统实验与证据索引](../../research-archive/navigation-drafts/system-study-notes.md#1-cpu-与资源竞争)、[本地模型资源优先级](../../agent-integration-studies/local-model-services/local-model-resource-priority.md)。



## 3 GPU：减少无效搬动，优先保留近期使用的数据

**Omarchy 内核包对 Intel Xe 回收路径的改进集中在四处：可回退的大页请求少搬数据；近期活跃且规模适中的数据暂时保留；已经决定保留的对象少扫几遍；大块内存申请困难时更早回退。** Xe 是 Intel GPU 驱动，下面讨论它管理的缓冲对象，即 GPU 使用的一块块数据；TTM 是驱动使用的图形缓冲内存管理框架。对照基础为本报告固定的 Linux 7.3.6 源码。〔10〕〔11〕〔12〕〔38〕

**核心结论：原有 Xe/TTM 知道“哪些内容可以直接丢、哪些内容必须备份”；Omarchy 内核包采用的补丁进一步利用 GPU 任务提交时间，在短时内存压力下优先保留很可能马上再次使用的 BO，同时在系统持续缺内存时取消保护，并避免同一轮反复扫描必然被保护的对象。** BO 是缓冲对象，例如纹理、计算输入或渲染结果。〔10〕〔11〕〔12〕

**硬件范围：这套回收优化只作用于使用 Intel Xe 驱动的 GPU。** TTM 补丁增加了可复用的遍历辅助接口，但本补丁序列只有 Xe 调用这些接口，并由 Xe 记录任务提交时间、识别活跃地址空间和决定是否保护 BO。Intel i915、AMD amdgpu、Nouveau 和 NVIDIA 官方模块没有接入这套决策；AMD CPU 搭配 NVIDIA GPU 时不会触发它。AMD 与 NVIDIA 的独立改动放在第 3.5 节说明。〔12〕

```text
应用提交 GPU 任务
        ↓
[Omarchy 补丁] 记录 GPU 地址空间最近提交时间
        ↓
[Xe/TTM 已有] 内存压力下，从 TTM LRU 候选队列取得 BO
        ↓
[Xe/TTM 已有] 内容能直接丢弃？
   ├─ 能：直接清除
   └─ 不能：原本进入备份路径
                  ↓
        [Omarchy 补丁] 先判断
        ├─ 搬零散页对本次申请帮助有限 → 跳过备份
        ├─ 最近提交过任务且规模适中 → 短暂保留
        │       ├─ 持续缺内存 → 取消保护，允许备份
        │       └─ 全部候选都会保留 → 停止重复扫描
        └─ 其他情况 → 进入原有 TTM 备份与恢复路径
```

图 3　Xe/TTM 负责丢弃、备份与恢复；Omarchy 补丁改变进入这些路径的时机和扫描工作量。

### 3.1 想取得大块连续内存时，跳过帮助不大的 GPU 备份

**先看要解决的问题。** 内核需要一整块 2 MiB 连续内存，相当于 512 个位置相邻的 4 KiB 页面。Xe 回收 GPU 数据时可以做两类工作：不再需要的数据可以直接丢弃；仍要使用的数据必须先复制到系统内存中的后备区，再释放原来的页面。第二种处理需要搬动数据，成本更高。〔10〕

如果释放出来的是分散在各处的 512 个页面，空闲总量虽然达到 2 MiB，却仍不是一整块连续空间，无法直接满足这次申请。由于这类申请失败后允许改用普通小页，继续搬动仍需使用的 GPU 数据收益很低。

**Omarchy 内核包中的改动是让 Xe 收到“这次申请可以回退”的提示。** Xe 仍先丢弃不再需要的数据；看到该提示后，便在复制仍需使用的数据之前结束本轮回收。计算“预计能回收多少页”时，也只统计本轮真正会处理的页面，避免先报出一批实际不会回收的容量。〔10〕

```text
申请目标：一整块连续 2 MiB
          [4 KiB][4 KiB][4 KiB] ... 连续 512 页

回收结果：总共释放 2 MiB，但页面分散
          [空闲]... [空闲]... [空闲]... 不能组成连续 2 MiB

原路径：丢弃无用数据 -> 复制仍需使用的 GPU 数据 -> 仍可能凑不出连续大块

Omarchy：丢弃无用数据 -> 发现申请可以回退 -> 跳过后续复制 -> 交回分配路径改用小页
```

图 4　Omarchy 改变的是一次内存申请触发的 GPU 回收工作量。

源码先将提示纳入 `xe_shrinker_can_backup` 的判断，再让“可回收量统计”和“实际扫描”共用这一判断。下面是决定跳过备份的关键条件；外层函数还处理运行环境和电源状态。〔10〕（源码定位：8209、8210补丁，xe_shrinker_count、xe_shrinker_can_backup、xe_shrinker_scan）

```c
/* can_backup 的必要条件：允许文件系统操作，且不是可回退大页请求 */
(sc->gfp_mask & __GFP_FS) && !sc->opportunistic_compaction

/* 可丢弃数据处理后：不允许备份就结束本轮 */
if (nr_scanned >= nr_to_scan || !can_backup)
    goto out;
```

### 3.2 给近期使用的数据短暂保护，并随内存压力解除

**改的是“哪些 GPU 数据现在先别动”。** Omarchy 在提交 GPU 工作时记录地址空间的最近活动时间，并统计它绑定的数据量。回收时，最近1秒内提交过工作、绑定数据不超过默认 RAM 五分之一的地址空间，可触发活跃保护。这里的 VM 指 GPU 虚拟地址空间，代码借它把一组缓冲对象关联到同一份 GPU 工作。〔11〕

**源码算例：一台32 GiB内存机器正在处理图形工作。** 假设对象可进入备份路径，地址空间采用代码允许保护的非缺页模式，设备处于正常运行状态；默认大小门槛约为6.4 GiB。下面改变一个条件，观察保护判断如何变化。〔11〕

| 输入场景 | Omarchy 的分支选择 | 直接改变的工作 |
| --- | --- | --- |
| 绑定5 GiB，200毫秒前提交，后台回收仍有进展 | 触发活跃保护 | 暂不备份这组近期使用的数据 |
| 绑定5 GiB，2秒前提交 | 超出活动窗口 | 进入后续常规回收判断 |
| 绑定8 GiB，200毫秒前提交 | 超出大小门槛 | 进入后续常规回收判断 |
| 绑定5 GiB，200毫秒前提交，但本节点后台回收无进展 | 关闭本轮活跃保护 | 允许继续尝试回收这些数据 |

关键代码先找出满足活动时间与大小要求的地址空间，再由 `keep_active` 决定本轮是否保护它。`kswapd` 是 Linux 的后台内存回收线程；它在对应节点出现回收无进展记录时，`keep_active` 被设为假。〔11〕（源码定位：8211、8214、8218、8225补丁，xe_exec_update_vm_time、xe_bo_active_vm、xe_shrinker_scan）

```c
/* 活跃地址空间的关键条件 */
!xe_vm_in_fault_mode(vm) && last && now - last < window &&
    atomic_long_read(&vm->bound_pages) <= limit

/* 本轮是否保留活跃数据 */
.keep_active = !xe_shrinker_kswapd_failed(sc->nid)
```

```text
近期使用 + 数据量适中
          |
          v
     暂时保留 GPU 数据
          |
  本节点后台回收无进展
          |
          v
     解除本轮保护，继续回收
```

**保护会随内存压力变化。** 针对集成显卡，配套补丁还在内存区恢复到相应水位时清除后台回收失败记录，使后续扫描可以再次采用活跃保护。大小阈值最初固定为 RAM 的八分之一，后续改为可配置，默认自动档为五分之一。Omarchy 在这里增加的是活动记录、大小门槛和回收压力之间的联动。〔11〕（源码定位：8220、8225补丁）

### 3.3 已经决定保留的数据，跳过重复扫描和整段遍历

**改的是“作出保留决定后，还要不要重复检查”。** 原有扫描可以先尝试不等待 GPU，再在条件允许时重试等待或回写。Omarchy 新增 `all_kept`，记录本轮对象是否都因活跃保护而保留；如果是，直接返回，省去后续遍历。遇到锁竞争等导致对象未检查的情况，会清除此标记，继续原有处理。〔12〕

**源码流程示例：A、B、C 都属于受保护的活动数据。** 增加 `all_kept` 后，第一轮得出“都保留”便结束；随后增加的批量跳过逻辑还能直接越过同一地址空间的一段对象。它先确认该段没有未映射或标记为不再需要的对象，再把遍历位置移到段尾。〔12〕

```text
只增加活跃保护：
检查 A -> 保留；检查 B -> 保留；检查 C -> 保留
    -> 仍可能进入下一轮，再检查这批对象

增加 all_kept：
检查 A、B、C -> 全部因活跃保护而保留 -> 结束本次遍历流程

再增加批量跳过：
[ A、B、C：同一受保护分组 ] [ D：其他对象 ]
  检查 A -> 确认该组可整体保留 ---------> 继续检查 D
```

对应代码的两个出口分别处理“避免下一轮重扫”和“跳过当前分组”。因此，这组改动既减少数据搬动，也减少为作出同一个保留决定所花的扫描工作。〔12〕（源码定位：8226–8228补丁，xe_shrinker_walk、__xe_shrinker_walk、ttm_bo_lru_cursor_skip_bulk）

```c
/* 全部保留时，不再进入后面的等待/回写遍历 */
if (ret || *scanned >= to_scan || all_kept)
    return ret;

/* 已找到保护对象所属 VM，且该批次没有需要另行检查的对象 */
else if (ttm_bo->bulk_move &&
         keeper == ttm_to_xe_bo(ttm_bo)->vm &&
         !keeper->bulk_unkept)
    ttm_bo_lru_cursor_skip_bulk(&curs);
```

### 3.4 大块内存不好拿时，更早尝试较小的页

**改的是 GPU 缓冲区申请内存时的重试策略。** TTM 原有路径会对有性能收益的申请大小使用允许更多回收重试的标志。Omarchy 让 Xe 设置 `beneficial_no_retry=true`，保留较少重试的 `__GFP_NORETRY`，失败后交回原有的小页回退流程。〔38〕

```text
原路径：尝试较大的页
          -> 允许更多回收/整理重试 -> 仍失败再降低申请大小

Omarchy：Xe 设置 beneficial_no_retry
          -> 不升级为更多重试 -> 失败后降低申请大小再尝试
```

这与第3.1节分别作用于两端：第3.1节减少可回退申请带来的备份工作；本节减少 Xe 自己为获取较大页而追加的回收与整理重试。设置点在 `xe_ttm_tt_populate`，判断点在 `ttm_pool_alloc_page`。〔38〕

### 3.5 AMD 与 NVIDIA：有系统增量，但不是同一类回收优化

Omarchy 内核包对 AMD 与 NVIDIA 另有改动：AMD 侧包括受支持 APU 的 IOMMU DMA 延迟优化和显示修复；NVIDIA 侧把官方模块与内核一同构建、签名，其中 580xx 分支包含 Wayland 模式设置及硬件光标兼容修复。这些属于其他性能或兼容工作，不是 Intel Xe 的 GPU 回收优化。〔1〕〔43〕

**AMD侧的主要性能补丁是APU IOMMU PerfOpt。** IOMMU负责设备DMA地址的转换与隔离；身份域表示设备地址与物理地址保持一一对应。补丁只在GPU是APU、IOMMU使用身份域且硬件声明支持PerfOpt时启用：重新挂接同一身份域，关闭ATS、PRI、PASID和SVA等高级地址转换能力，再设置硬件PerfOpt位。挂起、恢复和解绑路径分别清除、恢复或释放该状态。目标是缩短受支持APU的DMA处理路径，不涉及BO回收。〔43〕

```text
受支持 AMD APU + IOMMU 身份域
              ↓
关闭本路径不用的高级地址转换能力
              ↓
设置 IOMMU PerfOpt
              ↓
使用面向低 DMA 延迟的路径
```

同一内核包还带入一组AMD显示驱动补丁：标准HDMI VRR和ALLM信息包、FRL链路状态处理，以及刷新范围和缓存状态修正。它们使固定内核版本提前获得相关AMD驱动功能与修复。**这些是Omarchy相对同版本Arch增加的包内容，源码能力来自Linux／AMD相关补丁，并非Omarchy独有显示协议或算法。**〔1〕〔43〕

**NVIDIA侧最明确的Omarchy系统工作是模块交付。** `linux-omarchy`在同一次内核构建中，分别生成匹配该内核的NVIDIA开放模块和580xx模块子包：模块使用本次内核源码树编译，以本次内核构建密钥签名，并精确依赖对应内核与用户态驱动版本。开放模块已通过迁移脚本从DKMS切换到预编译包；580xx预编译子包随后扩展到三个x86内核。使用这些子包的机器在内核升级时直接安装已构建模块。〔44〕

```text
构建 Omarchy 内核
      ↓
用同一内核源码与符号表编译 NVIDIA 模块
      ↓
使用内核构建密钥签名
      ↓
内核与匹配模块一起交付
```

580xx分支采用两项外部补丁：Peter Jung的补丁默认开启原子模式设置，使Wayland直接进入所需的显示模式设置路径；硬件光标修复则让系统内存帧缓冲也创建NVKMS表面，避免后续光标路径拿到空表面。**Omarchy的增量是选择补丁并把驱动构建、签名和版本锁定并入自定义内核发布；两项显示功能修复本身不是Omarchy原创。**〔43〕

本节进一步材料：[Intel Xe 回收补丁阶段与源码归因](../../system-optimization-studies/gpu-memory-management/xe-reclaim/source-analysis.md)、[GPU 搬运与回收性能证据汇总](../../system-optimization-studies/gpu-memory-management/performance-evidence.md)、[Intel Xe 社区实机数据](../../system-optimization-studies/gpu-memory-management/xe-reclaim/community-results.md)、[AMD 与 NVIDIA 源码归因](../../system-optimization-studies/driver-build-and-compatibility/source-analysis.md)。

## 4 内存：修正回收判断，并减少交换后的集中等待

**Omarchy 在已有回收提示机制上补了三项判断修正：保留调用者真正申请的大小，把透明大页纳入可回退分类，将申请大小和分类结果一起传递。** 此外，交换页读回路径增加一次及时入队操作；zram 和回写阈值作为配套配置简述。回收提示基础补丁来自已有上游投稿，下面重点展开 Omarchy 包中追加的修改。〔14〕〔15〕〔18〕

### 4.1 分清“原来申请什么”，再决定能否减少回收工作

**改动一：单独保留原始申请大小，避免把普通页误判为可回退大页。** 内存整理流程可能提高回收目标的大小；这个目标不代表调用者原本需要那么大的页。Omarchy 增加 `alloc_order` 保存原始申请大小，分类函数使用它作判断；原有 `order` 继续用于回收目标。〔15〕（源码定位：8205补丁，__perform_reclaim、try_to_free_pages、sc_opportunistic_compaction）

**源码算例：调用者申请4 KiB普通页。** 假设基本页为4 KiB、内存整理把回收目标提高到2 MiB，且申请带有可失败标志。若只看提高后的大小，就会把它归入“可回退的大页申请”；保留原始大小后，`alloc_order=0` 会直接否决这种分类，使回收继续按普通页请求处理。order 表示连续基本页数量的指数：order=0是1页，order=9是512页。〔15〕

```text
同一次申请：原来只要4 KiB，整理流程希望回收出2 MiB

修正前：只看到提高后的 order=9
          + 可失败标志 -> 当成可回退大页 -> 可能减少回收工作

修正后：回收目标 order=9 与原始 alloc_order=0 分开保存
          -> 用 alloc_order=0 分类 -> 普通页请求，走常规回收
```

图 5　Omarchy 增加一项原始信息，修正后续驱动收到的回收提示。

**改动二：把确实可以回退的透明大页识别出来。** 透明大页让系统尝试用较大的页建立映射，失败后可继续使用小页。相关申请不一定带原先检查的两种可失败标志。Omarchy 因此补充完整的 `GFP_TRANSHUGE_LIGHT` 标志组合检查，让这些请求也能向 Xe 等回收器传递“可以回退”的信息。〔15〕（源码定位：8207补丁，gfp_opportunistic_compaction）

下面是追加修正后的分类函数。它先排除普通页和明确要求不能失败的申请，再识别透明大页，最后检查其他可失败标志。GFP 标志是内核随内存申请传入的处理要求。〔15〕（源码定位：8205、8207补丁，mm/internal.h）

```c
static inline bool gfp_opportunistic_compaction(gfp_t gfp_flags, int order)
{
    if (!order || (gfp_flags & __GFP_NOFAIL))
        return false;
    if ((gfp_flags & GFP_TRANSHUGE_LIGHT) == GFP_TRANSHUGE_LIGHT)
        return true;
    return !!(gfp_flags & (__GFP_NORETRY | __GFP_RETRY_MAYFAIL));
}
```

**改动三：多个申请同时到达时，把大小和分类一起交给后台回收。** 早期提示实现分别保存回收阶数和可回退标志。Omarchy 将两者合并到一个原子更新单元 `kswapd_request` 中，使后台线程一次取得配套的请求信息。合并规则保留较大的回收目标；同一批只要出现常规回收请求，本批就按常规回收处理。〔15〕（源码定位：8206补丁，kswapd_request_fold、kswapd）

```text
同一批请求，在后台线程取走前合并：

A：order=9，可以回退 ----+
                        +--> (目标=9，分类=常规回收)
B：order=0，普通页 ------+              |
                                       v
                            后台线程一次取走完整组合
                                       |
                            回收器同时看到大小与分类
```

这三项修正让第3节的 Xe 优化收到更准确的输入：真正可回退的大页可以少做备份，普通页和混合请求仍保留常规回收路径。〔10〕〔15〕

### 4.2 交换页读回时，及时加入回收队列

**改的是“页已读回，但仍暂存在本 CPU 的批处理队列中”这一步。** Omarchy 在特定写缺页路径加入 `lru_add_drain()`，把本 CPU 待加入队列的页及时移交给 LRU 回收链表。LRU 是内核管理内存页回收顺序的数据结构。补丁注释指出，其针对的现象是内存压力下多个任务在直接回收中集中等待 LRU 锁。〔18〕

**源码场景：程序写入一个已经换出的页。** 页从带有 `SWP_SYNCHRONOUS_IO` 标志的同步交换设备读回；如果它不是共享合并页，且尚未进入 LRU，则立即排空本 CPU 的入队批次，再继续后面的交换速率处理。KSM 是合并相同内容页的机制，代码将这类页排除在该操作之外。〔18〕（源码定位：8230补丁，do_swap_page）

```text
程序写入已换出的页 -> 发生写缺页 -> 从交换设备读回
                                      |
                       同步交换设备 + 非 KSM + 尚未进入 LRU
                                      |
                                      v
                         Omarchy 新增 lru_add_drain()
                                      |
                         待入队页及时加入 LRU -> 继续处理
```

```c
if (data_race(si->flags & SWP_SYNCHRONOUS_IO) &&
    (vmf->flags & FAULT_FLAG_WRITE) &&
    !folio_test_ksm(folio) && !folio_test_lru(folio))
    lru_add_drain();
```

**配套配置采用已有 Linux 接口。** Omarchy 同时调整压缩交换容量、读回粒度和回写阈值。下表是发行版的参数选择，与上面的内核代码修正分别记录。〔16〕〔17〕

| Omarchy 的选择 | 用一个场景说明作用 |
| --- | --- |
| zram 逻辑容量取 RAM 的一半与8 GiB中较小者，使用 lzo-rle 压缩 | 16 GiB、32 GiB机器均设置8 GiB压缩交换容量；实际物理内存占用随存入的数据和压缩结果变化 |
| swappiness=1，page-cluster=0 | 回收更偏向文件缓存；发生交换缺页时，以一个页为读回粒度，减少 zram 邻页预读带来的解压工作 |
| 后台回写阈值64 MiB，写入端回写阈值256 MiB | 写入大文件时，按固定字节阈值安排回写，替代随总内存比例增长的阈值 |
| watermark_scale_factor=125，watermark_boost_factor=0 | 增大后台回收的水位间距，并关闭碎片触发的额外水位提升 |

lzo-rle 是结合重复字节编码的 LZO 压缩算法。

### 4.3 实验 CS03：16 MiB 解压输出为何产生约 42.4 MiB 内存峰值

**研究问题是诊断任务展开数据时的内存成本。** Omarchy 研究版本的崩溃诊断工作流先导出转储，再交给调试器分析。本次在 Omarchy 和 Arch 中用合成数据复现展开阶段：每个任务通过相同 zstd 工具将同一份压缩输入展开为 16 MiB 文件，分别写入 tmpfs 内存文件系统或磁盘文件系统，并比较单任务与两个并发任务。双方每种条件预热一次、正式运行三轮，共 24 轮，输出大小与哈希均核对通过。〔40〕

tmpfs 将文件内容保存在内存页中；磁盘条件采用普通缓冲写入，并通过 `fsync` 等待文件写入同步完成。实验资源组设置 256 MiB 内存上限、禁止使用交换空间。测量包含主控程序、工作子进程、解压程序、文件页与相关内核记账。tmpfs 输出的持久备份在测量资源组退出后执行。来源：[实验实现](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/scripts/cs-expand-4g-v3.py)。

| 输出位置／并发数 | 每轮总输出 | Omarchy 内存峰值，中位数（范围），MiB | Arch 内存峰值，中位数（范围），MiB | 文件页／其中共享内存，MiB |
| --- | ---: | ---: | ---: | --- |
| tmpfs／1 | 16 MiB | 42.37（42.36—42.38） | 42.50（42.50—42.51） | 16／16 |
| 磁盘／1 | 16 MiB | 42.49（42.49—42.49） | 42.50（42.50—42.50） | 16／0 |
| tmpfs／2 | 32 MiB | 70.90（65.93—70.96） | 71.07（71.06—71.07） | 32／32 |
| 磁盘／2 | 32 MiB | 70.96（70.95—71.20） | 71.07（71.06—71.08） | 32／0 |

**输出大小与内存峰值统计的是不同对象。** 16 MiB 是一份解压结果的大小；约 42.4 MiB 是整个资源组在执行过程中达到的最高占用，包含程序运行开销和输出数据。两个并发任务各写一份 16 MiB 文件，输出合计 32 MiB，同时增加工作进程和解压缓冲区；主控程序等开销由任务共享，资源组峰值因此增至约 70.9 MiB。

```text
单任务执行期间的资源组
    |
    +-- Python 主控程序
    +-- Python 工作子进程 + zstd 解压程序及缓冲区
    +-- 16 MiB 输出对应的文件页
    `-- 页表等内核记账开销
                 |
                 v
          资源组峰值约 42.4 MiB
```

**一次实际记录展示了“开始、峰值、结束”的区别。** 单任务写磁盘的第一轮中，主程序已经启动、工作子任务尚未启动时，资源组占用 12.62 MiB；执行期间峰值为 42.49 MiB；工作子进程退出、主程序仍在采集结果时，占用降为 28.82 MiB。结束时记录到约 12.14 MiB 匿名内存和 16 MiB 文件缓存。匿名内存包括程序使用的堆、栈等；峰值与结束分项分别对应各自的采样时点。来源：[该轮完整记录](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/evidence/cs-omarchy4g-aux-a-disk1-r1.json)。

**写到磁盘后，文件缓存仍可留在内存中。** Linux 的普通写入先经过页缓存，完成回写后保留干净缓存，以便后续快速读取。`fsync` 等待同步完成，缓存页则继续按内核回收规则管理。

```text
解压程序生成数据
        |
        v
内存中的文件页缓存 -> 写入磁盘 -> fsync 完成
        |
        v
干净缓存仍可驻留，内存紧张时可回收，随后从磁盘重新读取

tmpfs 输出 -> 文件内容由内存页承载
             本实验资源组禁止交换，输出留在内存中
```

因此，两种输出路径的短时内存峰值接近：测量时都保留了完整的输出页。磁盘路径结束时仍有 16／32 MiB 文件缓存；tmpfs 路径同量的文件页属于共享内存统计。读取 `memory.stat` 时，`shmem` 是 `file` 的子集，`file=16 MiB、shmem=16 MiB` 表示其中 16 MiB 属于 tmpfs／共享内存。

**对 Omarchy 自动诊断流程，可以参考按展开后的数据量和并发数规划内存预算。** 两系统都测得单任务资源组峰值约 42.4—42.5 MiB、双任务约 71 MiB，双任务增加了同时驻留的输出和工作进程。选择磁盘输出时，也应计入写入及后续读取的页缓存成本。Omarchy 的单轮分项记录保留了上述程序成本与数据页关系，Arch 对照呈现相同的内存构成趋势。来源：[两系统解压结果与范围](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/final-result-tables-01/expansion.md)、[完整逐轮记录](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-community-final-01/rounds.json)。

本节进一步材料：[内存机制与 Omarchy 配置归因](../../system-optimization-studies/memory-management/resource-boundaries-and-reclaim.md)、[内存实验与证据索引](../../research-archive/navigation-drafts/system-study-notes.md#4-内存申请回收与服务分组)、[系统补充实验结果](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md)。


## 5 文件系统与 I/O：减少一次复制，并把快照变成启动状态

### 5.1 Btrfs 解压路径改变了数据落点

Linux 基线中的相应路径先把 Zstandard（通用数据压缩算法）的解压输出写入工作缓冲区，再调用 `btrfs_decompress_buf2page` 复制到目标页。Omarchy 包中的补丁新增目标映射函数：目标页可用时，解压器直接写入该页；前缀或目标区间空隙仍通过工作缓冲区处理。该补丁与核验的外部投稿改动一致。〔21〕

```text
基线：压缩数据 -> 解压工作缓冲区 -> 复制 -> 目标页

补丁：压缩数据 -> 判断输出位置
                    +-- 已进入目标区间 -> 直接解压到目标页
                    `-- 前缀 / 空隙     -> 工作缓冲区
```

图 6　优化点是适用区间少一次中间复制，文件系统仍是 Btrfs。


### 5.2 Omarchy 把快照与启动镜像绑定，并选择磁盘调度策略

内核包提供了 ADIOS 模块，但所查普通磁盘规则选择 Kyber（控制块设备请求延迟的 I/O 调度器），现有环境的系统盘也选中了 Kyber。从内核模块到设备采用，依次经过可用调度器、设备规则与运行时选择。〔3〕〔23〕

快照方面，Omarchy 在所查 systemd-boot（启动操作系统的引导管理器）实现中，把根快照与匹配的启动镜像绑定，再生成可选择的启动配置。启动只读快照时，临时写入落入 tmpfs/OverlayFS 上层。tmpfs 是使用内存与交换空间的临时文件系统；OverlayFS 把只读下层与可写上层合成为一个可见目录树。这把文件系统状态保存扩展为可进入的旧系统状态。〔24〕

```text
根快照 A + 匹配的启动镜像 A
              |
         生成启动菜单项
              |
       选择 A 进入旧根状态
              |
    只读快照 + 临时可写上层
```

图 7　源码中的快照启动链路。根系统恢复与个人文件备份是不同功能；官方说明明确保留个人目录和其中的配置。〔25〕

### 5.3 实验 E12：根参数改写保留其他选项，并拒绝歧义输入

**测试对象是 Omarchy 的快照启动参数生成函数。** 执行四组输入。两组有效输入都只替换根子卷选择，并保留压缩、SSD（固态硬盘）等其他参数；同时含有子卷 ID（标识编号）的输入，以及缺少子卷选择的输入，都返回错误。这个检查把“能生成一个菜单项”推进到“菜单项指向确定的根状态”。〔26〕


### 5.4 实验 E14：旧系统内容与迁移记录如何共同决定恢复结果

**为什么做：** Omarchy 将系统内容与个人状态分别保存。实验检查取回旧系统内容后，保留的迁移完成标记是否会影响配置重建。

**迁移联动实验 E14：** 迁移是升级时执行的配置变更脚本。Omarchy 用完成标记记录哪些脚本已经执行。本次运行固定提交的原始迁移脚本，先创建系统配置与完成标记，再从迁移前的真实快照生成两个可写副本：

| 旧系统副本使用的状态记录 | 原始脚本的实际结果 | 测试配置 |
| --- | --- | --- |
| 保留先前的完成标记 | 查询认为没有未完成迁移，运行时跳过该项 | 仍然缺失 |
| 使用独立的初始状态记录 | 识别到该迁移并执行 | 重新创建成功 |

```text
迁移前快照：没有新配置
       |
执行迁移：系统配置已创建 + 个人状态中记为已完成
       |
取回旧系统内容，沿用个人状态
       |
旧系统缺少配置，但完成标记仍在 -> 原始脚本跳过该迁移
```

图 8　真实 Btrfs 夹具与原始迁移脚本共同复现的状态分离。

另外两项队列用例中，迁移返回 75 时被记为延期，整体返回 0；返回普通错误 42 时整体也返回 42。两种情形都没有写入完成标记，也没有执行后续迁移。

**说明什么：** 快照能保留系统旧状态，恢复流程还需要协调系统内容与迁移记录。可以考虑让迁移检查目标状态、让变更可重复执行，或为恢复过程增加状态核对。上述行为也与所查版本的官方恢复说明一致。〔28〕〔25〕

### 5.5 实验 E11：更新链对不同失败采用不同处理

**为什么做：** 确认“更新前快照”和“更新后启动核验”怎样影响执行顺序。

**方法：** 执行原始更新脚本的主控制流程，以记录调用和返回指定状态的替身代替软件包更新、重启等外部动作。六个用例均通过。

| 注入情形 | 实际执行结果 |
| --- | --- |
| 全部成功 | 先调用快照，再更新软件包；启动核验后进入重启提示步骤 |
| 快照返回普通失败 | 发出快照告警，继续更新 |
| 快照返回 127，表示未安装 Snapper（创建和管理文件系统快照的工具） | 继续更新，不发出上述普通失败告警 |
| 软件包更新失败 | 停止后续迁移与启动核验 |
| 启动核验失败 | 返回失败，不进入重启提示步骤 |
| 可选工具更新失败 | 发出告警，仍完成后续启动核验 |

**说明什么：** 更新前会尝试创建快照；平台完成检查派发返回成功后，才进入重启提示。本次源码中，x86（常见 Intel、AMD 个人电脑使用的处理器架构）没有登记完成检查实现，派发器直接返回成功；Apple Silicon（苹果自研的电脑芯片平台）调用对应启动包，包未安装时告警并继续，实际验证失败时停止更新。这些分支反映了 Omarchy 对更新连续性和平台完成检查的具体取舍。〔29〕〔37〕

### 5.6 会话内存保护迁移：配置到位后再刷新并记录完成

**为什么做：** 新版 Omarchy 为关键会话增加 `MemoryLow=768M`，并把 oomd 压力条件调整为 60%／10 秒。实验检查旧安装能否在配置文件缺失时等待，在文件到位后刷新系统与用户配置，并在成功后停止重复执行。

```text
三个系统级 systemd drop-in 缺失
          ↓
迁移返回 75：延期，不写完成标记
          ↓
配置文件进入隔离测试目录
          ↓
系统 daemon-reload
          ↓
oomd 参数旧 → try-restart systemd-oomd
          ↓
用户 session.slice 参数旧 → 用户 daemon-reload
          ↓
写完成标记；再次运行直接跳过
```

**实际结果：** 第一次运行没有服务管理调用，也没有完成标记。配置文件到位后，调用顺序为系统配置重载、oomd 条件重启、用户配置重载；隔离测试管理器随后读到三个系统单元与 `session.slice` 的 768 MiB 保护值，以及 oomd 的 60%／10 秒参数。完成标记写入后，第三次运行没有新增 `systemctl` 调用。

这个实验闭环了原迁移脚本、原迁移管理器、延期状态、后置刷新和完成记录。命令由隔离测试函数接收，读回值由测试管理器根据源码配置文件生成，没有修改真实 systemd。来源：[实验说明](../../system-optimization-studies/updates-and-recovery/configuration-migrations/session-memory-protection/integration-checks/README.md)、[结构化结果](../../system-optimization-studies/updates-and-recovery/configuration-migrations/session-memory-protection/integration-checks/evidence/result.json)、[独立核验](../../system-optimization-studies/updates-and-recovery/configuration-migrations/session-memory-protection/integration-checks/analysis/result-verification.md)。

本节进一步材料：[Btrfs 直接解压源码归因与请求算例](../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-analysis.md)、[更新流程源码归因与实验](../../system-optimization-studies/updates-and-recovery/configuration-migrations/source-analysis.md)、[更新优化上层示例](../../system-optimization-studies/updates-and-recovery/configuration-migrations/behavior-overview.md)。


## 6 资源与进程管理：给桌面留空间，按容量安排模型

### 6.1 会话、图形应用和模型使用不同规则

Omarchy 的固定配置把桌面会话设为 `CPUWeight=500`、`MemoryLow=768M`、`MemorySwapMax=0`；模型组设为 `CPUWeight=20`。模型服务另外使用 `Nice=10`、较低 I/O 优先级和 `OOMScoreAdjust=500`。这些值通过既有 Linux/systemd 机制生效。`CPUWeight` 设置同级资源组竞争 CPU 的相对权重；`MemoryLow` 为已经使用的内存提供尽力保护；`MemorySwapMax=0` 禁止该组使用交换。`Nice` 调整进程的 CPU 调度优先级，值越大优先级越低；`OOMScoreAdjust` 调整内核 OOM 选择受害进程时的评分，正值使其更容易被选中。〔30〕〔31〕

```text
用户服务管理器
|
+-- session.slice          桌面会话：权重 500，软保护，禁止交换
|
`-- app.slice              应用组：OOM 处理范围
     +-- app-graphical     浏览器、终端等图形应用
     `-- app-models        本地模型：权重 20
```

图 9　按固定源码简化的资源组关系。CPU 权重在各层的同级资源组之间参与分配，整个层级共同影响最终份额。

对报告总内存达到 56 GiB 的机器，脚本再为图形应用组设置“总内存减 11 GiB”的硬上限。例如，输入恰为 64 GiB 时，生成 53 GiB 上限。11 GiB 预算由 8 GiB 的最坏情况压缩交换空间预算与约 3 GiB 的系统余量组成；模型组位于该图形应用组之外。〔32〕

**实际进程实验 E10：** 从固定源码读取模型策略参数，在独立实验资源组中分别启动基线进程和使用这些参数的进程，再读取进程与内核资源组接口。

| 读回项目 | 基线测试进程 | 使用模型策略的测试进程 |
| --- | --- | --- |
| Nice 值 | 0 | 10 |
| CPU 权重 | 100 | 20 |
| I/O 类别与优先级 | 未显式指定类别 | best-effort（尽力服务类别），7 |
| OOM 调整值 | 200 | 500 |

测试进程实际采用了从 Omarchy 源码读取的四项参数。Omarchy 增加的是面向模型任务的默认策略组合，E10 检查这组策略是否生效。〔31〕

表中基线测试进程的 `OOMScoreAdjust=200` 是实验控制值，用来与 Omarchy 模型策略的 500 对照；它不是 Linux 默认值。

#### 6.1.1 CPUWeight 与 Nice 的区别：资源组份额与任务权重

**CPUWeight 控制一个资源组与同级资源组竞争时的相对份额；Nice 调整普通调度任务自身的权重。** 在启用公平组调度的层次中，可以先理解组间分配，再理解组内任务分配。Nice 通常按进程配置，Linux 实际可在线程层面设置；子进程通常继承父进程的 Nice 值。〔19〕〔39〕

| 参数 | 作用对象 | 数值方向与默认值 | 适合表达的策略 |
| --- | --- | --- | --- |
| CPUWeight | 一个 cgroup 及其层次内的任务 | 常规范围 1—10000，默认 100；越大，竞争时相对份额越高 | 后台模型及其子进程作为一个整体，降低与同级前台组的竞争份额 |
| Nice | 普通调度进程／线程 | 范围 −20—19，通常默认 0；越大，优先程度越低 | 降低某个任务相对同组其他任务的调度权重 |

**单 CPU 算例：两组持续竞争，观察改动作用在哪一层。** 假设 A、B 是同一父组下的直接子组，没有 CPU 配额限制，所有任务都是持续可运行的普通单线程任务。A 组有 A1、A2，B 组有 B1，初始 Nice 均为 0。下图比例用于说明持续竞争下的份额分配。

```text
                     一个 CPU
                         |
                CPUWeight 决定组间份额
                         |
             +-----------+-----------+
             v                       v
       A 组：权重 100            B 组：权重 100
       合计约 50%               合计约 50%
             |                       |
       Nice 参与组内分配              B1
             |
        +----+----+
        v         v
       A1        A2
    Nice=0    Nice=0
    约 25%    约 25%
```

| 在上述初始条件上改变一项 | A 组总份额 | A 组内部变化 | B 组总份额 |
| --- | --- | --- | --- |
| A 组 CPUWeight 从 100 提高到 200 | 约 66.7% | A1、A2 各约 33.3%，一起受益 | 约 33.3% |
| A2 的 Nice 从 0 提高到 10，两组权重仍为 100 | 约 50% | A1 获得组内更多时间，A2 获得更少时间 | 约 50% |

这个例子中，把 A 组所有任务的 Nice 一起提高，改变的是任务权重，组间份额仍由相应层次的组权重参与决定。要直接降低整个 A 组与 B 组的竞争份额，应调整 A 组的 CPUWeight。实际多核系统还会受到任务唤醒、可运行线程数量、CPU 亲和性及组层次影响，性能实验按这些实际条件测量结果。

**权重按竞争关系分配，空闲 CPU 可以继续被利用。** 两个同级组权重为 100 和 20，持续竞争一个 CPU 时，目标份额约为 83.3% 与 16.7%；前台休眠后，后台可以使用空出的计算能力。因此 `CPUWeight=20` 表示相对权重，CPU 使用硬上限由 `CPUQuota` 等配额接口设置。Nice 同样作用于调度待遇，内存和磁盘 I/O 另有对应控制参数。〔19〕〔39〕

#### 6.1.2 实验 CS01 补充：Omarchy 参数把竞争中的 CPU 时间转给前台

**目的与配置。** E10 已核验参数能落到进程，本组进一步把前台、后台 A 和后台 B 分开测量。三个进程执行相同的整数运算，固定在同一个逻辑 CPU；它们是合成计算任务，不是实际语言模型。前台单独成组并保持 `CPUWeight=100`、`Nice=0`；两个后台进程位于另一组，均设 `Nice=10`，只比较后台组权重 100 与 20。这样固定 Nice 后，可单独观察 Omarchy 组权重的效果；其余 Nice 组合在完整矩阵中另行比较。每个条件正式运行三轮，汇总采用算术平均数。

```text
同一个逻辑 CPU
    |
    +-- 前台组：1 个计算进程，CPUWeight=100，Nice=0
    |
    `-- 后台组：2 个计算进程
          对照：CPUWeight=100，Nice=10 / 10
          Omarchy参数：CPUWeight=20，Nice=10 / 10
                         |
                         v
     分别测前台、后台A、后台B的份额、吞吐和块耗时
```

**持续竞争结果。** 每个计算块执行 50,000 次整数乘加。吞吐单位为百万次运算/秒；下表均为三轮算术平均数。

| 参数 | 前台 CPU 份额 | 前台吞吐 | 后台 A 吞吐 | 后台 B 吞吐 | 合计吞吐 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 对照：权重100、后台 Nice 10/10 | 50.25% | 1.410 | 0.658 | 0.683 | 2.752 |
| Omarchy：权重20、后台 Nice 10/10 | 84.01% | 2.331 | 0.225 | 0.217 | 2.773 |

前台吞吐提高 65.29%；后台 A、B 分别下降 65.82% 和 68.29%；合计吞吐变化为 +0.76%。完成相同计算块时，前台平均耗时由 35.32 ms 降到 21.46 ms，后台 A、B 则由 75.75/72.44 ms 增到 206.29/204.30 ms。

**固定工作量结果。** 三个角色各执行 1,000 万次运算。前台平均完成时间由 6.778 秒缩短到 3.892 秒；后台 A、B 分别为 9.720→9.520 秒和 9.857→9.444 秒。前台完成后退出，释放的 CPU 随即被后台使用，因此固定工作量的后台最终完成时间没有按持续竞争时的份额比例增加。无竞争时，单个低权重、Nice=10 任务仍保持 97.63% 单核利用率。

**说明什么。** Omarchy 参数在持续竞争阶段明确牺牲两个后台任务的即时速度，换取前台更快完成；没有竞争者时，后台仍能使用空闲 CPU。这项实验验证的是 Linux/systemd 通用机制下应用 Omarchy 同款参数的效果。来源：[三角色完整指标与范围](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/per-role-metrics.md)、[逐轮结果](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/aligned-results.json)、[独立计算审计](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/validation/calculation-audit.json)。

#### 6.1.3 实验 CS01：五轮周期响应中，检索与短计算呈现不同变化

**目的与配置。** 本组观察间歇到达的前台任务。日志检索每秒执行一次，每次扫描固定 16 MiB 数据；短计算每 50 ms 执行一次固定 SHA-256 计算。每轮 30 秒，分别计划 30 和 600 次请求。前台权重 100、Nice 0，后台四个持续计算进程；前后台共用两个 vCPU，比较权重与 Nice 的单独及组合配置。每条件两个窗口合计五轮，条件顺序交错。

**日志检索结果。** 下表为 Omarchy 五轮汇总。P95 从计划到达算到实际完成，包含唤醒与执行等待；所有检索条件每轮均完成 30 次请求，结果校验通过。

| 后台条件 | P95 中位数（五轮范围），ms | 后台工作块／秒，中位数 |
| --- | ---: | ---: |
| 无后台计算 | 88.06（64.93—283.02） | — |
| 权重 100、Nice 0 | 142.17（104.77—175.98） | 18,168 |
| 权重 20、Nice 0 | 88.96（73.37—115.28） | 18,011 |
| 权重 100、Nice 10 | 131.71（121.64—143.83） | 17,976 |
| 权重 20、Nice 10 | 108.68（91.92—124.40） | 19,603 |

单独降低后台权重后，P95 中位数从 142.17 ms 降至 88.96 ms，按两条件中位数计算降低 37.4%；后台工作量中位数下降约 0.9%。五轮配对中四轮 P95 降低，一轮增加 2.3%。这组间歇检索中，前台等待下一次请求时，后台仍可使用空闲计算能力。

**短计算结果。** 表中完成率按完成数除以每轮计划的 600 次计算；唤醒延迟跨过周期时，夹具跳过已错过的请求，窗口结束时未执行的请求也计入未完成数。

| 后台策略 | P95 中位数（五轮范围），ms | 完成率中位数（五轮范围） |
| --- | ---: | ---: |
| 权重 100、Nice 0 | 19.86（18.39—23.62） | 99.83%（99.33%—100.00%） |
| 权重 20、Nice 0 | 19.69（18.01—21.87） | 99.67%（98.83%—100.00%） |
| 权重 100、Nice 10 | 18.81（17.34—21.19） | 99.33%（99.00%—100.00%） |
| 权重 20、Nice 10 | 20.38（18.04—21.09） | 99.67%（99.50%—100.00%） |

单独降权的 P95 中位数变化约为 0.8%；逐轮配对三轮降低、两轮增加。第一窗口的两轮均改善，第二窗口则一轮改善、两轮增加。**完整重复显示，日志检索的降权收益更明显；短计算的变化较小，并随轮次波动。** 同时观察完成率与完成请求的延迟，才能了解周期任务实际执行了多少工作。

Arch 的诊断记录在阻塞等待路径观察到定时唤醒延迟，并记录 TSC 被标为不稳定、切换到 kvm-clock。该现象连同两系统的完整 130 轮周期数据保留在[计时诊断](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/timer-diagnostic-and-inference-protocol.md)与[最终结果表](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/final-result-tables-01/cpu.md)中。本节给出 Omarchy 环境内的负载观察；资源组权重的直接分配效果见前一节持续竞争实验。来源：[五轮汇总](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-community-final-01/summary.json)、[逐轮配对与窗口结果](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-effects-final-01/cpu.json)。

### 6.2 实验 E03：模型容量判断决定选哪档配置

**为什么做：** 查看 Omarchy 在普通资源接口之上增加了什么决策，以及这种决策如何改变同一模型的启动配置。

**方法：** 在隔离夹具中执行原始容量与选择函数。固定 GPU 容量为 16 GiB，配方包含两档：上下文 65,536、峰值 RAM 40 GiB；上下文 32,768、峰值 RAM 20 GiB。

| 输入 | 实际返回 | 说明 |
| --- | --- | --- |
| 系统 RAM 32 GiB | 上下文 32,768 | 自动选择容量能够容纳的较小档 |
| 系统 RAM 64 GiB | 上下文 65,536 | 容量增大后选择较大档 |
| RAM 32 GiB，模型峰值 24 GiB | 通过 | 加上 8 GiB 桌面余量，恰好到边界 |
| RAM 32 GiB，模型峰值 24.01 GiB | 拒绝 | 超过容量判断边界 |

**说明什么：** Omarchy 增加了模型配方、设备容量和桌面余量之间的选择规则。这里的 8 GiB 是模型准入余量，与上一节图形应用硬上限的 11 GiB 预算用途不同。〔33〕

另外三项用例观察停止计划：给定小、中、大模型分别占用 8、12、24 GiB，缺口为 10 GiB 时返回中模型，缺口为 26 GiB 时返回大模型和中模型，缺口为 50 GiB 时返回空名单。源码优先选最小的够用单项，单项不足时按占用降序累加；总量仍不够则不生成停止名单。这些用例检验了 Omarchy 为腾出模型运行空间而生成停止名单的具体规则。〔33〕

**边界补测 E13：** 同样给出 32 GiB RAM 和两档模型，自动选择得到 32,768 上下文；显式要求 65,536 时，函数返回容量不足，保留了用户指定的要求。显式指定配方没有的 8,192 档时，函数报告该档不存在；GPU 容量只有 8 GiB 时，两档均被拒绝。〔33〕

GPU 地址空间的容量计算也有设备分支。下表按 AMD、Intel、NVIDIA 三家芯片厂商区分设备；统一内存由 CPU 与 GPU 共享，独立显存则位于显卡上。把初始可寻址 GPU 内存固定为 4 GiB，原始函数返回如下结果：

| 系统 RAM | AMD 统一内存分支 | Intel 分支 | 本例 NVIDIA 独立显存分支 |
| --- | --- | --- | --- |
| 16 GiB | 8 GiB | 8 GiB | 4 GiB |
| 32 GiB | 24 GiB | 24 GiB | 4 GiB |
| 64 GiB | 56 GiB | 48 GiB | 4 GiB |

这七个补充用例显示，模型配置选择会同时考虑桌面余量、设备内存规则和用户是否指定档位。表中是容量函数的返回值。〔34〕

#### 6.2.1 实验 CS05：两个 vCPU 预算下，两线程模型生成快于四线程

**目的。** 容量选择决定模型能使用哪档配置，实际推理还需要选择线程数。本组检验：模型与前台任务共享有限 CPU 时，增加线程以及降低模型优先级分别怎样影响工作量。

**模型与配置。** 双方使用同一 Qwen2.5-0.5B-Instruct Q4_K_M 模型文件与 llama.cpp b11046 构建。llama.cpp 是本地模型推理引擎，实验调用其 llama-bench 工具，使用 CPU 后端，模型和前台短计算共用客体 CPU 2、3。模型线程数为 1、2、4；普通策略是权重 100／Nice 0，低优先级策略是权重 20／Nice 10。前台固定权重 100／Nice 0，每 50 ms 计划执行一次短计算。每条件外部预热一次、正式三轮，两系统合计 36 轮。〔41〕

测试分为两个独立场景：处理 512 个合成输入 token（pp512）和逐步生成 64 个 token（tg64）；token 是模型处理的文本单元。计时从模型初始化之后开始。固定 batch=512、ubatch=128、KV 缓存为 f16、mmap 读取模型、poll=0、GPU 层数为 0，模型文件在试跑前读入并核验哈希。模型资源组内存上限为 1 GiB，前台组为 96 MiB。

```text
虚拟机配置 6 vCPU
       |
       `-- 本实验任务实际只使用 CPU 2、3
                    |
                    +-- 前台：周期性短计算
                    `-- 模型：分别采用 1 / 2 / 4 线程
                                  |
                                  v
                    比较输入处理和逐步生成的 token/s
```

**线程数结果。** 下表为普通策略，均取三轮中位数；括号给出生成速度的三轮范围。

| 系统 | 模型线程数 | 输入处理速度，token/s | 生成速度，中位数（范围），token/s |
| --- | ---: | ---: | ---: |
| Omarchy | 1 | 26.08 | 12.13（11.67—12.46） |
| Omarchy | 2 | 37.94 | 14.59（13.75—15.33） |
| Omarchy | 4 | 28.73 | 2.19（2.16—2.34） |
| Arch | 1 | 33.27 | 13.79（13.30—14.35） |
| Arch | 2 | 58.47 | 22.86（22.39—23.69） |
| Arch | 4 | 43.98 | 3.49（3.47—3.58） |

两系统各自比较时，两线程的生成吞吐中位数均最高。Omarchy 从两线程增加到四线程，生成速度由 14.59 降至 2.19 token/s，下降约 85%；输入处理速度也从 37.94 降至 28.73 token/s。四个模型线程共享同两个 vCPU，实验结果支持按有效 CPU 预算选择线程档位。

**优先级结果。** 同一 Omarchy 环境中，三种线程配置分别比较普通与低优先级策略：

| 线程数 | 普通策略生成速度，token/s | 低优先级策略生成速度，token/s | 普通／低优先级策略前台完成率 |
| --- | ---: | ---: | --- |
| 1 | 12.13 | 12.03 | 89.29%／89.10% |
| 2 | 14.59 | 14.78 | 99.39%／99.55% |
| 4 | 2.19 | 2.28 | 99.03%／99.34% |

这些数值分别取三轮中位数。该模型负载下，调整优先级后的生成吞吐和前台完成率变化较小；从两线程增加到四线程带来的吞吐下降更突出。第 6.1.2 节持续竞争实验则清楚显示组权重改变计算份额。两组实验分别回答“竞争时怎样分配”和“模型选多少线程更合适”。

**内存与试跑记录。** Omarchy 各条件的模型进程峰值 RSS 中位数约为 570.5—570.7 MiB。RSS 表示进程映射的驻留物理页；cgroup 的 `memory.peak` 表示记账到该组的内存峰值。模型经 mmap 映射，部分文件页在服务启动前已被读取，其记账归属需结合预读条件理解。首次试跑因可用内存约 2022 MiB、低于夹具设定的 2048 MiB 门槛，在模型启动前停止；核算驻留规模、前台上限和运行余量后，将启动门槛修订为 1792 MiB，模型组 1 GiB 上限及运行中 1 GiB 客体余量保护保持，随后试跑与正式矩阵完成。来源：[门槛根因与复测](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/model-admission-root-cause.md)。

**结论与建议。** Omarchy 的模型管理可以在已有容量与上下文选择之外，参考有效 CPU 预算提供线程档位，并用真实推理的输入处理、生成吞吐和前台完成率一起验证。后台资源权重继续用于安排竞争待遇。来源：[模型三轮汇总](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-model-final-01/summary.json)、[完整逐轮结果](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-model-final-01/rounds.json)。

### 6.3 策略运行记录 E04：应用组压力触发了组内终止选择

Omarchy 将 app.slice 配置为内存压力处置范围，桌面会话位于另一分支。首轮实验运行在应用组内，持续回收等待使父组压力达到约76%–79%。日志记录压力超过50%并持续20秒以上，随后在该父组下选择并终止其他终端作用域，共有三个时点的处置记录。该记录直接展示了应用组策略的作用范围。〔35〕

复测将夹具放到独立实验子树，并在约两秒后解除该夹具的软阈值。三轮完成后，实验组任务数与内存占用均归零，后续日志没有新增 OOM 处置。**可借鉴之处是把资源组层次、压力统计范围和终止候选范围一起设计。** Omarchy 固定配置将应用组作为 OOM 处理范围、把桌面会话放在另一分支，正是需要从代码中理解的策略选择。〔35〕〔19〕


### 6.4 通用机制实验 CS04：事件通知减少等待过程的检查次数与 CPU 时间

**目的与配置。** 本实验比较 Linux 已有的两种等待方式。Omarchy 的显示器监控源码记录了一个具体改动：旧方式每两秒查询合盖与显示器状态，当前方式改为订阅 Hyprland 显示器事件和 systemd-logind 的合盖、睡眠恢复事件。实验用隔离夹具测量这种机制变化的资源差异：Omarchy 和 Arch 运行同一个 Python 管道程序，每 200 ms 发送一个事件，共发送 50 个；轮询方式每次休眠 10 ms 后检查管道，事件方式阻塞等待管道可读。双方两种方式各预热一次、正式三轮，共 12 轮，各轮均按顺序收到全部 50 个事件。这里记录的 CPU 时间是消费者等待和读取事件所用的进程 CPU 时间。〔42〕

| 系统 | 方式 | 接收端检查次数，三轮平均 | 接收端 CPU 时间，三轮平均（范围），ms |
| --- | --- | ---: | ---: |
| Omarchy | 轮询 | 707.33 | 127.19（115.24—137.55） |
| Omarchy | 事件通知 | 50.00 | 19.90（19.06—20.42） |
| Arch | 轮询 | 578.67 | 111.03（108.56—115.24） |
| Arch | 事件通知 | 49.67 | 15.97（12.80—22.26） |

**实验说明。** 事件等待减少了无数据时的重复检查。Omarchy 接收端 CPU 时间平均降低 84.4%，Arch 平均降低 85.6%。这项结果验证的是 Linux 通用事件等待机制，两套系统使用同一夹具获得了相同方向的效果。

**源码实例。** Omarchy 的增量是把自己的显示器与合盖监控从定时查询改为事件订阅。显示器接入、拔出或配置重载时，由 Hyprland 事件触发处理；开盖、合盖或睡眠恢复时，由 systemd-logind 事件触发处理。源码还保留 60 秒低频兜底，并在事件后按 1 秒、3 秒和 7 秒复查，以处理显示器信息延迟就绪。事件接口来自 Linux、Hyprland 和 systemd；Omarchy 优化的是自身监控脚本的触发方式和恢复流程。来源：[事件机制结果](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/final-result-tables-01/mechanism.md)、[逐轮数据与延迟记录](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-community-final-01/rounds.json)、[显示器与合盖监控源码](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-hyprland-monitor-watch)。

### 6.5 实验 CS02：资源限制应绑定真正执行任务的进程组

**目的与做法。** 检查 Agent 直接创建工具、通过 Omarchy 入口启动应用、向已有服务发请求三种路径的资源归属。双方分别测试普通 Shell、独立 systemd 组和已有服务请求，每种三次；Omarchy 另测三次真实 TUI 启动入口，共 21 次路径观察。读取父子进程关系、实际 cgroup 和服务执行身份。

**结果。** 两系统中直接创建的子工具均继承执行者的资源组。Omarchy 的实际 TUI 入口经过 UWSM，三次都进入独立图形应用 scope，子工具也留在该组。UWSM 利用 systemd 管理 Wayland 会话和应用；scope 是管理一组进程的单位。请求已启动的独立服务时，调用者保留会话组，服务工作进程保持在服务组。

```text
Shell 直接创建：会话组中的 Agent -> 同组工具
Omarchy TUI：  应用启动入口 -> 图形应用 scope -> 同组工具
已有服务请求：会话组中的 Agent -> 发送请求 -> 服务组中的执行者
```

**结论。** 资源开销由真正执行工作的进程产生。Omarchy 的应用启动入口把程序与资源组对应起来；Agent 请求独立服务时，应将所需限制配置到服务执行组。该观察与前述权重实验相连：先确定执行者归属，再决定对哪个组设置权重、内存预算与压力处置规则。来源：[路径实验与示意](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/reports/experimental-report.md)、[原始证据索引](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/method-notes/evidence-index.md)。

本节进一步材料：[本地模型资源优先级与性能代价](../../agent-integration-studies/local-model-services/local-model-resource-priority.md)、[CPU 三角色完整性能指标](../../system-optimization-studies/cpu-scheduling/foreground-background-results.md)、[内存限制与执行进程归因](../../system-optimization-studies/memory-management/resource-boundaries-and-reclaim.md)。

## 7 对个人 Agent OS 的参考建议

**第一，可以参考将桌面、图形应用和模型任务组织为清楚的资源规则。** 合成竞争实验应用 Omarchy 的 `CPUWeight=20`、`Nice=10` 参数后，前台 CPU 份额的三轮平均值由 50.25% 升至 84.01%，两个后台任务的吞吐分别下降 65.82% 和 68.29%。实际入口观察又确认了直接子工具与独立服务的资源归属。配置时应先定位真正的执行组，再同时评价前台收益、后台吞吐和压力处置范围。

**第二，可以参考把容量、有效 CPU 预算与用户请求一起用于模型配置。** 同一配方在 32 GiB 与 64 GiB 条件下选择不同上下文档位；实际小模型在两个 vCPU 预算下，两线程生成速度最高，增加到四线程后明显下降。可以在容量准入之后选择线程档位，再用输入处理、生成吞吐和前台完成率检验配置，并向用户呈现简短的选择理由。

**第三，可以参考把恢复点、启动选择与迁移状态连成完整流程。** 更新实验展示不同失败的继续与停止位置；真实快照及迁移实验展示取回旧系统内容后，系统内容与完成记录的相互影响。可以考虑迁移幂等性、目标配置核对与恢复过程的状态协调。

**第四，可以参考把诊断并发与常驻任务开销纳入资源预算。** 解压实验中，每份输出 16 MiB，单任务资源组峰值约 42.4 MiB，双任务约 70.9 MiB，磁盘输出也保留文件缓存。通用事件机制实验在接收相同 50 个事件时减少了检查次数与 CPU 时间；Omarchy 的音频、电源和显示器组件展示了如何把事件接口接入具体常驻服务。诊断工具可以按展开后的数据量控制并发，常驻服务可以在状态变化时执行对应处理。

源码比较展示了 Omarchy 内核包在 CPU 调度、Xe 回收、内存分类与解压路径上的定向修改；原始代码实验和运行记录检验模型策略、更新分支、根参数选择和迁移状态处理；性能对照与路径观察量化了 CPU 份额、模型线程和诊断并发，并用通用机制实验解释常驻服务采用事件通知后的资源变化。

## 版本与实验索引

点击下表实验编号可查看逐项结果与原始输出。

| 对象 | 固定版本或提交 | 在本文中的用途 |
| --- | --- | --- |
| Linux / Arch 包 | Linux 7.3.6；Arch 7.3.6.arch1-2，提交 20c6d386a067 | 同版本内核与配置基线 |
| Omarchy 内核包 | 1:7.3.6-10，提交 339f9b9c91fe | CPU、GPU、内存、文件系统补丁 |
| Omarchy 系统策略 | 提交 58a8c6aec092 | 资源组、zram、系统恢复 |
| 模型管理器 | 提交 a2bdadce7a84 | 容量、配置选择与停止计划 |
| Omarchy 性能实验环境 | Omarchy 4.5.0-3；内核 7.2.15-1-omarchy；Hyprland 0.56.2-4 | 完整桌面下的策略、模型、解压、事件与入口实验 |
| Arch 性能实验环境 | 内核 7.2.11-arch1-1；命令行会话 | 相同虚拟硬件与夹具，各系统内部参数对照 |
| 模型及推理引擎 | Qwen2.5-0.5B-Instruct Q4_K_M；llama.cpp b11046 | CPU 后端的 pp512、tg64 与 1／2／4 线程对照 |

| 验证编号 | 为什么做 | 本文采用的结果 |
| --- | --- | --- |
| S01 | 把 CPU 优化定位到基线代码 | 9 组补丁、46 个变更块精确匹配 |
| [E03](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E03) | 查看模型配置如何随容量改变 | 32 / 64 GiB 输入分别返回 32,768 / 65,536 上下文 |
| [E04](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E04) | 检查压力统计与终止范围 | 首轮父组处理波及其他作用域；独立分组和短时观察复测完成 |
| [E10](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E10) | 检查模型策略是否落到进程 | Nice 10、CPU 权重 20、I/O 优先级 7、OOM 调整值 500 均读回 |
| [E11](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E11) | 确认更新失败后的执行顺序 | 快照失败告警后继续；启动核验失败阻止进入重启提示 |
| [E12](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E12) | 检查快照根选择是否明确 | 两组有效输入保留其他参数；两组歧义或缺失输入被拒绝 |
| [E13](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E13) | 检查显式档位与不同 GPU 容量规则 | 自动选择、显式要求、容量不足和设备分支共七项通过 |
| [E14](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md#E14) | 检查取回旧系统内容后的迁移记录与队列 | 保留完成标记时跳过；独立初始记录时执行；延期和失败均阻止后项执行 |
| [CS01 三角色持续竞争](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/per-role-metrics.md) | 后台 Nice 均为 10，组权重 100 与 20 各三轮，分别记录前台和两个后台 | 前台份额平均值 50.25%→84.01%；两个后台吞吐分别下降 65.82% 和 68.29%；合计吞吐 +0.76% |
| [CS01 周期响应](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-community-final-01/summary.json) | 两系统各 13 个条件、每条件五轮，本文单列 Omarchy 观察 | Omarchy 检索降权组 P95 中位数降低 37.4%；短计算中位数变化约 0.8%，逐轮有波动 |
| [CS02](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/reports/experimental-report.md) | 两系统共 21 次启动／服务路径观察 | 子工具继承执行者的组；Omarchy TUI 进入图形应用 scope；已有服务保留服务组 |
| [CS03](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/final-result-tables-01/expansion.md) | 两系统各 4 个输出／并发条件、每条件三轮 | 两边单任务峰值约 42.4—42.5 MiB、双任务约 71 MiB；磁盘输出仍有文件缓存 |
| [CS04](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/final-result-tables-01/mechanism.md) | 同一管道夹具在两系统各比较 2 种等待方式、每种三轮 | Linux 通用事件等待使接收端 CPU 时间在 Omarchy 平均降低 84.4%、Arch 平均降低 85.6% |
| [CS05](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-model-final-01/summary.json) | 两系统各 3 种线程数 × 2 种策略，每条件三轮 | 两个 vCPU 预算下，两线程生成吞吐最高；Omarchy 两线程 14.59、四线程 2.19 token/s |

本表汇总 Omarchy 容量选择、资源策略、更新恢复与完成后的性能实验。既有实验及首轮异常见[配套实验资料](../../system-optimization-studies/cross-system-baselines/policy-function-catalog/README.md)；本批四份补充材料见[实验交付入口](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/README.md)，逐轮来源、故障诊断与参数记录见[完整证据索引](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/research-summary/method-notes/evidence-index.md)。第一窗口原始结果及先前报告副本继续保留，当前表格按完整轮次汇总。


## 参考来源

1. Omarchy 内核打包配方与配置：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/PKGBUILD)；[来源 2](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/config.x86_64)。
2. 包内 BORE 补丁与对应上游版本：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0110-bore-7.0.1.patch)；[来源 2](../../source-snapshots/bore-scheduler/575c13bd2d8a/patches/testing/0001-linux7.3-rc2-bore-7.0.1.patch)。
3. 包内 ADIOS 补丁与对应上游版本：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0150-adios-3.3.0r2.patch)；[来源 2](../../source-snapshots/adios/8e7feddde8a3/patches/stable/0001-linux7.3-rc1-ADIOS-3.3.0r3.patch)。
4. Arch 同版本内核打包配方与配置：[来源 1](../../source-snapshots/arch-linux-package/20c6d386a067/PKGBUILD)；[来源 2](../../source-snapshots/arch-linux-package/20c6d386a067/config.x86_64)。
5. AIOS 请求时间片、调用链与合作式中断：[来源 1](../../source-snapshots/aios/292d98f78c83/aios/scheduler/rr_scheduler.py#L116-L163)；[来源 2](../../source-snapshots/aios/292d98f78c83/aios/llm_core/adapter.py#L835-L855)；[来源 3](../../source-snapshots/aios/292d98f78c83/aios/context/simple_context.py#L116-L148)。
6. Agno 后台并发限制与事件循环作用域：[来源 1](../../source-snapshots/agno/2a536810bb49/libs/agno/agno/run/concurrency.py#L1-L141)。
7. 公平调度中当前任务的权重更新：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0152-sched-fair-reweight-current-task-only-for-a-common-cgroup.patch)；[来源 2](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0153-sched-fair-reweight-current-task-at-dequeue-and-weight-change.patch)。
8. 重新赋权时的虚拟保护状态修正：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0151-sched-eevdf-fix-vprot-across-reweighting.patch)。
9. 延迟唤醒任务的正向 lag 上限：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0154-sched-fair-limit-positive-lag-of-delayed-wakeup.patch)。
10. Xe 识别可回退回收提示：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8209-xe-shrinker-use-opportunistic-hint.patch)；[8210补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8210-xe-shrinker-single-backup-decision.patch)。
11. Xe 活跃窗口、大小阈值与回收失败后的退路：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8211-xe-shrinker-skip-active-vm.patch)；[来源 2](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8225-xe-shrinker-active-vm-ram-divisor.patch)；[来源 3](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8218-xe-shrinker-protect-active-vms-until-kswapd-fails.patch)；[8214补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8214-xe-shrinker-protect-only-small-active-vms.patch)；[8220补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8220-mm-page_alloc-clear-kswapd-failures-when-a-zone-recovers.patch)。
12. Xe 受保护对象的重复遍历处理：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8226-xe-shrinker-skip-repeat-walks-when-all-kept.patch)；[8227补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8227-drm-ttm-lru-cursor-skip-bulk-range.patch)；[8228补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8228-xe-shrinker-skip-protected-vm-lru-range.patch)。
13. AIOS 本地模型参数及服务端点分支：[来源 1](../../source-snapshots/aios/292d98f78c83/aios/llm_core/adapter.py#L220-L253)。
14. 回收提示基础补丁与原始投稿：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8204-mm-opportunistic-compaction.patch)；[来源 2](https://lists.openwall.net/linux-kernel/2026/06/17/148)。
15. 原始申请阶数、原子传递和大页分类：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8205-mm-hint-uses-allocation-order.patch)；[来源 2](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8206-mm-carry-order-and-hint-in-one-word.patch)；[来源 3](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8207-mm-classify-huge-page-allocations-as-failable.patch)。
16. Omarchy 压缩交换设备运行配置：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/default/systemd/zram-generator.conf.d/90-omarchy.conf)。
17. Omarchy 交换、回收水位和脏页参数：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/etc/sysctl.d/99-omarchy-sysctl.conf)。
18. 同步交换写缺页中的 LRU 批处理：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8230-mm-swap-in-lru-drain-for-synchronous-swap.patch)。
19. Linux cgroup 控制器与 systemd 资源接口：[来源 1](../../source-snapshots/linux/497791a0a96b/Documentation/admin-guide/cgroup-v2.rst)；[来源 2](../../source-snapshots/systemd/2a622db7ddbe/man/systemd.resource-control.xml)。
20. AIOS 内容记忆的字段与请求处理：[来源 1](../../source-snapshots/aios/292d98f78c83/aios/memory/manager.py#L168-L223)。
21. Btrfs 直接解压补丁、同版本基线与外部投稿：[来源 1](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0302-btrfs-zstd-decompress-direct-to-page.patch)；[来源 2](../../source-snapshots/linux/1a0388846138/fs/btrfs/zstd.c)；[来源 3](https://lists.openwall.net/linux-kernel/2026/09/04/2462)。
22. Linux Btrfs 文件克隆实现：[来源 1](../../source-snapshots/linux/497791a0a96b/fs/btrfs/reflink.c)。
23. Omarchy 普通磁盘调度器选择规则：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/etc/udev/rules.d/60-omarchy-io-scheduler.rules)。
24. 快照与启动镜像绑定、快照临时写入层：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-boot-sync#L303-L345)；[来源 2](../../source-snapshots/omarchy/58a8c6aec092/default/initcpio/hooks/omarchy-snapshot-overlay)。
25. Omarchy 官方快照与恢复范围说明：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/manual/47-system-snapshots.md)。
26. Omarchy 快照根参数替换与拒绝条件：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-boot-sync#L169-L189)。
27. AIOS LSFS 文件版本与索引：[来源 1](../../source-snapshots/aios/292d98f78c83/aios/storage/filesystem/lsfs.py#L34-L138)。
28. Omarchy 迁移状态标记、延期与错误处理：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-migrate)。
29. Omarchy 更新主流程与错误分支：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update)。
30. Omarchy 桌面会话资源保护：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/session.slice.d/10-omarchy.conf)。
31. Omarchy 模型资源组与进程优先级：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice)；[来源 2](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)。
32. 高内存机器的图形应用硬上限：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-apply-high-memory#L1-L52)。
33. Omarchy 模型容量、配置选择与停止计划：[来源 1](../../source-snapshots/omarchy-local-ai/a2bdadce7a84/agent_local.py#L1395-L1421)；[来源 2](../../source-snapshots/omarchy-local-ai/a2bdadce7a84/agent_local.py#L2877-L2891)。
34. Omarchy 不同 GPU 分支的容量上限计算：[来源 1](../../source-snapshots/omarchy-local-ai/a2bdadce7a84/agent_local.py#L457-L467)。
35. Omarchy 应用组的 OOM 候选范围：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/default/systemd/user/app.slice.d/10-oomd.conf)。
36. AIOS 请求线程与处理线程：[来源 1](../../source-snapshots/aios/292d98f78c83/aios/syscall/__init__.py#L1-L40)；[来源 2](../../source-snapshots/aios/292d98f78c83/aios/scheduler/base.py#L109-L145)。
37. 平台启动检查与未登记实现的处理：[来源 1](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update-boot#L19-L37)；[来源 2](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-lifecycle-dispatch#L106-L126)。
38. Xe 大页申请的重试与回退：[8229补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8229-drm-ttm-xe-no-retry-at-beneficial-order.patch)。
39. Linux 普通任务 Nice 与公平组调度语义：[sched(7)](https://man7.org/linux/man-pages/man7/sched.7.html)；systemd 进程优先级配置：[systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#Nice=)。
40. Omarchy 崩溃诊断工作流：[固定版本源码](../../source-snapshots/omarchy/58a8c6aec092/default/agents/skills/omarchy-diagnose-crash/SKILL.md)。
41. llama-bench 输入处理与生成测试：[固定版本源码](../../source-snapshots/llama.cpp/retrieved-1944ab221658/tools/llama-bench/llama-bench.cpp)。
42. Omarchy 显示器与合盖监控从定时查询改为事件订阅：[监控源码](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-hyprland-monitor-watch)。
43. 其他 GPU 的独立处理：[AMD APU IOMMU PerfOpt 补丁](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0712-drm-amdgpu-perfopt-in-identity-domain.patch)；[NVIDIA 默认启用原子模式设置](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/nvidia580-0001-Enable-atomic-kernel-modesetting-by-default.patch)；[NVIDIA 硬件光标兼容修复](../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/nvidia580-0002-Fix-hardware-cursor-crash.patch)。
44. NVIDIA 模块交付与版本联动：[内核构建及模块子包](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/PKGBUILD)；[开放驱动版本联动检查](../../source-snapshots/omarchy-pkgs/e557477a1753/tests/nvidia-open-lockstep.sh)；[580xx版本联动检查](../../source-snapshots/omarchy-pkgs/e557477a1753/tests/nvidia-580xx-lockstep.sh)；[开放模块DKMS迁移](../../source-snapshots/omarchy/58a8c6aec092/migrations/1793685083.sh)。
