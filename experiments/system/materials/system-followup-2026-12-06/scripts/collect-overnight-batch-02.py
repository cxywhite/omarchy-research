"""Archive all 24 registered runs and summarize exact pressure indicators."""
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-02';OUT.mkdir(exist_ok=False)
rows=[];manifest={}
for work in (16,32,48,64):
    for high in (48,96):
        for repeat in (1,2,3):
            label=f'overnight-mem-w{work}-h{high}-r{repeat}'
            p=LAB/f'{label}.json';raw=p.read_bytes()
            with (OUT/p.name).open('xb') as f:f.write(raw)
            assert (OUT/p.name).read_bytes()==raw
            manifest[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
            record=json.loads(raw);r=json.loads(record['stdout'])
            assert record['exit_code']==0 and r['error'] is None
            assert r['pages_verified']==work*256 and r['checksum']==r['expected_checksum']
            assert r['after']['events']['oom']==r['before']['events']['oom']==0
            rows.append(dict(label=label,work_mib=work,high_mib=high,repeat=repeat,checksum=r['checksum'],pages=r['pages_verified'],
                             elapsed=r['elapsed_seconds'],high_events=r['after']['events']['high']-r['before']['events']['high'],
                             psi_full_seconds=(r['after']['psi']['full']-r['before']['psi']['full'])/1e6,
                             baseline_mib=r['before']['current']/2**20,peak_mib=r['after']['peak']/2**20,
                             swap_mib=r['after']['swap']/2**20))
summary=[]
for work in (16,32,48,64):
    for high in (48,96):
        rs=[r for r in rows if r['work_mib']==work and r['high_mib']==high]
        summary.append(dict(work_mib=work,high_mib=high,rounds=len(rs),high_events=[r['high_events'] for r in rs],
                            elapsed_median=statistics.median(r['elapsed'] for r in rs),
                            psi_median=statistics.median(r['psi_full_seconds'] for r in rs),
                            baseline_median=statistics.median(r['baseline_mib'] for r in rs),
                            peak_median=statistics.median(r['peak_mib'] for r in rs),swap_median=statistics.median(r['swap_mib'] for r in rs)))
for r in rows:
    if r['high_mib']==48 and r['work_mib']>=48:assert r['high_events']>0 and r['psi_full_seconds']>0
    else:assert r['high_events']==0 and r['psi_full_seconds']==0
xe=TASK/'evidence/overnight-xe-control-02/results.json'
pressure=TASK/'evidence/overnight-pressure-contexts-01/results.json'
assert json.loads(xe.read_text())['exit_code']==0 and json.loads(pressure.read_text())['exit_code']==0
record=dict(memory_rows=rows,memory_summary=summary,sources=manifest,
            xe=dict(path=str(xe.relative_to(TASK)),sha256=hashlib.sha256(xe.read_bytes()).hexdigest()),
            pressure=dict(path=str(pressure.relative_to(TASK)),sha256=hashlib.sha256(pressure.read_bytes()).hexdigest()))
target=TASK/'analysis/overnight-batch-02.json'
with target.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(target.read_text())==record
lines=['# NT03 逐轮工作集边界记录','',
       '每轮实际读取资源组参数，逐页校验；全部24轮无OOM、正常退出。','',
       '| 工作集 | 阈值 | 轮次 | high事件 | PSI秒 | 耗时秒 | 初始占用MiB | 峰值MiB | 交换MiB |',
       '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
for r in rows:
    lines.append(f"| {r['work_mib']} MiB | {r['high_mib']} MiB | [{r['repeat']}](../evidence/overnight-batch-02/{r['label']}.json) | {r['high_events']} | {r['psi_full_seconds']:.6f} | {r['elapsed']:.6f} | {r['baseline_mib']:.3f} | {r['peak_mib']:.3f} | {r['swap_mib']:.3f} |")
lines+=['','本组阈值为合成诊断值；48MiB工作集的实际组占用还包含运行时，因此48MiB阈值已经触发回收。96MiB组为同工作集不触发对照。']
with (TASK/'analysis/overnight-memory-rounds.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
print(json.dumps(summary,indent=2))
