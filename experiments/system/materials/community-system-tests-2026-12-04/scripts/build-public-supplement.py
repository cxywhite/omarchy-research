"""Create four privacy-safe content documents from validated final measurements."""
import hashlib, json, pathlib, statistics
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT.parents[1]/'deliverables/2026-12-04/community-system-results'
assert not OUT.exists()
def load(p): return json.loads((ROOT/'analysis'/p).read_text(encoding='utf-8'))
def read(p): return (ROOT/p).read_text(encoding='utf-8')
def table(key):
    value=read('analysis/final-result-tables-01/'+key+'.md')
    if key=='mechanism':
        value='\n'.join('| '+' | '.join(cell.strip() for cell in line.split('|')[1:6])+' |' for line in value.splitlines())+'\n'
    return value
community=load('paired-community-final-01/summary.json')
raw=load('paired-community-final-01/rounds.json')
models=load('paired-model-final-01/summary.json')
model_rounds=load('paired-model-final-01/rounds.json')
shares=load('paired-throughput-final-01/summary.json')
share_rounds=load('paired-throughput-final-01/rounds.json')
effects=load('paired-effects-final-01/shares.json')
assert json.loads(read('validation/supporting-evidence-final-01.json'))['passed']
assert all(r['effects']['foreground_share_change_points']['positive']==3 for r in effects)
N={'omarchy4g':'Omarchy','arch4g':'Arch'}
def share(m,w): return next(r for r in shares if r['machine']==m and r['weight']==w)
def model(m,t,w=100): return next(r for r in models if r['machine']==m and r['threads']==t and r['weight']==w)
def med(row,key): return row[key]['median']
share_sentences=[]
for m in N:
    b,n=share(m,100),share(m,20)
    share_sentences.append(f"{N[m]} 前台 CPU 份额中位数从 {med(b,'fg_cpu_share_percent'):.2f}% 升至 {med(n,'fg_cpu_share_percent'):.2f}%；前台每秒工作量从 {med(b,'fg_blocks_s'):.0f} 增至 {med(n,'fg_blocks_s'):.0f} 个工作块，后台从 {med(b,'bg_blocks_s'):.0f} 降至 {med(n,'bg_blocks_s'):.0f} 个工作块。")
model_lines=['| 系统 | 1 线程生成速度 | 2 线程生成速度 | 4 线程生成速度 |','| --- | ---: | ---: | ---: |']
model_sentences=[]
for m in N:
    values=[med(model(m,t),'tg_tokens_s') for t in [1,2,4]]
    model_lines.append(f"| {N[m]} | {values[0]:.2f} token/s | {values[1]:.2f} token/s | {values[2]:.2f} token/s |")
    best=[1,2,4][values.index(max(values))]
    model_sentences.append(f"{N[m]} 的普通策略对照中，{best} 线程的生成速度中位数最高，为 {max(values):.2f} token/s。")
model_table='\n'.join(model_lines)+'\n'
sources='''## 公开来源

- [Omarchy 模型资源组策略](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/etc/systemd/user/app-models.slice)及[模型服务优先级](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)。
- [Omarchy 崩溃诊断工作流](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/agents/skills/omarchy-diagnose-crash/SKILL.md)。
- [进程归组社区案例](https://github.com/omacom/omarchy/issues/9799)与[诊断资源案例](https://github.com/omacom/omarchy/issues/8914)。
- [try-omarchy 性能记录](https://github.com/omacom/try-omarchy/blob/main/docs/performance.md)。
- [固定版本 llama-bench 源码](https://github.com/ggml-org/llama.cpp/blob/60081bb2b/tools/llama-bench/llama-bench.cpp)。
- [Linux cgroup v2 资源控制](https://docs.kernel.org/admin-guide/cgroup-v2.html)。
'''
policy='''## 后台降权把更多 CPU 时间留给前台

Omarchy 研究源码为本地模型设置专门的资源组，并将 CPUWeight 设为 20、Nice 设为 10。CPUWeight 控制同一父组下各资源组竞争 CPU 的相对权重；Nice 调整进程的调度优先级。系统用这些参数表达“优先照顾正在操作的应用”。

```ini
# 模型资源组的关键参数
[Slice]
CPUWeight=20

# 模型服务的关键参数
[Service]
Nice=10
```

为单独检验资源组权重，实验让前台 2 个计算进程与后台 4 个计算进程持续竞争同两个 vCPU。两组是同一父组的直接子组，Nice 均为 0；前台权重固定为 100，后台比较 100 和 20。每项预热后正式重复三次，每轮 15 秒。

```text
同一个实验父组；共用两个 vCPU
  |
  +-- 前台组：2 个持续计算进程，权重 100
  |
  +-- 后台组：4 个持续计算进程，权重 100 / 20
                   |
              比较 CPU 份额和完成的工作量
```

'''+ '\n\n'.join(share_sentences)+'''

两套系统各三轮均出现前台份额上升、后台工作量下降。该结果展示了这项参数选择的作用：通过调整竞争次序，把计算时间转给前台任务。Omarchy 的研究版本将这类通用资源控制规则放到模型服务的默认管理路径中。

个人 Agent OS 可以参考这种做法，为后台模型设置明确的资源组，并同时展示前台收益与后台速度的变化。权重适合表达相对优先级；需要固定上限的任务可另配限额。
'''
inference='''## 模型线程数应结合实际 CPU 预算选择

为什么做这项测试：个人电脑一边运行本地模型，一边处理前台任务时，模型线程数会改变计算竞争。实验使用真实推理引擎，检查增加线程数后的实际吞吐。

双方采用同一 Qwen2.5-0.5B-Instruct Q4_K_M 模型与 llama.cpp b11046，均使用 CPU 后端，亲和固定在两个 vCPU。同时运行每 50 ms 触发一次的前台短计算。分别运行 1、2、4 线程，并比较普通策略与模型低优先级策略，每项正式重复三次。下表为普通策略的生成吞吐中位数。

'''+model_table+'\n'+' '.join(model_sentences)+'''

```text
可用计算预算：两个 vCPU
      |
      +-- 1 线程：记录 Prompt 和生成吞吐
      +-- 2 线程：同样记录
      +-- 4 线程：同样记录
      |
      +-- 根据实际吞吐选择线程档位
```

这里的 Prompt 吞吐来自 512 个合成 token 的批处理；生成吞吐来自独立的 64 token 逐步解码。可以参考这种测量方式，为本地模型增加按有效 CPU 预算选择线程数的配置，并用实际工作负载验证默认值。
'''
facts=read('analysis/confirmed-findings-draft.md').split('\n',2)[2]
findings='# Omarchy 系统实验：可纳入调研的主要发现\n\n'+'''本轮把 Omarchy 的两项系统设计具体化：应用启动入口决定进程的资源归属；模型资源策略通过 CPU 权重和优先级安排后台竞争。真实模型、诊断展开和事件机制测试进一步说明了线程配置、并发内存与常驻开销的取舍。

研究源码固定于提交 58a8c6aec092。入口实测使用 Omarchy 4.5.0-3；资源策略实验把研究源码中的参数放入独立实验组。双方虚拟硬件为 6 vCPU、4 GiB 内存、100% CPU 执行上限，使用相同夹具。Omarchy 保留完整桌面，Arch 使用命令行会话；策略与线程变化分别在各系统内部比较。以下按发现、证据和可参考的做法展开。

'''+policy+'\n'+inference+'\n'+facts+'\n'+sources
environment='''## 实验环境与方法

| 条件 | Omarchy | Arch |
| --- | --- | --- |
| 虚拟机 CPU / 内存 | 6 vCPU / 4 GiB | 6 vCPU / 4 GiB |
| CPU 执行上限 / 宿主优先级 | 100% / normal | 100% / normal |
| 内核 | 7.2.15-1-omarchy | 7.2.11-arch1-1 |
| 会话 | Hyprland 桌面 | CLI |
| CPU 负载亲和 | 客体 CPU 2、3 | 客体 CPU 2、3 |
| 推理工具 | llama.cpp b11046，CPU 后端 | 同一构建与模型 |

两套系统依次运行。策略效果在各系统内部比较；前台和后台放在同一父资源组下。每轮记录实际 CPU 亲和、权重、Nice、正确性及宿主内存压力。资源保护采用 Windows 低内存通知、提交量和持续换页观察。数据按正式轮次汇总，预热单独保存。

CPU 权重表示相对竞争份额。例如，100∶20 表达 5∶1 的相对权重；结果表记录实际 CPU 份额。前台份额的分母是前后台工作进程消耗的 CPU 时间之和。MiB、GiB 采用二进制单位。
'''
experiment='# Omarchy 与 Arch 系统策略实验报告\n\n'+'''本报告用实际入口观察和四类资源实验解释 Omarchy 的系统设计。核心发现是：资源限制应对应真正执行任务的进程；后台权重能够重新分配 CPU 时间；模型线程数和诊断并发数需要与资源预算一起选择；事件等待能够减少常驻服务的无效检查。

文中的 cgroup 是 Linux 的进程分组与资源控制机制；systemd 用于管理服务并配置这些资源规则。scope 是 systemd 管理一组进程的一种单位。

'''+environment+'\n'+'''## 实验一：应用入口与资源边界

**目的。** 确认限制 Agent 后，它调用的工具实际处于哪个资源组。

**做法。** 两边分别观察普通 Shell、独立资源组和请求既有服务，每条路径三次；Omarchy 另测三次真实 TUI 启动入口。父进程每次创建两个工具进程，读取父子关系与 cgroup。

**结果。** 直接创建的子工具都继承执行者的组。Omarchy 三次真实 TUI 启动均进入独立图形应用 scope。向既有服务发请求时，工作进程仍在服务组中。

**结论。** 应把资源策略绑定到实际执行入口。对个人 Agent OS，可以把桌面启动、后台模型和独立工具服务分别纳入明确的资源组。

```text
直接调用：Agent 所在组 -> 子工具继承同一组
服务调用：Agent 所在组 -> 发请求 -> 服务组中的工具执行
```

## 实验二：持续竞争下的 CPU 权重

**目的。** 量化 Omarchy 模型降权参数能怎样改变前后台 CPU 竞争。

**做法。** 前台 2 进程、后台 4 进程，同两个 vCPU、同父组；只把后台权重从 100 改为 20。每条件预热 5 秒、正式三轮，每轮 15 秒，两组 Nice 均为 0。

**结果。** 下表同时列前台份额和双方工作量。一个工作块包含 32,768 次相同整数递推操作。各列分别取三轮中位数；总工作量先在每轮相加，再取中位数。

'''+table('shares')+'\n'+'''**结论。** 两边每轮都把更多 CPU 份额分给前台，后台工作量相应下降。该测试为资源优先级选择提供了直接证据。

## 实验三：小模型的线程数与优先级

**目的。** 检查本地模型在固定 CPU 预算下，线程数和优先级如何影响吞吐。

**做法。** 同一 Qwen2.5-0.5B-Instruct Q4_K_M、同一推理构建，线程为 1、2、4；普通策略是权重 100 / Nice 0，模型低优先级策略是权重 20 / Nice 10。模型与前台短计算共享两个 vCPU；前台每 50 ms 计划执行一次，权重固定为 100、Nice 为 0。每条件一次外部预热、三轮正式执行。工具还在每次调用内部进行预热。

固定参数为 pp512、tg64、batch 512、ubatch 128、KV f16、mmap、poll 0、GPU 层数 0。模型组内存上限为 1 GiB，前台组为 96 MiB，运行中观察 1 GiB 客体余量。pp512 与 tg64 是两个独立合成 token 场景。逐场景计时从模型初始化之后开始。模型文件在试跑前读入并核验哈希。

**结果。** 普通策略结果如下；两种策略的完整数值在结果明细中。

'''+model_table+'\n**结论。** '+' '.join(model_sentences)+''' 线程配置应结合有效 CPU 预算，通过实际推理吞吐选择。

## 实验四：诊断数据展开与并发内存

**目的。** 测量 Omarchy 诊断工作流中数据展开阶段的资源成本。

**做法。** 使用合成输入和相同 zstd 版本，每份展开 16 MiB；比较 tmpfs / 磁盘和并发 1 / 2。每条件预热后三轮。保存输出与持久副本，并逐份核验哈希。

**结果。** 单任务资源组峰值约 42.5 MiB，双任务约 71 MiB。tmpfs 和磁盘两种输出都形成文件页；tmpfs 的共享内存包含在文件页数值内。

'''+table('expansion')+'\n'+'''**结论。** 选择磁盘输出仍要考虑页缓存；控制并发数可以控制同时展开的数据规模。峰值包含测量夹具与解压程序成本。

## 实验五：轮询与事件等待

**目的。** 检验 try-omarchy 公开性能记录中“从周期查询改为订阅”的机制价值。

**做法。** 隔离夹具每 200 ms 产生一个事件，共 50 个。轮询消费者每 10 ms 请求一次检查，事件消费者阻塞等待通知。每方式预热后三轮。

**结果。** 所有正式轮次都完整、按序处理 50 个事件。事件等待减少了检查次数和消费者 CPU 时间。

'''+table('mechanism')+'\n'+'''**结论。** 对有通知接口的常驻 Agent 辅助服务，可以参考事件订阅机制，并单独安排重连与退避处理。上述数字来自同功能隔离夹具。
'''
def per_round_rows():
    lines=['| 系统 | 后台权重 | 轮次 | 前台 CPU 份额 | 前台工作块/s | 后台工作块/s |','| --- | ---: | ---: | ---: | ---: | ---: |']
    for r in sorted(share_rounds,key=lambda r:(r['machine'],r['weight'],r['round'])):
        lines.append(f"| {N[r['machine']]} | {r['weight']} | {r['round']} | {r['fg_cpu_share_percent']:.2f}% | {r['fg_blocks_s']:.0f} | {r['bg_blocks_s']:.0f} |")
    return '\n'.join(lines)+'\n'
details='# Omarchy 系统实验结果明细\n\n'+'''本明细列出应用入口观察，以及 CPU 份额、模型、数据展开和事件机制的结果。数值按独立正式轮次计算，中位数后的括号为最小值至最大值。CPU 工作量各列分别取中位数，总量先逐轮相加再汇总。

双方均为 6 vCPU、4 GiB 内存、100% CPU 执行上限。Omarchy 使用完整桌面与 7.2.15-1-omarchy 内核，Arch 使用命令行会话与 7.2.11-arch1-1 内核；资源策略和线程数效果分别在各系统内部比较。

## 应用归组：每条路径重复三次

| 路径 | Omarchy | Arch | 工具归属 |
| --- | --- | --- | --- |
| 普通 Shell 创建工具 | 3/3 一致 | 3/3 一致 | 与父执行者相同 |
| 独立资源组创建工具 | 3/3 一致 | 3/3 一致 | 独立实验组 |
| 请求既有独立服务 | 3/3 一致 | 3/3 一致 | 服务执行组 |
| Omarchy 实际 TUI 入口 | 3/3 一致 | — | 独立图形应用 scope |

## CPU 权重：12 个正式轮次

'''+table('shares')+'\n'+per_round_rows()+'\n'+'''## 模型：36 个正式轮次

普通策略为权重 100 / Nice 0；模型低优先级策略为权重 20 / Nice 10。以下吞吐均来自同两个 vCPU 预算，期间同时运行每 50 ms 触发一次的前台短计算，每组正式三轮。RSS 表示进程驻留内存，模型页在运行前已通过哈希校验读入。

'''
# Keep benchmark throughput and RSS in public tables; periodic-wakeup diagnostics stay in the internal index.
lines=['| 系统 | 线程 | 权重 / Nice | Prompt token/s，中位数（范围） | 生成 token/s，中位数（范围） | 峰值 RSS 中位数，MiB |','| --- | ---: | --- | ---: | ---: | ---: |']
def span(v): return f"{v['median']:.2f}（{v['min']:.2f}–{v['max']:.2f}）"
for r in models:
    lines.append(f"| {N[r['machine']]} | {r['threads']} | {r['weight']} / {10 if r['weight']==20 else 0} | {span(r['pp_tokens_s'])} | {span(r['tg_tokens_s'])} | {med(r,'model_peak_rss_mib'):.2f} |")
lines += ['', '三次正式重复按轮次 1 / 2 / 3 顺序列出：', '', '| 系统 | 线程 | 权重 | Prompt token/s，三轮 | 生成 token/s，三轮 |', '| --- | ---: | ---: | --- | --- |']
for r in models:
    group=sorted([v for v in model_rounds if (v['machine'],v['threads'],v['weight'])==(r['machine'],r['threads'],r['weight'])],key=lambda v:v['round'])
    assert len(group)==3
    pp=' / '.join(f"{v['pp_tokens_s']:.2f}" for v in group); tg=' / '.join(f"{v['tg_tokens_s']:.2f}" for v in group)
    lines.append(f"| {N[r['machine']]} | {r['threads']} | {r['weight']} | {pp} | {tg} |")
details+='\n'.join(lines)+'\n\n'+'''## 数据展开：24 个正式轮次

每份输出 16 MiB；每个系统、输出位置和并发条件正式三轮，全部输出与持久副本哈希一致。file 中已包含 shmem。

'''+table('expansion')+'\n'+'''## 事件机制：12 个正式轮次

每轮共 50 个事件。两系统、两种方式各三轮，事件完整性与顺序检查全部通过。

'''+table('mechanism')
details+='\n## 展开与事件机制的逐轮结果\n\n下表各列的三个数字依次对应正式轮次 1 / 2 / 3。\n\n| 系统 | 输出位置 / 并发 | 资源组峰值，MiB，三轮 |\n| --- | --- | --- |\n'
for r in community['expansion']:
    group=sorted([v for v in raw['expansion'] if (v['machine'],v['condition'])==(r['machine'],r['condition'])],key=lambda v:v['round'])
    assert len(group)==3
    values=' / '.join(f"{v['cgroup_peak_mib']:.2f}" for v in group)
    details+=f"| {N[r['machine']]} | {r['condition']} | {values} |\n"
details+='\n| 系统 | 机制 | CPU 秒，三轮 | 检查次数，三轮 |\n| --- | --- | --- | --- |\n'
for r in community['mechanism']:
    group=sorted([v for v in raw['mechanism'] if (v['machine'],v['condition'])==(r['machine'],r['condition'])],key=lambda v:v['round'])
    assert len(group)==3
    cpu=' / '.join(f"{v['cpu_seconds']:.6f}" for v in group); checks=' / '.join(str(v['checks']) for v in group)
    details+=f"| {N[r['machine']]} | {'事件等待' if r['condition']=='event' else '轮询'} | {cpu} | {checks} |\n"
pitfalls=read('analysis/experimental-pitfalls-draft.md').replace('# Omarchy 实验踩坑记录草稿','# Omarchy 系统实验踩坑记录',1)
anchor='**处理与复测。** 并发读取子进程 stdout/stderr，随后汇总退出码和结果。两个系统的 24 个正式展开轮次均完成，输出哈希一致。'
assert pitfalls.count(anchor)==1
pitfalls=pitfalls.replace(anchor,anchor+'''

```text
发生等待环：父进程等子进程退出
                ^          |
                |          v
           子进程等管道被读空

修复后：启动任务 -> 持续读取两路输出 -> 等待退出 -> 汇总校验
```
''')
pitfalls+='''
## 9 第一轮改善需要跨轮次复核

**现象。** 同一个检索负载的后台降权效果，随时间窗口和重复轮次出现波动。

**原因分析。** 请求按固定时点到达，完成请求延迟与实际完成率反映不同信息；宿主状态和客体唤醒路径也进入观测结果。

**处理与复测。** 增加反向顺序的第二窗口，每条件累计五个正式轮次。再增加持续计算控制组，直接记录前后台 CPU 时间和工作量。两系统的持续计算控制组各三轮均出现后台降权后前台份额提高。

## 10 基准名称要对应实际计时区间

**现象。** 模型基准同时给出 Prompt 与生成速度，整次进程调用还包含加载和预热。

**根因。** 工具分别执行 pp512 和 tg64；它们使用合成 token，逐场景计时发生在模型初始化之后。

**处理与复测。** 固定源码核对测试函数和 JSON 字段，分别报告 Prompt 吞吐、生成吞吐和进程 RSS。模型线程数及优先级从实际子进程读回。

## 11 模型启动门槛要对应实际资源预算

**现象。** Omarchy 首次模型试跑在推理启动之前被内存检查拦截，可用内存约 2022 MiB，略低于预设的 2048 MiB。

**根因。** 完整桌面的常驻进程占用了部分内存。五次压力采样没有增长，交换空间未使用；故障发生在启动条件检查阶段。

**处理与复测。** 根据已测模型峰值约 574 MiB、前台组 96 MiB 上限、包装进程和 1 GiB 运行余量，统一按 1792 MiB 验收启动条件。新增夹具只调整启动断言，模型组 1 GiB 上限和运行期余量保护保持原值。Arch 全部正式样本满足修订门槛；Omarchy 新试跑及 18 轮正式模型测试完成。
'''
documents={'research-findings.md':findings,'experimental-report.md':experiment,'result-details.md':details,'troubleshooting.md':pitfalls}
for name,text in documents.items():
    for forbidden in ['D:\\','C:\\','D:/VMs','/var/lib/','/home/','host-user','wt@','22417','22418','cs-omarchy4g','cs-arch4g','待测试','待确定','尚不能证明','不保证']:
        assert forbidden not in text,(name,forbidden)
OUT.mkdir(parents=True); reports=OUT/'reports'; reports.mkdir()
manifest=[]
for name,text in documents.items():
    p=reports/name
    with p.open('x',encoding='utf-8') as f: f.write(text)
    assert p.read_text(encoding='utf-8')==text
    manifest.append({'file':name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (OUT/'content-manifest.json').open('x',encoding='utf-8') as f: json.dump(manifest,f,indent=2)
print(json.dumps({'directory':str(OUT),'documents':manifest}))
