# 回收优化归因：Omarchy内核包具体增加了什么

**第4节应拆成两条主线：完整传递内存申请要求，以及按活跃程度和回收结果减少GPU数据搬动与重复扫描。调度保护终点修复属于CPU调度，适合另列。** 这些改动是Omarchy内核包在固定Linux基线上追加的补丁；底层内存回收、GPU驱动和调度器来自Linux。

## 1 先看Arch已有内容与Omarchy增量

| 研究对象 | Linux/Arch基线已有内容 | Omarchy内核包追加的行为 |
| --- | --- | --- |
| 内存回收请求 | 按申请页数、申请标志启动直接回收或后台回收 | 增加可回退申请的处理提示；保留原始申请大小；把大小与提示一次性交接 |
| Intel Xe回收 | Xe驱动管理GPU缓冲区，按是否允许等待GPU、写回等条件分阶段回收 | 保护近期活跃且规模合适的GPU地址空间；压力加重时解除、恢复时重新允许；全部因保护留下时停止重复遍历 |
| 调度权重变化 | 调度器根据权重维护任务的虚拟运行进度和运行保护状态 | 在重新赋权时同步保护终点，避免本来无保护的任务意外重新受保护 |

这里的“追加”是打包和代码差异归因。固定Omarchy打包配方先使用Linux源码和Arch基础补丁，再列入8204—8207、8211等Xe补丁以及0151。研究采用“Omarchy内核包维护的补丁增量”这一表述；补丁条目本身不作为全球原创或独有技术的证据。

来源：[Omarchy打包配方](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/PKGBUILD#L1)、[Arch打包配方](../../source-code/arch-linux-package/20c6d386a067/PKGBUILD#L1)、[保留的源码指纹](../../experiments/system/materials/reclaim-attribution-2026-12-07/validation/source-manifest.json)。

## 2 内存：把“要多大、失败能否回退”一起交给回收线程

### 2.1 “请求语义”到底是什么

内存申请并非都具有相同要求。这里至少有两项信息：

1. **申请阶数order**：申请连续多少页，页是操作系统管理内存的小块。order=5表示2的5次方，即32个连续页；4 KiB页条件下是128 KiB。
2. **处理提示hint**：这次申请能否接受失败或改用其他方式。例如申请大块连续内存失败后可以退回小页，就不一定值得为了凑这一块内存而搬走大量仍在使用的数据。

kswapd是Linux的后台内存回收线程。它接收申请要求，组织回收；直接回收则由当前申请任务参与执行。Omarchy补丁8204增加处理提示，让回收器区分“可回退的大块申请”和“应按常规尽力处理的申请”。同一批请求只要含有一个常规要求，就保留常规处理；不能被后到的可回退申请降级。

来源：[8204提示设计](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8204-mm-opportunistic-compaction.patch#L8)。

### 2.2 第一步改进：用原始申请大小分类

回收器为了整理内存，可能提高自己的回收目标；提高后的目标不代表调用方真的申请了那么大一块。8205把原始order另行传入，按“调用方原本要什么”判断是否可采用回退处理。

```text
原始申请：1页（order=0）
            │
回收目标可能被内部策略提高
            │
补丁前分类容易受提高后的目标影响
补丁后单独保留原始order=0 → 按常规处理
```

代码概念对应：`reclaim_order`表示回收目标，`order`保留原始要求；`gfp_opportunistic_compaction(gfp_mask, order)`使用后者。随后8207补充可退回小页的透明大页申请识别。透明大页是内核尽量用较大页面映射内存、失败时可回退小页的机制。

来源：[8205原始申请大小](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8205-mm-hint-uses-allocation-order.patch#L26)、[8207大页分类](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8207-mm-classify-huge-page-allocations-as-failable.patch#L8)。

### 2.3 第二步改进：两个字段作为一个整体交接

“原子操作”是把一次状态更新作为不可拆开的步骤完成，使其他执行者不会看到只更新一半的状态。8206把order和hint编码进同一个整数：

```c
request = (order << 2) | hint;
```

新申请用比较并交换操作合并进来，保留最大的order；回收线程用一次交换取走整份请求，同时把待处理槽位恢复为空。比较并交换指“只有值仍等于刚才读到的旧值时才更新，否则重新读取后重试”。

原实验复现的交接顺序如下：

```text
补丁前：两个字段分开维护（已含8204提示功能的中间版本）
  回收线程：读走旧order=9，并取走旧hint
  新申请：  带来order=5和常规处理要求
  回收线程：把order字段清零
  结果：    待处理order=0，新的申请大小未保留

8206之后：order和hint同一次交换
  回收线程：一次取走{9,可回退}，槽位变为空
  新申请：  一次合入{5,常规}
  结果：    待处理请求完整保留为{5,常规}
```

**这组“前后”是Omarchy补丁序列中8206前后的对照。** 原生Linux基线没有8204新增的这份hint字段，不能把含hint的旧实现直接叫“Arch原来的实现”。

来源：[8206编码、合并和交换](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8206-mm-carry-order-and-hint-in-one-word.patch#L8)、[受控交错实验](../../experiments/system/materials/system-followup-2026-12-06/scripts/mm-request-extended.c#L34)。

**实验结果。** 原函数夹具在Windows用户进程内编译执行，构造上述交错顺序：旧待处理order为0，新实现为5，并保留常规提示；另用10,000批固定种子请求与独立合并规则比较，结果一致。这里的验证对象是状态交接正确性。6144个分类输入验证8207的识别规则，是另一组检查。

来源：[实验源码](../../experiments/system/materials/system-followup-2026-12-06/scripts/mm-request-extended.c)、[原始输出](../../experiments/system/materials/system-followup-2026-12-06/evidence/compiled-fixtures-01/mm-stdout.json)。

## 3 Xe GPU：保护正在用的数据，真正缺内存时再放开

Xe是Intel GPU的Linux驱动。缓冲区对象是驱动管理的一块GPU数据；`xe_vm`是GPU地址空间，用来组织GPU看到的地址与数据映射，这里的VM不是运行Omarchy的VirtualBox虚拟机。

### 3.1 用近期活动和大小决定是否暂时保留

8211记录GPU地址空间最近提交工作的时间；8214增加已绑定数据总量的条件；8225把容量门槛改为可配置。固定补丁序列最终默认活跃窗口为1000毫秒，自动容量门槛为系统RAM的五分之一，源码早期8214中的八分之一已被后续修改。

假设其他适用条件满足：一个地址空间刚在100毫秒前提交工作、绑定数据低于门槛，回收时暂时保留它，减少刚移走又需要搬回的数据。太久未活动或超过容量门槛的对象不靠这条规则获得保护。

来源：[活动时间](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8211-xe-shrinker-skip-active-vm.patch#L14)、[大小条件](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8214-xe-shrinker-protect-only-small-active-vms.patch#L13)、[最终可配置门槛](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8225-xe-shrinker-active-vm-ram-divisor.patch#L28)。

### 3.2 回收失败时解除保护，恢复后重新允许保护

长期保护也可能阻碍腾出内存。8218检查相应内存节点的kswapd失败计数：计数非零时关闭这次扫描的活跃保护。节点是内核组织一组内存资源的单位；本实验合成了节点状态。

8220在内存区域恢复到足够空闲的状态后清除失败计数；对应功能由集成Xe设备初始化时启用。因此策略有完整的恢复路径：

```text
回收正常 → 允许按活动时间和大小保护
    │
kswapd有一次未回收出内存 → 暂时放开活跃保护
    │
内存区域恢复、相应功能启用 → 清除失败计数
    └────────────────────→ 再次检查活跃保护
```

原函数测试显示：单节点失败计数1或16，在区域恢复且开关启用时由非零变为0。旧分支保留这些计数；区域尚未恢复时，两版都不清除。共七组输入、十四条前后输出。

来源：[8218解除保护](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8218-xe-shrinker-protect-active-vms-until-kswapd-fails.patch#L27)、[8220恢复计数](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8220-mm-page_alloc-clear-kswapd-failures-when-a-zone-recovers.patch#L79)、[已完成原函数测试](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-recovery-state-02/results.json)。

### 3.3 全部因为保护而留下，就不再重复扫描

原Xe回收控制会分阶段尝试：先不等GPU、也不写回；再允许等待；最后尝试写回。写回是把需要保留的数据转存，以便释放当前占用。如果所有对象都是依据活跃保护规则留下的，换成“允许等待/写回”再走一遍，仍然会撞上相同保护规则。

8226向上层返回`all_kept`，表示本轮全部是因保护而保留；首轮遇到这个结果就停止后续阶段：

```c
if (ret || *scanned >= to_scan || all_kept)
    return ret;
```

```text
全部被保护：
  加8226前  不等待扫描 → 允许等待扫描 → 写回扫描   共3次
  加8226后  不等待扫描 → 已确认全部保护，结束     共1次

存在其他未完成原因：
  例如对象锁暂时拿不到、等待GPU后可能回收
       → all_kept=false，保留后续尝试机会
```

补丁同时记录对象锁失败或跳过情况，避免把“没有检查完整”误当作“全部已确认受保护”。这里的比较也是已采用活跃保护后、加8226前后的补丁序列对照。

来源：[8226完整返回条件与跳过记录](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/8226-xe-shrinker-skip-repeat-walks-when-all-kept.patch#L1)。

**实验结果。** 提取原外层控制函数，底层扫描用合成状态替身。全部保护且允许后续阶段的输入，调用次数3→1；并非全部保护时仍为3→3；原本禁止后续阶段时为1→1。这里测到的是控制函数调用次数，实际Intel GPU回收耗时要在真实设备上另测。

来源：[原始25条控制与辅助函数输出](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-xe-control-02/results.json)。

## 4 调度保护终点：属于CPU调度状态修复

0151应从“回收优化”移到CPU调度部分。调度器的虚拟运行进度是按任务权重折算的进度；保护终点是判断当前任务是否仍处于短期运行保护区间的边界。

```text
原先：运行进度900，保护终点900 → 无保护
降低权重后，新运行进度变成800

旧处理：保护终点仍900 → 800小于900，意外重新受保护
新处理：同步保护终点为800 → 保持无保护
```

补丁在当前任务没有相对保护状态时设置`se->vprot = se->vruntime`，并在相关重新入队路径取消已经不可靠的保护。原函数17条状态输出验证了这类状态修复；数据900/800是合成输入的虚拟时间值，不是毫秒。

来源：[0151补丁](../../source-code/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0151-sched-eevdf-fix-vprot-across-reweighting.patch#L1)、[原始状态测试](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-reweight-state-01/results.json)。

## 5 对灵玑 OS真正可借鉴的部分

1. **保留请求原意。** 将原始申请大小、可否失败等约束传到实际执行回收的地方，不用内部提高后的工作目标替代原要求。
2. **关联字段一起交接。** 同一个请求的大小与处理方式需要作为整体更新；回归测试覆盖消费与新请求同时到来的顺序。
3. **保护策略要有解除与恢复。** 平时避免回收活跃数据，回收无进展时放开，压力解除后恢复；三种状态都要测试。
4. **让执行结果说明为什么没完成。** “主动保护”“暂时拿不到锁”“需要等待设备”应区别返回，上层才能决定结束或重试。

当前证据的强项是源码差异与可复核的行为对照，按上述四个具体设计点借鉴。不要把3→1次函数调用改写成系统性能提升三倍，也不要把补丁中间版本直接代表整个Arch系统。
