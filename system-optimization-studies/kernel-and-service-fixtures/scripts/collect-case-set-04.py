"""Preserve every topology run and compare group versus per-task shares."""
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-04';OUT.mkdir(exist_ok=False)
rows=[];manifest={}
for repeat in (1,2,3):
    metrics=json.loads((TASK/f'evidence/overnight-topology-window-{repeat:02}/results.json').read_text())
    assert len(metrics)==3
    for r in metrics:
        path=LAB/(r['label']+'.json');raw=path.read_bytes()
        with (OUT/path.name).open('xb') as f:f.write(raw)
        assert (OUT/path.name).read_bytes()==raw
        record=json.loads(raw);assert record['exit_code']==0
        data=json.loads(record['stdout'])
        expected={'S0':{'fg':0,'bg0':0,'bg1':0},'S10':{'fg':0,'bg0':10,'bg1':10},'MIX':{'fg':0,'bg0':0,'bg1':10}}[r['scenario']]
        assert {x['role']:x['nice'] for x in data['identities']}==expected
        assert all(x['weight']==100 for x in data['identities'])
        manifest[r['label']]=dict(source=str(path.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
        rows.append(r)
summary=[]
for scenario in ('S0','S10','MIX'):
    rs=[r for r in rows if r['scenario']==scenario]
    summary.append(dict(scenario=scenario,n=3,foreground_shares=[r['shares']['fg'] for r in rs],
                        median_shares={key:statistics.median(r['shares'][key] for r in rs) for key in ('fg','bg0','bg1')},
                        all_quality=all(r['quality'] for r in rs)))
source=TASK/'evidence/overnight-reweight-state-01/results.json'
sched=json.loads(source.read_text());assert sched['exit_code']==0 and len(sched['cases'])==17
for path,digest in sched['sources'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
result=dict(rows=rows,summary=summary,sources=manifest,max_boundary_ms=max(x for r in rows for x in r['boundary_ms']),
            max_read_ms=max(x for r in rows for x in r['read_ms']),max_account_discrepancy=max(r['account_discrepancy'] for r in rows),
            reweight_source=dict(path=str(source.relative_to(TASK)),sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
with (TASK/'analysis/overnight-batch-04.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
lines=['# NT08 CPU分组结构逐轮记录','',
       '| 布局 | 轮次 | 前台份额 | 后台0份额 | 后台1份额 | 最大边界晚到ms | 记账相对差 | 验收 |',
       '| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |']
for r in rows:
    lines.append(f"| {r['scenario']} | [{r['repeat']}](../evidence/overnight-batch-04/{r['label']}.json) | {r['shares']['fg']:.4f}% | {r['shares']['bg0']:.4f}% | {r['shares']['bg1']:.4f}% | {max(r['boundary_ms']):.6f} | {r['account_discrepancy']:.9f} | {r['quality']} |")
lines+=['','S0：三任务同组Nice0；S10：同组前台Nice0、两个后台Nice10；MIX：前台独立组、后台同另一个组且Nice分别0/10。所有组权重100，每次8秒外部记账窗口。','',
        '表格各列中位数在汇总JSON中独立计算，不要求三列中位数相加恰好100%。逐轮三任务份额总和为100%。']
with (TASK/'analysis/overnight-topology-rounds.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
print(json.dumps(dict(summary=summary,max_boundary_ms=result['max_boundary_ms'],max_read_ms=result['max_read_ms'],max_account_discrepancy=result['max_account_discrepancy']),indent=2))
