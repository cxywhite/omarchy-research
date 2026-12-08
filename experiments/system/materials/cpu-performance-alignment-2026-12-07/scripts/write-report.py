from pathlib import Path
import json,statistics
TASK=Path(__file__).resolve().parents[1];ROOT=TASK.parents[1]
d=json.loads((TASK/'analysis/aligned-results.json').read_text(encoding='utf-8'))
ws={r['scenario']:r for r in d['window_summary']};fs={r['scenario']:r for r in d['fixed_summary']}
names={'100-equal0':'分组：权重100，后台Nice0/0','20-equal0':'分组：权重20，后台Nice0/0','100-mixed':'分组：权重100，后台Nice0/10','20-mixed':'分组：权重20，后台Nice0/10','100-equal10':'分组：权重100，后台Nice10/10','20-equal10':'分组：权重20，后台Nice10/10','same0':'同组：三任务Nice0','same10':'同组：前台Nice0、后台Nice10/10','idle0':'单任务：权重100、Nice0','idle10':'单任务：权重20、Nice10'}
order=list(names)
lines=['# CPU性能对齐：分别测前台和两个后台的收益与代价','','**本次把CPU分配、完成工作量、每块耗时和固定工作量完成时间放在一起测量，前台、后台A、后台B分别记录。** 汇总改用算术平均数，即三轮结果相加除以3；每轮原始值与范围同时保留。','','## 1 负载与指标先说明白','','**技术归属。** CPUWeight与Nice由Linux及其服务管理工具systemd提供。Omarchy的具体工作是为本地模型建立app-models.slice资源组，并选用组权重20、服务Nice10等参数。这里在Arch上移植这些参数，测量同一内核下策略改变的作用。','','Omarchy源码中的模型组是app.slice下面的子组。本夹具把前台和后台放入两个同级scope来隔离组间权重与组内Nice；scope是systemd管理一组运行进程的单元。实验复现参数作用，实际部署的完整层级另按源码核对。','','CPUWeight是资源组之间竞争CPU的相对权重；资源组是把进程放在一起统计与分配资源的管理单位。Nice是任务调度优先级，数值越大越谦让。前台、后台A、后台B在本实验中都是执行同一整数运算的Python程序，没有加载语言模型。','','每个计算块执行50000次整数乘加；吞吐量表示每秒完成多少次运算。计算块耗时从开始该块到完成该块，包含中间被其他任务占用CPU的时间。P95是将样本耗时排序后，95%的样本不超过的值，用于观察较慢样本。','','```text','持续竞争：所有任务一直计算 → 同一8秒窗口记录份额、完成量、块耗时','固定工作：每任务1000万次   → 各自完成即退出，记录三个结束时刻','                                           ↓','                           先结束的任务退出后，剩余任务可以加速','```','','同一Arch虚拟机、内核7.3.6-arch1-2；工作进程固定在逻辑CPU2，观察程序在CPU0。持续窗口先预热2秒，计量8秒，再正常收尾；固定工作量也先预热2秒，再统一发令。预热是正式计量前先运行以减少启动影响。每资源组内存上限128MiB、最多16任务，所有程序自行结束。','','## 2 与之前实验如何对齐','','| 原实验 | 本次处理 | 可比较的指标 |','| --- | --- | --- |','| 两组、后台四种权重/Nice组合 | 复用最近18轮中对应12轮的原始时间戳，以平均数重算 | 每个进程CPU时间/份额、吞吐、块平均耗时和P50/P95/P99 |','| 后台两个进程Nice不同 | 复用最近18轮中对应6轮，同口径重算 | 同上，并列后台A/B差异 |','| 三任务同组、Nice相同或不同 | 新跑6轮 | 同上 |','| 单任务普通/低权重 | 新跑6轮 | 同上，另列单核利用率 |','| 每个任务完成同样工作量 | 新跑10种布局×3轮，共30轮 | 各角色完成时间、起步延迟、各角色CPU秒、全部完成时间 |','','持续竞争共30轮统计，其中18轮引用已保存原始记录、12轮新跑。固定工作量正式30轮，另有2轮小工作量校准；校准没有混入正式平均数。夜间旧5000次/块的总计数不能反推8秒窗口吞吐，因此保留旧份额记录，用最近50000次/块的实测补齐性能。','','## 3 持续竞争：前台和两个后台分别完成多少工作','','下表单位为百万次运算/秒，均为三轮算术平均数。','','| 配置 | 前台 | 后台A | 后台B | 合计 |','| --- | ---: | ---: | ---: | ---: |']
for key in order:
 if key.startswith('idle'):continue
 r=ws[key];lines.append('| '+names[key]+' | '+' | '.join(f"{r['roles'][role]['iterations_per_second']['mean']/1e6:.3f}" for role in ('fg','bg0','bg1'))+f" | {r['total_rate']['mean']/1e6:.3f} |")
lines+=['','Omarchy参数组合在这里是“分组、后台权重20、后台Nice10/10”。前台获得的计算量增加，同时两个后台完成量下降；组内Nice0/10则进一步把后台资源倾向A。','','## 4 持续竞争：完成一个计算块各要多久','','表格为各轮平均块耗时再求算术平均，单位毫秒。每个块工作量相同；完整分位数与样本数量保存在结果明细。','','| 配置 | 前台块平均耗时 | 后台A块平均耗时 | 后台B块平均耗时 |','| --- | ---: | ---: | ---: |']
for key in order:
 if key.startswith('idle'):continue
 r=ws[key];lines.append('| '+names[key]+' | '+' | '.join(f"{r['roles'][role]['block_mean_ms']['mean']:.2f}" for role in ('fg','bg0','bg1'))+' |')
lines+=['','这是持续竞争条件下“低优先级任务完成相同小块工作更慢”的直接测量。CPU份额说明分配，块耗时和每秒完成量说明这份分配产生的实际代价。','','## 5 相同总工作量：三个任务各完成1000万次运算','','计划发令时刻对三个角色相同。表中耗时从这个时刻算到完成，包含起步等待；另保存实际开始计算到结束的耗时。后台可能到计划时刻之后才结束最后一个预热块，这段延迟也包含在表中。','','| 配置 | 前台完成秒数 | 后台A完成秒数 | 后台B完成秒数 | 全部完成秒数 |','| --- | ---: | ---: | ---: | ---: |']
for key in order:
 if key.startswith('idle'):continue
 r=fs[key];lines.append('| '+names[key]+' | '+' | '.join(f"{r['roles'][role]['release_to_complete_s']['mean']:.3f}" for role in ('fg','bg0','bg1'))+f" | {r['all_done_s']['mean']:.3f} |")
lines+=['','“竞争时变慢”与“最后完成时刻”要结合任务退出过程解释。固定工作实验中，前台一旦完成就退出，其余CPU时间可以交给后台；A完成后，B又可以使用更多CPU。因而后台最后完成时间不能直接按初始CPU份额的倒数推算。','','## 6 竞争结束后，后台有没有追赶','','以权重20、后台Nice0/10为例，每个角色总共200块。下表列出第一个任务结束时，各角色已经完成的块数，以及其后完整完成的块数；跨越分界时刻的一个块单列在原始记录。','','| 角色 | 首个任务退出前已完成块数（平均） | 之后完整完成块数（平均） |','| --- | ---: | ---: |']
for role,name in [('fg','前台'),('bg0','后台A'),('bg1','后台B')]:
 r=fs['20-mixed']['roles'][role];lines.append(f"| {name} | {r['completed_blocks_at_first_exit']['mean']:.1f} | {r['complete_blocks_after_first_exit']['mean']:.1f} |")
lines+=['','这个阶段记录说明了为何后台在持续窗口中很慢，但所有固定任务最终结束时，差距会被后段独占资源缩小。','','## 7 无竞争基线与波动','','| 单任务配置 | 每秒完成量（百万次） | 单核利用率 | 完成1000万次的平均秒数 |','| --- | ---: | ---: | ---: |']
for key in ('idle0','idle10'):
 r=ws[key]['roles']['solo'];f=fs[key]['roles']['solo'];lines.append(f"| {names[key]} | {r['iterations_per_second']['mean']/1e6:.3f} | {r['cpu_utilization']['mean']:.2f}% | {f['release_to_complete_s']['mean']:.3f} |")
lines+=['','低权重表示竞争时的相对份额，空闲基线用于检查没有竞争者时是否仍能充分计算。','','原18轮100/mixed条件的前台份额有一轮32.55%、另外两轮约50.5%；本次平均数保留这一轮，前台平均份额为44.54%。两次追加长窗口诊断未重现该波动；该来源记录及所有本轮范围都保留，不能用中位数50.51%代替平均数。','','低优先级后台在原8秒混合条件每轮只有5—10个块样本，因此其P99只作原始观察，不据此概括稳定尾部表现。本次固定工作量每角色200块，每轮P50/P95/P99单独记录，三轮平均与范围分别汇总。','','## 8 原始记录与复核','','- [Omarchy模型组源码](../../../research-basecamp-omarchy-20261130/etc/systemd/user/app-models.slice)','- [Omarchy模型服务参数源码](../../../research-basecamp-omarchy-20261130/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)','- [预登记方案](../../../experiments/cpu-performance-alignment-2026-12-07/analysis/protocol.md)','- [正式工作量冻结](../../../experiments/cpu-performance-alignment-2026-12-07/analysis/fixed-work-freeze.json)','- [各角色全部指标、逐轮与范围](../../../experiments/cpu-performance-alignment-2026-12-07/analysis/aligned-results.json)','- [独立数学校验和来源指纹](../../../experiments/cpu-performance-alignment-2026-12-07/validation/calculation-audit.json)','']
out=ROOT/'deliverables/2026-12-07/system-overnight-results/cpu-performance-alignment.md'
with out.open('x',encoding='utf-8') as f:f.write('\n'.join(lines))
print(out)
