"""Archive marker, helper and timer diagnostics with exact source and fixture hashes."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
OUT=TASK/'evidence/overnight-batch-05';OUT.mkdir(exist_ok=False)
manifest={};records={}
for label in ('overnight-batch05-timer-config','overnight-timer-deadline-01'):
    p=LAB/f'{label}.json';raw=p.read_bytes()
    with (OUT/p.name).open('xb') as f:f.write(raw)
    assert (OUT/p.name).read_bytes()==raw
    records[label]=json.loads(raw);assert records[label]['exit_code']==0
    manifest[label]=dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest())
timer=json.loads(records['overnight-timer-deadline-01']['stdout'])
timer_rows=[]
for sample in timer['samples']:
    wake=[float(m[1])/1e6 for m in re.findall(r'hrtimer_wakeup[^\n]*\n[^\n]*\[in (-?\d+) to (-?\d+) nsecs\]',sample['cpu2'])]
    timer_rows.append(dict(index=sample['index'],read_ms=(sample['after_ns']-sample['before_ns'])/1e6,
                           wake_deadline_relative_ms=wake,hres_active=int(re.search(r'\.hres_active\s+: (\d+)',sample['cpu2']).group(1))))
marker_path=TASK/'evidence/overnight-marker-handoff-02/results.json';marker=json.loads(marker_path.read_text())
assert len(marker['cases'])==5
assert hashlib.sha256((ROOT/marker['source']).read_bytes()).hexdigest()==marker['source_sha256']
marker_rows=[]
for r in marker['cases']:
    marker_rows.append(dict(id=r['id'],mode=r['mode'],exits=[r['first']['exit_code'],r['second']['exit_code']],
                            final_trace=r['second']['trace'],config_b=r['second']['configs'].get('config-B'),
                            first_markers=sorted(r['first']['markers']),pending_after_first=r['pending']['stdout'].splitlines()))
helper_path=TASK/'evidence/overnight-hierarchy-weight-02/results.json';helper=json.loads(helper_path.read_text())
assert helper['exit_code']==0 and len(helper['cases'])==15
for path,digest in helper['sources'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
source_paths=[marker_path,helper_path,TASK/'scripts/overnight-marker-handoff.py',TASK/'scripts/overnight-hierarchy-weight.py',TASK/'scripts/overnight-timer-deadline.py']
result=dict(guest_sources=manifest,files={str(p.relative_to(TASK)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths},
            marker_cases=marker_rows,hierarchy_cases=helper['cases'],timer_samples=timer_rows,
            timer_wait_ms=[r['elapsed_ms'] for r in timer['waits']],
            findings='High resolution timers enabled and sampled at 1ns resolution; snapshots did not catch overdue test wake timers. Root cause remains unresolved. Marker injection fixed after verifying Bash PATH resolution.')
with (TASK/'analysis/overnight-batch-05.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads((TASK/'analysis/overnight-batch-05.json').read_text())==result
print(json.dumps(dict(marker_cases=marker_rows,hierarchy_cases=len(helper['cases']),timer_samples=len(timer_rows),
                      overdue_snapshots=sum(any(x<0 for x in r['wake_deadline_relative_ms']) for r in timer_rows)),indent=2))
