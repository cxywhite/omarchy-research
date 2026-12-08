"""Preserve real Zstd frames and independent-window CPU metrics with provenance."""
import base64
import hashlib
import json
from pathlib import Path
import random
import statistics

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-03';OUT.mkdir(exist_ok=False)
labels=['overnight-batch03-preflight','overnight-zstd-interface-01','overnight-zstd-paths-01','overnight-cpu-window-probe-01','overnight-cpu-observer-01']
labels += [f'overnight-cpu-w{weight}-n{nice}-r{repeat}' for repeat in (1,2,3) for weight,nice in [(100,0),(20,0),(100,10),(20,10)]]
records={};manifest={}
for label in labels:
    p=LAB/f'{label}.json';raw=p.read_bytes()
    with (OUT/p.name).open('xb') as f:f.write(raw)
    assert (OUT/p.name).read_bytes()==raw
    records[label]=json.loads(raw);assert records[label]['exit_code']==0
    manifest[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
zstd=json.loads(records['overnight-zstd-paths-01']['stdout'])
inputs={'repeated':(b'Omarchy-system-output-'*7000)[:128*1024],
        'mixed':random.Random(20261207).randbytes(64*1024)+b'abcdefgh'*8192}
for item in zstd['inputs']:
    assert hashlib.sha256(inputs[item['name']]).hexdigest()==item['sha256']
    frame=base64.b64decode(item['compressed_base64']);assert hashlib.sha256(frame).hexdigest()==item['compressed_sha256']
    with (OUT/(item['name']+'.zst')).open('xb') as f:f.write(frame)
    with (OUT/(item['name']+'-input.bin')).open('xb') as f:f.write(inputs[item['name']])
assert len(zstd['cases'])==40 and len(zstd['negative_cases'])==8
for r in zstd['cases']:
    expected=b''.join(inputs[r['data']][start:start+length] for start,length in r['ranges'])
    assert hashlib.sha256(expected).hexdigest()==r['output_sha256']
    assert r['guards_intact'] and r['output_bytes']==len(expected)
    assert r['copied_bytes']==(len(expected) if r['mode']=='intermediate' else 0)
zsummary=[{k:v for k,v in r.items() if k not in ('output_sha256','guards_intact','ranges')} for r in zstd['cases'] if r['data']=='mixed' and r['chunk']==4096]
cpu=[]
for window in (1,2,3):
    rows=json.loads((TASK/f'evidence/overnight-cpu-formal-window-{window:02}/results.json').read_text())
    assert len(rows)==4;cpu.extend(rows)
cpusummary=[]
for weight,nice in [(100,0),(20,0),(100,10),(20,10)]:
    rs=[r for r in cpu if (r['weight'],r['nice'])==(weight,nice)]
    assert len(rs)==3
    cpusummary.append(dict(weight=weight,nice=nice,n=3,shares=[r['foreground_share_percent'] for r in rs],
                           median_share=statistics.median(r['foreground_share_percent'] for r in rs),
                           median_foreground_cpu=statistics.median(r['cpu_seconds'][0] for r in rs),
                           median_background_cpu=statistics.median(sum(r['cpu_seconds'][1:]) for r in rs),
                           quality=[r['quality'] for r in rs]))
window_probe=[]
for r in json.loads(records['overnight-cpu-window-probe-01']['stdout']):
    workers=[r['foreground'],*r['background']]
    window_probe.append(dict(weight=r['background_weight'],nice=r['background_nice'],
                             max_boundary_ms=max(x for w in workers for x in w['boundary_error_ms']),
                             max_window_error_percent=max(abs(w['window_seconds']-8)/8*100 for w in workers)))
result=dict(sources=manifest,zstd_summary=zsummary,zstd_negative=zstd['negative_cases'],zstd_library=zstd['library'],
            cpu_rows=cpu,cpu_summary=cpusummary,self_observation_failed=window_probe,
            all_cpu_quality=all(r['quality'] for r in cpu),
            observer_max_boundary_ms=max(x for r in cpu for x in r['boundary_ms']),
            observer_max_read_ms=max(x for r in cpu for x in r['read_ms']),
            observer_max_account_discrepancy=max(r['account_discrepancy'] for r in cpu))
with (TASK/'analysis/overnight-batch-03.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
lines=['# NT02 正式持续竞争逐轮记录','',
       '相同Arch内核，同级用户scope。外部控制器从CPU0观察CPU2，8秒中间窗口；每轮全程12秒。','',
       '| 后台权重 | Nice | 轮次 | 前台份额 | 前台CPU秒 | 后台CPU秒 | 最大边界晚到ms | 记账相对差 | 验收 |',
       '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |']
for r in cpu:
    lines.append(f"| {r['weight']} | {r['nice']} | [{r['repeat']}](../evidence/overnight-batch-03/{r['label']}.json) | {r['foreground_share_percent']:.4f}% | {r['cpu_seconds'][0]:.6f} | {sum(r['cpu_seconds'][1:]):.6f} | {max(r['boundary_ms']):.6f} | {r['account_discrepancy']:.8f} | {r['quality']} |")
lines+=['','只分析窗口CPU分配。总工作块覆盖预热及收尾，未拿来除以8秒作为窗口吞吐。完整程序输出包含计算摘要与有效参数。']
with (TASK/'analysis/overnight-cpu-formal-rounds.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
print(json.dumps(dict(cpu_summary=cpusummary,all_cpu_quality=result['all_cpu_quality'],observer_max_boundary_ms=result['observer_max_boundary_ms'],
                      observer_max_read_ms=result['observer_max_read_ms'],observer_max_account_discrepancy=result['observer_max_account_discrepancy'],zstd_summary=zsummary),indent=2))
