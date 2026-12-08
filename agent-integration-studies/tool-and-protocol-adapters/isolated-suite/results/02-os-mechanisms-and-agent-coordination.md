# Omarchy 操作系统机制与 Agent 协同实验

## 1. 系统层发现：内核、调度、内存和文件系统

本机发行版信息为 `ID=omarchy`、`ID_LIKE=arch`，版本为 4.5.0。安装包为 Omarchy 4.5.0-3，内核为 `linux-omarchy 7.2.15-1`。包说明包含 BORE CPU 调度器和 ADIOS I/O 调度器。

| 对象 | 实际读回结果 | 证据意义 |
| --- | --- | --- |
| BORE | `CONFIG_SCHED_BORE=y`、`kernel.sched_bore=1` | 内核包含且运行时启用 BORE |
| 抢占与时钟配置 | `CONFIG_PREEMPT_DYNAMIC=y`、`CONFIG_HZ=1000` | 内核构建配置具有桌面交互相关的调度设置 |
| sched_ext | 内核支持，运行状态 `disabled` | 当前使用状态与编译能力分开记录 |
| 虚拟磁盘 I/O 调度器 | `none mq-deadline [kyber] bfq` | 测试磁盘实际选择 Kyber |
| Btrfs | `compress=zstd:3`，根子卷 `@` | 文件系统启用压缩和子卷布局 |
| zram | 活跃设备使用 zstd；配置 `zram-size=ram`、优先级 100 | 压缩交换空间属于现有系统配置 |
| 内存回收 | swappiness 150；vfs_cache_pressure 50；page-cluster 0 | 参数针对压缩交换和缓存保留作了配置 |
| 脏页写回 | background 64 MiB；dirty 上限 256 MiB；写回间隔 15 秒 | 采用明确的字节阈值 |
| 内存压力服务 | systemd-oomd 活跃 | 系统存在独立的内存压力管理服务 |
| 网络 | 默认 qdisc 为 fq，TCP 拥塞控制为 bbr | 当前网络栈参数已读回 |

这些实测项目将调研对象展开为三个层面：Linux 内核与系统参数、Omarchy 的维护和桌面入口、Agent 运行时适配。本机内核包声明包含 ADIOS，测试磁盘当前选用 Kyber。

证据：[系统清单](../d10-os-inventory.json)、[内核包说明](../guest-evidence/evidence/os-kernel-package.json)、[内核配置](../guest-evidence/evidence/kernel-config-selected.txt)、[调度器运行值](../guest-evidence/evidence/scheduler-runtime.json)、[最终参数读回](../guest-evidence/evidence/final-effective-tuning.json)、[zram 有效配置](../guest-evidence/evidence/os-zram-effective-config.json)。

## 2. CPU、内存与任务数预算

在新建的用户级 systemd scope 中运行相同的合成计算任务，分别设置 100% 和 50% CPUQuota，并设置 MemoryMax=128 MiB、TasksMax=16。CPUQuota 的百分比以一个逻辑 CPU 的时间为基准；TasksMax 统计任务数，进程中的线程也分别计数，定义见 [systemd 资源控制文档](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)。进程从自己的 cgroup 读取到 `cpu.max`、`memory.max`、`pids.max`；所有样本中的内存和任务数上限均与设置一致。

CPU 任务的计算内容保持一致。以下列出全部七轮采样，保留首轮和后续校准的差异。

| 轮次 | CPUQuota | 采样时间 / s | 进程 CPU 时间 / s | CPU 时间 / 采样时间 |
| --- | --- | --- | --- | --- |
| 初轮 1 | 100% | 6.000 | 5.245 | 87.41% |
| 初轮 1 | 50% | 6.000 | 3.566 | 59.43% |
| 初轮 2 | 50% | 6.000 | 2.939 | 48.98% |
| 初轮 2 | 100% | 6.000 | 5.386 | 89.76% |
| 多时钟复测 | 50% | 10.000 | 7.759 | 77.59% |
| 多时钟复测 | 100% | 10.000 | 9.954 | 99.54% |
| 宿主机独立计时校准 | 50% | 10.000 | 4.990 | 49.90% |

独立校准中，宿主机从提交到收到结果耗时 10.478 秒，虚拟机阶段耗时 10.273 秒。计算区间为 10.000 秒，进程 CPU 时间为 4.990 秒；`cpu.max` 为 `50000 100000`，节流周期数增加 100。此前窗口中的比值存在离散，全部样本保留在表中；报告采用参数读回、节流计数与独立校准共同描述预算控制。

证据：[四轮初测](../guest-evidence/evidence/cpu-quota-results.json)、[多时钟复测](../guest-evidence/evidence/cpu-clock-results.json)、[独立校准](../guest-evidence/evidence/clock-calibration-result.json)、[宿主机计时](../host-clock-comparison.json)。

## 3. Agent 与 MCP 子进程继承同一资源边界

将真实 Goose 会话放入新 scope，配置 CPUQuota 50%、MemoryMax 1 GiB、TasksMax 256。Goose 启动 MCP 服务后，服务进程读回与 Agent 相同的 cgroup 路径和限制。

```text
systemd 用户 scope
CPUQuota=50% / MemoryMax=1 GiB / TasksMax=256
    |
    +-- Goose 真实会话
    |      |
    |      +-- Python MCP 服务
    |             +-- 读测试日志
    |             +-- 检查测试配置
    |             +-- 写摘要
    |
    +-- 同一组的 CPU、内存、任务数统计
```

该会话完成全部三个工具操作，退出码 0，峰值 cgroup 内存为 83.95 MiB。Agent 和 MCP 子进程均在正常结束后退出。这里的峰值为本地合成任务的实际样本。

资源控制使用 [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) 和 [systemd scope](https://www.freedesktop.org/software/systemd/man/latest/systemd.scope.html) 的现有接口；本轮原型将其应用到 Agent 会话及工具子进程。

证据：[完整结果](../guest-evidence/evidence/managed-agent-result.json)、[真实命令与输出](../guest-evidence/evidence/managed-goose-mcp.json)。

## 4. 截止时长管理能够结束整组任务

对配置相同工具的 Goose 会话设置 5 秒 `RuntimeMaxSec`，模型接口对业务请求延迟 20 秒。修复监控脚本后，真实 MCP 服务成功启动并向模型声明三个工具。期限到达时 scope 返回 `Result=timeout`，进程以 SIGTERM 结束；该 scope 和 MCP PID 检查均无残留进程。

之后将接口恢复为三工具场景，使用同一客户端配置重新运行。日志读取、配置检查和摘要写入全部完成，退出码 0。

监控修复涉及一个真实系统边界：未启用 CPU controller 的 cgroup 中可能没有 `cpu.max`。首轮监控脚本直接读取该文件，导致 MCP 初始化失败。第二版逐项检查可用性，把缺失项记为 null，工具服务正常启动。验收增加了“必须实际记录到 MCP PID”和“恢复后必须再次完成工具链”，消除了只看空进程列表的误判。

证据：[首轮错误](../guest-evidence/evidence/goose-scope-deadline.json)、[修复后结果](../guest-evidence/evidence/goose-scope-deadline-fixed-result.json)、[修复后的监控脚本](../guest-evidence/mcp-process-tracer-v2.py)。

## 5. Cline 的共享 Hub 需要单独管理生命周期

本轮初始任务启动了一个 Cline Hub。之后在新的 scope 中运行 Cline CLI，前台任务完成、CLI PID 消失，但 Hub PID 保持不变，仍处于此前的终端 scope 中。

```text
本轮新建的 Cline scope              已存在的实验终端 scope
        |                                    |
    Cline CLI 任务                       Cline Hub
        |                                    |
    前台任务完成                         继续运行并被复用
        |
    CLI 进程退出
```

这一结果给资源入口增加了明确要求：除了当前命令及其新建子进程，还要识别复用的后台服务。可以把会话预算和后台运行时预算分开配置，并为后台服务保留独立的状态、结束和审计接口。本轮在所有任务结束后，依据 PID、命令行、工作目录和启动时间确认归属，再正常结束该实验 Hub。

证据：[Cline scope 与 Hub 对照](../guest-evidence/evidence/cline-scope-hub-result.json)、[最终进程核验](../guest-evidence/evidence/final-integrity.json)。

## 6. Btrfs 写时复制实验

新建 8 MiB 合成文件，使用 `cp --reflink=always` 创建克隆，随后用 `filefrag -v` 检查共享 extent。初始文件和克隆内容一致。只修改克隆前 16 字节并同步后，原文件 SHA-256 与修改前相同，克隆的其余字节与原文件一致。

```text
原始文件 ----+
             +---- 共享数据块
克隆文件 ----+

修改克隆的前 16 字节后：
原始文件 ---------- 原有内容，SHA-256 不变
克隆文件 ---------- 新的数据块 + 其余共享数据块
```

可参考该方式，为 Agent 的工作目录提供轻量副本，再对变更做内容核对。文件级 CoW 试验与后述系统快照源码核对分别记录。

证据：[CoW 结果](../guest-evidence/evidence/btrfs-cow-result.json)、[修改前 extent](../../../../research-archive/editorial-drafts/agent-integration-studies/tool-and-protocol-adapters/isolated-suite/guest-evidence/evidence/btrfs-extents-before.json)、[修改后 extent](../guest-evidence/evidence/btrfs-extents-after.json)。

## 7. 更新快照与启动恢复入口的实现链路

已安装脚本及现有配置形成如下链路：

```text
取得更新锁
          -> 更新空间检查（10 GiB 阈值）
          -> 更新前快照调用
          -> 系统软件包更新与迁移

Snapper 根配置：Btrfs / NUMBER_LIMIT=5 / 时间线关闭
          -> limine-snapper-watcher（当前运行中）
          -> 快照与启动条目同步

恢复入口：omarchy-snapshot restore
          -> limine-snapper-restore
```

更新脚本在软件包更新前调用快照创建；当创建失败时，会输出明确警告并继续更新。该行为应作为恢复链路设计的一部分：调用检查点与检查点实际建立成功，需要具有独立状态。

现有 `limine-snapper-sync.service` 处于 active/running。Snapper 根配置读回为 `SUBVOLUME=/`、`FSTYPE=btrfs`、`NUMBER_LIMIT=5`、`TIMELINE_CREATE=no`。本节证据类型为已安装源码、配置和服务运行状态。

证据：[更新源码](../guest-evidence/os-sources/omarchy-update)、[快照源码](../guest-evidence/os-sources/omarchy-snapshot)、[调用顺序检查](../guest-evidence/evidence/update-chain-source-check-corrected.json)、[Snapper 现有配置摘要](../guest-evidence/evidence/snapshot-existing-metadata.json)、[同步服务状态](../guest-evidence/evidence/final-snapshot-service.json)。

## 8. 对 Agent 与操作系统结合的参考方向

| 已验证的依据 | 可以参考的实现方向 |
| --- | --- |
| Goose 与 MCP 继承同一 scope；超时后整组结束 | 以 Agent 会话为单位设置预算、期限和进程统计 |
| Cline 前台退出后复用 Hub 仍存在 | 将前台会话与共享后台服务分别纳入生命周期管理 |
| 三款 Agent 复用同一 MCP 服务 | 工具实现共享，客户端配置、权限和完成协议分别适配 |
| 原生崩溃入口完整传递元数据与 Skill 路径 | 将系统事件整理成结构化任务，再交给选定 Agent |
| Btrfs 克隆修改不改变源文件；系统已有快照调用链 | 在可控变更前建立检查点，变更后核验结果并保存恢复入口 |

参考机制说明：[Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)、[BORE 项目](https://github.com/firelzrd/bore-scheduler)、[Btrfs reflink](https://btrfs.readthedocs.io/en/latest/Reflink.html)。本报告中的本机版本和配置以实验记录为准。
