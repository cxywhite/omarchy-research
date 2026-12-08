"""Produce privacy-safe numeric tables from complete paired experimental analyses."""
import json,pathlib,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1];TARGET=ROOT/'analysis/final-result-tables-01';assert not TARGET.exists()
def load(path):return json.loads((ROOT/'analysis'/path).read_text(encoding='utf-8'))
community=load('paired-community-final-01/summary.json');raw=load('paired-community-final-01/rounds.json');models=load('paired-model-final-01/summary.json');throughput=load('paired-throughput-final-01/summary.json')
assert community['counts']['cpu']==130 and len(models)==12 and len(throughput)==4
name={'omarchy4g':'Omarchy','arch4g':'Arch'}
conditions={'idle':'短任务：无后台','s2':'短任务：2 个持续后台','b2':'短任务：2 个突发后台','s4':'短任务：4 个持续后台','b4':'短任务：4 个突发后台','s4w':'短任务：4 个后台，权重 20','s4n':'短任务：4 个后台，Nice 10','s4wn':'短任务：4 个后台，权重 20 + Nice 10','search0':'检索：无后台','search4':'检索：4 个后台，普通策略','search4w':'检索：4 个后台，权重 20','search4n':'检索：4 个后台，Nice 10','search4wn':'检索：4 个后台，权重 20 + Nice 10'}
def number(v,digits=2):return f'{v:.{digits}f}'
def span(v,digits=2):return f"{number(v['median'],digits)}（{number(v['min'],digits)}–{number(v['max'],digits)}）"
tables={}
lines=['| 系统 | 条件 | 正式轮次 | 完成率中位数（范围） | P95 中位数（范围），ms | 后台工作块/s 中位数 |','| --- | --- | ---: | ---: | ---: | ---: |']
for r in community['cpu']:
 assert r['n']==5
 lines.append(f"| {name[r['machine']]} | {conditions[r['condition']]} | 5 | {span(r['completion_percent'])}% | {span(r['p95_ms'])} | {number(r['background_blocks_per_second']['median'],0) if r['background_blocks_per_second'] else '—'} |")
tables['cpu']=lines
lines=['| 系统 | 后台权重 | 正式轮次 | 前台 CPU 份额中位数（范围） | 前台工作块/s | 后台工作块/s | 总工作块/s |','| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
for r in throughput:
 assert r['n']==3
 lines.append(f"| {name[r['machine']]} | {r['weight']} | 3 | {span(r['fg_cpu_share_percent'])}% | {number(r['fg_blocks_s']['median'],0)} | {number(r['bg_blocks_s']['median'],0)} | {number(r['total_blocks_s']['median'],0)} |")
tables['shares']=lines
lines=['| 系统 | 输出位置 / 并发数 | 正式轮次 | 资源组峰值中位数（范围），MiB | 文件页，MiB | 其中共享内存，MiB |','| --- | --- | ---: | ---: | ---: | ---: |']
for r in community['expansion']:
 assert r['n']==3
 lines.append(f"| {name[r['machine']]} | {r['condition']} | 3 | {span(r['cgroup_peak_mib'])} | {number(r['file_mib']['median'],0)} | {number(r['shmem_mib']['median'],0)} |")
tables['expansion']=lines
lines=['| 系统 | 机制 | 正式轮次 | 检查次数中位数 | CPU 时间中位数，s | 自愿切换次数中位数 | 事件接收 P95 中位数，ms |','| --- | --- | ---: | ---: | ---: | ---: | ---: |']
for r in community['mechanism']:
 assert r['n']==3
 lines.append(f"| {name[r['machine']]} | {'事件等待' if r['condition']=='event' else '轮询'} | 3 | {number(r['checks']['median'],0)} | {number(r['cpu_seconds']['median'],3)} | {number(r['context_switches']['median'],0)} | {number(r['p95_ms']['median'])} |")
tables['mechanism']=lines
lines=['| 系统 | 模型线程数 | 后台权重 / Nice | 正式轮次 | Prompt token/s 中位数（范围） | 生成 token/s 中位数（范围） | 模型进程峰值 RSS，MiB | 前台完成率中位数 |','| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |']
for r in models:
 assert r['n']==3
 lines.append(f"| {name[r['machine']]} | {r['threads']} | {r['weight']} / {10 if r['weight']==20 else 0} | 3 | {span(r['pp_tokens_s'])} | {span(r['tg_tokens_s'])} | {number(r['model_peak_rss_mib']['median'])} | {number(r['fg_completion_percent']['median'])}% |")
tables['models']=lines
lines=['| 系统 | 每轮创建数量 | 正式轮次 | 进程创建 / 退出 / 等待总耗时中位数（范围），ms | 线程创建 / 短计算 / join 总耗时中位数（范围），ms |','| --- | ---: | ---: | ---: | ---: |']
for machine in ['omarchy4g','arch4g']:
 rows=[r for r in raw['lifecycle'] if r['machine']==machine];assert len(rows)==5
 fields=[]
 for kind in ['fork','threads']:
  v=[r[kind]['seconds']*1000 for r in rows];fields.append(span({'median':statistics.median(v),'min':min(v),'max':max(v)}))
 lines.append(f"| {name[machine]} | 128 | 5 | {fields[0]} | {fields[1]} |")
tables['lifecycle']=lines
TARGET.mkdir()
for key,lines in tables.items():
 p=TARGET/(key+'.md');value='\n'.join(lines)+'\n'
 with p.open('x',encoding='utf-8') as f:f.write(value)
 assert p.read_text(encoding='utf-8')==value
print(json.dumps({'tables':list(tables),'directory':str(TARGET)}))
