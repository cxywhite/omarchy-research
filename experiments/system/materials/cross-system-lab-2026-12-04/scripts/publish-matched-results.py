"""Create a new report revision and evidence summaries; preserve earlier drafts."""
import csv
import hashlib
import json
import pathlib
import re
import statistics

LAB=pathlib.Path(__file__).resolve().parents[1]
WORKSPACE=LAB.parents[1]
REPORT=WORKSPACE/'deliverables/2026-12-04/system-comparison'
source=REPORT/'drafts/system-report-content-v2.md'
original_bytes=source.read_bytes()
original=original_bytes.decode('utf8')
text=original
data=json.loads((LAB/'analysis/matched-results-v1.json').read_text(encoding='utf8'))
extents={}
extent_rows=[]
for system in ['omarchy','arch']:
    evidence=json.loads((LAB/'evidence'/(system+'-compressed-extents-audit.json')).read_text(encoding='utf8'))
    assert evidence['exit_code']==0
    files=json.loads(evidence['stdout'])['files']
    assert len(files)==12
    extents[system]={}
    for level in [1,3]:
        values=[]
        for item in files:
            if item['level']!=level:continue
            blocks=set()
            logical=0
            for entry in item['extent_items']:
                assert 'extent compression 3 (zstd)' in entry
                blocks.add(tuple(map(int,re.search(r'extent data disk byte (\d+) nr (\d+)',entry).groups())))
                logical+=int(re.search(r'extent data offset \d+ nr (\d+) ram',entry)[1])
            physical=sum(x[1] for x in blocks)
            assert logical==item['logical_bytes']==4194304
            row={'system':system,'sample':item['sample'],'level':level,'logical_bytes':logical,
                 'encoded_extent_bytes':physical,'stat_blocks_bytes':item['stat_allocated_bytes'],
                 'compressed_extents':len(blocks),'warmup':item['sample']=='sample-00'}
            extent_rows.append(row)
            if not row['warmup']:values.append(physical)
        extents[system][str(level)]={'values':values,'median':statistics.median(values)}
        assert values==[262144]*5

def replace(old,new):
    global text
    assert text.count(old)==1,old[:100]
    text=text.replace(old,new,1)

def insert_before(marker,content):
    replace(marker,content.rstrip()+'\n\n'+marker)

def full(system,key):return data['full'][system]['combined'][key]['median']
def policy(system,mode,key):return data['policies'][system][mode][key]['median']
def fmt(x):return f'{x:,.2f}'

off=data['bore']['off']['combined']['p99_ms']['median']
on=data['bore']['on']['combined']['p99_ms']['median']
reduction=(1-on/off)*100

old_intro='Omarchy 的系统层特点，是围绕个人电脑的响应性、内存压力和系统恢复，对 Linux 运行路径与默认策略做定向修改。最值得展开的代码包括 CPU 调度中的权重更新、Intel Xe 的活跃数据保护、内存申请分类，以及 Btrfs 的直接解压。桌面资源分组、模型准入和快照启动，则把底层机制变成具体的使用规则。补充实测进一步验证了快照旧状态、进程策略、更新失败分支，以及系统恢复后迁移记录的处理。'
replace(old_intro,f'''Omarchy 围绕个人电脑的响应性、内存压力和系统恢复，对 Linux 运行路径与默认策略做定向修改。**本轮最明确的性能结果来自 BORE 开关对照：在相同 Omarchy 内核、相同 CPU 竞争负载下，开启后，每轮短任务唤醒延迟 P99 的中位数从 {off:.2f} ms 降至 {on:.2f} ms，下降 {reduction:.1f}%。** 单任务计算吞吐接近；内存复制、进程创建和文件 I/O 的结果各有差别，后文逐项说明。〔M01—M07〕

源码研究重点保留 CPU 权重更新、Intel Xe 活跃数据保护、内存申请分类与 Btrfs 直接解压。桌面资源分组、模型准入和快照启动，则把底层机制变成具体规则。Agno AgentOS 的真实部署进一步展示了应用层增量：统一执行入口、工作流状态和运行记录。〔M08〕''')
old_env='运行实验使用现有 Omarchy 环境：6 个 vCPU、约 6 GiB 配置内存、Linux 7.2.15、Btrfs，以及 VirtualBox 图形设备。实验验证具体规则、资源边界和文件行为；内核补丁的逐块对照使用前述 7.3.6 源码。'
replace(old_env,'''本轮运行对象为 Omarchy、Arch Linux，以及同一 Arch 上实际部署的 Agno AgentOS 3.1.12。运行内核分别为 **7.2.15-1-omarchy** 和 **7.2.11-arch1-1**；源码逐块对照仍采用前述 Linux 7.3.6。源码版本与运行版本分别列示。具体参数的效果通过同一内核内的开关或策略对照判断。

| 受控条件 | 三种运行状态共同采用的设置 |
| --- | --- |
| 宿主与并行占用 | 同一 Windows 宿主；每次只运行一台实验虚拟机 |
| 虚拟硬件 | 6 vCPU、6144 MiB RAM、CPU 执行上限 100%、相同 AHCI 控制器和 VBoxSVGA 图形设备 |
| 基准运行时 | 同一 CPython 3.11.18；1,886 个文件逐字节校验一致 |
| 负载与资源边界 | 同一脚本、数据种子、数据量；基准上限 768 MiB；普通测试禁止换页 |
| CPU 分配 | 后台服务限制在 CPU 0—1；单线程基准固定 CPU 2；四进程使用 CPU 2—5 |
| 文件策略测试 | 同一镜像的独立 Btrfs 副本；相同初始空间、挂载参数与测试顺序 |
| 重复与资源记录 | 每组 1 次预热、5 次正式采样；起测宿主 CPU ≤20%、可用内存 ≥1 GiB；执行中持续记录资源 |

共完成 19 组基准、95 个正式轮次。Omarchy 与 Arch 综合基准各重复两组，AgentOS 常驻状态运行一组，分别得到 10、10、5 个正式样本。下文性能表使用中位数；P99 先在每轮内部计算，再汇总各轮 P99。策略对照采用交替顺序，实验后恢复原设置。〔M01—M07〕

```text
相同虚拟硬件 + 相同基准运行时 + 相同工作负载
                         |
        +----------------+----------------+
        |                |                |
      Omarchy           Arch        Arch + Agno 服务
        |                |                |
        +----------------+----------------+
                         |
              分维度比较实际运行结果
                         |
   Omarchy 内部再做 BORE 关/开/关/开 -> 判断具体设置效果
```

综合基准测量系统组合的实际表现；BORE 与 I/O 调度器开关对照测量指定策略的效果。''')

cpu_section=f'''### 2.4 同条件实测 M01—M03：主要收益出现在短任务尾部延迟

**为什么做：** 区分“持续计算更快”和“后台计算时短任务更及时”。前者用固定 SHA256 工作量衡量，后者在同一 CPU 上同时运行四个计算竞争者，观察每次 2 ms 睡眠后的额外等待。

| 综合基准 | Omarchy | Arch | Arch + Agno 常驻 |
| --- | ---: | ---: | ---: |
| 单进程 SHA256，MiB/s ↑ | {fmt(full('omarchy','cpu_mib_s'))} | {fmt(full('arch','cpu_mib_s'))} | {fmt(full('arch-agno','cpu_mib_s'))} |
| 四进程合计，MiB/s ↑ | {fmt(full('omarchy','parallel_mib_s'))} | {fmt(full('arch','parallel_mib_s'))} | {fmt(full('arch-agno','parallel_mib_s'))} |
| 每轮唤醒延迟 P99，ms ↓ | {fmt(full('omarchy','wake_p99_ms'))} | {fmt(full('arch','wake_p99_ms'))} | {fmt(full('arch-agno','wake_p99_ms'))} |

Omarchy 与 Arch 的单进程吞吐分别为 836.08 和 835.67 MiB/s，接近；四进程吞吐在这轮 Arch 上更高。三种状态的调度与吞吐结果呈现不同方向，因此继续做下面的同内核开关对照。

| 同一 Omarchy 内核的顺序对照 | 关闭 A | 开启 B | 关闭 C | 开启 D |
| --- | ---: | ---: | ---: | ---: |
| 每轮 P99 的中位数，ms | 366.50 | 256.34 | 269.47 | 235.82 |

两次开启均降低了对应对照组的尾部延迟。合并两组后，关闭与开启各 10 轮，结果为 **{off:.2f} → {on:.2f} ms，下降 {reduction:.1f}%**。开启时 10 轮均完成 400 次唤醒；关闭时 6 轮完成 400 次，其余 4 轮在达到 15 秒观察上限时结束，实际完成 307—361 次。所有轮次均保留统计。

单独的计算对照中，BORE 关闭与开启的吞吐为 828.46、838.11 MiB/s，约相差 1.2%，取值范围重叠。**本实验支持的优化点是竞争负载下的短任务尾部响应。** 这适合用来讨论个人桌面在后台运行任务时的响应目标。'''
insert_before('## 3 GPU：按申请类型与活跃状态调整 Xe 回收',cpu_section)

memory_section=f'''### 4.4 同条件实测 M01 / M04：复制与换入分别测量

**为什么做：** 将内存的普通访问能力与交换策略分开。普通访问测试先逐页写入 64 MiB，再重复复制；换页测试创建同样的 128 MiB 私有映射，主动换出，等待 2 秒，再逐页读回。两系统每轮均确认实际换出 128 MiB，并校验读回结果。

| 实测项目 | Omarchy | Arch |
| --- | ---: | ---: |
| 64 MiB 首次逐页访问，ms ↓ | {fmt(full('omarchy','first_touch_ms'))} | {fmt(full('arch','first_touch_ms'))} |
| 内存复制，MiB/s ↑ | {fmt(full('omarchy','memory_copy_mib_s'))} | {fmt(full('arch','memory_copy_mib_s'))} |
| 128 MiB 换入，ms ↓ | {fmt(policy('omarchy','pageout','page_in_s')*1000)} | {fmt(policy('arch','pageout','page_in_s')*1000)} |
| 换入期间主要缺页次数 | 32,768 | 4,163 |

这组负载中，Arch 的首次访问和换入耗时更低。Omarchy 的换出数据进入 zram，Arch 使用磁盘交换文件；两者保留各自的实际交换配置。测试数据的单页压缩收益很低，Omarchy 的 zram 数据统计接近原始字节数。这一例展示了交换后端、数据可压缩性与换入行为需要同时观察。

运行配置也有版本差异：本轮 Omarchy 的 `swappiness` 实际为 150、`vfs_cache_pressure` 为 50；Arch 为 60、100。第 4.2 节的参数表描述固定源码版本，本节描述实际运行实例。'''
insert_before('## 5 文件系统与 I/O：减少一次复制，并把快照变成启动状态',memory_section)

filesystem_section=f'''### 5.6 同条件实测 M05 / M06 / M09：压缩空间相同，I/O 表现按操作区分

**为什么做：** 核对压缩等级与磁盘调度器实际改变了什么，并在两套系统上执行相同的快照操作。

压缩测试使用固定 4 MiB 合成文本，交替写入 zstd:1 与 zstd:3 文件。直接核验 Btrfs 区段后，两系统、两等级的每个正式样本均为 **32 个压缩区段，共 256 KiB 数据区段**，相对 4 MiB 逻辑内容减少 93.75%；此数不包含文件系统元数据。较高等级在这份数据上没有进一步减少区段占用。

| Omarchy 同盘 I/O 调度器对照 | mq-deadline | Kyber |
| --- | ---: | ---: |
| 8 MiB 写入并同步，ms ↓ | {fmt(policy('omarchy','ioscheduler','mq-deadline/write_fsync_s')*1000)} | {fmt(policy('omarchy','ioscheduler','kyber/write_fsync_s')*1000)} |
| 8 MiB 直接读取，ms ↓ | {fmt(policy('omarchy','ioscheduler','mq-deadline/direct_read_s')*1000)} | {fmt(policy('omarchy','ioscheduler','kyber/direct_read_s')*1000)} |
| 创建并同步 64 个小文件，ms ↓ | {fmt(policy('omarchy','ioscheduler','mq-deadline/metadata_create_fsync_s')*1000)} | {fmt(policy('omarchy','ioscheduler','kyber/metadata_create_fsync_s')*1000)} |

Kyber 的直接读取在本轮更快，小文件创建则更慢。Arch 上的相同操作也呈现各自的取舍，详细数值保留在实验明细。该负载串行提交 I/O，直接读取绕过客体页缓存，宿主缓存保留。可参考的做法是按实际负载选取调度策略。

快照测试在三种状态下都先保存 4 MiB 内容、创建只读快照，再追加原内容。**25 个正式样本全部保留了快照中的原始哈希，且快照均为只读。** 这验证了共同的 Btrfs 基础；Omarchy 进一步增加的启动镜像绑定与恢复入口，见第 5.3 节的源码链路。'''
insert_before('## 6 资源调度',filesystem_section) if text.count('## 6 资源调度')==1 else None

quota_section=f'''### 6.4 同条件实测 M07：CPU 配额在两系统均能落到任务

**为什么做：** 验证资源上限由哪些现有机制实施。同一 512 MiB SHA256 任务分别运行在 100% 与 50% CPU 配额下，每次都读回配额和节流计数。

| 任务耗时中位数，秒 ↓ | 100% 配额 | 50% 配额 |
| --- | ---: | ---: |
| Omarchy | {policy('omarchy','quota','100/wall_s'):.3f} | {policy('omarchy','quota','50/wall_s'):.3f} |
| Arch | {policy('arch','quota','100/wall_s'):.3f} | {policy('arch','quota','50/wall_s'):.3f} |

两系统的低配额组均出现更长的完成时间，并读到了实际节流记录。Linux/systemd 执行资源边界；Omarchy 的研究重点是前述分组方式、默认权重、内存预算与准入规则。'''
insert_before('## 7 进程与线程：系统任务边界和 Agent 并发边界不同',quota_section)

agent_section=f'''### 7.5 同条件实测 M01 / M08：真实服务增加工作流与持久记录

**为什么做：** 同时观察系统创建任务的成本，以及部署 AgentOS 后新增的执行链路。

| 同一基准任务，中位数 | Omarchy | Arch | Arch + Agno 常驻 |
| --- | ---: | ---: | ---: |
| 单次 fork 与等待，μs ↓ | {fmt(full('omarchy','fork_wait_us'))} | {fmt(full('arch','fork_wait_us'))} | {fmt(full('arch-agno','fork_wait_us'))} |
| 128 次线程启动与回收，ms ↓ | {fmt(full('omarchy','thread_128_ms'))} | {fmt(full('arch','thread_128_ms'))} | {fmt(full('arch-agno','thread_128_ms'))} |
| 管道往返，μs ↓ | {fmt(full('omarchy','pipe_roundtrip_us'))} | {fmt(full('arch','pipe_roundtrip_us'))} | {fmt(full('arch-agno','pipe_roundtrip_us'))} |

本轮 Omarchy 的进程、线程创建耗时高于 Arch，管道往返接近。AgentOS 常驻表描述服务在线时的整机状态；其实际新增行为另用相同函数的直接调用与工作流调用来测量。

```text
直接调用：输入 -> 同一个任务函数 -> 结果

Agno 调用：输入 -> 本机 HTTP -> 工作流 -> 同一个任务函数
                                        |
                           返回结果 + 运行状态 + SQLite 记录
```

在 Arch 上实际运行 Agno AgentOS 3.1.12，使用 SQLite 保存记录。两条执行路径均固定 CPU 0、512 MiB 内存上限和 128 个任务上限，采用同一 Python 3.14.9 与同一任务函数。四种任务各执行一次预热和三次正式调用，未接入模型推理。

| 相同任务 | 直接调用，ms | Agno 工作流端到端，ms |
| --- | ---: | ---: |
| 250,000 次 SHA256 链式计算 | {fmt(data['agentos']['cpu']['direct_ms']['median'])} | {fmt(data['agentos']['cpu']['http_ms']['median'])} |
| 16 MiB 内存写入与校验 | {fmt(data['agentos']['memory']['direct_ms']['median'])} | {fmt(data['agentos']['memory']['http_ms']['median'])} |
| 1 MiB 文件写入、同步与校验 | {fmt(data['agentos']['file']['direct_ms']['median'])} | {fmt(data['agentos']['file']['http_ms']['median'])} |
| 读取本任务资源控制状态 | {fmt(data['agentos']['inspect']['direct_ms']['median'])} | {fmt(data['agentos']['inspect']['http_ms']['median'])} |

16 次工作流调用全部完成，结果与直接调用一致；数据库保留 16 条会话和 16 条运行记录，完整性检查通过。服务就绪后的资源组内存约 144 MiB。**本次部署体现的增量是工作流入口、运行状态和持久记录，其代价是服务常驻资源与接口开销。** 内存、CPU 亲和性和任务数限制由系统资源组实施。'''
insert_before('## 8 对个人 Agent OS 的参考建议',agent_section)
replace('可以优先参考三条思路。**第一，保护用户仍在操作的桌面。**',f'''BORE 对照提供了一项可以优先参考的目标：在后台计算竞争下，测量并降低交互任务的尾部延迟。本轮下降 {reduction:.1f}% 的结果来自同一内核内的反复开关，适合用于讨论响应性优化。

在产品策略上还可以参考三条思路。**第一，保护用户仍在操作的桌面。**''')
replace('| Agno | 提交 2a536810bb49 | 后台并发控制 |','| Agno 源码函数样本 | 提交 2a536810bb49 | 后台并发控制 |\n| Agno 实际部署 | 3.1.12；提交 9195f9e2a293 | HTTP 工作流、持久记录与系统常驻对照 |')

new_index='''### 本轮跨系统实测索引

| 编号 | 目的 | 已完成的对照 |
| --- | --- | --- |
| M01 | 分维度比较系统性能 | Omarchy、Arch、Arch + Agno 运行相同完整基准；10 / 10 / 5 个正式样本 |
| M02 | 归因 BORE 对尾部响应的影响 | 同一 Omarchy 内核按关、开、关、开运行；各状态 10 轮 |
| M03 | 检查 BORE 对纯计算的影响 | 开、关各 5 轮同一计算任务 |
| M04 | 比较同样数据的换出与读回 | 两系统各 5 轮，均实际换出 128 MiB，读回校验通过 |
| M05 | 比较压缩等级与实际空间 | 两系统、两等级各 5 轮；另核验全部压缩数据区段 |
| M06 | 比较同盘 I/O 策略 | 两系统交替运行 mq-deadline 与 Kyber，各 5 轮并恢复原值 |
| M07 | 检查 CPU 配额的执行 | 两系统交替运行 100% / 50% 配额，各 5 轮并读回节流数据 |
| M08 | 实际部署并调用 AgentOS | 16 次工作流及对应直接调用，检查结果、资源组与 SQLite 记录 |
| M09 | 检查共同的快照基础 | 综合基准中 25 个正式快照样本均保留旧内容且只读 |

本轮数据与前述源码、函数、恢复夹具实验分别编号。正式基准共有 19 组、95 个轮次；同一轮产生多个指标，指标行数不作为实验数量。逐次样本、环境读回、首次失败与修复记录均保留。
'''
insert_before('## 参考来源',new_index)

assert text.count('### 5.6 同条件实测')==1
assert all(f'M0{i}' in text for i in range(1,10))
assert not re.search(r'(?<![A-Za-z])[A-Za-z]:[\\/]|host-user|\bwt@|127\.0\.0\.1:22|arch-lab-ed25519',text)

detail=['# 同条件跨系统实验结果','',
        '2026-12-04。正式基准 19 组，每组 1 次预热和 5 次正式采样；共 95 个正式轮次。另执行 16 次 Agno 工作流及其对应直接调用。',
        '', '## 1 为什么这样比较','',
        '本轮回答两个问题：不同系统在相同负载下表现如何；Omarchy 的某项设置是否改变了结果。前者使用同一虚拟硬件和同一运行时，后者使用同内核开关对照。实际运行内核为 Omarchy 7.2.15-1-omarchy 和 Arch 7.2.11-arch1-1。',
        '', '基准运行时共 1,886 个文件、145,440,401 字节，两系统清单 SHA256 一致。每轮只运行一台虚拟机，6 vCPU、6144 MiB RAM、768 MiB 基准内存上限；CPU 0—1 留给背景服务，CPU 2—5 用于基准。',
        '', '起测宿主 CPU 负载范围 7.99%—15.79%；所有组均通过 ≤20% 与至少 1 GiB 可用内存的门槛。执行中宿主最小可用内存为 1,886 MiB，出现在 Arch 第一组；完整资源时序保留。客体设置、脚本哈希、分组恢复情况随每组结果保存。',
        '', '## 2 综合基准：目的、工作量与结果','',
        '| 指标与单位 | 相同工作量／目的 | Omarchy，中位数〔范围〕 | Arch，中位数〔范围〕 | Arch + Agno，中位数〔范围〕 |',
        '| --- | --- | ---: | ---: | ---: |']
labels={
 'cpu_mib_s':('单进程 SHA256，MiB/s','处理 512 MiB；计算吞吐'),
 'parallel_mib_s':('四进程 SHA256，MiB/s','合计 2048 MiB；并行吞吐'),
 'first_touch_ms':('首次访问，ms','逐页触碰 64 MiB；分配与首次映射'),
 'memory_copy_mib_s':('内存复制，MiB/s','64 MiB × 16；已映射内存复制'),
 'fork_wait_us':('fork / wait，μs','每轮 64 次；进程生命周期'),
 'thread_128_ms':('128 次线程启动回收，ms','每轮 128 次；线程生命周期'),
 'pipe_roundtrip_us':('管道往返，μs','每轮 4000 次；进程通信'),
 'wake_median_ms':('每轮唤醒 P50，ms','2 ms 睡眠 + 4 个同核竞争者'),
 'wake_p95_ms':('每轮唤醒 P95，ms','观察较慢的唤醒'),
 'wake_p99_ms':('每轮唤醒 P99，ms','观察尾部唤醒；每轮独立计算'),
 'wake_samples':('完成唤醒次数','每轮最多 400 次，达到 15 秒时结束采样'),
 'file_write_fsync_ms':('写入并同步，ms','8 MiB 相同随机数据；持久写入'),
 'file_direct_read_ms':('直接读取，ms','8 MiB；绕过客体页缓存，宿主缓存保留'),
 'metadata_64_fsync_ms':('创建并同步文件，ms','64 个 4 KiB 文件；元数据与持久性'),
 'snapshot_ms':('只读快照，ms','4 MiB 内容；创建后修改原子卷并验哈希'),
}
for key,(label,purpose) in labels.items():
    cells=[]
    for c in ['omarchy','arch','arch-agno']:
        s=data['full'][c]['combined'][key]
        cells.append(f"{s['median']:,.2f}〔{s['min']:,.2f}—{s['max']:,.2f}〕")
    detail.append('| '+label+' | '+purpose+' | '+' | '.join(cells)+' |')
detail+=['','Omarchy 与 Arch 各 10 个正式样本；Arch + Agno 为 5 个。综合表是系统组合观测。服务常驻一组改变了进程与缓存状态，应用层收益用第 6 节相同函数对照说明。快照耗时跨度较大，采用的功能结论是全部 25 个正式样本保持原哈希与只读属性。',
 '', '## 3 BORE：把交互延迟与纯计算分开','',
 f'目的：检验 Omarchy 调度选择是否改善同核竞争下的短任务响应。做法：相同内核、相同脚本，顺序为关 A、开 B、关 C、开 D；每组预热后测 5 轮。合并后关闭 P99 中位数 {off:.2f} ms，开启 {on:.2f} ms，下降 {reduction:.2f}%。',
 '', '| 状态 | 五次正式 P99，ms | 中位数，ms |','| --- | --- | ---: |']
for state,block in [('off','omarchy-bore-off-a'),('on','omarchy-bore-on-b'),('off','omarchy-bore-off-c'),('on','omarchy-bore-on-d')]:
    s=data['bore'][state]['blocks'][block]['p99_ms']
    detail.append('| '+block.rsplit('-',2)[-2]+' '+block[-1].upper()+' | '+'、'.join(f'{v:.2f}' for v in s['values'])+f" | {s['median']:.2f} |")
detail+=['','关闭时 4 轮到达观察上限，完成 307—361 次唤醒；其余 6 轮和开启的 10 轮全部完成 400 次。上限触发样本保留，未补成 400 次，也未从统计中删除。P99 的统计单位是每轮，不能将所有唤醒当作独立重复实验。',
 '', '纯计算控制：关闭与开启的吞吐分别为 828.46 和 838.11 MiB/s，差约 1.2%；两组范围重叠。结论聚焦尾部响应，不用该结果推导通用计算性能提升。',
 '', '## 4 内存和文件策略','',
 '目的：观察具体默认策略在相同数据上的效果。压缩、换页、配额、I/O 调度按同样顺序执行。两系统策略盘的初始已用字节为 1,212,817,408，可用字节为 512,712,704；结束后可用字节均为 405,757,952。',
 '', '| 项目 | Omarchy | Arch | 结果含义 |','| --- | ---: | ---: | --- |']
for title,mode,key,factor,meaning in [
 ('换入 128 MiB，ms','pageout','page_in_s',1000,'均实际换出 128 MiB；本轮 Arch 换入更快'),
 ('换入主要缺页次数','pageout','major_faults',1,'交换后端与换入行为不同'),
 ('zstd:1 写入同步，ms','compression','1/write_fsync_s',1000,'4 MiB 固定合成文本'),
 ('zstd:3 写入同步，ms','compression','3/write_fsync_s',1000,'同一数据、交替等级顺序'),
 ('zstd:1 读取，ms','compression','1/read_after_file_cache_hint_s',1000,'仅对该文件发出客体缓存释放建议'),
 ('zstd:3 读取，ms','compression','3/read_after_file_cache_hint_s',1000,'读取并校验哈希'),
 ('CPU 配额 100%，秒','quota','100/wall_s',1,'固定 512 MiB 计算任务'),
 ('CPU 配额 50%，秒','quota','50/wall_s',1,'两系统均有节流记录，耗时增加'),
 ('mq-deadline 写入，ms','ioscheduler','mq-deadline/write_fsync_s',1000,'相同独立盘、8 MiB 数据'),
 ('Kyber 写入，ms','ioscheduler','kyber/write_fsync_s',1000,'交替顺序，对照后恢复原值'),
 ('mq-deadline 直接读，ms','ioscheduler','mq-deadline/direct_read_s',1000,'串行提交，客体 O_DIRECT'),
 ('Kyber 直接读，ms','ioscheduler','kyber/direct_read_s',1000,'每轮校验数据哈希'),
 ('mq-deadline 小文件，ms','ioscheduler','mq-deadline/metadata_create_fsync_s',1000,'64 个文件逐个同步'),
 ('Kyber 小文件，ms','ioscheduler','kyber/metadata_create_fsync_s',1000,'两系统本轮均慢于 mq-deadline'),
]:
    detail.append(f'| {title} | {policy("omarchy",mode,key)*factor:.3f} | {policy("arch",mode,key)*factor:.3f} | {meaning} |')
detail+=['','换页数据由固定伪随机 32 KiB 内容重复组成，单页可压缩性低。Omarchy 的 zram 对应 128 MiB 数据的存储量接近原始量；它在本轮没有得到读回时间优势。此测试主动换出隔离映射，不制造全机内存耗尽。CPU 节流统计来自整个临时执行单元，包括启动阶段，不把累计计数解释为仅计算循环的消耗。',
 '', '## 5 压缩空间核验：普通文件统计需要补充真实区段','',
 '初始测量使用 st_blocks × 512，全部显示 4 MiB。这与压缩属性本身不能组成空间结论。补充检查实际文件区段：两系统共 24 个文件（含预热）都含 32 个 Zstandard 压缩区段；每个数据区段 8 KiB，对应 128 KiB 逻辑内容。',
 '', '```text\n4 MiB 逻辑内容 = 32 × 128 KiB\n实际编码区段  = 32 ×   8 KiB = 256 KiB\n数据区段减少  = 1 − 256 / 4096 = 93.75%\n```',
 '', 'zstd:1 与 zstd:3 的数据区段占用相同。该数字不含元数据；原始 st_blocks 字段仍保留，新增区段统计另表保存。',
 '', '## 6 真实 Agno 服务与直接函数','',
 '目的：检验实际部署的增量以及代价。服务为 Agno AgentOS 3.1.12，固定提交 9195f9e2a293c1997bf186f45fcdc3ff47520bf2，采用 SQLite 工作流。直接与服务端均使用 Python 3.14.9、CPU 0、512 MiB 上限、禁用交换、TasksMax 128。每类任务预热一次后测三次，顺序为直接调用后再调用工作流。',
 '', '| 任务 | 直接调用，ms | HTTP 端到端，ms | 服务内函数，ms | 每对调用额外耗时中位数，ms |',
 '| --- | ---: | ---: | ---: | ---: |']
for kind,title in [('cpu','250,000 次哈希'),('memory','16 MiB 写入校验'),('file','1 MiB 写入同步校验'),('inspect','资源控制状态读取')]:
    x=data['agentos'][kind]
    detail.append('| '+title+' | '+' | '.join(f"{x[k]['median']:.3f}" for k in ['direct_ms','http_ms','executor_ms','paired_extra_ms'])+' |')
detail+=['','16 次工作流状态均为 COMPLETED，结果与直接执行相符，数据库包含 16 条会话和 16 条运行记录，quick_check 为 ok。第二次服务实例在整个系统基准前后保持同一进程，内存约 144 MiB，随后通过实验完成信号正常退出。',
 '', '网络只允许本机回环，服务只监听本机，遥测与追踪关闭；测试未调用外部模型。资源状态读取显示两条路径均有相同内存和任务数上限。服务的实际新增能力是接口、工作流状态和持久记录；结果中保留了这些能力的端到端开销。',
 '', '## 7 结论与口头说明','',
 f'可以这样汇报：“我把虚拟硬件、解释器、负载和采样方式统一后，在 Omarchy、Arch 和真实 Agno 服务上运行了相同基准。最明确的 Omarchy 优化是 BORE：同一内核反复开关后，短任务 P99 中位数下降约 {reduction:.1f}%。其他指标各有取舍。实际 AgentOS 部署增加了工作流接口和持久记录，同时增加服务资源与调用开销。”',
 '', '源码对照、功能验证与性能结果分别保留。先前 Linux 7.3.6 的补丁研究继续用于解释代码路径；这轮 Linux 7.2.x 的运行结果用于描述被测实例。']

troubleshooting='''# 本轮实验问题、修复与复测

本记录关注会改变实验结论的问题，所有首轮记录与原始输入保留。

| 问题 | 实际证据与原因 | 修复方式 | 复测效果 |
| --- | --- | --- | --- |
| 共享目录解释器在完整执行单元失败 | 独立环境检查能运行，完整 Omarchy 执行单元失败；具体底层机制未定位 | 将同一运行时复制到两个客体的独立新目录，逐文件核验 | 两边 1,886 个文件与清单哈希一致，正式基准通过 |
| 虚拟 CPU 空闲统计不完整 | 虚拟机部分空闲 tick 未形成完整墙钟覆盖 | 按墙钟与时钟频率计算忙碌比例，另保留统计覆盖率 | CPU 2—5 的起测门槛可核验，原始计数保留 |
| 调度延迟比预期大 | 初始版本包含停止事件锁；去除锁后大延迟仍存在 | 改用共享字节停止标记，重新完成全部正式组 | 开关对照仍得到尾部差异；未将锁写成已经证实的根因 |
| 换页符号未导出 | 固定 Python 构建未暴露 MADV_COLD / MADV_PAGEOUT 常量 | 对照客体 Linux UAPI，使用 20 / 21 的 ABI 值 | 两系统每轮均确认实际换出 128 MiB，读回校验通过 |
| 新盘识别超时 | 同一虚拟端口换盘后，内核先报告序列号变化，再重新识别设备；blkid 在设备就绪前超时 | 先只读确认已挂接且未挂载，再继续 UUID 校验与挂载；补充有界只读探测重试 | 两系统策略盘起始与结束空间一致；未重复克隆或覆盖原盘 |
| AgentOS 健康等待太短 | 原 30 秒窗口结束时进程仍在导入；日志随后报告数据库与接口就绪 | 分开检查进程存活与接口就绪，新实例增加健康等待窗口 | 实际工作流全部完成，服务在系统基准前后保持同一进程 |
| 工作流请求字段需按实际接口核对 | 实际 OpenAPI 的表单字段为 message | 首次任务提交前修正客户端，使用表单编码 | 16 次任务提交全部完成；没有把架构示例中的模型名当作实际模型配置 |
| 压缩文件的 st_blocks 读数误导 | 逻辑内容和 st_blocks 都是 4 MiB，实际区段已为 Zstandard 压缩 | 两系统使用相同只读区段核验，累计实际编码字节 | 24 个含预热文件均为 256 KiB 数据区段；正式文本采用真实区段统计 |

## 恢复检查

正式测试均恢复 CPU 分组；BORE 恢复为 1；两系统测试盘分别恢复 Kyber 与 mq-deadline。AgentOS 实验服务正常退出，监听端口释放。最后通过保存运行状态结束实验占用，原 Omarchy 仍保持原保存状态。

未执行文件删除、磁盘格式化、内核升级、关机或重启。已使用的测试盘、快照、失败输出和新夹具均保留。
'''

mapping=['# Matched experiment evidence map','',
         '此文件供内部追溯，正式报告正文只使用实验编号。所有链接指向保存的原件。','',
         '## Analysis','',
         '- [Validated numerical summary](matched-results-v1.json)',
         '- [Individual measured metrics](matched-samples-v1.csv)',
         '- [Compressed extent measurements](compressed-extents-v1.csv)',
         '- [Experiment narrative](matched-system-experiments.md)',
         '- [Troubleshooting](matched-troubleshooting.md)','',
         '## Raw benchmark blocks','']
for e in data['audit']:
    mapping.append(f"- [{e['label']}](../evidence/{e['label']}.json) — SHA256 `{e['source_sha256']}`")
mapping+=['','## Application and verification','']
for name in ['arch-agno-tasks-01','arch-agno-start-02','arch-agno-completion-audit','arch-compressed-extents-audit','omarchy-compressed-extents-audit','arch-native-runtime-01','omarchy-native-runtime-01','arch-final-state-audit','omarchy-final-state-audit','arch-policy-hotplug-inspect','arch-policy-volume-mounted']:
    assert (LAB/'evidence'/(name+'.json')).is_file()
    mapping.append(f'- [{name}](../evidence/{name}.json)')
mapping+=['','## Script entry points','']
for name in ['run-benchmark.py','analyze-matched-results.py','audit-compressed-extents.py','publish-matched-results.py','save-and-resume-lab.py']:
    mapping.append(f'- [{name}](../scripts/{name})')

outputs={REPORT/'drafts/system-report-content-v3.md':text,
         LAB/'analysis/matched-system-experiments.md':'\n'.join(detail)+'\n',
         LAB/'analysis/matched-troubleshooting.md':troubleshooting,
         LAB/'analysis/matched-evidence-map.md':'\n'.join(mapping)+'\n'}
extent_file=LAB/'analysis/compressed-extents-v1.csv'
validation=REPORT/'validation/content-v3-matched-experiments.json'
assert all(not p.exists() for p in [*outputs,extent_file,validation])
assert source.read_bytes()==original_bytes
for path,content in outputs.items():
    with path.open('x',encoding='utf8',newline='') as target:target.write(content)
    assert path.read_text(encoding='utf8')==content
with extent_file.open('x',encoding='utf8',newline='') as target:
    writer=csv.DictWriter(target,fieldnames=list(extent_rows[0]));writer.writeheader();writer.writerows(extent_rows)
with extent_file.open(encoding='utf8',newline='') as target:assert len(list(csv.DictReader(target)))==24
assert source.read_bytes()==original_bytes
record={'source_sha256':hashlib.sha256(original_bytes).hexdigest(),'source_unchanged':True,
        'validated_benchmark_blocks':len(data['audit']),'measured_rounds':95,'workflow_runs':16,
        'compressed_files_including_warmups':24,'formal_report_private_path_scan':'passed',
        'outputs':{str(p.relative_to(WORKSPACE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*outputs,extent_file]}}
with validation.open('x',encoding='utf8') as target:json.dump(record,target,ensure_ascii=False,indent=2)
assert json.loads(validation.read_text(encoding='utf8'))==record
print(json.dumps({'new_report':str((REPORT/'drafts/system-report-content-v3.md').relative_to(WORKSPACE)),
                  'source_preserved':True,'new_documents':len(outputs),'compressed_files':24,
                  'bore_reduction_percent':reduction,'validation_readback':True},ensure_ascii=False,indent=2))
