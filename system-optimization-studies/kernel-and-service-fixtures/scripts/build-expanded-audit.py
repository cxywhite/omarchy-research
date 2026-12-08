"""Extend the existing independent audit without rerunning tests or replacing old output."""
import ast
import hashlib
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
source=TASK/'scripts/audit-overnight-evidence.py';text=source.read_text(encoding='utf-8')
assert text.count("OUT=TASK/'validation/overnight-cross-audit-01.json'")==1
assert text.count('for batch in range(1,7):')==1
text=text.replace("OUT=TASK/'validation/overnight-cross-audit-01.json'","OUT=TASK/'validation/overnight-cross-audit-02.json'")
text=text.replace('for batch in range(1,7):','for batch in range(1,10):')
extra=r'''
idle=[]
for label,record in guest_records.items():
    if not label.startswith('overnight-idle-w'):continue
    data=json.loads(record['stdout']);b=data['before'];c=data['after']
    cpu=(c['tasks'][0]['schedstat'][0]-b['tasks'][0]['schedstat'][0])/1e9
    duration=c['started']-b['started'];group=data['identity']['cgroup']
    assert c['groups'][group]['values']['nr_throttled']==b['groups'][group]['values']['nr_throttled']
    assert all(v.split()[0]=='max' for v in data['ancestor_cpu_max'].values())
    assert max((r['started']-r['planned'])*1000 for r in (b,c))<100 and abs(duration-8)/8<.02
    idle.append(dict(label=label,weight=data['weight'],nice=data['nice'],cpu_seconds=cpu,window_seconds=duration,utilization=100*cpu/duration))
assert len(idle)==6
counts['idle_cpu_rounds']=6
facts['idle_cpu']=[dict(weight=w,nice=n,median=statistics.median(r['utilization'] for r in idle if (r['weight'],r['nice'])==(w,n))) for w,n in [(100,0),(20,10)]]

guard=load(TASK/'evidence/overnight-pacman-guard-01/results.json')
assert len(guard['cases'])==14 and all(r['exit_code']==r['expected_exit'] for r in guard['cases'])
for name,digest in guard['sources'].items():assert sha(ROOT/name)==digest;checked[name]=digest
counts['upgrade_guard_inputs']=14
wrapper=json.loads(guest_records['overnight-transaction-wrapper-01']['stdout'])
assert len(wrapper['cases'])==3 and all(r['actual_argv']==r['expected_argv'] for r in wrapper['cases'])
counts['transaction_argv']=3
placements=json.loads(guest_records['overnight-scope-placement-01']['stdout'])
assert len(placements)==6
for r in placements:
    assert r['exit_code']==0
    assert r['process']['cgroup'].startswith('/system.slice/' if r['mode']=='system' else '/user.slice/')
counts['scope_placements']=6
access=json.loads(guest_records['overnight-snapshot-access-01']['stdout'])
assert len(access['cases'])==5
for r in access['cases']:
    assert r['exit_code']==0 and r['selected']==r['expected']
    assert r['readable_by_lab']==(not r['root_only'])
    if r['root_only']:assert r['creation']['uid']==0 and r['creation']['mode']==384
counts['snapshot_access_cases']=5
export_count=0
for batch in (6,9):
    summary=load(TASK/f'analysis/overnight-batch-{batch:02}.json')
    for r in summary['exported_files']:
        p=TASK/f'evidence/overnight-batch-{batch:02}/guest-files'/r['path']
        assert sha(p)==r['sha256'];export_count+=1
counts['named_guest_files_verified']=export_count
clock_record=ROOT/'experiments/cross-system-lab-2026-12-04/evidence/overnight-clock-consistency-01.json'
clock=load(clock_record);assert clock['exit_code']==0
clock=json.loads(clock['stdout']);assert len(clock['clock_samples'])==1200 and len(clock['waits'])==20
assert clock['samples_outside']==sum(not(r['fast_before_ns']<=r['kernel_ns']<=r['fast_after_ns']) for r in clock['clock_samples'])==0
facts['clock_paths']=dict(samples=1200,outside=0,waits=20,max_lateness_ms=max(r['fast_lateness_ms'] for r in clock['waits']))
checked[str(clock_record.relative_to(ROOT))]=sha(clock_record)
report_root=ROOT/'deliverables/2026-12-04/research-delivery/reports'
primary_reports={}
for name in ('01-omarchy-agent-research.md','01-omarchy-agent-research.docx','02-omarchy-system-research.md','02-omarchy-system-research.docx'):
    p=report_root/name
    primary_reports[str(p.relative_to(ROOT))]=dict(size=p.stat().st_size,sha256=sha(p))
'''
needle='result=dict(counts=counts,';assert text.count(needle)==1
text=text.replace(needle,extra+'\nresult=dict(primary_reports_at_audit=primary_reports,idle_recomputed=idle,counts=counts,')
ast.parse(text)
out=TASK/'scripts/audit-overnight-evidence-v2.py'
with out.open('x',encoding='utf-8') as f:f.write(text)
with (TASK/'analysis/expanded-audit-build.json').open('x',encoding='utf-8') as f:
    json.dump(dict(original_audit_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),expanded_audit_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),changes='Include batches1..9, idle CPU, guards/scope/access, exported fixtures, clock consistency and four primary-report hashes; no experiments rerun.'),f,indent=2)
print(str(out))
