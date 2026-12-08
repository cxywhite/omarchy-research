"""Preserve final child-route and closure records; verify their workload digest."""
import hashlib
import json
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parents[3]
TASK=Path(__file__).resolve().parents[1]
LAB=ROOT/'experiments/cross-system-lab-2026-12-04/evidence'
DEST=TASK/'evidence/guest-records-01'
rows=[]
digest=b'synthetic-system-task'
for _ in range(250000):digest=hashlib.sha256(digest).digest()
for i in (1,2,3):
    label=f'followup-service-child-0{i}'
    raw=(LAB/(label+'.json')).read_bytes()
    with (DEST/(label+'.json')).open('xb') as f:f.write(raw)
    record=json.loads(raw);r=json.loads(record['stdout'])
    assert record['exit_code']==0 and r['child']['sha256']==digest.hex()
    assert r['child']['cgroup']==r['service_cgroup']
    def fields(text):return {k:int(v) for k,v in (line.split() for line in text.splitlines())}
    cpu_delta=fields(r['cpu_stat_after'])['usage_usec']-fields(r['cpu_stat_before'])['usage_usec']
    before=fields(r['child']['memory_events_before']);after=fields(r['child']['memory_events_after'])
    assert after['oom']==before['oom'] and cpu_delta>0
    rows.append(dict(label=label,round=i,source_sha256=hashlib.sha256(raw).hexdigest(),weight=r['child']['weight'],nice=r['child']['nice'],
                     high_mib=r['child']['memory_high']/2**20,high_events=after['high']-before['high'],
                     cpu_group_delta_seconds=cpu_delta/1e6,child_cpu_seconds=r['child']['cpu_seconds'],digest=digest.hex()))
label='followup-final-guest-state-02'
raw=(LAB/(label+'.json')).read_bytes()
with (DEST/(label+'.json')).open('xb') as f:f.write(raw)
assert json.loads(raw)['exit_code']==0
host=runpy.run_path(str(ROOT/'experiments/community-system-tests-2026-12-04/scripts/host-resource-gate.py'))['sample']()
record=dict(service_children=rows,closure=dict(path=f'evidence/guest-records-01/{label}.json',sha256=hashlib.sha256(raw).hexdigest()),
            host_resource_sample=host,expected_digest=digest.hex())
target=TASK/'analysis/additional-results-01.json'
with target.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
assert json.loads(target.read_text(encoding='utf-8'))==record
print(json.dumps(record,indent=2))
