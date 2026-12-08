from pathlib import Path
import hashlib, json, re, difflib
B=Path('<workspace>/deliverables/2026-12-06/system-experiment-design')
names=['README.md','experiment-plan.md','community-grounded-plan.md']
original={n:(B/n).read_bytes() for n in names}
texts={n:d.decode('utf-8') for n,d in original.items()}

def change(n,a,b):
    assert texts[n].count(a)==1,(n,a[:70],texts[n].count(a))
    texts[n]=texts[n].replace(a,b)

def section(n,start,end,replacement):
    t=texts[n];assert t.count(start)==1 and t.count(end)==1
    i=t.index(start);j=t.index(end,i)
    texts[n]=t[:i]+replacement+'\n\n'+t[j:]

n='experiment-plan.md'
change(n,'本轮内核补丁实验要单独建立匹配的实验镜像和版本记录；配置实验可以在原有测试条件上追加。','目前没有已核实可用于SX05—SX07的匹配内核A/B环境。当前阶段完成源码控制流核对、可提取原函数的隔离输入验证和运行观测点设计；实际内核路径命中与性能测量另需符合安全规则的匹配环境。配置实验固定现有内核和运行条件。')
change(n,'- 内核和文件系统性能实验：在专用实验环境中运行。新镜像从已有匹配测试镜像的副本准备，保留原件；当前工作虚拟机、内核、磁盘结构、启动项和系统服务不作变更。','- SX05—SX07及Xe运行实验：先核实匹配环境是否存在，再决定运行安排。环境清单须包含基线提交、补丁及依赖、构建配置、工具链、镜像身份、实际内核、设备和可用观测点；构建差异仅保留研究变量及其必要依赖。新建实验副本也须遵守AGENTS.md中关于内核、启动项、重启和磁盘结构的限制。现稿不安排这些系统修改。')
section(n,'## 3 SX01：','## 4 SX02：', '''## 3 SX01：CPU策略统一实验协议（G1共用）

**研究对象。** Omarchy模型组采用CPUWeight=20，模型服务采用Nice=10。CPUWeight是同级进程组的相对CPU权重；Nice影响普通调度任务的权重。本节统一规定夹具、参数、校准和样本，G1仅补充社区问题及后续BORE因素。

### A 当前内核上的配置矩阵

| 条件 | 后台组CPUWeight | 后台Nice |
| --- | ---: | ---: |
| P0 | 100 | 0 |
| P1 | 20 | 0 |
| P2 | 100 | 10 |
| P3 | 20 | 10 |

前台权重固定100、Nice固定0；前后台为同一父组的直接子组，共用两个已验收的客体CPU。后台使用4个固定计算进程，持续计算和忙500 ms/休息500 ms分别成组；另设无后台对照。实际组树、祖先限制、线程数和有效参数全部读回。500/500 ms是沿用本地夹具的场景参数。

### B 共用负载与计时验收

```text
固定内核、相同两个CPU
  ├─ 短服务：按同一份请求时间表执行固定计算
  └─ 后台组：P0 / P1 / P2 / P3

计划到达 ── 实际开始 ── 完成
        排队等待     执行时间
```

统一以50 ms请求间隔作为初始值，与既有周期夹具衔接；100 ms仅作敏感性扩展，不与主条件混合。先在无后台条件校准每请求计算量，要求固定时间表内至少99%的请求完成，且记录执行时间相对间隔的余量。所有条件共用同一工作量和请求表。预试验若发现设计负载本身持续过载，先调整工作量、重新验收，然后冻结参数；不按A/B结果分别调整。

先逐CPU核对固定工作量、CPU记账和schedstat，再检查忙等待与阻塞计时器唤醒。读回时钟源并保留异常记录。计时异常未解决的条件只产出诊断记录，不进入正式延迟比较；不以改变全局时钟或系统配置的方式绕过。

请求按绝对单调时间计划到达；上一请求延迟不改变后续计划时刻。队列上限和最大等待时间在试跑前写入参数文件，完成、超时、拒绝分别计数，防止只统计成功请求而掩盖停顿。

### C 先短验证，再确定正式规模

1. **已有结果复用。** 先读CS01持续份额及原策略矩阵的逐轮条件；符合本研究问题的已有结果直接引用，旧样本保留原负载、时长和环境标签，不与新条件混池。
2. **短验证。** 四个配置×两个后台形态×两轮×30秒，共8分钟计时负载，空载、预热和采集另计。该阶段检查输入一致、参数实际生效、计时正常、队列与退出行为；不据此挑选有利条件。
3. **正式规模。** 根据试跑的每轮样本量、延迟波动和时间预算，预先登记每轮时长、重复数、窗口分配及希望达到的估计精度，再开始正式测量。以每轮60秒、每条件6轮分布在两个窗口作为预算起点；两个后台形态计48分钟，预热与空载另计。若试跑表明需要更长时长或更多重复，先更新登记，所有对照条件一致执行。
4. **正式比较。** 每窗口交错安排四条件，第二窗口反向或平衡顺序；每轮是一个重复样本。报告逐轮值、配对差值与按整轮重采样的区间，结果波动较大时如实给出区间，不因显著与否事后追加到满意为止。

主要指标为计划到达至完成的P95、超过约定50 ms期限的请求比例；同时列出超时、拒绝、CPU时间和后台工作单元/秒。P99作为附加分布信息，随请求样本数呈现。服务完成率与后台吞吐必须一起分析。正式阶段保留空载和目标路径未触发条件。

### D 有条件的调度因素与实际模型扩展

G1的BORE×CPUWeight矩阵安排在计时验收通过、匹配环境明确之后，Nice固定0。它使用本节同一夹具与冻结负载，独立保存构建及开关状态，不与当前配置矩阵混算。

已有小模型可用于一组代表负载补充；模型、输入、线程数、缓存状态和并发固定。它回答实际模型任务的策略表现，使用独立结果表。

源码：[模型组](../../2026-12-04/system-comparison/sources/omarchy/etc/systemd/user/app-models.slice)、[服务配置](../../2026-12-04/system-comparison/sources/omarchy/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)。已有实验E10、CS01；社区依据见[G1](community-grounded-plan.md#2-g1后台竞争是否拖慢系统服务)。''')
change(n,'2. 内存软阈值对照：执行者使用64 MiB固定工作集，比较48 MiB软阈值与无软阈值，保持256 MiB硬边界。只有试跑确认可正常退出且不触发外部压力处理时，才运行正式轮次。','''2. 内存软阈值对照：执行者使用64 MiB固定工作集，比较48 MiB软阈值与无软阈值，保持256 MiB硬边界。这是验证资源归属和压力传递的合成诊断负载；48 MiB不是Omarchy模型服务的默认优化参数。

**进入压力正式轮次的判据。** 试跑先确认实际执行者及其cgroup，读回memory.high、memory.max和祖先设置；在固定采样窗口前后读取memory.current、memory.events.local及memory.pressure的some/full累计total。检查high计数增量和PSI累计停顿增量，结合时间线确认发生在测试执行组；祖先聚合计数另记。高阈值事件、实际停顿和任务延迟分别记录，不用单次PSI平均值替代。

预试验需能观察到目标组的high事件及可测停顿，工作集校验通过、夹具正常退出、无新增OOM事件、无宿主低内存通知。没有触发时保存资源归属和“未触发”记录；在既定内存预算内调整并重新试跑，正式测量前冻结所有条件的输入。正式轮次若没有触发也照实保留，不按结果剔除。无软阈值对照允许零事件或零停顿，作为机制未触发对照。

**两类结论分别写。** 人为软阈值实验说明Linux资源控制如何覆盖执行者；Omarchy收益由其实际模型分组、CPUWeight和Nice等策略的对照结果说明。''')
change(n,'6. 可选工具更新失败与启动核验失败分别注入：记录之后哪些阶段被调用、最终退出码，以及是否调用“提示重启”的测试替身。','6. 可选工具更新失败与启动核验失败优先引用E11已有结果；仅在新增重试流程涉及这些阶段时追加连续两次运行用例。')
change(n,'**分析。** 指出恢复成功依赖哪些状态，以及迁移自身如何处理重复执行。','**分析。** 指出迁移执行后配置与完成标记一致所需的状态，以及迁移自身如何处理重复执行。')
change(n,'源码：[迁移脚本]', '**已有快照失败证据。** [E11](../../2026-12-04/system-comparison/analysis/supplementary-experiments.md#e11更新失败后继续到哪一步)已覆盖普通快照失败1后告警继续、返回127后继续，以及启动核验失败后不进入重启提示。G3直接引用这组记录，并把“创建成功”“策略保留”“启动配置对应”“实际启动恢复”分开记录。\n\n源码：[迁移脚本]')
change(n,'这组结果写入正确性部分，性能另由SX06测量。','这组结果写入正确性部分。SX06研究独立的交换写缺页补丁；申请分类和请求交接的性能收益需要另设能触发8205—8207对应路径的匹配内核实验。')
for heading in ['## 7 SX05：Btrfs压缩读取的复制量、正确性与CPU开销','## 8 SX06：并发写入换出页时，LRU入队修正的效果','## 9 SX07：负载加入、退出和改权重时，调度状态是否及时变化']:
    change(n,heading,heading+'\n\n**当前安排。** 先做源码控制流与可提取原函数的隔离验证，列出实际内核运行所需的触发条件和观测点。以下性能部分是具备匹配环境后的测试设计；当前没有已核实可执行的补丁前后内核组合，不预排性能交付结果。真实路径命中须由相应内核的运行证据确认。')
section(n,'### 执行批次','### 重复与比较','''### 执行批次

1. SX03迁移重试、SX04内存分类与请求交接，先审阅原函数和隔离夹具；复用E11已完成分支记录。G3先核对配置变换，原始Snapper选择器齐备后做保留名单；G2-B须先补齐匹配版本的systemd决策代码。
2. G2-A/SX02轻量进程树与资源归属；压力部分通过本节试跑判据后再进入正式测量。
3. SX01/G1共用CPU协议，先当前内核的CPUWeight×Nice短验证，再按登记规模执行正式测试。
4. SX05—SX07、BORE因素和Xe性能保留完整研究方向；实际运行以匹配环境清单和安全规则为前提。当前产出源码、函数及观测设计，不操作内核、引导或重启。''')
change(n,'性能测试先做1次独立试跑校准，冻结工作量后每条件预热1轮、正式至少5轮；A/B顺序交错，跨两个时间窗口复测。每轮是一个样本，保存每轮分布与配对差值。需要正式报告P99的条件，每轮至少积累足够请求并给出样本数；SX01建议至少1,000次。重现性不佳时增加轮次并检查干扰，不仅挑选最好结果。','CPU轮次统一按SX01协议，G1不另设间隔和重复数。其他性能项目先以试跑估计波动和开销，再登记时长、轮次、顺序及目标精度；登记后开始正式测试。每轮是一个样本，保留逐轮分布、配对差值及干扰指标。方法发生变化时另立批次，旧样本保留。')

n='community-grounded-plan.md'
section(n,'### 对照矩阵','## 3 G2：', '''### 共用CPU协议与两阶段矩阵

G1与SX01使用同一份[CPU统一协议](experiment-plan.md#3-sx01cpu策略统一实验协议g1共用)。夹具、请求表、校准、采样、计时验收、短验证和正式规模只在SX01维护。

- **当前配置阶段：** 固定现有内核，比较CPUWeight为100/20、Nice为0/10的四个条件，先复用已完成CS01持续份额数据。
- **有条件的BORE阶段：** 对匹配环境分别比较BORE开/关×CPUWeight100/20，Nice固定0；完整记录基线、构建差异、BORE实现及实际状态。当前没有已核实的匹配运行组合，不预排其性能轮次。

BORE阶段使用相同夹具和已经冻结的负载；环境变化需要重新校准时另立批次。现有内核、启动项和全局调度开关保持原样。

### 工作负载、规模与结论

社区持续/突发竞争场景映射到无界面的短服务与后台计算。统一初始请求间隔50 ms；100 ms仅作敏感性扩展，参数来源与校准过程记录在SX01。

原稿两主负载的80轮×120秒合计160分钟纯测量时间，现改为先做8分钟计时负载的配置短验证，再依据预试验波动登记正式规模。正式样本的分析单位是整轮，空载、预热和校准样本单列。

主要观察短任务P95、超过约定期限的请求比例、完成/拒绝/超时数、前后台CPU时间和后台吞吐。无后台条件检验基础开销；不同后台形态分别分析。计时验收、阶段次序和规模统一执行SX01，不重复建立一套G1矩阵。

结果分别说明组权重、Nice、BORE及其组合的效果；没有收益或存在代价的条件也保留。''')
change(n,'新增实验先验收时钟，再比较同一内核中的BORE与组权重，并把短服务完成率和后台吞吐一起报告。','新增实验先验收时钟，在当前内核比较CPUWeight×Nice；BORE×CPUWeight另由符合条件的匹配环境验证。两阶段都把短服务完成率和后台吞吐一起报告。')
change(n,'## 4 G3：升级后还剩哪些可用恢复点','## 4 G3：升级策略会保留哪些恢复点')
change(n,'### 结果输出\n\n每例独立给出：配置差异、拟清理与保留ID、升级前恢复点是否入选、root/home管理列表变化、动作来源（数量清理或时间线迁移）。清理时间只在模拟时间线上推进，不等待真实定时任务。','''### 创建、保留、启动配置与实际恢复分别记录

| 层次 | 使用的证据 | 本方案的安排 |
| --- | --- | --- |
| 快照创建失败后流程如何继续 | E11原始脚本故障注入记录 | 直接引用：返回1告警继续，返回127继续；不重复同用例 |
| 给定快照清单中哪些ID保留 | G3选择器与迁移判定输出 | 本轮新增，结果命名为“拟保留/拟清理名单” |
| 启动配置是否对应目标 | 启动项、目标子卷、内核/initramfs路径及文件的只读核对 | 条件具备时单独记录“存在性与对应关系”；不调用生成、同步或修复命令 |
| 实际能否启动、恢复预定工作状态 | 真实启动、挂载及恢复后任务校验 | 另需符合安全规则的运行环境；当前不执行重启或恢复 |

来源：[E11与E12记录](../../2026-12-04/system-comparison/analysis/supplementary-experiments.md)。快照创建失败时，“本次没有新建恢复点”作为流程状态进入报告，不能在清理清单里补造一个ID。

### 结果输出

每例独立给出：配置差异、拟清理与保留ID、升级前恢复点是否入选、root/home管理列表变化、动作来源（数量清理或时间线迁移）。结果只说明该输入下的策略保留名单。清理时间只在模拟时间线上推进，不等待真实定时任务。''')
change(n,'1. **先做G3和G2-B的源码与夹具准备。** 本地已具备Omarchy入口与模板；Snapper原始选择器和匹配systemd决策源码需要补齐固定版本，保存提交、构建条件及哈希。依赖未齐时只交付源码/配置对照，不把自写模型输出计入原程序实测。','1. **先做SX03/SX04隔离代码测试及G3配置核对。** G3的Snapper原始选择器和G2-B的匹配systemd决策源码先补齐固定版本，保存提交、构建条件、适配差异及哈希；齐备后进入原逻辑重放。E11直接复用。')
change(n,'3. **G1先处理计时验收和匹配环境。** 两窗口、同内核、固定负载、相同资源组树。原有样本满足同一条件的先复用，新增条件单列。','3. **G1/SX01先做当前内核CPU策略验证。** 计时通过后按统一协议执行CPUWeight×Nice；BORE及SX05—SX07运行另以匹配环境为前提。各条件保留版本与原始样本，遵守预登记规模。')

n='README.md'
change(n,'两份方案互相补充。G1与SX01、SX07相关，G2与SX02相关，G3扩展SX03；执行时合并共同的环境准备和已有样本，保留不同问题各自的对照。','两份方案互相补充。G1和SX01共用CPU协议，先CPUWeight×Nice、后有条件的BORE因素；SX07研究调度配套补丁。G2与SX02关联资源归属，G3扩展SX03并复用E11。轮次和输入只在对应统一协议维护，避免重复矩阵。')
section(n,'## 按条件分阶段，不按研究价值删方向','本次只修订实验规划', '''## 按条件分阶段，不按研究价值删方向

1. **隔离代码与流程：** SX03迁移重试、SX04内存分类及请求交接；G3先做配置核对。E11快照失败后继续更新的已有结果直接复用。
2. **依赖齐备后的逻辑重放：** G3使用固定版本Snapper原始选择器，G2-B使用匹配systemd决策函数。先验证适配层和原源码对应，再运行输入清单。
3. **既有环境的轻量检查与策略测试：** G2-A/SX02进程树；压力试跑须读回执行组并确认high事件和PSI累计停顿。CPU统一先做短验证，再按预登记规模测CPUWeight×Nice。
4. **匹配内核或设备的条件实验：** SX05—SX07、BORE因素及Xe性能。当前未核实可运行的匹配内核组合；先完成源码控制流、可提取函数验证及运行观测点设计。实际内核路径与性能证据在合规匹配环境具备后取得。

环境准备须遵守AGENTS.md，新增副本也不自动获得修改内核、引导、磁盘结构或重启的授权。各方向继续保留，当前方案不预排内核性能结果。

## 结果归属与命名

- SX04的申请分类/请求交接与SX06的交换写缺页属于不同补丁，各自建立证据。
- SX02的48 MiB软阈值是合成诊断条件，用于检查执行者归属和压力传递；Omarchy策略收益按其实际配置做对照。
- G3报告“拟保留/拟清理名单”；启动配置的只读核验报告存在性和对应关系，实际恢复单列运行验证。
- CPU以SX01为唯一负载协议：初始50 ms间隔，100 ms为敏感性扩展。先8分钟计时负载的短验证，再根据试跑登记正式时长与轮次；不根据结果方向选择样本。
''')

# Validate all proposed contents and local links before changes.
for name,t in texts.items():
    assert t!=original[name].decode('utf-8')
    assert '灵矶' not in t
    for link in re.findall(r'\]\(([^)]+)\)',t):
        if link.startswith(('https://','http://')):continue
        assert (B/link.split('#')[0]).exists(),(name,link)
assert '性能另由SX06测量' not in texts['experiment-plan.md']
assert '升级后还剩哪些可用恢复点' not in texts['community-grounded-plan.md']
backup=B/'backups/execution-review-01';backup.mkdir(parents=True,exist_ok=False)
validation=B/'validation';validation.mkdir(exist_ok=True)
for name in names:
    assert (B/name).read_bytes()==original[name]
    with (backup/name).open('xb') as f:f.write(original[name])
    assert (backup/name).read_bytes()==original[name]
manifest=[];diff=[]
for name in names:
    before=original[name];after=texts[name].encode('utf-8')
    assert (B/name).read_bytes()==before
    with (B/name).open('wb') as f:f.write(after)
    assert (B/name).read_bytes()==after
    manifest.append({'path':name,'backup':(backup/name).relative_to(B).as_posix(),'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(after).hexdigest()})
    diff.extend(difflib.unified_diff(before.decode('utf-8').splitlines(True),texts[name].splitlines(True),fromfile='before/'+name,tofile='after/'+name))
with (validation/'execution-review-01.json').open('x',encoding='utf-8') as f:json.dump({'files':manifest,'local_links_verified':True,'scope':'documentation only; no VM or workload operations'},f,ensure_ascii=False,indent=2)
with (validation/'execution-review-01.diff').open('x',encoding='utf-8') as f:f.write(''.join(diff))
print(json.dumps({'changed_files':names,'backups_verified':True,'local_links_verified':True},ensure_ascii=False))