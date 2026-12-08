"""Preserve spare-capacity measurements and independently recompute their ratios."""
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-07';OUT.mkdir(exist_ok=False)
rows=[];sources={}
for pair in (1,2,3):
    metrics=json.loads((TASK/f'evidence/overnight-idle-capacity-pair-{pair:02}/results.json').read_text())
    assert len(metrics)==2
    for r in metrics:
        path=LAB/(r['label']+'.json');raw=path.read_bytes()
        with (OUT/path.name).open('xb') as f:f.write(raw)
        assert (OUT/path.name).read_bytes()==raw
        record=json.loads(raw);assert record['exit_code']==0
        d=json.loads(record['stdout']);b=d['before'];c=d['after']
        cpu=(c['tasks'][0]['schedstat'][0]-b['tasks'][0]['schedstat'][0])/1e9
        duration=c['started']-b['started']
        assert abs(cpu/duration*100-r['cpu_utilization_percent'])<1e-10
        assert r['nr_throttled_delta']==0 and r['quality']
        assert all(v.split()[0]=='max' for v in d['ancestor_cpu_max'].values())
        sources[r['label']]=dict(path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest());rows.append(r)
summary=[]
for weight,nice in [(100,0),(20,10)]:
    group=[r for r in rows if (r['weight'],r['nice'])==(weight,nice)]
    summary.append(dict(weight=weight,nice=nice,n=3,utilization=[r['cpu_utilization_percent'] for r in group],
                        median_utilization=statistics.median(r['cpu_utilization_percent'] for r in group),
                        median_cpu_seconds=statistics.median(r['cpu_seconds'] for r in group),throttled_events=0))
result=dict(rows=rows,summary=summary,sources=sources,max_boundary_ms=max(x for r in rows for x in r['boundary_ms']),
            max_read_ms=max(x for r in rows for x in r['read_ms']),max_account_discrepancy=max(r['account_discrepancy'] for r in rows))
with (TASK/'analysis/overnight-batch-07.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-07.json').read_text())==result
lines=['# NT12 空闲CPU利用逐轮记录','',
       '| 权重 / Nice | 轮次 | CPU秒 | 实际窗口秒 | 单CPU利用率 | 配额节流次数 | 最大边界ms |',
       '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
for r in rows:
    lines.append(f"| {r['weight']} / {r['nice']} | [{r['pair']}](../evidence/overnight-batch-07/{r['label']}.json) | {r['cpu_seconds']:.6f} | {r['window_seconds']:.6f} | {r['cpu_utilization_percent']:.4f}% | {r['nr_throttled_delta']} | {max(r['boundary_ms']):.6f} |")
lines+=['','只在CPU2运行一个合成工作进程；CPU0观察者统一用于两个条件。所有可读祖先cpu.max均为max，未设置硬配额。']
with (TASK/'analysis/overnight-idle-capacity-rounds.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
print(json.dumps(dict(summary=summary,max_boundary_ms=result['max_boundary_ms'],max_read_ms=result['max_read_ms']),indent=2))
