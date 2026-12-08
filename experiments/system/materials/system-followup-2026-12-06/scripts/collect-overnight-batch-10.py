"""Preserve clock-path diagnosis and link the expanded independent audit."""
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-10';OUT.mkdir(exist_ok=False)
records={};sources={}
for label in ('overnight-clock-interface-01','overnight-clock-consistency-01'):
    p=LAB/f'{label}.json';raw=p.read_bytes()
    with (OUT/p.name).open('xb') as f:f.write(raw)
    assert (OUT/p.name).read_bytes()==raw
    records[label]=json.loads(raw);assert records[label]['exit_code']==0
    sources[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
data=json.loads(records['overnight-clock-consistency-01']['stdout'])
assert len(data['clock_samples'])==1200 and data['samples_outside']==0
assert all(r['fast_before_ns']<=r['kernel_ns']<=r['fast_after_ns'] for r in data['clock_samples'])
summary=[]
for origin in ('fast','kernel'):
    rows=[r for r in data['waits'] if r['target_origin']==origin]
    assert len(rows)==10
    summary.append(dict(target_origin=origin,n=10,min_lateness_ms=min(r['fast_lateness_ms'] for r in rows),
                        max_lateness_ms=max(r['fast_lateness_ms'] for r in rows),median_lateness_ms=statistics.median(r['fast_lateness_ms'] for r in rows)))
audit=TASK/'validation/overnight-cross-audit-02.json'
record=dict(sources=sources,clock_samples=1200,samples_outside=0,wait_summary=summary,
            max_read_bracket_us=max(r['call_window_ns'] for r in data['clock_samples'])/1000,
            audit=dict(path=str(audit.relative_to(TASK)),sha256=hashlib.sha256(audit.read_bytes()).hexdigest()),
            finding='Kernel readings lie within fast before/after bounds for all sampled CPUs/clocks. Building absolute deadlines from kernel readings still leaves late wakeups; no clock source changed.')
with (TASK/'analysis/overnight-batch-10.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-10.json').read_text())==record
print(json.dumps(record,indent=2))
