"""Independent numerical/provenance audit; reads all accepted batches, writes a new record."""
import ast
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

ROOT=Path(__file__).resolve().parents[3];TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'validation/overnight-cross-audit-02.json'
assert not OUT.exists()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checked={};guest_records={};counts={};facts={}
for batch in range(1,10):
    summary=load(TASK/f'analysis/overnight-batch-{batch:02}.json')
    mappings=summary.get('guest_sources',summary.get('sources',{}))
    for label,info in mappings.items():
        source=ROOT/info.get('path',info.get('source'))
        assert sha(source)==info['sha256'],source
        copy=TASK/f'evidence/overnight-batch-{batch:02}'/source.name
        assert copy.read_bytes()==source.read_bytes(),copy
        record=load(copy);assert record['exit_code']==0
        guest_records[label]=record
        checked[str(source.relative_to(ROOT))]=info['sha256']
counts['guest_record_copies']=len(guest_records)

# Reconstruct every CPU ratio directly from raw independent observer samples.
cpu=[];topology=[]
for label,record in guest_records.items():
    if not (re.fullmatch(r'overnight-cpu-w\d+-n\d+-r\d+',label) or label.startswith('overnight-topology-')):continue
    payload=json.loads(record['stdout']);data=payload[0] if isinstance(payload,list) else payload
    before,after=data['before'],data['after'];ids=data['identities']
    assert len(ids)==len(before['tasks'])==len(after['tasks'])==3
    assert [x['pid'] for x in ids]==[x['pid'] for x in before['tasks']]==[x['pid'] for x in after['tasks']]
    seconds=[(b['schedstat'][0]-a['schedstat'][0])/1e9 for a,b in zip(before['tasks'],after['tasks'])]
    duration=after['started']-before['started']
    bounds=[(x['started']-x['planned'])*1000 for x in (before,after)]
    groups=sum((after['groups'][k]['values']['usage_usec']-v['values']['usage_usec'])/1e6 for k,v in before['groups'].items())
    disagreement=abs(groups-sum(seconds))/sum(seconds)
    assert max(bounds)<100 and abs(duration-8)/8<.02 and disagreement<.02
    assert all(after['groups'][k]['values']['nr_throttled']==v['values']['nr_throttled'] for k,v in before['groups'].items())
    entry=dict(label=label,foreground_share=100*seconds[0]/sum(seconds),seconds=seconds,window=duration,
               boundary_ms=bounds,account_discrepancy=disagreement)
    if 'scenario' in data:
        entry['scenario']=data['scenario'];topology.append(entry)
    else:
        entry.update(weight=data['background_weight'],nice=data['background_nice']);cpu.append(entry)
assert len(cpu)==12 and len(topology)==9
facts['cpu_shares']=[dict(weight=w,nice=n,n=3,median=statistics.median(r['foreground_share'] for r in cpu if (r['weight'],r['nice'])==(w,n))) for w,n in [(100,0),(20,0),(100,10),(20,10)]]
facts['topology_shares']=[dict(scenario=s,n=3,median=statistics.median(r['foreground_share'] for r in topology if r['scenario']==s)) for s in ('S0','S10','MIX')]
counts.update(cpu_formal=12,cpu_topology=9)

memory=[]
for label,record in guest_records.items():
    if not label.startswith('overnight-mem-w'):continue
    data=json.loads(record['stdout']);work=data['work_mib'];high=data['high_mib']
    expected=sum((i+j)%251 for i in range(work//4) for j in range(1024))
    assert data['pages_verified']==work*256 and data['checksum']==data['expected_checksum']==expected
    assert data['error'] is None and data['after']['events']['oom']==data['before']['events']['oom']==0
    events=data['after']['events']['high']-data['before']['events']['high']
    psi=(data['after']['psi']['full']-data['before']['psi']['full'])/1e6
    assert (events>0)==(high==48 and work>=48)
    assert (psi>0)==(high==48 and work>=48)
    memory.append(dict(work=work,high=high,events=events,psi=psi))
assert len(memory)==24;counts['memory_workset_rounds']=24

zstd=json.loads(guest_records['overnight-zstd-paths-01']['stdout'])
assert len(zstd['cases'])==40 and len(zstd['negative_cases'])==8
for r in zstd['cases']:
    raw=(TASK/'evidence/overnight-batch-03'/f"{r['data']}-input.bin").read_bytes()
    wanted=b''.join(raw[offset:offset+size] for offset,size in r['ranges'])
    assert hashlib.sha256(wanted).hexdigest()==r['output_sha256'] and r['output_bytes']==len(wanted)
    assert r['copied_bytes']==(0 if r['mode']=='direct' else len(wanted)) and r['guards_intact']
for item in zstd['inputs']:
    frame=base64.b64decode(item['compressed_base64'])
    assert sha(TASK/'evidence/overnight-batch-03'/f"{item['name']}.zst")==item['compressed_sha256']==hashlib.sha256(frame).hexdigest()
counts.update(zstd_positive=40,zstd_negative=8)

# Source hashes and executable exit codes from the accepted (retested) variants.
accepted=['kernel-boundaries-01','compiled-fixtures-01','snapper-original-01','snapshot-input-review-01',
          'pressure-state-original-01','overnight-pressure-contexts-01','overnight-xe-control-02',
          'overnight-reweight-state-01','overnight-hierarchy-weight-02','migration-run-01',
          'overnight-migration-edges-01','overnight-marker-handoff-02','overnight-system-guards-01']
case_totals={}
for name in accepted:
    p=TASK/'evidence'/name/'results.json';record=load(p)
    checked[str(p.relative_to(ROOT))]=sha(p)
    if 'exit_code' in record:assert record['exit_code']==0,(name,record['stderr'])
    if 'sources' in record:
        for source,digest in record['sources'].items():
            assert sha(ROOT/source)==digest,(name,source)
            checked[source]=digest
    if 'source' in record and 'source_sha256' in record:
        assert sha(ROOT/record['source'])==record['source_sha256']
    if 'cases' in record:case_totals[name]=len(record['cases'])
assert load(TASK/'evidence/compiled-fixtures-01/results.json')['selftest_exit']==73
assert len(load(TASK/'evidence/snapshot-input-review-01/results.json')['number_cases'])==15

# Exact extracted functions are byte-for-byte identical after text newline normalization.
snap=ROOT/'deliverables/2026-12-03/omarchy-system-attribution/tmp/sources/snapper/client/cleanup.cc'
text=snap.read_text(encoding='utf-8')
filters=text[text.index('void\nCleaner::filter('):text.index('void\nCleaner::remove(')]
klass=text[text.index('class NumberCleaner :'):text.index('void\nCleanupOperation::do_cleanup_number(')]
assert (TASK/'evidence/snapper-original-01/extracted-original.cpp').read_text(encoding='utf-8')==filters+klass
oom=TASK/'sources/toolchain-and-systemd-downloads/oomd-util.c';text=oom.read_text(encoding='utf-8')
body=text[text.index('int oomd_pressure_above('):text.index('uint64_t oomd_pgscan_rate(')]
for directory in ('pressure-state-original-01','overnight-pressure-contexts-01'):
    assert (TASK/'evidence'/directory/'extracted-original.c').read_text(encoding='utf-8')==body

docs=list((ROOT/'deliverables/2026-12-07/system-overnight-results').glob('*.md'))
docs+=list((ROOT/'deliverables/2026-12-06/system-experiment-results').glob('*.md'))
links=[];broken=[]
for doc in docs:
    text=doc.read_text(encoding='utf-8');assert '灵矶' not in text
    for link in re.findall(r'\]\(([^)]+)\)',text):
        if '://' in link or link.startswith('#'):continue
        target=(doc.parent/link.split('#')[0]).resolve();links.append(dict(document=str(doc.relative_to(ROOT)),link=link))
        if not target.exists():broken.append(links[-1])
assert not broken,broken
for p in (TASK/'scripts').glob('*.py'):ast.parse(p.read_text(encoding='utf-8'),filename=str(p))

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

result=dict(primary_reports_at_audit=primary_reports,idle_recomputed=idle,counts=counts,facts=facts,cpu_recomputed=cpu,topology_recomputed=topology,memory_recomputed=memory,
            accepted_case_counts=case_totals,checked_hashes=checked,exact_extractions=['Snapper number/filter','systemd pressure function single/two contexts'],
            local_links_verified=len(links),broken=broken,script_syntax='all parsed',
            excluded=['mm-build-01 assertions disabled','snapshot-replay unreadable simplification','snapshot initial chronology superseded',
                      'xe-control-01 repeated input','marker-handoff-01 stub not selected','hierarchy-weight-01 floor mixed with wrap',
                      'CPU original startup and self-observation windows','periodic latency pilots without environment acceptance'])
with OUT.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert load(OUT)==result
print(json.dumps(dict(counts=counts,facts=facts,local_links_verified=len(links),broken=broken,accepted_case_counts=case_totals),indent=2))
